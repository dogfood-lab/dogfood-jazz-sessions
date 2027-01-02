"""Full-length 3.5-4.5 minute 7-section narrative jazz arrangement composer.

Transforms an 8-bar or 4-bar modal/bebop/bossa form into a complete album-grade
studio performance with a recognizable Head theme, dynamic multi-chorus arc,
dedicated Upright Bass Feature Solo, Rubato Coda, and declarative Void-MLU
vocal cue windows.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Sequence

from .carols import CAROL_BUILDERS, build_carol_head_events
from .factor_oracle import FactorOracle, classify_duration_beats
from .quintet_horns import (
    build_amber_head,
    build_quintet_shout_chorus,
    build_trumpet_background_pads,
    build_wake_up_head,
    harmonize_tenor_frontline,
)
from .harmony_viterbi import (
    PC_NAMES,
    ChordSymbol,
    SymbolicNote,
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
    GM_BRUSH_SWISH,
    GM_BRUSH_TAP,
    GM_HIHAT_PEDAL,
    GM_KICK,
    GM_RIDE_BELL,
    GM_RIDE_PING,
    GM_SIDE_STICK,
    GM_SNARE_STICK,
    PhraseSpan,
    plan_phrase_structure,
    schedule_comping_rhythm,
)
from .smf1 import MidiTrack, encode_smf1_midi


COMPOSER_CREDIT = "Carbon (Antigravity) · mcp-tool-shop"


@dataclass(frozen=True)
class SongThemeSpec:
    """Named composition theme, story, and bandstand vocal script."""

    session_number: str
    slug: str
    title: str
    composer: str
    preset_id: str
    seed: int
    story: str
    vocal_script: tuple[tuple[str, str, str], ...]  # (section_name, archetype, text)


THEMED_SESSIONS: dict[str, SongThemeSpec] = {
    "001": SongThemeSpec(
        session_number="001",
        slug="001-sodium-rain-on-fifth",
        title="Sodium Rain on Fifth",
        composer=COMPOSER_CREDIT,
        preset_id="modal_ballad",
        seed=19590817,
        story=(
            "2:14 AM in a nearly empty wood-paneled basement club after rain; warm sodium "
            "streetlights reflecting on wet asphalt; patient D Dorian So What quartals "
            "breathing slowly into a walking second chorus and a singing upright bass "
            "feature before drifting back into quiet rain."
        ),
        vocal_script=(
            ("intro", "clara-nylon", "Easy now, take your time."),
            ("piano_solo_1_end", "ray-wood", "Yeah."),
            ("bass_feature_start", "carbon-keys", "Let that bass walk."),
            ("head_out_start", "clara-nylon", "Right there, bring it home."),
        ),
    ),
    "002": SongThemeSpec(
        session_number="002",
        slug="002-fifty-second-street-checkout",
        title="Fifty-Second Street Checkout",
        composer=COMPOSER_CREDIT,
        preset_id="bebop_swing",
        seed=20261214,
        story=(
            "Brisk midnight club bounce — 1-semitone Bill Evans rootless glides, scale-aware "
            "Parker chromatic enclosures, driving 4/4 walking upright bass, and joyful "
            "bandstand encouragement across chorus turns."
        ),
        vocal_script=(
            ("intro", "carbon-keys", "One, two, you know what to do."),
            ("piano_solo_1_end", "ray-wood", "Yeah, cookin now."),
            ("bass_feature_start", "ray-wood", "Walk it."),
            ("head_out_start", "carbon-keys", "Take it on home."),
        ),
    ),
    "003": SongThemeSpec(
        session_number="003",
        slug="003-salt-air-and-nylon",
        title="Salt Air & Nylon",
        composer=COMPOSER_CREDIT,
        preset_id="euclidean_bossa",
        seed=19610625,
        story=(
            "Warm ocean breeze at dusk — hypnotic 3rd-onset rotated E(5,16) (3,3,4,3,3) "
            "bossa nova clave on playable 4-fret nylon-string guitar grips with unhurried "
            "coastal lyricism."
        ),
        vocal_script=(
            ("intro", "clara-nylon", "Salt air, and warm nylon."),
            ("bass_feature_start", "clara-nylon", "Softly on the low strings."),
            ("head_out_start", "clara-nylon", "Back to the shore."),
        ),
    ),
    "004": SongThemeSpec(
        session_number="004",
        slug="004-old-soul-new-orleans",
        title="Old Soul, New Orleans",
        composer=COMPOSER_CREDIT,
        preset_id="gospel_ballad",
        seed=19580218,
        story=(
            "1:45 AM in Faubourg Treme after a warm Gulf rain — cast-iron gallery dripping "
            "onto wet flagstones while a Yamaha C5 Concert Grand trades Allen Toussaint and "
            "Ellis Marsalis gospel slip-note double-stops over a breathing Hammond B3 Chorale "
            "and Leslie 122, minor-plagal Bb13 -> Bbm6 -> Fmaj9 church harmony, a subtle "
            "Crescent City Big-Four brushed heartbeat, and Otis stepping softly to the "
            "vintage RCA 44-BX ribbon mic."
        ),
        vocal_script=(
            ("intro", "otis-crescent", "Rain ease off on Basin Street, take your sweet time."),
            ("piano_solo_1_end", "otis-crescent", "Easy now, play it pretty."),
            ("bass_feature_start", "carbon-keys", "Walk that wood, Ray."),
            ("head_out_start", "ray-wood", "Yeah, bring it on home."),
            ("coda", "otis-crescent", "Old soul, New Orleans."),
        ),
    ),
    "005": SongThemeSpec(
        session_number="005",
        slug="005-o-come-o-come-emmanuel",
        title="O Come, O Come, Emmanuel",
        composer=f"Traditional (15th-c. Veni Emmanuel, Public Domain) · Jazz Arrangement by {COMPOSER_CREDIT}",
        preset_id="modal_emmanuel",
        seed=18511224,
        story=(
            "Snow falling softly past frosted basement-club glass at midnight — 15th-century "
            "Veni, Veni, Emmanuel plainsong reimagined through Bill Evans and John Coltrane "
            "E Dorian / G Lydian quartal harmony, opening into two meditative Factor-Oracle "
            "modal solo choruses quoting the soaring 'Rejoice!' refrain, a singing spruce "
            "upright-bass meditation, and Celeste leaning softly into the warm ribbon mic."
        ),
        vocal_script=(
            ("intro", "celeste-ribbon", "First snow on the window, breathe it in slow."),
            ("piano_solo_1_end", "ray-wood", "Yeah."),
            ("bass_feature_start", "carbon-keys", "Sing it on the wood, Ray."),
            ("coda", "celeste-ribbon", "Peace in the quiet dark."),
        ),
    ),
    "006": SongThemeSpec(
        session_number="006",
        slug="006-god-rest-ye-merry-gentlemen",
        title="God Rest Ye Merry, Gentlemen",
        composer=f"Traditional (16th-c. English Carol, Public Domain) · Jazz Arrangement by {COMPOSER_CREDIT}",
        preset_id="guaraldi_bop_merry",
        seed=19651209,
        story=(
            "Joyful December club swing inspired by Vince Guaraldi and Fifty-Second Street "
            "hard-bop — 16th-century F Minor carol propelled by 1-semitone Type A/B rootless "
            "glides, brisk 4/4 walking upright double bass, dark ride spang-a-lang, and "
            "scale-aware Parker enclosures built directly out of 'O tidings of comfort and joy.'"
        ),
        vocal_script=(
            ("intro", "carbon-keys", "One, two, merry and bright, swing it."),
            ("piano_solo_1_end", "ray-wood", "Yeah, comfort and joy."),
            ("bass_feature_start", "carbon-keys", "Walk that bass, Ray."),
            ("head_out_start", "ray-wood", "Take it home now."),
        ),
    ),
    "007": SongThemeSpec(
        session_number="007",
        slug="007-silent-night",
        title="Silent Night",
        composer=f"Franz Xaver Gruber (1818, Public Domain) · Crescent City Arrangement by {COMPOSER_CREDIT}",
        preset_id="crescent_silent_night",
        seed=18181224,
        story=(
            "Christmas Eve after midnight in Faubourg Treme — Franz Gruber's 1818 Stille Nacht "
            "reharmonized as an unhurried 12/8 Crescent City gospel-soul hymn (Ebmaj9 -> Fm9 -> "
            "Abmaj7#11 -> Cm9 -> Abm6 -> Bb13) with Allen Toussaint 52 ms chromatic slip-note "
            "double-stops, a legato Tonewheel Hammond B3 and Dual-Rotor Leslie 122 Chorale, "
            "subtle Big-Four wire brushes, and Otis murmuring over the minor-plagal Amen coda."
        ),
        vocal_script=(
            ("intro", "otis-crescent", "Candles low on Christmas Eve, take your sweet time."),
            ("piano_solo_1_end", "otis-crescent", "All is calm, play it gentle."),
            ("bass_feature_start", "carbon-keys", "Softly on the low strings, Ray."),
            ("coda", "otis-crescent", "Silent night, heavenly peace."),
        ),
    ),
    "008": SongThemeSpec(
        session_number="008",
        slug="008-wake-up",
        title="Wake Up",
        composer=COMPOSER_CREDIT,
        preset_id="wake_up_quintet",
        seed=19640410,
        story=(
            "First golden light cutting across shutters at 6:45 AM — a five-piece Blue Note "
            "soul-jazz and hard-bop quintet kicks awake with a syncopated hickory cross-stick "
            "and upright-bass pulse before Marcus (Trumpet) and Coleman (Tenor Saxophone) fire "
            "the two-horn 'Wake Up!' call in octave punches and sixths, trading blazing morning "
            "choruses with Carbon's Concert Grand and Ray's spruce double bass into a full "
            "two-horn shout chorus."
        ),
        vocal_script=(
            ("intro", "carbon-keys", "Sun is up, wake the room."),
            ("piano_solo_1_end", "marcus-brass", "Take it, Coleman."),
            ("bass_feature_start", "coleman-reed", "Walk that morning line, Ray."),
            ("head_out_start", "ray-wood", "Horns, bring it home."),
            ("coda", "marcus-brass", "Wide awake now."),
        ),
    ),
    "009": SongThemeSpec(
        session_number="009",
        slug="009-amber-on-the-ledger",
        title="Amber on the Ledger (417)",
        composer="The Publisher & Archivist (Antigravity) · mcp-tool-shop",
        preset_id="amber_on_the_ledger",
        seed=20261227,
        story=(
            "6:25 PM after an 8-repo sprint and 417 of 400 Stitch credits spent to the last drop — "
            "warm forge-amber desk lamp glowing over a clean closed ledger. A late-night C Minor / "
            "Eb Major nocturnal quintet opens with Marcus (Trumpet) and Coleman (Tenor Saxophone) "
            "stating a lyrical 4-1-7 twilight motif over Concert Grand quartals, a breathing "
            "Hammond B3 Chorale, Ray's singing upright bass solo, wire brushes, and Celeste "
            "closing the evening into the vintage RCA 44-BX ribbon mic."
        ),
        vocal_script=(
            ("intro", "celeste-ribbon", "Four seventeen on the clock, let the amber settle."),
            ("piano_solo_1_end", "ray-wood", "Clean ledger, right in the pocket."),
            ("bass_feature_start", "marcus-brass", "Walk it home, Ray."),
            ("head_out_start", "carbon-keys", "Eight for eight, bring it home."),
            ("coda", "celeste-ribbon", "Amber on the ledger, good night."),
        ),
    ),
    "010": SongThemeSpec(
        session_number="010",
        slug="010-stroll-and-trade",
        title="Stroll & Trade",
        composer="Carbon (AI Studio) · Codex Stitch · mcp-tool-shop",
        preset_id="bebop_swing",
        seed=101031,
        story="Four bars at a time, a three-note call moves from the horns to the kit and back through the piano.",
        vocal_script=(),
    ),
}


@dataclass(frozen=True)
class SectionMarker:
    """Section boundary in bars and seconds for liner notes and vocal slot lookup."""

    name: str
    label: str
    start_bar: int
    end_bar: int  # exclusive
    start_sec: float
    end_sec: float


@dataclass(frozen=True)
class FullArrangementTake:
    """A studio arrangement and its performed tracks, ready for stem synthesis."""

    theme: SongThemeSpec
    preset: JazzPreset
    sections: tuple[SectionMarker, ...]
    bar_chords: tuple[ChordSymbol, ...]
    voicings: tuple[tuple[int, ...], ...]
    step_l1s: tuple[int, ...]
    piano_solo_timed: tuple[TimedEvent, ...]
    comp_timed: tuple[TimedEvent, ...]
    bass_accompany_timed: tuple[TimedEvent, ...]
    bass_solo_timed: tuple[TimedEvent, ...]
    drums_timed: tuple[TimedEvent, ...]
    vocal_windows: tuple[dict[str, object], ...]
    total_duration_sec: float
    metrics: ImprovMetrics
    oracle_states: int
    trumpet_timed: tuple[TimedEvent, ...] = ()
    tenor_sax_timed: tuple[TimedEvent, ...] = ()
    piano_gain_spans: tuple[tuple[float, float, float], ...] = ()  # start, end (seconds), dB

    trade_album: bool = False

    def piano_only_midi_bytes(self) -> bytes:
        if self.theme.session_number == "010":
            return encode_smf1_midi(
                [MidiTrack("Carbon Keys", channel=0, program=0, notes=to_midi_notes(self.piano_solo_timed))],
                bpm=self.preset.bpm, ppqn=self.preset.ppqn,
            )
        prog = 24 if self.preset.style == "euclidean_bossa" else 0
        tracks = [
            MidiTrack("Lead Solo", channel=0, program=prog, notes=to_midi_notes(self.piano_solo_timed)),
            MidiTrack("Comping", channel=1, program=prog, notes=to_midi_notes(self.comp_timed)),
        ]
        if self.trumpet_timed:
            tracks.append(MidiTrack("Jazz Trumpet", channel=3, program=56, notes=to_midi_notes(self.trumpet_timed)))
        if self.tenor_sax_timed:
            tracks.append(MidiTrack("Tenor Saxophone", channel=4, program=66, notes=to_midi_notes(self.tenor_sax_timed)))
        return encode_smf1_midi(tracks, bpm=self.preset.bpm, ppqn=self.preset.ppqn)

    def quartet_midi_bytes(self) -> bytes:
        prog = 24 if self.preset.style == "euclidean_bossa" else 0
        all_bass = sorted(
            [*self.bass_accompany_timed, *self.bass_solo_timed],
            key=lambda e: (e.start_tick, e.midi),
        )
        if self.theme.session_number == "010":
            parts = (
                ("piano", 0, 0, self.piano_solo_timed), ("bass", 2, 32, all_bass),
                ("trumpet", 3, 56, self.trumpet_timed), ("tenor", 4, 66, self.tenor_sax_timed),
                ("drums", 9, 0, self.drums_timed),
            )
            return encode_smf1_midi(
                [MidiTrack(name, ch, program, to_midi_notes(events)) for name, ch, program, events in parts],
                bpm=self.preset.bpm, ppqn=self.preset.ppqn,
            )
        tracks = [
            MidiTrack("Lead Solo", channel=0, program=prog, notes=to_midi_notes(self.piano_solo_timed)),
            MidiTrack("Comping", channel=1, program=prog, notes=to_midi_notes(self.comp_timed)),
            MidiTrack("Upright Bass", channel=2, program=32, notes=to_midi_notes(all_bass)),
        ]
        if self.trumpet_timed:
            tracks.append(MidiTrack("Jazz Trumpet", channel=3, program=56, notes=to_midi_notes(self.trumpet_timed)))
        if self.tenor_sax_timed:
            tracks.append(MidiTrack("Tenor Saxophone", channel=4, program=66, notes=to_midi_notes(self.tenor_sax_timed)))
        tracks.append(MidiTrack("Brushed Jazz Drums", channel=9, program=0, notes=to_midi_notes(self.drums_timed)))
        return encode_smf1_midi(tracks, bpm=self.preset.bpm, ppqn=self.preset.ppqn)


def _trim_turnaround_breath(
    events: Sequence[SoloNoteEvent],
    section_bars: int,
    open_beats: float = 6.5,
) -> list[SoloNoteEvent]:
    """Leave a natural rhythm-section ii-V turnaround breath at the end of brisk bebop solo choruses."""
    cutoff = section_bars * 4.0 - open_beats
    trimmed: list[SoloNoteEvent] = []
    for ev in events:
        if ev.start_beat >= cutoff - 0.20:
            continue
        if ev.start_beat + ev.duration_beat > cutoff:
            trimmed.append(
                SoloNoteEvent(
                    start_beat=ev.start_beat,
                    duration_beat=round(max(0.35, cutoff - ev.start_beat), 4),
                    midi=ev.midi,
                    chord_idx=ev.chord_idx,
                    phrase_idx=ev.phrase_idx,
                    is_phrase_start=ev.is_phrase_start,
                    is_phrase_end=True,
                    is_enclosure_approach=ev.is_enclosure_approach,
                    is_strong_target=ev.is_strong_target,
                    is_syncopated_hold=ev.is_syncopated_hold,
                    prev_leap_semitones=ev.prev_leap_semitones,
                    is_motif_recall=ev.is_motif_recall,
                )
            )
        else:
            trimmed.append(ev)
    return trimmed


def _offset_solo_events(
    events: Sequence[SoloNoteEvent],
    bar_offset: int,
    phrase_offset: int,
    trim_final_anchor: bool = True,
) -> list[SoloNoteEvent]:
    """Shift section-local SoloNoteEvents onto the global arrangement bar timeline."""
    beat_shift = bar_offset * 4.0
    src = list(events[:-1]) if (trim_final_anchor and len(events) > 1) else list(events)
    out: list[SoloNoteEvent] = []
    for ev in src:
        out.append(
            SoloNoteEvent(
                start_beat=ev.start_beat + beat_shift,
                duration_beat=ev.duration_beat,
                midi=ev.midi,
                chord_idx=ev.chord_idx + bar_offset,
                phrase_idx=ev.phrase_idx + phrase_offset,
                is_phrase_start=ev.is_phrase_start,
                is_phrase_end=ev.is_phrase_end,
                is_enclosure_approach=ev.is_enclosure_approach,
                is_strong_target=ev.is_strong_target,
                is_syncopated_hold=ev.is_syncopated_hold,
                prev_leap_semitones=ev.prev_leap_semitones,
                is_motif_recall=ev.is_motif_recall,
            )
        )
    return out


def _vary_head_events(
    head_a: Sequence[SoloNoteEvent],
    chords_a: Sequence[ChordSymbol],
    rng: Mulberry32,
    lift_climax: bool = False,
) -> list[SoloNoteEvent]:
    """Create A' / A'' thematic statement: keeps recognizable melody with subtle jazz inflection."""
    varied: list[SoloNoteEvent] = []
    n = len(head_a)
    for idx, ev in enumerate(head_a):
        ch = chords_a[max(0, min(len(chords_a) - 1, ev.chord_idx))]
        new_midi = ev.midi
        # Preserve phrase openings & endings verbatim so the hook is unmistakable;
        # gently inflect 1-2 interior notes along the chord-scale!
        if not ev.is_phrase_start and not ev.is_phrase_end and 0 < idx < n - 1:
            if lift_climax and (0.45 * n <= idx <= 0.72 * n) and rng.random() < 0.50:
                sc = ch.scale_pitches_in_range(62, 85, exclude_avoid=True)
                higher = [p for p in sc if p > ev.midi]
                if higher:
                    new_midi = higher[min(1, len(higher) - 1)]
            elif rng.random() < 0.22:
                sc = ch.scale_pitches_in_range(60, 84, exclude_avoid=True)
                if sc:
                    ni = min(range(len(sc)), key=lambda i: abs(sc[i] - ev.midi))
                    step = rng.choice((-1, 1))
                    new_midi = sc[max(0, min(len(sc) - 1, ni + step))]
        varied.append(
            SoloNoteEvent(
                start_beat=ev.start_beat,
                duration_beat=ev.duration_beat,
                midi=new_midi,
                chord_idx=ev.chord_idx,
                phrase_idx=ev.phrase_idx,
                is_phrase_start=ev.is_phrase_start,
                is_phrase_end=ev.is_phrase_end,
                is_enclosure_approach=ev.is_enclosure_approach,
                is_strong_target=ev.is_strong_target,
                is_syncopated_hold=ev.is_syncopated_hold,
                prev_leap_semitones=ev.prev_leap_semitones,
                is_motif_recall=True,
            )
        )
    return varied


