"""Acoustic jazz rhythm-section DSP, Salamander Grand sampler, and club mixer."""

from __future__ import annotations

from importlib import import_module
from typing import Any

from .characters import (
    CharacterVoiceRecipe,
    default_roster_path,
    load_character_roster,
    resolve_character_voice,
)

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    "DrumHit": (".brushed_drums", "DrumHit"),
    "GM_BRUSH_SWISH": (".brushed_drums", "GM_BRUSH_SWISH"),
    "GM_BRUSH_TAP": (".brushed_drums", "GM_BRUSH_TAP"),
    "GM_HIHAT_PEDAL": (".brushed_drums", "GM_HIHAT_PEDAL"),
    "GM_KICK": (".brushed_drums", "GM_KICK"),
    "GM_RIDE_BELL": (".brushed_drums", "GM_RIDE_BELL"),
    "GM_RIDE_PING": (".brushed_drums", "GM_RIDE_PING"),
    "GM_SIDE_STICK": (".brushed_drums", "GM_SIDE_STICK"),
    "GM_SNARE_STICK": (".brushed_drums", "GM_SNARE_STICK"),
    "render_brushed_drums": (".brushed_drums", "render_brushed_drums"),
    "apply_leslie_122_chorale": (".hammond_b3", "apply_leslie_122_chorale"),
    "render_hammond_b3": (".hammond_b3", "render_hammond_b3"),
    "HornNote": (".horns", "HornNote"),
    "HornSectionSampler": (".horns", "HornSectionSampler"),
    "default_horns_cache_dir": (".horns", "default_horns_cache_dir"),
    "render_jazz_trumpet": (".horns", "render_jazz_trumpet"),
    "render_tenor_sax": (".horns", "render_tenor_sax"),
    "AudioReport": (".mixer", "AudioReport"),
    "StereoStem": (".mixer", "StereoStem"),
    "analyze_stereo": (".mixer", "analyze_stereo"),
    "apply_vocal_midrange_duck": (".mixer", "apply_vocal_midrange_duck"),
    "mix_quartet": (".mixer", "mix_quartet"),
    "write_wav_stereo": (".mixer", "write_wav_stereo"),
    "GuitarNote": (".nylon_guitar", "GuitarNote"),
    "render_nylon_guitar": (".nylon_guitar", "render_nylon_guitar"),
    "PianoNote": (".salamander_piano", "PianoNote"),
    "SalamanderGrandSampler": (".salamander_piano", "SalamanderGrandSampler"),
    "render_warm_pad": (".salamander_piano", "render_warm_pad"),
    "BassNote": (".upright_bass", "BassNote"),
    "render_upright_bass": (".upright_bass", "render_upright_bass"),
    "WHITEBOX_SEMBRIDGE_V4_1_SPEC": (".vocal_prosody", "WHITEBOX_SEMBRIDGE_V4_1_SPEC"),
    "JazzVocalSynthesizer": (".vocal_prosody", "JazzVocalSynthesizer"),
    "VocalCueReceipt": (".vocal_prosody", "VocalCueReceipt"),
    "VocalCueSpec": (".vocal_prosody", "VocalCueSpec"),
    "WhiteBoxSvsSpec": (".vocal_prosody", "WhiteBoxSvsSpec"),
    "apply_zero_phase_envelope_coupled_tilt": (".vocal_prosody", "apply_zero_phase_envelope_coupled_tilt"),
    "verify_whitebox_svs_boundary_hygiene": (".vocal_prosody", "verify_whitebox_svs_boundary_hygiene"),
}


def __getattr__(name: str) -> Any:
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attr_name = target
    value = getattr(import_module(module_name, __name__), attr_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(__all__)


__all__ = [
    "AudioReport",
    "BassNote",
    "CharacterVoiceRecipe",
    "DrumHit",
    "GM_BRUSH_SWISH",
    "GM_BRUSH_TAP",
    "GM_HIHAT_PEDAL",
    "GM_KICK",
    "GM_RIDE_BELL",
    "GM_RIDE_PING",
    "GM_SIDE_STICK",
    "GM_SNARE_STICK",
    "GuitarNote",
    "HornNote",
    "HornSectionSampler",
    "JazzVocalSynthesizer",
    "PianoNote",
    "SalamanderGrandSampler",
    "StereoStem",
    "VocalCueReceipt",
    "VocalCueSpec",
    "WHITEBOX_SEMBRIDGE_V4_1_SPEC",
    "WhiteBoxSvsSpec",
    "analyze_stereo",
    "apply_leslie_122_chorale",
    "apply_vocal_midrange_duck",
    "apply_zero_phase_envelope_coupled_tilt",
    "default_horns_cache_dir",
    "default_roster_path",
    "load_character_roster",
    "mix_quartet",
    "render_brushed_drums",
    "render_hammond_b3",
    "render_jazz_trumpet",
    "render_nylon_guitar",
    "render_tenor_sax",
    "render_upright_bass",
    "render_warm_pad",
    "resolve_character_voice",
    "verify_whitebox_svs_boundary_hygiene",
    "write_wav_stereo",
]
