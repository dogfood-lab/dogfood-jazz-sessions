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
    "modal_emmanuel": JazzPreset(
        preset_id="modal_emmanuel",
        title="O Come, O Come, Emmanuel (Modal Jazz Reharmonization)",
        style="modal_ballad",
        key_label="E Dorian / G Lydian",
        progression=(
            "Em9", "Am9", "Gmaj7#11",
            "Em9", "Bm7", "Em9",
            "Am9", "Em9", "Gmaj7#11",
            "Em9", "Am9", "Gmaj7#11",
            "Bm7", "Em9", "Am9", "Gmaj7#11",
            "Em9", "Bm7", "Cmaj7#11", "Em9",
        ),
        choruses=1,
        bpm=88.0,
        swing_scale=0.74,
        solo_delay_ms=22.0,
        tau=0.76,
        enclosure_prob=0.24,
        motif_recall_prob=0.56,
        rest_density=0.40,
        seed=18511224,
    ),
    "guaraldi_bop_merry": JazzPreset(
        preset_id="guaraldi_bop_merry",
        title="God Rest Ye Merry, Gentlemen (Guaraldi / Hard-Bop Swing)",
        style="bebop_swing",
        key_label="F Minor / Ab Major",
        progression=(
            "Fm9", "Bbm9", "Dbmaj7#11", "C7b9",
            "Fm9", "Bbm9", "Dbmaj7#11", "C7b9",
            "Bbm9", "Eb13", "Abmaj9", "Dbmaj7#11",
            "Gm7b5", "C7b9", "Fm9", "Bbm9", "Dbmaj7#11", "C7b9", "Fm9", "C7alt",
        ),
        choruses=1,
        bpm=136.0,
        swing_scale=0.75,
        solo_delay_ms=17.0,
        tau=0.88,
        enclosure_prob=0.55,
        motif_recall_prob=0.48,
        rest_density=0.33,
        seed=19651209,
    ),
    "crescent_silent_night": JazzPreset(
        preset_id="crescent_silent_night",
        title="Silent Night (Crescent City 12/8 Gospel-Soul Ballad)",
        style="gospel_ballad",
        key_label="Eb Major / C Minor",
        progression=("Ebmaj9", "Fm9", "Abmaj7#11", "Cm9", "Fm9", "Ebmaj9", "Abm6", "Bb13"),
        choruses=2,
        bpm=58.0,
        swing_scale=0.62,
        solo_delay_ms=24.0,
        tau=0.72,
        enclosure_prob=0.26,
        motif_recall_prob=0.56,
        rest_density=0.42,
        seed=18181224,
    ),
    "wake_up_quintet": JazzPreset(
        preset_id="wake_up_quintet",
        title="Wake Up (Sunrise Blue Note Soul-Jazz & Hard-Bop Quintet)",
        style="bebop_swing",
        key_label="G Minor / Bb Major",
        progression=(
            "Gm9", "C13", "Gm9", "C13",
            "Ebmaj7#11", "D7alt", "Gm9", "G13",
            "Cm9", "F13", "Bbmaj9", "Ebmaj7#11",
            "Am7b5", "D7b9", "Gm9", "D7alt",
        ),
        choruses=2,
        bpm=124.0,
        swing_scale=0.72,
        solo_delay_ms=16.0,
        tau=0.86,
        enclosure_prob=0.50,
        motif_recall_prob=0.52,
        rest_density=0.34,
        seed=19640410,
    ),
    "amber_on_the_ledger": JazzPreset(
        preset_id="amber_on_the_ledger",
        title="Amber on the Ledger (417) — Midnight Nocturne Quintet",
        style="modal_ballad",
        key_label="C Minor / Eb Major",
        progression=(
            "Cm9", "Fm9", "Bb13", "Ebmaj9",
            "Abmaj7#11", "Dm7b5", "G7alt", "Cm9",
            "Ebmaj7#11", "Abmaj7#11", "Dm7b5", "G7alt",
        ),
        choruses=1,
        bpm=94.0,
        swing_scale=0.72,
        solo_delay_ms=20.0,
        tau=0.78,
        enclosure_prob=0.34,
        motif_recall_prob=0.54,
        rest_density=0.38,
        seed=20261227,
    ),
}
