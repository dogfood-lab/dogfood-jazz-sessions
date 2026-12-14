"""Layer 5: KTH Ensemble Swing Microtiming, WJD Soloist Downbeat Delay,
and Abesser/Frieler Bayesian Empirical Dynamic Accents & Articulation.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .harmony_viterbi import SymbolicNote
from .melody_ir import SoloNoteEvent
from .prng import Mulberry32
from .smf1 import MidiNote


def kth_grid_swing_ratio(bpm: float) -> float:
    """KTH Equation (1): drummer ride-cymbal swing ratio as linear function of tempo."""
    return max(1.0, -0.01 * bpm + 4.1019)


def kth_offbeat_shift_ms(bpm: float, k_swing: float = 0.75) -> float:
    """KTH Equation (2): swing-eligible offbeat eighth-note delay in milliseconds."""
    ioi_8th_ms = (60_000.0 / bpm) * 0.5
    sr = kth_grid_swing_ratio(bpm)
    return k_swing * ioi_8th_ms * ((sr - 1.0) / (sr + 1.0))


def kth_soloist_downbeat_delay_ms(bpm: float, k_solo: float = 1.0) -> float:
    """KTH Equation (5): tempo-proportional soloist downbeat-only lag in milliseconds."""
    return max(0.0, k_solo * (-0.0536 * bpm + 23.3))


def effective_grid_bur(bpm: float, k_swing: float = 0.75) -> float:
    """Realized rhythm-section beat-upbeat ratio after k_swing moderation."""
    ioi_8th_ms = (60_000.0 / bpm) * 0.5
    dt = kth_offbeat_shift_ms(bpm, k_swing)
    return (ioi_8th_ms + dt) / max(1.0, ioi_8th_ms - dt)


def _is_swing_offbeat(beat: float) -> bool:
    """True when `beat` sits on an offbeat eighth-note grid position (& of 1, 2, 3, or 4)."""
    frac = beat % 1.0
    return abs(frac - 0.5) < 0.04


def _beat_to_ms(beat: float, bpm: float) -> float:
    return beat * (60_000.0 / bpm)


def _ms_to_ticks(ms: float, bpm: float, ppqn: int = 480) -> int:
    ms_per_tick = (60_000.0 / bpm) / ppqn
    return max(0, int(round(ms / ms_per_tick)))


@dataclass(frozen=True)
class TimedEvent:
    """Microtimed event in both seconds (for DSP) and SMF-1 ticks (for .mid)."""

    start_sec: float
    duration_sec: float
    start_tick: int
    duration_tick: int
    midi: int
    velocity: int
    role: str


def apply_solo_microtiming_and_dynamics(
    solo_events: Sequence[SoloNoteEvent],
    bpm: float,
    k_swing: float,
    solo_delay_ms: float,
    rng: Mulberry32,
    ppqn: int = 480,
    jitter_std_ms: float = 3.5,
    base_velocity: int = 74,
) -> list[TimedEvent]:
    """Apply KTH/WJD soloist microtiming + Abesser/Frieler Bayesian dynamic accents.

    Key empirical refinements from Weimar Jazz Database (WJD):
    - Soloist offbeats lock strictly to the rhythm-section offbeat shift (dt_offbeat).
    - Soloist downbeats lag behind the grid by `solo_delay_ms` (decaying at phrase
      cadences per Benadon), compressing effective soloist BUR toward the WJD band!
    - Dynamics follow Bayesian effect sizes (phrasbeg +14, sync1234 +11, longmod >500ms +9,
      jumpaft5 +6, phrasend -6, ghosted enclosures 44-54) rather than pitch-peak boosts.
    """
    dt_offbeat = kth_offbeat_shift_ms(bpm, k_swing)
    beat_ms = 60_000.0 / bpm
    out: list[TimedEvent] = []

    for idx, ev in enumerate(solo_events):
        nom_ms = _beat_to_ms(ev.start_beat, bpm)
        dur_ms = ev.duration_beat * beat_ms
        is_off = _is_swing_offbeat(ev.start_beat) and ev.duration_beat >= 0.35

        # Rhythm-section offbeat lock vs. laid-back soloist downbeat pocket
        if is_off:
            shift_ms = dt_offbeat
        else:
            # Decay downbeat lag gently at phrase endings so cadences tighten onto the grid
            cadence_scale = 0.38 if ev.is_phrase_end else 1.0
            shift_ms = solo_delay_ms * cadence_scale

        jitter = max(-9.0, min(9.0, rng.normal(0.0, jitter_std_ms)))
        start_ms = max(0.0, nom_ms + shift_ms + jitter)

        # Articulation gate: 96% legato on flowing scalar lines, 68% marcato on short phrase ends
        if ev.is_phrase_end and ev.duration_beat <= 0.75:
            gate = 0.68
        elif ev.is_phrase_end:
            gate = 0.94
        elif ev.is_enclosure_approach:
            gate = 0.95
        else:
            gate = 0.96

        # Prevent overlap with the immediately following solo note's actual onset
        eff_dur_ms = max(65.0, dur_ms * gate)
        if idx + 1 < len(solo_events):
            nxt = solo_events[idx + 1]
            nxt_nom = _beat_to_ms(nxt.start_beat, bpm)
            nxt_off = _is_swing_offbeat(nxt.start_beat) and nxt.duration_beat >= 0.35
            nxt_shift = dt_offbeat if nxt_off else (solo_delay_ms * (0.38 if nxt.is_phrase_end else 1.0))
            gap_ms = (nxt_nom + nxt_shift) - start_ms
            if gap_ms > 55.0:
                eff_dur_ms = min(eff_dur_ms, gap_ms * gate)

        # Abesser, Cano, Frieler & Pfleiderer (2014) Bayesian dynamic accent rules
        if ev.is_enclosure_approach:
            vel = rng.randint(44, 54)
        else:
            vel = base_velocity
            if ev.is_phrase_start:
                vel += 14   # phrasbeg (d = +0.49)
            if ev.is_syncopated_hold:
                vel += 11   # sync1234 (d = +0.25)
            if dur_ms > 500.0:
                vel += 9    # longmod_abs (d = +0.29)
            if ev.prev_leap_semitones > 5 and ev.is_strong_target:
                vel += 6    # jumpaft5 (d = +0.12)
            if ev.is_phrase_end:
                vel -= 6    # phrasend (d = -0.04)
            # Subtle organic touch variation (±3)
            vel += int(round(rng.normal(0.0, 2.2)))
            vel = max(36, min(112, vel))

        out.append(
            TimedEvent(
                start_sec=start_ms / 1000.0,
                duration_sec=eff_dur_ms / 1000.0,
                start_tick=_ms_to_ticks(start_ms, bpm, ppqn),
                duration_tick=max(12, _ms_to_ticks(eff_dur_ms, bpm, ppqn)),
                midi=ev.midi,
                velocity=vel,
                role="solo",
            )
        )

    return out


def apply_rhythm_microtiming(
    notes: Sequence[SymbolicNote],
    bpm: float,
    k_swing: float,
    rng: Mulberry32,
    ppqn: int = 480,
    track_kind: str = "comp",
    k_bass: float = 0.5,
) -> list[TimedEvent]:
    """Apply KTH rhythm-section swing, bass pocket, subtle chord micro-roll, and articulation."""
    dt_offbeat = kth_offbeat_shift_ms(bpm, k_swing)
    bass_lag_ms = kth_soloist_downbeat_delay_ms(bpm, k_solo=k_bass) if track_kind == "bass" else 0.0
    beat_ms = 60_000.0 / bpm

    # Group simultaneous comping chord notes so they share one onset jitter + clean micro-roll
    chord_roll_offsets: dict[float, int] = {}
    out: list[TimedEvent] = []

    for note in sorted(notes, key=lambda n: (n.start_beat, n.midi)):
        nom_ms = _beat_to_ms(note.start_beat, bpm)
        is_off = _is_swing_offbeat(note.start_beat) and (
            track_kind == "drums" or note.duration_beat >= 0.35
        )
        shift_ms = dt_offbeat if is_off else bass_lag_ms

        if track_kind == "comp":
            # Subtle bottom-to-top pianist chord roll (3.5 ms per voice)
            voice_idx = chord_roll_offsets.get(note.start_beat, 0)
            chord_roll_offsets[note.start_beat] = voice_idx + 1
            roll_ms = voice_idx * 3.5
            jitter = max(-5.0, min(5.0, rng.normal(0.0, 2.0))) if voice_idx == 0 else 0.0
            gate = 0.68 if note.role == "comp_jab" else 0.94
        elif track_kind == "bass":
            roll_ms = 0.0
            jitter = max(-6.0, min(6.0, rng.normal(0.0, 2.4)))
            gate = 0.93
        else:  # drums
            roll_ms = 0.0
            jitter = max(-4.5, min(4.5, rng.normal(0.0, 1.8)))
            gate = 1.0

        start_ms = max(0.0, nom_ms + shift_ms + roll_ms + jitter)
        dur_ms = max(45.0, note.duration_beat * beat_ms * gate)
        vel = max(1, min(127, int(round(note.velocity + rng.normal(0.0, 1.8)))))

        out.append(
            TimedEvent(
                start_sec=start_ms / 1000.0,
                duration_sec=dur_ms / 1000.0,
                start_tick=_ms_to_ticks(start_ms, bpm, ppqn),
                duration_tick=max(10, _ms_to_ticks(dur_ms, bpm, ppqn)),
                midi=note.midi,
                velocity=vel,
                role=note.role,
            )
        )

    return out


def to_midi_notes(events: Sequence[TimedEvent]) -> tuple[MidiNote, ...]:
    return tuple(
        MidiNote(
            start_tick=e.start_tick,
            duration_tick=e.duration_tick,
            pitch=e.midi,
            velocity=e.velocity,
        )
        for e in events
    )
