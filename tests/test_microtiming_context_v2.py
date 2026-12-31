"""Tests for context_v2 microtiming, performed events, and 001-009 MIDI determinism."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from jazz_improv.arrangement import compose_full_arrangement
from jazz_improv.harmony_viterbi import SymbolicNote
from jazz_improv.melody_ir import SoloNoteEvent
from jazz_improv.microtiming import (
    PerformedNote,
    apply_rhythm_microtiming,
    apply_solo_microtiming_and_dynamics,
    kth_offbeat_shift_ms,
    performed_notes_to_timed,
    to_midi_notes,
)
from jazz_improv.prng import Mulberry32


def test_offbeat_swing_boundary_around_035_decoupled_from_release() -> None:
    """In context_v2, a .28-beat stab and .36-beat stab on beat 0.5 share swung onset."""
    bpm, k_swing = 156.0, 0.75
    dt_sec = kth_offbeat_shift_ms(bpm, k_swing) / 1000.0
    nom_sec = 0.5 * (60.0 / bpm)

    short_stab = [SymbolicNote(0.5, 0.28, 72, 80, "planing_stab", 0)]
    long_stab = [SymbolicNote(0.5, 0.36, 72, 80, "planing_stab", 0)]

    # Legacy skips swing below 0.35 beats, creating an onset cliff between 0.28 and 0.36
    leg_short = apply_rhythm_microtiming(short_stab, bpm, k_swing, Mulberry32(42), timing_profile="legacy")[0]
    leg_long = apply_rhythm_microtiming(long_stab, bpm, k_swing, Mulberry32(42), timing_profile="legacy")[0]
    assert leg_long.start_sec - leg_short.start_sec == pytest.approx(dt_sec, abs=1e-6)

    # context_v2 swings both onsets identically while keeping short vs longer release lengths
    v2_short = apply_rhythm_microtiming(short_stab, bpm, k_swing, Mulberry32(42), timing_profile="context_v2")[0]
    v2_long = apply_rhythm_microtiming(long_stab, bpm, k_swing, Mulberry32(42), timing_profile="context_v2")[0]

    assert v2_short.start_sec == pytest.approx(v2_long.start_sec, abs=1e-9)
    assert abs(v2_short.start_sec - (nom_sec + dt_sec)) <= 0.005  # within +-5 ms jitter clamp
    assert v2_short.duration_sec == pytest.approx(0.28 * (60.0 / bpm), abs=1e-6)
    assert v2_long.duration_sec == pytest.approx(0.36 * (60.0 / bpm), abs=1e-6)


def test_comp_grip_attack_order_and_total_spread_invariance() -> None:
    """Shared grip jitter guarantees monotonic bottom-to-top attacks and exact spread across seeds."""
    bpm, k_swing = 156.0, 0.75
    cushion = [
        SymbolicNote(0.0, 0.92, 56, 63, "comp_cushion", 0),
        SymbolicNote(0.0, 0.92, 60, 66, "comp_cushion", 0),
        SymbolicNote(0.0, 0.92, 61, 68, "comp_cushion", 0),
        SymbolicNote(0.0, 0.92, 65, 65, "comp_cushion", 0),
    ]
    planing_triad = [
        SymbolicNote(0.5, 0.28, 69, 80, "planing_stab", 0),
        SymbolicNote(0.5, 0.28, 72, 84, "planing_stab", 0),
        SymbolicNote(0.5, 0.28, 77, 93, "planing_stab", 0),
    ]

    for seed in range(1, 201):
        c_timed = apply_rhythm_microtiming(
            cushion, bpm, k_swing, Mulberry32(seed), timing_profile="context_v2"
        )
        onsets_ms = [e.start_sec * 1000.0 for e in c_timed]
        assert onsets_ms == sorted(onsets_ms), f"Attack order inverted on seed {seed}"
        # 4 voices @ 2.0 ms/voice -> 0, 2, 4, 6 ms => 6.0 ms total spread
        assert (onsets_ms[-1] - onsets_ms[0]) == pytest.approx(6.0, abs=1e-6)
        assert [round(t - onsets_ms[0], 4) for t in onsets_ms] == [0.0, 2.0, 4.0, 6.0]

        p_timed = apply_rhythm_microtiming(
            planing_triad, bpm, k_swing, Mulberry32(seed), timing_profile="context_v2"
        )
        p_onsets_ms = [e.start_sec * 1000.0 for e in p_timed]
        assert (p_onsets_ms[-1] - p_onsets_ms[0]) == pytest.approx(0.0, abs=1e-6)


def test_performed_events_unchanged_grace_crush_and_bar19_button_relocation() -> None:
    """Performed .64 events, simultaneous E5/F5 grace crush, and bar 15->19 button stay exact."""
    bpm, ppqn = 156.0, 480
    beat_sec = 60.0 / bpm

    def one_based_to_performed(bar: int, beat: float, dur: float, midi: int, vel: int) -> PerformedNote:
        return PerformedNote(
            start_beat=(bar - 1) * 4.0 + (beat - 1.0),
            duration_beat=dur,
            midi=midi,
            velocity=vel,
        )

    # Bar 11 beat 1.64 Monk blues grace crush + Bar 15 -> Bar 19 Bbm6/9 button
    raw_button_bar15 = [(15, 1.01, 0.65, m, v) for m, v in ((55, 78), (61, 84), (65, 82), (72, 89))]
    relocated_bar19 = [(19, beat, dur, m, v) for _, beat, dur, m, v in raw_button_bar15]

    notes = [
        one_based_to_performed(11, 1.64, 0.15, 76, 72),  # E5 grace crush (57.69 ms)
        one_based_to_performed(11, 1.64, 0.68, 77, 88),  # F5 sustained lead (261.54 ms)
        *[one_based_to_performed(*ev) for ev in relocated_bar19],
    ]
    timed = performed_notes_to_timed(notes, bpm=bpm, ppqn=ppqn)
    midi_notes = to_midi_notes(timed)

    # Grace crush is neither clipped nor stretched to the 65 ms generated-solo floor
    e5, f5 = timed[0], timed[1]
    assert e5.start_sec == pytest.approx(f5.start_sec, abs=1e-12)
    assert e5.duration_sec == pytest.approx(0.15 * beat_sec, abs=1e-9)
    assert f5.duration_sec == pytest.approx(0.68 * beat_sec, abs=1e-9)
    assert (e5.velocity, f5.velocity) == (72, 88)

    # Button moved 4 bars later (+16 beats) with identical intra-bar beat, gate, and velocity,
    # and MIDI ticks match DSP seconds within 0.5 tick.
    ms_per_tick_sec = beat_sec / ppqn
    for idx, (_, beat, dur, m, v) in enumerate(raw_button_bar15):
        ev = timed[2 + idx]
        mn = midi_notes[2 + idx]
        expected_sec = (18 * 4.0 + (beat - 1.0)) * beat_sec
        assert ev.start_sec == pytest.approx(expected_sec, abs=1e-9)
        assert ev.duration_sec == pytest.approx(dur * beat_sec, abs=1e-9)
        assert (ev.midi, ev.velocity) == (m, v)
        assert (mn.pitch, mn.velocity) == (m, v)
        assert abs(mn.start_tick * ms_per_tick_sec - ev.start_sec) <= 0.5 * ms_per_tick_sec


def compute_legacy_midi_sha256_manifest() -> dict[str, dict[str, str]]:
    """Compute deterministic SHA-256 hashes for seeded 001..009 SMF-1 outputs."""
    manifest: dict[str, dict[str, str]] = {}
    for key in ("001", "002", "003", "004", "005", "006", "007", "008", "009"):
        arr = compose_full_arrangement(key)
        manifest[key] = {
            "piano_sha256": hashlib.sha256(arr.piano_only_midi_bytes()).hexdigest(),
            "quartet_sha256": hashlib.sha256(arr.quartet_midi_bytes()).hexdigest(),
        }
    return manifest


def test_legacy_001_009_midi_matches_baseline() -> None:
    """The fixture was frozen from the clean 72d7d2b checkout."""
    snap = Path(__file__).parent / "fixtures" / "legacy_001_009_midi_sha256.json"
    current = compute_legacy_midi_sha256_manifest()
    expected = json.loads(snap.read_text(encoding="utf-8"))
    assert current == expected


@pytest.mark.parametrize("neighbor", [None, 0.25, 0.75])
def test_generated_swing_respects_sixteenth_runs(neighbor: float | None) -> None:
    positions = sorted([0.5] + ([] if neighbor is None else [neighbor]))
    solo = [SoloNoteEvent(x, 0.28, 65, 0, 0, False, False, False, False, False, 0, False)
            for x in positions]
    comp = [SymbolicNote(x, 0.28, 65, 80, "comp_jab") for x in positions]
    target = positions.index(0.5)
    expected = kth_offbeat_shift_ms(156, 0.75) / 1000 if neighbor is None else 0.0
    solos = [apply_solo_microtiming_and_dynamics(
        solo, 156, swing, 0, Mulberry32(11), timing_profile="context_v2"
    )[target].start_sec for swing in (0.0, 0.75)]
    assert solos[1] - solos[0] == pytest.approx(expected)
    for kind in ("comp", "bass", "drums"):
        onsets = [apply_rhythm_microtiming(
            comp, 156, swing, Mulberry32(11), track_kind=kind, timing_profile="context_v2"
        )[target].start_sec for swing in (0.0, 0.75)]
        assert onsets[1] - onsets[0] == pytest.approx(expected)


@pytest.mark.parametrize("role, duration, spacing", [
    ("comp_jab", 0.92, 0), ("comp_hold", 0.40, 0), ("comp_hold", 0.41, 1),
    ("comp_hold", 0.75, 2), ("tutti_button", 0.65, 1),
])
def test_spacing_by_role_and_duration(role: str, duration: float, spacing: int) -> None:
    grip = [SymbolicNote(1, duration, p, 80, role) for p in (65, 61, 56, 60)]
    notes = apply_rhythm_microtiming(grip, 156, 0.75, Mulberry32(1), timing_profile="context_v2")
    assert [n.midi for n in notes] == [56, 60, 61, 65]
    assert [(n.start_sec - notes[0].start_sec)*1000 for n in notes] == pytest.approx(
        [0, spacing, 2*spacing, 3*spacing])


def test_mixed_grip_stays_together_and_bad_profile_fails() -> None:
    grip = [SymbolicNote(1, 0.92, p, 72, "comp_cushion") for p in (56, 60, 61)]
    grip.append(SymbolicNote(1, 0.28, 65, 80, "planing_stab"))
    notes = apply_rhythm_microtiming(grip, 156, 0.75, Mulberry32(42), timing_profile="context_v2")
    assert len({n.start_sec for n in notes}) == 1
    with pytest.raises(ValueError):
        apply_rhythm_microtiming(grip, 156, 0.75, Mulberry32(42), timing_profile="v2")
    with pytest.raises(ValueError):
        apply_rhythm_microtiming(grip, 156, 0.75, Mulberry32(42),
                                 timing_profile="context_v2", cushion_roll_ms=-1)


def test_performed_end_ticks_and_sub_millisecond_gate() -> None:
    a, b = performed_notes_to_timed(
        [PerformedNote(1.001, 0.301, 72, 51), PerformedNote(2.0, 0.001, 61, 72)], 156
    )
    assert a.start_tick + a.duration_tick == round(1.302 * 480)
    assert b.duration_sec == pytest.approx(0.001 * 60 / 156)
    assert b.duration_tick == 1
    for note in (PerformedNote(-1, 1, 60, 80), PerformedNote(0, 0, 60, 80),
                 PerformedNote(0, 1, 60, 0), PerformedNote(0, 1, 128, 80)):
        with pytest.raises(ValueError):
            performed_notes_to_timed([note], 156)


def test_exact_legacy_swing_threshold():
    def attack(gate, profile):
        notes = [SymbolicNote(.5, gate, 65, 73, "comp_jab")]
        return apply_rhythm_microtiming(notes, 156, .75, Mulberry32(9), timing_profile=profile)[0].start_sec

    assert attack(.35, "legacy") > attack(.349999, "legacy")
    assert attack(.35, "context_v2") == attack(.349999, "context_v2")
