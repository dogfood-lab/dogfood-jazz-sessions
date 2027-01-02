"""3D-stage jazz-club room reverb, vocal-ducking stem mixer, LUFS telemetry, and WAV exporter.

Upgraded with Carbon Deep Research's geometric stage pre-delay model (336 m^3 wood-paneled
club, RT60 = 0.78 s, 180 Hz reverb-return HPF):
- Front-stage vocals (`midnight_aside` / `beat_poet`): 16.1 ms pre-delay
- Bandstand vocals (`bandstand_affirm`) & Upright Bass: 12.6 ms pre-delay
- Salamander Concert Grand & Velvet Midnight Pad: 9.1 ms pre-delay
- Brushed Jazz Drums / Ride Overhead: 7.8 ms pre-delay
Plus dynamic midrange comping ducking whenever front-stage vocals speak.
"""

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
    """Named stereo float64 stem with gain (dB), reverb send, and 3D stage pre-delay."""

    name: str
    audio: np.ndarray  # shape [N, 2] float64
    gain_db: float = 0.0
    reverb_send: float = 0.18
    predelay_ms: float = 9.5


@dataclass(frozen=True)
class MasterSettings:
    """Hold the DC trim and two pre-limiter gains fixed for matched-performance edits."""

    dc: tuple[float, float]
    loudness_gain: float
    peak_gain: float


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
    one_minus_damp = 1.0 - damp
    lp_prev = np.zeros(delay, dtype=np.float64)
    prev_block = np.zeros(delay, dtype=np.float64)
    for start in range(0, n, delay):
        end = min(n, start + delay)
        blk_len = end - start
        fb = prev_block[:blk_len]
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
    rt60_sec: float = 0.78,
) -> np.ndarray:
    """Warm wood-paneled 336 m^3 jazz club room reverb (180 Hz HPF return, wet only)."""
    n = stereo_in.shape[0]
    if n == 0:
        return np.zeros((0, 2), dtype=np.float64)

    # 180 Hz reverb-return HPF keeps upright-bass sub fundamentals tight & unmuddied
    pre_hp = butter(2, 180.0, btype="highpass", fs=sr, output="sos")
    pre_lp = butter(2, 4100.0, btype="lowpass", fs=sr, output="sos")
    pre_sos = np.vstack([pre_hp, pre_lp])
    in_l = sosfilt(pre_sos, stereo_in[:, 0])
    in_r = sosfilt(pre_sos, stereo_in[:, 1])

    # Side-wall early reflections
    er_l = np.zeros(n, dtype=np.float64)
    er_r = np.zeros(n, dtype=np.float64)
    taps = [
        (0.011, 0.26, 0.15),
        (0.019, 0.17, 0.25),
        (0.029, 0.20, 0.14),
        (0.041, 0.13, 0.18),
    ]
    for sec, gl, gr in taps:
        d = int(round(sec * sr))
        if d < n:
            er_l[d:] += gl * in_l[:-d]
            er_r[d:] += gr * in_r[:-d]

    scale = sr / 44_100.0
    comb_delays_l = [int(round(d * scale)) for d in (1116, 1188, 1277, 1356, 1422, 1491)]
    comb_delays_r = [d + 23 for d in comb_delays_l]
    mono_sum = 0.5 * (in_l + in_r)

    wet_l = np.zeros(n, dtype=np.float64)
    wet_r = np.zeros(n, dtype=np.float64)
    for dl, dr in zip(comb_delays_l, comb_delays_r):
        fb_l = float(10.0 ** (-3.0 * (dl / sr) / max(0.30, rt60_sec)))
        fb_r = float(10.0 ** (-3.0 * (dr / sr) / max(0.30, rt60_sec)))
        wet_l += _comb_damped(mono_sum, dl, fb_l, damp=0.34)
        wet_r += _comb_damped(mono_sum, dr, fb_r, damp=0.34)
    wet_l /= len(comb_delays_l)
    wet_r /= len(comb_delays_r)

    for d in (int(round(556 * scale)), int(round(441 * scale)), int(round(341 * scale))):
        wet_l = _allpass(wet_l, d, 0.5)
        wet_r = _allpass(wet_r, d + 17, 0.5)

    tail_lp = butter(2, 3500.0, btype="lowpass", fs=sr, output="sos")
    out = np.empty((n, 2), dtype=np.float64)
    out[:, 0] = 0.36 * er_l + 0.76 * sosfilt(tail_lp, wet_l)
    out[:, 1] = 0.36 * er_r + 0.76 * sosfilt(tail_lp, wet_r)
    return out