def compose_full_arrangement(
    session_key: str = "001",
    seed_override: int | None = None,
    *,
    form: str | None = None,
) -> FullArrangementTake:
    """Compose a themed performance, with optional lengths for Stroll & Trade."""
    if session_key == "010":
        from .trade import compose_trade_session

        return compose_trade_session(form="album" if form is None else form, seed_override=seed_override)
    if form is not None:
        raise ValueError("Only session 010 accepts a form")
    theme = THEMED_SESSIONS[session_key]
    base_preset = PRESETS[theme.preset_id]
    seed = seed_override if seed_override is not None else theme.seed
    rng = Mulberry32(seed)

    unit_chords = [parse_chord(s) for s in base_preset.progression]
    unit_len = len(unit_chords)  # 8 bars for modal_ballad & bossa, 4 bars for bebop

    # Calibrate section bar slices so total runtime lands cleanly in 4:05 - 4:48!
    custom_sec_chords: dict[str, list[ChordSymbol]] | None = None
    if base_preset.preset_id == "modal_emmanuel":
        # 88 BPM, 20-bar Veni Emmanuel unit -> 102 bars = 278.2s (+3.2s = 4m 41.4s!)
        custom_sec_chords = {
            "intro": unit_chords[:8],
            "head_in": list(unit_chords),
            "piano_solo_1": list(unit_chords),
            "piano_solo_2": list(unit_chords),
            "bass_feature": unit_chords[10:20],
            "head_out": list(unit_chords),
        }
        coda_chords = [parse_chord(s) for s in ("Cmaj7#11", "Am9", "Bm7", "Em9")]
        coda_bars = 4
    elif base_preset.preset_id == "guaraldi_bop_merry":
        # 136 BPM, 20-bar God Rest Ye Merry unit -> 152 bars = 268.2s (+3.2s = 4m 31.4s!)
        custom_sec_chords = {
            "intro": unit_chords[:8],
            "head_in": list(unit_chords),
            "piano_solo_1": list(unit_chords) * 2,
            "piano_solo_2": list(unit_chords) * 2,
            "bass_feature": list(unit_chords),
            "head_out": list(unit_chords),
        }
        coda_chords = [unit_chords[0]] * 4
        coda_bars = 4
    elif base_preset.preset_id == "crescent_silent_night":
        # 58 BPM, 8-bar 12/8 Silent Night unit -> 64 bars = 264.8s (+3.2s = 4m 28.0s!)
        custom_sec_chords = {
            "intro": [parse_chord(s) for s in ("Ebmaj9", "Fm9", "Abm6", "Bb13")],
            "head_in": list(unit_chords) * 2,
            "piano_solo_1": list(unit_chords),
            "piano_solo_2": list(unit_chords) * 2,
            "bass_feature": list(unit_chords),
            "head_out": list(unit_chords),
        }
        coda_chords = [parse_chord(s) for s in ("Ebmaj9", "Ab13", "Abm6", "Ebmaj9")]
        coda_bars = 4
    elif base_preset.preset_id == "wake_up_quintet":
        # 124 BPM, 16-bar Soul-Jazz / Hard-Bop Quintet unit -> 132 bars = 255.5s (+3.2s = 4m 18.7s!)
        custom_sec_chords = {
            "intro": [parse_chord(s) for s in ("Gm9", "C13", "Gm9", "C13", "Gm9", "C13", "Ebmaj7#11", "D7alt")],
            "head_in": list(unit_chords),               # 16 bars: 2-horn 'Wake Up!' Head
            "piano_solo_1": list(unit_chords) * 2,      # 32 bars: Trumpet Solo (16) -> Piano Solo (16)
            "piano_solo_2": list(unit_chords) * 2,      # 32 bars: Tenor Saxophone Solo (2 choruses + brass pads)
            "bass_feature": list(unit_chords),          # 16 bars: Upright Double-Bass Solo
            "head_out": list(unit_chords[:8]) + list(unit_chords),  # 24 bars: 8-bar 2-Horn Shout + 16-bar Head Out!
        }
        coda_chords = [parse_chord(s) for s in ("Gm9", "C13", "Ebmaj7#11", "Gm9")]
        coda_bars = 4
    elif base_preset.preset_id == "amber_on_the_ledger":
        # 94 BPM, 12-bar C Minor / Eb Major Nocturnal Quintet -> 92 bars = 234.9s (+4.2s = 4m 01s!)
        custom_sec_chords = {
            "intro": [parse_chord(s) for s in ("Cm9", "Fm9", "Dm7b5", "G7alt")],
            "head_in": list(unit_chords),               # 12 bars: Two-Horn 4-1-7 Nocturne Head
            "piano_solo_1": list(unit_chords) * 2,      # 24 bars: Salamander Concert Grand Solo
            "piano_solo_2": list(unit_chords) * 2,      # 24 bars: Tenor Sax Solo + Chorus-2 Trumpet Pads
            "bass_feature": list(unit_chords),          # 12 bars: Upright Double-Bass Feature Solo
            "head_out": list(unit_chords),              # 12 bars: Full Quintet Reunion Head Out
        }
        coda_chords = [parse_chord(s) for s in ("Abmaj7#11", "Fm9", "Cm9", "Cm9")]
        coda_bars = 4
    elif base_preset.style == "modal_ballad":
        # 82 BPM: 1 bar = 2.927s -> 92 bars = 269.3s = 4m 29s (+ room tail ~4m 33s!)
        sec_units = {
            "intro": 1,          # 8 bars  (0:00 - 0:23)
            "head_in": 2,        # 16 bars (0:23 - 1:10)
            "piano_solo_1": 2,   # 16 bars (1:10 - 1:57)
            "piano_solo_2": 2,   # 16 bars (1:57 - 2:44)
            "bass_feature": 2,   # 16 bars (2:44 - 3:31)
            "head_out": 2,       # 16 bars (3:31 - 4:18)
        }
        coda_bars = 4            # 4 bars  (4:18 - 4:32) -> 92 bars total!
        coda_chords = [unit_chords[0]] * coda_bars
    elif base_preset.style == "gospel_ballad":
        # 72 BPM: 1 bar = 3.333s -> 84 bars = 280.0s = 4m 40s (+ room tail ~4m 43.2s!)
        sec_units = {
            "intro": 1,          # 8 bars  (0:00 - 0:27)
            "head_in": 2,        # 16 bars (0:27 - 1:20)
            "piano_solo_1": 2,   # 16 bars (1:20 - 2:13)
            "piano_solo_2": 2,   # 16 bars (2:13 - 3:07)
            "bass_feature": 1,   # 8 bars  (3:07 - 3:33)
            "head_out": 2,       # 16 bars (3:33 - 4:27)
        }
        coda_bars = 4            # 4 bars  (4:27 - 4:43) -> 84 bars total!
        t_name = PC_NAMES[unit_chords[0].root_pc]
        iv_name = PC_NAMES[(unit_chords[0].root_pc + 5) % 12]
        coda_chords = [parse_chord(s) for s in (f"{t_name}maj9", f"{iv_name}13", f"{iv_name}m6", f"{t_name}maj9")]
    elif base_preset.style == "euclidean_bossa":
        # 108 BPM: 1 bar = 2.222s -> 108 bars = 240.0s = 4m 00s
        sec_units = {
            "intro": 1,          # 8 bars
            "head_in": 2,        # 16 bars
            "piano_solo_1": 3,   # 24 bars
            "piano_solo_2": 3,   # 24 bars
            "bass_feature": 2,   # 16 bars
            "head_out": 2,       # 16 bars
        }
        coda_bars = 4
        coda_chords = [unit_chords[0]] * coda_bars
    else:  # bebop_swing (4-bar ii-V-I-VI7alt unit @ 132 BPM: 1 bar = 1.818s -> 132 bars = 4m 00s)
        sec_units = {
            "intro": 2,          # 8 bars
            "head_in": 4,        # 16 bars
            "piano_solo_1": 8,   # 32 bars
            "piano_solo_2": 8,   # 32 bars
            "bass_feature": 6,   # 24 bars
            "head_out": 4,       # 16 bars
        }
        coda_bars = 4
        coda_chords = [unit_chords[0]] * coda_bars

    if base_preset.preset_id == "crescent_silent_night":
        section_labels = {
            "intro": "I. Christmas Eve Treme & B3 Chorale Prelude",
            "head_in": "II. Stille Nacht — Crescent City 12/8 Hymn (A / A')",
            "piano_solo_1": "III. First Chorus — Toussaint Slip-Note Testimony",
            "piano_solo_2": "IV. Second Chorus — Big-Four Swell & Leslie Crest",
            "bass_feature": "V. Slow-Drag Upright Double-Bass Prayer",
            "head_out": "VI. Head Out — Sleep in Heavenly Peace",
            "coda": "VII. Minor-Plagal (Abm6 -> Ebmaj9) Amen Coda",
        }
    elif base_preset.preset_id == "modal_emmanuel":
        section_labels = {
            "intro": "I. First Snow & Quartal Bell Prelude",
            "head_in": "II. Veni, Veni, Emmanuel — Modal Carol & 'Rejoice!' Refrain",
            "piano_solo_1": "III. First Chorus — Dorian / Lydian Meditation",
            "piano_solo_2": "IV. Second Chorus — Swung Ride & Quartal Crest",
            "bass_feature": "V. Upright Double-Bass Plainsong",
            "head_out": "VI. Head Out — Rejoice! Return",
            "coda": "VII. Rubato Quartal Bell Coda",
        }
    elif base_preset.preset_id == "guaraldi_bop_merry":
        section_labels = {
            "intro": "I. December Club Walk-In",
            "head_in": "II. God Rest Ye Merry — Guaraldi / Hard-Bop Head",
            "piano_solo_1": "III. First Solo Chorus — Comfort & Joy Variations",
            "piano_solo_2": "IV. Second Solo Chorus — Fifty-Second Street Swing Crest",
            "bass_feature": "V. Walking & Singing Upright Double-Bass Solo",
            "head_out": "VI. Head Out — Tidings of Comfort and Joy",
            "coda": "VII. Rubato Bell-Tone Coda",
        }
    elif base_preset.preset_id == "wake_up_quintet":
        section_labels = {
            "intro": "I. Dawn Cross-Stick & Upright-Bass Wake-Up Pulse",
            "head_in": "II. 'Wake Up!' — Two-Horn Blue Note Frontline Head",
            "piano_solo_1": "III. Morning Brass & Ivory — Trumpet Chorus into Piano Chorus",
            "piano_solo_2": "IV. Smoky Tenor Saxophone Chorus & Brass Background Pads",
            "bass_feature": "V. Upright Double-Bass Morning Walk & Feature",
            "head_out": "VI. Two-Horn Quintet Shout Chorus & 'Wake Up!' Head Out",
            "coda": "VII. Sunrise Quintet Dawn Chord & Rim-Click Tag",
        }
    elif base_preset.preset_id == "amber_on_the_ledger":
        section_labels = {
            "intro": "I. Intro (Midnight Desk Lamp)",
            "head_in": "II. Head In (Two-Horn Nocturne)",
            "piano_solo_1": "III. Concert Grand Piano Solo",
            "piano_solo_2": "IV. Tenor Saxophone Solo & Trumpet Pads",
            "bass_feature": "V. Upright Double-Bass Feature Solo",
            "head_out": "VI. Head Out (Full Quintet Reunion)",
            "coda": "VII. Rubato Amber Coda",
        }
    elif base_preset.style == "gospel_ballad":
        section_labels = {
            "intro": "I. Basin Street Rain & B3 Chorale Prelude",
            "head_in": "II. Crescent City Hymn (A / A')",
            "piano_solo_1": "III. First Chorus — Toussaint Slip-Note Testimony",
            "piano_solo_2": "IV. Second Chorus — Big-Four Swell & Leslie Crest",
            "bass_feature": "V. Slow-Drag Upright Double-Bass Prayer",
            "head_out": "VI. Head Out — Porch Light Return",
            "coda": "VII. Minor-Plagal (Bbm6 -> Fmaj9) Amen Coda",
        }
    else:
        section_labels = {
            "intro": "I. Midnight Rain Intro",
            "head_in": "II. Thematic Head (A / A')",
            "piano_solo_1": "III. First Solo Chorus — Lyric Space",
            "piano_solo_2": "IV. Second Solo Chorus — Full Swung Ride Crest",
            "bass_feature": "V. Upright Double-Bass Feature Solo",
            "head_out": "VI. Head Out — Return Home",
            "coda": "VII. Rubato Bell-Tone Coda",
        }

    # Build global chord timeline & section markers
    bar_chords: list[ChordSymbol] = []
    sections: list[SectionMarker] = []
    bar_cursor = 0
    sec_per_bar = 4.0 * (60.0 / base_preset.bpm)

    for sec_name in ("intro", "head_in", "piano_solo_1", "piano_solo_2", "bass_feature", "head_out"):
        if custom_sec_chords is not None:
            sec_list = custom_sec_chords[sec_name]
            n_bars = len(sec_list)
            bar_chords.extend(sec_list)
        else:
            n_bars = sec_units[sec_name] * unit_len
            bar_chords.extend(unit_chords * sec_units[sec_name])
        sections.append(
            SectionMarker(
                name=sec_name,
                label=section_labels[sec_name],
                start_bar=bar_cursor,
                end_bar=bar_cursor + n_bars,
                start_sec=round(bar_cursor * sec_per_bar, 2),
                end_sec=round((bar_cursor + n_bars) * sec_per_bar, 2),
            )
        )
        bar_cursor += n_bars

    # Coda sustains tonic chord (or realizes a 4-bar Minor-Plagal IV13 -> ivm6 -> Imaj9 Amen in gospel_ballad!)
    bar_chords.extend(coda_chords)
    sections.append(
        SectionMarker(
            name="coda",
            label=section_labels["coda"],
            start_bar=bar_cursor,
            end_bar=bar_cursor + coda_bars,
            start_sec=round(bar_cursor * sec_per_bar, 2),
            end_sec=round((bar_cursor + coda_bars) * sec_per_bar, 2),
        )
    )
    total_bars = len(bar_chords)
    sec_map = {s.name: s for s in sections}

    # Layer 1: Globally optimal Viterbi voice-leading across the entire 92+ bar chart!
    voicings, step_l1s, _ = solve_viterbi_voicings(bar_chords, style=base_preset.style)

    # ── Compose Recognizable Head Theme (exact Public-Domain Carol score, Quintet 2-Horn Head, OR original algorithmic Head!) ──
    is_carol = base_preset.preset_id in CAROL_BUILDERS
    is_wake_up = base_preset.preset_id == "wake_up_quintet"
    is_amber = base_preset.preset_id == "amber_on_the_ledger"
    is_quintet = is_wake_up or is_amber
    piano_solo_all: list[SoloNoteEvent] = []
    trumpet_all: list[SoloNoteEvent] = []
    tenor_all: list[SoloNoteEvent] = []
    trumpet_bg_all: list[SoloNoteEvent] = []
    primary_lead_relay: list[SoloNoteEvent] = []
    ensemble_kick_beats: list[float] = []
    phrase_counter = 0

    if is_amber:
        hi = sec_map["head_in"]
        s1 = sec_map["piano_solo_1"]
        s2 = sec_map["piano_solo_2"]
        bf = sec_map["bass_feature"]
        ho = sec_map["head_out"]
        cd = sec_map["coda"]

        # Movement II: Head In (Two-Horn 4-1-7 Nocturne)
        trp_in, ten_in, shared_oracle = build_amber_head(unit_chords, is_head_out=False)
        trp_in_g = _offset_solo_events(trp_in, hi.start_bar, phrase_counter, trim_final_anchor=False)
        ten_in_g = _offset_solo_events(ten_in, hi.start_bar, phrase_counter + 20, trim_final_anchor=False)
        trumpet_all.extend(trp_in_g)
        tenor_all.extend(ten_in_g)
        primary_lead_relay.extend(trp_in_g)
        phrase_counter += 6

        # Movement III: Concert Grand Piano Solo (24 bars, seeded by Head's Factor Oracle)
        s1_bars = s1.end_bar - s1.start_bar
        s1_phrases = plan_phrase_structure(s1_bars, "modal_ballad", base_preset.rest_density, rng)
        s1_events, s1_oracle = generate_solo_melody(
            bar_chords=bar_chords[s1.start_bar : s1.end_bar],
            phrases=s1_phrases,
            style="modal_ballad",
            tau=base_preset.tau,
            enclosure_prob=base_preset.enclosure_prob,
            motif_recall_prob=base_preset.motif_recall_prob,
            rng=rng,
            p_min=62,
            p_max=82,
            seed_oracle=shared_oracle,
        )
        s1_events = _trim_turnaround_breath(s1_events, s1_bars, open_beats=5.5)
        s1_g = _offset_solo_events(s1_events, s1.start_bar, phrase_counter, trim_final_anchor=True)
        piano_solo_all.extend(s1_g)
        primary_lead_relay.extend(s1_g)
        phrase_counter += len(s1_phrases) + 1

        # Movement IV: Tenor Saxophone Solo (24 bars) + Chorus-2 Trumpet Background Pads
        s2_bars = s2.end_bar - s2.start_bar
        s2_phrases = plan_phrase_structure(s2_bars, "modal_ballad", rest_density=0.31, rng=rng)
        for sym in shared_oracle.symbols[:10]:
            s1_oracle.add_external_influence([sym])
        ten_solo_local, _ = generate_solo_melody(
            bar_chords=bar_chords[s2.start_bar : s2.end_bar],
            phrases=s2_phrases,
            style="modal_ballad",
            tau=0.86,
            enclosure_prob=0.42,
            motif_recall_prob=0.56,
            rng=rng,
            p_min=52,
            p_max=72,
            seed_oracle=s1_oracle,
        )
        ten_solo_local = _trim_turnaround_breath(ten_solo_local, s2_bars, open_beats=5.5)
        ten_solo_g = _offset_solo_events(ten_solo_local, s2.start_bar, phrase_counter, trim_final_anchor=True)
        tenor_all.extend(ten_solo_g)
        primary_lead_relay.extend(ten_solo_g)
        bg_start_bar = s2.start_bar + 12
        trumpet_bg_all.extend(
            build_trumpet_background_pads(
                bar_chords[bg_start_bar : s2.end_bar],
                global_start_bar=bg_start_bar,
                phrase_offset=phrase_counter + 50,
            )
        )
        phrase_counter += len(s2_phrases) + 1

        # Movement V: Upright Double-Bass Feature Solo (12 bars, Ray spotlight)
        bf_bars = bf.end_bar - bf.start_bar
        bf_phrases = plan_phrase_structure(bf_bars, "modal_ballad", rest_density=0.34, rng=rng)
        bass_solo_local, _ = generate_solo_melody(
            bar_chords=bar_chords[bf.start_bar : bf.end_bar],
            phrases=bf_phrases,
            style="modal_ballad",
            tau=0.72,
            enclosure_prob=0.24,
            motif_recall_prob=0.50,
            rng=rng,
            p_min=43,
            p_max=57,
        )
        bass_solo_events = _offset_solo_events(bass_solo_local, bf.start_bar, 0, trim_final_anchor=True)

        # Movement VI: Head Out — Full Quintet Reunion (lifted G5 crest)
        trp_out, ten_out, _ = build_amber_head(unit_chords, is_head_out=True)
        trp_out_g = _offset_solo_events(trp_out, ho.start_bar, phrase_counter, trim_final_anchor=False)
        ten_out_g = _offset_solo_events(ten_out, ho.start_bar, phrase_counter + 40, trim_final_anchor=False)
        trumpet_all.extend(trp_out_g)
        tenor_all.extend(ten_out_g)
        primary_lead_relay.extend(trp_out_g)
        phrase_counter += 6

        # Movement VII: Rubato Amber Coda (4 bars — Abmaj7#11 -> Fm9 -> Cm9 -> Cm9, open tail for Celeste)
        coda_specs = (
            (0.2, 3.2, 74, 67, 79, 0),
            (4.2, 2.8, 72, 65, 77, 1),
            (7.6, 2.0, 74, 67, 79, 2),
        )
        for bi, (b_off, b_dur, trp_m, ten_m, pno_m, b_d) in enumerate(coda_specs):
            c_idx = min(total_bars - 1, cd.start_bar + b_d)
            st_b = cd.start_bar * 4.0 + b_off
            for target_list, pitch, p_off in (
                (trumpet_all, trp_m, 0),
                (tenor_all, ten_m, 100),
                (piano_solo_all, pno_m, 120),
            ):
                ev = SoloNoteEvent(
                    start_beat=st_b + (0.20 if p_off == 120 else 0.0),
                    duration_beat=b_dur,
                    midi=pitch,
                    chord_idx=c_idx,
                    phrase_idx=phrase_counter + p_off,
                    is_phrase_start=(bi == 0),
                    is_phrase_end=(bi == len(coda_specs) - 1),
                    is_enclosure_approach=False,
                    is_strong_target=True,
                    is_syncopated_hold=False,
                    prev_leap_semitones=2,
                    is_motif_recall=True,
                )
                target_list.append(ev)
                if p_off == 0:
                    primary_lead_relay.append(ev)

    elif is_wake_up:
        hi = sec_map["head_in"]
        s1 = sec_map["piano_solo_1"]
        s2 = sec_map["piano_solo_2"]
        bf = sec_map["bass_feature"]
        ho = sec_map["head_out"]
        cd = sec_map["coda"]

        # 1. Head In: 16-bar Two-Horn 'Wake Up!' Frontline (Trumpet lead + Tenor Sax 6ths/4ths/octaves)
        trp_hi, ten_hi, hi_kicks, shared_oracle = build_wake_up_head(unit_chords, rng, is_head_out=False)
        trp_hi_global = _offset_solo_events(trp_hi, hi.start_bar, phrase_counter, trim_final_anchor=False)
        ten_hi_global = _offset_solo_events(ten_hi, hi.start_bar, phrase_counter + 100, trim_final_anchor=False)
        trumpet_all.extend(trp_hi_global)
        tenor_all.extend(ten_hi_global)
        primary_lead_relay.extend(trp_hi_global)
        ensemble_kick_beats.extend(hi.start_bar * 4.0 + kb for kb in hi_kicks)
        phrase_counter += 8

        # 2. Movement III (32 bars): 16-bar Marcus Trumpet Solo handing off to 16-bar Carbon Piano Solo!
        trp_s1_phrases = plan_phrase_structure(16, base_preset.style, base_preset.rest_density, rng)
        trp_s1_local, s1_oracle = generate_solo_melody(
            bar_chords=bar_chords[s1.start_bar : s1.start_bar + 16],
            phrases=trp_s1_phrases,
            style=base_preset.style,
            tau=base_preset.tau,
            enclosure_prob=base_preset.enclosure_prob,
            motif_recall_prob=base_preset.motif_recall_prob,
            rng=rng,
            p_min=61,
            p_max=82,
            seed_oracle=shared_oracle,
        )
        trp_s1_local = _trim_turnaround_breath(trp_s1_local, 16, open_beats=3.5)
        trp_s1_global = _offset_solo_events(trp_s1_local, s1.start_bar, phrase_counter, trim_final_anchor=True)
        trumpet_all.extend(trp_s1_global)
        primary_lead_relay.extend(trp_s1_global)
        phrase_counter += len(trp_s1_phrases) + 1

        pno_s1_phrases = plan_phrase_structure(16, base_preset.style, base_preset.rest_density, rng)
        pno_s1_local, pno_oracle = generate_solo_melody(
            bar_chords=bar_chords[s1.start_bar + 16 : s1.end_bar],
            phrases=pno_s1_phrases,
            style=base_preset.style,
            tau=min(1.0, base_preset.tau + 0.05),
            enclosure_prob=base_preset.enclosure_prob,
            motif_recall_prob=base_preset.motif_recall_prob,
            rng=rng,
            p_min=62,
            p_max=84,
            seed_oracle=s1_oracle,
        )
        pno_s1_local = _trim_turnaround_breath(pno_s1_local, 16, open_beats=6.5)
        pno_s1_global = _offset_solo_events(pno_s1_local, s1.start_bar + 16, phrase_counter, trim_final_anchor=True)
        piano_solo_all.extend(pno_s1_global)
        primary_lead_relay.extend(pno_s1_global)
        phrase_counter += len(pno_s1_phrases) + 1

        # 3. Movement IV (32 bars): Coleman Smoky Tenor Saxophone 2-Chorus Solo + Chorus-2 Brass Background Pads
        s2_bars = s2.end_bar - s2.start_bar
        ten_s2_phrases = plan_phrase_structure(
            s2_bars,
            base_preset.style,
            rest_density=max(0.26, base_preset.rest_density - 0.06),
            rng=rng,
        )
        ten_s2_local, _ = generate_solo_melody(
            bar_chords=bar_chords[s2.start_bar : s2.end_bar],
            phrases=ten_s2_phrases,
            style=base_preset.style,
            tau=min(1.02, base_preset.tau + 0.10),
            enclosure_prob=min(0.64, base_preset.enclosure_prob + 0.10),
            motif_recall_prob=min(0.60, base_preset.motif_recall_prob + 0.06),
            rng=rng,
            p_min=52,  # E3..F5 smoky tenor-saxophone chest-to-cry register!
            p_max=77,
            seed_oracle=pno_oracle,
        )
        ten_s2_local = _trim_turnaround_breath(ten_s2_local, s2_bars, open_beats=6.5)
        ten_s2_global = _offset_solo_events(ten_s2_local, s2.start_bar, phrase_counter, trim_final_anchor=True)
        tenor_all.extend(ten_s2_global)
        primary_lead_relay.extend(ten_s2_global)
        phrase_counter += len(ten_s2_phrases) + 1

        # Soft Trumpet guide-tone background swells on Bars 8, 10, 12 of Chorus 2 (clear of turnaround vocal!)
        bg_pads = [
            ev
            for ev in build_trumpet_background_pads(
                bar_chords[s2.start_bar + 16 : s2.end_bar],
                global_start_bar=s2.start_bar + 16,
                phrase_offset=phrase_counter + 200,
            )
            if ev.chord_idx <= s2.end_bar - 4
        ]
        trumpet_bg_all.extend(bg_pads)

        # 4. Movement V (16 bars): Ray Upright Double-Bass Feature Solo (Horns & Piano RH silent!)
        bf_bars = bf.end_bar - bf.start_bar
        bf_phrases = plan_phrase_structure(bf_bars, base_preset.style, rest_density=0.36, rng=rng)
        bass_solo_events_local, _ = generate_solo_melody(
            bar_chords=bar_chords[bf.start_bar : bf.end_bar],
            phrases=bf_phrases,
            style=base_preset.style,
            tau=0.74,
            enclosure_prob=0.28,
            motif_recall_prob=0.52,
            rng=rng,
            p_min=43,
            p_max=57,
            seed_oracle=shared_oracle,
        )
        bass_solo_events_local = _trim_turnaround_breath(bass_solo_events_local, bf_bars, open_beats=6.5)
        bass_solo_events = _offset_solo_events(bass_solo_events_local, bf.start_bar, 0, trim_final_anchor=True)

        # 5. Movement VI (24 bars): 8-bar Two-Horn Shout Chorus + 16-bar 'Wake Up!' Head Out
        trp_shout, ten_shout, shout_kicks = build_quintet_shout_chorus(bar_chords[ho.start_bar : ho.start_bar + 8])
        trp_shout_g = _offset_solo_events(trp_shout, ho.start_bar, phrase_counter, trim_final_anchor=False)
        ten_shout_g = _offset_solo_events(ten_shout, ho.start_bar, phrase_counter + 120, trim_final_anchor=False)
        trumpet_all.extend(trp_shout_g)
        tenor_all.extend(ten_shout_g)
        primary_lead_relay.extend(trp_shout_g)
        ensemble_kick_beats.extend(ho.start_bar * 4.0 + kb for kb in shout_kicks)
        phrase_counter += 6

        trp_out, ten_out, out_kicks, _ = build_wake_up_head(unit_chords, rng, is_head_out=True)
        trp_out_g = _offset_solo_events(trp_out, ho.start_bar + 8, phrase_counter, trim_final_anchor=False)
        ten_out_g = _offset_solo_events(ten_out, ho.start_bar + 8, phrase_counter + 140, trim_final_anchor=False)
        trumpet_all.extend(trp_out_g)
        tenor_all.extend(ten_out_g)
        primary_lead_relay.extend(trp_out_g)
        ensemble_kick_beats.extend((ho.start_bar + 8) * 4.0 + kb for kb in out_kicks)
        phrase_counter += 8

        # 6. Movement VII (4 bars): Sunrise Quintet Dawn Chord & Rim-Click Tag (leaves Bar 3-4 open for Marcus!)
        # Chords: Gm9 (cd.start_bar) | C13 (+1) | Ebmaj7#11 (+2) | Gm9 (+3)
        coda_horn_specs = (
            # (beat_offset, dur_beats, trp_midi, ten_midi, pno_bell_midi, bar_delta)
            (0.0, 3.1, 69, 62, 79, 0),   # Gm9: Trumpet A4 (9th), Tenor D4 (5th), Piano G5
            (4.0, 2.2, 69, 64, 76, 1),   # C13: Trumpet A4 (13th), Tenor E4 (3rd), Piano E5
            (6.4, 2.0, 74, 67, 81, 2),   # Ebmaj7#11 -> Gm9: Trumpet D5, Tenor G4, Piano A5 sunrise bell!
        )
        for bi, (b_off, b_dur, trp_m, ten_m, pno_m, b_d) in enumerate(coda_horn_specs):
            c_idx = min(total_bars - 1, cd.start_bar + b_d)
            st_b = cd.start_bar * 4.0 + b_off
            trp_ev = SoloNoteEvent(
                start_beat=st_b,
                duration_beat=b_dur,
                midi=trp_m,
                chord_idx=c_idx,
                phrase_idx=phrase_counter,
                is_phrase_start=(bi == 0),
                is_phrase_end=(bi == len(coda_horn_specs) - 1),
                is_enclosure_approach=False,
                is_strong_target=True,
                is_syncopated_hold=False,
                prev_leap_semitones=2,
                is_motif_recall=True,
            )
            ten_ev = SoloNoteEvent(
                start_beat=st_b,
                duration_beat=b_dur,
                midi=ten_m,
                chord_idx=c_idx,
                phrase_idx=phrase_counter + 160,
                is_phrase_start=(bi == 0),
                is_phrase_end=(bi == len(coda_horn_specs) - 1),
                is_enclosure_approach=False,
                is_strong_target=True,
                is_syncopated_hold=False,
                prev_leap_semitones=2,
                is_motif_recall=True,
            )
            pno_ev = SoloNoteEvent(
                start_beat=st_b + 0.25,
                duration_beat=max(1.4, b_dur - 0.3),
                midi=pno_m,
                chord_idx=c_idx,
                phrase_idx=phrase_counter + 180,
                is_phrase_start=(bi == 0),
                is_phrase_end=(bi == len(coda_horn_specs) - 1),
                is_enclosure_approach=False,
                is_strong_target=True,
                is_syncopated_hold=False,
                prev_leap_semitones=3,
                is_motif_recall=True,
            )
            trumpet_all.append(trp_ev)
            tenor_all.append(ten_ev)
            piano_solo_all.append(pno_ev)
            primary_lead_relay.append(trp_ev)

    elif is_carol:
        hi = sec_map["head_in"]
        ho = sec_map["head_out"]
        hi_bars = hi.end_bar - hi.start_bar
        ho_bars = ho.end_bar - ho.start_bar
        if hi_bars == unit_len:
            # Single full 20-bar Verse+Refrain statement on Head In (005, 006)
            carol_a, shared_oracle = build_carol_head_events(
                base_preset.preset_id, unit_chords, rng, variation="A"
            )
            carol_out, _ = build_carol_head_events(
                base_preset.preset_id, unit_chords, rng, variation="A_climax"
            )
            piano_solo_all.extend(_offset_solo_events(carol_a, hi.start_bar, phrase_counter, trim_final_anchor=False))
            phrase_counter += 8
        else:
            # Double 8-bar Verse statement A + A' on Head In (007 Silent Night)
            carol_a, shared_oracle = build_carol_head_events(
                base_preset.preset_id, unit_chords, rng, variation="A"
            )
            carol_ap, _ = build_carol_head_events(
                base_preset.preset_id, unit_chords, rng, variation="A_prime"
            )
            carol_out, _ = build_carol_head_events(
                base_preset.preset_id, unit_chords, rng, variation="A_climax"
            )
            piano_solo_all.extend(_offset_solo_events(carol_a, hi.start_bar, phrase_counter, trim_final_anchor=False))
            phrase_counter += 8
            piano_solo_all.extend(
                _offset_solo_events(carol_ap, hi.start_bar + unit_len, phrase_counter, trim_final_anchor=False)
            )
            phrase_counter += 8
    else:
        head_half_bars = (sec_map["head_in"].end_bar - sec_map["head_in"].start_bar) // 2
        head_chords_a = bar_chords[sec_map["head_in"].start_bar : sec_map["head_in"].start_bar + head_half_bars]
        head_phrases_a = plan_phrase_structure(
            head_half_bars,
            base_preset.style,
            rest_density=min(0.50, base_preset.rest_density + 0.05),
            rng=rng,
        )
        head_events_a_raw, shared_oracle = generate_solo_melody(
            bar_chords=head_chords_a,
            phrases=head_phrases_a,
            style=base_preset.style,
            tau=max(0.62, base_preset.tau - 0.08),
            enclosure_prob=max(0.10, base_preset.enclosure_prob * 0.5),
            motif_recall_prob=0.45,
            rng=rng,
            p_min=64 if base_preset.style != "euclidean_bossa" else 59,
            p_max=80 if base_preset.style != "euclidean_bossa" else 76,
        )
        head_a_body = head_events_a_raw[:-1]
        head_ap_body = _vary_head_events(head_a_body, head_chords_a, rng, lift_climax=False)
        head_app_body = _vary_head_events(head_a_body, head_chords_a, rng, lift_climax=True)

        # Place Head In (A + A')
        piano_solo_all.extend(_offset_solo_events(head_a_body, sec_map["head_in"].start_bar, phrase_counter, trim_final_anchor=False))
        phrase_counter += len(head_phrases_a) + 1
        piano_solo_all.extend(_offset_solo_events(head_ap_body, sec_map["head_in"].start_bar + head_half_bars, phrase_counter, trim_final_anchor=False))
        phrase_counter += len(head_phrases_a) + 1

    if not is_quintet:
        # ── Compose Piano Solo Chorus 1 (Lyric & Spacious, draws from Head's Factor Oracle!) ──
        s1 = sec_map["piano_solo_1"]
        s1_bars = s1.end_bar - s1.start_bar
        s1_phrases = plan_phrase_structure(s1_bars, base_preset.style, base_preset.rest_density, rng)
        s1_events, s1_oracle = generate_solo_melody(
            bar_chords=bar_chords[s1.start_bar : s1.end_bar],
            phrases=s1_phrases,
            style=base_preset.style,
            tau=base_preset.tau,
            enclosure_prob=base_preset.enclosure_prob,
            motif_recall_prob=base_preset.motif_recall_prob,
            rng=rng,
            p_min=62 if base_preset.style != "euclidean_bossa" else 57,
            p_max=82 if base_preset.style != "euclidean_bossa" else 78,
            seed_oracle=shared_oracle if is_carol else None,
        )
        # Feed Head motifs into Solo 2's influence pool as well
        for sym in shared_oracle.symbols[:10]:
            s1_oracle.add_external_influence([sym])
        if base_preset.preset_id == "guaraldi_bop_merry":
            s1_events = _trim_turnaround_breath(s1_events, s1_bars, open_beats=6.5)
        piano_solo_all.extend(_offset_solo_events(s1_events, s1.start_bar, phrase_counter, trim_final_anchor=True))
        phrase_counter += len(s1_phrases) + 1

        # ── Compose Piano Solo Chorus 2 (Dynamic Crest — brighter register, higher energy!) ──
        s2 = sec_map["piano_solo_2"]
        s2_bars = s2.end_bar - s2.start_bar
        s2_phrases = plan_phrase_structure(
            s2_bars,
            base_preset.style,
            rest_density=max(0.26, base_preset.rest_density - 0.08),
            rng=rng,
        )
        s2_events, _ = generate_solo_melody(
            bar_chords=bar_chords[s2.start_bar : s2.end_bar],
            phrases=s2_phrases,
            style=base_preset.style,
            tau=min(1.05, base_preset.tau + 0.12),
            enclosure_prob=min(0.68, base_preset.enclosure_prob + 0.14),
            motif_recall_prob=min(0.62, base_preset.motif_recall_prob + 0.08),
            rng=rng,
            p_min=65 if base_preset.style != "euclidean_bossa" else 60,
            p_max=86 if base_preset.style != "euclidean_bossa" else 81,
            seed_oracle=s1_oracle if is_carol else None,
        )
        if base_preset.preset_id == "guaraldi_bop_merry":
            s2_events = _trim_turnaround_breath(s2_events, s2_bars, open_beats=6.5)
        piano_solo_all.extend(_offset_solo_events(s2_events, s2.start_bar, phrase_counter, trim_final_anchor=True))
        phrase_counter += len(s2_phrases) + 1

        # ── Compose Upright Double-Bass Feature Solo (Piano RH rests!) ──
        bf = sec_map["bass_feature"]
        bf_bars = bf.end_bar - bf.start_bar
        bf_phrases = plan_phrase_structure(
            bf_bars,
            "modal_ballad" if base_preset.style == "modal_ballad" else base_preset.style,
            rest_density=0.28 if base_preset.style == "gospel_ballad" else 0.38,
            rng=rng,
        )
        bass_solo_events_local, _ = generate_solo_melody(
            bar_chords=bar_chords[bf.start_bar : bf.end_bar],
            phrases=bf_phrases,
            style=base_preset.style,
            tau=0.72,
            enclosure_prob=0.25,
            motif_recall_prob=0.50,
            rng=rng,
            p_min=43,  # G2..A3 singing thumb-position acoustic double-bass solo register!
            p_max=57,
        )
        if base_preset.preset_id == "guaraldi_bop_merry":
            bass_solo_events_local = _trim_turnaround_breath(bass_solo_events_local, bf_bars, open_beats=6.5)
        bass_solo_events = _offset_solo_events(bass_solo_events_local, bf.start_bar, 0, trim_final_anchor=True)

        # ── Place Head Out (A + lifted A'' or single full carol return) ──
        ho = sec_map["head_out"]
        if is_carol:
            piano_solo_all.extend(_offset_solo_events(carol_out, ho.start_bar, phrase_counter, trim_final_anchor=False))
            phrase_counter += 8
        else:
            piano_solo_all.extend(_offset_solo_events(head_a_body, ho.start_bar, phrase_counter, trim_final_anchor=False))
            phrase_counter += len(head_phrases_a) + 1
            piano_solo_all.extend(_offset_solo_events(head_app_body, ho.start_bar + head_half_bars, phrase_counter, trim_final_anchor=False))
            phrase_counter += len(head_phrases_a) + 1

        # ── Compose Rubato Bell-Tone Coda (final 4 bars) ──
        cd = sec_map["coda"]
        if base_preset.style == "gospel_ballad":
            # Key-generalized Minor-Plagal Gospel Amen Coda: top bell voice descends (6th of I -> b6th -> 5th)
            # e.g. D5 -> Db5 -> C5 in F Major, or C5 -> Cb5(B4) -> Bb4 in Eb Major, leaving Bar 4 open for Otis!
            t_pc = unit_chords[0].root_pc
            fifth_bell = min(76, 60 + ((t_pc + 7) % 12) + (12 if ((t_pc + 7) % 12) < 5 else 0))
            amen_bells = (
                (0.4, 2.8, voicings[cd.start_bar][-1] + 12, cd.start_bar),
                (4.2, 2.8, fifth_bell + 2, min(total_bars - 1, cd.start_bar + 1)),
                (7.8, 1.6, fifth_bell + 1, min(total_bars - 1, cd.start_bar + 2)),
                (9.8, 1.4, fifth_bell, min(total_bars - 1, cd.start_bar + 3)),
            )
            for bi, (b_off, b_dur, b_pitch, c_i) in enumerate(amen_bells):
                piano_solo_all.append(
                    SoloNoteEvent(
                        start_beat=cd.start_bar * 4.0 + b_off,
                        duration_beat=b_dur,
                        midi=min(86, b_pitch),
                        chord_idx=c_i,
                        phrase_idx=phrase_counter,
                        is_phrase_start=(bi == 0),
                        is_phrase_end=(bi == len(amen_bells) - 1),
                        is_enclosure_approach=False,
                        is_strong_target=True,
                        is_syncopated_hold=False,
                        prev_leap_semitones=1,
                        is_motif_recall=True,
                    )
                )
        else:
            coda_v = voicings[cd.start_bar]
            has_coda_vocal = any(tag == "coda" for tag, _, _ in theme.vocal_script)
            # Gentle ascending bell-like So What arpeggio; leaves final 6.4 beats open when a coda vocal is billed
            bell_pitches = [p + 12 for p in coda_v]
            bell_beats = (0.4, 2.0, 3.8, 5.8, 8.0) if has_coda_vocal else (0.5, 2.2, 4.2, 6.5, 9.2)
            for bi, (b_off, b_pitch) in enumerate(zip(bell_beats, bell_pitches)):
                dur_b = (1.6 if has_coda_vocal else 2.6) if bi < len(bell_pitches) - 1 else (1.8 if has_coda_vocal else 5.8)
                piano_solo_all.append(
                    SoloNoteEvent(
                        start_beat=cd.start_bar * 4.0 + b_off,
                        duration_beat=dur_b,
                        midi=min(86, b_pitch),
                        chord_idx=min(total_bars - 1, cd.start_bar + min(3, bi)),
                        phrase_idx=phrase_counter,
                        is_phrase_start=(bi == 0),
                        is_phrase_end=(bi == len(bell_pitches) - 1),
                        is_enclosure_approach=False,
                        is_strong_target=True,
                        is_syncopated_hold=False,
                        prev_leap_semitones=5,
                        is_motif_recall=True,
                    )
                )

    # Build global active-phrase spans for interactive comping & drummer dialogue
    active_lead_for_dialogue = primary_lead_relay if is_quintet else piano_solo_all
    global_phrases: list[PhraseSpan] = []
    for p_i, ev in enumerate(active_lead_for_dialogue):
        global_phrases.append(PhraseSpan(p_i, ev.start_beat, ev.start_beat + ev.duration_beat, False, False))

    # ── Schedule Section-Aware Comping, Accompaniment Upright Bass, and Brushed Kit ──
    comp_sym = schedule_comping_rhythm(voicings, global_phrases, base_preset.style, rng)
    # Soften comping velocity by -8 during Intro, Bass Feature, and Coda for true studio dynamics!
    shaped_comp: list[SymbolicNote] = []
    for n in comp_sym:
        bar_i = int(n.start_beat // 4.0)
        if sec_map["bass_feature"].start_bar <= bar_i < sec_map["bass_feature"].end_bar:
            # During Bass Feature, thin out mid-bar jabs & soften holds so double bass shines
            if n.role == "comp_jab" and rng.random() < 0.65:
                continue
            shaped_comp.append(SymbolicNote(n.start_beat, n.duration_beat, n.midi, max(42, n.velocity - 8), n.role, n.chord_idx))
        elif bar_i < sec_map["head_in"].start_bar or bar_i >= cd.start_bar:
            if n.role == "comp_jab":
                continue
            shaped_comp.append(SymbolicNote(n.start_beat, n.duration_beat + 0.6, n.midi, max(44, n.velocity - 6), n.role, n.chord_idx))
        elif sec_map["piano_solo_2"].start_bar <= bar_i < sec_map["piano_solo_2"].end_bar:
            shaped_comp.append(SymbolicNote(n.start_beat, n.duration_beat, n.midi, min(76, n.velocity + 4), n.role, n.chord_idx))
        else:
            shaped_comp.append(n)

    # Accompaniment Upright Bass (omitted during bass_feature bars where Bass Solo takes over!)
    raw_bass = generate_bass_line(
        bar_chords,
        style=base_preset.style,
        rng=rng,
        bars_per_chorus=12 if is_amber else unit_len * 2,
    )
    accompany_bass: list[SymbolicNote] = []
    for n in raw_bass:
        bar_i = int(n.start_beat // 4.0)
        if bf.start_bar <= bar_i < bf.end_bar:
            continue  # Same single bassist is playing the melodic solo in Bars 57-72!
        if bar_i < sec_map["head_in"].start_bar:
            if is_wake_up:
                # Groovy Horace Silver / Sidewinder syncopated morning upright-bass wake-up riff!
                in_b = n.start_beat % 4.0
                if in_b < 0.2:
                    accompany_bass.append(SymbolicNote(bar_i * 4.0 + 0.0, 1.35, n.midi, 86, "bass_groove", bar_i))
                    fifth_m = min(55, n.midi + 7)
                    accompany_bass.append(SymbolicNote(bar_i * 4.0 + 1.5, 0.85, fifth_m, 76, "bass_groove", bar_i))
                    accompany_bass.append(SymbolicNote(bar_i * 4.0 + 2.5, 1.25, n.midi, 82, "bass_groove", bar_i))
                continue
            # Intro: sparse deep pedal roots on Beat 1 only
            if (n.start_beat % 4.0) > 0.2:
                continue
            accompany_bass.append(SymbolicNote(n.start_beat, 3.6, n.midi, 76 if is_amber else 78, "bass_pedal", bar_i))
        elif bar_i >= cd.start_bar:
            if base_preset.style == "gospel_ballad" or is_amber:
                # Sustain each of the 4 coda roots
                if (n.start_beat % 4.0) < 0.2:
                    accompany_bass.append(SymbolicNote(n.start_beat, 3.6, n.midi, 74 if is_amber else 76, "bass_coda", bar_i))
            elif (n.start_beat % 8.0) < 0.2:
                accompany_bass.append(SymbolicNote(n.start_beat, 7.2, n.midi, 76, "bass_coda", bar_i))
        else:
            accompany_bass.append(n)

    # Section-Aware Brushed / Stick Jazz Drum Architecture
    drums_sym = _schedule_arrangement_drums(
        sections,
        total_bars,
        global_phrases,
        base_preset.style,
        rng,
        preset_id=base_preset.preset_id,
        ensemble_kick_beats=ensemble_kick_beats,
    )

    # Apply Layer 5 KTH/WJD Microtiming & Bayesian Dynamics
    piano_solo_timed = apply_solo_microtiming_and_dynamics(
        piano_solo_all,
        bpm=base_preset.bpm,
        k_swing=base_preset.swing_scale,
        solo_delay_ms=base_preset.solo_delay_ms,
        rng=rng,
        ppqn=base_preset.ppqn,
    )
    trumpet_lead_timed = (
        apply_solo_microtiming_and_dynamics(
            trumpet_all,
            bpm=base_preset.bpm,
            k_swing=base_preset.swing_scale,
            solo_delay_ms=16.0 if is_amber else max(8.0, base_preset.solo_delay_ms * 0.78),
            rng=rng,
            ppqn=base_preset.ppqn,
            base_velocity=82 if is_amber else 86,
        )
        if trumpet_all
        else []
    )
    trumpet_bg_timed = (
        apply_solo_microtiming_and_dynamics(
            trumpet_bg_all,
            bpm=base_preset.bpm,
            k_swing=base_preset.swing_scale,
            solo_delay_ms=base_preset.solo_delay_ms,
            rng=rng,
            ppqn=base_preset.ppqn,
            base_velocity=56 if is_amber else 58,
        )
        if trumpet_bg_all
        else []
    )
    trumpet_timed_all = sorted(
        [*trumpet_lead_timed, *trumpet_bg_timed],
        key=lambda e: (e.start_tick, e.midi),
    )
    tenor_sax_timed = (
        apply_solo_microtiming_and_dynamics(
            tenor_all,
            bpm=base_preset.bpm,
            k_swing=base_preset.swing_scale,
            solo_delay_ms=base_preset.solo_delay_ms,
            rng=rng,
            ppqn=base_preset.ppqn,
            base_velocity=82 if is_amber else 84,
        )
        if tenor_all
        else []
    )
    bass_solo_timed = apply_solo_microtiming_and_dynamics(
        bass_solo_events,
        bpm=base_preset.bpm,
        k_swing=base_preset.swing_scale,
        solo_delay_ms=15.0 if is_amber else max(10.0, base_preset.solo_delay_ms * 0.72),
        rng=rng,
        ppqn=base_preset.ppqn,
        base_velocity=82,
    )
    comp_timed = apply_rhythm_microtiming(
        shaped_comp, base_preset.bpm, base_preset.swing_scale, rng, ppqn=base_preset.ppqn, track_kind="comp"
    )
    bass_acc_timed = apply_rhythm_microtiming(
        accompany_bass, base_preset.bpm, base_preset.swing_scale, rng, ppqn=base_preset.ppqn, track_kind="bass"
    )
    drums_timed = apply_rhythm_microtiming(
        drums_sym, base_preset.bpm, base_preset.swing_scale, rng, ppqn=base_preset.ppqn, track_kind="drums"
    )

    # Build exact Void-MLU target windows for our 3-5 declarative vocal cues!
    vocal_windows = _resolve_vocal_windows(theme, sec_map, bar_chords, sec_per_bar)

    max_end = max(
        e.start_sec + e.duration_sec
        for e in (
            *piano_solo_timed,
            *trumpet_timed_all,
            *tenor_sax_timed,
            *comp_timed,
            *bass_acc_timed,
            *bass_solo_timed,
            *drums_timed,
        )
    )
    total_dur = round(max_end + (4.2 if is_amber else 3.2), 3)

    metrics_events = primary_lead_relay if is_quintet else piano_solo_all
    metrics_timed = (
        sorted([*piano_solo_timed, *trumpet_lead_timed, *tenor_sax_timed], key=lambda e: (e.start_tick, e.midi))
        if is_amber
        else (trumpet_lead_timed if is_wake_up else piano_solo_timed)
    )
    metrics = compute_improv_metrics(
        seed=seed,
        style=base_preset.style,
        bpm=base_preset.bpm,
        k_swing=base_preset.swing_scale,
        solo_delay_ms=base_preset.solo_delay_ms,
        bar_chords=bar_chords,
        voicings=voicings,
        step_l1s=step_l1s,
        phrases=global_phrases,
        solo_events=metrics_events,
        solo_timed=metrics_timed,
    )

    if base_preset.style == "gospel_ballad":
        piano_solo_timed = _apply_toussaint_gospel_ornaments(
            piano_solo_timed,
            bar_chords=bar_chords,
            sec_map=sec_map,
            bpm=base_preset.bpm,
            ppqn=base_preset.ppqn,
            rng=rng,
        )

    return FullArrangementTake(
        theme=theme,
        preset=base_preset,
        sections=tuple(sections),
        bar_chords=tuple(bar_chords),
        voicings=tuple(voicings),
        step_l1s=tuple(step_l1s),
        piano_solo_timed=tuple(piano_solo_timed),
        comp_timed=tuple(comp_timed),
        bass_accompany_timed=tuple(bass_acc_timed),
        bass_solo_timed=tuple(bass_solo_timed),
        drums_timed=tuple(drums_timed),
        vocal_windows=tuple(vocal_windows),
        total_duration_sec=total_dur,
        metrics=metrics,
        oracle_states=len(shared_oracle.states) + len(s1_oracle.states),
        trumpet_timed=tuple(trumpet_timed_all),
        tenor_sax_timed=tuple(tenor_sax_timed),
    )


def _apply_toussaint_gospel_ornaments(
    solo_timed: Sequence[TimedEvent],
    bar_chords: Sequence[ChordSymbol],
    sec_map: dict[str, SectionMarker],
    bpm: float,
    ppqn: int,
    rng: Mulberry32,
) -> list[TimedEvent]:
    """Add authentic Allen Toussaint / Ellis Marsalis Crescent City gospel piano touch:

    1. Feathered 52 ms chromatic/whole-step lower grace slip-notes (e.g. G#4 -> A4 or G4 -> A4)
       kissing into strong sustained Major 3rds, 5ths, 6ths, and 9ths.
    2. Singing upper-sixth / tonic-bell right-hand double-stops on climax phrases (Solo 2 & Head Out),
       strictly guarded against same-pitch MIDI overlaps so SMF-1 NoteOn/NoteOff stays 100% balanced.
    """
    sec_per_bar = 4.0 * (60.0 / bpm)
    ticks_per_sec = (bpm / 60.0) * ppqn
    bf = sec_map["bass_feature"]
    cd = sec_map["coda"]
    s2 = sec_map["piano_solo_2"]
    ho = sec_map["head_out"]

    # Index active time spans per pitch to prevent any same-pitch overlap on MIDI channel 0
    pitch_spans: dict[int, list[tuple[float, float]]] = {}
    for ev in solo_timed:
        pitch_spans.setdefault(ev.midi, []).append((ev.start_sec, ev.start_sec + ev.duration_sec))

    def _pitch_is_free(midi_p: int, t0: float, t1: float) -> bool:
        for s, e in pitch_spans.get(midi_p, ()):
            if t0 < e + 0.008 and t1 > s - 0.008:
                return False
        return True

    def _reserve(midi_p: int, t0: float, t1: float) -> None:
        pitch_spans.setdefault(midi_p, []).append((t0, t1))

    augmented: list[TimedEvent] = list(solo_timed)
    last_ornament_sec = -10.0

    for ev in solo_timed:
        if ev.start_sec < 1.0 or (bf.start_sec - 0.2) <= ev.start_sec <= (bf.end_sec + 0.2):
            continue
        if ev.start_sec >= cd.start_sec - 0.1:
            continue
        if ev.duration_sec < 0.46 or ev.velocity < 68 or (ev.start_sec - last_ornament_sec) < 1.35:
            continue

        bar_idx = max(0, min(len(bar_chords) - 1, int(ev.start_sec // sec_per_bar)))
        ch = bar_chords[bar_idx]
        rel_pc = (ev.midi - ch.root_pc) % 12

        # Classic gospel-blues slip targets: Major 3rd (4), 5th (7), 6th/13th (9), or 9th (2)
        if rel_pc not in (4, 7, 9, 2):
            continue
        in_climax = (s2.start_sec <= ev.start_sec < s2.end_sec) or (ho.start_sec <= ev.start_sec < ho.end_sec)
        prob = 0.40 if in_climax else 0.28
        if rng.random() >= prob:
            continue

        # 1. Chromatic blue-note slip (b3 -> 3, #4 -> 5) or country-soul whole-step slip (5 -> 6, 1 -> 2)
        grace_midi = ev.midi - 1 if rel_pc in (4, 7) else ev.midi - 2
        grace_dur = 0.052
        grace_start = ev.start_sec - grace_dur
        added_any = False
        if grace_start > 0.05 and _pitch_is_free(grace_midi, grace_start, ev.start_sec - 0.003):
            g_tick = max(0, int(round(grace_start * ticks_per_sec)))
            e_tick = max(g_tick + 8, ev.start_tick - 2)
            augmented.append(
                TimedEvent(
                    start_sec=round(grace_start, 4),
                    duration_sec=round(ev.start_sec - 0.003 - grace_start, 4),
                    start_tick=g_tick,
                    duration_tick=max(6, e_tick - g_tick),
                    midi=grace_midi,
                    velocity=max(40, ev.velocity - 18),
                    role="gospel_slip",
                )
            )
            _reserve(grace_midi, grace_start, ev.start_sec)
            added_any = True

        # 2. Upper sixth or tonic-bell right-hand harmonic double-stop on singing climax notes
        #    Real pianists split hand weight across a double-stop (18 ms pinky roll + feathered bell velocity)
        #    so two simultaneous hammers never create an unnatural transient spike.
        if in_climax and ev.midi <= 77 and ev.duration_sec >= 0.68 and rng.random() < 0.42:
            bell_pcs = {ch.root_pc, (ch.root_pc + 7) % 12, (ch.root_pc + 9) % 12} - set(ch.avoid_pcs)
            bell_cands = [
                p for p in range(ev.midi + 5, min(86, ev.midi + 10))
                if (p % 12) in bell_pcs
            ]
            if bell_cands:
                bell_midi = bell_cands[-1]
                b_start = ev.start_sec + 0.018  # Natural 18 ms gospel pinky bell roll
                b_dur = ev.duration_sec * 0.88
                if _pitch_is_free(bell_midi, b_start, b_start + b_dur):
                    b_tick = max(0, int(round(b_start * ticks_per_sec)))
                    b_dtick = max(12, int(round(b_dur * ticks_per_sec)))
                    augmented.append(
                        TimedEvent(
                            start_sec=round(b_start, 4),
                            duration_sec=round(b_dur, 4),
                            start_tick=b_tick,
                            duration_tick=b_dtick,
                            midi=bell_midi,
                            velocity=max(38, min(64, ev.velocity - 24)),
                            role="gospel_bell",
                        )
                    )
                    _reserve(bell_midi, b_start, b_start + b_dur)
                    added_any = True

        if added_any:
            last_ornament_sec = ev.start_sec

    augmented.sort(key=lambda e: (e.start_tick, e.midi))
    return augmented


def _schedule_arrangement_drums(
    sections: Sequence[SectionMarker],
    total_bars: int,
    phrases: Sequence[PhraseSpan],
    style: str,
    rng: Mulberry32,
    preset_id: str = "",
    ensemble_kick_beats: Sequence[float] = (),
) -> list[SymbolicNote]:
    """Shape drummer texture dynamically across all 7 arrangement sections."""
    sec_by_bar: dict[int, str] = {}
    for s in sections:
        for b in range(s.start_bar, s.end_bar):
            sec_by_bar[b] = s.name

    kick_set = {round(kb, 2) for kb in ensemble_kick_beats}
    hits: list[SymbolicNote] = []
    for bar in range(total_bars):
        b0 = bar * 4.0
        sec = sec_by_bar.get(bar, "head_in")

        if preset_id == "wake_up_quintet":
            # Blue Note Soul-Jazz / Hard-Bop Quintet Stick, Cross-Stick, Snare & Ride-Bell Groove!
            if sec == "coda":
                if bar == sections[-1].start_bar:
                    hits.append(SymbolicNote(b0, 0.90, GM_RIDE_PING, 56, "drum_coda", bar))
                    hits.append(SymbolicNote(b0, 0.35, GM_KICK, 48, "drum_coda", bar))
                if bar == sections[-1].start_bar + 1:
                    hits.append(SymbolicNote(b0 + 2.4, 0.30, GM_SIDE_STICK, 50, "drum_coda_rim", bar))
                    hits.append(SymbolicNote(b0 + 2.4, 0.85, GM_RIDE_BELL, 48, "drum_coda_bell", bar))
                continue

            if sec == "intro":
                # Syncopated morning wake-up pocket: kick on 1 & 2&, crisp hickory cross-stick on 2 & 4!
                hits.append(SymbolicNote(b0 + 0.0, 0.25, GM_KICK, 52, "drum_kick", bar))
                hits.append(SymbolicNote(b0 + 1.5, 0.22, GM_KICK, 44, "drum_kick", bar))
                hits.append(SymbolicNote(b0 + 1.0, 0.18, GM_HIHAT_PEDAL, 52, "drum_hh", bar))
                hits.append(SymbolicNote(b0 + 3.0, 0.18, GM_HIHAT_PEDAL, 56, "drum_hh", bar))
                hits.append(SymbolicNote(b0 + 1.0, 0.14, GM_SIDE_STICK, 56, "drum_rim", bar))
                hits.append(SymbolicNote(b0 + 3.0, 0.14, GM_SIDE_STICK, 62, "drum_rim", bar))
                for r_off, r_v in ((0.0, 48), (2.0, 46), (3.5, 42)):
                    hits.append(SymbolicNote(b0 + r_off, 0.42, GM_RIDE_PING, r_v, "drum_ride", bar))
                continue

            if sec == "bass_feature":
                # Clean spruce double-bass spotlight: 2 & 4 hi-hat chick + Beat-4 cross-stick click
                hits.append(SymbolicNote(b0 + 1.0, 0.18, GM_HIHAT_PEDAL, 50, "drum_hh", bar))
                hits.append(SymbolicNote(b0 + 3.0, 0.18, GM_HIHAT_PEDAL, 54, "drum_hh", bar))
                hits.append(SymbolicNote(b0 + 3.0, 0.14, GM_SIDE_STICK, 48, "drum_rim", bar))
                continue

            # Full Quintet sections (head_in, piano_solo_1, piano_solo_2, head_out):
            is_crest = sec in ("piano_solo_2", "head_out")
            hits.append(SymbolicNote(b0 + 0.0, 0.25, GM_KICK, 52 if is_crest else 48, "drum_kick", bar))
            if bar % 2 == 1:
                hits.append(SymbolicNote(b0 + 2.5, 0.22, GM_KICK, 44, "drum_kick_sync", bar))
            hits.append(SymbolicNote(b0 + 1.0, 0.18, GM_HIHAT_PEDAL, 58, "drum_hh", bar))
            hits.append(SymbolicNote(b0 + 3.0, 0.18, GM_HIHAT_PEDAL, 62, "drum_hh", bar))

            # Swinging Blue Note spang-a-lang ride (with Ride Bell accents on Chorus 2 / Shout crest!)
            for r_off, r_v in ((0.0, 62), (1.0, 52), (1.5, 48), (2.0, 60), (3.0, 52), (3.5, 50)):
                use_bell = is_crest and r_off in (0.0, 2.0) and (bar % 2 == 0)
                hits.append(
                    SymbolicNote(
                        b0 + r_off,
                        0.45,
                        GM_RIDE_BELL if use_bell else GM_RIDE_PING,
                        r_v + (3 if is_crest else 0),
                        "drum_ride",
                        bar,
                    )
                )

            # Soul-jazz cross-stick backbeat on Beat 4 during A-sections, opening to stick-snare comping!
            if (bar % 16) < 8 and sec in ("head_in", "piano_solo_1"):
                hits.append(SymbolicNote(b0 + 3.0, 0.14, GM_SIDE_STICK, 56, "drum_rim", bar))
            elif rng.random() < (0.58 if is_crest else 0.42):
                comp_off = rng.choice((1.5, 2.5, 3.5))
                hits.append(SymbolicNote(b0 + comp_off, 0.18, GM_SNARE_STICK, 52 if is_crest else 46, "drum_snare_comp", bar))

            # Locked Art Blakey ensemble kicks on 'WAKE — UP!' & Shout Chorus horn hits!
            for sub_off in (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5):
                if round(b0 + sub_off, 2) in kick_set:
                    hits.append(SymbolicNote(b0 + sub_off, 0.24, GM_KICK, 66, "drum_horn_kick", bar))
                    hits.append(SymbolicNote(b0 + sub_off, 0.20, GM_SNARE_STICK, 64, "drum_horn_snare", bar))
            continue

        if sec == "coda":
            # Whisper brush sweep on bar 1 of coda + gentle final ride shimmer
            if bar == sections[-1].start_bar:
                hits.append(SymbolicNote(b0, 0.80, GM_RIDE_PING, 46, "drum_coda", bar))
                hits.append(SymbolicNote(b0, 0.40, GM_KICK, 40, "drum_coda", bar))
            if bar < total_bars - 1:
                hits.append(SymbolicNote(b0 + 1.0, 0.65, GM_BRUSH_SWISH, 38, "drum_coda", bar))
            continue

        if style == "gospel_ballad":
            # Crescent City slow-drag brushed drums + subtle New Orleans "Big Four" (1, 2&, 4) pocket
            is_big4_bar = (bar % 2 == 1) or ((bar % 8) == 7)
            if sec == "intro":
                hits.append(SymbolicNote(b0 + 1.0, 0.65, GM_BRUSH_SWISH, 30, "drum_brush", bar))
                hits.append(SymbolicNote(b0 + 3.0, 0.65, GM_BRUSH_SWISH, 33, "drum_brush", bar))
                if bar % 2 == 0:
                    hits.append(SymbolicNote(b0 + 0.0, 0.55, GM_RIDE_PING, 40, "drum_ride", bar))
            elif sec == "bass_feature":
                hits.append(SymbolicNote(b0 + 1.0, 0.20, GM_HIHAT_PEDAL, 40, "drum_hh", bar))
                hits.append(SymbolicNote(b0 + 3.0, 0.20, GM_HIHAT_PEDAL, 43, "drum_hh", bar))
                hits.append(SymbolicNote(b0 + 1.0, 0.62, GM_BRUSH_SWISH, 34, "drum_brush", bar))
                hits.append(SymbolicNote(b0 + 3.0, 0.62, GM_BRUSH_SWISH, 37, "drum_brush", bar))
            elif sec in ("head_in", "head_out", "piano_solo_1"):
                hits.append(SymbolicNote(b0 + 0.0, 0.28, GM_KICK, 43, "drum_kick", bar))
                if is_big4_bar and sec != "head_in":
                    hits.append(SymbolicNote(b0 + 1.5, 0.24, GM_KICK, 36, "drum_big4", bar))
                    hits.append(SymbolicNote(b0 + 3.0, 0.26, GM_KICK, 42, "drum_big4", bar))
                hits.append(SymbolicNote(b0 + 1.0, 0.20, GM_HIHAT_PEDAL, 44, "drum_hh", bar))
                hits.append(SymbolicNote(b0 + 3.0, 0.20, GM_HIHAT_PEDAL, 48, "drum_hh", bar))
                hits.append(SymbolicNote(b0 + 1.0, 0.66, GM_BRUSH_SWISH, 40, "drum_brush", bar))
                hits.append(SymbolicNote(b0 + 3.0, 0.66, GM_BRUSH_SWISH, 44, "drum_brush", bar))
                hits.append(SymbolicNote(b0 + 0.0, 0.55, GM_RIDE_PING, 47, "drum_ride", bar))
                hits.append(SymbolicNote(b0 + 2.0, 0.50, GM_RIDE_PING, 43, "drum_ride", bar))
                if rng.random() < 0.68:
                    hits.append(SymbolicNote(b0 + 3.5, 0.40, GM_RIDE_PING, 40, "drum_ride_skip", bar))
            else:  # piano_solo_2 — Full Crescent City Big-Four & 12/8 Swung Dark Ride Crest!
                hits.append(SymbolicNote(b0 + 0.0, 0.28, GM_KICK, 47, "drum_kick", bar))
                if is_big4_bar:
                    hits.append(SymbolicNote(b0 + 1.5, 0.24, GM_KICK, 40, "drum_big4", bar))
                    hits.append(SymbolicNote(b0 + 3.0, 0.26, GM_KICK, 45, "drum_big4", bar))
                    hits.append(SymbolicNote(b0 + 3.0, 0.25, GM_BRUSH_TAP, 46, "drum_big4_snare", bar))
                hits.append(SymbolicNote(b0 + 1.0, 0.20, GM_HIHAT_PEDAL, 50, "drum_hh", bar))
                hits.append(SymbolicNote(b0 + 3.0, 0.20, GM_HIHAT_PEDAL, 54, "drum_hh", bar))
                hits.append(SymbolicNote(b0 + 1.0, 0.64, GM_BRUSH_SWISH, 43, "drum_brush", bar))
                hits.append(SymbolicNote(b0 + 3.0, 0.64, GM_BRUSH_SWISH, 47, "drum_brush", bar))
                for r_off, r_v in ((0.0, 55), (1.0, 47), (1.5, 44), (2.0, 53), (3.0, 47), (3.5, 45)):
                    hits.append(SymbolicNote(b0 + r_off, 0.46, GM_RIDE_PING, r_v, "drum_ride", bar))
            continue

        if style == "euclidean_bossa":
            from .rhythm_euclid import bjorklund
            clave = bjorklund(5, 16, onset_rotation=2)
            vel_scale = 0.72 if sec in ("intro", "bass_feature") else (1.08 if sec == "piano_solo_2" else 0.92)
            for k_off, k_v in ((0.0, 48), (1.5, 36), (2.0, 46), (3.5, 36)):
                hits.append(SymbolicNote(b0 + k_off, 0.25, GM_KICK, int(k_v * vel_scale), "drum_kick", bar))
            if sec != "intro":
                for step, act in enumerate(clave):
                    if act:
                        hits.append(SymbolicNote(b0 + step * 0.25, 0.20, GM_BRUSH_TAP, int(44 * vel_scale), "drum_clave", bar))
            for hh_off in (0.0, 1.0, 2.0, 3.0) if sec in ("intro", "bass_feature") else (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5):
                hits.append(SymbolicNote(b0 + hh_off, 0.18, GM_HIHAT_PEDAL, int(38 * vel_scale), "drum_hh", bar))
            continue

        # Swing / Modal Ballad multi-section drum orchestration:
        if sec == "intro":
            # Whisper brushes on 2 & 4 + soft ride kiss every 2 bars
            hits.append(SymbolicNote(b0 + 1.0, 0.65, GM_BRUSH_SWISH, 44, "drum_brush", bar))
            hits.append(SymbolicNote(b0 + 3.0, 0.65, GM_BRUSH_SWISH, 46, "drum_brush", bar))
            if bar % 2 == 0:
                hits.append(SymbolicNote(b0 + 0.0, 0.50, GM_RIDE_PING, 44, "drum_ride", bar))

        elif sec == "bass_feature":
            # Intimate double-bass spotlight: hi-hat foot chick on 2 & 4 + soft brush swish (no ride clutter!)
            hits.append(SymbolicNote(b0 + 1.0, 0.20, GM_HIHAT_PEDAL, 44, "drum_hh", bar))
            hits.append(SymbolicNote(b0 + 3.0, 0.20, GM_HIHAT_PEDAL, 46, "drum_hh", bar))
            hits.append(SymbolicNote(b0 + 1.0, 0.60, GM_BRUSH_SWISH, 42, "drum_brush", bar))
            hits.append(SymbolicNote(b0 + 3.0, 0.60, GM_BRUSH_SWISH, 44, "drum_brush", bar))

        elif sec in ("head_in", "head_out", "piano_solo_1"):
            # Warm intimate ballad / medium groove: brushes + gentle ride pulse
            hits.append(SymbolicNote(b0 + 0.0, 0.25, GM_KICK, 44, "drum_kick", bar))
            hits.append(SymbolicNote(b0 + 1.0, 0.20, GM_HIHAT_PEDAL, 48, "drum_hh", bar))
            hits.append(SymbolicNote(b0 + 3.0, 0.20, GM_HIHAT_PEDAL, 52, "drum_hh", bar))
            hits.append(SymbolicNote(b0 + 1.0, 0.65, GM_BRUSH_SWISH, 48, "drum_brush", bar))
            hits.append(SymbolicNote(b0 + 3.0, 0.65, GM_BRUSH_SWISH, 52, "drum_brush", bar))
            if sec == "piano_solo_1" or style == "bebop_swing":
                for r_off, r_v in ((0.0, 52), (1.0, 44), (1.5, 40), (2.0, 50), (3.0, 44), (3.5, 42)):
                    hits.append(SymbolicNote(b0 + r_off, 0.45, GM_RIDE_PING, r_v, "drum_ride", bar))
            else:
                if bar % 2 == 0:
                    hits.append(SymbolicNote(b0 + 0.0, 0.50, GM_RIDE_PING, 48, "drum_ride", bar))
                hits.append(SymbolicNote(b0 + 2.0, 0.50, GM_RIDE_PING, 44, "drum_ride", bar))
                if rng.random() < 0.55:
                    hits.append(SymbolicNote(b0 + 3.5, 0.35, GM_RIDE_PING, 40, "drum_ride_skip", bar))

        else:  # piano_solo_2 — Full Swung Dark Ride Crest + interactive brush comping!
            hits.append(SymbolicNote(b0 + 0.0, 0.25, GM_KICK, 48, "drum_kick", bar))
            if bar % 2 == 1:
                hits.append(SymbolicNote(b0 + 2.0, 0.25, GM_KICK, 40, "drum_kick", bar))
            hits.append(SymbolicNote(b0 + 1.0, 0.20, GM_HIHAT_PEDAL, 54, "drum_hh", bar))
            hits.append(SymbolicNote(b0 + 3.0, 0.20, GM_HIHAT_PEDAL, 58, "drum_hh", bar))
            hits.append(SymbolicNote(b0 + 1.0, 0.60, GM_BRUSH_SWISH, 50, "drum_brush", bar))
            hits.append(SymbolicNote(b0 + 3.0, 0.60, GM_BRUSH_SWISH, 54, "drum_brush", bar))
            for r_off, r_v in ((0.0, 58), (1.0, 50), (1.5, 46), (2.0, 56), (3.0, 50), (3.5, 48)):
                hits.append(SymbolicNote(b0 + r_off, 0.45, GM_RIDE_PING, r_v, "drum_ride", bar))
            if rng.random() < 0.42:
                hits.append(SymbolicNote(b0 + rng.choice((2.5, 3.5)), 0.25, GM_BRUSH_TAP, 46, "drum_comp", bar))

    return hits


def _resolve_vocal_windows(
    theme: SongThemeSpec,
    sec_map: dict[str, SectionMarker],
    bar_chords: Sequence[ChordSymbol],
    sec_per_bar: float,
) -> list[dict[str, object]]:
    """Map semantic section anchors to concrete Void-MLU search windows (in seconds)."""
    windows: list[dict[str, object]] = []
    for idx, (anchor_tag, archetype, text) in enumerate(theme.vocal_script):
        if anchor_tag == "intro":
            s = sec_map["intro"]
            b_lo, b_hi = s.start_bar + 1, max(s.start_bar + 3, s.end_bar - 1)
        elif anchor_tag == "piano_solo_1_end":
            s = sec_map["piano_solo_1"]
            b_lo, b_hi = max(s.start_bar, s.end_bar - 3), s.end_bar + 1
        elif anchor_tag == "bass_feature_start":
            s = sec_map["bass_feature"]
            back_bars = 2 if theme.preset_id in ("guaraldi_bop_merry", "wake_up_quintet") else 1
            b_lo, b_hi = max(0, s.start_bar - back_bars), min(len(bar_chords), s.start_bar + 3)
        elif anchor_tag == "head_out_start":
            s = sec_map["head_out"]
            b_lo, b_hi = max(0, s.start_bar - 2), min(len(bar_chords), s.start_bar + 5)
        elif anchor_tag == "coda":
            s = sec_map["coda"]
            b_lo, b_hi = s.start_bar, min(len(bar_chords) + 1, s.end_bar + 1)
        else:
            s = sec_map["head_in"]
            b_lo, b_hi = s.start_bar, s.start_bar + 3

        ch = bar_chords[min(len(bar_chords) - 1, b_lo)]
        windows.append(
            {
                "cue_id": f"cue_{idx + 1:02d}_{anchor_tag}",
                "archetype": archetype,
                "text": text,
                "window_start_sec": round(b_lo * sec_per_bar, 3),
                "window_end_sec": round(b_hi * sec_per_bar, 3),
                "chord_root_pc": ch.root_pc,
                "chord_quality": ch.quality,
            }
        )
    return windows
