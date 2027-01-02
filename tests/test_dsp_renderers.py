"""Deterministic short-clip tests for core acoustic DSP renderers and mixer."""

from __future__ import annotations

from pathlib import Path
import wave

import numpy as np
import pytest

from rhythm_dsp.mixer import (
    SAMPLE_RATE,
    StereoStem,
    _allpass,
    _comb_damped,
    _k_weighted_lufs,
    _lufs_from_block_energies,
    analyze_stereo,
    apply_jazz_club_reverb,
    apply_vocal_midrange_duck,
    mix_quartet,
    write_wav_stereo,
)
from rhythm_dsp.nylon_guitar import GuitarNote, render_nylon_guitar
from rhythm_dsp.salamander_piano import (
    PianoNote,
    SalamanderGrandSampler,
    _read_wav_stereo_float64,
    default_salamander_dir,
    render_warm_pad,
)
from rhythm_dsp.upright_bass import BassNote, render_upright_bass


def test_nylon_guitar_empty_and_bossa_short_clip() -> None:
    """Nylon guitar renders deterministic, finite, non-clipping stereo audio for Bossa comping and lead."""
    empty = render_nylon_guitar([], total_duration_sec=0.25, seed=42)
    assert empty.shape == (int(round(0.25 * SAMPLE_RATE)), 2)
    assert np.isfinite(empty).all()
    assert float(np.max(np.abs(empty))) == 0.0

    notes = [
        # 3-note simultaneous Bossa batida comping chord (wound bass + nylon treble)
        GuitarNote(start_sec=0.05, duration_sec=0.30, midi=45, velocity=82, is_lead=False),
        GuitarNote(start_sec=0.055, duration_sec=0.30, midi=57, velocity=76, is_lead=False),
        GuitarNote(start_sec=0.058, duration_sec=0.30, midi=64, velocity=78, is_lead=False),
        # 2-note follow-up comping dyad (exercises comp_next_start and len < 3 roll)
        GuitarNote(start_sec=0.45, duration_sec=0.25, midi=50, velocity=74, is_lead=False),
        GuitarNote(start_sec=0.455, duration_sec=0.25, midi=62, velocity=72, is_lead=False),
        # Consecutive lead notes (exercises lead_next_map and is_lead=True)
        GuitarNote(start_sec=0.20, duration_sec=0.20, midi=69, velocity=92, is_lead=True),
        GuitarNote(start_sec=0.52, duration_sec=0.25, midi=72, velocity=88, is_lead=True),
        # Out-of-bounds note must be ignored safely
        GuitarNote(start_sec=2.00, duration_sec=0.20, midi=60, velocity=80, is_lead=False),
    ]
    out_a = render_nylon_guitar(notes, total_duration_sec=0.95, seed=19610625, pan=-0.08)
    out_b = render_nylon_guitar(notes, total_duration_sec=0.95, seed=19610625, pan=-0.08)

    assert out_a.shape == (int(round(0.95 * SAMPLE_RATE)), 2)
    assert out_a.dtype == np.float64
    assert np.isfinite(out_a).all()
    assert np.array_equal(out_a, out_b)
    assert float(np.sqrt(np.mean(out_a ** 2))) > 0.01
    assert float(np.max(np.abs(out_a))) <= 1.0
    # Spaced-pair miking places bass slightly left and treble slightly right
    assert not np.allclose(out_a[:, 0], out_a[:, 1])