def apply_vocal_midrange_duck(
    comp_stereo: np.ndarray,
    vocal_stereo: np.ndarray,
    duck_db: float = -1.6,
    sr: int = SAMPLE_RATE,
) -> np.ndarray:
    """Gently duck 250-2500 Hz midrange on comping/pad stems while vocals are active."""
    n = min(comp_stereo.shape[0], vocal_stereo.shape[0])
    if n == 0 or duck_db >= 0.0 or float(np.max(np.abs(vocal_stereo[:n]))) < 1e-6:
        return comp_stereo

    # Smooth vocal envelope via 60 ms RMS window
    v_mono = 0.5 * (np.abs(vocal_stereo[:n, 0]) + np.abs(vocal_stereo[:n, 1]))
    win = max(16, int(round(0.080 * sr)))
    padded = np.pad(v_mono, (win // 2, win - win // 2 - 1), mode="edge")
    p_csum = np.concatenate([[0.0], np.cumsum(padded)])
    env = (p_csum[win : win + n] - p_csum[:n]) / win
    v_peak = float(np.max(env))
    if v_peak <= 1e-7:
        return comp_stereo

    # Normalize activity curve [0..1] with soft threshold
    act = np.clip((env / v_peak - 0.12) / 0.55, 0.0, 1.0)
    # Isolate 250-2500 Hz vocal-formant midrange on comping stem and attenuate gently
    mid_bp = butter(2, [250.0, 2500.0], btype="bandpass", fs=sr, output="sos")
    max_cut = 1.0 - (10.0 ** (duck_db / 20.0))  # e.g. -1.6 dB -> ~0.168 reduction on mid band

    out = comp_stereo.copy()
    for ch in (0, 1):
        mid_band = sosfilt(mid_bp, out[:n, ch])
        out[:n, ch] -= (max_cut * act) * mid_band
    return out


def _lufs_from_block_energies(block_energies: np.ndarray, is_short: bool = False) -> float:
    """Compute ITU-R BS.1770-4 gated loudness (LUFS) from 1D block mean-square energies."""
    if block_energies.size == 0:
        return -120.0
    if is_short:
        return float(-0.691 + 10.0 * np.log10(max(float(block_energies[0]), 1e-12)))
    pos = block_energies[block_energies > 0.0]
    if pos.size == 0:
        return -120.0
    abs_gated = pos[(-0.691 + 10.0 * np.log10(pos)) > -70.0]
    if abs_gated.size == 0:
        return -120.0
    avg_abs = float(np.mean(abs_gated))
    rel_thresh_z = avg_abs * 0.1
    rel_gated = abs_gated[abs_gated >= rel_thresh_z]
    final_z = float(np.mean(rel_gated)) if rel_gated.size > 0 else avg_abs
    return float(-0.691 + 10.0 * np.log10(max(final_z, 1e-12)))


def _k_weighted_lufs(
    stereo: np.ndarray,
    sr: int = SAMPLE_RATE,
    *,
    _return_energies: bool = False,
) -> float | tuple[float, np.ndarray, bool]:
    """Approximate ITU-R BS.1770-4 integrated loudness (LUFS) with K-weighting & gating."""
    if stereo.size == 0:
        empty = np.zeros(0, dtype=np.float64)
        return (-120.0, empty, False) if _return_energies else -120.0
    hp = butter(2, 38.0, btype="highpass", fs=sr, output="sos")
    hi = butter(2, 1500.0, btype="highpass", fs=sr, output="sos")
    k_sig = np.empty_like(stereo)
    for ch in (0, 1):
        s = sosfilt(hp, stereo[:, ch])
        k_sig[:, ch] = s + 0.58 * sosfilt(hi, s)

    blk = max(1, int(round(0.400 * sr)))
    hop = max(1, int(round(0.100 * sr)))
    n = stereo.shape[0]
    sq_sum = k_sig[:, 0] ** 2 + k_sig[:, 1] ** 2
    if n < blk:
        block_energies = np.array([float(np.mean(sq_sum))], dtype=np.float64)
        lufs = _lufs_from_block_energies(block_energies, is_short=True)
        return (lufs, block_energies, True) if _return_energies else lufs

    csum = np.empty(n + 1, dtype=np.float64)
    csum[0] = 0.0
    np.cumsum(sq_sum, out=csum[1:])
    starts = np.arange(0, n - blk + 1, hop)
    block_energies = np.maximum((csum[starts + blk] - csum[starts]) / blk, 0.0)
    lufs = _lufs_from_block_energies(block_energies, is_short=False)
    return (lufs, block_energies, False) if _return_energies else lufs


def analyze_stereo(
    stereo: np.ndarray,
    sr: int = SAMPLE_RATE,
    lufs_override: float | None = None,
) -> AudioReport:
    n = stereo.shape[0]
    if n == 0:
        return AudioReport(0.0, sr, -120.0, -120.0, -120.0, 0.0, 0, 0.0)
    peak = float(np.max(np.abs(stereo)))
    rms = float(np.sqrt(np.mean(stereo ** 2)))
    peak_db = float(20.0 * np.log10(max(peak, 1e-12)))
    rms_db = float(20.0 * np.log10(max(rms, 1e-12)))
    lufs = _k_weighted_lufs(stereo, sr=sr) if lufs_override is None else float(lufs_override)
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


def _add_shifted_wet(
    wet_bus: np.ndarray,
    unit_wet: np.ndarray,
    scale_factor: float,
    pd_samples: int,
) -> None:
    """Add a scaled, right-shifted wet reverb tail into wet_bus (truncated to wet_bus length)."""
    n = wet_bus.shape[0]
    if pd_samples == 0:
        take = min(n, unit_wet.shape[0])
        wet_bus[:take] += unit_wet[:take] * scale_factor
    elif pd_samples < n:
        take = min(n - pd_samples, unit_wet.shape[0])
        wet_bus[pd_samples : pd_samples + take] += unit_wet[:take] * scale_factor


def _match_cached_sub_bus(
    uncached: list[tuple[StereoStem, float, int]],
    reverb_cache: dict[object, object],
    n: int,
    sr: int,
    reverb_rt60: float,
) -> tuple[np.ndarray, list[int]] | None:
    """Find the largest cached sub-bus whose stems are a subset of uncached."""
    sig_to_indices: dict[tuple[int, float, float, float], list[int]] = {}
    for idx, (stem, _, _) in enumerate(uncached):
        sig = (id(stem.audio), stem.gain_db, stem.reverb_send, stem.predelay_ms)
        sig_to_indices.setdefault(sig, []).append(idx)

    best_len = 0
    best_match: tuple[np.ndarray, list[int]] | None = None
    for key, val in reverb_cache.items():
        if not (isinstance(key, tuple) and len(key) == 5 and key[0] == "bus"):
            continue
        _, bus_sigs, bus_n, bus_sr, bus_rt60 = key
        if bus_n != n or bus_sr != sr or bus_rt60 != reverb_rt60:
            continue
        if len(bus_sigs) <= best_len or len(bus_sigs) > len(uncached):
            continue
        audio_refs, bus_wet = val  # type: ignore[misc]
        used_counts: dict[tuple[int, float, float, float], int] = {}
        matched_indices: list[int] = []
        valid = True
        for sig in bus_sigs:
            avail = sig_to_indices.get(sig)
            pos = used_counts.get(sig, 0)
            if not avail or pos >= len(avail):
                valid = False
                break
            idx = avail[pos]
            if audio_refs.get(sig[0]) is not uncached[idx][0].audio:
                valid = False
                break
            used_counts[sig] = pos + 1
            matched_indices.append(idx)
        if valid:
            best_len = len(bus_sigs)
            best_match = (bus_wet, matched_indices)
    return best_match


def mix_quartet(
    stems: Sequence[StereoStem],
    sr: int = SAMPLE_RATE,
    target_lufs: float = -16.0,
    ceiling_dbfs: float = -1.2,
    reverb_rt60: float = 0.78,
    reverb_cache: dict[object, object] | None = None,
    compute_report: bool = True,
    master: MasterSettings | None = None,
) -> tuple[np.ndarray, AudioReport | None]:
    """Sum stereo stems with per-stem 3D geometric pre-delays into shared club reverb."""
    if not stems:
        empty = np.zeros((1, 2), dtype=np.float64)
        return empty, (analyze_stereo(empty, sr) if compute_report else None)

    n = max(s.audio.shape[0] for s in stems)
    dry_bus = np.zeros((n, 2), dtype=np.float64)
    active_rev: list[tuple[StereoStem, float, int]] = []

    for stem in stems:
        g = 10.0 ** (stem.gain_db / 20.0)
        ln = stem.audio.shape[0]
        dry_bus[:ln] += stem.audio * g
        if stem.reverb_send > 0.0:
            pd_samples = max(0, int(round((stem.predelay_ms / 1000.0) * sr)))
            if pd_samples < n:
                active_rev.append((stem, g, pd_samples))

    wet_bus = np.zeros((n, 2), dtype=np.float64)
    if active_rev:
        uncached: list[tuple[StereoStem, float, int]] = []
        if reverb_cache is not None:
            for stem, g, pd_samples in active_rev:
                stem_key = ("stem", id(stem.audio), sr, reverb_rt60)
                cached = reverb_cache.get(stem_key)
                if cached is not None:
                    cached_audio, unit_wet = cached  # type: ignore[misc]
                    if (
                        cached_audio is stem.audio
                        and stem.audio.shape[0] >= n - pd_samples
                        and unit_wet.shape[0] >= n - pd_samples
                    ):
                        _add_shifted_wet(wet_bus, unit_wet, g * stem.reverb_send, pd_samples)
                        continue
                uncached.append((stem, g, pd_samples))
        else:
            uncached = list(active_rev)

        used_sub_bus = False
        if reverb_cache is not None and len(uncached) >= 2:
            matched = _match_cached_sub_bus(uncached, reverb_cache, n, sr, reverb_rt60)
            if matched is not None:
                bus_wet, matched_indices = matched
                wet_bus += bus_wet
                matched_set = set(matched_indices)
                uncached = [item for idx, item in enumerate(uncached) if idx not in matched_set]
                used_sub_bus = True

        if len(uncached) == 1 and reverb_cache is not None:
            stem, g, pd_samples = uncached[0]
            if stem.audio.shape[0] == n:
                unit_wet = apply_jazz_club_reverb(stem.audio, sr=sr, rt60_sec=reverb_rt60)
                reverb_cache[("stem", id(stem.audio), sr, reverb_rt60)] = (stem.audio, unit_wet)
                _add_shifted_wet(wet_bus, unit_wet, g * stem.reverb_send, pd_samples)
                uncached = []

        if uncached:
            rev_send = np.zeros((n, 2), dtype=np.float64)
            for stem, g, pd_samples in uncached:
                ln = stem.audio.shape[0]
                scale = g * stem.reverb_send
                if pd_samples == 0:
                    rev_send[:ln] += stem.audio * scale
                else:
                    take = min(ln, n - pd_samples)
                    rev_send[pd_samples : pd_samples + take] += stem.audio[:take] * scale
            residual_wet = apply_jazz_club_reverb(rev_send, sr=sr, rt60_sec=reverb_rt60)
            wet_bus += residual_wet
            if reverb_cache is not None and len(uncached) >= 2:
                sigs = tuple(
                    sorted((id(s.audio), s.gain_db, s.reverb_send, s.predelay_ms) for s, _, _ in uncached)
                )
                audio_refs = {id(s.audio): s.audio for s, _, _ in uncached}
                reverb_cache[("bus", sigs, n, sr, reverb_rt60)] = (audio_refs, residual_wet)

        if reverb_cache is not None and used_sub_bus and len(active_rev) >= 2:
            all_sigs = tuple(
                sorted((id(s.audio), s.gain_db, s.reverb_send, s.predelay_ms) for s, _, _ in active_rev)
            )
            bus_key = ("bus", all_sigs, n, sr, reverb_rt60)
            if bus_key not in reverb_cache:
                all_refs = {id(s.audio): s.audio for s, _, _ in active_rev}
                reverb_cache[bus_key] = (all_refs, wet_bus)

    mix = dry_bus + wet_bus
    ceiling_lin = 10.0 ** (ceiling_dbfs / 20.0)
    total_gain_lin = 1.0
    if master is not None:
        mix -= master.dc
        mix *= master.loudness_gain
        mix *= master.peak_gain
    else:
        mix -= np.mean(mix, axis=0, keepdims=True)
        cur_lufs, block_energies, is_short = _k_weighted_lufs(mix, sr=sr, _return_energies=True)
        if cur_lufs > -90.0:
            gain_db = np.clip(target_lufs - cur_lufs, -18.0, 18.0)
            g_lufs = float(10.0 ** (gain_db / 20.0))
            mix *= g_lufs
            total_gain_lin *= g_lufs

        peak = float(np.max(np.abs(mix)))
        if peak > ceiling_lin * 1.18:
            g_peak = (ceiling_lin * 1.12) / peak
            mix *= g_peak
            total_gain_lin *= g_peak
    knee = ceiling_lin * 0.86
    over = np.abs(mix) > knee
    soft_clipped = bool(np.any(over))
    if soft_clipped:
        headroom = ceiling_lin - knee
        sign = np.sign(mix[over])
        excess = np.abs(mix[over]) - knee
        mix[over] = sign * (knee + headroom * np.tanh(excess / headroom))

    final_peak = float(np.max(np.abs(mix)))
    if final_peak > ceiling_lin:
        g_ceil = ceiling_lin / final_peak
        mix *= g_ceil
        total_gain_lin *= g_ceil

    if not compute_report:
        return mix, None

    lufs_override: float | None = None
    if master is None and not soft_clipped:
        lufs_override = _lufs_from_block_energies(
            block_energies * (total_gain_lin ** 2),
            is_short=is_short,
        )
    return mix, analyze_stereo(mix, sr=sr, lufs_override=lufs_override)


def write_wav_stereo(path: str | Path, stereo: np.ndarray, sr: int = SAMPLE_RATE) -> Path:
    """Write float64 stereo [-1, 1] array to 16-bit PCM WAV with TPDF dither."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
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
