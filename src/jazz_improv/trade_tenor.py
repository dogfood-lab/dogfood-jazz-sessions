"""The Long Way Home • original concert-pitch tenor part for Stroll & Trade.
One-based bar and beat. Fractional beats already include swing and player placement.
A phrase specifies its exact release. An optional sixth column shortens a gate.
"""

from .microtiming import PerformedNote


def beat(b, t):
    return round((b - 1) * 4 + t - 1, 6)


def coleman() -> list[PerformedNote]:
    notes = []

    def phrase(label, release, *rows):
        off = beat(*release)
        for i, row in enumerate(rows):
            b, t, p, v, *extra = row
            start = beat(b, t)
            last = i + 1 == len(rows)
            next_at = off if last else beat(*rows[i + 1][:2])
            gap = 0.045 if not last else 0
            gate = extra[1] if len(extra) > 1 else next_at - start - gap
            role = extra[0] if extra else ("legato" if i else "auto")
            if not 0.18 <= gate <= next_at - start + 0.00001:
                raise ValueError(f"Invalid gate in {label} at {row}")
            notes.append(PerformedNote(start, round(gate, 6), p, v, role))

    def worry(b, first, strengths):
        # Three beats between accents. The pickup and little semitone curl
        # stay the same as the accent walks back through the measure.
        for i, ((x, y, z), strength) in enumerate(zip(first, strengths, strict=True)):
            start = beat(b, 2.64) + 3 * i
            for dt, gate, p, v, art in (
                (0, 0.355, x, strength, "scoop" if i == 0 else "staccato"),
                (0.403, 0.525, y, strength - 8, "legato"),
                (1, 0.91 if i % 2 == 0 else 1.28, z, strength - 4, "legato"),
            ):
                notes.append(PerformedNote(round(start + dt, 6), gate, p, v, art))

    # Bbm9 | Eb13 | Dbmaj7#11 | F7alt. Wait for Ray's first two beats.
    phrase(
        "Low question",
        (21, 3.64),
        (19, 3.078, 46, 85, "scoop"),
        (19, 3.65, 49, 78),
        (19, 4.061, 48, 81),
        (20, 1.64, 51, 75),
        (20, 2.048, 53, 81),
        (20, 2.642, 55, 85),
        (20, 3.065, 58, 88),
        (20, 4.025, 61, 89),
        (20, 4.655, 60, 78),
        (21, 1.64, 56, 81),
        (21, 2.015, 55, 89, "vibrato"),
    )
    # Exactly six beats of tenor rest, with the cross-stick and the bass audible.
    phrase(
        "Long answer",
        (25, 4.21),
        (23, 1.64, 53, 75, "scoop"),
        (23, 2.07, 55, 71),
        (23, 2.64, 56, 81),
        (23, 3.046, 60, 88),
        (23, 3.642, 61, 82),
        (23, 4.046, 65, 96),
        (24, 1.64, 63, 79),
        (24, 2.03, 61, 86),
        (24, 2.648, 60, 80),
        (24, 3.04, 58, 82),
        (24, 3.64, 55, 78),
        (24, 4.05, 53, 75),
        (25, 1.64, 56, 77),
        (25, 2.028, 60, 89),
        (25, 2.646, 61, 80),
        (25, 3.012, 55, 85, "fall"),
    )
    phrase(
        "Crooked pickup",
        (26, 4.38),
        (26, 2.64, 54, 69, "staccato", 0.30),
        (26, 3.055, 53, 77),
        (26, 3.64, 51, 68),
        (26, 4.012, 57, 84),
    )
    low = (46, 49, 48)
    up = (53, 56, 55)
    worry(27, [low, low, low, up], [84, 90, 93, 95])
    phrase(
        "Answer the rim",
        (33, 3.60),
        (30, 4.64, 54, 75, "scoop"),
        (31, 1.64, 53, 83),
        (31, 2.065, 56, 80),
        (31, 2.65, 58, 84),
        (31, 3.08, 60, 83),
        (31, 3.645, 61, 88),
        (31, 4.04, 65, 98),
        (32, 1.65, 67, 91),
        (32, 2.036, 65, 77),
        (32, 2.65, 63, 75),
        (32, 3.055, 61, 85),
        (32, 3.65, 60, 79),
        (32, 4.03, 58, 76),
        (32, 4.64, 55, 81),
        (33, 1.65, 56, 83),
        (33, 2.01, 53, 84, "fall"),
    )
    phrase(
        "Rising register",
        (37, 4.64),
        (34, 4.64, 48, 74, "scoop"),
        (35, 1.068, 49, 73),
        (35, 1.64, 53, 77),
        (35, 2.04, 56, 82),
        (35, 2.65, 58, 88),
        (35, 3.077, 61, 85),
        (35, 4.044, 60, 82),
        (35, 4.64, 58, 77),
        (36, 1.65, 60, 76),
        (36, 2.05, 61, 82),
        (36, 2.645, 63, 85),
        (36, 3.05, 65, 91),
        (36, 3.64, 67, 91),
        (36, 4.02, 70, 101, "vibrato"),
        (37, 1.65, 68, 89),
        (37, 2.06, 65, 78),
        (37, 2.64, 63, 82),
        (37, 3.02, 61, 89, "fall"),
    )
    # Walk back down into Coleman's existing C3 over F7alt.
    phrase(
        "Return to the low C",
        (42, 1.0),
        (39, 2.665, 46, 85, "scoop"),
        (39, 3.08, 49, 77),
        (39, 3.65, 48, 74),
        (39, 4.06, 53, 80),
        (40, 1.65, 55, 83),
        (40, 2.056, 58, 84),
        (40, 2.64, 60, 76),
        (40, 3.075, 61, 93),
        (40, 4.05, 63, 83),
        (40, 4.64, 60, 79),
        (41, 1.67, 56, 76),
        (41, 2.05, 55, 80),
        (41, 2.66, 56, 82),
        (41, 3.016, 60, 83),
        (41, 4.62, 63, 78),
    )
    # The first four enters during Marcus's last bar. The open six beats at
    # the end leave the drummer and walking bass a full bar and a half.
    phrase(
        "Anticipation",
        (73, 3.0),
        (70, 4.64, 48, 76, "scoop"),
        (71, 1.64, 49, 83),
        (71, 2.07, 53, 86),
        (71, 2.645, 56, 78),
        (71, 3.065, 58, 89),
        (71, 3.64, 60, 78),
        (71, 4.046, 61, 91),
        (72, 1.65, 60, 81),
        (72, 2.04, 58, 80),
        (72, 2.646, 55, 78),
        (72, 3.06, 53, 84),
        (72, 4.03, 56, 82),
        (72, 4.645, 60, 77),
        (73, 1.016, 61, 94, "vibrato"),
    )
    # Start late. The existing cross-stick is 11 ms behind the first attack.
    worry(87, [low, low, low, up, (54, 57, 56)], [85, 91, 96, 100, 89])
    # No answer on the downbeat. Peak midway through, then ease out to the kit.
    phrase(
        "Last reply",
        (105, 1.595),
        (103, 3.076, 46, 84, "scoop"),
        (103, 3.64, 49, 80),
        (103, 4.061, 48, 82),
        (103, 4.65, 51, 76),
        (104, 1.06, 53, 84),
        (104, 1.645, 55, 82),
        (104, 2.04, 58, 89),
        (104, 2.65, 60, 81),
        (104, 3.06, 61, 87),
        (104, 3.65, 63, 89),
        (104, 4.064, 65, 96),
    )
    # Answer Marcus's long G with short notes. The opening pair returns
    # an octave down, with G bent to Gb. The kit takes the rest of the line.
    for b, t, gate, p, v in (
        (105, 1.640, 0.266, 67, 94),
        (105, 2.041, 0.325, 65, 87),
        (105, 3.640, 0.274, 58, 99),
        (105, 4.038, 0.305, 61, 85),
        (105, 4.640, 0.248, 60, 92),
        (106, 1.640, 0.263, 57, 102),
        (106, 2.026, 0.308, 60, 87),
        (106, 2.640, 0.235, 59, 96),
        (106, 4.022, 0.328, 54, 92),
    ):
        notes.append(PerformedNote(beat(b, t), gate, p, v, "staccato"))
    return notes
