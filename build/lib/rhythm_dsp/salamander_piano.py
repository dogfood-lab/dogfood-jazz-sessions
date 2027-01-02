"""16-velocity-layer Yamaha C5 Salamander Concert Grand SFZ sampler (44.1 kHz stereo).

Reads the local CC-BY 3.0 Salamander Grand Piano V3 sample set (44.1 kHz 16-bit
stereo WAVs, 16 velocity layers per minor 3rd + per-key damper release samples)
from `.cache/salamander/SalamanderGrandPianoV3_44.1khz16bit/` or an explicit path
(env `SALAMANDER_SFZ_DIR`).

Also provides an optional whisper-soft warm analog pad layer (`render_warm_pad`)
for A/B auditioning a `piano+synth` late-night ballad blend.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
from typing import Iterable
import wave

import numpy as np
from scipy.signal import butter, sosfilt


SAMPLE_RATE = 44_100


@dataclass(frozen=True)
class PianoNote:
    """Single piano note event in seconds."""

    start_sec: float
    duration_sec: float
    midi: int
    velocity: int  # 1..127
    sustain_tail_sec: float = 0.45


@dataclass(frozen=True)
class _SfzRegion:
    sample_path: Path
    lokey: int
    hikey: int
    lovel: int
    hivel: int
    pitch_keycenter: int


def default_salamander_dir() -> Path:
    """Resolve the local Salamander Grand V3 directory (including from linked git worktrees)."""
    env = os.environ.get("SALAMANDER_SFZ_DIR")
    if env:
        return Path(env)
    repo_root = Path(__file__).resolve().parents[2]
    local_cache = repo_root / ".cache" / "salamander" / "SalamanderGrandPianoV3_44.1khz16bit"
    if local_cache.exists():
        return local_cache
    # Linked git worktree fallback: check the main repository's .cache/salamander/
    dot_git = repo_root / ".git"
    if dot_git.is_file():
        try:
            first = dot_git.read_text(encoding="utf-8").strip()
            if first.startswith("gitdir:"):
                gitdir_path = Path(first.split("gitdir:", 1)[1].strip())
                if not gitdir_path.is_absolute():
                    gitdir_path = (repo_root / gitdir_path).resolve()
                # gitdir points to <main-repo>/.git/worktrees/<name>
                main_repo = gitdir_path.parents[2]
                shared_cache = main_repo / ".cache" / "salamander" / "SalamanderGrandPianoV3_44.1khz16bit"
                if shared_cache.exists():
                    return shared_cache
        except OSError:
            pass
    return local_cache


def _read_wav_stereo_float64(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    if sw == 2:
        data = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    elif sw == 3:
        # 24-bit packed signed little-endian
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        ints = (
            b[:, 0].astype(np.int32)
            | (b[:, 1].astype(np.int32) << 8)
            | (b[:, 2].astype(np.int32) << 16)
        )
        ints = np.where(ints >= 0x800000, ints - 0x1000000, ints)
        data = ints.astype(np.float64) / 8388608.0
    else:
        raise ValueError(f"Unsupported WAV sample width {sw} in {path}")

    if ch == 2:
        return data.reshape(-1, 2), sr
    return np.column_stack([data, data]), sr


def _resampled_length(n_in: int, semitone_shift: float) -> int:
    """Return full output frame count for Catmull-Rom pitch resampling."""
    if abs(semitone_shift) < 1e-6:
        return n_in
    ratio = 2.0 ** (semitone_shift / 12.0)
    return max(1, int(np.floor((n_in - 2) / ratio)))


def _resample_pitch(
    audio: np.ndarray,
    semitone_shift: float,
    max_out: int | None = None,
) -> np.ndarray:
    """High-precision pitch shift via Catmull-Rom cubic interpolation (±1 semitone max)."""
    if abs(semitone_shift) < 1e-6:
        return audio if max_out is None else audio[: max(0, max_out)]
    ratio = 2.0 ** (semitone_shift / 12.0)
    n_in = audio.shape[0]
    full_n_out = max(1, int(np.floor((n_in - 2) / ratio)))
    n_out = full_n_out if max_out is None else min(full_n_out, max_out)
    if n_out <= 0:
        return audio[:0].copy()

    src_len = min(n_in, int(np.ceil(n_out * ratio)) + 4)
    src = audio[:src_len]
    pos = np.arange(n_out, dtype=np.float64) * ratio
    i0 = np.floor(pos).astype(np.int64)
    f = (pos - i0)[:, None]

    # Clamped 4-point Catmull-Rom stencil (crisp transient & zero aliasing at ±1 st)
    max_idx = src_len - 1
    im1 = np.clip(i0 - 1, 0, max_idx)
    i1 = np.clip(i0 + 1, 0, max_idx)
    i2 = np.clip(i0 + 2, 0, max_idx)

    p0, p1, p2, p3 = src[im1], src[i0], src[i1], src[i2]
    f2 = f * f
    f3 = f2 * f
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * f
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * f2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * f3
    )


class SalamanderGrandSampler:
    """Lazy-caching SFZ sampler for the 16-velocity-layer Salamander Concert Grand."""

    def __init__(self, sfz_dir: Path | str | None = None) -> None:
        self.base_dir = Path(sfz_dir) if sfz_dir is not None else default_salamander_dir()
        self.sfz_path = self.base_dir / "SalamanderGrandPianoV3.sfz"
        if not self.sfz_path.exists():
            raise FileNotFoundError(
                f"Salamander SFZ not found at {self.sfz_path}. "
                "Unpack SalamanderGrandPianoV3_44.1khz16bit into .cache/salamander/ "
                "or set SALAMANDER_SFZ_DIR."
            )
        self.note_regions: list[_SfzRegion] = []
        self.release_map: dict[int, Path] = {}
        self._wav_cache: dict[Path, np.ndarray] = {}
        self._pitched_cache: dict[tuple[Path, int], np.ndarray] = {}
        self._region_table: list[list[_SfzRegion | None]] = []
        self._parse_sfz()
        self._build_region_table()

    def _parse_sfz(self) -> None:
        section = "notes"
        kv_re = re.compile(r"(\w+)=([^\s]+)")
        for raw_line in self.sfz_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("//"):
                continue
            if line.startswith("<group>"):
                if "trigger=release" in line:
                    section = "release"
                elif "on_locc64" in line:
                    section = "pedal"
                elif "hikey=" in line or "volume=" in line:
                    # Harmonics section uses separate groups with volume=-42 etc.
                    section = "other"
                else:
                    section = "notes"
                continue
            if not line.startswith("<region>"):
                continue

            kv = dict(kv_re.findall(line))
            if "sample" not in kv:
                continue
            rel_sample = kv["sample"].replace("\\", "/")
            sample_path = self.base_dir / rel_sample

            if section == "notes" and "lovel" in kv and "hivel" in kv and "pitch_keycenter" in kv:
                self.note_regions.append(
                    _SfzRegion(
                        sample_path=sample_path,
                        lokey=int(kv["lokey"]),
                        hikey=int(kv["hikey"]),
                        lovel=int(kv["lovel"]),
                        hivel=int(kv["hivel"]),
                        pitch_keycenter=int(kv["pitch_keycenter"]),
                    )
                )
            elif section == "release" and "lokey" in kv:
                self.release_map[int(kv["lokey"])] = sample_path

    def _load_wav(self, path: Path) -> np.ndarray:
        cached = self._wav_cache.get(path)
        if cached is not None:
            return cached
        audio, sr = _read_wav_stereo_float64(path)
        if sr != SAMPLE_RATE:
            raise ValueError(f"Expected {SAMPLE_RATE} Hz sample, got {sr} Hz for {path}")
        self._wav_cache[path] = audio
        return audio

    def _build_region_table(self) -> None:
        table: list[list[_SfzRegion | None]] = [[None] * 128 for _ in range(88)]
        for reg in self.note_regions:
            lo_m = max(21, reg.lokey)
            hi_m = min(108, reg.hikey)
            lo_v = max(1, reg.lovel)
            hi_v = min(127, reg.hivel)
            for m in range(lo_m, hi_m + 1):
                row = table[m - 21]
                for v in range(lo_v, hi_v + 1):
                    if row[v] is None:
                        row[v] = reg
        if self.note_regions:
            for m in range(21, 109):
                row = table[m - 21]
                for v in range(1, 128):
                    if row[v] is None:
                        row[v] = min(
                            self.note_regions,
                            key=lambda r: (
                                abs(m - r.pitch_keycenter),
                                abs(v - 0.5 * (r.lovel + r.hivel)),
                            ),
                        )
        self._region_table = table

    def _find_region(self, midi: int, velocity: int) -> _SfzRegion:
        m = 21 if midi < 21 else (108 if midi > 108 else int(midi))
        v = 1 if velocity < 1 else (127 if velocity > 127 else int(velocity))
        reg = self._region_table[m - 21][v]
        if reg is None:
            raise ValueError("No SFZ note regions loaded")
        return reg

    def render(
        self,
        notes: Iterable[PianoNote],
        total_duration_sec: float,
        sr: int = SAMPLE_RATE,
        include_release_noise: bool = True,
        warmth_tilt_hz: float = 7800.0,
    ) -> np.ndarray:
        """Render PianoNote events to stereo float64 [N, 2]."""
        n_total = max(1, int(round(total_duration_sec * sr)))
        out = np.zeros((n_total, 2), dtype=np.float64)

        for note in sorted(notes, key=lambda n: (n.start_sec, n.midi)):
            start_idx = max(0, int(round(note.start_sec * sr)))
            if start_idx >= n_total:
                continue

            reg = self._find_region(note.midi, note.velocity)
            raw = self._load_wav(reg.sample_path)
            shift = int(note.midi - reg.pitch_keycenter)

            # Smooth velocity curve within & across the 16 layers (matches SFZ amp_veltrack=73)
            vel_norm = float(np.clip(note.velocity / 127.0, 0.08, 1.0))
            # Each layer sample already carries real acoustic loudness differences, so apply
            # only moderate continuous velocity interpolation (~26% dynamic scaling)
            layer_mid = 0.5 * (reg.lovel + reg.hivel) / 127.0
            fine_scale = (vel_norm / max(0.08, layer_mid)) ** 0.55
            gain = (0.34 + 0.66 * (vel_norm ** 0.72)) * float(np.clip(fine_scale, 0.78, 1.25))

            hold_sec = max(0.04, note.duration_sec)
            rel_sec = max(0.18, note.sustain_tail_sec)
            # Upper keys above F#5 naturally have shorter or undamped ring; keep lyrical release
            if note.midi >= 89:
                rel_sec = max(rel_sec, 0.85)
            hold_n = int(round(hold_sec * sr))
            rel_n = int(round(rel_sec * sr))
            target_n = hold_n + rel_n

            if shift == 0:
                needed = min(raw.shape[0], target_n)
                seg = raw[:needed] * gain
            else:
                full_n_out = _resampled_length(raw.shape[0], shift)
                needed = min(full_n_out, target_n)
                cache_key = (reg.sample_path, shift)
                cached = self._pitched_cache.get(cache_key)
                if cached is None or cached.shape[0] < needed:
                    cached = _resample_pitch(raw, shift, max_out=target_n)
                    self._pitched_cache[cache_key] = cached
                seg = cached[:needed] * gain

            # Apply smooth exponential damper-felt release starting at note_off
            if hold_n < seg.shape[0]:
                r_len = seg.shape[0] - hold_n
                u = np.arange(r_len, dtype=np.float64) / max(1, r_len)
                # Natural felt-damper exponential fade + cosine tail to exact zero
                rel_env = np.exp(-5.4 * u) * (0.5 * (1.0 + np.cos(np.pi * u)))
                seg[hold_n:] *= rel_env[:, None]

            end_idx = min(n_total, start_idx + seg.shape[0])
            out[start_idx:end_idx] += seg[: end_idx - start_idx]

            # Subtle real damper-felt release noise (`rel*.wav` at ~-43 dB) strictly on long sustained holds (>= 1.35 s, PAT-045)
            # so short multi-voice rhythmic comping chords never stack mechanical key-return clicks.
            if include_release_noise and note.duration_sec >= 1.35:
                rel_path = self.release_map.get(int(np.clip(note.midi, 21, 108)))
                if rel_path is not None and rel_path.exists():
                    rel_wav = self._load_wav(rel_path)
                    rel_start = start_idx + hold_n
                    if rel_start < n_total:
                        r_end = min(n_total, rel_start + rel_wav.shape[0])
                        r_gain = 0.006 * (0.4 + 0.6 * vel_norm)
                        out[rel_start:r_end] += rel_wav[: r_end - rel_start] * r_gain

        # Gentle intimate jazz-club warmth polish (subtle HPF at 28 Hz + silky top rolloff)
        hpf = butter(2, 28.0, btype="highpass", fs=sr, output="sos")
        lpf = butter(1, warmth_tilt_hz, btype="lowpass", fs=sr, output="sos")
        polish = np.vstack([hpf, lpf])
        out[:, 0] = sosfilt(polish, out[:, 0])
        out[:, 1] = sosfilt(polish, out[:, 1])
        return out


def render_warm_pad(
    comp_notes: Iterable[PianoNote],
    total_duration_sec: float,
    sr: int = SAMPLE_RATE,
    min_midi: int = 48,
) -> np.ndarray:
    """Whisper-soft velvety stereo pad following comping voicings (for `piano+synth` A/B)."""
    n_total = max(1, int(round(total_duration_sec * sr)))
    out = np.zeros((n_total, 2), dtype=np.float64)

    for note in comp_notes:
        if note.midi < min_midi:
            continue
        start_idx = max(0, int(round(note.start_sec * sr)))
        if start_idx >= n_total:
            continue

        # Slow bloom (0.42 s) and long silky release (0.95 s)
        dur = max(0.6, note.duration_sec) + 0.95
        n = min(n_total - start_idx, int(round(dur * sr)))
        if n <= 32:
            continue
        t = np.arange(n, dtype=np.float64) / sr
        f0 = 440.0 * (2.0 ** ((note.midi - 69.0) / 12.0))

        # Ultra-gentle stereo detune (±3.5 cents) with warm 1st + 2nd + soft 3rd harmonics
        f_l = f0 * (2.0 ** (-3.5 / 1200.0))
        f_r = f0 * (2.0 ** (+3.5 / 1200.0))
        # Subtle slow breath vibrato (±3 cents at 0.35 Hz)
        lfo = 1.0 + 0.0017 * np.sin(2.0 * np.pi * 0.35 * t)
        ph_l = 2.0 * np.pi * np.cumsum(f_l * lfo) / sr
        ph_r = 2.0 * np.pi * np.cumsum(f_r * lfo) / sr

        wave_l = 0.72 * np.sin(ph_l) + 0.22 * np.sin(2.0 * ph_l + 0.3) + 0.06 * np.sin(3.0 * ph_l)
        wave_r = 0.72 * np.sin(ph_r) + 0.22 * np.sin(2.0 * ph_r - 0.3) + 0.06 * np.sin(3.0 * ph_r)

        atk_n = min(n, int(0.45 * sr))
        hold_n = min(n, int(round(max(0.45, note.duration_sec) * sr)))
        env = np.ones(n, dtype=np.float64)
        if atk_n > 1:
            env[:atk_n] = 0.5 * (1.0 - np.cos(np.pi * np.arange(atk_n) / atk_n))
        if hold_n < n:
            r_len = n - hold_n
            u = np.arange(r_len, dtype=np.float64) / max(1, r_len)
            env[hold_n:] *= 0.5 * (1.0 + np.cos(np.pi * u))

        vel_gain = 0.035 * (0.35 + 0.65 * (note.velocity / 127.0))
        out[start_idx : start_idx + n, 0] += wave_l * env * vel_gain
        out[start_idx : start_idx + n, 1] += wave_r * env * vel_gain

    # Velvet midnight lowpass at 1950 Hz so the pad halo blooms clearly behind the Concert Grand
    lp = butter(2, 1950.0, btype="lowpass", fs=sr, output="sos")
    hp = butter(2, 130.0, btype="highpass", fs=sr, output="sos")
    sos = np.vstack([hp, lp])
    out[:, 0] = sosfilt(sos, out[:, 0])
    out[:, 1] = sosfilt(sos, out[:, 1])
    return out
