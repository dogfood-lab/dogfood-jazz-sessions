"""Regression anchors for the played Session 010 score and its longer forms."""

from hashlib import sha256
import json
import wave

import numpy as np
import pytest

from jazz_improv import compose_full_arrangement, compose_trade_session, parse_chord
from jazz_improv.harmony_viterbi import (
    generate_bebop_rootless_candidates, generate_bossa_guitar_candidates,
    generate_gospel_soul_candidates, generate_modal_quartal_candidates,
)
from jazz_improv.trade import BUTTON, OPEN, Trade
from jazz_improv.trade_lines import CALL
from rhythm_dsp.trade_render import _ride_piano

Q = 60 / 156


def test_native_rehearsal_matches_both_independently_decoded_midi_files():
    take = compose_full_arrangement("010", form="rehearsal")
    assert [(s.start_bar, s.end_bar) for s in take.sections] == [
        (0, 2), (2, 6), (6, 10), (10, 14), (14, 18), (18, 19),
    ]
    assert not (take.comp_timed or take.voicings or take.vocal_windows)
    tracks = (take.piano_solo_timed, take.bass_accompany_timed, take.trumpet_timed,
              take.tenor_sax_timed, take.drums_timed)
    assert [len(t) for t in tracks] == [51, 51, 26, 19, 161]
    assert take.metrics.realized_rest_density == pytest.approx(.868, abs=.001)
    assert sha256(take.piano_only_midi_bytes()).hexdigest() == (
        "51892475da2cb94bba14417839eb355ec434b7b3f7ddc0afc987fe34e3c28ba3")
    assert sha256(take.quartet_midi_bytes()).hexdigest() == (
        "9f2e80a38b88440fddd4790faf7bcfbf4ca074eb2ad38851462088511db30012")
    for part in tracks:
        for e in part:
            assert abs(e.start_tick - e.start_sec / Q * 480) <= .500001
            assert abs(e.start_tick + e.duration_tick - (e.start_sec + e.duration_sec) / Q * 480) <= .500001


def test_the_breaks_are_played_space():
    take = compose_trade_session("rehearsal")
    keys = take.piano_solo_timed
    assert [(e.midi, e.start_tick) for e in keys if e.start_tick == 19507] == [(76, 19507), (77, 19507)]
    assert [e.start_tick for e in keys[-4:]] == [34565] * 4
    assert take.bar_chords[-1].symbol == "Bbm6/9"
    assert parse_chord("Bbm6/9").chord_pcs == {10, 1, 5, 7, 0}
    peak = next(e for e in keys if e.midi == 79)
    end = peak.start_sec + peak.duration_sec
    reentry = next(e.start_sec for e in keys if e.start_sec > end)
    assert reentry - end == pytest.approx(.419230769)
    assert any(end < e.start_sec < reentry and e.midi == 36 for e in take.bass_accompany_timed)
    assert any(end < e.start_sec < reentry and e.midi == 37 for e in take.drums_timed)
    marcus = [e for e in take.trumpet_timed if 56 * Q <= e.start_sec < 72 * Q]
    assert keys[-5].midi == 66
    assert (marcus[0].midi, marcus[0].start_tick, marcus[0].role) == (65, 26890, "scoop")
    assert tuple(e.midi for e in marcus[5:8]) == CALL.reverse_pitches().pitches
    assert CALL.reverse_pitches().offsets == CALL.offsets
    assert marcus[8].start_sec - marcus[7].start_sec - marcus[7].duration_sec == pytest.approx(.496153846)
    pickup = [e for e in take.drums_timed if 71 * Q <= e.start_sec < 72 * Q]
    assert [e.midi for e in pickup] == [39, 44, 39, 36]
    assert pickup[1].start_sec - pickup[0].start_sec == pytest.approx(.004)


@pytest.mark.parametrize("form,bars", [("club", 51), ("album", 147)])
def test_expanded_chart(form, bars):
    take = compose_trade_session(form)
    assert len(take.bar_chords) == bars == take.sections[-1].end_bar
    assert all(a.end_bar == b.start_bar for a, b in zip(take.sections, take.sections[1:]))
    assert bool(take.bass_solo_timed) == (form == "album")
    assert take.quartet_midi_bytes() == compose_full_arrangement("010", form=form).quartet_midi_bytes()
    assert take.quartet_midi_bytes() != compose_trade_session(form, 17).quartet_midi_bytes()
    for section in take.sections:
        if section.label == "drums":
            for track in (take.trumpet_timed, take.tenor_sax_timed, take.piano_solo_timed,
                          take.bass_accompany_timed):
                assert not any(section.start_sec <= n.start_sec < section.end_sec - .01 for n in track)
    assert [e.midi for e in take.piano_solo_timed[-4:]] == [55, 61, 65, 72]
    assert take.piano_solo_timed[-1].start_sec == pytest.approx(((bars - 1) * 4 + .01) * Q)


def test_custom_four_and_invalid_forms():
    take = compose_trade_session(chart=(OPEN, Trade("drums"), BUTTON))
    assert len(take.bar_chords) == 7
    assert [e.midi for e in take.drums_timed if 23 * 480 <= e.start_tick < 24 * 480] == [39, 44, 39, 36]
    with pytest.raises(ValueError):
        compose_trade_session(chart=(OPEN, BUTTON))
    with pytest.raises(ValueError):
        compose_trade_session("mystery")
    with pytest.raises(ValueError):
        compose_full_arrangement("001", form="club")


