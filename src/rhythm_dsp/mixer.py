"""Stereo jazz-club room reverb, stem mixer, LUFS telemetry, and WAV exporter."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Sequence
import wave

import numpy as np
from scipy.signal import butter, sosfilt


SAMPLE_RATE = 44_100


@dataclass(frozen=True)
class StereoStem:
    """Named stereo float64 stem with gain (dB) and reverb send."""

    name: str
    audio: np.ndarray  # shape [N, 2] float64
    gain_db: float = 0.0
    reverb_send: float = 0.18


@dataclass(frozen=True)
class AudioReport:
    """Acoustic verification metrics (BS.1770-4 approx LUFS, peak, clipping, crest)."""

    duration_sec: float
    sample_rate: int
    peak_dbfs: float
    rms_dbfs: float
    lufs_integrated: float
    crest_db: float
    clipped_samples: int
    dc_offset: float


def _comb_damped(x: np.ndarray, delay: int, feedback: float, damp: float) -> np.ndarray:
    """Lowpass-damped Schroeder comb filter (vectorized block recurrence)."""
    n = len(x)
    y = np.zeros(n, dtype=np.float64)
    if delay <= 0 or delay >= n:
        return y
    # Process in delay-sized blocks so the feedback recurrence runs in pure NumPy
    one_minus_damp = 1.0 - damp
    lp_prev = np.zeros(delay, dtype=np.float64)
    prev_block = np.zeros(delay, dtype=np.float64)
    for start in range(0, n, delay):
        end = min(n, start + delay)
        blk_len = end - start
        # One-pole damping on previous delayed output (fast approx per sample across block)
        fb = prev_block[:blk_len]
        # Smooth within block using 1-pole lowpass via small exponential kernel on fb
        lp = one_minus_damp * fb + damp * lp_prev[:blk_len]
        out_blk = x[start:end] + feedback * lp
        y[start:end] = out_blk
        prev_block[:blk_len] = out_blk
        lp_prev[:blk_len] = lp
    return y


def _allpass(x: np.ndarray, delay: int, gain: float) -> np.ndarray:
    """Block-vectorized Schroeder allpass diffuser."""
    n = len(x)
    y = np.zeros(n, dtype=np.float64)
    if delay <= 0 or delay >= n:
        return x.copy()
    w_prev = np.zeros(delay, dtype=np.float64)
    for start in range(0, n, delay):
        end = min(n, start + delay)
        blk_len = end - start
        w = x[start:end] + gain * w_prev[:blk_len]
        y[start:end] = w_prev[:blk_len] - gain * w
        w_prev[:blk_len] = w
    return y


def apply_jazz_club_reverb(
    stereo_in: np.ndarray,
    sr: int = SAMPLE_RATE,
    rt60_sec: float = 1.05,
) -> np.ndarray:
    """Warm intimate wood-paneled jazz club room reverb (returns wet signal only)."""
    n = stereo_in.shape[0]
    if n == 0:
        return np.zeros((0, 2), dtype=np.float64)

    # Pre-filter send: cut sub-bass mud (< 110 Hz) and warm top-end (> 4.2 kHz)
    pre_hp = butter(2, 110.0, btype="highpass", fs=sr, output="sos")
    pre_lp = butter(2, 4200.0, btype="lowpass", fs=sr, output="sos")
    pre_sos = np.vstack([pre_hp, pre_lp])
    in_l = sosfilt(pre_sos, stereo_in[:, 0])
    in_r = sosfilt(pre_sos, stereo_in[:, 1])

    # Early reflections (intimate club walls: 11 ms, 19 ms, 29 ms, 41 ms)
    er_l = np.zeros(n, dtype=np.float64)
    er_r = np.zeros(n, dtype=np.float64)
    taps = [
        (0.011, 0.28, 0.16),
        (0.019, 0.18, 0.26),
        (0.029, 0.21, 0.15),
        (0.041, 0.14, 0.19),
    ]
    for sec, gl, gr in taps:
        d = int(round(sec * sr))
        if d < n:
            er_l[d:] += gl * in_l[:-d]
            er_r[d:] += gr * in_r[:-d]

    # Parallel stereo comb bank (prime-ish lengths scaled from 44.1 kHz Freeverb geometry)
    scale = sr / 44_100.0
    comb_delays_l = [int(round(d * scale)) for d in (1116, 1188, 1277, 1356, 1422, 1491)]
    comb_delays_r = [d + 23 for d in comb_delays_l]
    mono_sum = 0.5 * (in_l + in_r)

    wet_l = np.zeros(n, dtype=np.float64)
    wet_r = np.zeros(n, dtype=np.float64)
    for dl, dr in zip(comb_delays_l, comb_delays_r):
        fb_l = float(10.0 ** (-3.0 * (dl / sr) / max(0.35, rt60_sec)))
        fb_r = float(10.0 ** (-3.0 * (dr / sr) / max(0.35, rt60_sec)))
        wet_l += _comb_damped(mono_sum, dl, fb_l, damp=0.32)
        wet_r += _comb_damped(mono_sum, dr, fb_r, damp=0.32)
    wet_l /= len(comb_delays_l)
    wet_r /= len(comb_delays_r)

    # Allpass diffusion chain
    for d in (int(round(556 * scale)), int(round(441 * scale)), int(round(341 * scale))):
        wet_l = _allpass(wet_l, d, 0.5)
        wet_r = _allpass(wet_r, d + 17, 0.5)

    # Warm final damping on reverb tail
    tail_lp = butter(2, 3400.0, btype="lowpass", fs=sr, output="sos")
    out = np.empty((n, 2), dtype=np.float64)
    out[:, 0] = 0.35 * er_l + 0.78 * sosfilt(tail_lp, wet_l)
    out[:, 1] = 0.35 * er_r + 0.78 * sosfilt(tail_lp, wet_r)
    return out


def _k_weighted_lufs(stereo: np.ndarray, sr: int = SAMPLE_RATE) -> float:
    """Approximate ITU-R BS.1770-4 integrated loudness (LUFS) with K-weighting & gating."""
    if stereo.size == 0:
        return -120.0
    # Stage 1: High-shelf pre-filter (+4 dB above ~1500 Hz) approximated with 2nd-order filter
    # Stage 2: RLB highpass (~38 Hz)
    hp = butter(2, 38.0, btype="highpass", fs=sr, output="sos")
    # K-weighting shelf boost via gentle split
    hi = butter(2, 1500.0, btype="highpass", fs=sr, output="sos")
    k_sig = np.empty_like(stereo)
    for ch in (0, 1):
        s = sosfilt(hp, stereo[:, ch])
        k_sig[:, ch] = s + 0.58 * sosfilt(hi, s)

    # 400 ms gating blocks with 75% overlap (100 ms hop)
    blk = max(1, int(round(0.400 * sr)))
    hop = max(1, int(round(0.100 * sr)))
    n = stereo.shape[0]
    if n < blk:
        mean_sq = float(np.mean(k_sig[:, 0] ** 2 + k_sig[:, 1] ** 2))
        return float(-0.691 + 10.0 * np.log10(max(mean_sq, 1e-12)))

    energies = []
    for start in range(0, n - blk + 1, hop):
        seg = k_sig[start : start + blk]
        z = float(np.mean(seg[:, 0] ** 2) + np.mean(seg[:, 1] ** 2))
        if z > 0.0:
            l_blk = -0.691 + 10.0 * np.log10(z)
            if l_blk > -70.0:
                energies.append(z)
    if not energies:
        return -120.0
    avg_abs = float(np.mean(energies))
    rel_thresh_z = avg_abs * (10.0 ** (-10.0 / 10.0))  # -10 LU relative gate
    gated = [z for z in energies if z >= rel_thresh_z]
    final_z = float(np.mean(gated)) if gated else avg_abs
    return float(-0.691 + 10.0 * np.log10(max(final_z, 1e-12)))


def analyze_stereo(stereo: np.ndarray, sr: int = SAMPLE_RATE) -> AudioReport:
    """Measure peak, RMS, approximate BS.1770-4 LUFS, crest factor, clipping, and DC offset."""
    n = stereo.shape[0]
    if n == 0:
        return AudioReport(0.0, sr, -120.0, -120.0, -120.0, 0.0, 0, 0.0)
    peak = float(np.max(np.abs(stereo)))
    rms = float(np.sqrt(np.mean(stereo ** 2)))
    peak_db = float(20.0 * np.log10(max(peak, 1e-12)))
    rms_db = float(20.0 * np.log10(max(rms, 1e-12)))
    lufs = _k_weighted_lufs(stereo, sr=sr)
    clipped = int(np.sum(np.abs(stereo) >= 0.9995))
    dc = float(np.max(np.abs(np.mean(stereo, axis=0))))
    return AudioReport(
        duration_sec=round(n / sr, 3),
        sample_rate=sr,
        peak_dbfs=round(peak_db, 2),
        rms_dbfs=round(rms_db, 2),
        lufs_integrated=round(lufs, 2),
        crest_db=round(peak_db - rms_db, 2),
        clipped_samples=clipped,
        dc_offset=round(dc, 6),
    )


def mix_quartet(
    stems: Sequence[StereoStem],
    sr: int = SAMPLE_RATE,
    target_lufs: float = -16.0,
    ceiling_dbfs: float = -1.2,
    reverb_rt60: float = 1.05,
) -> tuple[np.ndarray, AudioReport]:
    """Sum stereo stems with shared jazz-club reverb, loudness target, and transparent limiter."""
    if not stems:
        empty = np.zeros((1, 2), dtype=np.float64)
        return empty, analyze_stereo(empty, sr)

    n = max(s.audio.shape[0] for s in stems)
    dry_bus = np.zeros((n, 2), dtype=np.float64)
    rev_send = np.zeros((n, 2), dtype=np.float64)

    for stem in stems:
        g = 10.0 ** (stem.gain_db / 20.0)
        ln = stem.audio.shape[0]
        scaled = stem.audio * g
        dry_bus[:ln] += scaled
        if stem.reverb_send > 0.0:
            rev_send[:ln] += scaled * stem.reverb_send

    wet_bus = apply_jazz_club_reverb(rev_send, sr=sr, rt60_sec=reverb_rt60)
    mix = dry_bus + wet_bus

    # Remove any trace DC offset
    mix -= np.mean(mix, axis=0, keepdims=True)

    # Normalize toward target LUFS, clamped so peak stays under ceiling (no brickwall squash!)
    cur_lufs = _k_weighted_lufs(mix, sr=sr)
    ceiling_lin = 10.0 ** (ceiling_dbfs / 20.0)
    if cur_lufs > -90.0:
        gain_db = np.clip(target_lufs - cur_lufs, -18.0, 18.0)
        mix *= 10.0 ** (gain_db / 20.0)

    # Transparent peak-protection: first scale down gently if peaks exceed +1.5 dB over ceiling,
    # then apply smooth soft-knee tanh only above 0.88 * ceiling so jazz transients stay open.
    peak = float(np.max(np.abs(mix)))
    if peak > ceiling_lin * 1.18:
        mix *= (ceiling_lin * 1.12) / peak
    knee = ceiling_lin * 0.86
    over = np.abs(mix) > knee
    if np.any(over):
        headroom = ceiling_lin - knee
        sign = np.sign(mix[over])
        excess = np.abs(mix[over]) - knee
        mix[over] = sign * (knee + headroom * np.tanh(excess / headroom))

    # Guarantee strict ceiling
    final_peak = float(np.max(np.abs(mix)))
    if final_peak > ceiling_lin:
        mix *= ceiling_lin / final_peak

    return mix, analyze_stereo(mix, sr=sr)


def write_wav_stereo(path: str | Path, stereo: np.ndarray, sr: int = SAMPLE_RATE) -> Path:
    """Write float64 stereo [-1, 1] array to 16-bit PCM WAV with TPDF dither."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # TPDF dither at +/- 0.5 LSB for silky quiet tails
    rng = np.random.default_rng(42)
    dither = (rng.uniform(-0.5, 0.5, stereo.shape) + rng.uniform(-0.5, 0.5, stereo.shape)) / 32768.0
    clipped = np.clip(stereo + dither, -1.0, 1.0)
    pcm = np.round(clipped * 32767.0).astype("<i2")
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return out_path
