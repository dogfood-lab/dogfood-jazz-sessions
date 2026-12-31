"""Four-bar variations on the Stroll & Trade call, over Bbm9 Eb13 Dbmaj7#11 F7alt."""

from __future__ import annotations

from dataclasses import dataclass, replace

from . import trade_score as score
from .microtiming import PerformedNote
from .prng import Mulberry32


@dataclass(frozen=True)
class MotifCell:
    offsets: tuple[float, ...]
    gates: tuple[float, ...]
    pitches: tuple[int, ...]

    def __post_init__(self) -> None:
        if not len(self.offsets) == len(self.gates) == len(self.pitches):
            raise ValueError("Each pitch needs an onset and gate")

    def reverse_pitches(self) -> MotifCell:
        return replace(self, pitches=self.pitches[::-1])


CALL = MotifCell((.64, 1.02, 2.62), (.31, .54, 1.03), (65, 61, 67))
# Each rhythm is a bar of (onset, gate) pairs. The short last eighth leaves
# space for the next attack even when that player leans ahead of the beat.
_RHYTHMS = {
    "call": tuple(zip(CALL.offsets, CALL.gates)),
    "answer": ((.02, 1.44), (1.64, .28), (2.03, .50), (2.64, .31), (3.02, .70)),
    "breath": ((.02, 1.58), (2.64, .31)),
    "climb": ((.64, .83), (1.64, .31), (2.02, .55), (2.64, 1.08)),
    "push": ((.02, .48), (.64, .30), (1.02, .43), (1.64, .32), (2.02, .57), (3.63, .31)),
    "line": ((.03, .52), (.64, .31), (1.02, .52), (1.63, .31), (2.02, .55), (2.64, .32), (3.01, .77)),
    "late": ((1.64, .30), (2.02, .53), (2.64, .32), (3.02, .84)),
    "hang": ((.02, 2.63),),
    "cut": ((.03, .48), (.64, .31), (1.02, .56), (1.64, .28), (2.02, .74)),
}

# Melody lines in concert pitch. Soloists take different routes through these
# phrases. Each group is a question, an answer, a lift and a turnaround.
_LINES = (
    (("call", CALL.pitches), ("answer", (68, 67, 65, 61, 60)),
     ("climb", (61, 65, 67, 72)), ("cut", (73, 71, 69, 68, 66))),
    (("answer", (65, 68, 70, 72, 73)), ("call", CALL.reverse_pitches().pitches),
     ("breath", (68, 72)), ("late", (75, 73, 69, 66))),
    (("late", (60, 61, 65, 68)), ("push", (70, 72, 73, 70, 67, 63)),
     ("answer", (65, 68, 72, 73, 79)), ("breath", (78, 69))),
    (("hang", (70,)), ("late", (73, 72, 70, 67)),
     ("line", (68, 72, 73, 75, 77, 75, 72)), ("call", (69, 66, 63))),
    (("push", (65, 63, 61, 60, 58, 65)), ("climb", (67, 70, 73, 72)),
     ("hang", (67,)), ("answer", (68, 69, 71, 73, 75))),
    (("line", (77, 75, 73, 72, 70, 68, 65)), ("breath", (67, 60)),
     ("late", (61, 65, 68, 72)), ("cut", (75, 76, 75, 73, 69))),
    (("breath", (70, 65)), ("line", (63, 65, 67, 70, 72, 73, 75)),
     ("call", (77, 73, 79)), ("hang", (78,))),
    (("climb", (65, 68, 70, 72)), ("late", (73, 70, 67, 65)),
     ("push", (61, 63, 65, 67, 68, 72)), ("line", (73, 71, 69, 68, 66, 63, 60))),
)
_SHELLS = ((56, 61, 65), (55, 61, 65), (53, 60, 67), (57, 63, 68))
_BASS = (
    ((34, 37, 41, 40), (39, 43, 46, 38), (37, 41, 44, 43), (41, 39, 36, 33)),
    ((34, 41, 44, 40), (39, 34, 31, 36), (37, 36, 32, 30), (29, 36, 39, 35)),
    ((34, 32, 29, 28), (27, 31, 34, 36), (37, 41, 43, 42), (41, 36, 33, 32)),
)
# A separate counterline for the returning tenor, below the trumpet.
_SHADOW = ((58, 61, 65, 68), (55, 58, 61, 65), (53, 56, 60, 65), (51, 54, 57, 61))


def rhythm_section(index: int, rng: Mulberry32, sparse: bool = False) -> dict[str, list[PerformedNote]]:
    """Walk underneath the soloist. On the bass feature only pedal hat and brush answer."""
    bass, drums = [], []
    for bar, walk in enumerate(_BASS[index % len(_BASS)]):
        for beat, pitch in enumerate(walk):
            t = 4 * bar + beat
            if not sparse:
                bass.append(PerformedNote(t + rng.uniform(-.009, .015), rng.uniform(.72, .94),
                                          pitch, (88, 73, 81, 74)[beat] + rng.randint(-3, 3), "bass"))
                drums.append(PerformedNote(t + rng.uniform(-.012, .012), .48,
                                           53 if bar == 2 and beat == 0 and index % 3 == 2 else 51,
                                           (65, 54, 62, 56)[beat] + rng.randint(-4, 4), "drums"))
                if beat == 0:
                    drums.append(PerformedNote(t, .4, 36, 45, "drums"))
                if beat in (1, 3) and rng.random() < .81:
                    drums.append(PerformedNote(t + rng.uniform(.61, .66), .31, 51, 48, "drums"))
            if beat in (1, 3):
                drums.append(PerformedNote(t + .012, .34, 44, 52, "drums"))
            if beat == (index + bar) % 3:
                drums.append(PerformedNote(t + .666, .35, 37 if bar % 2 == 0 else 39, 52, "drums"))
    return {"drums": drums, "bass": bass}


def play_line(lead: str, line: int, index: int, rng: Mulberry32, *, return_head: bool = False):
    """Give each chair a distinct articulation, register and accompaniment."""
    feature = lead == "bass"
    parts = rhythm_section(index, rng, sparse=feature)
    head = lead == "frontline"
    voice = "trumpet" if head else lead
    melody = parts.setdefault(voice, [])
    for bar, (shape, pitches) in enumerate(_LINES[line]):
        start = 4 * bar
        if voice == "piano" and (bar + index) % 3 != 1:
            # An offbeat left hand under the treble. Keep the rub below the line.
            for pitch in _SHELLS[bar][:2]:
                melody.append(PerformedNote(start + (1.64 if bar % 2 else .02), .44, pitch, 64, "left_hand"))
        for k, ((offset, gate), pitch) in enumerate(zip(_RHYTHMS[shape], pitches, strict=True)):
            onset = start + offset + rng.uniform(-.009, .009)
            velocity = (93 if k == 0 else 82) + rng.randint(-5, 5)
            if voice == "piano":
                melody.append(PerformedNote(onset, gate, pitch + (12 if line in (0, 1, 4, 7) else 0),
                                             velocity, "performed_solo"))
            elif feature:
                melody.append(PerformedNote(onset, gate, pitch - 24, velocity, "bass_solo"))
            else:
                articulation = "staccato" if gate < .4 else "vibrato" if gate > 1.4 else "auto"
                if k == 0 and bar == 0 and gate > .65:
                    articulation = "scoop"
                melody.append(PerformedNote(onset, gate, pitch - (12 if voice == "tenor" else 0),
                                             velocity, articulation))
                if head and (return_head or bar % 2 == 0 or k == 0):
                    lower = min(_SHADOW[bar], key=lambda p: abs(pitch - 9 - p))
                    parts.setdefault("tenor", []).append(
                        PerformedNote(onset + .016, gate * .93, lower, velocity - 10, articulation)
                    )
        if feature and index % 2 and bar == 3:
            parts["drums"].append(PerformedNote(start + 3.63, .29, 53, 68, "drums"))
    return parts


def drum_answer(round_index: int):
    """Keep the call and its one-beat displacement, change the surrounding fills."""
    hits = list(score.KIT["drums"])
    if round_index:
        hits = [n for n in hits if n.midi == 44 or int(n.start_beat // 4) in (0, 2)]
        for bar, pattern in zip((1, 3), ((37, 39, 39, 36, 53), (39, 36, 37, 39, 36))):
            if round_index % 2 == 0:
                pattern = pattern[::-1]
            for i, (offset, key) in enumerate(zip((.02, .66, 1.32, 2.01, 3.62), pattern)):
                hits.append(PerformedNote(4 * bar + offset, .31, key, (81, 56, 70, 94, 79)[i], "drums"))
    return {"drums": hits}
