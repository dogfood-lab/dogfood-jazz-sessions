"""Parity, caching, memory-bound, and O(1) SFZ index tests for SalamanderGrandSampler."""

from __future__ import annotations

from pathlib import Path
import tracemalloc
import wave

import numpy as np
import pytest
from scipy.signal import butter, sosfilt

import rhythm_dsp.salamander_piano as sp
from rhythm_dsp.salamander_piano import (
    SAMPLE_RATE,
    PianoNote,
    SalamanderGrandSampler,
    _SfzRegion,
    _resample_pitch,
    _resampled_length,
)


def _write_stereo_wav(path: Path, stereo: np.ndarray, sr: int = SAMPLE_RATE) -> None:
    pcm = np.clip(np.round(stereo * 32767.0), -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _reference_resample_full(audio: np.ndarray, semitone_shift: float) -> np.ndarray:
    """Uncached full-length Catmull-Rom reference matching original _resample_pitch."""
    if abs(semitone_shift) < 1e-6:
        return audio.copy()
    ratio = 2.0 ** (semitone_shift / 12.0)
    n_in = audio.shape[0]
    n_out = max(1, int(np.floor((n_in - 2) / ratio)))
    pos = np.arange(n_out, dtype=np.float64) * ratio
    i0 = np.floor(pos).astype(np.int64)
    f = (pos - i0)[:, None]
    im1 = np.clip(i0 - 1, 0, n_in - 1)
    i1 = np.clip(i0 + 1, 0, n_in - 1)
    i2 = np.clip(i0 + 2, 0, n_in - 1)
    p0, p1, p2, p3 = audio[im1], audio[i0], audio[i1], audio[i2]
    f2 = f * f
    f3 = f2 * f
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * f
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * f2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * f3
    )


def _reference_find_region(regions: list[_SfzRegion], midi: int, velocity: int) -> _SfzRegion:
    """Original linear scan + nearest-region fallback."""
    m = int(np.clip(midi, 21, 108))
    v = int(np.clip(velocity, 1, 127))
    for reg in regions:
        if reg.lokey <= m <= reg.hikey and reg.lovel <= v <= reg.hivel:
            return reg
    return min(
        regions,
        key=lambda r: (
            abs(m - r.pitch_keycenter),
            abs(v - 0.5 * (r.lovel + r.hivel)),
        ),
    )


def _reference_render_full(
    sampler: SalamanderGrandSampler,
    notes: list[PianoNote],
    total_duration_sec: float,
    sr: int = SAMPLE_RATE,
    warmth_tilt_hz: float = 7800.0,
) -> np.ndarray:
    """Full-WAV uncached reference implementation of SalamanderGrandSampler.render."""
    n_total = max(1, int(round(total_duration_sec * sr)))
    out = np.zeros((n_total, 2), dtype=np.float64)

    for note in sorted(notes, key=lambda n: (n.start_sec, n.midi)):
        start_idx = max(0, int(round(note.start_sec * sr)))
        if start_idx >= n_total:
            continue
        reg = _reference_find_region(sampler.note_regions, note.midi, note.velocity)
        raw = sampler._load_wav(reg.sample_path)
        shift = note.midi - reg.pitch_keycenter
        pitched = _reference_resample_full(raw, shift)

        vel_norm = float(np.clip(note.velocity / 127.0, 0.08, 1.0))
        layer_mid = 0.5 * (reg.lovel + reg.hivel) / 127.0
        fine_scale = (vel_norm / max(0.08, layer_mid)) ** 0.55
        gain = (0.34 + 0.66 * (vel_norm ** 0.72)) * float(np.clip(fine_scale, 0.78, 1.25))

        hold_sec = max(0.04, note.duration_sec)
        rel_sec = max(0.18, note.sustain_tail_sec)
        if note.midi >= 89:
            rel_sec = max(rel_sec, 0.85)
        hold_n = int(round(hold_sec * sr))
        rel_n = int(round(rel_sec * sr))
        needed = min(pitched.shape[0], hold_n + rel_n)
        seg = pitched[:needed].copy() * gain

        if hold_n < seg.shape[0]:
            r_len = seg.shape[0] - hold_n
            u = np.arange(r_len, dtype=np.float64) / max(1, r_len)
            rel_env = np.exp(-5.4 * u) * (0.5 * (1.0 + np.cos(np.pi * u)))
            seg[hold_n:] *= rel_env[:, None]

        end_idx = min(n_total, start_idx + seg.shape[0])
        out[start_idx:end_idx] += seg[: end_idx - start_idx]

    hpf = butter(2, 28.0, btype="highpass", fs=sr, output="sos")
    lpf = butter(1, warmth_tilt_hz, btype="lowpass", fs=sr, output="sos")
    polish = np.vstack([hpf, lpf])
    out[:, 0] = sosfilt(polish, out[:, 0])
    out[:, 1] = sosfilt(polish, out[:, 1])
    return out


