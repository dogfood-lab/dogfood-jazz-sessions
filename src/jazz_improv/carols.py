"""Exact Public-Domain Christmas carol thematic Head scores & jazz variations (Sessions 005-007).

Provides note-verified SoloNoteEvent sequences and Factor Oracle motif seeding for:
- Session 005: 'O Come, O Come, Emmanuel' (Veni, Veni, Emmanuel — 15th-c. French plainsong, Public Domain)
  in E Dorian / G Lydian modal jazz (20-bar Verse + 'Rejoice! Rejoice!' Refrain).
- Session 006: 'God Rest Ye Merry, Gentlemen' (16th-c. Traditional English carol, Public Domain)
  in F Minor / Ab Major Guaraldi/Hard-Bop club swing (20-bar Verse + 'O tidings of comfort and joy' Refrain).
- Session 007: 'Silent Night' (Stille Nacht — Franz Xaver Gruber 1818, Public Domain)
  in Eb Major / C Minor Crescent City 12/8 gospel-soul ballad (8-bar 12/8 verse + minor-plagal church Amen).
"""

from __future__ import annotations

import math
from typing import Sequence

from .factor_oracle import FactorOracle, classify_duration_beats
from .harmony_viterbi import ChordSymbol
from .melody_ir import SoloNoteEvent
from .prng import Mulberry32


# Raw tuple schema: (start_beat, duration_beat, midi_pitch, phrase_idx, is_phrase_start, is_phrase_end)
_RawCarolNote = tuple[float, float, int, int, bool, bool]


def _emmanuel_raw_notes() -> list[_RawCarolNote]:
    """20-bar E Minor / E Dorian 'O Come, O Come, Emmanuel' (Verse + 'Rejoice!' Refrain)."""
    return [
        # Phrase 0: "O | come, O come, Em- | man - - u - | -el,"
        (-0.5, 0.5, 64, 0, True, False),
        (0.0, 1.0, 67, 0, False, False),
        (1.0, 1.0, 71, 0, False, False),
        (2.0, 1.0, 71, 0, False, False),
        (3.0, 1.0, 71, 0, False, False),
        (4.0, 1.0, 69, 0, False, False),
        (5.0, 1.0, 72, 0, False, False),
        (6.0, 1.0, 71, 0, False, False),
        (7.0, 1.0, 69, 0, False, False),
        (8.0, 2.5, 67, 0, False, True),
        # Phrase 1: "And | ran-som cap-tive | Is - - ra - | -el,"
        (11.0, 1.0, 69, 1, True, False),
        (12.0, 1.0, 71, 1, False, False),
        (13.0, 1.0, 67, 1, False, False),
        (14.0, 1.0, 64, 1, False, False),
        (15.0, 1.0, 67, 1, False, False),
        (16.0, 1.0, 69, 1, False, False),
        (17.0, 1.0, 66, 1, False, False),
        (18.0, 1.0, 64, 1, False, False),
        (19.0, 1.0, 62, 1, False, False),
        (20.0, 2.5, 64, 1, False, True),
        # Phrase 2: "That | mourns in lone-ly | ex - ile | here,"
        (23.0, 1.0, 69, 2, True, False),
        (24.0, 1.0, 69, 2, False, False),
        (25.0, 1.0, 64, 2, False, False),
        (26.0, 1.0, 64, 2, False, False),
        (27.0, 1.0, 66, 2, False, False),
        (28.0, 2.0, 67, 2, False, False),
        (30.0, 1.0, 66, 2, False, False),
        (31.0, 1.0, 64, 2, False, False),
        (32.0, 2.5, 62, 2, False, True),
        # Phrase 3: "Un- | til the Son of | God ap - - | -pear."
        (35.0, 1.0, 67, 3, True, False),
        (36.0, 1.0, 69, 3, False, False),
        (37.0, 1.0, 71, 3, False, False),
        (38.0, 1.0, 71, 3, False, False),
        (39.0, 1.0, 71, 3, False, False),
        (40.0, 1.0, 69, 3, False, False),
        (41.0, 1.0, 72, 3, False, False),
        (42.0, 1.0, 71, 3, False, False),
        (43.0, 1.0, 69, 3, False, False),
        (44.0, 2.5, 67, 3, False, True),
        # Phrase 4: "Re- | joice! Re- | joice! Em- | man - - u - | -el"
        (47.0, 1.0, 74, 4, True, False),
        (48.0, 2.5, 74, 4, False, False),
        (51.0, 1.0, 71, 4, False, False),
        (52.0, 2.5, 71, 4, False, False),
        (55.0, 1.0, 71, 4, False, False),
        (56.0, 1.0, 69, 4, False, False),
        (57.0, 1.0, 72, 4, False, False),
        (58.0, 1.0, 71, 4, False, False),
        (59.0, 1.0, 69, 4, False, False),
        (60.0, 2.5, 67, 4, False, True),
        # Phrase 5: "Shall | come to thee, O | Is - - ra - | -el!"
        (63.0, 1.0, 69, 5, True, False),
        (64.0, 1.0, 71, 5, False, False),
        (65.0, 1.0, 67, 5, False, False),
        (66.0, 1.0, 64, 5, False, False),
        (67.0, 1.0, 67, 5, False, False),
        (68.0, 1.0, 69, 5, False, False),
        (69.0, 1.0, 66, 5, False, False),
        (70.0, 1.0, 64, 5, False, False),
        (71.0, 1.0, 62, 5, False, False),
        (72.0, 5.4, 64, 5, False, True),
    ]


