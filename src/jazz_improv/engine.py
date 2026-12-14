"""Unified 5-Layer Mathematical Jazz Improvisation Engine orchestrator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .factor_oracle import FactorOracle
from .harmony_viterbi import (
    ChordSymbol,
    generate_bass_line,
    parse_chord,
    solve_viterbi_voicings,
)
from .melody_ir import SoloNoteEvent, generate_solo_melody
from .metrics import ImprovMetrics, compute_improv_metrics
from .microtiming import (
    TimedEvent,
    apply_rhythm_microtiming,
    apply_solo_microtiming_and_dynamics,
    to_midi_notes,
)
from .presets import PRESETS, JazzPreset
from .prng import Mulberry32
from .rhythm_euclid import (
    PhraseSpan,
    generate_drum_track,
    plan_phrase_structure,
    schedule_comping_rhythm,
)
from .smf1 import MidiTrack, encode_smf1_midi


@dataclass(frozen=True)
class JazzTake:
    """Complete generated take carrying symbolic, microtimed, MIDI, and MIR outputs."""

    preset: JazzPreset
    bar_chords: tuple[ChordSymbol, ...]
    voicings: tuple[tuple[int, ...], ...]
    step_l1s: tuple[int, ...]
    viterbi_cost: float
    phrases: tuple[PhraseSpan, ...]
    solo_events: tuple[SoloNoteEvent, ...]
    solo_timed: tuple[TimedEvent, ...]
    comp_timed: tuple[TimedEvent, ...]
    bass_timed: tuple[TimedEvent, ...]
    drums_timed: tuple[TimedEvent, ...]
    total_duration_sec: float
    metrics: ImprovMetrics
    oracle_states: int

    def piano_only_midi_bytes(self) -> bytes:
        """2-track Solo + Comping SMF-1 .mid ready for ai-jam-sessions play_song / view_piano_roll."""
        prog = 24 if self.preset.style == "euclidean_bossa" else 0
        tracks = [
            MidiTrack("Solo", channel=0, program=prog, notes=to_midi_notes(self.solo_timed)),
            MidiTrack("Comping", channel=1, program=prog, notes=to_midi_notes(self.comp_timed)),
        ]
        return encode_smf1_midi(tracks, bpm=self.preset.bpm, ppqn=self.preset.ppqn)

    def trio_piano_bass_midi_bytes(self) -> bytes:
        """3-track Solo + Comping + Bass SMF-1 .mid (all pitched tracks, no drum channel)."""
        prog = 24 if self.preset.style == "euclidean_bossa" else 0
        tracks = [
            MidiTrack("Solo", channel=0, program=prog, notes=to_midi_notes(self.solo_timed)),
            MidiTrack("Comping", channel=1, program=prog, notes=to_midi_notes(self.comp_timed)),
            MidiTrack("Upright Bass", channel=2, program=32, notes=to_midi_notes(self.bass_timed)),
        ]
        return encode_smf1_midi(tracks, bpm=self.preset.bpm, ppqn=self.preset.ppqn)

    def quartet_midi_bytes(self) -> bytes:
        """Full 4-track Jazz Trio/Quartet SMF-1 .mid (Solo, Comp, Upright Bass, Brushed Drums ch 9)."""
        prog = 24 if self.preset.style == "euclidean_bossa" else 0
        tracks = [
            MidiTrack("Solo", channel=0, program=prog, notes=to_midi_notes(self.solo_timed)),
            MidiTrack("Comping", channel=1, program=prog, notes=to_midi_notes(self.comp_timed)),
            MidiTrack("Upright Bass", channel=2, program=32, notes=to_midi_notes(self.bass_timed)),
            MidiTrack("Brushed Jazz Drums", channel=9, program=0, notes=to_midi_notes(self.drums_timed)),
        ]
        return encode_smf1_midi(tracks, bpm=self.preset.bpm, ppqn=self.preset.ppqn)


def improvise_jazz(
    preset: JazzPreset | str = "modal_ballad",
    seed: int | None = None,
    choruses: int | None = None,
    bpm: float | None = None,
    progression: Sequence[str] | None = None,
) -> JazzTake:
    """Run all 5 mathematical jazz improvisation layers deterministically."""
    base = PRESETS[preset] if isinstance(preset, str) else preset
    cfg = JazzPreset(
        preset_id=base.preset_id,
        title=base.title,
        style=base.style,
        key_label=base.key_label,
        progression=tuple(progression) if progression is not None else base.progression,
        choruses=choruses if choruses is not None else base.choruses,
        bpm=bpm if bpm is not None else base.bpm,
        swing_scale=base.swing_scale,
        solo_delay_ms=base.solo_delay_ms,
        tau=base.tau,
        enclosure_prob=base.enclosure_prob,
        motif_recall_prob=base.motif_recall_prob,
        rest_density=base.rest_density,
        seed=seed if seed is not None else base.seed,
        ppqn=base.ppqn,
    )

    rng = Mulberry32(cfg.seed)
    chorus_chords = [parse_chord(sym) for sym in cfg.progression]
    bars_per_chorus = len(chorus_chords)
    bar_chords = chorus_chords * cfg.choruses
    total_bars = len(bar_chords)

    # Layer 1: Crossing-Free L1 Viterbi Voice-Leading + Upright Bass
    voicings, step_l1s, viterbi_cost = solve_viterbi_voicings(bar_chords, style=cfg.style)
    bass_sym = generate_bass_line(bar_chords, style=cfg.style, rng=rng, bars_per_chorus=bars_per_chorus)

    # Layer 4: WJD Phrase/Rest Breathing Envelope + Rotated Euclidean Comping + Brushed Drums
    phrases = plan_phrase_structure(total_bars, cfg.style, cfg.rest_density, rng)
    comp_sym = schedule_comping_rhythm(voicings, phrases, cfg.style, rng)
    drums_sym = generate_drum_track(total_bars, bars_per_chorus, phrases, cfg.style, rng)

    # Layer 2 + Layer 3: Target Lookahead, Scale-Aware Enclosures, Schellenberg I-R & Factor Oracle
    solo_events, oracle = generate_solo_melody(
        bar_chords=bar_chords,
        phrases=phrases,
        style=cfg.style,
        tau=cfg.tau,
        enclosure_prob=cfg.enclosure_prob,
        motif_recall_prob=cfg.motif_recall_prob,
        rng=rng,
    )

    # Layer 5: KTH Ensemble Swing Microtiming, Soloist Downbeat Delay & WJD Empirical Dynamics
    solo_timed = apply_solo_microtiming_and_dynamics(
        solo_events=solo_events,
        bpm=cfg.bpm,
        k_swing=cfg.swing_scale,
        solo_delay_ms=cfg.solo_delay_ms,
        rng=rng,
        ppqn=cfg.ppqn,
    )
    comp_timed = apply_rhythm_microtiming(
        comp_sym, cfg.bpm, cfg.swing_scale, rng, ppqn=cfg.ppqn, track_kind="comp"
    )
    bass_timed = apply_rhythm_microtiming(
        bass_sym, cfg.bpm, cfg.swing_scale, rng, ppqn=cfg.ppqn, track_kind="bass"
    )
    drums_timed = apply_rhythm_microtiming(
        drums_sym, cfg.bpm, cfg.swing_scale, rng, ppqn=cfg.ppqn, track_kind="drums"
    )

    max_end = max(
        [e.start_sec + e.duration_sec for e in (*solo_timed, *comp_timed, *bass_timed, *drums_timed)]
        or [4.0]
    )
    total_dur = max_end + 2.6  # Room reverb + piano damper tail

    metrics = compute_improv_metrics(
        seed=cfg.seed,
        style=cfg.style,
        bpm=cfg.bpm,
        k_swing=cfg.swing_scale,
        solo_delay_ms=cfg.solo_delay_ms,
        bar_chords=bar_chords,
        voicings=voicings,
        step_l1s=step_l1s,
        phrases=phrases,
        solo_events=solo_events,
        solo_timed=solo_timed,
    )

    return JazzTake(
        preset=cfg,
        bar_chords=tuple(bar_chords),
        voicings=tuple(voicings),
        step_l1s=tuple(step_l1s),
        viterbi_cost=viterbi_cost,
        phrases=tuple(phrases),
        solo_events=tuple(solo_events),
        solo_timed=tuple(solo_timed),
        comp_timed=tuple(comp_timed),
        bass_timed=tuple(bass_timed),
        drums_timed=tuple(drums_timed),
        total_duration_sec=round(total_dur, 3),
        metrics=metrics,
        oracle_states=len(oracle.states),
    )
