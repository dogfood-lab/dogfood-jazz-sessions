"""One continuous instrumental pass for Session 010, preserving the played articulations."""

from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
from typing import Callable

import numpy as np

from jazz_improv.arrangement import FullArrangementTake
from .brushed_drums import DrumHit, render_brushed_drums
from .horns import HornNote, HornSectionSampler, render_jazz_trumpet, render_tenor_sax
from .mixer import MasterSettings, StereoStem, mix_quartet, write_wav_stereo
from .salamander_piano import PianoNote, SalamanderGrandSampler
from .upright_bass import BassNote, render_upright_bass


# Measured console settings for the selected acoustic album. Keep an edit
# local, including in a long rest where the DC estimate would otherwise move.
STICK_STREAM = 105  # bar where the replies first enter
ALBUM_FADERS = {
    "trumpet": -0.8151337171771118, "tenor": -1.9687027326894473,
    "bass": -2.9264326208756017, "drums": 12.162500604377215, "piano": -6.113984201955422,
}
ALBUM_MASTER = MasterSettings(
    (-5.621765494486796e-10, -3.428210279026228e-11), 1.0113758996744495, 0.8627444638608138,
)


def _horns(events):
    return [HornNote(e.start_sec, e.duration_sec, e.midi, e.velocity, e.role, e.sample_slot)
            for e in events]


def _kit(events):
    # Stick replies have their own noise stream, independent of ride, hat and kick.
    return [DrumHit(e.start_sec, e.midi, e.velocity, e.duration_sec,
                    stream=STICK_STREAM if e.role == "stick_reply" else 0) for e in events]


def _ride_piano(audio, spans, sr, beat_sec):
    """Keep consecutive fours up together. Ease back over the last half beat."""
    for i, (start, end, gain) in enumerate(spans):
        left, right = round(start * sr), round(end * sr)
        continuing = i + 1 < len(spans) and spans[i + 1][0] == end and spans[i + 1][2] == gain
        fade = 0 if continuing else min(right - left, round(.5 * beat_sec * sr))
        audio[left:right - fade] *= 10 ** (gain / 20)
        if fade:
            audio[right - fade:right] *= 10 ** (np.linspace(gain, 0, fade)[:, None] / 20)


def _active_gain(audio, sr, target):
    """Match active 100 ms blocks, so long rests never cause a chair to jump in level."""
    size = sr // 10
    blocks = audio[:len(audio) // size * size].reshape(-1, size * 2)
    levels = np.sqrt(np.mean(blocks ** 2, axis=1))
    active = levels[levels > levels.max() * .05]
    if not len(active):
        raise ValueError("A scored instrument rendered silence")
    return float(target - 20 * np.log10(np.percentile(active, 72)))


def render_trade(
    take: FullArrangementTake, out_dir: Path, form: str, write_stems: bool,
    encode_mp3: Callable[[Path, Path], Path],
) -> dict[str, object]:
    out_dir.mkdir(parents=True, exist_ok=True)
    sr, dur, seed = 44100, take.total_duration_sec, take.preset.seed
    piano_path = out_dir / f"{take.theme.slug}_piano.mid"
    band_path = out_dir / f"{take.theme.slug}_quintet.mid"
    piano_path.write_bytes(take.piano_only_midi_bytes())
    band_path.write_bytes(take.quartet_midi_bytes())
    bank = HornSectionSampler()
    locked = take.trade_album and seed == take.theme.seed and bank.has_acoustic_samples
    parts = []
    for name, render, events, send in (
        ("trumpet", render_jazz_trumpet, take.trumpet_timed, .22),
        ("tenor", render_tenor_sax, take.tenor_sax_timed, .20),
    ):
        notes = _horns(events)
        parts.append((name, render(notes, dur, sr=sr, seed=seed, sampler=bank), -23, send))

    bass = [BassNote(e.start_sec, e.duration_sec, e.midi, e.velocity)
            for e in sorted((*take.bass_accompany_timed, *take.bass_solo_timed), key=lambda e: e.start_sec)]
    parts.append(("bass", render_upright_bass(bass, dur, sr=sr, seed=seed), -23.5, .08))
    kit = _kit(take.drums_timed)
    parts.append(("drums", render_brushed_drums(kit, dur, sr=sr, seed=seed, bpm=take.preset.bpm,
                                                continuous_stir_level=0), -26, .14))
    piano = [PianoNote(e.start_sec, e.duration_sec, e.midi, e.velocity,
                       .36 if e.role == "tutti_button" else .20) for e in take.piano_solo_timed]
    parts.append(("piano", SalamanderGrandSampler().render(piano, dur, sr=sr), -25, .19))

    stems = []
    for name, audio, target, send in parts:
        gain = ALBUM_FADERS[name] if locked else _active_gain(audio, sr, target)
        if name == "piano":
            _ride_piano(audio, take.piano_gain_spans, sr, 60 / take.preset.bpm)
        stems.append(StereoStem(name, audio, gain, send, 9.1 if name == "piano" else 9.5))
        if write_stems:
            # Print dry, pre-room stems with the same faders and a shared safety margin.
            write_wav_stereo(out_dir / "stems" / f"{name}.wav", audio * 10 ** ((gain - 9) / 20), sr)

    mix, report = mix_quartet(stems, sr=sr, target_lufs=-17.2, ceiling_dbfs=-1.2,
                              master=ALBUM_MASTER if locked else None)
    if report is None or report.clipped_samples or not np.isfinite(mix).all():
        raise ValueError("Invalid Session 010 mix")
    wav = write_wav_stereo(out_dir / "master_studio.wav", mix, sr)
    mp3 = encode_mp3(wav, out_dir / "master_studio.mp3")
    manifest = {
        "theme": asdict(take.theme), "preset": asdict(take.preset), "form": form,
        "sections": [asdict(s) for s in take.sections],
        "bar_chords": [c.symbol for c in take.bar_chords],
        "metrics": {k: v for k, v in take.metrics.to_dict().items() if k in (
            "total_bars", "solo_note_count", "realized_rest_density", "pitch_class_entropy_bits",
            "mean_melodic_interval_st", "strong_beat_guide_or_chord_rate",
        )},
        "metric_scope": "Piano including the button. Rests use the union of gates, intervals the upper voice excluding left-hand shells.",
        "bass_feature_solo_notes": len(take.bass_solo_timed),
        "trumpet_notes": len(take.trumpet_timed), "tenor_sax_notes": len(take.tenor_sax_timed),
        "vocal_cues": [], "audio_master_studio": asdict(report),
        "acoustic_horns": bank.has_acoustic_samples,
        "piano_gain_spans_sec_db": take.piano_gain_spans,
        "gain_db": {s.name: s.gain_db for s in stems},
        "master_settings": asdict(ALBUM_MASTER) if locked else None,
        "stems": "Dry, post-fader, -9 dB" if write_stems else None,
        "piano_credit": "Salamander Grand Piano V3, Alexander Holm, CC BY 3.0 "
                        "https://creativecommons.org/licenses/by/3.0/ (transposition, damping, reverb)",
        "artifacts": {"piano_midi": piano_path.name, "quintet_midi": band_path.name,
                      "master_studio_wav": wav.name, "master_studio_mp3": mp3.name},
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest
