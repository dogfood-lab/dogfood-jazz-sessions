"""Verification tests for linear reverb bus caching, vectorized LUFS gating, and mixer dead-code removal."""

from __future__ import annotations

from dataclasses import dataclass
import inspect
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest
from scipy.signal import butter, sosfilt

import dogfood_jazz_cli as cli
from rhythm_dsp import mixer
from rhythm_dsp.mixer import (
    AudioReport,
    SAMPLE_RATE,
    StereoStem,
    _k_weighted_lufs,
    analyze_stereo,
    apply_vocal_midrange_duck,
    mix_quartet,
)


def _reference_k_weighted_lufs(stereo: np.ndarray, sr: int = SAMPLE_RATE) -> float:
    """Original Python-loop BS.1770-4 LUFS reference for parity verification."""
    if stereo.size == 0:
        return -120.0
    hp = butter(2, 38.0, btype="highpass", fs=sr, output="sos")
    hi = butter(2, 1500.0, btype="highpass", fs=sr, output="sos")
    k_sig = np.empty_like(stereo)
    for ch in (0, 1):
        s = sosfilt(hp, stereo[:, ch])
        k_sig[:, ch] = s + 0.58 * sosfilt(hi, s)

    blk = max(1, int(round(0.400 * sr)))
    hop = max(1, int(round(0.100 * sr)))
    n = stereo.shape[0]
    if n < blk:
        mean_sq = float(np.mean(k_sig[:, 0] ** 2 + k_sig[:, 1] ** 2))
        return float(-0.691 + 10.0 * np.log10(max(mean_sq, 1e-12)))

    energies = []
    for start in range(0, n - blk + 1, hop):
        seg = k_sig[start : start + blk]
        z = float(np.mean(seg[:, 0] ** 2) + np.mean(seg[:, 1] ** 2))
        if z > 0.0:
            l_blk = -0.691 + 10.0 * np.log10(z)
            if l_blk > -70.0:
                energies.append(z)
    if not energies:
        return -120.0
    avg_abs = float(np.mean(energies))
    rel_thresh_z = avg_abs * 0.1
    gated = [z for z in energies if z >= rel_thresh_z]
    final_z = float(np.mean(gated)) if gated else avg_abs
    return float(-0.691 + 10.0 * np.log10(max(final_z, 1e-12)))


def _make_synthetic_stems(dur_sec: float = 1.5, sr: int = SAMPLE_RATE) -> dict[str, np.ndarray]:
    n = int(round(dur_sec * sr))
    t = np.arange(n, dtype=np.float64) / sr
    rng = np.random.default_rng(2026)
    return {
        "piano": np.column_stack([0.16 * np.sin(2 * np.pi * 261.63 * t), 0.14 * np.sin(2 * np.pi * 329.63 * t)]),
        "trumpet": np.column_stack([0.11 * np.sin(2 * np.pi * 440.0 * t), 0.09 * np.sin(2 * np.pi * 440.0 * t)]),
        "tenor_sax": np.column_stack([0.10 * np.sin(2 * np.pi * 293.66 * t), 0.12 * np.sin(2 * np.pi * 293.66 * t)]),
        "pad": np.column_stack([0.07 * np.sin(2 * np.pi * 196.0 * t), 0.07 * np.sin(2 * np.pi * 246.94 * t)]),
        "bass": np.column_stack([0.18 * np.sin(2 * np.pi * 82.41 * t), 0.18 * np.sin(2 * np.pi * 82.41 * t)]),
        "drums": rng.normal(0.0, 0.035, size=(n, 2)),
        "vocal_a": np.column_stack([0.15 * np.sin(2 * np.pi * 350.0 * t), 0.15 * np.sin(2 * np.pi * 350.0 * t)]),
        "vocal_b": np.column_stack([0.12 * np.sin(2 * np.pi * 510.0 * t), 0.10 * np.sin(2 * np.pi * 510.0 * t)]),
    }


