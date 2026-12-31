"""Performed passages for the long chart. All times are in beats, before MIDI rounding."""

from dataclasses import dataclass, replace
from typing import Sequence

from .microtiming import PerformedNote as Note, TimedEvent
from .trade_tenor import beat, coleman


@dataclass(frozen=True)
class Handoff:
    """Two players on one clock. A pickup can belong to the incoming four."""

    outgoing: Note
    incoming: Note
    pickups: tuple[Note, ...]

    @property
    def release(self) -> float:
        return self.outgoing.start_beat + self.outgoing.duration_beat

    @property
    def gap(self) -> float:
        return self.incoming.start_beat - self.release

    def finish(self, resolution: Note | None, *, double_pickup: bool = False) -> tuple[Note, ...]:
        """An optional last note. A drum already on the subdivision can take it instead."""
        if resolution is None:
            return ()
        if (
            resolution.start_beat < self.release
            or resolution.start_beat + resolution.duration_beat > self.incoming.start_beat
        ):
            raise ValueError("Resolution would overlap a player")
        if not double_pickup and any(abs(n.start_beat - resolution.start_beat) < 0.04 for n in self.pickups):
            return ()
        return (resolution,)


def handoff(outgoing: Sequence[Note], incoming: Sequence[Note], kit: Sequence[Note]) -> Handoff:
    """Use the players' own phrases, including anticipations and delayed attacks."""
    last = max(outgoing, key=lambda n: (n.start_beat, n.midi))
    first = min(incoming, key=lambda n: n.start_beat)
    release = last.start_beat + last.duration_beat
    return Handoff(last, first, tuple(n for n in kit if release <= n.start_beat < first.start_beat))


def keys(bpm: float) -> list[Note]:
    """Answer C3 with C5. Leave two beats clear before the next shell."""
    at = beat(43, 1)
    notes = [
        Note(at + 0.64, 0.32, 72, 83, "performed_solo"),
        Note(at + 1.02, 0.80, 73, 87, "performed_solo"),
        Note(at + 2.02, 0.98, 68, 78, "performed_solo"),
    ]
    for i, (pitch, velocity) in enumerate(((56, 53), (61, 50), (65, 55))):
        notes.append(Note(at + 1.004 + i * 0.002 * bpm / 60, 0.80, pitch, velocity, "left_hand"))
    notes.extend(Note(beat(44, 2), 0.44, pitch, 64, "left_hand") for pitch in (55, 61))
    return notes


def catch(bar: int, bpm: float) -> list[Note]:
    """After the high F, drop an octave in 57 ms or wait 200 ms to climb."""
    start = beat(bar, 1)
    low = bar == 83
    second = 0.50 + (0.057 if low else 0.200) * bpm / 60
    return [
        Note(start + 0.02, 0.48, 77, 94, "scoop"),
        Note(start + second, 1.33 - second if low else 0.31, 65 if low else 67, 82, "staccato"),
        Note(start + 1.64, 0.31, 61 if low else 68, 78, "staccato"),
        Note(start + 2.02, 0.85, 58 if low else 70, 84, "auto"),
    ]


STICKS = ((105, 3.018, 0.16, 67), (106, 1.013, 0.17, 76), (106, 3.026, 0.15, 64))
ACCENTS = {(105, 37): 69, (106, 39): 85}


def arrange_album(tracks: dict[str, list[Note]], bpm: float) -> None:
    """Voice the long chart over the seeded walking rhythm section, before timing."""
    tracks["piano"] = keys(bpm) + [
        n
        for n in tracks["piano"]
        if not (
            beat(43, 1) <= n.start_beat < beat(44, 1)
            or (beat(44, 1) <= n.start_beat < beat(45, 1) and n.role == "left_hand")
        )
    ]
    for bar in (83, 99):
        tracks["trumpet"] = catch(bar, bpm) + [
            n for n in tracks["trumpet"] if not beat(bar, 1) <= n.start_beat < beat(bar + 1, 1)
        ]

    # Keep both ensemble parts and the turnaround into Carbon's first chorus.
    reed = coleman()
    tracks["tenor"] = reed + [
        n
        for n in tracks["tenor"]
        if n.start_beat < beat(19, 1)
        or beat(42, 1) <= n.start_beat < beat(70, 4.64)
        or n.start_beat >= beat(107, 1)
    ]
    kit = tracks["drums"]
    for i, n in enumerate(kit):
        key = (int(n.start_beat // 4) + 1, n.midi)
        if key in ACCENTS:
            kit[i] = replace(n, velocity=ACCENTS[key])
    for bar, t, gate, velocity in STICKS:
        at = beat(bar, t)
        space = handoff([n for n in reed if n.start_beat < at], [n for n in reed if n.start_beat > at], kit)
        if (at - space.release) * 60 / bpm < 0.040 or (space.incoming.start_beat - at) * 60 / bpm < 0.115:
            raise ValueError(f"No room for stick reply in bar {bar}")
        kit.append(Note(at, gate, 39, velocity, "stick_reply"))


# Round-robin starting positions are part of the performance, like articulation.
# Restart at each breath so an edit cannot re-voice the next phrase. The band
# returns to its head sound irrespective of the lengths of the traded solos.
SAMPLE_STARTS = {
    "tenor": {
        1: 0,
        19: 42,
        23: 53,
        26: 69,
        27: 73,
        30: 85,
        34: 101,
        39: 119,
        42: 134,
        70: 141,
        87: 155,
        103: 170,
        105: 181,
        106: 186,
        131: 189,
    },
    "trumpet": {1: 0, 67: 70, 83: 88, 99: 106, 100: 112},
}


def voice_phrases(name: str, events: list[TimedEvent], ppqn: int) -> tuple[TimedEvent, ...]:
    starts = SAMPLE_STARTS[name]
    voiced = []
    previous = 0
    slot = 0
    for event in events:
        bar = 1 + event.start_tick // (ppqn * 4)
        if previous != bar:
            slot = starts.get(bar, slot)
            previous = bar
        voiced.append(replace(event, sample_slot=slot))
        slot += 1
    return tuple(voiced)
