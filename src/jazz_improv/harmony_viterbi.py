"""Layer 1: Z12 Chord-Scale Geometry, Crossing-Free L1 Viterbi Voice-Leading,
6-String Fretboard Solver, and Metric-Hierarchy Walking/Ballad Bass.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Sequence

from .prng import Mulberry32


NOTE_TO_PC: dict[str, int] = {
    "C": 0, "B#": 0,
    "C#": 1, "Db": 1,
    "D": 2,
    "D#": 3, "Eb": 3,
    "E": 4, "Fb": 4,
    "F": 5, "E#": 5,
    "F#": 6, "Gb": 6,
    "G": 7,
    "G#": 8, "Ab": 8,
    "A": 9,
    "A#": 10, "Bb": 10,
    "B": 11, "Cb": 11,
}

PC_NAMES = ("C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")

# Standard 6-string guitar tuning: E2, A2, D3, G3, B3, E4
GUITAR_OPEN_STRINGS: tuple[int, ...] = (40, 45, 50, 55, 59, 64)


@dataclass(frozen=True)
class ChordScaleSpec:
    """Mark Levine chord-scale functional pitch-class partition (mod 12 from root)."""

    quality: str
    mode_name: str
    scale: tuple[int, ...]
    guide_tones: tuple[int, ...]
    chord_tones: tuple[int, ...]
    tensions: tuple[int, ...]
    avoid_notes: tuple[int, ...]


# Exact table from Carbon Deep Research Layer 1 specification
CHORD_SCALE_TABLE: dict[str, ChordScaleSpec] = {
    "maj7": ChordScaleSpec(
        quality="maj7",
        mode_name="Ionian",
        scale=(0, 2, 4, 5, 7, 9, 11),
        guide_tones=(4, 11),
        chord_tones=(0, 4, 7, 11),
        tensions=(2, 9),
        avoid_notes=(5,),
    ),
    "maj9": ChordScaleSpec(
        quality="maj9",
        mode_name="Ionian",
        scale=(0, 2, 4, 5, 7, 9, 11),
        guide_tones=(4, 11),
        chord_tones=(0, 4, 7, 11),
        tensions=(2, 9),
        avoid_notes=(5,),
    ),
    "maj7#11": ChordScaleSpec(
        quality="maj7#11",
        mode_name="Lydian",
        scale=(0, 2, 4, 6, 7, 9, 11),
        guide_tones=(4, 11),
        chord_tones=(0, 4, 7, 11),
        tensions=(2, 6, 9),
        avoid_notes=(),
    ),
    "m7": ChordScaleSpec(
        quality="m7",
        mode_name="Dorian",
        scale=(0, 2, 3, 5, 7, 9, 10),
        guide_tones=(3, 10),
        chord_tones=(0, 3, 7, 10),
        tensions=(2, 5, 9),
        avoid_notes=(),
    ),
    "m9": ChordScaleSpec(
        quality="m9",
        mode_name="Dorian",
        scale=(0, 2, 3, 5, 7, 9, 10),
        guide_tones=(3, 10),
        chord_tones=(0, 3, 7, 10),
        tensions=(2, 5, 9),
        avoid_notes=(),
    ),
    "m6": ChordScaleSpec(
        quality="m6",
        mode_name="Melodic Minor",
        scale=(0, 2, 3, 5, 7, 9, 11),
        guide_tones=(3, 9),
        chord_tones=(0, 3, 7, 9),
        tensions=(2, 5, 11),
        avoid_notes=(),
    ),
    "m6/9": ChordScaleSpec(
        quality="m6/9",
        mode_name="Melodic Minor",
        scale=(0, 2, 3, 5, 7, 9, 11),
        guide_tones=(3, 9),
        chord_tones=(0, 2, 3, 7, 9),
        tensions=(5, 11),
        avoid_notes=(),
    ),
    "m7phryg": ChordScaleSpec(
        quality="m7phryg",
        mode_name="Phrygian",
        scale=(0, 1, 3, 5, 7, 8, 10),
        guide_tones=(3, 10),
        chord_tones=(0, 3, 7, 10),
        tensions=(5,),
        avoid_notes=(1, 8),
    ),
    "7": ChordScaleSpec(
        quality="7",
        mode_name="Mixolydian",
        scale=(0, 2, 4, 5, 7, 9, 10),
        guide_tones=(4, 10),
        chord_tones=(0, 4, 7, 10),
        tensions=(2, 9),
        avoid_notes=(5,),
    ),
    "13": ChordScaleSpec(
        quality="13",
        mode_name="Mixolydian",
        scale=(0, 2, 4, 5, 7, 9, 10),
        guide_tones=(4, 10),
        chord_tones=(0, 4, 7, 10),
        tensions=(2, 9),
        avoid_notes=(5,),
    ),
    "m7b5": ChordScaleSpec(
        quality="m7b5",
        mode_name="Locrian nat2",
        scale=(0, 2, 3, 5, 6, 8, 10),
        guide_tones=(3, 6, 10),
        chord_tones=(0, 3, 6, 10),
        tensions=(2, 5, 8),
        avoid_notes=(1,),
    ),
    "7alt": ChordScaleSpec(
        quality="7alt",
        mode_name="Altered",
        scale=(0, 1, 3, 4, 6, 8, 10),
        guide_tones=(4, 10),
        chord_tones=(0, 4, 10),
        tensions=(1, 3, 6, 8),
        avoid_notes=(7,),
    ),
    "7b9": ChordScaleSpec(
        quality="7b9",
        mode_name="Half-Whole Diminished",
        scale=(0, 1, 3, 4, 6, 7, 9, 10),
        guide_tones=(4, 10),
        chord_tones=(0, 4, 7, 10),
        tensions=(1, 3, 6, 9),
        avoid_notes=(),
    ),
}

_CHORD_RE = re.compile(r"^([A-G][#b]?)(maj7#11|maj9|maj7|m7phryg|m7b5|m9|m7|m6/9|m6|7alt|7b9|13|7)$")


@dataclass(frozen=True)
class ChordSymbol:
    """Parsed chord symbol with absolute Z12 sets."""

    symbol: str
    root_pc: int
    quality: str
    spec: ChordScaleSpec

    @property
    def scale_pcs(self) -> frozenset[int]:
        return frozenset((self.root_pc + d) % 12 for d in self.spec.scale)

    @property
    def guide_pcs(self) -> frozenset[int]:
        return frozenset((self.root_pc + d) % 12 for d in self.spec.guide_tones)

    @property
    def chord_pcs(self) -> frozenset[int]:
        return frozenset((self.root_pc + d) % 12 for d in self.spec.chord_tones)

    @property
    def tension_pcs(self) -> frozenset[int]:
        return frozenset((self.root_pc + d) % 12 for d in self.spec.tensions)

    @property
    def avoid_pcs(self) -> frozenset[int]:
        return frozenset((self.root_pc + d) % 12 for d in self.spec.avoid_notes)

    def scale_pitches_in_range(self, lo: int, hi: int, exclude_avoid: bool = False) -> list[int]:
        pcs = self.scale_pcs - (self.avoid_pcs if exclude_avoid else frozenset())
        return [p for p in range(lo, hi + 1) if (p % 12) in pcs]


def parse_chord(symbol: str) -> ChordSymbol:
    clean = symbol.strip().replace("♯", "#").replace("♭", "b")
    m = _CHORD_RE.match(clean)
    if not m:
        raise ValueError(f"Unsupported chord symbol: {symbol!r}")
    root_str, qual = m.group(1), m.group(2)
    return ChordSymbol(
        symbol=clean,
        root_pc=NOTE_TO_PC[root_str],
        quality=qual,
        spec=CHORD_SCALE_TABLE[qual],
    )


def _realize_ascending_templates(
    root_pc: int,
    templates: Sequence[tuple[int, ...]],
    lo: int,
    hi: int,
) -> list[tuple[int, ...]]:
    """Expand interval-offset templates into strictly ascending MIDI tuples inside [lo, hi]."""
    seen: set[tuple[int, ...]] = set()
    out: list[tuple[int, ...]] = []
    for base_oct in range(2, 6):
        root_midi = 12 * (base_oct + 1) + root_pc
        for tmpl in templates:
            voicing = tuple(root_midi + off for off in tmpl)
            if voicing[0] >= lo and voicing[-1] <= hi and voicing not in seen:
                seen.add(voicing)
                out.append(voicing)
    return sorted(out)


def generate_modal_quartal_candidates(
    chord: ChordSymbol,
    lo: int = 48,
    hi: int = 76,
) -> list[tuple[int, ...]]:
    """5-voice diatonic So What & McCoy Tyner quartal voicings."""
    q = chord.quality
    if q == "m6/9":
        templates = ((0, 3, 7, 9, 14), (-3, 2, 7, 12, 15))
    elif q in ("m7", "m9", "m7phryg"):
        # Canonical Bill Evans 'So What' (1-4-b7-b3-5 -> [0,5,10,15,19]) + safe diatonic quartal
        templates = (
            (0, 5, 10, 15, 19),     # So What (Dm9: D3-G3-C4-F4-A4; Em7: E3-A3-D4-G4-B4)
            (5, 10, 15, 19, 24),    # Upper quartal (4-b7-b3-5-1, stays strictly diatonic!)
        )
    elif q in ("maj7", "maj7#11"):
        # Diatonic Lydian So What: 1-#4-7-3-5 ([0,6,11,16,19]) + Lydian upper quartal (always has M7 + #11)
        templates = (
            (0, 6, 11, 16, 19),     # Fmaj7#11: F3-B3-E4-A4-C5
            (4, 9, 14, 19, 23),     # Upper quartal from 3rd
        )
    elif q in ("7", "13"):
        # McCoy Tyner quartal G13: b7-3-13-9-5 (from root: [-2, 4, 9, 14, 19])
        templates = (
            (-2, 4, 9, 14, 19),     # G13: F3-B3-E4-A4-D5 (1-voice lift from Fmaj7#11!)
            (4, 9, 14, 19, 22),     # Quartal from 3rd
            (0, 5, 10, 14, 19),     # 13sus4 quartal
        )
    else:
        templates = ((0, 5, 10, 15, 19),)
    return _realize_ascending_templates(chord.root_pc, templates, lo=lo, hi=hi)


def generate_bebop_rootless_candidates(
    chord: ChordSymbol,
    lo: int = 52,
    hi: int = 73,
) -> list[tuple[int, ...]]:
    """Bill Evans Type A (3rd bottom) & Type B (7th bottom) rootless 4-voice LH voicings."""
    q = chord.quality
    if q in ("m7", "m9"):
        templates = (
            (3, 7, 10, 14),     # Type A: b3-5-b7-9
            (-2, 2, 3, 7),      # Close Type B variant
            (10, 14, 15, 19),   # Type B: b7-9-b3-5
            (-2, 2, 5, 9),      # Type B (Gm7: F3-A3-C4-E4 alt)
            (3, 7, 10, 14),
            (10 - 12, 14 - 12, 15 - 12, 19 - 12),
        )
        # Ensure canonical Type B (b7-9-b3-5 -> offsets 10,14,15,19 -> e.g. Gm7: F,A,Bb,D)
        # AND drop-2 / tight Evans Type B (b3-5-b7-9 in upper octave, e.g. Gm7: Bb3-D4-F4-A4)
        templates = (
            (3, 7, 10, 14),       # Type A (Gm7: Bb3-D4-F4-A4)
            (-2, 2, 3, 7),        # Type B (Gm7: F3-A3-Bb3-D4)
            (3, 5, 10, 14),       # Type A with 11th
        )
    elif q == "13":
        templates = (
            (4, 9, 10, 14),       # Type A C13: 3-13-b7-9
            (-2, 2, 4, 9),        # Type B C13: b7-9-3-13 (Bb3-D4-E4-A4 -> 1 st from Gm7!)
        )
    elif q == "7":
        templates = (
            (4, 9, 10, 14),       # Type A C13: 3-13-b7-9
            (-2, 2, 4, 9),        # Type B C13: b7-9-3-13
            (4, 7, 10, 14),       # Type A C9
            (-2, 2, 4, 7),        # Type B C9
        )
    elif q in ("maj7", "maj9", "maj7#11"):
        templates = (
            (4, 7, 11, 14),       # Type A: 3-5-7-9 (Fmaj7: A3-C4-E4-G4)
            (-1, 2, 4, 7),        # Type B: 7-9-3-5 (Fmaj7: E3-G3-A3-C4)
            (4, 7, 9, 14),        # Type A 6/9: 3-5-6-9
            (-3, 2, 4, 7),        # Type B 6/9
        )
    elif q == "m6/9":
        templates = ((3, 7, 9, 14), (-3, 2, 3, 7), (-3, 3, 7, 14))
    elif q == "m6":
        templates = (
            (3, 7, 9, 14),        # Type A m6/9: b3-5-6-9
            (-3, 2, 3, 7),        # Type B m6/9: 6-9-b3-5
            (-5, 0, 3, 9),        # Second-inversion plagal m6 (F3-Bb3-Db4-G4)
        )
    elif q == "7alt":
        templates = (
            (4, 8, 10, 13),       # Type A: 3-b13-b7-b9
            (4, 8, 10, 15),       # Type A: 3-b13-b7-#9
            (-2, 1, 4, 8),        # Type B: b7-b9-3-b13
            (-2, 3, 4, 8),        # Type B: b7-#9-3-b13
            (6, 10, 13, 16),      # Tritone-sub Type A (D7alt: Ab3-C4-Eb4-F#4 -> 3 st from Fmaj7!)
            (-6, -2, 1, 4),       # Same an octave lower
        )
    elif q == "m7b5":
        templates = (
            (3, 6, 10, 14),       # Type A: b3-b5-b7-9
            (-2, 2, 3, 6),        # Type B: b7-9-b3-b5
            (0, 3, 6, 10),        # Root-position shell
        )
    else:  # 7b9
        templates = (
            (4, 7, 10, 13),
            (-2, 1, 4, 7),
        )
    return _realize_ascending_templates(chord.root_pc, templates, lo=lo, hi=hi)


def is_playable_guitar_voicing(
    voicing: tuple[int, ...],
    max_fret: int = 12,
    max_span: int = 4,
    open_strings: tuple[int, ...] = GUITAR_OPEN_STRINGS,
) -> tuple[tuple[int, int], ...] | None:
    """Return a valid monotonic (string_idx, fret) grip with active fret span <= max_span, or None."""
    n_notes = len(voicing)
    if n_notes == 0 or n_notes > len(open_strings):
        return None
    best: tuple[tuple[int, int], ...] | None = None
    best_score = 10**9

    def dfs(ni: int, min_str: int, chosen: list[tuple[int, int]]) -> None:
        nonlocal best, best_score
        if ni == n_notes:
            fretted = [f for _, f in chosen if f > 0]
            if fretted and (max(fretted) - min(fretted)) > max_span:
                return
            score = (max(fretted) if fretted else 0) + (
                (max(fretted) - min(fretted)) * 3 if fretted else 0
            )
            if score < best_score:
                best_score = score
                best = tuple(chosen)
            return
        pitch = voicing[ni]
        for s in range(min_str, len(open_strings) - (n_notes - 1 - ni)):
            fret = pitch - open_strings[s]
            if 0 <= fret <= max_fret:
                chosen.append((s, fret))
                dfs(ni + 1, s + 1, chosen)
                chosen.pop()

    dfs(0, 0, [])
    return best


def generate_bossa_guitar_candidates(
    chord: ChordSymbol,
    lo: int = 40,
    hi: int = 67,
    max_span: int = 4,
) -> list[tuple[int, ...]]:
    """Playable 4-note 6-string guitar grips (root/shell + upper tensions, span <= 4 frets)."""
    q = chord.quality
    if q == "m6/9":
        templates = ((0, 3, 9, 14), (0, 9, 14, 15), (3, 9, 14, 19))
    elif q in ("m7", "m9"):
        templates = (
            (3, 10, 14, 19),     # Rootless Am9 grip (C3-G3-B3-E4)
            (0, 10, 14, 15),     # Root-position m9
            (0, 7, 10, 15),      # Drop-2 m7
            (0, 10, 15, 19),     # Standard jazz m7 (A2-G3-C4-E4)
            (0, 10, 14, 19),     # Open m9
        )
    elif q in ("7", "13"):
        templates = (
            (0, 10, 16, 21),     # Classic bossa 13 grip (G2-F3-B3-E4)
            (0, 10, 14, 16),     # Classic 9th grip
            (0, 4, 10, 14),      # Compact 9th
            (0, 10, 16, 19),     # Standard 7th
        )
    elif q in ("maj7", "maj7#11"):
        templates = (
            (0, 7, 11, 16),      # Classic maj7 (C3-G3-B3-E4)
            (0, 11, 14, 16),     # Classic maj9 (C3-B3-D4-E4)
            (0, 11, 16, 21),     # Open maj13 (F2-E3-A3-D4)
            (0, 4, 11, 14),      # Compact maj9
        )
    elif q == "m7b5":
        templates = (
            (0, 10, 15, 18),     # Classic Bm7b5 (B2-A3-D4-F4)
            (0, 6, 10, 15),      # Drop-2 m7b5 (B2-F3-A3-D4)
        )
    elif q == "7alt":
        templates = (
            (4, 10, 13, 20),     # E7alt/G# (Ab2-D3-F3-C4)
            (0, 10, 16, 20),     # E7b13 (E2-D3-G#3-C4)
            (0, 10, 15, 16),     # E7#9
            (0, 10, 13, 16),     # E7b9
        )
    else:
        templates = ((0, 10, 13, 16),)

    raw = _realize_ascending_templates(chord.root_pc, templates, lo=lo, hi=hi)
    playable = [v for v in raw if is_playable_guitar_voicing(v, max_span=max_span) is not None]
    return playable if playable else raw[:4]


def generate_gospel_soul_candidates(
    chord: ChordSymbol,
    lo: int = 50,
    hi: int = 74,
) -> list[tuple[int, ...]]:
    """4-voice Crescent City gospel-soul church voicings with chromatic plagal voice-leading.

    Designed so IV13 -> ivm6 -> Imaj9 (e.g. Bb13 -> Bbm6 -> Fmaj9) realizes the iconic
    inner-voice chromatic descent D4 -> Db4 -> C4 while outer 5th/9th bells hold steady.
    """
    q = chord.quality
    if q in ("maj7", "maj9", "maj7#11"):
        templates = (
            (0, 4, 7, 14),        # Gospel add9 bell chord (F3-A3-C4-G4)
            (4, 7, 9, 14),        # Warm 6/9 church voicing (A3-C4-D4-G4)
            (4, 7, 11, 14),       # Lush maj9 Type A (A3-C4-E4-G4)
            (-1, 2, 4, 9),        # Warm maj13/6-9 Type B (E3-G3-A3-D4)
            (-3, 2, 4, 7),        # Type B 6/9 (D3-G3-A3-C4)
        )
    elif q == "m6/9":
        templates = ((-3, 2, 3, 7), (0, 3, 9, 14), (3, 7, 9, 14))
    elif q == "m6":
        templates = (
            (-5, 0, 3, 9),        # Minor-plagal church pedal (Bbm6/F: F3-Bb3-Db4-G4 -> 2 st to Fadd9!)
            (-3, 2, 3, 7),        # Type B m6/9 (G3-C4-Db4-F4)
            (0, 3, 9, 14),        # Root-position m6/9 (Bb3-Db4-G4-C5)
            (3, 7, 9, 14),        # Upper m6/9 (Db4-F4-G4-C5)
        )
    elif q in ("m7", "m9", "m7phryg"):
        templates = (
            (3, 7, 10, 14),       # Type A m9 (Dm9: F3-A3-C4-E4)
            (0, 3, 7, 14),        # Gospel m(add9) (D3-F3-A3-E4)
            (-2, 2, 3, 7),        # Type B m9 (C3-E3-F3-A3 / C4-E4-F4-A4)
            (3, 5, 10, 14),       # So-What-inflected 4-voice m11
        )
    elif q in ("13", "7"):
        templates = (
            (-5, -2, 4, 9),       # Gospel 13 over 5th (Bb13: F3-Ab3-D4-G4 -> 3 st to Bbm6/F!)
            (-2, 2, 4, 9),        # Type B 13 (Bb3-D4-E4-A4 / Eb3-G3-A3-D4)
            (4, 9, 10, 14),       # Type A 13 (A3-D4-Eb4-G4)
            (-2, 4, 9, 14),       # Open gospel 13 (Eb3-A3-D4-G4)
            (0, 4, 10, 14),       # Warm 9th shell (F3-A3-Eb4-G4)
        )
    elif q == "7alt":
        templates = (
            (-2, 1, 4, 8),        # Type B 7alt (A7alt: G3-Bb3-C#4-F4 -> glides straight into Dm9!)
            (-2, 3, 4, 8),        # Type B #9b13 (G3-C4-C#4-F4)
            (4, 8, 10, 13),       # Type A b9b13
            (4, 8, 10, 15),       # Type A #9b13
        )
    elif q == "m7b5":
        templates = (
            (0, 3, 6, 10),
            (3, 6, 10, 14),
            (-2, 2, 3, 6),
        )
    else:
        templates = (
            (4, 7, 10, 13),
            (-2, 1, 4, 7),
        )
    return _realize_ascending_templates(chord.root_pc, templates, lo=lo, hi=hi)


def l1_voice_leading(u: tuple[int, ...], v: tuple[int, ...]) -> int:
    """Crossing-free bijective L1 voice-leading distance between sorted ascending voicings."""
    if len(u) != len(v):
        raise ValueError(f"Voicing arity mismatch: {len(u)} vs {len(v)}")
    return sum(abs(a - b) for a, b in zip(u, v))


def solve_viterbi_voicings(
    chords: Sequence[ChordSymbol],
    style: str = "modal_ballad",
    center_pitch: float | None = None,
    lam: float = 0.12,
    stasis_penalty: float | None = None,
) -> tuple[list[tuple[int, ...]], list[int], float]:
    """Globally optimal crossing-free Viterbi voice-leading path across M chords.

    Objective:
      J(v_1..v_M) = sum_{t=2..M} (L1(v_{t-1}, v_t) + psi(v_{t-1}, v_t))
                    + lam * sum_{t=1..M} |mean(v_t) - p_center|

    Returns (chosen_voicings, step_l1_distances, total_objective_cost).
    """
    if not chords:
        return [], [], 0.0

    if center_pitch is None:
        center_pitch = {
            "modal_ballad": 61.0,
            "gospel_ballad": 61.0,
            "bebop_swing": 62.5,
            "euclidean_bossa": 55.0,
        }.get(style, 62.0)
    if stasis_penalty is None:
        stasis_penalty = 8.0 if style == "modal_ballad" else (4.0 if style == "gospel_ballad" else 0.0)

    cand_lists: list[list[tuple[int, ...]]] = []
    for ch in chords:
        if style == "modal_ballad":
            cands = generate_modal_quartal_candidates(ch)
        elif style == "gospel_ballad":
            cands = generate_gospel_soul_candidates(ch)
        elif style == "euclidean_bossa":
            cands = generate_bossa_guitar_candidates(ch)
        else:
            cands = generate_bebop_rootless_candidates(ch)
        if not cands:
            raise ValueError(f"No voicing candidates generated for {ch.symbol} in style {style}")
        cand_lists.append(cands)

    def center_cost(v: tuple[int, ...]) -> float:
        return lam * abs((sum(v) / len(v)) - center_pitch)

    # DP table: dp[t][j] = min cost ending at candidate j of chord t
    m = len(chords)
    dp: list[list[float]] = []
    back: list[list[int]] = []

    dp.append([center_cost(v) for v in cand_lists[0]])
    back.append([-1] * len(cand_lists[0]))

    for t in range(1, m):
        prev_cands = cand_lists[t - 1]
        cur_cands = cand_lists[t]
        root_changed = chords[t].root_pc != chords[t - 1].root_pc
        row_cost: list[float] = []
        row_back: list[int] = []
        for v_cur in cur_cands:
            c_pen = center_cost(v_cur)
            best_val = math.inf
            best_i = 0
            for i, v_prev in enumerate(prev_cands):
                step = float(l1_voice_leading(v_prev, v_cur))
                psi = stasis_penalty if (root_changed and v_cur == v_prev) else 0.0
                val = dp[t - 1][i] + step + psi + c_pen
                if val < best_val:
                    best_val = val
                    best_i = i
            row_cost.append(best_val)
            row_back.append(best_i)
        dp.append(row_cost)
        back.append(row_back)

    # Backtrack optimal path
    last_idx = min(range(len(dp[-1])), key=lambda j: dp[-1][j])
    total_cost = dp[-1][last_idx]
    path: list[tuple[int, ...]] = [cand_lists[-1][last_idx]]
    idx = last_idx
    for t in range(m - 1, 0, -1):
        idx = back[t][idx]
        path.append(cand_lists[t - 1][idx])
    path.reverse()

    step_l1s = [0] + [l1_voice_leading(path[t - 1], path[t]) for t in range(1, m)]
    return path, step_l1s, round(total_cost, 3)


def _nearest_midi_for_pc(pc: int, ref: int, lo: int, hi: int) -> int:
    cands = [p for p in range(lo, hi + 1) if (p % 12) == (pc % 12)]
    if not cands:
        return max(lo, min(hi, ref))
    return min(cands, key=lambda p: abs(p - ref))


@dataclass(frozen=True)
class SymbolicNote:
    """Pre-microtiming symbolic note in beat coordinates."""

    start_beat: float
    duration_beat: float
    midi: int
    velocity: int
    role: str = "note"
    chord_idx: int = 0


def generate_bass_line(
    bar_chords: Sequence[ChordSymbol],
    style: str,
    rng: Mulberry32,
    bars_per_chorus: int,
) -> list[SymbolicNote]:
    """Generate idiomatic jazz bass line in beat coordinates across all bars."""
    notes: list[SymbolicNote] = []
    n_bars = len(bar_chords)
    lo, hi = (36, 53) if style in ("modal_ballad", "gospel_ballad") else (36, 55)
    prev_pitch = _nearest_midi_for_pc(bar_chords[0].root_pc, 40, lo, hi)

    for bar_idx, ch in enumerate(bar_chords):
        bar_beat = bar_idx * 4.0
        next_ch = bar_chords[(bar_idx + 1) % n_bars]
        chorus_idx = bar_idx // max(1, bars_per_chorus)

        root = _nearest_midi_for_pc(ch.root_pc, prev_pitch if bar_idx > 0 else 41, lo, hi)
        if style == "modal_ballad" and ch.root_pc == 2:  # Keep D2 modal pedal grounded & deep
            root = 38
        elif style == "gospel_ballad" and ch.root_pc == 5 and root > 46:
            root = 41  # Warm low F2 church foundation
        next_root = _nearest_midi_for_pc(next_ch.root_pc, root, lo, hi)

        fifth_pc = (ch.root_pc + (6 if ch.quality == "m7b5" else 7)) % 12
        third_pc = (ch.root_pc + (3 if ch.quality in ("m7", "m9", "m6", "m6/9", "m7b5", "m7phryg") else 4)) % 12
        fifth = _nearest_midi_for_pc(fifth_pc, root + 5, lo, hi)
        third = _nearest_midi_for_pc(third_pc, root + 3, lo, hi)

        if style == "modal_ballad":
            # Chorus 1: spacious two-feel / lyrical ballad pedal; Chorus 2+: gentle walking motion
            root_changes_next = next_ch.root_pc != ch.root_pc
            if chorus_idx == 0 and not root_changes_next:
                # Bar 1 of a 2-bar modal chord: deep singing half-note root + gentle fifth breath
                notes.append(SymbolicNote(bar_beat + 0.0, 2.35, root, 84, "bass_root", bar_idx))
                notes.append(SymbolicNote(bar_beat + 2.5, 1.35, fifth, 68, "bass_fifth", bar_idx))
                prev_pitch = fifth
            elif chorus_idx == 0 and root_changes_next:
                # Bar 2 approaching chord change: root -> 5th/3rd -> smooth approach into next root
                notes.append(SymbolicNote(bar_beat + 0.0, 1.85, root, 80, "bass_root", bar_idx))
                mid = third if rng.random() < 0.5 else fifth
                notes.append(SymbolicNote(bar_beat + 2.0, 0.92, mid, 68, "bass_chord", bar_idx))
                approach = (
                    next_root - 1
                    if next_root > root and next_root - 1 >= lo
                    else next_root + 1
                )
                if rng.random() < 0.45:
                    # Diatonic approach
                    sc = ch.scale_pitches_in_range(lo, hi, exclude_avoid=True)
                    approach = min(
                        [p for p in sc if p != next_root] or [approach],
                        key=lambda p: abs(p - next_root),
                    )
                notes.append(SymbolicNote(bar_beat + 3.0, 0.90, approach, 72, "bass_approach", bar_idx))
                prev_pitch = approach
            else:
                # Chorus 2+: warm lyrical 4-feel walking ballad bass
                b3 = fifth if rng.random() < 0.6 else third
                sc = ch.scale_pitches_in_range(lo, hi, exclude_avoid=True)
                mid_target = 0.5 * (root + b3)
                b2 = min([p for p in sc if p not in (root, b3)] or [third], key=lambda p: abs(p - mid_target))
                if rng.random() < 0.55:
                    b4 = next_root - 1 if (b3 <= next_root and next_root - 1 >= lo) else next_root + 1
                else:
                    b4 = min([p for p in sc if p != next_root] or [next_root - 1], key=lambda p: abs(p - next_root))
                for off, p, vel, role in (
                    (0.0, root, 84, "bass_root"),
                    (1.0, b2, 70, "bass_walk"),
                    (2.0, b3, 74, "bass_chord"),
                    (3.0, b4, 72, "bass_approach"),
                ):
                    notes.append(SymbolicNote(bar_beat + off, 0.92, p, vel, role, bar_idx))
                prev_pitch = b4

        elif style == "gospel_ballad":
            # Crescent City slow-drag 12/8 gospel pocket:
            # Chorus 1: deep Beat-1 root + Beat-3 fifth/third + swung Beat-4& triplet pickup into next bar
            # Chorus 2+: soulful 4-beat slow-drag walk with chromatic gospel approach tones
            approach = (
                next_root - 1
                if next_root > root and next_root - 1 >= lo
                else (next_root + 1 if next_root + 1 <= hi else next_root)
            )
            if chorus_idx == 0:
                notes.append(SymbolicNote(bar_beat + 0.0, 1.88, root, 86, "bass_root", bar_idx))
                mid = fifth if ch.quality != "7alt" else third
                notes.append(SymbolicNote(bar_beat + 2.0, 1.38, mid, 74, "bass_fifth", bar_idx))
                if next_ch.root_pc != ch.root_pc or rng.random() < 0.65:
                    notes.append(SymbolicNote(bar_beat + 3.5, 0.46, approach, 70, "bass_pickup", bar_idx))
                    prev_pitch = approach
                else:
                    prev_pitch = mid
            else:
                b3 = fifth if rng.random() < 0.55 else third
                sc = ch.scale_pitches_in_range(lo, hi, exclude_avoid=True)
                mid_target = 0.5 * (root + b3)
                b2 = min([p for p in sc if p not in (root, b3)] or [third], key=lambda p: abs(p - mid_target))
                b4 = approach if rng.random() < 0.65 else min(
                    [p for p in sc if p != next_root] or [approach],
                    key=lambda p: abs(p - next_root),
                )
                for off, p, vel, role in (
                    (0.0, root, 86, "bass_root"),
                    (1.0, b2, 70, "bass_walk"),
                    (2.0, b3, 76, "bass_chord"),
                    (3.0, b4, 73, "bass_approach"),
                ):
                    notes.append(SymbolicNote(bar_beat + off, 0.93, p, vel, role, bar_idx))
                prev_pitch = b4

        elif style == "euclidean_bossa":
            # Iconic Brazilian alternating thumb bass: dotted quarter + eighth on 1 and 3
            notes.append(SymbolicNote(bar_beat + 0.0, 1.45, root, 80, "bass_root", bar_idx))
            notes.append(SymbolicNote(bar_beat + 1.5, 0.45, fifth, 64, "bass_fifth", bar_idx))
            notes.append(SymbolicNote(bar_beat + 2.0, 1.45, fifth, 76, "bass_fifth", bar_idx))
            notes.append(SymbolicNote(bar_beat + 3.5, 0.45, root, 62, "bass_pickup", bar_idx))
            prev_pitch = root

        else:  # bebop_swing — metric-hierarchy 4/4 walking bass
            b3 = fifth if rng.random() < 0.58 else third
            sc = ch.scale_pitches_in_range(lo, hi, exclude_avoid=True)
            mid_target = 0.5 * (root + b3)
            b2_cands = [p for p in sc if p not in (root, b3)]
            b2 = min(b2_cands or [third], key=lambda p: abs(p - mid_target))
            # Beat 4: 50% chromatic half-step (±1), 50% diatonic scale step into next root
            if rng.random() < 0.50:
                b4 = next_root - 1 if (b3 <= next_root and next_root - 1 >= lo) else next_root + 1
            else:
                b4_cands = [p for p in sc if p != next_root]
                b4 = min(b4_cands or [next_root - 1], key=lambda p: abs(p - next_root))
            for off, p, vel, role in (
                (0.0, root, 86, "bass_root"),
                (1.0, b2, 72, "bass_walk"),
                (2.0, b3, 78, "bass_chord"),
                (3.0, b4, 74, "bass_approach"),
            ):
                notes.append(SymbolicNote(bar_beat + off, 0.90, p, vel, role, bar_idx))
            prev_pitch = b4

    # Final tonic resolution anchor on beat 1 after the last bar
    final_root = _nearest_midi_for_pc(bar_chords[0].root_pc, prev_pitch, lo, hi)
    if style == "modal_ballad" and bar_chords[0].root_pc == 2:
        final_root = 38
    notes.append(SymbolicNote(n_bars * 4.0, 3.0, final_root, 80, "bass_final", n_bars - 1))
    return notes