def test_audio_equivalence_cached_vs_uncached_mix_quartet() -> None:
    """Cached unit-stem and sub-bus reverb recombination must match uncached mix_quartet within 1e-12."""
    stems_map = _make_synthetic_stems(dur_sec=1.5)
    cache: dict[object, object] = {}

    # Populate unit-stem cache via single-stem calls with different gain/send/predelay than final mix
    for name, arr, rev, pd in (
        ("piano", stems_map["piano"], 0.21, 9.1),
        ("bass", stems_map["bass"], 0.08, 12.6),
        ("drums", stems_map["drums"], 0.17, 7.8),
        ("pad", stems_map["pad"], 0.36, 0.0),
    ):
        sm_cached, rep_none = mix_quartet(
            [StereoStem(name, arr, gain_db=0.0, reverb_send=rev, predelay_ms=pd)],
            target_lufs=-19.0,
            reverb_cache=cache,
            compute_report=False,
        )
        sm_direct, _ = mix_quartet(
            [StereoStem(name, arr, gain_db=0.0, reverb_send=rev, predelay_ms=pd)],
            target_lufs=-19.0,
        )
        assert rep_none is None
        assert float(np.max(np.abs(sm_cached - sm_direct))) < 1e-12

    # Multi-stem mix combining cached stems (with distinct gain/send/predelay), an uncached stem, and a dry-only stem
    multi_stems = [
        StereoStem("piano", stems_map["piano"], gain_db=-0.5, reverb_send=0.25, predelay_ms=11.0),
        StereoStem("pad", stems_map["pad"], gain_db=-3.2, reverb_send=0.40, predelay_ms=9.5),
        StereoStem("bass", stems_map["bass"], gain_db=-2.6, reverb_send=0.08, predelay_ms=0.0),
        StereoStem("drums", stems_map["drums"], gain_db=-5.8, reverb_send=0.17, predelay_ms=7.8),
        StereoStem("trumpet", stems_map["trumpet"], gain_db=-1.2, reverb_send=0.24, predelay_ms=11.4),
        StereoStem("dry_sax", stems_map["tenor_sax"], gain_db=-4.0, reverb_send=0.0, predelay_ms=11.4),
    ]
    cached_mix, cached_rep = mix_quartet(multi_stems, target_lufs=-16.0, reverb_rt60=0.78, reverb_cache=cache)
    direct_mix, direct_rep = mix_quartet(multi_stems, target_lufs=-16.0, reverb_rt60=0.78)
    assert float(np.max(np.abs(cached_mix - direct_mix))) < 1e-12
    assert cached_rep == direct_rep

    # Sub-bus cache equivalence (no per-stem pre-population)
    sub_cache: dict[object, object] = {}
    trio = [
        StereoStem("piano", stems_map["piano"], gain_db=0.0, reverb_send=0.21, predelay_ms=9.1),
        StereoStem("bass", stems_map["bass"], gain_db=-3.0, reverb_send=0.08, predelay_ms=12.6),
        StereoStem("drums", stems_map["drums"], gain_db=-6.8, reverb_send=0.17, predelay_ms=7.8),
    ]
    trio_plus_pad = [
        *trio,
        StereoStem("pad", stems_map["pad"], gain_db=2.0, reverb_send=0.36, predelay_ms=9.5),
    ]
    m1_c, r1_c = mix_quartet(trio, reverb_rt60=0.82, reverb_cache=sub_cache)
    m2_c, r2_c = mix_quartet(trio_plus_pad, reverb_rt60=0.82, reverb_cache=sub_cache)
    m1_d, r1_d = mix_quartet(trio, reverb_rt60=0.82)
    m2_d, r2_d = mix_quartet(trio_plus_pad, reverb_rt60=0.82)
    assert float(np.max(np.abs(m1_c - m1_d))) < 1e-12
    assert float(np.max(np.abs(m2_c - m2_d))) < 1e-12
    assert r1_c == r1_d
    assert r2_c == r2_d

    # Unequal stem lengths must also match direct output within 1e-12
    short_bass = stems_map["bass"][: SAMPLE_RATE // 2].copy()
    uneq_cache: dict[object, object] = {}
    mix_quartet([StereoStem("short_bass", short_bass, 0.0, 0.2, 5.0)], reverb_cache=uneq_cache, compute_report=False)
    uneq_stems = [
        StereoStem("piano", stems_map["piano"], 0.0, 0.21, 9.1),
        StereoStem("short_bass", short_bass, -2.0, 0.2, 5.0),
    ]
    mu_c, ru_c = mix_quartet(uneq_stems, reverb_cache=uneq_cache)
    mu_d, ru_d = mix_quartet(uneq_stems)
    assert float(np.max(np.abs(mu_c - mu_d))) < 1e-12
    assert ru_c == ru_d


def test_loudness_equivalence_vectorized_and_analytical_regating() -> None:
    """Vectorized _k_weighted_lufs and analytical post-gain re-gating match reference within 1e-9 LUFS."""
    sr = SAMPLE_RATE
    t = np.arange(int(2.0 * sr), dtype=np.float64) / sr

    # 1. Silent, short (<400 ms), quiet (-78 LUFS), normal, and dynamic (gating boundary) signals
    silent = np.zeros((int(1.2 * sr), 2), dtype=np.float64)
    short = np.column_stack([0.15 * np.sin(2 * np.pi * 440.0 * t[: int(0.2 * sr)]),
                             0.15 * np.sin(2 * np.pi * 440.0 * t[: int(0.2 * sr)])])
    quiet = np.column_stack([1e-4 * np.sin(2 * np.pi * 300.0 * t), 1e-4 * np.sin(2 * np.pi * 300.0 * t)])
    normal = np.column_stack([0.12 * np.sin(2 * np.pi * 220.0 * t) + 0.06 * np.sin(2 * np.pi * 880.0 * t),
                              0.10 * np.sin(2 * np.pi * 330.0 * t) + 0.05 * np.sin(2 * np.pi * 1100.0 * t)])
    dynamic = normal.copy()
    dynamic[: sr // 2] *= 1e-4  # Half-second quiet intro that crosses -70 LUFS gate after boost

    for sig in (silent, short, quiet, normal, dynamic):
        ref = _reference_k_weighted_lufs(sig, sr=sr)
        vec = _k_weighted_lufs(sig, sr=sr)
        assert abs(vec - ref) < 1e-9

    # 2. Analytical post-gain re-gating in mix_quartet (no soft clipping -> 1 _k_weighted_lufs call)
    for sig in (quiet, normal, dynamic):
        with patch.object(mixer, "_k_weighted_lufs", wraps=mixer._k_weighted_lufs) as spy_lufs:
            out, rep = mix_quartet([StereoStem("sig", sig, 0.0, 0.1, 5.0)], target_lufs=-18.0, ceiling_dbfs=-1.0)
            assert spy_lufs.call_count == 1
        assert rep is not None
        ref_lufs = _reference_k_weighted_lufs(out, sr=sr)
        assert abs(rep.lufs_integrated - round(ref_lufs, 2)) == 0.0
        assert abs(analyze_stereo(out, sr=sr).lufs_integrated - rep.lufs_integrated) == 0.0

    # 3. Soft-clipped signal: np.any(over) triggers -> fallback runs full _k_weighted_lufs (2 calls)
    spiky = normal * 0.05
    spiky[sr // 2 : sr // 2 + 200] = 0.95  # Sharp transient forces tanh soft-clipper after LUFS boost
    with patch.object(mixer, "_k_weighted_lufs", wraps=mixer._k_weighted_lufs) as spy_lufs:
        out_clip, rep_clip = mix_quartet([StereoStem("spiky", spiky, 0.0, 0.0, 0.0)], target_lufs=-14.0, ceiling_dbfs=-1.2)
        assert spy_lufs.call_count == 2
    assert rep_clip is not None
    ref_clip_lufs = _reference_k_weighted_lufs(out_clip, sr=sr)
    assert abs(rep_clip.lufs_integrated - round(ref_clip_lufs, 2)) == 0.0


def test_apply_vocal_midrange_duck_no_unused_csum_and_exact_output() -> None:
    """apply_vocal_midrange_duck has no unused csum allocation and matches reference ducking."""
    src = inspect.getsource(apply_vocal_midrange_duck)
    assert "\n    csum =" not in src

    stems = _make_synthetic_stems(dur_sec=1.0)
    ducked = apply_vocal_midrange_duck(stems["piano"], stems["vocal_a"], duck_db=-1.8, sr=SAMPLE_RATE)

    # Independent reference computation
    comp = stems["piano"]
    voc = stems["vocal_a"]
    n = comp.shape[0]
    v_mono = 0.5 * (np.abs(voc[:, 0]) + np.abs(voc[:, 1]))
    win = max(16, int(round(0.080 * SAMPLE_RATE)))
    padded = np.pad(v_mono, (win // 2, win - win // 2 - 1), mode="edge")
    p_csum = np.concatenate([[0.0], np.cumsum(padded)])
    env = (p_csum[win : win + n] - p_csum[:n]) / win
    act = np.clip((env / float(np.max(env)) - 0.12) / 0.55, 0.0, 1.0)
    mid_bp = butter(2, [250.0, 2500.0], btype="bandpass", fs=SAMPLE_RATE, output="sos")
    max_cut = 1.0 - (10.0 ** (-1.8 / 20.0))
    ref = comp.copy()
    for ch in (0, 1):
        ref[:, ch] -= (max_cut * act) * sosfilt(mid_bp, ref[:, ch])

    assert float(np.max(np.abs(ducked - ref))) == 0.0


@dataclass
class _FakeTheme:
    slug: str
    title: str
    composer: str
    seed: int


@dataclass
class _FakePreset:
    preset_id: str
    style: str
    bpm: float
    swing_scale: float
    seed: int = 42


def _make_fake_arrangement(
    *,
    preset_id: str,
    style: str,
    dur: float,
    with_horns: bool,
    vocal_windows: list[dict[str, object]],
) -> SimpleNamespace:
    note = SimpleNamespace(start_sec=0.1, duration_sec=0.4, midi=60, velocity=80)
    return SimpleNamespace(
        theme=_FakeTheme(slug="test-session", title="Test", composer="Test", seed=42),
        preset=_FakePreset(preset_id=preset_id, style=style, bpm=120.0, swing_scale=0.6),
        sections=[],
        metrics=SimpleNamespace(to_dict=lambda: {}),
        total_duration_sec=dur,
        piano_solo_timed=[note],
        comp_timed=[note],
        bass_accompany_timed=[note],
        bass_solo_timed=[note],
        drums_timed=[note],
        trumpet_timed=[note] if with_horns else [],
        tenor_sax_timed=[note] if with_horns else [],
        vocal_windows=vocal_windows,
        piano_only_midi_bytes=lambda: b"MThd",
        quartet_midi_bytes=lambda: b"MThd",
    )


def test_call_count_regressions_themed_sessions_and_render_session(tmp_path: Path) -> None:
    """Verify exact reverb and LUFS call counts across Session 008, non-vocal, Session 009, no-stems, and render_session."""
    dur = 1.2
    stems = _make_synthetic_stems(dur_sec=dur)

    class _FakeSampler:
        def render(self, notes, total_dur, warmth_tilt_hz=8400.0):
            return stems["piano"].copy()

    class _FakeHornSampler:
        pass

    class _FakeVocalSynth:
        def synthesize_cue(self, spec, **kwargs):
            clip = stems["vocal_a"][: SAMPLE_RATE // 3].copy()
            rec = SimpleNamespace(
                wav_start_sec=0.1,
                wav_end_sec=0.4,
                to_dict=lambda: {"cue_id": spec.cue_id},
            )
            return clip, rec

    def _run_themed(
        *,
        out_name: str,
        preset_id: str,
        with_horns: bool,
        with_vocals: bool,
        write_stems: bool,
    ) -> tuple[int, int]:
        vocal_windows = (
            [
                {"cue_id": "v1", "archetype": "celeste-ribbon", "text": "a", "window_start_sec": 0.1, "window_end_sec": 0.4, "chord_root_pc": 0, "chord_quality": "maj7"},
                {"cue_id": "v2", "archetype": "carbon-keys", "text": "b", "window_start_sec": 0.5, "window_end_sec": 0.8, "chord_root_pc": 0, "chord_quality": "maj7"},
            ]
            if with_vocals
            else []
        )
        fake_arr = _make_fake_arrangement(
            preset_id=preset_id,
            style="modal_ballad",
            dur=dur,
            with_horns=with_horns,
            vocal_windows=vocal_windows,
        )
        with (
            patch.object(cli, "compose_full_arrangement", return_value=fake_arr),
            patch.object(cli, "SalamanderGrandSampler", _FakeSampler),
            patch.object(cli, "HornSectionSampler", _FakeHornSampler),
            patch.object(cli, "JazzVocalSynthesizer", _FakeVocalSynth),
            patch.object(cli, "render_warm_pad", return_value=stems["pad"].copy()),
            patch.object(cli, "render_hammond_b3", return_value=stems["pad"].copy()),
            patch.object(cli, "render_jazz_trumpet", return_value=stems["trumpet"].copy()),
            patch.object(cli, "render_tenor_sax", return_value=stems["tenor_sax"].copy()),
            patch.object(cli, "render_upright_bass", return_value=stems["bass"].copy()),
            patch.object(cli, "render_brushed_drums", return_value=stems["drums"].copy()),
            patch.object(cli, "_encode_mp3", return_value=False),
            patch.object(mixer, "apply_jazz_club_reverb", wraps=mixer.apply_jazz_club_reverb) as spy_rev,
            patch.object(mixer, "_k_weighted_lufs", wraps=mixer._k_weighted_lufs) as spy_lufs,
        ):
            cli.render_themed_session("008", tmp_path / out_name, with_vocals=with_vocals, write_stems=write_stems)
            return spy_rev.call_count, spy_lufs.call_count

    # 1. Full Session 008 topology (7 stems + 3 masters, lead vocal ducking, rt60=0.78): 10 -> 8 reverb, 20 -> <=10 LUFS
    rev_008, lufs_008 = _run_themed(
        out_name="s008",
        preset_id="wake_up_quintet",
        with_horns=True,
        with_vocals=True,
        write_stems=True,
    )
    assert rev_008 == 8
    assert lufs_008 <= 10

    # 2. Non-vocal themed session (4 stems + 3 masters, rt60=0.78): 7 -> 4 reverb, 14 -> <=7 LUFS
    rev_001, lufs_001 = _run_themed(
        out_name="s001",
        preset_id="modal_ballad",
        with_horns=False,
        with_vocals=False,
        write_stems=True,
    )
    assert rev_001 == 4
    assert lufs_001 <= 7

    # 3. Session 009 differing mix_rt60=0.82 (6 stems at 0.78 + 3 masters at 0.82): never exceeds baseline (9), saves 1 via sub-bus
    rev_009, lufs_009 = _run_themed(
        out_name="s009",
        preset_id="amber_on_the_ledger",
        with_horns=True,
        with_vocals=False,
        write_stems=True,
    )
    assert rev_009 == 8  # 6 stems + 2 masters (master_studio reuses master_instrumental sub-bus)
    assert lufs_009 <= 9

    # 4. write_stems=False: sub-bus reuse without per-stem splitting (3 -> 2 reverb calls)
    rev_nostems, lufs_nostems = _run_themed(
        out_name="nostems",
        preset_id="modal_ballad",
        with_horns=False,
        with_vocals=False,
        write_stems=False,
    )
    assert rev_nostems == 2
    assert lufs_nostems <= 3

    # 5. render_session (mix_trio + mix_trio_pad): no per-stem splitting (2 reverb calls), compute_report=False on pad (<=2 LUFS)
    note = SimpleNamespace(start_sec=0.1, duration_sec=0.4, midi=60, velocity=80)
    fake_take = SimpleNamespace(
        preset=_FakePreset(preset_id="modal_ballad", style="modal_ballad", bpm=120.0, swing_scale=0.6, seed=42),
        metrics=SimpleNamespace(to_dict=lambda: {}),
        total_duration_sec=dur,
        solo_timed=[note],
        comp_timed=[note],
        bass_timed=[note],
        drums_timed=[note],
        piano_only_midi_bytes=lambda: b"MThd",
        quartet_midi_bytes=lambda: b"MThd",
    )
    with (
        patch.object(cli, "improvise_jazz", return_value=fake_take),
        patch.object(cli, "SalamanderGrandSampler", _FakeSampler),
        patch.object(cli, "render_warm_pad", return_value=stems["pad"].copy()),
        patch.object(cli, "render_upright_bass", return_value=stems["bass"].copy()),
        patch.object(cli, "render_brushed_drums", return_value=stems["drums"].copy()),
        patch.object(cli, "_encode_mp3", return_value=False),
        patch.object(mixer, "apply_jazz_club_reverb", wraps=mixer.apply_jazz_club_reverb) as spy_rev,
        patch.object(mixer, "_k_weighted_lufs", wraps=mixer._k_weighted_lufs) as spy_lufs,
    ):
        cli.render_session("modal_ballad", tmp_path / "short_session", include_pad_ab=True)
        assert spy_rev.call_count == 2
        assert spy_lufs.call_count <= 2
