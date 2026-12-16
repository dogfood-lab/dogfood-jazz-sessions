"""Tests for vocal_critic (Pre-GPU preflight, zero-bias-subtraction pitch truth, anti-EKG flow,
backing consonance, 5-pillar Eyes+Ears scoring, visual SVG sheet, and real CLI entrypoint).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np
import pytest

from vocal_critic import (
    audit_score_preflight,
    audit_vocal_performance,
    compute_backing_consonance_and_mode,
    compute_flow_and_timbre_tells,
    compute_uncorrected_pitch_truth,
    detect_key_mode_from_text,
    extract_f0_yin_10ms,
    score_five_pillars,
)


def _write_pcm16_wav(path: Path, mono: np.ndarray, sr: int = 44_100) -> None:
    clipped = np.clip(mono, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _synth_sung_wav(notes: list[tuple[float, float, int]], total_sec: float, sr: int = 44_100,
                    detune_cents: float = 0.0, vib_cents: float = 34.0, noise_level: float = 0.0) -> np.ndarray:
    """Synthesize realistic harmonic vocal test tones (20 glottal harmonics + onset scoop + vibrato + >10 kHz air)."""
    n_tot = int(round(total_sec * sr))
    out = np.zeros(n_tot, dtype=np.float64)
    rng = np.random.default_rng(42)
    for st, dur, midi in notes:
        ia = int(round(st * sr))
        n = int(round(dur * sr))
        ib = min(n_tot, ia + n)
        if ib <= ia:
            continue
        t = np.arange(ib - ia, dtype=np.float64) / sr
        f0 = 440.0 * (2.0 ** (((midi - 69.0) * 100.0 + detune_cents) / 1200.0))
        # Natural gospel onset scoop (-140c -> 0c over first 120 ms on held notes) + blooming vibrato
        scoop = (-140.0 * np.exp(-t / 0.055)) if dur >= 0.50 else 0.0
        vib_env = np.clip((t - 0.14) / 0.16, 0.0, 1.0)
        inst_f = f0 * (2.0 ** ((scoop + vib_cents * vib_env * np.sin(2.0 * math.pi * 5.4 * t)) / 1200.0))
        ph = 2.0 * math.pi * np.cumsum(inst_f) / sr
        sig = np.zeros_like(t)
        # Glottal harmonic comb up to ~7 kHz with warm vowel formant rolloff (keeps 2-7 kHz harmonic, low SFM)
        for k in range(1, 24):
            fk = k * f0
            if fk > 7500.0:
                break
            amp = (1.0 / (k ** 1.15)) * (1.0 + 0.8 * math.exp(-((fk - 2700.0) / 650.0) ** 2))
            sig += amp * np.sin(k * ph)
        sig /= max(1e-6, float(np.max(np.abs(sig))))
        # High-frequency breath air strictly above 10 kHz (two-step diff high-pass)
        raw_air = rng.standard_normal(len(t) + 2)
        hi_air = (raw_air[2:] - 2.0 * raw_air[1:-1] + raw_air[:-2]) * 0.020
        env = np.minimum(1.0, t / 0.025) * np.minimum(1.0, (t[-1] - t + 1e-6) / 0.035)
        out[ia:ib] += (sig + hi_air) * env * 0.48
    if noise_level > 0.0:
        out += rng.standard_normal(n_tot) * noise_level
    return out


def _synth_chord_backing(chords: list[tuple[float, float, list[int]]], total_sec: float, sr: int = 44_100) -> np.ndarray:
    n_tot = int(round(total_sec * sr))
    out = np.zeros(n_tot, dtype=np.float64)
    for st, dur, midis in chords:
        ia = int(round(st * sr))
        ib = min(n_tot, ia + int(round(dur * sr)))
        if ib <= ia:
            continue
        t = np.arange(ib - ia, dtype=np.float64) / sr
        env = np.minimum(1.0, t / 0.02) * np.exp(-t / max(0.8, dur * 0.9))
        for m in midis:
            f = 440.0 * (2.0 ** ((m - 69.0) / 12.0))
            out[ia:ib] += (0.22 * np.sin(2.0 * math.pi * f * t) + 0.08 * np.sin(4.0 * math.pi * f * t)) * env
    return out


def test_preflight_passes_breathing_v2_score() -> None:
    score = {
        "title": "Breathing Soul Standard",
        "key": "Dm9 -> Gm9 -> C13 -> Fmaj9",
        "total_sec": 14.0,
        "phrases": [
            {
                "pid": "V1", "singer": "solomon", "role": "solo",
                "start_sec": 1.0, "end_sec": 5.5,
                "lyrics": "Stay where the warm light falls",
                "sembridge_notes": [
                    {"text": "stay", "pitch": 60, "duration": 1.25, "note_type": 2},
                    {"text": "where", "pitch": 58, "duration": 0.275, "note_type": 2},
                    {"text": "the", "pitch": 55, "duration": 0.25, "note_type": 2},
                    {"text": "warm", "pitch": 62, "duration": 0.95, "note_type": 2},
                    {"text": "light", "pitch": 60, "duration": 0.425, "note_type": 2},
                    {"text": "falls", "pitch": 55, "duration": 1.35, "note_type": 2},
                ],
            },
            {
                "pid": "V2", "singer": "celeste", "role": "solo",
                "start_sec": 7.0, "end_sec": 11.4,
                "lyrics": "Hold on through the night",
                "sembridge_notes": [
                    {"text": "hold", "pitch": 60, "duration": 0.95, "note_type": 2},
                    {"text": "on", "pitch": 63, "duration": 1.05, "note_type": 2},
                    {"text": "through", "pitch": 61, "duration": 0.275, "note_type": 2},
                    {"text": "the", "pitch": 63, "duration": 0.25, "note_type": 2},
                    {"text": "night", "pitch": 65, "duration": 1.45, "note_type": 2},
                ],
            },
        ],
    }
    rep = audit_score_preflight(score)
    assert rep.verdict == "PASS"
    assert rep.key_mode == "minor_blues"
    assert rep.score_0_100 >= 95.0
    assert rep.metrics["mean_syl_per_phrase"] <= 6.0


def test_preflight_catches_cramped_major_and_harmony_clash() -> None:
    cramped_notes = [{"text": f"w{i}", "pitch": 60 + (i % 3), "duration": 0.35, "note_type": 2} for i in range(11)]
    clash_harm = [{"text": f"w{i}", "pitch": 61 + (i % 3), "duration": 0.35, "note_type": 2} for i in range(11)]
    score = {
        "title": "Cramped Clashing Duet",
        "key": "F Major",
        "total_sec": 10.0,
        "phrases": [
            {"pid": "P1", "singer": "celeste", "role": "harmony_lead", "start_sec": 0.5, "end_sec": 4.35, "sembridge_notes": cramped_notes},
            {"pid": "P1_h", "singer": "solomon", "role": "harmony_support", "harmony_of": "P1", "start_sec": 0.5, "end_sec": 4.35, "sembridge_notes": clash_harm},
        ],
    }
    rep = audit_score_preflight(score)
    codes = {i.code for i in rep.issues}
    assert rep.verdict == "FAIL"
    assert rep.key_mode == "major"
    assert "CRAMPED_SYLLABLE_DENSITY" in codes
    assert "MONOTONE_RHYTHM" in codes
    assert "HARMONY_INTERVAL_CLASH" in codes


def test_zero_bias_subtraction_catches_75c_flat_major_singing(tmp_path: Path) -> None:
    """Proves vocal_critic NEVER hides -75c flat singing behind bias-subtracted NARPA."""
    notes = [
        (0.50, 0.20, 57),  # quick swung pickup A3
        (0.72, 1.10, 60),  # held C4
        (1.86, 0.19, 62),  # quick pickup D4
        (2.08, 0.19, 60),  # quick pickup C4
        (2.30, 1.15, 62),  # held D4
        (3.50, 0.19, 64),  # quick pickup E4
        (3.72, 1.35, 65),  # held F4
    ]
    score = {
        "title": "F Major Intonation Test",
        "key": "F Major",
        "total_sec": 6.0,
        "phrases": [{
            "pid": "P1", "singer": "solomon", "role": "solo", "start_sec": 0.5, "end_sec": 5.07,
            "sembridge_notes": [
                {"text": "oh", "pitch": 57, "duration": 0.20, "note_type": 2},
                {"text": "warm", "pitch": 60, "duration": 1.10, "note_type": 2},
                {"text": "the", "pitch": 62, "duration": 0.19, "note_type": 2},
                {"text": "bright", "pitch": 60, "duration": 0.19, "note_type": 2},
                {"text": "sun", "pitch": 62, "duration": 1.15, "note_type": 2},
                {"text": "shines", "pitch": 64, "duration": 0.19, "note_type": 2},
                {"text": "now", "pitch": 65, "duration": 1.35, "note_type": 2},
            ],
        }],
    }
    backing = _synth_chord_backing([(0.0, 6.0, [41, 45, 48, 53, 57, 60])], 6.0)
    voc_intune = _synth_sung_wav(notes, 6.0, detune_cents=0.0, vib_cents=34.0)
    voc_flat75 = _synth_sung_wav(notes, 6.0, detune_cents=-75.0, vib_cents=34.0)

    p_back = tmp_path / "backing.wav"
    p_good = tmp_path / "good.wav"
    p_flat = tmp_path / "flat75.wav"
    _write_pcm16_wav(p_back, backing)
    _write_pcm16_wav(p_good, voc_intune)
    _write_pcm16_wav(p_flat, voc_flat75)

    svg_good = tmp_path / "good.svg"
    rep_good = audit_vocal_performance(
        vocal_wav=p_good, backing_wav=p_back, score=score, out_svg=svg_good, use_fcpe=False,
    )
    rep_flat = audit_vocal_performance(
        vocal_wav=p_flat, backing_wav=p_back, score=score, use_fcpe=False,
    )

    assert abs(rep_good.metrics["abs_median_c"]) < 15.0
    assert rep_good.metrics["abs_arpa_25c"] >= 85.0
    assert rep_good.verdict == "PASS"
    assert svg_good.exists() and "<polyline" in svg_good.read_text(encoding="utf-8")

    # The -75c flat take MUST be caught as MAJOR_OUT_OF_TUNE and FAIL!
    assert rep_flat.metrics["abs_median_c"] < -55.0
    assert "MAJOR_OUT_OF_TUNE" in rep_flat.flags
    assert rep_flat.verdict == "FAIL"
    assert rep_flat.score_0_100 < rep_good.score_0_100 - 20.0


def test_key_mode_detection() -> None:
    assert detect_key_mode_from_text("F Major / D minor") == "major"
    assert detect_key_mode_from_text("Dm9 -> Gm9 -> C13 -> Fmaj9") == "minor_blues"
    assert detect_key_mode_from_text("Fm9 -> Bbm7 -> Eb13 -> Abmaj9") == "minor_blues"
    assert detect_key_mode_from_text("Bbmaj9 Gospel Ballad") == "major"


def test_five_pillar_scoring_catches_metallic_and_robotic_ears() -> None:
    clean_phys = {
        "plateau_frac": 0.72, "vibrato_ribbon_std_c": 24.0, "ekg_spike_rate": 1.1,
        "mean_syl_per_phrase": 7.2, "abs_median_c": -12.0, "abs_mae_c": 22.0,
        "abs_sour_gt55c": 5.0, "interval_corr": 0.96, "air_db": -19.0, "sfm_2_7k": 0.03,
    }
    score_ok, verd_ok, _, flags_ok, _ = score_five_pillars(
        physics=clean_phys, key_mode="minor_blues", assembled_per_pct=1.0,
        ear={"available": True, "pair_logodds": 0.08, "q_natural": 1.25, "q_clean": -0.90},
        clap={"available": True, "zs_voc": -0.22},
        eye={"available": True, "parsed": True, "overall": 5.5},
    )
    assert verd_ok == "PASS" and score_ok >= 80.0 and flags_ok == []

    score_met, verd_met, _, flags_met, _ = score_five_pillars(
        physics=clean_phys, key_mode="minor_blues", assembled_per_pct=1.0,
        ear={"available": True, "pair_logodds": -0.06, "q_natural": -0.10, "q_clean": -1.94},
        clap={"available": True, "zs_voc": -0.45},
        eye={"available": True, "parsed": True, "overall": 3.0},
    )
    assert verd_met == "FAIL"
    assert "METALLIC_ARTIFACT" in flags_met
    assert "EAR_ROBOTIC_OR_WEAK" in flags_met
    assert score_met < 55.0


def test_cli_preflight_and_audit_real_entrypoint(tmp_path: Path) -> None:
    """Real subprocess boundary proof invoking `python -m vocal_critic preflight` and `audit`."""
    score = {
        "title": "CLI Smoke Test",
        "key": "Dm9",
        "total_sec": 6.0,
        "phrases": [{
            "pid": "P1", "singer": "solomon", "role": "solo", "start_sec": 0.5, "end_sec": 4.95,
            "sembridge_notes": [
                {"text": "stay", "pitch": 60, "duration": 1.20, "note_type": 2},
                {"text": "where", "pitch": 58, "duration": 0.20, "note_type": 2},
                {"text": "the", "pitch": 55, "duration": 0.19, "note_type": 2},
                {"text": "warm", "pitch": 62, "duration": 1.05, "note_type": 2},
                {"text": "light", "pitch": 60, "duration": 0.21, "note_type": 2},
                {"text": "falls", "pitch": 57, "duration": 1.35, "note_type": 2},
            ],
        }],
    }
    p_sc = tmp_path / "score.json"
    p_sc.write_text(json.dumps(score), encoding="utf-8")
    p_voc = tmp_path / "voc.wav"
    _write_pcm16_wav(
        p_voc,
        _synth_sung_wav(
            [(0.50, 1.20, 60), (1.72, 0.20, 58), (1.94, 0.19, 55), (2.16, 1.05, 62), (3.24, 0.21, 60), (3.48, 1.35, 57)],
            6.0, vib_cents=34.0,
        ),
    )

    env_path = str(Path(__file__).resolve().parents[1] / "src")
    res_pre = subprocess.run(
        [sys.executable, "-m", "vocal_critic", "preflight", "--score", str(p_sc)],
        capture_output=True, text=True, stdin=subprocess.DEVNULL,
        env={**dict(__import__("os").environ), "PYTHONPATH": env_path},
        timeout=30,
    )
    assert res_pre.returncode == 0, res_pre.stderr
    pre_d = json.loads(res_pre.stdout)
    assert pre_d["verdict"] == "PASS"

    p_svg = tmp_path / "out.svg"
    res_aud = subprocess.run(
        [sys.executable, "-m", "vocal_critic", "audit", "--vocal", str(p_voc), "--score", str(p_sc), "--svg", str(p_svg), "--no-fcpe"],
        capture_output=True, text=True, stdin=subprocess.DEVNULL,
        env={**dict(__import__("os").environ), "PYTHONPATH": env_path},
        timeout=60,
    )
    assert res_aud.returncode == 0, res_aud.stderr
    aud_d = json.loads(res_aud.stdout)
    assert aud_d["verdict"] == "PASS"
    assert p_svg.exists()


def test_preflight_catches_sustained_chord_melody_clash_and_passes_clean_dm9() -> None:
    """Reproduces the Jubilee v2 Db4-over-Fmaj9 semitone clash and confirms clean Dm9 passes."""
    clashing_score = {
        "title": "Chord Clash Regression",
        "key": "F Major",
        "total_sec": 8.0,
        "chords": [
            {"start_sec": 0.0, "end_sec": 4.0, "name": "Bbm6"},
            {"start_sec": 4.0, "end_sec": 8.0, "name": "Fmaj9"},
        ],
        "phrases": [{
            "pid": "BR_2", "singer": "celeste", "role": "solo", "start_sec": 4.0, "end_sec": 7.6,
            "sembridge_notes": [
                {"text": "through", "pitch": 58, "duration": 0.28, "note_type": 2},
                {"text": "rain", "pitch": 61, "duration": 1.15, "note_type": 2},  # Db4 against Fmaj9 (C)!
                {"text": "and", "pitch": 60, "duration": 0.25, "note_type": 2},
                {"text": "heavy", "pitch": 61, "duration": 0.50, "note_type": 2},
                {"text": "stone", "pitch": 57, "duration": 1.42, "note_type": 2},
            ],
        }],
    }
    rep_bad = audit_score_preflight(clashing_score)
    assert rep_bad.verdict == "FAIL"
    assert rep_bad.metrics["severe_chord_clashes"] >= 2
    assert any(i.code == "CHORD_MELODY_CLASH" and i.severity == "FAIL" for i in rep_bad.issues)

    clean_dm9 = {
        "title": "Clean Dm9 Soul",
        "key": "Dm9 -> Gm9 -> C13 -> Fmaj9",
        "total_sec": 8.0,
        "chords": [
            {"start_sec": 0.0, "end_sec": 4.0, "name": "Dm9"},
            {"start_sec": 4.0, "end_sec": 8.0, "name": "Gm9"},
        ],
        "phrases": [{
            "pid": "V1", "singer": "solomon", "role": "solo", "start_sec": 0.9, "end_sec": 5.28,
            "sembridge_notes": [
                {"text": "fog", "pitch": 53, "duration": 0.95, "note_type": 2},    # F3 (b3 of Dm9)
                {"text": "rolls", "pitch": 55, "duration": 0.28, "note_type": 2},
                {"text": "on", "pitch": 57, "duration": 0.25, "note_type": 2},     # A3 (5 of Dm9)
                {"text": "the", "pitch": 60, "duration": 0.25, "note_type": 2},    # C4 (b7 of Dm9)
                {"text": "wharf", "pitch": 57, "duration": 1.40, "note_type": 2},  # A3 (5 of Dm9, 9 of Gm9)
                {"text": "tonight", "pitch": 58, "duration": 1.25, "note_type": 2},  # Bb3 starts at 4.03s -> Gm9!
            ],
        }],
    }
    rep_ok = audit_score_preflight(clean_dm9)
    assert rep_ok.verdict == "PASS"
    assert rep_ok.metrics["chord_clashes"] == 0
    assert rep_ok.metrics["severe_chord_clashes"] == 0


def test_five_pillar_v2_catches_cancelled_major_mae_derailed_siren_and_chord_clash() -> None:
    """Verifies all 4 Jubilee v2 blind-spot fixes and hard-veto <=59.9 score cap."""
    base = {
        "plateau_frac": 0.72, "vibrato_ribbon_std_c": 24.0, "ekg_spike_rate": 1.1,
        "mean_syl_per_phrase": 6.0, "abs_median_c": -2.0, "abs_mae_c": 18.0,
        "abs_sour_gt55c": 4.0, "interval_corr": 0.97, "air_db": -19.0, "sfm_2_7k": 0.03,
        "broken_phrase_count": 0,
    }
    # 1. Cancelled +/- errors in Major (median -2c, MAE 41c!)
    sc, verd, _, fl, _ = score_five_pillars(physics={**base, "abs_mae_c": 41.0}, key_mode="major")
    assert verd == "FAIL" and "MAJOR_OUT_OF_TUNE" in fl and sc <= 59.9

    # 2. Derailed melody tracking (interval_corr = 0.37)
    sc, verd, _, fl, _ = score_five_pillars(physics={**base, "interval_corr": 0.37}, key_mode="minor_blues")
    assert verd == "FAIL" and "MELODY_DERAILED" in fl and sc <= 59.9

    # 3. Excessive siren vibrato wobble (45.5c)
    sc, verd, _, fl, _ = score_five_pillars(physics={**base, "vibrato_ribbon_std_c": 45.5}, key_mode="minor_blues")
    assert verd == "FAIL" and "SIREN_VIBRATO" in fl and sc <= 59.9

    # 4. Severe score-vs-chord minor-2nd clash propagated from preflight
    sc, verd, _, fl, _ = score_five_pillars(physics=base, key_mode="major", severe_chord_clashes=2)
    assert verd == "FAIL" and "HARMONIC_CLASH" in fl and sc <= 59.9

    # 5. Pairwise A/B loss vs studio champion (-0.094)
    sc, verd, _, fl, _ = score_five_pillars(
        physics=base, key_mode="minor_blues",
        ear={"available": True, "pair_logodds": -0.094, "q_natural": 1.25, "q_clean": -0.56},
    )
    assert "EAR_ROBOTIC_OR_WEAK" in fl
