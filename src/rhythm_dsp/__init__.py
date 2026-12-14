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
from .mixer import (
    AudioReport,
    StereoStem,
    analyze_stereo,
    apply_vocal_midrange_duck,
    mix_quartet,
    write_wav_stereo,
)
from .salamander_piano import PianoNote, SalamanderGrandSampler, render_warm_pad
from .upright_bass import BassNote, render_upright_bass
from .vocal_prosody import JazzVocalSynthesizer, VocalCueReceipt, VocalCueSpec

__all__ = [
    "AudioReport",
    "BassNote",
    "DrumHit",
    "GM_BRUSH_SWISH",
    "GM_BRUSH_TAP",
    "GM_HIHAT_PEDAL",
    "GM_KICK",
    "GM_RIDE_BELL",
    "GM_RIDE_PING",
    "PianoNote",
    "SalamanderGrandSampler",
    "StereoStem",
    "analyze_stereo",
    "mix_quartet",
    "render_brushed_drums",
    "render_upright_bass",
    "render_warm_pad",
    "write_wav_stereo",
]
