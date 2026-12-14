"""Reproducible session renderer CLI for dogfood-jazz-sessions."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import shutil
import subprocess
import sys

from jazz_improv import PRESETS, improvise_jazz
from rhythm_dsp import (
    BassNote,
    DrumHit,
    PianoNote,
    SalamanderGrandSampler,
    StereoStem,
    mix_quartet,
    render_brushed_drums,
    render_upright_bass,
    render_warm_pad,
    write_wav_stereo,
)


def _encode_mp3(wav_path: Path, mp3_path: Path) -> bool:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False
    cmd = [
        ffmpeg,
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(wav_path),
        "-codec:a",
        "libmp3lame",
        "-b:a",
        "256k",
        str(mp3_path),
    ]
    res = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    return res.returncode == 0


def render_session(
    preset_id: str,
    out_dir: Path,
    seed: int | None = None,
    choruses: int | None = None,
    bpm: float | None = None,
    include_pad_ab: bool = True,
    write_stems: bool = True,
) -> dict[str, object]:
    """Generate MIDI, render 16-layer Salamander Grand + Upright Bass + Brushed Drums, and master."""
    out_dir.mkdir(parents=True, exist_ok=True)
    take = improvise_jazz(preset_id, seed=seed, choruses=choruses, bpm=bpm)

    # 1. Write reproducible SMF-1 MIDI files
    piano_mid = out_dir / f"{preset_id}_piano.mid"
    trio_pb_mid = out_dir / f"{preset_id}_piano_bass.mid"
    quartet_mid = out_dir / f"{preset_id}_quartet.mid"
    piano_mid.write_bytes(take.piano_only_midi_bytes())
    trio_pb_mid.write_bytes(take.trio_piano_bass_midi_bytes())
    quartet_mid.write_bytes(take.quartet_midi_bytes())

    # 2. Convert microtimed tracks to DSP note events
    solo_piano_notes = [
        PianoNote(
            start_sec=e.start_sec,
            duration_sec=e.duration_sec,
            midi=e.midi,
            velocity=e.velocity,
            sustain_tail_sec=0.68 if take.preset.style == "modal_ballad" else 0.38,
        )
        for e in take.solo_timed
    ]
    comp_piano_notes = [
        PianoNote(
            start_sec=e.start_sec,
            duration_sec=e.duration_sec,
            midi=e.midi,
            velocity=e.velocity,
            sustain_tail_sec=0.88 if take.preset.style == "modal_ballad" else 0.42,
        )
        for e in take.comp_timed
    ]
    bass_notes = [
        BassNote(
            start_sec=e.start_sec,
            duration_sec=e.duration_sec,
            midi=e.midi,
            velocity=e.velocity,
        )
        for e in take.bass_timed
    ]
    drum_hits = [
        DrumHit(
            start_sec=e.start_sec,
            midi=e.midi,
            velocity=e.velocity,
            duration_sec=e.duration_sec,
        )
        for e in take.drums_timed
    ]

    # 3. Render acoustic stems at 44.1 kHz stereo
    dur = take.total_duration_sec
    sampler = SalamanderGrandSampler()
    piano_solo_audio = sampler.render(solo_piano_notes, dur, warmth_tilt_hz=8400.0)
    piano_comp_audio = sampler.render(comp_piano_notes, dur, warmth_tilt_hz=6800.0)
    # Give solo piano +1.5 dB prominence over comping voicings for effortless late-night clarity
    piano_audio = piano_solo_audio * (10.0 ** (1.5 / 20.0)) + piano_comp_audio * (10.0 ** (-1.8 / 20.0))

    bass_audio = render_upright_bass(bass_notes, dur, seed=take.preset.seed)
    stir = 0.030 if take.preset.style == "modal_ballad" else (0.012 if take.preset.style == "bebop_swing" else 0.0)
    drums_audio = render_brushed_drums(
        drum_hits,
        dur,
        bpm=take.preset.bpm,
        seed=take.preset.seed,
        continuous_stir_level=stir,
    )

    if write_stems:
        stems_dir = out_dir / "stems"
        stems_dir.mkdir(exist_ok=True)
        for name, audio, rev in (
            ("piano", piano_audio, 0.22),
            ("bass", bass_audio, 0.08),
            ("drums", drums_audio, 0.16),
        ):
            s_mix, _ = mix_quartet([StereoStem(name, audio, 0.0, rev)], target_lufs=-18.0)
            write_wav_stereo(stems_dir / f"{name}.wav", s_mix)

    # 4. Master pure acoustic Trio mix (Concert Grand + Upright Bass + Brushed Drums)
    reverb_rt = 1.15 if take.preset.style == "modal_ballad" else 0.85
    trio_mix, trio_report = mix_quartet(
        [
            StereoStem("piano", piano_audio, gain_db=0.0, reverb_send=0.22),
            StereoStem("bass", bass_audio, gain_db=-3.2, reverb_send=0.08),
            StereoStem("drums", drums_audio, gain_db=-6.8, reverb_send=0.16),
        ],
        target_lufs=-16.0,
        ceiling_dbfs=-1.2,
        reverb_rt60=reverb_rt,
    )
    trio_wav = write_wav_stereo(out_dir / "mix_trio.wav", trio_mix)
    trio_mp3_ok = _encode_mp3(trio_wav, out_dir / "mix_trio.mp3")

    pad_report_dict = None
    pad_mp3_ok = False
    if include_pad_ab:
        pad_audio = render_warm_pad(comp_piano_notes, dur)
        pad_mix, pad_report = mix_quartet(
            [
                StereoStem("piano", piano_audio, gain_db=0.0, reverb_send=0.22),
                StereoStem("pad", pad_audio, gain_db=-2.5, reverb_send=0.30),
                StereoStem("bass", bass_audio, gain_db=-3.2, reverb_send=0.08),
                StereoStem("drums", drums_audio, gain_db=-6.8, reverb_send=0.16),
            ],
            target_lufs=-16.0,
            ceiling_dbfs=-1.2,
            reverb_rt60=reverb_rt,
        )
        pad_wav = write_wav_stereo(out_dir / "mix_trio_pad.wav", pad_mix)
        pad_mp3_ok = _encode_mp3(pad_wav, out_dir / "mix_trio_pad.mp3")
        pad_report_dict = asdict(pad_report)

    manifest: dict[str, object] = {
        "preset": asdict(take.preset),
        "viterbi_voicings_first_chorus": [list(v) for v in take.voicings[: len(take.preset.progression)]],
        "viterbi_step_l1_first_chorus": list(take.step_l1s[: len(take.preset.progression)]),
        "viterbi_total_cost": take.viterbi_cost,
        "oracle_states": take.oracle_states,
        "metrics": take.metrics.to_dict(),
        "audio_trio": asdict(trio_report),
        "audio_trio_pad": pad_report_dict,
        "artifacts": {
            "piano_midi": piano_mid.name,
            "piano_bass_midi": trio_pb_mid.name,
            "quartet_midi": quartet_mid.name,
            "trio_wav": "mix_trio.wav",
            "trio_mp3": "mix_trio.mp3" if trio_mp3_ok else None,
            "trio_pad_wav": "mix_trio_pad.wav" if include_pad_ab else None,
            "trio_pad_mp3": "mix_trio_pad.mp3" if pad_mp3_ok else None,
        },
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render a dogfood-jazz-sessions showcase take.")
    parser.add_argument("--preset", choices=sorted(PRESETS.keys()), default="modal_ballad")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--choruses", type=int, default=None)
    parser.add_argument("--bpm", type=float, default=None)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--no-pad", action="store_true")
    parser.add_argument("--no-stems", action="store_true")
    args = parser.parse_args(argv)

    manifest = render_session(
        preset_id=args.preset,
        out_dir=args.out,
        seed=args.seed,
        choruses=args.choruses,
        bpm=args.bpm,
        include_pad_ab=not args.no_pad,
        write_stems=not args.no_stems,
    )
    print(json.dumps({"metrics": manifest["metrics"], "audio_trio": manifest["audio_trio"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
