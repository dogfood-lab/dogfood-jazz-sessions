"""Offline unit and CLI tests for src/dogfood_jazz_cli.py."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

import dogfood_jazz_cli as cli
from rhythm_dsp.salamander_piano import SAMPLE_RATE, SalamanderGrandSampler


@dataclass
class _StubTheme:
    slug: str
    title: str
    composer: str
    seed: int


@dataclass
class _StubPreset:
    preset_id: str
    style: str
    bpm: float
    swing_scale: float
    seed: int = 42


def _make_stub_arrangement(
    *,
    preset_id: str,
    style: str,
    dur: float = 0.6,
    vocal_windows: list[dict[str, object]] | None = None,
) -> SimpleNamespace:
    note = SimpleNamespace(start_sec=0.05, duration_sec=0.25, midi=60, velocity=82)
    bass_note = SimpleNamespace(start_sec=0.05, duration_sec=0.25, midi=45, velocity=84)
    drum_note = SimpleNamespace(start_sec=0.05, duration_sec=0.10, midi=42, velocity=70)
    return SimpleNamespace(
        theme=_StubTheme(slug=f"stub-{style}", title=f"Stub {style}", composer="Test", seed=42),
        preset=_StubPreset(preset_id=preset_id, style=style, bpm=108.0, swing_scale=0.65),
        sections=[],
        metrics=SimpleNamespace(to_dict=lambda: {"stub": True}),
        total_duration_sec=dur,
        piano_solo_timed=[note],
        comp_timed=[note],
        bass_accompany_timed=[bass_note],
        bass_solo_timed=[bass_note],
        drums_timed=[drum_note],
        trumpet_timed=[],
        tenor_sax_timed=[],
        vocal_windows=vocal_windows or [],
        piano_only_midi_bytes=lambda: b"MThd",
        quartet_midi_bytes=lambda: b"MThd",
    )


def test_cli_list_characters_outputs_roster_json(capsys: pytest.CaptureFixture[str]) -> None:
    rc = cli.main(["--list-characters"])
    assert rc == 0
    out = capsys.readouterr()
    payload = json.loads(out.out)
    assert payload["schema_version"] == "dogfood-jazz-character-roster/v1"
    assert isinstance(payload["jazz_ethos"], str) and payload["jazz_ethos"]
    assert any(c["id"] == "celeste-ribbon" for c in payload["characters"])
    assert out.err == ""


def test_character_roster_resolution_editable_and_wheel_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from rhythm_dsp import characters as chars

    repo_roster = Path(__file__).resolve().parents[1] / "roster" / "characters.json"
    pkg_roster = chars.packaged_roster_path()
    assert repo_roster.is_file()
    assert pkg_roster.is_file()
    assert repo_roster.read_bytes() == pkg_roster.read_bytes()
    assert chars.default_roster_path() == repo_roster.resolve()

    # Simulate a wheel install inside site-packages where repo-level roster/characters.json is absent.
    fake_pkg_dir = tmp_path / "venv" / "lib" / "site-packages" / "rhythm_dsp"
    fake_data_dir = fake_pkg_dir / "data"
    fake_data_dir.mkdir(parents=True)
    fake_roster = fake_data_dir / "characters.json"
    fake_roster.write_bytes(pkg_roster.read_bytes())
    fake_module_file = fake_pkg_dir / "characters.py"
    fake_module_file.write_text("# stub\n", encoding="utf-8")

    monkeypatch.setattr(chars, "__file__", str(fake_module_file))
    assert chars.packaged_roster_path() == fake_roster.resolve()
    assert chars.default_roster_path() == fake_roster.resolve()

    by_id, _, ethos = chars.load_character_roster()
    assert "celeste-ribbon" in by_id
    assert ethos
    assert chars.resolve_character_voice("celeste-ribbon").id == "celeste-ribbon"

    rc = cli.main(["--list-characters"])
    assert rc == 0
    out = capsys.readouterr()
    assert out.err == ""
    payload = json.loads(out.out)
    assert any(c["id"] == "celeste-ribbon" for c in payload["characters"])


def test_cli_list_characters_missing_roster_returns_json_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from rhythm_dsp import characters as chars

    fake_module_file = tmp_path / "venv" / "lib" / "site-packages" / "rhythm_dsp" / "characters.py"
    fake_module_file.parent.mkdir(parents=True)
    fake_module_file.write_text("# stub\n", encoding="utf-8")

    monkeypatch.setattr(chars, "__file__", str(fake_module_file))
    rc = cli.main(["--list-characters"])
    assert rc == 1
    out = capsys.readouterr()
    assert out.out == ""
    err = json.loads(out.err)
    assert err["code"] == "ROSTER_LOAD_FAILED"
    assert err["retryable"] is False
    assert "characters.json" in err["message"]


def test_cli_missing_out_returns_exit_code_2_with_structured_error(capsys: pytest.CaptureFixture[str]) -> None:
    rc = cli.main(["--session", "001"])
    assert rc == 2
    out = capsys.readouterr()
    assert out.out == ""
    err = json.loads(out.err)
    assert err["code"] == "MISSING_OUT_DIR"
    assert err["retryable"] is False
    assert "--out" in err["message"]


def test_encode_mp3_absent_and_present_ffmpeg(tmp_path: Path) -> None:
    wav_path = tmp_path / "in.wav"
    mp3_path = tmp_path / "out.mp3"

    with patch.object(cli.shutil, "which", return_value=None):
        with pytest.raises(RuntimeError, match="ffmpeg executable not found"):
            cli._encode_mp3(wav_path, mp3_path)

    with (
        patch.object(cli.shutil, "which", return_value="/usr/bin/ffmpeg"),
        patch.object(cli.subprocess, "run", return_value=SimpleNamespace(returncode=0, stderr="")) as mock_run,
    ):
        assert cli._encode_mp3(wav_path, mp3_path) == mp3_path
        cmd = mock_run.call_args.args[0]
        assert cmd[0] == "/usr/bin/ffmpeg"
        assert str(wav_path) in cmd and str(mp3_path) in cmd

    with (
        patch.object(cli.shutil, "which", return_value="/usr/bin/ffmpeg"),
        patch.object(cli.subprocess, "run", return_value=SimpleNamespace(returncode=1, stderr="simulated codec failure")),
    ):
        with pytest.raises(RuntimeError, match="simulated codec failure"):
            cli._encode_mp3(wav_path, mp3_path)


def test_cli_render_exception_returns_exit_code_1_json(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    with patch.object(cli, "render_themed_session", side_effect=RuntimeError("synthetic DSP failure")):
        rc = cli.main(["--session", "001", "--out", str(tmp_path / "fail_out")])
    assert rc == 1
    out = capsys.readouterr()
    assert out.out == ""
    err = json.loads(out.err)
    assert err["code"] == "RENDER_FAILED"
    assert "synthetic DSP failure" in err["message"]
    assert err["retryable"] is False


def test_cli_main_preset_render_session_short_duration(
    tmp_path: Path,
    synthetic_salamander_sfz: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    dur = 0.5
    n = int(round(dur * SAMPLE_RATE))
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    tone = np.column_stack([0.15 * np.sin(2.0 * np.pi * 220.0 * t), 0.15 * np.sin(2.0 * np.pi * 220.0 * t)])
    note = SimpleNamespace(start_sec=0.05, duration_sec=0.20, midi=60, velocity=80)
    fake_take = SimpleNamespace(
        preset=_StubPreset(preset_id="modal_ballad", style="modal_ballad", bpm=120.0, swing_scale=0.6, seed=42),
        metrics=SimpleNamespace(to_dict=lambda: {"notes": 1}),
        total_duration_sec=dur,
        solo_timed=[note],
        comp_timed=[note],
        bass_timed=[SimpleNamespace(start_sec=0.05, duration_sec=0.20, midi=45, velocity=80)],
        drums_timed=[SimpleNamespace(start_sec=0.05, duration_sec=0.10, midi=42, velocity=70)],
        piano_only_midi_bytes=lambda: b"MThd",
        quartet_midi_bytes=lambda: b"MThd",
    )

    out_dir = tmp_path / "preset_out"
    with (
        patch.object(cli, "improvise_jazz", return_value=fake_take),
        patch.object(cli, "SalamanderGrandSampler", lambda: SalamanderGrandSampler(synthetic_salamander_sfz)),
        patch.object(cli, "render_upright_bass", return_value=tone.copy()),
        patch.object(cli, "render_brushed_drums", return_value=tone.copy() * 0.3),
        patch.object(cli, "_encode_mp3", return_value=False),
    ):
        rc = cli.main(["--preset", "modal_ballad", "--out", str(out_dir), "--no-pad"])

    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["preset"]["preset_id"] == "modal_ballad"
    assert payload["audio_trio"]["clipped_samples"] == 0
    assert (out_dir / "manifest.json").exists()
    assert (out_dir / "mix_trio.wav").exists()
    assert not (out_dir / "mix_trio_pad.wav").exists()


def test_cli_main_themed_bossa_and_gospel_short_runs(
    tmp_path: Path,
    synthetic_salamander_sfz: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    dur = 0.5
    n = int(round(dur * SAMPLE_RATE))
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    tone = np.column_stack([0.14 * np.sin(2.0 * np.pi * 261.63 * t), 0.14 * np.sin(2.0 * np.pi * 329.63 * t)])

    # 1. Euclidean Bossa branch (Session 003) via cli.main
    bossa_arr = _make_stub_arrangement(preset_id="euclidean_bossa", style="euclidean_bossa", dur=dur)
    bossa_out = tmp_path / "bossa_out"
    with (
        patch.object(cli, "compose_full_arrangement", return_value=bossa_arr),
        patch.object(cli, "SalamanderGrandSampler", lambda: SalamanderGrandSampler(synthetic_salamander_sfz)),
        patch.object(cli, "render_nylon_guitar", return_value=tone.copy()),
        patch.object(cli, "render_warm_pad", return_value=tone.copy() * 0.4),
        patch.object(cli, "render_upright_bass", return_value=tone.copy()),
        patch.object(cli, "render_brushed_drums", return_value=tone.copy() * 0.3),
        patch.object(cli, "_encode_mp3", return_value=False),
    ):
        rc = cli.main(["--session", "003", "--out", str(bossa_out), "--no-vocals", "--no-stems"])

    assert rc == 0
    bossa_payload = json.loads(capsys.readouterr().out)
    assert bossa_payload["title"] == "Stub euclidean_bossa"
    assert bossa_payload["audio_master_studio"]["clipped_samples"] == 0
    assert (bossa_out / "master_studio.wav").exists()

    # 2. Gospel Ballad branch (Session 004) with hot piano peak (> 0.85) + single-character vocal + None cue
    hot_piano = np.full((n, 2), 1.1, dtype=np.float64) * np.sin(2.0 * np.pi * 220.0 * t)[:, None]

    class _HotSampler:
        def render(self, notes, total_dur, warmth_tilt_hz=8100.0):
            return hot_piano.copy()

    class _PartialVocalSynth:
        def __init__(self) -> None:
            self._calls = 0

        def synthesize_cue(self, spec, **kwargs):
            self._calls += 1
            if self._calls == 1:
                return None  # exercises `if res is None: continue`
            clip = tone[: SAMPLE_RATE // 5].copy()
            rec = SimpleNamespace(wav_start_sec=0.05, wav_end_sec=0.25, to_dict=lambda: {"cue_id": spec.cue_id})
            return clip, rec

    gospel_arr = _make_stub_arrangement(
        preset_id="gospel_ballad",
        style="gospel_ballad",
        dur=dur,
        vocal_windows=[
            {"cue_id": "skip_me", "archetype": "celeste-ribbon", "text": "x", "window_start_sec": 0.05, "window_end_sec": 0.2, "chord_root_pc": 0, "chord_quality": "maj7"},
            {"cue_id": "keep_me", "archetype": "celeste-ribbon", "text": "y", "window_start_sec": 0.25, "window_end_sec": 0.45, "chord_root_pc": 0, "chord_quality": "maj7"},
        ],
    )
    gospel_out = tmp_path / "gospel_out"
    with (
        patch.object(cli, "compose_full_arrangement", return_value=gospel_arr),
        patch.object(cli, "SalamanderGrandSampler", _HotSampler),
        patch.object(cli, "JazzVocalSynthesizer", _PartialVocalSynth),
        patch.object(cli, "render_hammond_b3", return_value=tone.copy() * 0.5),
        patch.object(cli, "render_upright_bass", return_value=tone.copy()),
        patch.object(cli, "render_brushed_drums", return_value=tone.copy() * 0.3),
        patch.object(cli, "_encode_mp3", return_value=False),
    ):
        rc = cli.main(["--session", "004", "--out", str(gospel_out)])

    assert rc == 0
    gospel_payload = json.loads(capsys.readouterr().out)
    assert gospel_payload["vocal_cues"] == 1
    assert (gospel_out / "stems" / "hammond_b3_chorale.wav").exists()
    assert (gospel_out / "stems" / "vocals.wav").exists()
