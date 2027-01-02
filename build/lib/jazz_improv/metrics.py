"""Symbolic & Music Information Retrieval (MIR) quality benchmarks for improvised jazz takes."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Sequence

from .harmony_viterbi import ChordSymbol, is_playable_guitar_voicing
from .melody_ir import SoloNoteEvent
from .microtiming import TimedEvent, effective_grid_bur, kth_offbeat_shift_ms
from .rhythm_euclid import PhraseSpan


@dataclass(frozen=True)
class ImprovMetrics:
    """Preregistered structural invariants and MIR telemetry for a generated take."""

    seed: int
    style: str
    bpm: float
    total_bars: int
    solo_note_count: int
    phrase_count: int
    realized_rest_density: float
    strong_beat_guide_or_chord_rate: float
    strong_beat_guide_or_tension_rate: float
    sustained_avoid_note_count: int
    mean_melodic_interval_st: float
    pitch_class_entropy_bits: float
    motif_recall_notes: int
    enclosure_approach_notes: int
    viterbi_total_l1: int
    grid_bur: float
    solo_effective_bur: float
    bossa_playable_voicing_rate: float | None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def compute_improv_metrics(
    seed: int,
    style: str,
    bpm: float,
    k_swing: float,
    solo_delay_ms: float,
    bar_chords: Sequence[ChordSymbol],
    voicings: Sequence[tuple[int, ...]],
    step_l1s: Sequence[int],
    phrases: Sequence[PhraseSpan],
    solo_events: Sequence[SoloNoteEvent],
    solo_timed: Sequence[TimedEvent],
    *,
    performed_polyphony: bool = False,
) -> ImprovMetrics:
    total_bars = len(bar_chords)
    total_beats = total_bars * 4.0

    # Realized rest density from actual sounding solo durations
    active_beats = sum(ev.duration_beat for ev in solo_events if ev.start_beat < total_beats)
    if performed_polyphony:
        # A grip occupies one interval, even if its fingers release separately.
        active_beats = end = 0.0
        for ev in sorted(solo_events, key=lambda e: e.start_beat):
            stop = min(total_beats, ev.start_beat + ev.duration_beat)
            active_beats += max(0.0, stop - max(end, ev.start_beat))
            end = max(end, stop)
    realized_rest = max(0.0, min(1.0, 1.0 - (active_beats / max(1.0, total_beats))))

    # Strong-beat harmonic targeting & sustained avoid-note check
    strong_total = 0
    strong_guide_or_chord = 0
    strong_guide_or_tension = 0
    sustained_avoid = 0

    for ev in solo_events:
        if ev.start_beat >= total_beats:
            continue
        ch = bar_chords[max(0, min(total_bars - 1, ev.chord_idx))]
        pc = ev.midi % 12
        if not ev.is_enclosure_approach and ev.duration_beat >= 0.5 and pc in ch.avoid_pcs:
            sustained_avoid += 1
        in_bar = round(ev.start_beat % 4.0, 3)
        if (ev.is_strong_target if performed_polyphony else in_bar in (0.0, 2.0)):
            strong_total += 1
            if pc in ch.guide_pcs or pc in ch.chord_pcs:
                strong_guide_or_chord += 1
            if pc in ch.guide_pcs or pc in ch.tension_pcs or pc in ch.chord_pcs:
                strong_guide_or_tension += 1

    # Mean melodic interval (WJD historical mean ~ 2.7 semitones)
    melody = solo_events
    if performed_polyphony:
        top = {}
        for ev, note in zip(solo_events, solo_timed, strict=True):
            if note.role == "left_hand":
                continue
            if ev.start_beat not in top or ev.midi > top[ev.start_beat].midi:
                top[ev.start_beat] = ev
        melody = [top[t] for t in sorted(top)]
    intervals = [
        abs(melody[i].midi - melody[i - 1].midi)
        for i in range(1, len(melody))
        if melody[i].phrase_idx == melody[i - 1].phrase_idx
    ]
    mean_iv = sum(intervals) / max(1, len(intervals))

    # Pitch-Class Histogram Entropy H_PC (in bits, max log2(12) = 3.585)
    pc_counts = [0] * 12
    for ev in solo_events:
        pc_counts[ev.midi % 12] += 1
    n_notes = max(1, len(solo_events))
    entropy = 0.0
    for c in pc_counts:
        if c > 0:
            p = c / n_notes
            entropy -= p * math.log2(p)

    # Effective soloist Beat-Upbeat Ratio (BUR) with downbeat delay compressed against grid
    ioi_8th = (60_000.0 / bpm) * 0.5
    dt_off = kth_offbeat_shift_ms(bpm, k_swing)
    grid_bur = effective_grid_bur(bpm, k_swing)
    # Theoretical realized soloist BUR from downbeat delay locking offbeats to drummer
    solo_down_dur = max(40.0, (ioi_8th + dt_off) - solo_delay_ms)
    solo_up_dur = max(40.0, (ioi_8th - dt_off) + solo_delay_ms)
    solo_eff_bur = solo_down_dur / solo_up_dur

    # Guitar fretboard playability check on euclidean_bossa
    bossa_rate: float | None = None
    if style == "euclidean_bossa" and voicings:
        ok = sum(1 for v in voicings if is_playable_guitar_voicing(v, max_span=4) is not None)
        bossa_rate = round(ok / len(voicings), 4)

    return ImprovMetrics(
        seed=seed,
        style=style,
        bpm=bpm,
        total_bars=total_bars,
        solo_note_count=len(solo_events),
        phrase_count=len(phrases),
        realized_rest_density=round(realized_rest, 3),
        strong_beat_guide_or_chord_rate=round(strong_guide_or_chord / max(1, strong_total), 3),
        strong_beat_guide_or_tension_rate=round(strong_guide_or_tension / max(1, strong_total), 3),
        sustained_avoid_note_count=sustained_avoid,
        mean_melodic_interval_st=round(mean_iv, 2),
        pitch_class_entropy_bits=round(entropy, 3),
        motif_recall_notes=sum(1 for e in solo_events if e.is_motif_recall),
        enclosure_approach_notes=sum(1 for e in solo_events if e.is_enclosure_approach),
        viterbi_total_l1=sum(step_l1s),
        grid_bur=round(grid_bur, 3),
        solo_effective_bur=round(solo_eff_bur, 3),
        bossa_playable_voicing_rate=bossa_rate,
    )
