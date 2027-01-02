"""Layer 5: KTH Ensemble Swing Microtiming, WJD Soloist Downbeat Delay,
and Abesser/Frieler Bayesian Empirical Dynamic Accents & Articulation.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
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


def _collect_sixteenth_subdivision_beats(beats: Sequence[float]) -> set[int]:
    """Index 0.25-grid steps occupied by explicit 16th-note subdivisions (.25 / .75)."""
    occupied_quarters: set[int] = set()
    for b in beats:
        frac = b % 1.0
        if abs(frac - 0.25) < 0.04 or abs(frac - 0.75) < 0.04:
            occupied_quarters.add(int(round(b * 4.0)))
    return occupied_quarters


def _is_swing_eligible_onset(beat: float, sixteenth_steps: set[int]) -> bool:
    """Decide .5 swing shift from onset grid alone (independent of release duration).

    Swings every isolated/eighth-grid `.5` onset (including short .28-.30 stabs),
    skipping swing only when adjacent to an explicit `.25`/`.75` sixteenth-note run.
    """
    if not _is_swing_offbeat(beat):
        return False
    step = int(round(beat * 4.0))
    return (step - 1) not in sixteenth_steps and (step + 1) not in sixteenth_steps


def _comp_roll_ms_per_voice(note: SymbolicNote, cushion_roll_ms: float = 2.0) -> float:
    """Context-sensitive bottom-to-top chord roll (0, 2, 4, 6 ms on 4-voice cushions)."""
    if note.role in ("comp_jab", "planing_stab") or note.duration_beat <= 0.40:
        return 0.0
    if note.role == "tutti_button" or note.duration_beat < 0.75:
        return 1.0
    return cushion_roll_ms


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
    sample_slot: int | None = None  # stable across edits to a performed part


@dataclass(frozen=True)
class PerformedNote:
    """Pre-timed / human- or agent-performed event (already swung, gated, and voiced).

    Bypasses grid swing, downbeat lag, random jitter, gate scaling, overlap clipping,
    velocity re-scoring, and chord roll while emitting unified seconds + SMF-1 ticks.
    """

    start_beat: float      # 0-based global beat (swing already written into fractional beat)
    duration_beat: float   # exact performed gate in beats
    midi: int
    velocity: int
    role: str = "performed"


def performed_notes_to_timed(
    notes: Sequence[PerformedNote],
    bpm: float,
    ppqn: int = 480,
) -> list[TimedEvent]:
    """Convert performed events once into shared DSP seconds and SMF-1 MIDI ticks."""
    if not isfinite(bpm) or bpm <= 0 or not isinstance(ppqn, int) or ppqn <= 0:
        raise ValueError("bpm must be positive and ppqn must be a positive integer")
    out: list[TimedEvent] = []
    for n in notes:
        if not isfinite(n.start_beat) or n.start_beat < 0 or not isfinite(n.duration_beat) or n.duration_beat <= 0:
            raise ValueError("Performed notes require a nonnegative onset and a positive duration")
        if not (isinstance(n.midi, int) and 0 <= n.midi <= 127
                and isinstance(n.velocity, int) and 1 <= n.velocity <= 127):
            raise ValueError("Invalid MIDI pitch or note-on velocity")
        start_ms = _beat_to_ms(n.start_beat, bpm)
        dur_ms = _beat_to_ms(n.duration_beat, bpm)
        start_tick = _ms_to_ticks(start_ms, bpm, ppqn)
        end_tick = _ms_to_ticks(start_ms + dur_ms, bpm, ppqn)
        out.append(
            TimedEvent(
                start_sec=start_ms / 1000.0,
                duration_sec=dur_ms / 1000.0,
                start_tick=start_tick,
                duration_tick=max(1, end_tick - start_tick),
                midi=n.midi,
                velocity=n.velocity,
                role=n.role,
            )
        )
    return out


def apply_solo_microtiming_and_dynamics(
    solo_events: Sequence[SoloNoteEvent],
    bpm: float,
    k_swing: float,
    solo_delay_ms: float,
    rng: Mulberry32,
    ppqn: int = 480,
    jitter_std_ms: float = 3.5,
    base_velocity: int = 74,
    timing_profile: str = "legacy",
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
    if timing_profile not in ("legacy", "context_v2"):
        raise ValueError(f"Unknown timing profile: {timing_profile}")
    use_v2 = timing_profile == "context_v2"
    sixteenth_steps = (
        _collect_sixteenth_subdivision_beats([e.start_beat for e in solo_events])
        if use_v2
        else set()
    )
    out: list[TimedEvent] = []

    for idx, ev in enumerate(solo_events):
        nom_ms = _beat_to_ms(ev.start_beat, bpm)
        dur_ms = ev.duration_beat * beat_ms
        is_off = (
            _is_swing_eligible_onset(ev.start_beat, sixteenth_steps)
            if use_v2
            else (_is_swing_offbeat(ev.start_beat) and ev.duration_beat >= 0.35)
        )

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
            nxt_off = (
                _is_swing_eligible_onset(nxt.start_beat, sixteenth_steps)
                if use_v2
                else (_is_swing_offbeat(nxt.start_beat) and nxt.duration_beat >= 0.35)
            )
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
    timing_profile: str = "legacy",
    cushion_roll_ms: float = 2.0,
) -> list[TimedEvent]:
    """Apply KTH rhythm-section swing, bass pocket, subtle chord micro-roll, and articulation."""
    dt_offbeat = kth_offbeat_shift_ms(bpm, k_swing)
    bass_lag_ms = kth_soloist_downbeat_delay_ms(bpm, k_solo=k_bass) if track_kind == "bass" else 0.0
    beat_ms = 60_000.0 / bpm

    if timing_profile not in ("legacy", "context_v2"):
        raise ValueError(f"Unknown timing profile: {timing_profile}")
    use_v2 = timing_profile == "context_v2"
    contextual_comp = use_v2 and track_kind == "comp"
    if contextual_comp and (not isfinite(cushion_roll_ms) or cushion_roll_ms < 0):
        raise ValueError("cushion_roll_ms must be finite and nonnegative")

    def onset(n: SymbolicNote) -> float:
        return round(n.start_beat, 6) if contextual_comp else n.start_beat

    sorted_notes = sorted(notes, key=lambda n: (onset(n), n.midi))
    sixteenth_steps = (
        _collect_sixteenth_subdivision_beats([n.start_beat for n in sorted_notes])
        if use_v2
        else set()
    )

    # Pick one spacing for the entire grip. A short top note must not jump ahead
    # of a held lower voice when a grip contains multiple articulations.
    grip_roll: dict[float, float] = {}
    if contextual_comp:
        for n in sorted_notes:
            key = onset(n)
            spacing = _comp_roll_ms_per_voice(n, cushion_roll_ms)
            grip_roll[key] = min(grip_roll.get(key, spacing), spacing)
    chord_roll_offsets: dict[float, int] = {}
    # The sorted sequence keeps all voices of each grip together.
    grip_start_ms = 0.0
    out: list[TimedEvent] = []

    for note in sorted_notes:
        beat = onset(note)
        nom_ms = _beat_to_ms(beat, bpm)
        if use_v2:
            is_off = _is_swing_eligible_onset(beat, sixteenth_steps)
        else:
            is_off = _is_swing_offbeat(note.start_beat) and (
                track_kind == "drums" or note.duration_beat >= 0.35
            )
        shift_ms = dt_offbeat if is_off else bass_lag_ms

        if track_kind == "comp":
            voice_idx = chord_roll_offsets.get(beat, 0)
            chord_roll_offsets[beat] = voice_idx + 1
            if use_v2:
                if voice_idx == 0:
                    jitter_ms = max(-5.0, min(5.0, rng.normal(0.0, 2.0)))
                    # Clamp once before rolling. Clamping individual notes at
                    # beat zero collapses a negative-jitter chord's spread.
                    grip_start_ms = max(0.0, nom_ms + shift_ms + jitter_ms)
                start_ms = grip_start_ms + voice_idx * grip_roll[beat]
                if note.role in ("planing_stab", "tutti_button", "comp_cushion"):
                    gate = 1.0
                else:
                    gate = 0.68 if note.role == "comp_jab" else 0.94
            else:
                # Legacy path: 3.5 ms/voice, jitter applied only to voice 0
                roll_ms = voice_idx * 3.5
                jitter = max(-5.0, min(5.0, rng.normal(0.0, 2.0))) if voice_idx == 0 else 0.0
                start_ms = max(0.0, nom_ms + shift_ms + roll_ms + jitter)
                gate = 0.68 if note.role == "comp_jab" else 0.94
        elif track_kind == "bass":
            jitter = max(-6.0, min(6.0, rng.normal(0.0, 2.4)))
            start_ms = max(0.0, nom_ms + shift_ms + jitter)
            gate = 0.93
        else:  # drums
            jitter = max(-4.5, min(4.5, rng.normal(0.0, 1.8)))
            start_ms = max(0.0, nom_ms + shift_ms + jitter)
            gate = 1.0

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
