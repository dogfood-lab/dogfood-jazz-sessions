"""Session 010. Build a continuous score from the original rehearsal and new fours."""

from __future__ import annotations

from dataclasses import dataclass, replace

from . import trade_score as score
from .arrangement import FullArrangementTake, SectionMarker, THEMED_SESSIONS
from .harmony_viterbi import parse_chord
from .melody_ir import SoloNoteEvent
from .metrics import compute_improv_metrics
from .microtiming import PerformedNote, performed_notes_to_timed
from .presets import PRESETS
from .prng import Mulberry32
from .rhythm_euclid import PhraseSpan
from .trade_album import arrange_album, handoff, voice_phrases
from .trade_lines import drum_answer, play_line

VAMP = ("Bbm9", "Eb13", "Dbmaj7#11", "F7alt")


@dataclass(frozen=True)
class Trade:
    """A complete phrase. No variation number means play the captured performance."""

    lead: str
    variation: int | None = None
    returning: bool = False
    # Incoming player can explicitly answer in another register, or keep a rest.
    catch_midi: int | None = None
    # Optional final horn note in cue-relative beats before a drum feature.
    ending: PerformedNote | None = None
    double_pickup: bool = False

    @property
    def chords(self) -> tuple[str, ...]:
        if self.lead == "stop_time":
            return ("Bbm9", "F7alt")
        if self.lead == "tutti_button":
            return ("Bbm6/9",)
        return VAMP


OPEN = Trade("stop_time")
BUTTON = Trade("tutti_button")
REHEARSAL = (OPEN, Trade("tenor"), Trade("drums"), Trade("piano"), Trade("trumpet"), BUTTON)
_ORIGINALS = {"stop_time": score.STOP, "tenor": score.COLEMAN, "drums": score.KIT,
              "piano": score.CARBON, "trumpet": score.MARCUS, "tutti_button": score.BUTTON}


def trade_chart(form: str) -> tuple[Trade, ...]:
    if form == "rehearsal":
        return REHEARSAL
    if form not in ("club", "album"):
        raise ValueError("Unknown trade form. Choose rehearsal, club or album.")
    long = form == "album"
    head = (0, 2, 3, 1) if long else (0, 1)
    chart = [OPEN, *(Trade("frontline", i) for i in head)]
    chart.extend(Trade("tenor", i) for i in ((None, 4, 2, 5, 6, 7) if long else (None, 2)))
    chart.extend(Trade("piano", i) for i in ((3, 1, 5, 7, 4, None) if long else (4, None)))
    # Each piano turnaround hands a Gb to the next trumpet's F.
    for r in range(3 if long else 1):
        chart.extend((Trade("trumpet", (None, 0, 4)[r]), Trade("tenor", (3, 1, 5)[r]),
                      Trade("drums", r), Trade("piano", (0, 6, None)[r])))
    if long:
        chart.extend(Trade("bass", i) for i in (0, 4, 3, 1))
    chart.extend(Trade("frontline", i, returning=True) for i in head[:-1])
    chart.extend((Trade("trumpet", returning=True), BUTTON))
    return tuple(chart)


def _passage(cue: Trade, index: int, rng: Mulberry32):
    if cue.variation is None:
        if cue.lead not in _ORIGINALS:
            raise ValueError(f"No captured part for {cue.lead}")
        parts = dict(_ORIGINALS[cue.lead])
        if cue.lead == "trumpet" and cue.returning:
            # A quiet answering reed behind the reprise, out before the break.
            parts["tenor"] = (
                PerformedNote(.04, 1.01, 53, 68, "auto"),
                PerformedNote(4.66, .29, 55, 73, "staccato"),
                PerformedNote(5.04, .55, 49, 70, "auto"),
                PerformedNote(6.66, .24, 53, 76, "staccato"),
            )
        return parts
    if cue.lead == "drums":
        return drum_answer(cue.variation)
    if cue.lead not in ("tenor", "trumpet", "piano", "bass", "frontline") or not 0 <= cue.variation < 8:
        raise ValueError(f"Invalid trade {cue}")
    return play_line(cue.lead, cue.variation, index, rng, return_head=cue.returning)


def _catch_baton(tracks, first: int, cue: Trade) -> None:
    """A chart can ask for an in-register catch. Leave other entrances as played."""
    keys = [n for n in tracks["piano"] if n.role == "performed_solo" and first - 16 <= n.start_beat < first]
    horn = [n for n in tracks["trumpet"] if first <= n.start_beat < first + 16]
    if not keys or not horn:
        raise ValueError("A catch needs a piano phrase and an answering trumpet")
    link = handoff(keys, horn, tracks["drums"])
    at = first + .02
    if link.incoming.start_beat < first + .6:
        i = tracks["trumpet"].index(link.incoming)
        tracks["trumpet"][i] = replace(link.incoming, midi=cue.catch_midi)
        return
    pickup = PerformedNote(at, .42, cue.catch_midi, 94, "scoop")
    tracks["trumpet"].extend(link.finish(pickup))