def _make_synthetic_sfz(
    tmp_path: Path,
    wav_lengths: dict[int, int] | None = None,
) -> Path:
    """Create a synthetic SFZ directory with multiple key centers and velocity layers."""
    rng = np.random.default_rng(12345)
    key_centers = [60, 63, 90]
    sfz_lines = ["<group>"]
    for kc in key_centers:
        n_frames = (wav_lengths or {}).get(kc, int(2.5 * SAMPLE_RATE))
        t = np.arange(n_frames, dtype=np.float64) / SAMPLE_RATE
        freq = 440.0 * (2.0 ** ((kc - 69) / 12.0))
        sig_l = 0.45 * np.sin(2.0 * np.pi * freq * t) + 0.05 * rng.standard_normal(n_frames)
        sig_r = 0.42 * np.cos(2.0 * np.pi * freq * t) + 0.05 * rng.standard_normal(n_frames)
        wav_name = f"key_{kc}.wav"
        _write_stereo_wav(tmp_path / wav_name, np.column_stack([sig_l, sig_r]))
        sfz_lines.append(
            f"<region> sample={wav_name} lokey={kc - 1} hikey={kc + 1} "
            f"lovel=1 hivel=64 pitch_keycenter={kc}"
        )
        sfz_lines.append(
            f"<region> sample={wav_name} lokey={kc - 1} hikey={kc + 1} "
            f"lovel=65 hivel=127 pitch_keycenter={kc}"
        )
    (tmp_path / "SalamanderGrandPianoV3.sfz").write_text("\n".join(sfz_lines), encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("shift", [-2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 2.0])
def test_resample_pitch_bounded_bit_exact_parity(shift: float) -> None:
    rng = np.random.default_rng(7)
    audio = rng.uniform(-0.8, 0.8, size=(12_000, 2))
    full_ref = _reference_resample_full(audio, shift)
    full_n_out = _resampled_length(audio.shape[0], shift)
    assert full_ref.shape[0] == full_n_out

    for max_out in (1, 17, 512, 4096, full_n_out - 1, full_n_out, full_n_out + 500):
        bounded = _resample_pitch(audio, shift, max_out=max_out)
        expected = full_ref[: min(full_n_out, max_out)]
        assert bounded.shape == expected.shape
        assert np.array_equal(bounded, expected)

    empty = _resample_pitch(audio, shift, max_out=0)
    assert empty.shape == (0, 2)


@pytest.mark.parametrize("n_in", [1, 2, 3, 4, 5])
@pytest.mark.parametrize("shift", [-1.0, 1.0])
def test_resample_pitch_very_short_inputs(n_in: int, shift: float) -> None:
    rng = np.random.default_rng(99 + n_in)
    audio = rng.uniform(-0.5, 0.5, size=(n_in, 2))
    full_ref = _reference_resample_full(audio, shift)
    for max_out in (1, 2, 10, None):
        got = _resample_pitch(audio, shift, max_out=max_out)
        expected = full_ref if max_out is None else full_ref[: min(full_ref.shape[0], max_out)]
        assert np.array_equal(got, expected)


def test_render_bit_exact_parity_shifted_unshifted_growing_and_clipped(tmp_path: Path) -> None:
    sfz_dir = _make_synthetic_sfz(tmp_path)
    sampler = SalamanderGrandSampler(sfz_dir)

    notes = [
        # Unshifted notes (shift == 0)
        PianoNote(0.00, 0.30, 60, 82, 0.25),
        PianoNote(0.40, 0.70, 63, 48, 0.35),
        # Shifted notes with repeated strikes & growing durations on (key_60.wav, +1)
        PianoNote(0.10, 0.20, 61, 90, 0.20),
        PianoNote(0.35, 0.15, 61, 72, 0.18),  # shorter -> cache hit
        PianoNote(0.60, 0.90, 61, 105, 0.45),  # longer -> cache growth
        PianoNote(1.20, 0.40, 61, 60, 0.30),  # shorter -> cache hit
        PianoNote(1.50, 3.50, 61, 95, 0.50),  # target_n >= full_n_out
        # Negative shift (-1) and upper key (midi >= 89)
        PianoNote(0.25, 0.50, 59, 75, 0.30),
        PianoNote(0.80, 0.40, 91, 88, 0.20),
        # Note near end of track so seg is clipped by total_duration_sec
        PianoNote(2.05, 0.25, 62, 80, 0.60),
        # Note past total_duration_sec (skipped)
        PianoNote(2.50, 0.20, 60, 80, 0.20),
    ]
    total_dur = 2.30

    expected = _reference_render_full(sampler, notes, total_dur, warmth_tilt_hz=7800.0)
    got = sampler.render(notes, total_dur, include_release_noise=False, warmth_tilt_hz=7800.0)

    assert got.shape == expected.shape
    assert np.array_equal(got, expected)

    # Re-render a second time with the populated cache to confirm cached arrays were never mutated
    got_again = sampler.render(notes, total_dur, include_release_noise=False, warmth_tilt_hz=7800.0)
    assert np.array_equal(got_again, expected)


def test_render_very_short_wav_and_target_exceeding_full_length(tmp_path: Path) -> None:
    sfz_dir = _make_synthetic_sfz(tmp_path, wav_lengths={60: 2, 63: 100, 90: 50})
    sampler = SalamanderGrandSampler(sfz_dir)
    notes = [
        PianoNote(0.0, 0.5, 60, 80, 0.3),  # n_in == 2, shift == 0
        PianoNote(0.1, 0.5, 61, 80, 0.3),  # n_in == 2, shift == +1
        PianoNote(0.2, 0.5, 62, 80, 0.3),  # n_in == 100, shift == -1, target_n >> full_n_out
        PianoNote(0.3, 0.8, 62, 95, 0.4),  # repeat with even larger target_n -> cache hit
    ]
    expected = _reference_render_full(sampler, notes, 1.0)
    got = sampler.render(notes, 1.0, include_release_noise=False)
    assert np.array_equal(got, expected)


def test_pitched_cache_hit_and_growth_behavior(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sfz_dir = _make_synthetic_sfz(tmp_path)
    sampler = SalamanderGrandSampler(sfz_dir)

    calls: list[tuple[int, float, int | None]] = []
    real_resample = sp._resample_pitch

    def spy_resample(audio: np.ndarray, semitone_shift: float, max_out: int | None = None) -> np.ndarray:
        calls.append((audio.shape[0], semitone_shift, max_out))
        return real_resample(audio, semitone_shift, max_out=max_out)

    monkeypatch.setattr(sp, "_resample_pitch", spy_resample)

    # 1) Unshifted note must not call _resample_pitch at all
    sampler.render([PianoNote(0.0, 0.3, 60, 80, 0.2)], 1.0, include_release_noise=False)
    assert len(calls) == 0

    # 2) First shifted strike on (key_60.wav, +1) -> 1 miss
    sampler.render([PianoNote(0.0, 0.3, 61, 80, 0.2)], 1.0, include_release_noise=False)
    assert len(calls) == 1
    first_cache_key = (sfz_dir / "key_60.wav", 1)
    assert first_cache_key in sampler._pitched_cache
    first_cached_snapshot = sampler._pitched_cache[first_cache_key].copy()

    # 3) Shorter / equal duration strike -> cache hit (no new call)
    sampler.render([PianoNote(0.0, 0.2, 61, 100, 0.2)], 1.0, include_release_noise=False)
    assert len(calls) == 1
    assert np.array_equal(sampler._pitched_cache[first_cache_key], first_cached_snapshot)

    # 4) Longer duration strike -> recomputes longer prefix once
    sampler.render([PianoNote(0.0, 0.8, 61, 70, 0.4)], 1.5, include_release_noise=False)
    assert len(calls) == 2
    assert sampler._pitched_cache[first_cache_key].shape[0] > first_cached_snapshot.shape[0]

    # 5) Subsequent shorter strike -> cache hit
    sampler.render([PianoNote(0.0, 0.6, 61, 90, 0.3)], 1.5, include_release_noise=False)
    assert len(calls) == 2


def test_resample_pitch_short_max_out_avoids_full_length_allocation() -> None:
    # 10-second stereo float64 WAV (~7.06 MB raw; full-length resample allocates >100 MB peak)
    n_in = 10 * SAMPLE_RATE
    audio = np.zeros((n_in, 2), dtype=np.float64)
    audio[:, 0] = np.linspace(-0.5, 0.5, n_in, dtype=np.float64)
    audio[:, 1] = -audio[:, 0]

    short_out = 2_048
    tracemalloc.start()
    try:
        res = _resample_pitch(audio, 1.0, max_out=short_out)
        _, peak_bytes = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert res.shape == (short_out, 2)
    # Full-length resampling on 10s stereo audio allocates tens of MB; bounded should stay well under 4 MB.
    assert peak_bytes < 4 * 1024 * 1024, f"Unexpectedly high peak allocation: {peak_bytes} bytes"


def test_find_region_table_matches_linear_scan_and_fallback(tmp_path: Path) -> None:
    # Build a 480-region SFZ plus a sparse SFZ with gaps and overlapping regions
    sfz_lines = ["<group>"]
    key_centers = list(range(21, 109, 3))
    for idx, kc in enumerate(key_centers):
        lokey = 21 if idx == 0 else kc - 1
        hikey = 108 if idx == len(key_centers) - 1 else kc + 1
        for v_layer in range(16):
            lovel = v_layer * 8 + 1 if v_layer > 0 else 1
            hivel = (v_layer + 1) * 8 if v_layer < 15 else 127
            sfz_lines.append(
                f"<region> sample=k{kc}_v{v_layer}.wav lokey={lokey} hikey={hikey} "
                f"lovel={lovel} hivel={hivel} pitch_keycenter={kc}"
            )
    full_dir = tmp_path / "full"
    full_dir.mkdir()
    (full_dir / "SalamanderGrandPianoV3.sfz").write_text("\n".join(sfz_lines), encoding="utf-8")
    full_sampler = SalamanderGrandSampler(full_dir)
    assert len(full_sampler.note_regions) == 480

    for m in (0, 20, 21, 36, 60, 72, 108, 127):
        for v in (0, 1, 8, 9, 64, 120, 127, 140):
            assert full_sampler._find_region(m, v) == _reference_find_region(
                full_sampler.note_regions, m, v
            )

    # Sparse SFZ with gaps (triggers nearest fallback) and overlapping regions (tests first-match)
    sparse_dir = tmp_path / "sparse"
    sparse_dir.mkdir()
    sparse_sfz = "\n".join(
        [
            "<group>",
            "<region> sample=first.wav lokey=58 hikey=62 lovel=1 hivel=60 pitch_keycenter=60",
            "<region> sample=overlap.wav lokey=60 hikey=64 lovel=40 hivel=100 pitch_keycenter=62",
            "<region> sample=high.wav lokey=80 hikey=84 lovel=20 hivel=127 pitch_keycenter=82",
        ]
    )
    (sparse_dir / "SalamanderGrandPianoV3.sfz").write_text(sparse_sfz, encoding="utf-8")
    sparse_sampler = SalamanderGrandSampler(sparse_dir)

    for m in range(18, 112, 3):
        for v in (0, 1, 10, 45, 60, 61, 100, 127, 130):
            assert sparse_sampler._find_region(m, v) == _reference_find_region(
                sparse_sampler.note_regions, m, v
            )