def test_every_piano_trumpet_trade_resolves_in_the_same_register():
    take = compose_trade_session("album")
    answers = []
    for prev, cue in zip(take.sections, take.sections[1:]):
        if (prev.label, cue.label) == ("piano", "trumpet"):
            keys = [n for n in take.piano_solo_timed if n.role == "performed_solo" and n.start_sec < cue.start_sec]
            catch = next(n for n in take.trumpet_timed if n.start_sec >= cue.start_sec)
            assert catch.start_sec - cue.start_sec == pytest.approx(.02 * Q)
            assert catch.role == "scoop"
            answers.append((keys[-1].midi, catch.midi))
    assert answers == [(66, 65), (78, 77), (78, 77)]


def test_consecutive_piano_fours_share_one_ride_and_release_before_button():
    audio = np.ones((600, 2))
    _ride_piano(audio, ((1, 3, 2.7), (3, 5, 2.7)), 100, .4)
    assert np.all(audio[:100] == 1)
    np.testing.assert_allclose(audio[100:480], 10 ** (2.7 / 20))
    assert np.all(np.diff(audio[480:500, 0]) < 0)
    assert np.all(audio[500:] == 1)


def test_button_candidates_retain_the_ninth():
    for build in (generate_bebop_rootless_candidates, generate_bossa_guitar_candidates,
                  generate_gospel_soul_candidates, generate_modal_quartal_candidates):
        options = build(parse_chord("Bbm6/9"))
        assert options
        for voicing in options:
            pcs = {n % 12 for n in voicing}
            assert {0, 1, 7} <= pcs <= {0, 1, 5, 7, 10}


def test_instrumental_cli_real_dsp_short_chart(tmp_path, synthetic_salamander_sfz, monkeypatch):
    from dataclasses import replace
    import dogfood_jazz_cli as cli

    base = compose_trade_session(chart=(OPEN, Trade("drums"), BUTTON))

    def _clip_track(events, limit=2):
        return tuple(
            replace(e, start_sec=0.05 + idx * 0.25, duration_sec=min(e.duration_sec, 0.35))
            for idx, e in enumerate(events[:limit])
        )

    short_take = replace(
        base,
        piano_solo_timed=_clip_track(base.piano_solo_timed),
        bass_accompany_timed=_clip_track(base.bass_accompany_timed),
        trumpet_timed=_clip_track(base.trumpet_timed),
        tenor_sax_timed=_clip_track(base.tenor_sax_timed),
        drums_timed=_clip_track(base.drums_timed, limit=3),
        total_duration_sec=1.2,
        piano_gain_spans=((0.1, 0.6, 2.7),),
    )

    monkeypatch.setenv("SALAMANDER_SFZ_DIR", str(synthetic_salamander_sfz))
    monkeypatch.setenv("JAZZ_HORNS_CACHE_DIR", str(tmp_path / "empty"))
    monkeypatch.setattr(cli, "compose_full_arrangement", lambda *_a, **_kw: short_take)
    monkeypatch.setattr(cli, "_encode_mp3", lambda wav, dest: dest)
    out = tmp_path / "render_short"
    assert cli.main(["--session", "010", "--form", "rehearsal", "--out", str(out)]) == 0
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["vocal_cues"] == []
    assert manifest["audio_master_studio"]["clipped_samples"] == 0
    assert {p.stem for p in (out / "stems").glob("*.wav")} == {"bass", "piano", "trumpet", "tenor", "drums"}
    with wave.open(str(out / "master_studio.wav")) as audio:
        assert audio.getnchannels() == 2 and audio.getframerate() == 44100
        assert audio.getnframes() == round(short_take.total_duration_sec * 44100)
    assert not manifest["acoustic_horns"] and manifest["master_settings"] is None
    assert (out / manifest["artifacts"]["quintet_midi"]).read_bytes() == short_take.quartet_midi_bytes()
    with pytest.raises(SystemExit) as exc:
        cli.main(["--session", "001", "--form", "club", "--out", str(out)])
    assert exc.value.code == 2


@pytest.mark.slow
@pytest.mark.parametrize("form", ["rehearsal", "album"])
def test_instrumental_cli_real_dsp(tmp_path, synthetic_salamander_sfz, monkeypatch, form):
    import dogfood_jazz_cli as cli

    monkeypatch.setenv("SALAMANDER_SFZ_DIR", str(synthetic_salamander_sfz))
    monkeypatch.setenv("JAZZ_HORNS_CACHE_DIR", str(tmp_path / "empty"))
    # The offline suite exercises the WAV and MIDI paths without requiring ffmpeg.
    monkeypatch.setattr(cli, "_encode_mp3", lambda wav, dest: dest)
    out = tmp_path / "render"
    assert cli.main(["--session", "010", "--form", form, "--out", str(out)]) == 0
    take = compose_trade_session(form)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["vocal_cues"] == []
    assert manifest["audio_master_studio"]["clipped_samples"] == 0
    assert {p.stem for p in (out / "stems").glob("*.wav")} == {"bass", "piano", "trumpet", "tenor", "drums"}
    with wave.open(str(out / "master_studio.wav")) as audio:
        assert audio.getnchannels() == 2 and audio.getframerate() == 44100
        assert audio.getnframes() == round(take.total_duration_sec * 44100)
    assert not manifest["acoustic_horns"] and manifest["master_settings"] is None
    assert (out / manifest["artifacts"]["quintet_midi"]).read_bytes() == take.quartet_midi_bytes()
    with pytest.raises(SystemExit) as exc:
        cli.main(["--session", "001", "--form", "club", "--out", str(out)])
    assert exc.value.code == 2