def _piano_metrics(preset, chords, notes, timed, phrases):
    events = []
    for i, n in enumerate(notes):
        phrase = next(p for p in phrases if p.start_beat <= n.start_beat < p.end_beat)
        events.append(SoloNoteEvent(
            start_beat=n.start_beat, duration_beat=n.duration_beat, midi=n.midi,
            chord_idx=int(n.start_beat // 4), phrase_idx=phrase.phrase_idx,
            is_phrase_start=i == 0 or notes[i - 1].start_beat < phrase.start_beat,
            is_phrase_end=i == len(notes) - 1 or notes[i + 1].start_beat >= phrase.end_beat,
            is_strong_target=abs(n.start_beat - round(n.start_beat / 2) * 2) <= .05,
            is_enclosure_approach=False, is_syncopated_hold=False, prev_leap_semitones=0,
            is_motif_recall=False,
        ))
    return compute_improv_metrics(
        preset.seed, preset.style, preset.bpm, preset.swing_scale, preset.solo_delay_ms,
        chords, (), (), phrases, events, timed, performed_polyphony=True,
    )


def compose_trade_session(
    form: str = "album", seed_override: int | None = None, *, chart: tuple[Trade, ...] | None = None,
) -> FullArrangementTake:
    """Compile cue lengths into half-open bars once. Both outputs share the timed notes."""
    chart = trade_chart(form) if chart is None else chart
    if (len(chart) < 3 or chart[0] != OPEN or chart[-1] != BUTTON
            or any(t.lead in ("stop_time", "tutti_button") for t in chart[1:-1])):
        raise ValueError("A trade chart needs one stop-time opening, one or more fours and a final button")
    theme = THEMED_SESSIONS["010"]
    seed = theme.seed if seed_override is None else seed_override
    rng = Mulberry32(seed)
    preset = replace(PRESETS[theme.preset_id], title=theme.title, key_label="B-flat minor",
                     progression=VAMP, choruses=len(chart) - 2, bpm=156.0, seed=seed)
    q = 60 / preset.bpm
    tracks: dict[str, list[PerformedNote]] = {
        k: [] for k in ("trumpet", "tenor", "drums", "piano", "bass", "bass_solo")
    }
    sections, chords, gains, phrases = [], [], [], []
    for index, cue in enumerate(chart):
        first = len(chords)
        chords.extend(map(parse_chord, cue.chords))
        end = len(chords)
        start_sec, end_sec = first * 4 * q, end * 4 * q
        label = ("head_out" if cue.returning else "head_in") if cue.lead == "frontline" else cue.lead
        sections.append(SectionMarker(f"{label}_{first + 1:03}", label, first, end, start_sec, end_sec))
        if cue.lead == "piano":
            gains.append((start_sec, end_sec, 2.7))
        if cue.lead in ("piano", "tutti_button"):
            phrases.append(PhraseSpan(len(phrases), first * 4, end * 4, False, cue == BUTTON))
        parts = _passage(cue, index, rng)
        if index == len(chart) - 2:
            # The last beat belongs to the drummer, regardless of who takes the last four.
            parts["drums"] = [n for n in parts["drums"] if n.start_beat < 15] + [
                n for n in score.MARCUS["drums"] if n.start_beat >= 15
            ]
        for name, part in parts.items():
            dest = "bass_solo" if name == "bass" and cue.lead == "bass" else name
            for n in part:
                tracks[dest].append(replace(n, start_beat=round(first * 4 + n.start_beat, 6)))
    # A local ending or register decision must never switch off the rest of the chart.
    form_cues = tuple(Trade(t.lead, t.variation, t.returning) for t in chart)
    album = form_cues == trade_chart("album")
    if album:
        arrange_album(tracks, preset.bpm)
    for index, cue in enumerate(chart):
        if cue.catch_midi is not None:
            if cue.lead != "trumpet" or chart[index - 1].lead != "piano":
                raise ValueError("A trumpet catch must follow piano")
            _catch_baton(tracks, sections[index].start_bar * 4, cue)
        if cue.ending is None:
            continue  # An unresolved phrase is complete as written.
        if cue.lead not in ("tenor", "trumpet") or chart[index + 1].lead != "drums":
            raise ValueError("A horn ending needs a following drum feature")
        section = sections[index]
        start, end = section.start_bar * 4, section.end_bar * 4
        voice = tracks[cue.lead]
        kit = tracks["drums"]
        link = handoff([n for n in voice if start <= n.start_beat < end],
                       [n for n in kit if end <= n.start_beat < end + 16], kit)
        candidate = replace(cue.ending, start_beat=start + cue.ending.start_beat)
        voice.extend(link.finish(candidate, double_pickup=cue.double_pickup))
    timed = {}
    for name, notes in tracks.items():
        notes.sort(key=lambda n: n.start_beat)
        events = performed_notes_to_timed(notes, preset.bpm, preset.ppqn)
        timed[name] = (voice_phrases(name, events, preset.ppqn)
                       if album and name in ("tenor", "trumpet") else tuple(events))
    metrics = _piano_metrics(preset, chords, tracks["piano"], timed["piano"], phrases)
    return FullArrangementTake(
        theme=theme, preset=preset, sections=tuple(sections), bar_chords=tuple(chords),
        voicings=(), step_l1s=(), piano_solo_timed=timed["piano"], comp_timed=(),
        bass_accompany_timed=timed["bass"], bass_solo_timed=timed["bass_solo"],
        drums_timed=timed["drums"], trumpet_timed=timed["trumpet"], tenor_sax_timed=timed["tenor"],
        vocal_windows=(), total_duration_sec=(len(chords) * 4 - 2) * q + 1.1,
        metrics=metrics, oracle_states=0, piano_gain_spans=tuple(gains), trade_album=album,
    )
