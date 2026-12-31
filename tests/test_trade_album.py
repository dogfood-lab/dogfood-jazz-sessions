"""Read the released score back independently, then check the dry players in isolation."""

from dataclasses import replace
from hashlib import sha256
from io import BytesIO

import numpy as np
import pytest

from jazz_improv.microtiming import PerformedNote
from jazz_improv.trade import compose_trade_session, trade_chart
from jazz_improv.trade_album import handoff
from rhythm_dsp.brushed_drums import render_brushed_drums
from rhythm_dsp.horns import HornSectionSampler, render_tenor_sax
from rhythm_dsp.trade_render import _horns, _kit


def note_events(data):
    def vlq(stream):
        value = 0
        while True:
            byte = stream.read(1)[0]
            value = value * 128 + (byte & 127)
            if byte < 128:
                return value

    smf = BytesIO(data)
    header = smf.read(14)
    assert header[:4] == b"MThd" and int.from_bytes(header[12:], "big") == 480
    for _ in range(int.from_bytes(header[10:12], "big")):
        assert smf.read(4) == b"MTrk"
        size = int.from_bytes(smf.read(4), "big")
        stream = BytesIO(smf.read(size))
        tick = 0
        while stream.tell() < size:
            tick += vlq(stream)
            status = stream.read(1)[0]
            if status == 255:
                stream.read(1)
                stream.read(vlq(stream))
            elif status >> 4 == 12:
                stream.read(1)
            else:
                assert status >> 4 in (8, 9)
                yield (tick, status, *stream.read(2))


def bars(track, first, last):
    return [n for n in track if (first - 1) * 1920 <= n.start_tick < last * 1920]


def with_f3(double):
    chart = list(trade_chart("album"))
    last = max(i for i, cue in enumerate(chart) if cue.lead == "tenor")
    chart[last] = replace(
        chart[last], ending=PerformedNote(15.64, 0.285, 53, 104, "staccato"), double_pickup=double
    )
    return compose_trade_session(chart=tuple(chart))


def test_one_note_against_snap():
    take = compose_trade_session()
    air = take.quartet_midi_bytes()
    snap = with_f3(True).quartet_midi_bytes()
    assert with_f3(False).quartet_midi_bytes() == air  # let the existing ride cover the pickup
    assert sha256(snap).hexdigest() == "f23e8d33821382c0f197794fc587e325dedade4114739a4f63c1c543db66ee72"
    assert sha256(air).hexdigest() == "15c235f965e1edfcddbe7105ef503fd5d27e5434d8077b564e0d36b196f4b1fd"
    assert sha256(take.piano_only_midi_bytes()).hexdigest() == (
        "3b058c56ec9c89ae841934d95859efa2f6d7b16093d686f1621245a58b26beb9"
    )
    prior, after = list(note_events(snap)), list(note_events(air))
    deleted = [(203347, 148, 53, 104), (203484, 132, 53, 0)]
    assert [e for e in prior if e in deleted] == deleted
    assert [e for e in prior if e not in deleted] == after
    assert len(after) == 4954
    assert (203208, 132, 54, 0) in after and (203347, 153, 51, 48) in after
    solo = bars(take.drums_timed, 107, 110)[0]
    last = bars(take.tenor_sax_timed, 106, 106)[-1]
    assert (solo.start_tick, solo.midi, solo.velocity) == (203830, 39, 94)
    assert solo.start_tick - last.start_tick - last.duration_tick == 622
    assert solo.start_sec - last.start_sec - last.duration_sec == pytest.approx(0.498153846)


