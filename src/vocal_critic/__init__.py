"""vocal-critic: 5-Pillar Eyes + Ears Music Craft Critic for open-source vocal synthesis."""

from .critic import CriticReport, audit_vocal_performance, score_five_pillars
from .ear_critic import run_clap_artifact_guard, run_ollama_vision_eye, run_qwen25_omni_ear
from .physics import (
    compute_backing_consonance_and_mode,
    compute_flow_and_timbre_tells,
    compute_uncorrected_pitch_truth,
    extract_f0_10ms,
    extract_f0_yin_10ms,
    read_wav_mono,
)
from .preflight import (
    PreflightIssue,
    PreflightReport,
    SINGER_SWEET_SPOTS,
    audit_score_preflight,
    detect_key_mode_from_text,
    parse_chord_pitch_classes,
)
from .visual_sheet import render_visual_sheet_png, render_visual_sheet_svg

__all__ = [
    "CriticReport",
    "PreflightIssue",
    "PreflightReport",
    "SINGER_SWEET_SPOTS",
    "audit_score_preflight",
    "audit_vocal_performance",
    "compute_backing_consonance_and_mode",
    "compute_flow_and_timbre_tells",
    "compute_uncorrected_pitch_truth",
    "detect_key_mode_from_text",
    "parse_chord_pitch_classes",
    "extract_f0_10ms",
    "extract_f0_yin_10ms",
    "read_wav_mono",
    "render_visual_sheet_png",
    "render_visual_sheet_svg",
    "run_clap_artifact_guard",
    "run_ollama_vision_eye",
    "run_qwen25_omni_ear",
    "score_five_pillars",
]