def _god_rest_ye_merry_raw_notes() -> list[_RawCarolNote]:
    """20-bar F Minor / Ab Major 'God Rest Ye Merry, Gentlemen' (Verse + 'O tidings' Refrain)."""
    return [
        # Phrase 0 (A1): "God | rest ye mer-ry | gen-tle-men, Let | noth-ing you dis- | -may,"
        (-0.5, 0.5, 65, 0, True, False),
        (0.0, 1.0, 65, 0, False, False),
        (1.0, 1.0, 72, 0, False, False),
        (2.0, 1.0, 72, 0, False, False),
        (3.0, 1.0, 70, 0, False, False),
        (4.0, 1.0, 68, 0, False, False),
        (5.0, 1.0, 67, 0, False, False),
        (6.0, 1.0, 65, 0, False, False),
        (7.0, 1.0, 63, 0, False, False),
        (8.0, 1.0, 65, 0, False, False),
        (9.0, 1.0, 67, 0, False, False),
        (10.0, 1.0, 68, 0, False, False),
        (11.0, 1.0, 70, 0, False, False),
        (12.0, 2.6, 72, 0, False, True),
        # Phrase 1 (A2): "Re- | mem-ber Christ our | Sav-ior Was | born on Christ-mas | Day,"
        (15.5, 0.5, 65, 1, True, False),
        (16.0, 1.0, 65, 1, False, False),
        (17.0, 1.0, 72, 1, False, False),
        (18.0, 1.0, 72, 1, False, False),
        (19.0, 1.0, 70, 1, False, False),
        (20.0, 1.0, 68, 1, False, False),
        (21.0, 1.0, 67, 1, False, False),
        (22.0, 1.0, 65, 1, False, False),
        (23.0, 1.0, 63, 1, False, False),
        (24.0, 1.0, 65, 1, False, False),
        (25.0, 1.0, 67, 1, False, False),
        (26.0, 1.0, 68, 1, False, False),
        (27.0, 1.0, 70, 1, False, False),
        (28.0, 2.6, 72, 1, False, True),
        # Phrase 2 (B): "To | save us all from | Sa-tan's pow'r When | we were gone a- | -stray;"
        (31.5, 0.5, 72, 2, True, False),
        (32.0, 1.0, 73, 2, False, False),
        (33.0, 1.0, 70, 2, False, False),
        (34.0, 1.0, 72, 2, False, False),
        (35.0, 1.0, 73, 2, False, False),
        (36.0, 1.0, 75, 2, False, False),
        (37.0, 1.0, 77, 2, False, False),
        (38.0, 1.0, 72, 2, False, False),
        (39.0, 1.0, 70, 2, False, False),
        (40.0, 1.0, 68, 2, False, False),
        (41.0, 1.0, 65, 2, False, False),
        (42.0, 1.0, 67, 2, False, False),
        (43.0, 1.0, 68, 2, False, False),
        (44.0, 1.8, 70, 2, False, True),
        # Phrase 3 (C1): "O ti- | -dings of | com-fort and | joy, com-fort and | joy!"
        (46.0, 1.0, 68, 3, True, False),
        (47.0, 1.0, 70, 3, False, False),
        (48.0, 2.0, 72, 3, False, False),
        (50.0, 1.0, 73, 3, False, False),
        (51.0, 1.0, 72, 3, False, False),
        (52.0, 1.0, 72, 3, False, False),
        (53.0, 1.0, 70, 3, False, False),
        (54.0, 1.0, 68, 3, False, False),
        (55.0, 1.0, 67, 3, False, False),
        (56.0, 2.0, 65, 3, False, False),
        (58.0, 0.5, 68, 3, False, False),
        (58.5, 0.5, 67, 3, False, False),
        (59.0, 1.0, 65, 3, False, False),
        (60.0, 1.8, 70, 3, False, True),
        # Phrase 4 (C2): "O ti- | -dings of | com-fort and | joy!"
        (62.0, 1.0, 68, 4, True, False),
        (63.0, 1.0, 70, 4, False, False),
        (64.0, 1.0, 72, 4, False, False),
        (65.0, 1.0, 73, 4, False, False),
        (66.0, 1.0, 75, 4, False, False),
        (67.0, 1.0, 77, 4, False, False),
        (68.0, 1.0, 72, 4, False, False),
        (69.0, 1.0, 70, 4, False, False),
        (70.0, 1.0, 68, 4, False, False),
        (71.0, 1.0, 67, 4, False, False),
        (72.0, 3.6, 65, 4, False, True),
    ]