def test_concert_pitches_breaths_and_entrances():
    take = compose_trade_session()
    tenor, keys = take.tenor_sax_timed, take.piano_solo_timed
    assert not bars(keys, 19, 42)
    assert bars(tenor, 42, 42)[-1].midi == 48
    entry = bars(keys, 43, 43)
    assert [n.midi for n in entry] == [72, 56, 61, 65, 73, 68]
    assert np.diff([n.start_sec for n in entry[1:4]]) == pytest.approx([0.002, 0.002])
    shell = bars(keys, 44, 44)[:2]
    assert [(n.midi, n.velocity) for n in shell] == [(55, 64), (61, 64)]
    assert shell[0].start_tick - entry[-1].start_tick - entry[-1].duration_tick == 960
    for bar, pitches in ((83, [77, 65, 61, 58]), (99, [77, 67, 68, 70]), (101, [67])):
        assert [n.midi for n in bars(take.trumpet_timed, bar, bar)] == pitches
    assert bars(take.trumpet_timed, 101, 101)[0].duration_tick > 1200
    pickup = bars(tenor, 70, 70)[0]
    assert pickup.midi == 48 and pickup.start_tick + pickup.duration_tick > 70 * 1920
    note = bars(tenor, 19, 21)[-1]
    assert bars(tenor, 23, 23)[0].start_tick - note.start_tick - note.duration_tick == 2880
    note = bars(tenor, 71, 73)[-1]
    assert 74 * 1920 - note.start_tick - note.duration_tick == 2880
    figure = bars(tenor, 87, 90)
    assert [n.midi for n in figure[:9]] == [46, 49, 48] * 3
    assert list(np.diff([n.start_tick for n in figure[::3]])) == [1440] * 4
    assert [n.velocity for n in bars(take.drums_timed, 105, 106) if n.midi in (37, 39)] == [
        69,
        67,
        76,
        64,
        85,
    ]
    assert len(bars(take.bass_solo_timed, 115, 130)) == len(take.bass_solo_timed) > 40
    assert take.bar_chords[-1].symbol == "Bbm6/9"


def test_handoff_uses_player_time_even_when_the_answer_anticipates_the_bar():
    question = PerformedNote(14, 1, 54, 80)
    answer = PerformedNote(15.64, 1, 48, 76)
    link = handoff([question], [answer], [])
    assert link.gap == pytest.approx(0.64)
    assert not link.finish(None)
    with pytest.raises(ValueError):
        link.finish(PerformedNote(15.3, 0.5, 53, 80))


def test_dry_samples_stay_local_when_an_attack_changes(tmp_path):
    take = compose_trade_session()
    other = with_f3(True)

    # Bring the out-head closer to the cut, keeping a rest for the horn EQ.
    def reed(session):
        part = bars(session.tenor_sax_timed, 106, 106) + bars(session.tenor_sax_timed, 131, 131)
        notes = [
            replace(n, start_sec=n.start_sec - (105 if n.start_sec < 180 else 128) * 240 / 156)
            for n in _horns(part)
        ]
        return render_tenor_sax(notes, 5, sampler=HornSectionSampler(tmp_path), seed=101031)

    a, b = reed(take), reed(other)
    assert np.any(a != b)
    # Recursive EQ still has subnormal tails during the rest.
    np.testing.assert_allclose(a[3 * 44100 :], b[3 * 44100 :], atol=1e-12, rtol=0)
    assert np.array_equal(a[4 * 44100 :], b[4 * 44100 :])
    assert np.any(a[3 * 44100 :])
    # Adding a snare reply must leave the next ride's noise and pitch intact.
    ride = next(n for n in take.drums_timed if n.midi == 51)
    reply = next(n for n in take.drums_timed if n.role == "stick_reply")
    hits = [replace(ride, start_sec=0), replace(ride, start_sec=2)]

    def kit(events):
        return render_brushed_drums(_kit(events), 3, continuous_stir_level=0)

    original = kit(hits)
    extra = kit(hits + [replace(reply, start_sec=0.5)])
    assert np.any(extra != original)
    np.testing.assert_allclose(extra[2 * 44100 :], original[2 * 44100 :], atol=1e-12, rtol=0)


def test_chart_can_choose_register_without_retiming_or_revoicing_other_phrases():
    chart = list(trade_chart("album"))
    first = next(i for i, t in enumerate(chart) if t.lead == "trumpet")
    chart[first] = replace(chart[first], catch_midi=77)
    before = compose_trade_session()
    after = compose_trade_session(chart=tuple(chart))
    assert before.tenor_sax_timed == after.tenor_sax_timed
    assert before.drums_timed == after.drums_timed
    changes = [(a, b) for a, b in zip(before.trumpet_timed, after.trumpet_timed, strict=True) if a != b]
    assert len(changes) == 1
    a, b = changes[0]
    assert a.midi == 65 and replace(a, midi=77) == b
