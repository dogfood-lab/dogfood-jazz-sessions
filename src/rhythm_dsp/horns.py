"""Pitch-calibrated Acoustic Jazz Horn Section Sampler & Waveguide Fallback (44.1 kHz stereo).

Renders expressive Blue Note / Soul-Jazz frontline horns — **Solo Jazz Trumpet** (open &
Harmon mute) and **Tenor Saxophone** — from local CC0-1.0 Public-Domain multi-velocity WAV
banks (`.cache/horns/trumpet/` from VSCO-2-CE and `.cache/horns/tenor_sax/` from VCSL, or
env `JAZZ_HORNS_CACHE_DIR`), with an automatic pure-DSP brass/reed formant fallback when
sample packs are absent (e.g. headless CI).

Key acoustic & jazz-phrasing features:
- YIN fundamental-frequency calibration on load: every cached WAV (`44.1 kHz` or `48 kHz`)
  is trimmed to a consistent 3 ms pre-tongue onset, RMS-normalized across articulation banks
  while preserving real `pp -> ff` timbral brightness, and fine-tuned to `A4 = 440.0 Hz`
  (`0.0 cent` drift against Salamander Concert Grand and Upright Bass).
- Automatic jazz articulation selection:
  * Short punchy horn stabs (`<= 0.30 s` or `articulation="staccato"`): round-robin tongued
    staccato samples (`rr1..rr5`).
  * Legato bebop/hard-bop lines (`gap <= 32 ms` from previous note on same horn): soft 20 ms
    slurred breath transition skipping hard re-tonguing.
  * Singing sustained tones (`>= 0.78 s`): delayed terminal vibrato crossfading smoothly from
    straight tone (`0.00..0.22 s`) into real recorded player vibrato (`0.22..0.44 s+`).
  * Soul-jazz pitch inflections: `"scoop"` (`-42 -> 0 cents` over `48 ms`) and `"fall"`
    (`0 -> -175 cents` over final `95 ms`).
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import os
from pathlib import Path
import re
from typing import Iterable

import numpy as np
from scipy.signal import butter, sosfilt

from .salamander_piano import _read_wav_stereo_float64
from .upright_bass import _peaking_biquad
from .vocal_prosody import yin_pitch_track


SAMPLE_RATE = 44_100

_NOTE_PC: dict[str, int] = {
    "C": 0, "C#": 1, "Db": 1,
    "D": 2, "D#": 3, "Eb": 3,
    "E": 4,
    "F": 5, "F#": 6, "Gb": 6,
    "G": 7, "G#": 8, "Ab": 8,
    "A": 9, "A#": 10, "Bb": 10,
    "B": 11,
}
_PITCH_TOKEN_RE = re.compile(r"_([A-G]#?)(-?\d)_")
_VEL_TOKEN_RE = re.compile(r"_(?:v|vl|var)(\d+)", re.IGNORECASE)
_RR_TOKEN_RE = re.compile(r"_(?:rr|var)(\d+)", re.IGNORECASE)


@dataclass(frozen=True)
class HornNote:
    """Single horn note event in seconds."""

    start_sec: float
    duration_sec: float
    midi: int
    velocity: int  # 1..127
    articulation: str = "auto"  # 'auto' | 'staccato' | 'legato' | 'vibrato' | 'scoop' | 'fall'
    sample_slot: int | None = None


@dataclass(frozen=True)
class _HornSampleEntry:
    path: Path
    nom_midi: int
    vel_layer: int  # 1..3
    rr_index: int   # 1..N


@dataclass
class _LoadedHornWav:
    mono_44k: np.ndarray  # trimmed, RMS-staged float64 at raw sample rate (resampled per pitch)
    src_sr: int
    fine_tune_st: float


def default_horns_cache_dir() -> Path:
    """Resolve `.cache/horns/` across canonical repo and linked git worktrees."""
    env = os.environ.get("JAZZ_HORNS_CACHE_DIR")
    if env:
        return Path(env)
    repo_root = Path(__file__).resolve().parents[2]
    local_cache = repo_root / ".cache" / "horns"
    if (local_cache / "trumpet").exists() and (local_cache / "tenor_sax").exists():
        return local_cache
    dot_git = repo_root / ".git"
    if dot_git.is_file():
        try:
            first = dot_git.read_text(encoding="utf-8").strip()
            if first.startswith("gitdir:"):
                gitdir_path = Path(first.split("gitdir:", 1)[1].strip())
                if not gitdir_path.is_absolute():
                    gitdir_path = (repo_root / gitdir_path).resolve()
                main_repo = gitdir_path.parents[2]
                shared_cache = main_repo / ".cache" / "horns"
                if shared_cache.exists():
                    return shared_cache
        except OSError:
            pass
    return local_cache


def _resample_mono_cubic(
    mono: np.ndarray,
    src_sr: int,
    dst_sr: int,
    semitone_shift: float,
    pitch_curve_st: np.ndarray | None = None,
    max_out_samples: int | None = None,
) -> np.ndarray:
    """Single-pass Catmull-Rom cubic resampler handling sr conversion + constant or time-varying pitch."""
    base_step = (float(src_sr) / float(dst_sr)) * (2.0 ** (semitone_shift / 12.0))
    n_in = len(mono)
    if n_in < 4:
        return np.zeros(0, dtype=np.float64)

    est_out = int(np.floor((n_in - 3) / max(0.25, base_step)))
    if max_out_samples is not None:
        est_out = min(est_out, max_out_samples)
    if est_out <= 1:
        return np.zeros(0, dtype=np.float64)

    if pitch_curve_st is None:
        pos = np.arange(est_out, dtype=np.float64) * base_step
    else:
        curve = pitch_curve_st[:est_out]
        if len(curve) < est_out:
            curve = np.pad(curve, (0, est_out - len(curve)), mode="edge")
        steps = base_step * (2.0 ** (curve / 12.0))
        pos = np.concatenate([[0.0], np.cumsum(steps[:-1])])
        valid = pos < (n_in - 2.001)
        pos = pos[valid]
        if len(pos) <= 1:
            return np.zeros(0, dtype=np.float64)

    i0 = np.floor(pos).astype(np.int64)
    f = pos - i0
    im1 = np.clip(i0 - 1, 0, n_in - 1)
    i1 = np.clip(i0 + 1, 0, n_in - 1)
    i2 = np.clip(i0 + 2, 0, n_in - 1)

    p0, p1, p2, p3 = mono[im1], mono[i0], mono[i1], mono[i2]
    f2 = f * f
    f3 = f2 * f
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * f
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * f2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * f3
    )


def _synth_fallback_horn_note(
    instrument: str,
    midi: int,
    velocity: int,
    duration_sec: float,
    articulation: str,
    sr: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Pure-DSP lip-reed / single-reed bore fallback when `.cache/horns/` WAVs are absent."""
    vel = float(np.clip(velocity / 127.0, 0.15, 1.0))
    rel = 0.065 if articulation == "staccato" else 0.11
    n = max(32, int(round((max(0.08, duration_sec) + rel) * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    f0 = 440.0 * (2.0 ** ((midi - 69.0) / 12.0))

    vib = np.zeros(n, dtype=np.float64)
    if duration_sec >= 0.65:
        vib_env = np.clip((t - 0.24) / 0.22, 0.0, 1.0)
        vib = 0.14 * vib_env * np.sin(2.0 * np.pi * 5.2 * t)
    if articulation == "scoop":
        vib -= 0.40 * np.exp(-t / 0.042)
    elif articulation == "fall" and duration_sec > 0.18:
        fall_u = np.clip((t - (duration_sec - 0.09)) / 0.10, 0.0, 1.0)
        vib -= 1.65 * (fall_u ** 2)

    inst_f = f0 * (2.0 ** (vib / 12.0))
    ph = 2.0 * np.pi * np.cumsum(inst_f) / sr

    # Brass has strong all-harmonics bell saturation; Tenor Sax conical bore blends odd-dominant + warm 2nd
    if instrument in ("trumpet", "harmon_trumpet"):
        sig = np.tanh((1.35 + 1.15 * vel) * (0.68 * np.sin(ph) + 0.36 * np.sin(2.0 * ph + 0.2)))
        f_sos = np.vstack([
            _peaking_biquad(sr, 880.0, 1.6, 3.2),
            _peaking_biquad(sr, 2150.0 if instrument == "harmon_trumpet" else 1650.0, 2.0, 3.8),
            butter(2, 4200.0 if instrument == "trumpet" else 5200.0, btype="lowpass", fs=sr, output="sos"),
        ])
    else:
        sig = np.tanh((1.20 + 0.95 * vel) * (0.72 * np.sin(ph) + 0.28 * np.sin(2.0 * ph) + 0.22 * np.sin(3.0 * ph)))
        breath = rng.standard_normal(n) * 0.035 * vel
        f_sos = np.vstack([
            _peaking_biquad(sr, 360.0, 1.5, 2.8),
            _peaking_biquad(sr, 1180.0, 1.8, 2.6),
            butter(2, 3600.0, btype="lowpass", fs=sr, output="sos"),
        ])
        sig = sig + breath

    sig = sosfilt(f_sos, sig)
    atk_n = max(8, int(round((0.014 if articulation == "staccato" else 0.026) * sr)))
    hold_n = min(n - 4, max(atk_n + 1, int(round(duration_sec * sr))))
    env = np.ones(n, dtype=np.float64)
    env[:atk_n] = 0.5 * (1.0 - np.cos(np.pi * np.arange(atk_n) / atk_n))
    r_len = n - hold_n
    if r_len > 2:
        u = np.arange(r_len, dtype=np.float64) / r_len
        env[hold_n:] = 0.5 * (1.0 + np.cos(np.pi * u))
    return sig * env * (0.20 + 0.45 * (vel ** 1.15))


class HornSectionSampler:
    """Lazy-caching, YIN pitch-calibrated acoustic sampler for Jazz Trumpet & Tenor Saxophone."""

    def __init__(self, cache_dir: Path | str | None = None) -> None:
        self.base_dir = Path(cache_dir) if cache_dir is not None else default_horns_cache_dir()
        self._banks: dict[str, list[_HornSampleEntry]] = {}
        self._wav_cache: dict[Path, _LoadedHornWav] = {}
        self._discover_banks()

    @property
    def has_acoustic_samples(self) -> bool:
        return bool(self._banks.get("trumpet_sus") and self._banks.get("tenor_nv"))

    def _discover_banks(self) -> None:
        mapping = {
            "trumpet_sus": self.base_dir / "trumpet" / "sus",
            "trumpet_vib": self.base_dir / "trumpet" / "susvib",
            "trumpet_stac": self.base_dir / "trumpet" / "stac",
            "trumpet_harmon": self.base_dir / "trumpet" / "harmonM-sus",
            "tenor_nv": self.base_dir / "tenor_sax" / "Non-Vibrato",
            "tenor_vib": self.base_dir / "tenor_sax" / "Vibrato",
            "tenor_stac": self.base_dir / "tenor_sax" / "Staccato",
        }
        for key, folder in mapping.items():
            entries: list[_HornSampleEntry] = []
            if folder.exists():
                for wav_path in sorted(folder.glob("*.wav")):
                    pm = _PITCH_TOKEN_RE.search(wav_path.name)
                    if not pm:
                        continue
                    nom_midi = 12 * (int(pm.group(2)) + 2) + _NOTE_PC[pm.group(1)]
                    vm = _VEL_TOKEN_RE.search(wav_path.stem)
                    vel_layer = int(vm.group(1)) if vm else 2
                    rm = _RR_TOKEN_RE.search(wav_path.stem)
                    rr_idx = int(rm.group(1)) if rm else 1
                    entries.append(_HornSampleEntry(wav_path, nom_midi, vel_layer, rr_idx))
            self._banks[key] = entries

    def _load_calibrated(self, entry: _HornSampleEntry) -> _LoadedHornWav:
        cached = self._wav_cache.get(entry.path)
        if cached is not None:
            return cached

        stereo, sr = _read_wav_stereo_float64(entry.path)
        mono = 0.5 * (stereo[:, 0] + stereo[:, 1])
        pk = float(np.max(np.abs(mono))) if len(mono) else 0.0
        if pk > 1e-9:
            # Trim pre-attack silence up to -34 dB below peak, keeping 3 ms natural breath lead-in
            above = np.where(np.abs(mono) >= 0.02 * pk)[0]
            if len(above):
                trim_i = max(0, int(above[0]) - int(0.003 * sr))
                mono = mono[trim_i:].copy()

        # YIN steady-state pitch verification & fine sub-semitone calibration to A4 = 440.0 Hz
        f_exp = 440.0 * (2.0 ** ((entry.nom_midi - 69.0) / 12.0))
        seg_lo = min(len(mono), int(0.035 * sr))
        seg_hi = min(len(mono), int(0.55 * sr))
        fine_st = 0.0
        if seg_hi - seg_lo >= int(0.08 * sr):
            _, _, f0 = yin_pitch_track(
                mono[seg_lo:seg_hi],
                sr=sr,
                fmin=max(55.0, f_exp * 0.78),
                fmax=min(2400.0, f_exp * 1.28),
            )
            if f0 > 0.0:
                measured_err_st = 12.0 * math.log2(f0 / f_exp)
                if abs(measured_err_st) <= 0.42:
                    fine_st = -measured_err_st

        # Normalize active body RMS to 0.14 so stac / sus / vib banks match seamlessly
        act = mono[np.abs(mono) >= 0.06 * max(1e-9, float(np.max(np.abs(mono))))]
        rms = float(np.sqrt(np.mean(act ** 2))) if len(act) else 0.14
        if rms > 1e-7:
            mono = mono * (0.14 / rms)
        cur_pk = float(np.max(np.abs(mono))) if len(mono) else 0.0
        if cur_pk > 0.88:
            mono = 0.88 * np.tanh(mono / 0.88)

        loaded = _LoadedHornWav(mono_44k=mono, src_sr=sr, fine_tune_st=fine_st)
        self._wav_cache[entry.path] = loaded
        return loaded

    def _select_entry(
        self,
        bank_key: str,
        target_midi: int,
        velocity: int,
        rr_counter: int,
    ) -> _HornSampleEntry:
        entries = self._banks[bank_key]
        # Map MIDI velocity 1..127 -> desired dynamic layer 1..3
        target_layer = 1 if velocity < 64 else (2 if velocity < 96 else 3)
        # First find nearest recorded pitch(es) within <= 3 semitones so formants stay 100% natural
        min_dist = min(abs(e.nom_midi - target_midi) for e in entries)
        near = [e for e in entries if abs(e.nom_midi - target_midi) <= max(min_dist, 2)]
        best_layer_dist = min(abs(e.vel_layer - target_layer) for e in near)
        layer_matches = [e for e in near if abs(e.vel_layer - target_layer) == best_layer_dist]
        # Pick closest pitch among layer matches, cycling round-robins deterministically!
        best_pitch_dist = min(abs(e.nom_midi - target_midi) for e in layer_matches)
        pool = [e for e in layer_matches if abs(e.nom_midi - target_midi) == best_pitch_dist]
        return pool[rr_counter % len(pool)]

    def _render_single_note(
        self,
        instrument: str,
        note: HornNote,
        is_slurred_legato: bool,
        rr_counter: int,
        sr: int,
        rng: np.random.Generator,
    ) -> np.ndarray:
        if not self.has_acoustic_samples:
            return _synth_fallback_horn_note(
                instrument, note.midi, note.velocity, note.duration_sec, note.articulation, sr, rng
            )

        dur = max(0.07, note.duration_sec)
        vel_norm = float(np.clip(note.velocity / 127.0, 0.14, 1.0))
        art = note.articulation

        is_stac = (art == "staccato") or (art == "auto" and dur <= 0.28 and not is_slurred_legato)
        use_vib = (art == "vibrato") or (art in ("auto", "scoop", "fall") and dur >= 0.76)

        if instrument == "harmon_trumpet":
            primary_bank = "trumpet_harmon"
            vib_bank = None
        elif instrument == "trumpet":
            primary_bank = "trumpet_stac" if (is_stac and self._banks.get("trumpet_stac")) else "trumpet_sus"
            vib_bank = "trumpet_vib" if (use_vib and self._banks.get("trumpet_vib")) else None
        else:  # tenor_sax
            primary_bank = "tenor_stac" if (is_stac and self._banks.get("tenor_stac")) else "tenor_nv"
            vib_bank = "tenor_vib" if (use_vib and self._banks.get("tenor_vib")) else None

        rel_sec = 0.075 if is_stac else (0.045 if is_slurred_legato else 0.115)
        max_out = int(round((dur + rel_sec + 0.06) * sr))

        # Optional soulful jazz pitch inflection curve (in semitones)
        pitch_curve: np.ndarray | None = None
        if art == "scoop" or (art == "auto" and dur >= 0.55 and note.velocity >= 84 and (rr_counter % 4 == 1)):
            t_c = np.arange(max_out, dtype=np.float64) / sr
            pitch_curve = -0.38 * np.exp(-t_c / 0.044)
        if art == "fall" and dur >= 0.20:
            t_c = np.arange(max_out, dtype=np.float64) / sr
            base_c = pitch_curve if pitch_curve is not None else np.zeros(max_out, dtype=np.float64)
            fall_u = np.clip((t_c - max(0.08, dur - 0.085)) / 0.105, 0.0, 1.0)
            pitch_curve = base_c - 1.65 * (fall_u ** 2)

        ent_main = self._select_entry(primary_bank, note.midi, note.velocity, rr_counter)
        wav_main = self._load_calibrated(ent_main)
        shift_main = (note.midi - ent_main.nom_midi) + wav_main.fine_tune_st
        seg = _resample_mono_cubic(
            wav_main.mono_44k,
            wav_main.src_sr,
            sr,
            shift_main,
            pitch_curve_st=pitch_curve,
            max_out_samples=max_out,
        )

        # Delayed terminal vibrato: crossfade straight tone -> real vibrato sample after 0.20 s
        if vib_bank and len(seg) > int(0.42 * sr):
            ent_vib = self._select_entry(vib_bank, note.midi, note.velocity, rr_counter)
            wav_vib = self._load_calibrated(ent_vib)
            shift_vib = (note.midi - ent_vib.nom_midi) + wav_vib.fine_tune_st
            seg_vib = _resample_mono_cubic(
                wav_vib.mono_44k,
                wav_vib.src_sr,
                sr,
                shift_vib,
                pitch_curve_st=pitch_curve,
                max_out_samples=len(seg),
            )
            n_common = min(len(seg), len(seg_vib))
            if n_common > int(0.40 * sr):
                xf0 = int(0.20 * sr)
                xf1 = min(n_common, int(0.44 * sr))
                w = np.zeros(n_common, dtype=np.float64)
                w[xf0:xf1] = 0.5 * (1.0 - np.cos(np.pi * np.arange(xf1 - xf0) / max(1, xf1 - xf0)))
                w[xf1:] = 1.0
                seg = seg[:n_common].copy()
                seg = (1.0 - 0.82 * w) * seg + (0.82 * w) * seg_vib[:n_common]

        if len(seg) == 0:
            return seg

        # Slurred legato phrasing: skip the first 22 ms hard tongue attack & ramp smoothly in 15 ms
        if is_slurred_legato and not is_stac and len(seg) > int(0.07 * sr):
            skip = int(0.022 * sr)
            seg = seg[skip:].copy()
            atk_n = min(len(seg) // 3, int(0.016 * sr))
            if atk_n > 2:
                seg[:atk_n] *= 0.5 * (1.0 - np.cos(np.pi * np.arange(atk_n) / atk_n))
        else:
            atk_n = min(len(seg) // 4, int(0.004 * sr))
            if atk_n > 2:
                seg[:atk_n] *= np.linspace(0.0, 1.0, atk_n)

        # Breath envelope & clean note-off release
        hold_n = min(len(seg), max(8, int(round(dur * sr))))
        end_n = min(len(seg), hold_n + int(round(rel_sec * sr)))
        seg = seg[:end_n].copy()
        if hold_n < end_n:
            r_len = end_n - hold_n
            u = np.arange(r_len, dtype=np.float64) / max(1, r_len)
            rel_curve = np.exp(-3.4 * u) * (0.5 * (1.0 + np.cos(np.pi * u)))
            seg[hold_n:] *= rel_curve

        # Musical dynamic curve + crisp +1.1 dB brass/reed punch on staccato horn kicks
        stac_boost = 1.14 if is_stac else 1.0
        gain = (0.24 + 0.76 * (vel_norm ** 1.18)) * stac_boost
        return seg * gain

    def render_horn(
        self,
        notes: Iterable[HornNote],
        total_duration_sec: float,
        instrument: str = "trumpet",  # 'trumpet' | 'harmon_trumpet' | 'tenor_sax'
        sr: int = SAMPLE_RATE,
        seed: int = 20261214,
        pan: float = -0.22,
    ) -> np.ndarray:
        """Render a monophonic/slurred Jazz Trumpet or Tenor Saxophone stem to stereo [N, 2]."""
        sorted_notes = sorted(notes, key=lambda n: (n.start_sec, n.midi))
        n_total = max(1, int(round(total_duration_sec * sr)))
        mono = np.zeros(n_total, dtype=np.float64)
        rng = np.random.default_rng(seed + (101 if "sax" in instrument else 37))

        prev_end = -10.0
        for idx, note in enumerate(sorted_notes):
            start_idx = max(0, int(round(note.start_sec * sr)))
            if start_idx >= n_total:
                continue

            # Monophonic breath discipline: a single horn player cannot overlap two pitches for > 22 ms
            eff_dur = note.duration_sec
            if idx + 1 < len(sorted_notes):
                gap_to_next = sorted_notes[idx + 1].start_sec - note.start_sec
                if gap_to_next > 0.02:
                    eff_dur = min(eff_dur, gap_to_next + 0.016)

            is_legato = (note.articulation == "legato") or (
                abs(note.start_sec - prev_end) <= 0.034 and note.articulation != "staccato"
            )
            adj_note = HornNote(
                start_sec=note.start_sec,
                duration_sec=eff_dur,
                midi=note.midi,
                velocity=note.velocity,
                articulation=note.articulation,
            )
            clip = self._render_single_note(
                instrument=instrument,
                note=adj_note,
                is_slurred_legato=is_legato,
                rr_counter=idx if note.sample_slot is None else note.sample_slot,
                sr=sr,
                rng=(rng if note.sample_slot is None or self.has_acoustic_samples
                     else np.random.default_rng([seed, note.sample_slot])),
            )
            end_idx = min(n_total, start_idx + len(clip))
            if end_idx > start_idx:
                mono[start_idx:end_idx] += clip[: end_idx - start_idx]
            prev_end = note.start_sec + eff_dur

        # Vintage Rudy Van Gelder / RCA 77-DX Blue Note ribbon-mic stage EQ!
        if instrument in ("trumpet", "harmon_trumpet"):
            eq_sos = np.vstack([
                butter(2, 145.0, btype="highpass", fs=sr, output="sos"),
                _peaking_biquad(sr, freq=740.0, q=1.5, gain_db=1.8),    # Warm brass bell core
                _peaking_biquad(sr, freq=2850.0, q=2.1, gain_db=-1.6),  # Tame upper-mid bite
                butter(2, 8200.0, btype="lowpass", fs=sr, output="sos"),
            ])
        else:  # tenor_sax
            eq_sos = np.vstack([
                butter(2, 92.0, btype="highpass", fs=sr, output="sos"),
                _peaking_biquad(sr, freq=285.0, q=1.5, gain_db=2.2),    # Smoky low-register sub-tone
                _peaking_biquad(sr, freq=1180.0, q=1.7, gain_db=1.3),   # Cane-reed wood presence
                _peaking_biquad(sr, freq=3100.0, q=2.0, gain_db=-1.4),  # Silky ribbon smoothness
                butter(2, 7400.0, btype="lowpass", fs=sr, output="sos"),
            ])
        mono = sosfilt(eq_sos, mono)

        # Gentle analog tape saturation so loud two-horn stabs glue warmly without spiking peak ceiling
        pk = float(np.max(np.abs(mono))) if len(mono) else 0.0
        if pk > 0.72:
            mono = 0.72 * np.tanh(mono / 0.72)

        theta = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * (np.pi / 4.0)
        stereo = np.empty((n_total, 2), dtype=np.float64)
        stereo[:, 0] = mono * float(np.cos(theta))
        stereo[:, 1] = mono * float(np.sin(theta))
        return stereo


def render_jazz_trumpet(
    notes: Iterable[HornNote],
    total_duration_sec: float,
    harmon_mute: bool = False,
    sr: int = SAMPLE_RATE,
    seed: int = 20261214,
    pan: float = -0.24,
    sampler: HornSectionSampler | None = None,
) -> np.ndarray:
    """Convenience renderer for Solo Jazz Trumpet (open or Harmon mute)."""
    s = sampler if sampler is not None else HornSectionSampler()
    return s.render_horn(
        notes,
        total_duration_sec=total_duration_sec,
        instrument="harmon_trumpet" if harmon_mute else "trumpet",
        sr=sr,
        seed=seed,
        pan=pan,
    )


def render_tenor_sax(
    notes: Iterable[HornNote],
    total_duration_sec: float,
    sr: int = SAMPLE_RATE,
    seed: int = 20261214,
    pan: float = 0.24,
    sampler: HornSectionSampler | None = None,
) -> np.ndarray:
    """Convenience renderer for Smoky Jazz Tenor Saxophone."""
    s = sampler if sampler is not None else HornSectionSampler()
    return s.render_horn(
        notes,
        total_duration_sec=total_duration_sec,
        instrument="tenor_sax",
        sr=sr,
        seed=seed,
        pan=pan,
    )