def _silent_night_raw_notes() -> list[_RawCarolNote]:
    """8-bar 12/8 Eb Major Crescent City 'Silent Night' (12 Gruber 6/8 measures + minor-plagal sigh)."""
    t1 = 1.0 / 3.0
    t2 = 2.0 / 3.0
    return [
        # Bar 0 (Ebmaj9): "Si - lent night, | ho - ly night!"
        (0.0, 0.50, 70, 0, True, False),
        (0.50, 0.17, 72, 0, False, False),
        (t2, t1, 70, 0, False, False),
        (1.0, 0.90, 67, 0, False, False),
        (2.0, 0.50, 70, 0, False, False),
        (2.50, 0.17, 72, 0, False, False),
        (2.0 + t2, t1, 70, 0, False, False),
        (3.0, 0.90, 67, 0, False, True),
        # Bar 1 (Fm9): "All is calm, | all is bright."
        (4.0, t2, 77, 1, True, False),
        (4.0 + t2, t1, 77, 1, False, False),
        (5.0, 0.90, 74, 1, False, False),
        (6.0, t2, 75, 1, False, False),
        (6.0 + t2, t1, 75, 1, False, False),
        (7.0, 0.90, 70, 1, False, True),
        # Bar 2 (Abmaj7#11): "'Round yon Vir-gin, | Moth-er and Child."
        (8.0, t2, 72, 2, True, False),
        (8.0 + t2, t1, 72, 2, False, False),
        (9.0, 0.50, 75, 2, False, False),
        (9.50, 0.17, 74, 2, False, False),
        (9.0 + t2, t1, 72, 2, False, False),
        (10.0, 0.50, 70, 2, False, False),
        (10.50, 0.17, 72, 2, False, False),
        (10.0 + t2, t1, 70, 2, False, False),
        (11.0, 0.90, 67, 2, False, True),
        # Bar 3 (Cm9): "Ho-ly in-fant so | ten-der and mild,"
        (12.0, t2, 72, 3, True, False),
        (12.0 + t2, t1, 72, 3, False, False),
        (13.0, 0.50, 75, 3, False, False),
        (13.50, 0.17, 74, 3, False, False),
        (13.0 + t2, t1, 72, 3, False, False),
        (14.0, 0.50, 70, 3, False, False),
        (14.50, 0.17, 72, 3, False, False),
        (14.0 + t2, t1, 70, 3, False, False),
        (15.0, 0.90, 67, 3, False, True),
        # Bar 4 (Fm9): "Sleep in heav-en-ly | peace —"
        (16.0, t2, 77, 4, True, False),
        (16.0 + t2, t1, 77, 4, False, False),
        (17.0, 0.50, 80, 4, False, False),
        (17.50, 0.17, 77, 4, False, False),
        (17.0 + t2, t1, 74, 4, False, False),
        (18.0, 0.96, 75, 4, False, False),
        (19.0, 0.92, 79, 4, False, True),
        # Bar 5-6 (Ebmaj9 -> Abm6 minor-plagal church sigh): "Sleep in heav'n-ly | peace..."
        (20.0, t1, 75, 5, True, False),
        (20.0 + t1, t1, 70, 5, False, False),
        (20.0 + t2, t1, 67, 5, False, False),
        (21.0, 0.50, 70, 5, False, False),
        (21.50, 0.17, 68, 5, False, False),
        (21.0 + t2, t1, 65, 5, False, False),
        (22.0, 4.60, 63, 5, False, True),
    ]


CAROL_BUILDERS = {
    "modal_emmanuel": _emmanuel_raw_notes,
    "guaraldi_bop_merry": _god_rest_ye_merry_raw_notes,
    "crescent_silent_night": _silent_night_raw_notes,
}


