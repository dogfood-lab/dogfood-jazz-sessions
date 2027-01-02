"""Two-Horn Blue Note / Soul-Jazz Quintet Composition & Voicing Engine ('Wake Up' — Session 008).

Scores an original 16-bar G Minor / Bb Major Sunrise Hard-Bop & Soul-Jazz Quintet theme
('Wake Up') for Frontline Trumpet + Tenor Saxophone + Concert Grand Piano + Upright Bass +
Stick/Cross-Stick Jazz Drum Kit:
- Unmistakable two-note 'WAKE — UP!' syncopated horn call (staccato Beat-1 octave stab +
  soaring Beat-2& accented upper-ninth/fifth cry) answered by bluesy Dorian phrasing and a
  radiant Bb Major sunrise bridge.
- Crossing-free diatonic 2-horn frontline harmonizer (`harmonize_tenor_frontline`): pairs
  Trumpet staccato calls with tight lower-octave Tenor punches (`-12 st`) and harmonizes
  sustained melodic lines in idiomatic Blue Note 6ths, *So What* 4ths, and guide-tone 3rds
  with zero avoid-note clashes and smooth L1 voice-leading.
- 8-bar Two-Horn Call-and-Response Shout Chorus leading into the final Head Out + subtle
  brass background pads behind Chorus 2 of the Tenor Saxophone solo.
"""

from __future__ import annotations

import math
from typing import Sequence

from .factor_oracle import FactorOracle, classify_duration_beats
from .harmony_viterbi import ChordSymbol
from .melody_ir import SoloNoteEvent
from .prng import Mulberry32


# (start_beat, duration_beat, midi_pitch, phrase_idx, is_phrase_start, is_phrase_end)
_RawHornNote = tuple[float, float, int, int, bool, bool]


