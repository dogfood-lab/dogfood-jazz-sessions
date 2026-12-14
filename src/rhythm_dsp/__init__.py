"""Acoustic jazz rhythm-section DSP, Salamander Grand sampler, and club mixer."""

from .brushed_drums import (
    DrumHit,
    GM_BRUSH_SWISH,
    GM_BRUSH_TAP,
    GM_HIHAT_PEDAL,
    GM_KICK,
    GM_RIDE_BELL,
    GM_RIDE_PING,
    render_brushed_drums,
)
from .characters import (
    CharacterVoiceRecipe,
    default_roster_path,
    load_character_roster,
    resolve_character_voice,
)
from .hammond_b3 import apply_leslie_122_chorale, render_hammond_b3
from .mixer import (
    AudioReport,
    StereoStem,
    analyze_stereo,
    apply_vocal_midrange_duck,
    mix_quartet,
    write_wav_stereo,
)
from .nylon_guitar import GuitarNote, render_nylon_guitar
from .salamander_piano import PianoNote, SalamanderGrandSampler, render_warm_pad
from .upright_bass import BassNote, render_upright_bass
from .vocal_prosody import JazzVocalSynthesizer, VocalCueReceipt, VocalCueSpec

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
    "GuitarNote",
    "JazzVocalSynthesizer",
    "PianoNote",
    "SalamanderGrandSampler",
    "StereoStem",
    "VocalCueReceipt",
    "VocalCueSpec",
    "analyze_stereo",
    "apply_leslie_122_chorale",
    "apply_vocal_midrange_duck",
    "default_roster_path",
    "load_character_roster",
    "mix_quartet",
    "render_brushed_drums",
    "render_hammond_b3",
    "render_nylon_guitar",
    "render_upright_bass",
    "render_warm_pad",
    "resolve_character_voice",
    "write_wav_stereo",
]
