"""Local Kokoro-82M Jazz-Club Vocal Prosody Lane (44.1 kHz stereo, zero cloud/GPU spend).

Implements all 4 pillars of Carbon Deep Research's MusicalVoiceDirective v1:
1. Swung-Pocket + 4-Step Acoustic P-Center Pre-Roll + Void-MLU Rest-Gap Zero-Collision Placement
2. YIN CMNDF Voiced Median F0 Tracking + TD-PSOLA Formant-Preserving Harmonic Pitch Centering
3. Four Jazz-Club Vocal Archetypes (`midnight_aside`, `bandstand_affirm`, `bandstand_breath`,
   `beat_poet`) with two-voice linear Kokoro-82M style blends
4. Physics-Derived 3-Biquad Figure-8 Ribbon-Mic EQ (110 Hz Butterworth HPF, 190 Hz spherical-wave
   proximity lift, 7350 Hz Bessel LPF) + Sub-400 ms Active-Speech K-Weighted VAD LUFS Staging
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import os
from pathlib import Path
from typing import Sequence

import numpy as np
from scipy.signal import butter, resample_poly, sosfilt, sosfiltfilt

from .characters import resolve_character_voice


SAMPLE_RATE = 44_100
KOKORO_SR = 24_000


@dataclass(frozen=True)
class ArchetypeProfile:
    archetype: str
    voices: tuple[tuple[str, float], ...]
    speed: float
    layback_mult: float
    eta: float
    max_shift_st: float
    mic_distance_cm: float
    target_lufs: float
    pan_deg: float
    predelay_ms: float
    room_send_db: float
    duck_comp_db: float
    min_gap_ms: float


ARCHETYPE_PROFILES: dict[str, ArchetypeProfile] = {
    "midnight_aside": ArchetypeProfile(
        archetype="midnight_aside",
        voices=(("am_onyx", 0.72), ("am_michael", 0.28)),
        speed=0.86,
        layback_mult=1.48,
        eta=0.45,
        max_shift_st=1.8,
        mic_distance_cm=52.0,   # Off-mic across the bandstand (zero radio-announcer proximity boom!)
        target_lufs=-24.5,
        pan_deg=-18.0,          # Co-located over by the piano bench / bass stand
        predelay_ms=10.5,
        room_send_db=-7.0,
        duck_comp_db=0.0,
        min_gap_ms=900.0,
    ),
    "midnight_aside_alto": ArchetypeProfile(
        archetype="midnight_aside_alto",
        voices=(("af_nicole", 0.68), ("af_heart", 0.32)),
        speed=0.86,
        layback_mult=1.48,
        eta=0.45,
        max_shift_st=1.8,
        mic_distance_cm=50.0,   # Off-mic room perspective
        target_lufs=-24.5,
        pan_deg=-16.0,
        predelay_ms=10.5,
        room_send_db=-7.0,
        duck_comp_db=0.0,
        min_gap_ms=900.0,
    ),
    "bandstand_affirm": ArchetypeProfile(
        archetype="bandstand_affirm",
        voices=(("am_onyx", 0.65), ("am_adam", 0.35)),
        speed=0.96,
        layback_mult=0.42,
        eta=0.38,
        max_shift_st=1.4,
        mic_distance_cm=56.0,
        target_lufs=-25.5,
        pan_deg=18.0,           # Over by the bass / drum riser
        predelay_ms=9.2,
        room_send_db=-6.5,
        duck_comp_db=0.0,
        min_gap_ms=450.0,
    ),
    "bandstand_breath": ArchetypeProfile(
        archetype="bandstand_breath",
        voices=(("am_onyx", 1.0),),
        speed=0.90,
        layback_mult=1.16,
        eta=1.00,
        max_shift_st=3.5,
        mic_distance_cm=42.0,
        target_lufs=-26.0,
        pan_deg=-22.0,
        predelay_ms=9.1,
        room_send_db=-13.0,
        duck_comp_db=0.0,
        min_gap_ms=420.0,
    ),
    "beat_poet": ArchetypeProfile(
        archetype="beat_poet",
        voices=(("am_michael", 0.60), ("bm_george", 0.40)),
        speed=0.91,
        layback_mult=0.95,
        eta=0.60,
        max_shift_st=2.5,
        mic_distance_cm=22.0,
        target_lufs=-18.5,
        pan_deg=0.0,
        predelay_ms=16.1,
        room_send_db=-14.5,
        duck_comp_db=-2.0,
        min_gap_ms=1400.0,
    ),
}


@dataclass(frozen=True)
class VocalCueSpec:
    """Declarative request for a pocket-locked jazz vocal cue inside a session."""

    cue_id: str
    archetype: str
    text: str
    target_window_start_sec: float
    target_window_end_sec: float
    chord_root_pc: int
    chord_quality: str


@dataclass(frozen=True)
class VocalCueReceipt:
    """Auditable DSP placement, character attribution, P-center, F0 shift, and LUFS receipt."""

    cue_id: str
    archetype: str
    text: str
    anchor_sec: float
    wav_start_sec: float
    wav_end_sec: float
    duration_sec: float
    onset_ms: float
    pcenter_ms: float
    preroll_ms: float
    voiced_median_hz_before: float
    target_pitch_hz: float
    applied_shift_st: float
    staged_lufs: float
    peak_dbfs: float
    predelay_ms: float
    duck_comp_db: float
    character_id: str = "carbon-keys"
    character_name: str = "Carbon"
    role: str = "Bandleader · Concert Grand Piano & Midnight Synth Halo"
    mic_mode: str = "off_mic_bandstand"

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def default_kokoro_paths() -> tuple[Path, Path]:
    """Resolve Kokoro-82M model paths via KOKORO_MODEL_DIR, repo .cache/kokoro, or user cache."""
    env_dir = os.environ.get("KOKORO_MODEL_DIR", "").strip()
    if env_dir:
        base = Path(env_dir)
    else:
        repo_cache = Path(__file__).resolve().parents[2] / ".cache" / "kokoro"
        if repo_cache.exists():
            base = repo_cache
        else:
            xdg_cache = os.environ.get("XDG_CACHE_HOME", "").strip()
            user_cache = Path(xdg_cache) if xdg_cache else Path.home() / ".cache"
            base = user_cache / "kokoro"
    return base / "kokoro-v1.0.onnx", base / "voices-v1.0.bin"


def estimate_pcenter_preroll(mono: np.ndarray, sr: int = SAMPLE_RATE) -> tuple[float, float, float, np.ndarray]:
    """4-step Zero-Dependency Acoustic P-Center Pre-Roll Estimator.

    1. Trim leading silence at -32 dB below peak 40 ms frame energy.
    2. Filter first 380 ms through zero-phase 2nd-order Butterworth 300-1200 Hz vowel bandpass.
    3. Compute 40 ms sliding vowel energy & broadband ZCR at 1 ms hop + 6 ms moving average.
    4. Suppress high-ZCR fricatives (/s/, /sh/, /f/) on positive first-difference to locate
       the perceptual vowel-rise P-center!
    Returns (onset_ms, pcenter_ms_in_trimmed, preroll_ms, trimmed_mono).
    """
    if len(mono) < int(0.08 * sr):
        return 0.0, 20.0, 20.0, mono.copy()

    win = max(16, int(round(0.040 * sr)))
    hop = max(1, int(round(0.001 * sr)))

    # Step 1: Broadband 40 ms frame energy for leading/trailing silence trim (-32 dB threshold)
    sq = mono ** 2
    csum = np.concatenate([[0.0], np.cumsum(sq)])
    starts = np.arange(0, max(1, len(mono) - win + 1), hop)
    e_broad = (csum[starts + win] - csum[starts]) / win
    e_max = float(np.max(e_broad)) if len(e_broad) else 0.0
    if e_max <= 1e-12:
        return 0.0, 20.0, 20.0, mono.copy()

    thresh = e_max * (10.0 ** (-32.0 / 10.0))
    active_idx = np.where(e_broad >= thresh)[0]
    first_frame = int(active_idx[0]) if len(active_idx) else 0
    last_frame = int(active_idx[-1]) if len(active_idx) else len(e_broad) - 1

    trim_start = max(0, starts[first_frame] - int(0.006 * sr))
    trim_end = min(len(mono), starts[last_frame] + win + int(0.035 * sr))
    trimmed = mono[trim_start:trim_end].copy()
    onset_ms = 1000.0 * trim_start / sr

    # Apply tiny 4 ms fade-in/out on trimmed edges
    fi = min(len(trimmed) // 4, int(0.004 * sr))
    if fi > 2:
        trimmed[:fi] *= np.linspace(0.0, 1.0, fi)
        trimmed[-fi:] *= np.linspace(1.0, 0.0, fi)

    # Step 2: Vowel-band (300-1200 Hz) zero-phase bandpass over initial 380 ms
    scan_n = min(len(trimmed), int(0.380 * sr))
    if scan_n <= win + 8 * hop:
        return round(onset_ms, 2), 25.0, 25.0, trimmed

    head = trimmed[:scan_n]
    vowel_sos = butter(2, [300.0, 1200.0], btype="bandpass", fs=sr, output="sos")
    vowel = sosfiltfilt(vowel_sos, head)

    # Step 3: 40 ms sliding vowel energy + broadband ZCR at 1 ms hop
    v_sq = np.concatenate([[0.0], np.cumsum(vowel ** 2)])
    zc = np.concatenate([[0.0], np.cumsum(np.abs(np.diff(np.signbit(head)).astype(np.float64)))])
    h_starts = np.arange(0, scan_n - win, hop)
    e_vowel = (v_sq[h_starts + win] - v_sq[h_starts]) / win
    zcr_hz = (zc[h_starts + min(len(zc) - 1 - h_starts[-1], win - 1)] - zc[h_starts]) / 0.040

    # Smooth vowel energy with 6-point (6 ms) moving average
    kernel = np.ones(6, dtype=np.float64) / 6.0
    e_smooth = np.convolve(e_vowel, kernel, mode="same")

    # Step 4: Positive energy rise masked against high-ZCR unvoiced sibilants (> 3200 crossings/s)
    d_e = np.maximum(0.0, np.diff(e_smooth, prepend=e_smooth[0]))
    fric_mask = 1.0 / (1.0 + np.exp((zcr_hz - 3200.0) / 450.0))
    score = d_e * fric_mask

    peak_hop = int(np.argmax(score)) if len(score) else 0
    # Add 20 ms half-window center offset, clamped to realistic English onset bounds [18..185 ms]
    pcenter_ms = float(np.clip(peak_hop * (1000.0 * hop / sr) + 20.0, 18.0, 185.0))
    return round(onset_ms, 2), round(pcenter_ms, 2), round(pcenter_ms, 2), trimmed


def yin_pitch_track(
    mono: np.ndarray,
    sr: int = SAMPLE_RATE,
    fmin: float = 65.0,
    fmax: float = 360.0,
    threshold: float = 0.16,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Batched FFT-accelerated YIN CMNDF pitch tracker (40 ms window, 10 ms hop).

    Decimates high-rate audio (e.g. 44.1 kHz -> ~14.7 kHz) when safe for `fmax`,
    and evaluates voiced frames in vectorized NumPy batches to avoid per-frame
    4096-point FFTs and per-lag Python loops (b074a806).

    Returns (frame_times_sec, f0_hz_per_frame_or_0, voiced_median_hz).
    """
    x = np.asarray(mono, dtype=np.float64).reshape(-1)
    win_orig = int(round(0.040 * sr))
    hop_orig = int(round(0.010 * sr))
    tau_max_orig = min(win_orig // 2, int(sr / fmin))

    if len(x) < win_orig + tau_max_orig or win_orig < 4 or hop_orig < 1:
        return np.zeros(0), np.zeros(0), 0.0

    starts_orig = np.arange(0, len(x) - win_orig, hop_orig, dtype=np.int64)
    n_frames = len(starts_orig)
    if n_frames == 0:
        return np.zeros(0), np.zeros(0), 0.0
    frames_t = (starts_orig.astype(np.float64) + 0.5 * win_orig) / float(sr)

    # Anti-aliased integer decimation toward ~14.7-16 kHz whenever Nyquist headroom
    # exceeds 8x fmax and the frame hop divides cleanly (e.g. 44.1 kHz -> 14.7 kHz).
    dec = 1
    if sr > 16_000:
        for cand in range(int(sr // 14_000), 1, -1):
            eff = sr / float(cand)
            if eff >= max(14_000.0, fmax * 8.0) and hop_orig % cand == 0:
                dec = cand
                break

    if dec > 1:
        sr_eff = float(sr) / float(dec)
        cutoff_norm = min(0.95, 0.42 / float(dec) * 2.0)
        sos = butter(4, cutoff_norm, btype="low", output="sos")
        x_proc = np.ascontiguousarray(sosfilt(sos, x)[::dec], dtype=np.float64)
        starts = starts_orig // dec
        win = max(4, int(round(0.040 * sr_eff)))
    else:
        sr_eff = float(sr)
        x_proc = np.ascontiguousarray(x, dtype=np.float64)
        starts = starts_orig
        win = win_orig

    half_w = win // 2
    tau_min = max(2, int(sr_eff / fmax))
    tau_max = min(half_w, int(sr_eff / fmin))
    if tau_max <= tau_min or len(x_proc) < win:
        return frames_t, np.zeros(n_frames, dtype=np.float64), 0.0

    # Clamp any trailing frame index if decimation rounded length by 1 sample.
    valid_frame_mask = (starts + win) <= len(x_proc)
    if not np.any(valid_frame_mask):
        return frames_t, np.zeros(n_frames, dtype=np.float64), 0.0

    # Vectorized frame energy gate via a single prefix sum over x_proc**2.
    sq_global = np.empty(len(x_proc) + 1, dtype=np.float64)
    sq_global[0] = 0.0
    np.cumsum(x_proc * x_proc, out=sq_global[1:])
    peak_rms = float(np.sqrt(sq_global[-1] / float(len(x_proc)))) + 1e-12

    valid_starts = starts[valid_frame_mask]
    frame_energy = sq_global[valid_starts + win] - sq_global[valid_starts]
    frame_rms = np.sqrt(np.maximum(0.0, frame_energy) / float(win))
    active_rel = np.flatnonzero(frame_rms >= 0.08 * peak_rms)

    f0_arr = np.zeros(n_frames, dtype=np.float64)
    if len(active_rel) == 0:
        return frames_t, f0_arr, 0.0

    valid_indices = np.flatnonzero(valid_frame_mask)
    active_frame_ids = valid_indices[active_rel]
    active_starts = valid_starts[active_rel]

    # Power-of-two FFT size >= win guarantees zero circular wraparound for
    # lags 0..tau_max when correlating w (len half_w) against seg (len win).
    n_fft = 1 << int(np.ceil(np.log2(max(win, half_w + tau_max + 1))))
    tau_offsets = np.arange(tau_max + 1, dtype=np.int64)
    taus_float = np.arange(1, tau_max + 1, dtype=np.float64)
    win_offsets = np.arange(win, dtype=np.int64)

    batch_size = 256
    for b0 in range(0, len(active_starts), batch_size):
        b_starts = active_starts[b0 : b0 + batch_size]
        b_fids = active_frame_ids[b0 : b0 + batch_size]

        segs = x_proc[b_starts[:, None] + win_offsets[None, :]]
        w_batch = segs[:, :half_w]

        spec_a = np.fft.rfft(segs, n=n_fft, axis=1)
        spec_b = np.fft.rfft(w_batch, n=n_fft, axis=1)
        acf = np.fft.irfft(spec_a * np.conj(spec_b), n=n_fft, axis=1)[:, : tau_max + 1]

        e_w = sq_global[b_starts + half_w] - sq_global[b_starts]
        shift_starts = b_starts[:, None] + tau_offsets[None, :]
        e_shift = sq_global[shift_starts + half_w] - sq_global[shift_starts]
        diff = np.maximum(0.0, e_w[:, None] + e_shift - 2.0 * acf)

        cmndf = np.ones((len(b_starts), tau_max + 1), dtype=np.float64)
        cum = np.cumsum(diff[:, 1:], axis=1)
        valid_c = cum > 1e-12
        cmndf_body = cmndf[:, 1:]
        np.divide(
            diff[:, 1:] * taus_float[None, :],
            cum,
            out=cmndf_body,
            where=valid_c,
        )

        # Vectorized first local minimum below threshold inside [tau_min, tau_max)
        dip = (cmndf[:, tau_min:tau_max] < threshold) & (
            cmndf[:, tau_min:tau_max] <= cmndf[:, tau_min + 1 : tau_max + 1]
        )
        has_dip = np.any(dip, axis=1)
        first_dip = tau_min + np.argmax(dip, axis=1)

        # Fallback to global minimum in [tau_min, tau_max] when < 0.30
        best_rel = np.argmin(cmndf[:, tau_min : tau_max + 1], axis=1)
        best_tau = tau_min + best_rel
        best_val = cmndf[np.arange(len(b_starts)), best_tau]

        chosen_int = np.where(has_dip, first_dip, np.where(best_val < 0.30, best_tau, 0))
        ok = (chosen_int > 1) & (chosen_int < tau_max)
        if np.any(ok):
            rows = np.flatnonzero(ok)
            ti = chosen_int[rows]
            y0 = cmndf[rows, ti - 1]
            y1 = cmndf[rows, ti]
            y2 = cmndf[rows, ti + 1]
            denom = 2.0 * (2.0 * y1 - y2 - y0)
            shift = np.zeros_like(denom)
            good_d = np.abs(denom) > 1e-12
            shift[good_d] = np.clip((y2[good_d] - y0[good_d]) / denom[good_d], -0.5, 0.5)
            refined_tau = ti.astype(np.float64) + shift
            f0_arr[b_fids[rows]] = sr_eff / refined_tau

    voiced = f0_arr[f0_arr > 0.0]
    median_hz = float(np.median(voiced)) if len(voiced) >= 3 else 0.0
    return frames_t, f0_arr, median_hz


# Allowed chord-scale centering targets (offset_from_root, degree_penalty_st) — excludes b9 avoid notes!
_CHORD_PITCH_TARGETS: dict[str, tuple[tuple[int, float], ...]] = {
    "maj7": ((0, 0.00), (7, 0.15), (4, 0.25), (11, 0.30), (2, 0.45)),
    "maj9": ((0, 0.00), (7, 0.15), (4, 0.22), (11, 0.30), (2, 0.38)),
    "maj7#11": ((0, 0.00), (7, 0.15), (4, 0.20), (11, 0.25), (6, 0.40), (2, 0.45)),
    "m7": ((0, 0.00), (7, 0.15), (3, 0.25), (10, 0.30), (2, 0.45)),
    "m9": ((0, 0.00), (7, 0.15), (3, 0.25), (10, 0.30), (2, 0.40)),
    "m6": ((0, 0.00), (7, 0.15), (3, 0.22), (9, 0.28), (2, 0.40)),
    "m7phryg": ((0, 0.00), (7, 0.15), (3, 0.25), (10, 0.30), (5, 0.45)),
    "7": ((0, 0.00), (7, 0.15), (4, 0.20), (10, 0.25), (2, 0.45)),
    "13": ((0, 0.00), (7, 0.15), (4, 0.20), (10, 0.25), (9, 0.40)),
    "7alt": ((0, 0.00), (4, 0.20), (10, 0.20), (3, 0.40), (8, 0.45)),
    "7b9": ((0, 0.00), (7, 0.15), (4, 0.20), (10, 0.25), (9, 0.40)),
    "m7b5": ((0, 0.00), (6, 0.15), (3, 0.25), (10, 0.30)),
}


def resolve_harmonic_pitch_shift(
    median_hz: float,
    chord_root_pc: int,
    chord_quality: str,
    eta: float,
    max_shift_st: float,
    strict_root_fifth: bool = False,
) -> tuple[float, float]:
    """Compute (target_hz, damped_semitone_shift) avoiding b9 clashes."""
    if median_hz <= 40.0 or eta <= 0.0:
        return median_hz, 0.0

    m_med = 69.0 + 12.0 * np.log2(median_hz / 440.0)
    targets = _CHORD_PITCH_TARGETS.get(chord_quality, _CHORD_PITCH_TARGETS["m9"])
    if strict_root_fifth:
        targets = tuple((off, pen) for off, pen in targets if off in (0, 6, 7))

    best_midi = round(m_med)
    best_cost = 1e9
    for oct_idx in range(1, 6):
        base = 12 * (oct_idx + 1) + (chord_root_pc % 12)
        for off, pen in targets:
            cand = base + off
            cost = abs(cand - m_med) + pen
            if cost < best_cost:
                best_cost = cost
                best_midi = cand

    target_hz = 440.0 * (2.0 ** ((best_midi - 69.0) / 12.0))
    delta_st = float(np.clip(eta * (best_midi - m_med), -max_shift_st, max_shift_st))
    return round(target_hz, 2), round(delta_st, 3)


def td_psola_pitch_shift(
    mono: np.ndarray,
    frame_times: np.ndarray,
    f0_hz: np.ndarray,
    shift_semitones: float,
    sr: int = SAMPLE_RATE,
) -> np.ndarray:
    """Formant-preserving Time-Domain Pitch-Synchronous Overlap-Add (Moulines & Charpentier 1990).

    Windows 2*T0 Hann grains centered on local pitch peaks during voiced regions and
    repositions them at T_syn = T0 * 2^(-shift/12), while copying unvoiced consonants
    with smooth crossfades so vocal-tract formants remain invariant!
    """
    if abs(shift_semitones) < 0.03 or len(frame_times) == 0:
        return mono.copy()

    n = len(mono)
    out = np.zeros(n, dtype=np.float64)
    win_sum = np.zeros(n, dtype=np.float64)
    ratio = 2.0 ** (-shift_semitones / 12.0)  # synthesis period multiplier

    def f0_at(idx: int) -> float:
        t = idx / sr
        fi = int(np.clip(np.searchsorted(frame_times, t), 0, len(f0_hz) - 1))
        return float(f0_hz[fi])

    # Step 1: Place analysis pitch marks along the waveform
    ana_marks: list[tuple[int, int, bool]] = []  # (center_idx, period_samples, is_voiced)
    cursor = 0
    default_p = int(round(sr / 150.0))
    while cursor < n:
        f0 = f0_at(cursor)
        if f0 > 50.0:
            p = max(24, min(int(sr / 50.0), int(round(sr / f0))))
            # Snap gently to local waveform peak within +-p//3 for clean glottal phase alignment
            lo = max(0, cursor - p // 3)
            hi = min(n, cursor + p // 3 + 1)
            pk = lo + int(np.argmax(mono[lo:hi])) if hi > lo else cursor
            if not ana_marks or pk > ana_marks[-1][0] + p // 3:
                cursor = pk
            ana_marks.append((cursor, p, True))
            cursor += p
        else:
            ana_marks.append((cursor, default_p, False))
            cursor += default_p

    if not ana_marks:
        return mono.copy()

    # Step 2: Place synthesis pitch marks & overlap-add 2*T0 Hann grains (constant duration!)
    syn_pos = float(ana_marks[0][0])
    ana_centers = np.array([m[0] for m in ana_marks], dtype=np.float64)

    while syn_pos < n:
        # Map current synthesis timestamp to nearest analysis pitch mark
        ai = int(np.clip(np.searchsorted(ana_centers, syn_pos), 0, len(ana_marks) - 1))
        if ai > 0 and abs(ana_centers[ai - 1] - syn_pos) < abs(ana_centers[ai] - syn_pos):
            ai -= 1
        a_center, p, voiced = ana_marks[ai]
        half = p
        g_len = 2 * half

        a_lo = a_center - half
        a_hi = a_center + half
        s_center = int(round(syn_pos))
        s_lo = s_center - half
        s_hi = s_center + half

        # Extract analysis grain with zero-padding at boundaries
        grain = np.zeros(g_len, dtype=np.float64)
        va0 = max(0, a_lo)
        va1 = min(n, a_hi)
        if va1 > va0:
            grain[va0 - a_lo : va1 - a_lo] = mono[va0:va1]

        hann = np.hanning(g_len)
        w_grain = grain * hann

        vs0 = max(0, s_lo)
        vs1 = min(n, s_hi)
        if vs1 > vs0:
            out[vs0:vs1] += w_grain[vs0 - s_lo : vs1 - s_lo]
            win_sum[vs0:vs1] += hann[vs0 - s_lo : vs1 - s_lo]

        step = (p * ratio) if voiced else float(p)
        syn_pos += max(16.0, step)

    mask = win_sum > 1e-4
    out[mask] /= win_sum[mask]
    return out


def apply_ribbon_mic_eq(
    mono: np.ndarray,
    mic_distance_cm: float = 18.0,
    sr: int = SAMPLE_RATE,
    hpf_hz: float | None = None,
    lpf_hz: float | None = None,
) -> np.ndarray:
    """Physics-Derived 3-Biquad Figure-8 Ribbon-Mic EQ Chain (RCA 44-BX / Coles 4038).

    Stage 1: Butterworth HPF (110 Hz default, 165 Hz off-mic, or character override)
    Stage 2: 190 Hz spherical-wave virtual-distance proximity peaking lift (Q = 0.68)
    Stage 3: Bessel-damped LPF (Q = 0.5774, zero ringing; 7350 Hz close, 4350 Hz off-mic, or character override)
    """
    eff_hpf = hpf_hz if hpf_hz is not None else (165.0 if mic_distance_cm >= 38.0 else 110.0)
    eff_lpf = lpf_hz if lpf_hz is not None else (4350.0 if mic_distance_cm >= 38.0 else 7350.0)

    # Stage 1: Butterworth HPF
    w1 = 2.0 * np.pi * eff_hpf / sr
    c1, s1 = np.cos(w1), np.sin(w1)
    al1 = s1 / (2.0 * 0.70710678)
    a0_1 = 1.0 + al1
    sos1 = np.array(
        [[(1 + c1) / 2 / a0_1, -(1 + c1) / a0_1, (1 + c1) / 2 / a0_1, 1.0, (-2 * c1) / a0_1, (1 - al1) / a0_1]]
    )

    # Stage 2: Spherical-wave figure-8 proximity lift @ 190 Hz relative to 60 cm ref
    r_m = float(np.clip(mic_distance_cm, 12.0, 60.0)) / 100.0
    k_190 = 2.0 * np.pi * 190.0 / 343.0
    prox_raw_db = 10.0 * np.log10((1.0 + 1.0 / ((k_190 * r_m) ** 2)) / (1.0 + 1.0 / ((k_190 * 0.60) ** 2)))
    prox_gain_db = float(np.clip(0.56 * prox_raw_db, 0.0, 4.5))
    a_lin = 10.0 ** (prox_gain_db / 40.0)
    w2 = 2.0 * np.pi * 190.0 / sr
    c2, s2 = np.cos(w2), np.sin(w2)
    al2 = s2 / (2.0 * 0.68)
    a0_2 = 1.0 + al2 / a_lin
    sos2 = np.array(
        [[(1 + al2 * a_lin) / a0_2, (-2 * c2) / a0_2, (1 - al2 * a_lin) / a0_2, 1.0, (-2 * c2) / a0_2, (1 - al2 / a_lin) / a0_2]]
    )

    # Stage 3: Bessel-damped high-frequency ribbon / air-absorption rolloff
    w3 = 2.0 * np.pi * eff_lpf / sr
    c3, s3 = np.cos(w3), np.sin(w3)
    al3 = s3 / (2.0 * 0.57735027)
    a0_3 = 1.0 + al3
    sos3 = np.array(
        [[(1 - c3) / 2 / a0_3, (1 - c3) / a0_3, (1 - c3) / 2 / a0_3, 1.0, (-2 * c3) / a0_3, (1 - al3) / a0_3]]
    )

    return sosfilt(np.vstack([sos1, sos2, sos3]), mono)


def stage_active_speech_lufs(
    mono: np.ndarray,
    target_lufs: float,
    ceiling_dbfs: float = -1.0,
    sr: int = SAMPLE_RATE,
) -> tuple[np.ndarray, float, float]:
    """Sub-400 ms Active-Speech K-weighted VAD LUFS Staging + -1.0 dBTP ceiling.

    Uses standard 400 ms BS.1770-4 blocks for >=500 ms clips, and switches automatically
    to 20 ms active-speech VAD sub-blocks (-25 dB relative to peak sub-block) for brief
    emotes (<500 ms) so short 'Mm-hmm!' / 'Yeah!' cues never over-boost by +2.8 LU!
    """
    if len(mono) == 0 or float(np.max(np.abs(mono))) < 1e-7:
        return mono.copy(), -70.0, -70.0

    # K-weighting approximation
    hp = butter(2, 38.0, btype="highpass", fs=sr, output="sos")
    hi = butter(2, 1500.0, btype="highpass", fs=sr, output="sos")
    s_hp = sosfilt(hp, mono)
    k_sig = s_hp + 0.58 * sosfilt(hi, s_hp)

    dur_sec = len(mono) / sr
    if dur_sec >= 0.50:
        blk = int(round(0.400 * sr))
        hop = int(round(0.100 * sr))
        zs = [
            float(np.mean(k_sig[i : i + blk] ** 2))
            for i in range(0, max(1, len(k_sig) - blk + 1), hop)
        ]
        zs = [z for z in zs if z > 0 and (-0.691 + 10.0 * np.log10(z)) > -70.0]
        mean_z = float(np.mean(zs)) if zs else float(np.mean(k_sig ** 2))
        rel = mean_z * 0.1
        gated = [z for z in zs if z >= rel]
        final_z = float(np.mean(gated)) if gated else mean_z
    else:
        # Active-speech 20 ms VAD gate (-25 dB below peak 20 ms frame)
        blk = max(16, int(round(0.020 * sr)))
        hop = max(8, int(round(0.010 * sr)))
        zs = [
            float(np.mean(k_sig[i : i + blk] ** 2))
            for i in range(0, max(1, len(k_sig) - blk + 1), hop)
        ]
        max_z = max(zs) if zs else float(np.mean(k_sig ** 2))
        thresh = max_z * (10.0 ** (-25.0 / 10.0))
        active = [z for z in zs if z >= thresh]
        final_z = float(np.mean(active)) if active else max_z

    # Mono equal-power panned to stereo has total energy = mono_energy (gL^2 + gR^2 = 1)
    cur_lufs = float(-0.691 + 10.0 * np.log10(max(final_z, 1e-12)))
    gain_db = float(np.clip(target_lufs - cur_lufs, -24.0, 24.0))
    staged = mono * (10.0 ** (gain_db / 20.0))

    ceil_lin = 10.0 ** (ceiling_dbfs / 20.0)
    pk = float(np.max(np.abs(staged)))
    if pk > ceil_lin:
        staged *= ceil_lin / pk
        pk = ceil_lin

    staged_lufs = cur_lufs + 20.0 * np.log10(max(1e-9, float(np.max(np.abs(staged))) / max(1e-9, float(np.max(np.abs(mono))))))
    peak_db = float(20.0 * np.log10(max(pk, 1e-12)))
    return staged, round(staged_lufs, 2), round(peak_db, 2)


def equal_power_pan(mono: np.ndarray, pan_deg: float = 0.0) -> np.ndarray:
    """Equal-power mono-to-stereo panner preserving exact BS.1770-4 LUFS parity."""
    norm = float(np.clip(pan_deg / 45.0, -1.0, 1.0))
    theta = (norm + 1.0) * (np.pi / 4.0)
    out = np.empty((len(mono), 2), dtype=np.float64)
    out[:, 0] = mono * float(np.cos(theta))
    out[:, 1] = mono * float(np.sin(theta))
    return out


class JazzVocalSynthesizer:
    """CPU-only Kokoro-82M jazz vocal synthesizer & 4-pillar Musical Prosody conditioner."""

    def __init__(self, model_path: Path | None = None, voices_path: Path | None = None) -> None:
        os.environ.setdefault("ONNX_PROVIDER", "CPUExecutionProvider")
        try:
            from kokoro_onnx import Kokoro
        except ImportError as exc:
            raise ImportError(
                "kokoro-onnx is required for vocal synthesis. "
                'Install it with `pip install -e ".[vocals]"` (or `uv pip install -e ".[vocals]"`), '
                "or pass `--no-vocals` to render instrumental masters without Kokoro."
            ) from exc

        m_path, v_path = default_kokoro_paths()
        self.model_path = model_path or m_path
        self.voices_path = voices_path or v_path
        self.kokoro = Kokoro(str(self.model_path), str(self.voices_path))

    def _blended_voice_style(self, blend: Sequence[tuple[str, float]]) -> np.ndarray | str:
        if len(blend) == 1 and abs(blend[0][1] - 1.0) < 1e-6:
            return blend[0][0]
        acc = None
        w_sum = 0.0
        for name, weight in blend:
            vec = np.asarray(self.kokoro.get_voice_style(name), dtype=np.float32)
            acc = vec * weight if acc is None else (acc + vec * weight)
            w_sum += weight
        assert acc is not None
        return (acc / max(1e-6, w_sum)).astype(np.float32)

    def _sanitize_for_kokoro(self, text: str) -> str:
        """Normalize colloquial interjections, local Crescent City toponyms, & ellipses for espeak-ng G2P."""
        import re
        cleaned = re.sub(r"\b[Mm]m-hmm\b", "Yeah", text)
        cleaned = re.sub(r"\b[Mm]{2,}\b", "Oh", cleaned)
        cleaned = re.sub(r"\b[Uu]h-huh\b", "Yeah", cleaned)
        cleaned = re.sub(r"\bNew Orleans\b", "New Orlins", cleaned, flags=re.IGNORECASE)
        cleaned = cleaned.replace("...", ", ")
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    def synthesize_cue(
        self,
        cue: VocalCueSpec,
        solo_intervals_sec: Sequence[tuple[float, float]],
        bpm: float,
        k_swing: float = 0.75,
        sr: int = SAMPLE_RATE,
    ) -> tuple[np.ndarray, VocalCueReceipt] | None:
        """Synthesize, pitch-center, ribbon-EQ, and schedule a cue inside a Void-MLU rest gap.

        Returns `(stereo_clip_44k, receipt)` if a collision-free Void-MLU slot exists in
        `[cue.target_window_start_sec, cue.target_window_end_sec]`, or `None` if crowded.
        """
        char_rec = resolve_character_voice(cue.archetype)
        voice_arg = self._blended_voice_style(char_rec.voices)

        safe_text = self._sanitize_for_kokoro(cue.text)
        raw_24k, raw_sr = self.kokoro.create(
            safe_text,
            voice=voice_arg,
            speed=char_rec.speed,
            lang="en-us",
        )
        mono_24k = np.asarray(raw_24k, dtype=np.float64)
        # Polyphase sinc upsample 24,000 -> 44,100 Hz (exact ratio 147 / 80)
        if raw_sr != sr:
            from math import gcd
            g = gcd(sr, int(raw_sr))
            mono = resample_poly(mono_24k, sr // g, int(raw_sr) // g)
        else:
            mono = mono_24k

        # Pillar 1A: Trim leading silence & measure 4-step Acoustic P-Center Pre-Roll
        onset_ms, pcenter_ms, preroll_ms, trimmed = estimate_pcenter_preroll(mono, sr=sr)

        # Pillar 2: YIN CMNDF Voiced Median F0 + TD-PSOLA Formant-Preserving Harmonic Centering
        frame_t, f0_track, med_hz = yin_pitch_track(trimmed, sr=sr)
        target_hz, shift_st = resolve_harmonic_pitch_shift(
            median_hz=med_hz,
            chord_root_pc=cue.chord_root_pc,
            chord_quality=cue.chord_quality,
            eta=char_rec.eta,
            max_shift_st=char_rec.max_shift_st,
            strict_root_fifth=char_rec.strict_root_fifth,
        )
        centered = td_psola_pitch_shift(trimmed, frame_t, f0_track, shift_st, sr=sr)

        # Pillar 4: 3-Biquad Figure-8 Ribbon-Mic EQ + Sub-400 ms Active-Speech VAD LUFS
        ribbon = apply_ribbon_mic_eq(
            centered,
            mic_distance_cm=char_rec.mic_distance_cm,
            sr=sr,
            hpf_hz=char_rec.hpf_hz,
            lpf_hz=char_rec.lpf_hz,
        )
        staged, staged_lufs, peak_db = stage_active_speech_lufs(
            ribbon, target_lufs=char_rec.target_lufs, ceiling_dbfs=-1.2, sr=sr
        )
        stereo_clip = equal_power_pan(staged, pan_deg=char_rec.pan_deg)
        clip_dur = len(staged) / sr

        # Pillar 1B: Find optimal Void-MLU Rest-Gap slot inside requested target window
        win_lo = cue.target_window_start_sec
        win_hi = cue.target_window_end_sec
        pre_guard = 0.150
        post_guard = 0.250

        # Merge active soloist intervals inside [win_lo - 1, win_hi + 1]
        busy = sorted(
            [(s, e) for s, e in solo_intervals_sec if e >= win_lo - 0.5 and s <= win_hi + 0.5]
        )
        merged: list[tuple[float, float]] = []
        for s, e in busy:
            if merged and s <= merged[-1][1] + 0.02:
                merged[-1] = (merged[-1][0], max(merged[-1][1], e))
            else:
                merged.append((s, e))

        # Collect open gaps inside [win_lo, win_hi]
        gaps: list[tuple[float, float]] = []
        cur = win_lo
        for s, e in merged:
            if s > cur:
                gaps.append((cur, min(win_hi, s)))
            cur = max(cur, e)
        if cur < win_hi:
            gaps.append((cur, win_hi))

        beat_sec = 60.0 / bpm
        sr_grid = max(1.0, -0.01 * bpm + 4.1019)
        dt_off = k_swing * (0.5 * beat_sec) * ((sr_grid - 1.0) / (sr_grid + 1.0))
        base_lag = max(0.0, (-0.0536 * bpm + 23.3) / 1000.0) * char_rec.layback_mult
        preroll_sec = preroll_ms / 1000.0

        best_anchor: float | None = None
        best_score = -1e9
        for g_start, g_end in gaps:
            safe_lo = g_start + (0.0 if g_start <= 0.1 else pre_guard)
            safe_hi = g_end - post_guard
            if (safe_hi - safe_lo) < clip_dur:
                continue

            # Test eighth-note beat anchors inside this Void-MLU gap
            first_eighth = int(np.floor(safe_lo / (0.5 * beat_sec)))
            last_eighth = int(np.ceil(safe_hi / (0.5 * beat_sec)))
            for idx8 in range(first_eighth, last_eighth + 1):
                is_odd = (idx8 % 2) == 1
                beat_idx = idx8 // 2
                in_bar_8 = idx8 % 8
                nom_t = (beat_idx * beat_sec) + (0.5 * beat_sec + dt_off if is_odd else base_lag)
                wav_start = nom_t - preroll_sec
                wav_end = wav_start + clip_dur
                if wav_start < safe_lo or wav_end > safe_hi:
                    continue

                # Character/role metrical subdivision preference
                if char_rec.id in ("ray-wood",):
                    m_score = {6: 1.0, 7: 0.98, 3: 0.85}.get(in_bar_8, 0.45)
                elif char_rec.id in ("keith-breath",):
                    m_score = {7: 1.0, 3: 0.92, 0: 0.85, 4: 0.85}.get(in_bar_8, 0.55)
                else:
                    m_score = {2: 1.0, 4: 0.95, 0: 0.85, 3: 0.80}.get(in_bar_8, 0.5)
                # Prefer comfortable clearance inside the gap
                clearance = min(wav_start - safe_lo, safe_hi - wav_end)
                score = m_score + 0.25 * min(1.5, clearance)
                if score > best_score:
                    best_score = score
                    best_anchor = nom_t

        if best_anchor is None:
            return None

        wav_start_sec = max(0.0, best_anchor - preroll_sec)
        receipt = VocalCueReceipt(
            cue_id=cue.cue_id,
            archetype=cue.archetype,
            text=cue.text,
            anchor_sec=round(best_anchor, 3),
            wav_start_sec=round(wav_start_sec, 3),
            wav_end_sec=round(wav_start_sec + clip_dur, 3),
            duration_sec=round(clip_dur, 3),
            onset_ms=onset_ms,
            pcenter_ms=pcenter_ms,
            preroll_ms=preroll_ms,
            voiced_median_hz_before=round(med_hz, 2),
            target_pitch_hz=target_hz,
            applied_shift_st=shift_st,
            staged_lufs=staged_lufs,
            peak_dbfs=peak_db,
            predelay_ms=char_rec.predelay_ms,
            duck_comp_db=char_rec.duck_comp_db,
            character_id=char_rec.id,
            character_name=char_rec.name,
            role=char_rec.role,
            mic_mode=char_rec.mic_mode,
        )
        return stereo_clip, receipt


# ─── White-Box SVS v4.1 Laws (Dogfood-Lab Vocal Monograph II) ───────────────


@dataclass(frozen=True)
class WhiteBoxSvsSpec:
    """Verified single-stage 44.1 kHz SemBridge White-Box v4.1 numerical & biomechanical invariants."""

    engine: str = "ASLP-lab/SemBridge"
    license: str = "Apache-2.0"
    sample_rate_hz: int = SAMPLE_RATE
    patch_duration_sec: float = 0.080
    context_patches: int = 2
    min_silent_tail_patches: int = 3  # Law I: M_tail = 3 > C_ctx = 2 (240 ms > 160 ms)
    max_tail_dbfs: float = -80.0
    spherical_latent_dim: int = 64
    ode_solver: str = "fp32_explicit_midpoint_rk2"  # Law II: eliminates BF16 Euler mantissa parity
    flow_steps: int = 14
    tikhonov_cfg_lambda: float = 6.4  # 0.1 * D
    cfg_zero_clamp: tuple[float, float] = (0.65, 1.20)
    pre_append_stop_head: bool = True  # Law V
    max_new_patches_ratio: float = 1.20
    whole_word_slur_note_type: int = 3  # Law VI: eliminates BPE sub-word G2P corruption
    phrase3_only_breath_rel_db: float = -43.5
    rms_tilt_corridor: tuple[float, float] = (0.45, 0.72)  # Law VII


WHITEBOX_SEMBRIDGE_V4_1_SPEC = WhiteBoxSvsSpec()


def _peaking_biquad_sos(freq_hz: float, gain_db: float, q: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    a = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * np.pi * freq_hz / float(sr)
    cw, sw = float(np.cos(w0)), float(np.sin(w0))
    alpha = sw / (2.0 * max(0.05, q))
    b0, b1, b2 = 1.0 + alpha * a, -2.0 * cw, 1.0 - alpha * a
    a0, a1, a2 = 1.0 + alpha / a, -2.0 * cw, 1.0 - alpha / a
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def verify_whitebox_svs_boundary_hygiene(
    prompt_mono: np.ndarray,
    sr: int = SAMPLE_RATE,
    breath_templates: Sequence[np.ndarray] | None = None,
    spec: WhiteBoxSvsSpec = WHITEBOX_SEMBRIDGE_V4_1_SPEC,
) -> dict[str, object]:
    """Verify Law I (silent KV-cache prompt tail guard >= 240 ms & 0.0% voiced breath templates)."""
    tail_samples = int(round(spec.min_silent_tail_patches * spec.patch_duration_sec * sr))
    issues: list[str] = []
    if len(prompt_mono) < tail_samples * 2:
        issues.append("PROMPT_TOO_SHORT")
        tail_dbfs = 0.0
    else:
        tail = np.asarray(prompt_mono[-tail_samples:], dtype=np.float64)
        tail_rms = float(np.sqrt(np.mean(tail * tail) + 1e-18))
        tail_dbfs = 20.0 * float(np.log10(tail_rms))
        if tail_dbfs > spec.max_tail_dbfs:
            issues.append(f"PROMPT_TAIL_NOT_SILENT ({tail_dbfs:.1f} dBFS > {spec.max_tail_dbfs:.1f} dBFS)")

    voiced_breaths = 0
    if breath_templates:
        for bi, b_wav in enumerate(breath_templates):
            _, f0_tr, _ = yin_pitch_track(np.asarray(b_wav, dtype=np.float64), sr=sr, fmin=75.0, fmax=520.0)
            if np.any(f0_tr > 75.0):
                voiced_breaths += 1
                issues.append(f"VOICED_BREATH_TEMPLATE_{bi}")

    return {
        "ok": len(issues) == 0,
        "tail_samples": tail_samples,
        "tail_dbfs": round(tail_dbfs, 2),
        "voiced_breath_count": voiced_breaths,
        "issues": issues,
    }


def apply_zero_phase_envelope_coupled_tilt(
    vocal_mono: np.ndarray,
    sr: int = SAMPLE_RATE,
) -> tuple[np.ndarray, float]:
    """Apply Law VII: Zero-phase (`sosfiltfilt`) dual-path RMS <-> Spectral Tilt coupling with consonant bypass.

    Returns (shaped_mono_float32, measured_rms_alpha_corr).
    """
    x = np.asarray(vocal_mono, dtype=np.float64)
    n = len(x)
    if n < int(0.15 * sr):
        return x.astype(np.float32), 0.0

    nyq = 0.5 * sr
    v_hp = sosfiltfilt(butter(2, 95.0 / nyq, btype="highpass", output="sos"), x)

    # Zero-phase forward-backward shelves (phi(omega) === 0 across both paths -> zero phase-comb notch!)
    p_warm = sosfiltfilt(_peaking_biquad_sos(235.0, +0.8, 0.85, sr), v_hp)
    p_warm = sosfiltfilt(_peaking_biquad_sos(3150.0, -2.4, 0.78, sr), p_warm)
    p_warm = sosfiltfilt(butter(1, min(11200.0, 0.48 * sr) / nyq, btype="lowpass", output="sos"), p_warm)

    p_bright = sosfiltfilt(_peaking_biquad_sos(2850.0, +0.8, 1.10, sr), v_hp)
    p_bright = sosfiltfilt(_peaking_biquad_sos(4450.0, -0.9, 1.10, sr), p_bright)

    hop = max(1, int(round(0.010 * sr)))
    nf = max(1, n // hop)
    v_band = sosfiltfilt(butter(2, [280.0 / nyq, 3000.0 / nyq], btype="bandpass", output="sos"), v_hp)
    v_rms = np.sqrt(np.mean(v_band[: nf * hop].reshape(nf, hop) ** 2, axis=1) + 1e-16)
    act = v_rms[v_rms > float(np.max(v_rms)) * 0.06]
    p95 = float(np.percentile(act, 95)) if len(act) else 0.05
    v_rel_db = 20.0 * np.log10(v_rms / max(1e-9, p95) + 1e-9)
    w_loud = np.clip((v_rel_db + 15.0) / 15.5, 0.04, 0.92)

    if sr > 10_000:
        fric = sosfiltfilt(butter(2, [4200.0 / nyq, min(12000.0, 0.48 * sr) / nyq], btype="bandpass", output="sos"), v_hp)
        f_rms = np.sqrt(np.mean(fric[: nf * hop].reshape(nf, hop) ** 2, axis=1) + 1e-16)
        is_cons = (20.0 * np.log10(f_rms / np.maximum(1e-7, v_rms) + 1e-9) > -15.5) & (f_rms > p95 * 0.008)
        w_10ms = np.where(is_cons, np.maximum(w_loud, 0.95), w_loud)
    else:
        w_10ms = w_loud

    w_sm = np.convolve(w_10ms, np.array([0.2, 0.6, 0.2]), mode="same")
    w_samp = np.interp(np.arange(n), np.arange(nf) * hop, w_sm)
    y = (1.0 - w_samp) * p_warm + w_samp * p_bright

    # Measure achieved RMS <-> Tilt alpha correlation across active frames
    lo_b = sosfiltfilt(butter(2, [80.0 / nyq, 1000.0 / nyq], btype="bandpass", output="sos"), y)
    hi_b = sosfiltfilt(butter(2, [1000.0 / nyq, min(5000.0, 0.46 * sr) / nyq], btype="bandpass", output="sos"), y)
    lo_db = 10.0 * np.log10(np.mean(lo_b[: nf * hop].reshape(nf, hop) ** 2, axis=1) + 1e-16)
    hi_db = 10.0 * np.log10(np.mean(hi_b[: nf * hop].reshape(nf, hop) ** 2, axis=1) + 1e-16)
    alpha = hi_db - lo_db
    mask = v_rel_db > -22.0
    r_val = float(np.corrcoef(v_rel_db[mask], alpha[mask])[0, 1]) if int(np.sum(mask)) >= 5 else 0.0
    if not np.isfinite(r_val):
        r_val = 0.0
    return y.astype(np.float32), round(r_val, 3)
