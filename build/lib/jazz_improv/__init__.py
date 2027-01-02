"""Zero-dependency 5-layer mathematical jazz improvisation engine."""

from .arrangement import (
    COMPOSER_CREDIT,
    THEMED_SESSIONS,
    FullArrangementTake,
    SectionMarker,
    SongThemeSpec,
    compose_full_arrangement,
)
from .carols import CAROL_BUILDERS, build_carol_head_events
from .engine import JazzTake, improvise_jazz
from .trade import compose_trade_session
from .quintet_horns import (
    build_amber_head,
    build_quintet_shout_chorus,
    build_trumpet_background_pads,
    build_wake_up_head,
    harmonize_tenor_frontline,
)
from .factor_oracle import FactorOracle
from .harmony_viterbi import (
    CHORD_SCALE_TABLE,
    ChordSymbol,
    is_playable_guitar_voicing,
    l1_voice_leading,
    parse_chord,
    solve_viterbi_voicings,
)
from .melody_ir import scale_aware_enclosure, schellenberg_reversal, tessitura_boundary_penalty
from .metrics import ImprovMetrics
from .microtiming import (
    effective_grid_bur,
    kth_grid_swing_ratio,
    kth_offbeat_shift_ms,
    kth_soloist_downbeat_delay_ms,
)
from .presets import PRESETS, JazzPreset
from .prng import Mulberry32
from .rhythm_euclid import bjorklund, inter_onset_intervals
from .smf1 import MidiNote, MidiTrack, encode_smf1_midi, validate_smf1_bytes, write_smf1_midi

__all__ = [
    "CAROL_BUILDERS",
    "CHORD_SCALE_TABLE",
    "COMPOSER_CREDIT",
    "ChordSymbol",
    "FactorOracle",
    "FullArrangementTake",
    "ImprovMetrics",
    "JazzPreset",
    "JazzTake",
    "MidiNote",
    "MidiTrack",
    "Mulberry32",
    "PRESETS",
    "SectionMarker",
    "SongThemeSpec",
    "THEMED_SESSIONS",
    "bjorklund",
    "build_amber_head",
    "build_carol_head_events",
    "build_quintet_shout_chorus",
    "build_trumpet_background_pads",
    "build_wake_up_head",
    "compose_full_arrangement",
    "compose_trade_session",
    "effective_grid_bur",
    "encode_smf1_midi",
    "harmonize_tenor_frontline",
    "improvise_jazz",
    "inter_onset_intervals",
    "is_playable_guitar_voicing",
    "kth_grid_swing_ratio",
    "kth_offbeat_shift_ms",
    "kth_soloist_downbeat_delay_ms",
    "l1_voice_leading",
    "parse_chord",
    "scale_aware_enclosure",
    "schellenberg_reversal",
    "solve_viterbi_voicings",
    "tessitura_boundary_penalty",
    "validate_smf1_bytes",
    "write_smf1_midi",
]