def build_carol_head_events(
    preset_id: str,
    head_chords: Sequence[ChordSymbol],
    rng: Mulberry32,
    variation: str = "A",  # "A" | "A_prime" | "A_climax"
) -> tuple[list[SoloNoteEvent], FactorOracle]:
    """Build exact SoloNoteEvent sequence & seeded FactorOracle for a Public-Domain Christmas carol.

    - `variation="A"`: Pure, crystalline jazz statement of the carol melody.
    - `variation="A_prime"`: Subtle jazz inflection (gentle offbeat syncopated anticipations on 2-3
      interior downbeats while preserving every single iconic pitch verbatim!).
    - `variation="A_climax"`: Final Head Out return with soulful jazz phrasing & warm turnaround breath.
    """
    raw = CAROL_BUILDERS[preset_id]()
    n_bars = len(head_chords)
    oracle = FactorOracle()
    events: list[SoloNoteEvent] = []
    prev_midi: int | None = None

    for idx, (st, dur, midi, ph_idx, is_start, is_end) in enumerate(raw):
        eff_st = st
        eff_dur = dur

        # Subtle jazz phrasing anticipation on A' / A'' (anticipate selected interior beat-2/3 notes by an 8th)
        if variation in ("A_prime", "A_climax") and not is_start and not is_end and idx > 0:
            in_bar = st % 4.0
            prev_end = events[-1].start_beat + events[-1].duration_beat
            if in_bar in (2.0,) and dur >= 1.0 and (st - prev_end) >= -0.05 and events[-1].duration_beat >= 1.0:
                if rng.random() < (0.32 if variation == "A_prime" else 0.42):
                    # Shorten previous quarter to an eighth and anticipate this chord tone on the '&' of Beat 2!
                    prev_ev = events[-1]
                    events[-1] = SoloNoteEvent(
                        start_beat=prev_ev.start_beat,
                        duration_beat=round(prev_ev.duration_beat - 0.5, 4),
                        midi=prev_ev.midi,
                        chord_idx=prev_ev.chord_idx,
                        phrase_idx=prev_ev.phrase_idx,
                        is_phrase_start=prev_ev.is_phrase_start,
                        is_phrase_end=prev_ev.is_phrase_end,
                        is_enclosure_approach=prev_ev.is_enclosure_approach,
                        is_strong_target=prev_ev.is_strong_target,
                        is_syncopated_hold=prev_ev.is_syncopated_hold,
                        prev_leap_semitones=prev_ev.prev_leap_semitones,
                        is_motif_recall=prev_ev.is_motif_recall,
                    )
                    eff_st = round(st - 0.5, 4)
                    eff_dur = round(dur + 0.5, 4)

        c_idx = max(0, min(n_bars - 1, int(max(0.0, eff_st) // 4.0)))
        ch = head_chords[c_idx]

        # Seed Factor Oracle with the carol's authentic scale-degree contour & duration classes
        if prev_midi is not None:
            sc = ch.scale_pitches_in_range(55, 86, exclude_avoid=False)
            if sc:
                i0 = min(range(len(sc)), key=lambda i: abs(sc[i] - prev_midi))
                i1 = min(range(len(sc)), key=lambda i: abs(sc[i] - midi))
                deg_delta = max(-6, min(6, i1 - i0))
            else:
                deg_delta = max(-6, min(6, midi - prev_midi))
        else:
            deg_delta = 0
        oracle.add_letter((deg_delta, classify_duration_beats(eff_dur)))

        in_b = eff_st % 4.0
        is_offbeat = abs((in_b % 1.0) - 0.5) < 0.08
        crosses_beat = math.floor(eff_st + eff_dur - 1e-4) > math.floor(eff_st)
        is_sync_hold = is_offbeat and crosses_beat
        leap = abs(midi - prev_midi) if prev_midi is not None else 0

        events.append(
            SoloNoteEvent(
                start_beat=round(eff_st, 4),
                duration_beat=round(eff_dur, 4),
                midi=midi,
                chord_idx=c_idx,
                phrase_idx=ph_idx,
                is_phrase_start=is_start,
                is_phrase_end=is_end,
                is_enclosure_approach=False,
                is_strong_target=(round(in_b, 2) in (0.0, 2.0) or is_end),
                is_syncopated_hold=is_sync_hold,
                prev_leap_semitones=leap,
                is_motif_recall=(variation != "A"),
            )
        )
        prev_midi = midi

    return events, oracle