def test_upright_bass_empty_and_walking_short_clip() -> None:
    """Upright bass renders deterministic, finite, non-clipping walking pizzicato audio."""
    empty = render_upright_bass([], total_duration_sec=0.25, seed=7)
    assert empty.shape == (int(round(0.25 * SAMPLE_RATE)), 2)
    assert np.isfinite(empty).all()
    assert float(np.max(np.abs(empty))) == 0.0

    notes = [
        BassNote(start_sec=0.02, duration_sec=0.35, midi=40, velocity=88),  # short (< 0.45s), damped by next note
        BassNote(start_sec=0.32, duration_sec=0.55, midi=45, velocity=96),  # sustained (>= 0.45s)
        BassNote(start_sec=0.80, duration_sec=0.25, midi=52, velocity=78),
        BassNote(start_sec=2.50, duration_sec=0.20, midi=43, velocity=80),  # past total_duration_sec
    ]
    out_a = render_upright_bass(notes, total_duration_sec=1.05, seed=20261214, pan=-0.16)
    out_b = render_upright_bass(notes, total_duration_sec=1.05, seed=20261214, pan=-0.16)

    assert out_a.shape == (int(round(1.05 * SAMPLE_RATE)), 2)
    assert out_a.dtype == np.float64
    assert np.isfinite(out_a).all()
    assert np.array_equal(out_a, out_b)
    assert float(np.sqrt(np.mean(out_a ** 2))) > 0.01
    assert float(np.max(np.abs(out_a))) <= 1.0
    assert not np.allclose(out_a[:, 0], out_a[:, 1])


