"""Persistent Jazz Ensemble & Guest Vocalist Character Roster loader.

Loads saved voice recipes from `roster/characters.json` so every voice in a session
belongs to a named musician or billed guest vocalist with an explicit role, stage chair,
and microphone perspective (`off_mic_bandstand` vs. `in_the_mic_lead_vocalist`), while
keeping full jazz flexibility to override or improvise per track.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class CharacterVoiceRecipe:
    """Complete saved Kokoro/Piper blend, musical prosody, and 3D stage mic recipe."""

    id: str
    name: str
    role: str
    chair: str
    mic_mode: str  # "off_mic_bandstand" | "in_the_mic_lead_vocalist"
    legacy_archetypes: tuple[str, ...]
    voices: tuple[tuple[str, float], ...]
    piper_fallback_voice: str
    speed: float
    layback_mult: float
    eta: float
    max_shift_st: float
    strict_root_fifth: bool
    min_gap_ms: float
    mic_distance_cm: float
    hpf_hz: float
    lpf_hz: float
    target_lufs: float
    pan_deg: float
    predelay_ms: float
    direct_gain_db: float
    reverb_send: float
    duck_comp_db: float
    personality: str
    signature_lines: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_musical_voice_directive(self, bpm: float, chord_symbol: str, swing_scale: float = 0.75) -> dict[str, Any]:
        """Export a `@mcptoolshop/voice-soundboard-core@1.3.0` MusicalVoiceDirective v1 payload."""
        valid_core_archetypes = {"midnight_aside", "bandstand_affirm", "bandstand_breath", "beat_poet"}
        archetype = self.legacy_archetypes[0] if self.legacy_archetypes else ""
        if archetype not in valid_core_archetypes:
            archetype = "beat_poet" if self.mic_mode == "in_the_mic_lead_vocalist" else "midnight_aside"
        return {
            "schemaVersion": "musical-voice-directive/v1",
            "characterId": self.id,
            "characterName": self.name,
            "role": self.role,
            "micMode": self.mic_mode,
            "archetype": archetype,
            "kokoroBlend": [{"voice": v, "weight": w} for v, w in self.voices],
            "piperVoice": self.piper_fallback_voice,
            "bpm": bpm,
            "swingScale": swing_scale,
            "laybackMult": self.layback_mult,
            "harmonicCenter": {
                "chord": chord_symbol,
                "dampingEta": self.eta,
                "maxShiftSemitones": self.max_shift_st,
                "strictRootFifth": self.strict_root_fifth,
            },
            "stageAcoustics": {
                "micDistanceCm": self.mic_distance_cm,
                "hpfHz": self.hpf_hz,
                "lpfHz": self.lpf_hz,
                "targetLufs": self.target_lufs,
                "panDeg": self.pan_deg,
                "predelayMs": self.predelay_ms,
                "directGainDb": self.direct_gain_db,
                "reverbSend": self.reverb_send,
                "duckCompDb": self.duck_comp_db,
            },
        }


def packaged_roster_path() -> Path:
    return Path(__file__).resolve().parent / "data" / "characters.json"


def default_roster_path() -> Path:
    checkout_path = Path(__file__).resolve().parents[2] / "roster" / "characters.json"
    if checkout_path.is_file():
        return checkout_path
    return packaged_roster_path()


def load_character_roster(path: Path | None = None) -> tuple[dict[str, CharacterVoiceRecipe], dict[str, CharacterVoiceRecipe], str]:
    """Return `(by_character_id, by_alias_or_id, jazz_ethos)` from `roster/characters.json`."""
    roster_file = path or default_roster_path()
    raw = json.loads(roster_file.read_text(encoding="utf-8"))
    ethos = str(raw.get("jazz_ethos", ""))
    by_id: dict[str, CharacterVoiceRecipe] = {}
    by_lookup: dict[str, CharacterVoiceRecipe] = {}

    for entry in raw.get("characters", []):
        pros = entry["prosody"]
        ac = entry["acoustics"]
        rec = CharacterVoiceRecipe(
            id=str(entry["id"]),
            name=str(entry["name"]),
            role=str(entry["role"]),
            chair=str(entry["chair"]),
            mic_mode=str(entry["mic_mode"]),
            legacy_archetypes=tuple(str(a) for a in entry.get("legacy_archetypes", [])),
            voices=tuple((str(b["voice"]), float(b["weight"])) for b in entry["kokoro_blend"]),
            piper_fallback_voice=str(entry["piper_fallback_voice"]),
            speed=float(pros["speed"]),
            layback_mult=float(pros["layback_mult"]),
            eta=float(pros["eta"]),
            max_shift_st=float(pros["max_shift_st"]),
            strict_root_fifth=bool(pros.get("strict_root_fifth", False)),
            min_gap_ms=float(pros["min_gap_ms"]),
            mic_distance_cm=float(ac["mic_distance_cm"]),
            hpf_hz=float(ac["hpf_hz"]),
            lpf_hz=float(ac["lpf_hz"]),
            target_lufs=float(ac["target_lufs"]),
            pan_deg=float(ac["pan_deg"]),
            predelay_ms=float(ac["predelay_ms"]),
            direct_gain_db=float(ac["direct_gain_db"]),
            reverb_send=float(ac["reverb_send"]),
            duck_comp_db=float(ac["duck_comp_db"]),
            personality=str(entry.get("personality", "")),
            signature_lines=tuple(str(s) for s in entry.get("signature_lines", [])),
        )
        by_id[rec.id] = rec
        by_lookup[rec.id] = rec
        by_lookup[rec.name.lower()] = rec
        for alias in rec.legacy_archetypes:
            by_lookup[alias] = rec

    return by_id, by_lookup, ethos


def resolve_character_voice(key: str, path: Path | None = None) -> CharacterVoiceRecipe:
    """Resolve a character by `id` (e.g. `'carbon-keys'`), lowercase name, or legacy archetype."""
    _, lookup, _ = load_character_roster(path)
    if key in lookup:
        return lookup[key]
    lower = key.lower()
    if lower in lookup:
        return lookup[lower]
    raise KeyError(f"Unknown jazz vocal character or archetype '{key}'. Available IDs: {sorted({c.id for c in lookup.values()})}")
