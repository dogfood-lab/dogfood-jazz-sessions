"""Parameterized blueprint presets for the three inaugural dogfood-jazz-sessions takes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class JazzPreset:
    """Full 5-layer parameterization matching Carbon Deep Research Table 3."""

    preset_id: str
    title: str
    style: str  # 'modal_ballad' | 'bebop_swing' | 'euclidean_bossa' | 'gospel_ballad'
    key_label: str
    progression: tuple[str, ...]  # Bar-by-bar chord symbols for ONE chorus
    choruses: int
    bpm: float
    swing_scale: float            # k_swing in KTH Eq. (2)
    solo_delay_ms: float          # Downbeat-only soloist delay (ms)
    tau: float                    # Schellenberg Boltzmann temperature
    enclosure_prob: float
    motif_recall_prob: float
    rest_density: float
    seed: int = 20261214
    ppqn: int = 480


PRESETS: dict[str, JazzPreset] = {
    "modal_ballad": JazzPreset(
        preset_id="modal_ballad",
        title="Late-Night Modal Jazz Ballad",
        style="modal_ballad",
        key_label="D Dorian",
        # 2 bars per chord -> 8-bar modal cycle x 2 choruses = 16 bars (~48s at 82 BPM)
        # (Use choruses=4 for a full ~95s 32-bar midnight performance!)
        progression=("Dm9", "Dm9", "Em7phryg", "Em7phryg", "Fmaj7#11", "Fmaj7#11", "G13", "G13"),
        choruses=3,
        bpm=82.0,
        swing_scale=0.75,
        solo_delay_ms=24.0,
        tau=0.75,
        enclosure_prob=0.22,
        motif_recall_prob=0.50,
        rest_density=0.42,
        seed=20261214,
    ),
    "bebop_swing": JazzPreset(
        preset_id="bebop_swing",
        title="Medium-Swing Bebop ii-V-I Solo",
        style="bebop_swing",
        key_label="F Major",
        # 1 bar per chord, 4-bar turnaround x 4 choruses = 16 bars (or 8 choruses = 32 bars)
        progression=("Gm7", "C13", "Fmaj7", "D7alt"),
        choruses=4,
        bpm=132.0,
        swing_scale=0.75,
        solo_delay_ms=18.0,
        tau=0.90,
        enclosure_prob=0.58,
        motif_recall_prob=0.38,
        rest_density=0.32,
        seed=20261214,
    ),
    "euclidean_bossa": JazzPreset(
        preset_id="euclidean_bossa",
        title="Euclidean Bossa / Fingerstyle Improv",
        style="euclidean_bossa",
        key_label="A Minor",
        progression=("Am9", "Dm9", "G13", "Cmaj7", "Fmaj7", "Bm7b5", "E7alt", "Am9"),
        choruses=2,
        bpm=108.0,
        swing_scale=0.08,
        solo_delay_ms=10.0,
        tau=0.80,
        enclosure_prob=0.35,
        motif_recall_prob=0.45,
        rest_density=0.35,
        seed=20261214,
    ),
    "gospel_ballad": JazzPreset(
        preset_id="gospel_ballad",
        title="Crescent City After-Hours Gospel-Blues Ballad",
        style="gospel_ballad",
        key_label="F Major / D Minor",
        progression=("Fmaj9", "A7alt", "Dm9", "F13", "Bb13", "Bbm6", "Fmaj9", "C13"),
        choruses=2,
        bpm=72.0,
        swing_scale=0.86,
        solo_delay_ms=26.0,
        tau=0.74,
        enclosure_prob=0.28,
        motif_recall_prob=0.52,
        rest_density=0.43,
        seed=19580218,
    ),
}