def _wake_up_trumpet_raw() -> list[_RawHornNote]:
    """16-bar G Minor / Bb Major 'Wake Up!' Trumpet lead score (64 beats, 0 avoid clashes).

    Chords:
      A1 (Bars 0-3):  Gm9 | C13 | Gm9 | C13
      A2 (Bars 4-7):  Ebmaj7#11 | D7alt | Gm9 | G13
      B  (Bars 8-11): Cm9 | F13 | Bbmaj9 | Ebmaj7#11
      A3 (Bars 12-15): Am7b5 | D7b9 | Gm9 | D7alt
    """
    return [
        # Phrase 0 (Bars 0-1, Gm9 -> C13): "wake... WAKE — UP! ... step into the sun"
        (-0.5, 0.45, 62, 0, True, False),    # D4 pickup
        (0.0, 0.34, 67, 0, False, False),    # G4 staccato "WAKE!"
        (1.5, 1.85, 69, 0, False, False),    # A4 syncopated 9th cry "UP!"
        (3.5, 0.48, 70, 0, False, False),    # Bb4 pickup into C13
        (4.0, 0.50, 69, 0, False, False),    # A4 (13th of C13)
        (4.5, 0.50, 67, 0, False, False),    # G4 (5th)
        (5.0, 0.50, 64, 0, False, False),    # E4 (3rd of C13 - zero F avoid!)
        (5.5, 1.45, 62, 0, False, True),     # D4 (9th of C13)

        # Phrase 1 (Bars 2-3, Gm9 -> C13): higher answering "WAKE — UP!" call
        (8.0, 0.34, 67, 1, True, False),     # G4 staccato "WAKE!"
        (9.5, 0.50, 72, 1, False, False),    # C5
        (10.0, 1.45, 74, 1, False, False),   # D5 soaring "UP!"
        (11.5, 0.48, 76, 1, False, False),   # E5 pickup into C13
        (12.0, 0.95, 74, 1, False, False),   # D5 (9th of C13)
        (13.0, 0.50, 72, 1, False, False),   # C5
        (13.5, 1.55, 69, 1, False, True),    # A4 (13th of C13)

        # Phrase 2 (Bars 4-7, Ebmaj7#11 -> D7alt -> Gm9 -> G13): Lydian lift & altered turn
        (16.0, 0.95, 67, 2, True, False),    # G4 (3rd of Ebmaj7#11)
        (17.0, 0.50, 69, 2, False, False),   # A4 (#11)
        (17.5, 1.45, 70, 2, False, False),   # Bb4 (5th)
        (19.0, 0.95, 74, 2, False, False),   # D5 (M7)
        (20.0, 0.95, 72, 2, False, False),   # C5 (b7 of D7alt)
        (21.0, 0.95, 70, 2, False, False),   # Bb4 (b13 of D7alt)
        (22.0, 0.95, 68, 2, False, False),   # Ab4 (#11 of D7alt)
        (23.0, 0.95, 66, 2, False, False),   # F#4 (3rd of D7alt - zero A avoid!)
        (24.0, 2.20, 67, 2, False, False),   # G4 singing Gm9 resolution
        (27.0, 0.95, 69, 2, False, False),   # A4
        (28.0, 1.45, 71, 2, False, False),   # B4 (3rd of G13 - bright morning shift!)
        (29.5, 1.45, 74, 2, False, True),    # D5 (5th of G13)

        # Phrase 3 (Bars 8-11, Cm9 -> F13 -> Bbmaj9 -> Ebmaj7#11): Radiant Sunrise Bridge
        (32.0, 1.45, 75, 3, True, False),    # Eb5 (b3 of Cm9)
        (33.5, 0.50, 74, 3, False, False),   # D5 (9th)
        (34.0, 0.95, 72, 3, False, False),   # C5
        (35.0, 0.95, 70, 3, False, False),   # Bb4 (b7 of Cm9)
        (36.0, 1.45, 69, 3, False, False),   # A4 (3rd of F13 - zero Bb avoid!)
        (37.5, 0.50, 72, 3, False, False),   # C5
        (38.0, 1.65, 74, 3, False, False),   # D5 (13th of F13)
        (40.0, 1.45, 77, 3, False, False),   # F5 (5th of Bbmaj9 - golden sunrise crest!)
        (41.5, 0.50, 74, 3, False, False),   # D5 (3rd)
        (42.0, 0.95, 72, 3, False, False),   # C5 (9th)
        (43.0, 0.95, 69, 3, False, False),   # A4 (M7 of Bbmaj9)
        (44.0, 1.45, 70, 3, False, False),   # Bb4 (5th of Ebmaj7#11)
        (45.5, 0.50, 69, 3, False, False),   # A4 (#11)
        (46.0, 1.50, 67, 3, False, True),    # G4 (3rd of Ebmaj7#11)

        # Phrase 4 (Bars 12-15, Am7b5 -> D7b9 -> Gm9 -> D7alt): Hard-bop return & final WAKE-UP!
        (48.0, 0.95, 72, 4, True, False),    # C5 (b3 of Am7b5)
        (49.0, 1.45, 75, 4, False, False),   # Eb5 (b5 blue cry!)
        (50.5, 1.10, 74, 4, False, False),   # D5 (11th)
        (52.0, 0.50, 72, 4, False, False),   # C5 (b7 of D7b9)
        (52.5, 0.50, 69, 4, False, False),   # A4 (5th of D7b9)
        (53.0, 0.95, 66, 4, False, False),   # F#4 (3rd of D7b9)
        (54.0, 0.95, 63, 4, False, False),   # Eb4 (b9 of D7b9)
        (55.0, 0.85, 62, 4, False, False),   # D4
        (56.0, 0.34, 67, 4, False, False),   # G4 staccato "WAKE!"
        (57.5, 2.45, 74, 4, False, True),    # D5 soaring "UP!" home anchor (leaves Bar 15 turnaround open!)
    ]


