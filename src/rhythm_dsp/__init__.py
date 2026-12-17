"""Acoustic jazz rhythm-section DSP, Salamander Grand sampler, and club mixer."""

from .brushed_drums import (
    DrumHit,
    GM_BRUSH_SWISH,
    GM_BRUSH_TAP,
    GM_HIHAT_PEDAL,
    GM_KICK,
    GM_RIDE_BELL,
    GM_RIDE_PING,
    GM_SIDE_STICK,
    GM_SNARE_STICK,
    render_brushed_drums,
)
from .characters import (
    CharacterVoiceRecipe,
    default_roster_path,
    load_character_roster,
    resolve_character_voice,
)
from .hammond_b3 import apply_leslie_122_chorale, render_hammond_b3
from .horns import (
    HornNote,
    HornSectionSampler,
    default_horns_cache_dir,
    render_jazz_trumpet,
    render_tenor_sax,
)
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
from .vocal_prosody import (
    WHITEBOX_SEMBRIDGE_V4_1_SPEC,
    JazzVocalSynthesizer,
    VocalCueReceipt,
    VocalCueSpec,
    WhiteBoxSvsSpec,
    apply_zero_phase_envelope_coupled_tilt,
    verify_whitebox_svs_boundary_hygiene,
)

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