def test_salamander_piano_fixture_io_and_warm_pad(
    synthetic_salamander_sfz: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify SalamanderGrandSampler error/WAV handling, env resolution, and render_warm_pad."""
    # Env override and default resolution
    monkeypatch.setenv("SALAMANDER_SFZ_DIR", str(synthetic_salamander_sfz))
    assert default_salamander_dir() == synthetic_salamander_sfz
    monkeypatch.delenv("SALAMANDER_SFZ_DIR", raising=False)
    assert default_salamander_dir().name == "SalamanderGrandPianoV3_44.1khz16bit"

    # Missing SFZ raises FileNotFoundError
    with pytest.raises(FileNotFoundError, match="Salamander SFZ not found"):
        SalamanderGrandSampler(tmp_path / "missing_dir")

    # Empty SFZ raises ValueError on _find_region
    empty_sfz_dir = tmp_path / "empty_sfz"
    empty_sfz_dir.mkdir()
    (empty_sfz_dir / "SalamanderGrandPianoV3.sfz").write_text("// empty\n", encoding="utf-8")
    empty_sampler = SalamanderGrandSampler(empty_sfz_dir)
    with pytest.raises(ValueError, match="No SFZ note regions loaded"):
        empty_sampler._find_region(60, 80)

    # _read_wav_stereo_float64: mono 16-bit, stereo 24-bit, and unsupported 8-bit
    mono_wav = tmp_path / "mono.wav"
    with wave.open(str(mono_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(np.array([0, 16384, -16384, 8192], dtype="<i2").tobytes())
    mono_audio, mono_sr = _read_wav_stereo_float64(mono_wav)
    assert mono_sr == SAMPLE_RATE
    assert mono_audio.shape == (4, 2)
    assert np.array_equal(mono_audio[:, 0], mono_audio[:, 1])

    wav_24 = tmp_path / "stereo24.wav"
    # Two stereo frames in 24-bit signed little-endian: (+0x200000, -0x200000), (0, 0x100000)
    raw_24 = bytes([0x00, 0x00, 0x20, 0x00, 0x00, 0xE0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10])
    with wave.open(str(wav_24), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(3)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(raw_24)
    audio_24, sr_24 = _read_wav_stereo_float64(wav_24)
    assert sr_24 == SAMPLE_RATE
    assert audio_24.shape == (2, 2)
    assert audio_24[0, 0] == pytest.approx(0.25, abs=1e-6)
    assert audio_24[0, 1] == pytest.approx(-0.25, abs=1e-6)

    wav_8 = tmp_path / "bad8.wav"
    with wave.open(str(wav_8), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(1)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(bytes([128, 128]))
    with pytest.raises(ValueError, match="Unsupported WAV sample width"):
        _read_wav_stereo_float64(wav_8)

    # Wrong sample rate triggers ValueError in _load_wav
    bad_sr_wav = tmp_path / "sr48k.wav"
    with wave.open(str(bad_sr_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(48_000)
        wf.writeframes(np.zeros((8, 2), dtype="<i2").tobytes())
    sampler = SalamanderGrandSampler(synthetic_salamander_sfz)
    with pytest.raises(ValueError, match="Expected 44100 Hz"):
        sampler._load_wav(bad_sr_wav)

    # Render warm pad with min_midi filter, normal chord, near-end short tail, and out-of-range note
    pad_notes = [
        PianoNote(0.0, 0.5, 42, 80),  # below min_midi=48 -> skipped
        PianoNote(0.05, 0.55, 60, 78),
        PianoNote(0.05, 0.55, 64, 72),
        PianoNote(0.05, 0.55, 67, 74),
        PianoNote(0.9998, 0.20, 60, 70),  # n <= 32 -> skipped
        PianoNote(2.0, 0.20, 60, 70),  # past total_duration_sec -> skipped
    ]
    pad = render_warm_pad(pad_notes, total_duration_sec=1.0, min_midi=48)
    assert pad.shape == (SAMPLE_RATE, 2)
    assert np.isfinite(pad).all()
    assert float(np.sqrt(np.mean(pad ** 2))) > 1e-4
    assert float(np.max(np.abs(pad))) <= 1.0
    assert not np.allclose(pad[:, 0], pad[:, 1])


def test_mixer_reverb_duck_mix_and_wav_export(tmp_path: Path) -> None:
    """Exercise apply_jazz_club_reverb, apply_vocal_midrange_duck, mix_quartet, and write_wav_stereo."""
    # Edge cases: empty / tiny inputs
    assert apply_jazz_club_reverb(np.zeros((0, 2), dtype=np.float64)).shape == (0, 2)
    assert np.all(_comb_damped(np.ones(10, dtype=np.float64), delay=20, feedback=0.5, damp=0.3) == 0.0)
    short_ap = np.array([0.2, -0.3, 0.4], dtype=np.float64)
    assert np.array_equal(_allpass(short_ap, delay=10, gain=0.5), short_ap)
    assert _lufs_from_block_energies(np.zeros(0, dtype=np.float64)) == -120.0
    assert _k_weighted_lufs(np.zeros((0, 2), dtype=np.float64)) == -120.0
    empty_rep = analyze_stereo(np.zeros((0, 2), dtype=np.float64))
    assert empty_rep.duration_sec == 0.0 and empty_rep.lufs_integrated == -120.0

    # Normal reverb wet tail on short stereo tone burst
    n = int(round(0.6 * SAMPLE_RATE))
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    burst = np.zeros((n, 2), dtype=np.float64)
    burst[: SAMPLE_RATE // 5, 0] = 0.25 * np.sin(2.0 * np.pi * 440.0 * t[: SAMPLE_RATE // 5])
    burst[: SAMPLE_RATE // 5, 1] = 0.22 * np.sin(2.0 * np.pi * 554.37 * t[: SAMPLE_RATE // 5])
    wet = apply_jazz_club_reverb(burst, rt60_sec=0.78)
    assert wet.shape == burst.shape
    assert np.isfinite(wet).all()
    assert float(np.sqrt(np.mean(wet[SAMPLE_RATE // 4 :] ** 2))) > 1e-4
    assert not np.allclose(wet[:, 0], wet[:, 1])

    # apply_vocal_midrange_duck passthroughs and active midrange reduction
    comp = np.column_stack([0.2 * np.sin(2.0 * np.pi * 800.0 * t), 0.2 * np.sin(2.0 * np.pi * 800.0 * t)])
    silent = np.zeros_like(comp)
    assert apply_vocal_midrange_duck(comp, silent, duck_db=-2.0) is comp
    assert apply_vocal_midrange_duck(comp, comp, duck_db=0.0) is comp
    ducked = apply_vocal_midrange_duck(comp, comp, duck_db=-3.0)
    assert np.isfinite(ducked).all()
    assert float(np.sqrt(np.mean(ducked ** 2))) < float(np.sqrt(np.mean(comp ** 2)))

    # mix_quartet: empty stems and normal multi-stem mix
    empty_mix, empty_mix_rep = mix_quartet([])
    assert empty_mix.shape == (1, 2)
    assert empty_mix_rep is not None and empty_mix_rep.clipped_samples == 0

    mixed, rep = mix_quartet(
        [
            StereoStem("piano", burst, gain_db=0.0, reverb_send=0.22, predelay_ms=9.1),
            StereoStem("bass", comp * 0.6, gain_db=-3.0, reverb_send=0.08, predelay_ms=12.6),
        ],
        target_lufs=-16.0,
        ceiling_dbfs=-1.2,
    )
    assert rep is not None
    assert np.isfinite(mixed).all()
    assert rep.clipped_samples == 0
    assert rep.peak_dbfs <= -1.19
    assert abs(rep.lufs_integrated - (-16.0)) < 3.0

    # write_wav_stereo round-trip verification
    wav_path = write_wav_stereo(tmp_path / "nested" / "out.wav", mixed)
    assert wav_path.exists()
    with wave.open(str(wav_path), "rb") as wf:
        assert wf.getnchannels() == 2
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == SAMPLE_RATE
        assert wf.getnframes() == mixed.shape[0]


def test_yin_pitch_track_batched_accuracy_and_edges() -> None:
    """Verify batched/decimated YIN pitch tracking preserves frame grid and accuracy (b074a806)."""
    from rhythm_dsp.vocal_prosody import yin_pitch_track

    # Short buffer and silence edge cases
    t_empty, f0_empty, med_empty = yin_pitch_track(np.zeros(100, dtype=np.float64), sr=SAMPLE_RATE)
    assert len(t_empty) == 0 and len(f0_empty) == 0 and med_empty == 0.0

    t_sil, f0_sil, med_sil = yin_pitch_track(np.zeros(SAMPLE_RATE // 2, dtype=np.float64), sr=SAMPLE_RATE)
    assert len(t_sil) == len(f0_sil) and len(t_sil) > 0
    assert med_sil == 0.0 and np.all(f0_sil == 0.0)

    # 44.1 kHz decimated path: harmonic tones across vocal and horn f0 ranges
    dur = 0.6
    n = int(round(dur * SAMPLE_RATE))
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    for target_hz, fmax in ((110.0, 360.0), (220.0, 360.0), (330.0, 520.0), (440.0, 520.0)):
        sig = 0.6 * np.sin(2.0 * np.pi * target_hz * t) + 0.25 * np.sin(4.0 * np.pi * target_hz * t)
        # Add leading/trailing silence to exercise frame RMS energy gating
        padded = np.concatenate([np.zeros(SAMPLE_RATE // 10), sig, np.zeros(SAMPLE_RATE // 10)])
        frames_t, f0_arr, med_hz = yin_pitch_track(padded, sr=SAMPLE_RATE, fmin=65.0, fmax=fmax)
        win_orig = int(round(0.040 * SAMPLE_RATE))
        hop_orig = int(round(0.010 * SAMPLE_RATE))
        expected_n = len(range(0, len(padded) - win_orig, hop_orig))
        assert len(frames_t) == expected_n and len(f0_arr) == expected_n
        assert abs(med_hz - target_hz) < 1.5, f"target={target_hz} got={med_hz}"
        assert f0_arr[0] == 0.0 and f0_arr[-1] == 0.0

    # Native 16 kHz non-decimated path (dec == 1)
    sr16 = 16_000
    t16 = np.arange(int(0.5 * sr16), dtype=np.float64) / sr16
    sig16 = 0.7 * np.sin(2.0 * np.pi * 185.0 * t16) + 0.2 * np.sin(4.0 * np.pi * 185.0 * t16)
    _, f0_16, med_16 = yin_pitch_track(sig16, sr=sr16, fmin=65.0, fmax=360.0)
    assert len(f0_16) > 0 and abs(med_16 - 185.0) < 1.5