def harmonize_tenor_frontline(
    trumpet_events: Sequence[SoloNoteEvent],
    chords: Sequence[ChordSymbol],
    bar_offset: int = 0,
) -> list[SoloNoteEvent]:
    """Compose crossing-free Blue Note Tenor Saxophone frontline harmony below Trumpet.

    - Staccato 'WAKE!' punches (`duration_beat <= 0.38`): tight lower-octave unison punch (`-12 st`)
      for maximum 2-horn brass+reed weight.
    - Sustained & lyrical notes: chord-scale 6th (`-8/-9 st`), *So What* 4th (`-5 st`), or 3rd
      (`-3/-4 st`) strictly excluding avoid notes and minimizing L1 step jump from previous Tenor note.
    """
    tenor: list[SoloNoteEvent] = []
    prev_t_midi: int | None = None
    n_ch = len(chords)

    for ev in trumpet_events:
        local_Idx = max(0, min(n_ch - 1, ev.chord_idx - bar_offset))
        ch = chords[local_Idx]

        if ev.duration_beat <= 0.38:
            chosen = max(48, ev.midi - 12)
            # Ensure even octave stab avoids rare clash (G4 -> G3 on Gm9 is tonic = 0 clashes)
            if (chosen % 12) in ch.avoid_pcs:
                cands = ch.scale_pitches_in_range(48, ev.midi - 3, exclude_avoid=True)
                chosen = min(cands, key=lambda p: abs(p - (ev.midi - 7))) if cands else (ev.midi - 7)
        else:
            lo_p = max(48, ev.midi - 10)
            hi_p = max(lo_p, ev.midi - 3)
            cands = ch.scale_pitches_in_range(lo_p, hi_p, exclude_avoid=True)
            if not cands:
                cands = ch.scale_pitches_in_range(46, max(47, ev.midi - 2), exclude_avoid=True)
            if not cands:
                chosen = max(48, ev.midi - 7)
            else:
                def _score(cand: int) -> float:
                    interval = ev.midi - cand
                    # Prefer rich Blue Note sixths (8-9 st), fourths (5 st), and thirds (3-4 st)
                    int_pref = {8: 0.0, 9: 0.05, 5: 0.12, 4: 0.20, 3: 0.25, 7: 0.30}.get(interval, 0.75)
                    pc = cand % 12
                    func_bonus = -0.22 if pc in ch.guide_pcs else (-0.12 if pc in ch.chord_pcs else 0.0)
                    vl_pen = (0.09 * abs(cand - prev_t_midi)) if prev_t_midi is not None else 0.0
                    return int_pref + func_bonus + vl_pen

                chosen = min(cands, key=_score)

        leap = abs(chosen - prev_t_midi) if prev_t_midi is not None else 0
        tenor.append(
            SoloNoteEvent(
                start_beat=ev.start_beat,
                duration_beat=ev.duration_beat,
                midi=chosen,
                chord_idx=ev.chord_idx,
                phrase_idx=ev.phrase_idx,
                is_phrase_start=ev.is_phrase_start,
                is_phrase_end=ev.is_phrase_end,
                is_enclosure_approach=False,
                is_strong_target=ev.is_strong_target,
                is_syncopated_hold=ev.is_syncopated_hold,
                prev_leap_semitones=leap,
                is_motif_recall=ev.is_motif_recall,
            )
        )
        prev_t_midi = chosen

    return tenor


def build_wake_up_head(
    unit_chords: Sequence[ChordSymbol],
    rng: Mulberry32,
    is_head_out: bool = False,
) -> tuple[list[SoloNoteEvent], list[SoloNoteEvent], tuple[float, ...], FactorOracle]:
    """Build (trumpet_local_events, tenor_local_events, ensemble_kick_beats, seeded_oracle)."""
    raw = _wake_up_trumpet_raw()
    n_bars = len(unit_chords)
    oracle = FactorOracle()
    trp: list[SoloNoteEvent] = []
    prev_midi: int | None = None

    for st, dur, midi, ph_idx, is_start, is_end in raw:
        eff_midi = midi
        # Subtle high-energy lift on final Head Out 'UP!' climax!
        if is_head_out and st == 57.5:
            eff_midi = 79  # Soaring high G5 tonic bell on the final Head Out!

        c_idx = max(0, min(n_bars - 1, int(max(0.0, st) // 4.0)))
        ch = unit_chords[c_idx]
        if prev_midi is not None:
            sc = ch.scale_pitches_in_range(55, 86, exclude_avoid=False)
            if sc:
                i0 = min(range(len(sc)), key=lambda i: abs(sc[i] - prev_midi))
                i1 = min(range(len(sc)), key=lambda i: abs(sc[i] - eff_midi))
                deg_delta = max(-6, min(6, i1 - i0))
            else:
                deg_delta = max(-6, min(6, eff_midi - prev_midi))
        else:
            deg_delta = 0
        oracle.add_letter((deg_delta, classify_duration_beats(dur)))

        in_b = st % 4.0
        is_off = abs((in_b % 1.0) - 0.5) < 0.08
        crosses = math.floor(st + dur - 1e-4) > math.floor(st)
        leap = abs(eff_midi - prev_midi) if prev_midi is not None else 0

        trp.append(
            SoloNoteEvent(
                start_beat=round(st, 4),
                duration_beat=round(dur, 4),
                midi=eff_midi,
                chord_idx=c_idx,
                phrase_idx=ph_idx,
                is_phrase_start=is_start,
                is_phrase_end=is_end,
                is_enclosure_approach=False,
                is_strong_target=(round(in_b, 2) in (0.0, 2.0) or is_end),
                is_syncopated_hold=(is_off and crosses),
                prev_leap_semitones=leap,
                is_motif_recall=is_head_out,
            )
        )
        prev_midi = eff_midi

    ten = harmonize_tenor_frontline(trp, unit_chords, bar_offset=0)
    # Ensemble rhythm-section kick accents locked to the three 'WAKE — UP!' punches!
    kick_beats = (0.0, 1.5, 8.0, 9.5, 56.0, 57.5)
    return trp, ten, kick_beats, oracle


def build_quintet_shout_chorus(
    shout_chords: Sequence[ChordSymbol],
) -> tuple[list[SoloNoteEvent], list[SoloNoteEvent], tuple[float, ...]]:
    """8-bar Art Blakey / Horace Silver two-horn shout chorus leading into Head Out.

    Chords (8 bars): Gm9 | C13 | Gm9 | C13 | Ebmaj7#11 | D7alt | Gm9 | D7alt
    """
    raw_shout: list[_RawHornNote] = [
        # Bars 0-1: Tight two-horn syncopated shout riff 1
        (0.0, 0.34, 74, 0, True, False),     # D5 stab
        (1.5, 0.34, 76, 0, False, False),    # E5 stab
        (2.5, 1.35, 79, 0, False, False),    # G5 cry!
        (4.5, 0.50, 76, 0, False, False),    # E5 (3rd of C13)
        (5.0, 0.50, 74, 0, False, False),    # D5
        (5.5, 1.35, 69, 0, False, True),     # A4 (13th of C13)
        # Bars 2-3: Answering ascending brass+reed pyramid!
        (8.0, 0.34, 67, 1, True, False),     # G4 stab
        (9.5, 0.34, 70, 1, False, False),    # Bb4 stab
        (10.5, 1.35, 74, 1, False, False),   # D5
        (12.5, 0.50, 76, 1, False, False),   # E5 (C13)
        (13.0, 1.80, 79, 1, False, True),    # G5
        # Bars 4-7: Soaring Ebmaj7#11 -> D7alt -> Gm9 shout climax (leaves Bar 7 open for Head Out pickup!)
        (16.0, 1.45, 79, 2, True, False),    # G5 (3rd of Ebmaj7#11)
        (17.5, 0.50, 77, 2, False, False),   # F5 (9th)
        (18.0, 1.65, 74, 2, False, False),   # D5 (M7)
        (20.0, 0.95, 75, 2, False, False),   # Eb5 (b9 of D7alt)
        (21.0, 0.95, 72, 2, False, False),   # C5 (b7)
        (22.0, 0.95, 70, 2, False, False),   # Bb4 (b13)
        (23.0, 0.90, 66, 2, False, False),   # F#4 (3rd of D7alt)
        (24.0, 2.60, 67, 2, False, True),    # G4 -> clean 5.4-beat turnaround breath into Head Out!
    ]
    trp = [
        SoloNoteEvent(
            start_beat=st,
            duration_beat=dur,
            midi=m,
            chord_idx=min(len(shout_chords) - 1, int(st // 4.0)),
            phrase_idx=ph,
            is_phrase_start=s_fl,
            is_phrase_end=e_fl,
            is_enclosure_approach=False,
            is_strong_target=True,
            is_syncopated_hold=((st % 1.0) == 0.5),
            prev_leap_semitones=2,
            is_motif_recall=True,
        )
        for st, dur, m, ph, s_fl, e_fl in raw_shout
    ]
    ten = harmonize_tenor_frontline(trp, shout_chords, bar_offset=0)
    kicks = (0.0, 1.5, 2.5, 8.0, 9.5, 10.5, 16.0, 24.0)
    return trp, ten, kicks


def build_trumpet_background_pads(
    chords: Sequence[ChordSymbol],
    global_start_bar: int,
    phrase_offset: int,
) -> list[SoloNoteEvent]:
    """Soft guide-tone Trumpet background swells behind the final 8 bars of Tenor Sax Solo 2."""
    bg: list[SoloNoteEvent] = []
    # Enter gently on the Sunrise Bridge (bar +8 of the 16-bar chorus) for 6 bars of warm brass halo
    for local_bar in (8, 10, 12, 14):
        if local_bar >= len(chords):
            break
        ch = chords[local_bar]
        # Pick warm middle-register guide/tension tone (F4..D5) free of avoid notes
        cands = [
            p for p in range(64, 74)
            if (p % 12) in (ch.guide_pcs | ch.tension_pcs) and (p % 12) not in ch.avoid_pcs
        ]
        pitch = cands[len(cands) // 2] if cands else 67
        bg.append(
            SoloNoteEvent(
                start_beat=(global_start_bar + local_bar) * 4.0 + 1.5,
                duration_beat=2.2,
                midi=pitch,
                chord_idx=global_start_bar + local_bar,
                phrase_idx=phrase_offset + local_bar,
                is_phrase_start=True,
                is_phrase_end=True,
                is_enclosure_approach=False,
                is_strong_target=False,
                is_syncopated_hold=True,
                prev_leap_semitones=2,
                is_motif_recall=False,
            )
        )
    return bg


def build_amber_head(
    unit_chords: Sequence[ChordSymbol],
    is_head_out: bool = False,
) -> tuple[list[SoloNoteEvent], list[SoloNoteEvent], FactorOracle]:
    """Hand-scored 12-bar 'Amber on the Ledger (417)' Trumpet + Tenor frontline nocturne.

    Chords (12 bars):
      Phrase 0 (Bars 0-3):  Cm9 | Fm9 | Bb13 | Ebmaj9
      Phrase 1 (Bars 4-7):  Abmaj7#11 | Dm7b5 | G7alt | Cm9
      Phrase 2 (Bars 8-11): Ebmaj7#11 | Abmaj7#11 | Dm7b5 | G7alt

    Zero avoid-note clashes; weaves a lyrical 4-note rising sigh, 1 glowing sustained
    bell tone on Bb13, and a 7-note descending twilight arc into Ebmaj9 (the 4-1-7 motif).
    """
    raw: list[_RawHornNote] = [
        # Phrase 0 (Bars 0-3, Cm9 -> Fm9 -> Bb13 -> Ebmaj9): The 4-1-7 Twilight Theme
        (0.0, 0.92, 70, 0, True, False),     # Bb4 (b7 of Cm9)
        (1.0, 0.48, 72, 0, False, False),    # C5 (root)
        (1.5, 1.42, 74, 0, False, False),    # D5 (9th)
        (3.0, 0.92, 75, 0, False, False),    # Eb5 (b3) [4 rising notes]
        (4.0, 1.42, 79 if is_head_out else 77, 0, False, False),  # F5/G5 on Fm9
        (5.5, 0.48, 75, 0, False, False),    # Eb5 (b7 of Fm9)
        (6.0, 0.92, 72, 0, False, False),    # C5 (5th)
        (7.0, 0.92, 70, 0, False, False),    # Bb4 (11th)
        (8.0, 2.42, 74, 0, False, False),    # D5 (3rd of Bb13 — 1 suspended amber bell)
        (10.5, 0.48, 72, 0, False, False),   # C5 (9th)
        (11.0, 0.92, 70, 0, False, False),   # Bb4 (root)
        (12.0, 0.48, 67, 0, False, False),   # G4 (3rd of Ebmaj9) [7-note twilight arc]
        (12.5, 0.48, 70, 0, False, False),   # Bb4 (5th)
        (13.0, 0.48, 74, 0, False, False),   # D5 (M7)
        (13.5, 0.48, 77, 0, False, False),   # F5 (9th)
        (14.0, 0.48, 75, 0, False, False),   # Eb5 (root)
        (14.5, 0.48, 74, 0, False, False),   # D5 (M7)
        (15.0, 1.45, 70, 0, False, True),    # Bb4 (5th — settles softly)

        # Phrase 1 (Bars 4-7, Abmaj7#11 -> Dm7b5 -> G7alt -> Cm9): Forge Amber Lift
        (17.0, 0.92, 72, 1, True, False),    # C5 (3rd of Abmaj7#11)
        (18.0, 0.92, 74, 1, False, False),   # D5 (#11 Lydian amber glow)
        (19.0, 0.92, 75, 1, False, False),   # Eb5 (5th)
        (20.0, 1.42, 77, 1, False, False),   # F5 (b3 of Dm7b5)
        (21.5, 0.48, 74, 1, False, False),   # D5 (root)
        (22.0, 0.92, 72, 1, False, False),   # C5 (b7)
        (23.0, 0.92, 68, 1, False, False),   # Ab4 (b5 cry)
        (24.0, 1.42, 71, 1, False, False),   # B4 (3rd of G7alt)
        (25.5, 0.92, 75, 1, False, False),   # Eb5 (b13 of G7alt)
        (26.5, 0.48, 73, 1, False, False),   # Db5 (#11)
        (27.0, 0.92, 71, 1, False, False),   # B4 (3rd)
        (28.0, 0.92, 74, 1, False, False),   # D5 (9th of Cm9)
        (29.0, 2.35, 72, 1, False, True),    # C5 (tonic home)

        # Phrase 2 (Bars 8-11, Ebmaj7#11 -> Abmaj7#11 -> Dm7b5 -> G7alt): Closing the Ledger
        (32.0, 0.92, 67, 2, True, False),    # G4 (3rd of Ebmaj7#11)
        (33.0, 0.92, 69, 2, False, False),   # A4 (#11 Lydian shimmer)
        (34.0, 0.92, 70, 2, False, False),   # Bb4 (5th)
        (35.0, 0.92, 74, 2, False, False),   # D5 (M7)
        (36.0, 1.42, 79 if is_head_out else 77, 2, False, False),  # F5 -> G5 Head Out crest
        (37.5, 0.92, 74, 2, False, False),   # D5 (#11 of Abmaj7#11)
        (38.5, 1.42, 72, 2, False, False),   # C5 (3rd)
        (40.0, 0.92, 68, 2, False, False),   # Ab4 (b5 of Dm7b5)
        (41.0, 0.92, 72, 2, False, False),   # C5 (b7)
        (42.0, 0.92, 77, 2, False, False),   # F5 (b3)
        (43.0, 0.92, 76, 2, False, False),   # E5 (9th of D Locrian nat2)
        (44.0, 0.92, 75, 2, False, False),   # Eb5 (b13 of G7alt)
        (45.0, 1.42, 71, 2, False, False),   # B4 (3rd)
        (46.5, 1.10, 67, 2, False, True),    # G4 (root turnaround)
    ]

    oracle = FactorOracle()
    trp: list[SoloNoteEvent] = []
    prev_midi: int | None = None
    n_bars = len(unit_chords)

    for st, dur, midi, ph_idx, is_start, is_end in raw:
        c_idx = max(0, min(n_bars - 1, int(max(0.0, st) // 4.0)))
        ch = unit_chords[c_idx]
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
        oracle.add_letter((deg_delta, classify_duration_beats(dur)))

        in_b = st % 4.0
        is_off = abs((in_b % 1.0) - 0.5) < 0.08
        crosses = math.floor(st + dur - 1e-4) > math.floor(st)
        leap = abs(midi - prev_midi) if prev_midi is not None else 0

        trp.append(
            SoloNoteEvent(
                start_beat=round(st, 4),
                duration_beat=round(dur, 4),
                midi=midi,
                chord_idx=c_idx,
                phrase_idx=ph_idx,
                is_phrase_start=is_start,
                is_phrase_end=is_end,
                is_enclosure_approach=False,
                is_strong_target=(round(in_b, 2) in (0.0, 2.0) or is_end),
                is_syncopated_hold=(is_off and crosses),
                prev_leap_semitones=leap,
                is_motif_recall=is_head_out,
            )
        )
        prev_midi = midi

    ten = harmonize_tenor_frontline(trp, unit_chords, bar_offset=0)
    return trp, ten, oracle
