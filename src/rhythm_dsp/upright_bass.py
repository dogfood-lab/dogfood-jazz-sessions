"""Acoustic pizzicato upright double bass synthesizer (44.1 kHz stereo).

Uses a fractional-delay Karplus-Strong plucked waveguide string coupled to
a warm fundamental reinforcement core and double-bass wooden body resonators:
- Finger-flesh pluck excitation (warm low-passed impulse + brief fingerboard wood tap)
- Fractional-delay waveguide string with realistic gut/nylon high-frequency damping
- Subtle pluck pitch stretch/droop (+10..+18 cents settling over ~38 ms)
- Double-bass body resonances (Helmholtz f-hole air mode ~68 Hz, spruce top ~195 Hz,
  warm maple back/bridge definition ~420 Hz) with ribbon-mic high rolloff
- Natural acoustic decay and monophonic finger-damping between walking notes
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
from scipy.signal import butter, sosfilt


SAMPLE_RATE = 44_100


@dataclass(frozen=True)
class BassNote:
    """Single upright bass note event in seconds."""

    start_sec: float
    duration_sec: float
    midi: int
    velocity: int  # 1..127


def _midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def _peaking_biquad(sr: int, freq: float, q: float, gain_db: float) -> np.ndarray:
    a_lin = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * np.pi * freq / sr
    alpha = np.sin(w0) / (2.0 * q)
    cos_w0 = np.cos(w0)
    b0 = 1.0 + alpha * a_lin
    b1 = -2.0 * cos_w0
    b2 = 1.0 - alpha * a_lin
    a0 = 1.0 + alpha / a_lin
    a1 = -2.0 * cos_w0
    a2 = 1.0 - alpha / a_lin
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def _waveguide_pluck(
    f0: float,
    n_samples: int,
    vel_norm: float,
    sr: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Block-vectorized damped Karplus-Strong double-bass string waveguide."""
    period = sr / max(32.0, f0)
    # Integer delay + linear fractional interpolation inside the loop
    d_int = max(8, int(np.floor(period)))
    frac = period - d_int

    # Build a warm finger-flesh pluck excitation (1 string period long):
    # soft half-sine displacement + lowpass-filtered organic noise (no harsh buzz!)
    u = np.arange(d_int + 1, dtype=np.float64) / d_int
    # Asymmetric triangular/rounded pluck displacement (~1/5 from bridge/fingerboard)
    pluck_shape = np.sin(np.pi * u) + 0.35 * np.sin(2.0 * np.pi * u)
    noise = rng.standard_normal(d_int + 1)
    exc_lp = butter(2, 340.0 + 520.0 * vel_norm, btype="lowpass", fs=sr, output="sos")
    warm_noise = sosfilt(exc_lp, noise)
    warm_noise /= max(1e-6, float(np.std(warm_noise)))
    init_wave = 0.62 * pluck_shape + (0.42 + 0.28 * vel_norm) * warm_noise
    init_wave -= np.mean(init_wave)
    # Apply pluck-position comb zero to remove overly boxy harmonics
    comb_shift = max(1, int(round(0.22 * d_int)))
    init_wave = init_wave - 0.55 * np.roll(init_wave, comb_shift)

    # Loop damping: gut/steel upright strings damp highs quickly while keeping low warmth
    # Per-period decay factor targets ~0.75-1.15 s fundamental decay
    target_tau = (0.72 + 0.38 * vel_norm) * np.clip((73.4 / max(41.0, f0)) ** 0.4, 0.72, 1.35)
    g_loop = float(np.exp(-(period / sr) / target_tau))
    # One-pole bridge damping coefficient (higher = darker/woodier gut string)
    damp = 0.44 - 0.12 * vel_norm

    out = np.zeros(n_samples, dtype=np.float64)
    buf = init_wave.copy()  # length d_int + 1
    out[: min(n_samples, d_int)] = buf[: min(n_samples, d_int)]

    pos = d_int
    # Iterate one string period at a time using vectorized NumPy operations
    while pos < n_samples:
        # Fractional-delay sample lookup from previous period buffer
        shifted = (1.0 - frac) * buf[:-1] + frac * buf[1:]
        # Bridge lowpass smoothing (circular 3-tap symmetric kernel for zero phase drift)
        prev_s = np.roll(shifted, 1)
        next_s = np.roll(shifted, -1)
        filtered = (1.0 - damp) * shifted + (0.5 * damp) * (prev_s + next_s)
        next_period = g_loop * filtered

        take = min(d_int, n_samples - pos)
        out[pos : pos + take] = next_period[:take]
        # Carry wrap sample for fractional interpolation on the next period
        buf = np.empty(d_int + 1, dtype=np.float64)
        buf[:-1] = next_period
        buf[-1] = next_period[0]
        pos += d_int

    return out


def _synth_single_pluck(
    midi: int,
    velocity: int,
    duration_sec: float,
    sr: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Synthesize a single acoustic pizzicato double-bass pluck (mono float64)."""
    vel_norm = float(np.clip(velocity / 127.0, 0.14, 1.0))
    detune_cents = float(rng.normal(0.0, 1.8))
    f0 = _midi_to_hz(midi + detune_cents / 100.0)

    release_sec = 0.085 if duration_sec >= 0.45 else 0.055
    total_sec = max(0.16, duration_sec + release_sec)
    n_samples = int(round(total_sec * sr))
    t = np.arange(n_samples, dtype=np.float64) / sr

    # 1. Organic Karplus-Strong waveguide string core
    wg = _waveguide_pluck(f0, n_samples, vel_norm, sr, rng)
    wg_peak = float(np.max(np.abs(wg))) if len(wg) else 1.0
    if wg_peak > 1e-9:
        wg /= wg_peak

    # 2. Warm fundamental + 2nd-harmonic wood-chest reinforcement with pluck pitch droop
    #    (gives authentic thick-string pitch settle & solid sub-100 Hz anchor)
    droop_cents = (11.0 + 11.0 * vel_norm) * (73.4 / max(41.0, min(140.0, f0))) ** 0.3
    freq_mult = 2.0 ** ((droop_cents * np.exp(-t / 0.036)) / 1200.0)
    phase = 2.0 * np.pi * np.cumsum(f0 * freq_mult) / sr
    fund_tau = (0.78 + 0.42 * vel_norm) * np.clip((73.4 / max(41.0, f0)) ** 0.4, 0.72, 1.35)
    chest = (
        0.72 * np.exp(-t / fund_tau) * np.sin(phase)
        + 0.30 * np.exp(-t / (fund_tau * 0.42)) * np.sin(2.0 * phase + 0.25)
    )

    # 3. Ebony fingerboard pluck click + fleshy finger-release thump (the acoustic cue!)
    raw = rng.standard_normal(n_samples)
    finger_bp = butter(2, [380.0, 1650.0], btype="bandpass", fs=sr, output="sos")
    finger = sosfilt(finger_bp, raw) * np.exp(-t / 0.0085) * (1.0 - np.exp(-t / 0.0014))
    # Warm spruce body knock (~140-185 Hz resonant thud on pluck onset)
    wood_knock = (
        np.sin(2.0 * np.pi * (155.0 + 20.0 * vel_norm) * t)
        * np.exp(-t / 0.016)
        * (1.0 - np.exp(-t / 0.002))
    )

    sig = (
        0.56 * wg
        + 0.52 * chest
        + (0.16 * vel_norm) * finger
        + (0.18 * vel_norm) * wood_knock
    )

    # Acoustic attack bloom: soft 6 ms finger pull-release (zero digital click)
    atk_n = max(10, int(round((0.0055 + 0.003 * (1.0 - vel_norm)) * sr)))
    sig[:atk_n] *= 0.5 * (1.0 - np.cos(np.pi * np.arange(atk_n) / atk_n))

    # Natural acoustic envelope shaping so notes bloom and decay like real pizzicato
    nat_decay = 0.22 + 0.78 * np.exp(-t / (0.85 + 0.45 * vel_norm))
    sig *= nat_decay

    # Note-off finger damping + quiet left-hand string stop thud
    note_off_idx = min(n_samples - 1, max(atk_n, int(round(duration_sec * sr))))
    rel_len = n_samples - note_off_idx
    if rel_len > 4:
        rel_curve = np.exp(-5.2 * np.arange(rel_len, dtype=np.float64) / rel_len)
        rel_curve *= np.linspace(1.0, 0.0, rel_len)
        sig[note_off_idx:] *= rel_curve

        mute_len = min(rel_len, int(0.018 * sr))
        t_m = np.arange(mute_len, dtype=np.float64) / sr
        sig[note_off_idx : note_off_idx + mute_len] += (
            0.038 * vel_norm * np.exp(-t_m / 0.0055) * np.sin(2.0 * np.pi * 120.0 * t_m)
        )

    # Vintage ribbon-mic warmth: velvety Paul Chambers gut-string rolloff
    lpf_hz = 480.0 + 720.0 * (vel_norm ** 1.1)
    lpf_sos = butter(2, lpf_hz, btype="lowpass", fs=sr, output="sos")
    sig = sosfilt(lpf_sos, sig)

    gain = 0.30 + 0.70 * (vel_norm ** 1.2)
    return sig * gain


def render_upright_bass(
    notes: Iterable[BassNote],
    total_duration_sec: float,
    sr: int = SAMPLE_RATE,
    seed: int = 20261214,
    pan: float = -0.16,
) -> np.ndarray:
    """Render BassNote events to warm woody stereo upright bass [N, 2]."""
    sorted_notes = sorted(notes, key=lambda n: (n.start_sec, n.midi))
    n_total = max(1, int(round(total_duration_sec * sr)))
    mono = np.zeros(n_total, dtype=np.float64)
    rng = np.random.default_rng(seed)

    for idx, note in enumerate(sorted_notes):
        start_idx = max(0, int(round(note.start_sec * sr)))
        if start_idx >= n_total:
            continue

        eff_dur = note.duration_sec
        if idx + 1 < len(sorted_notes):
            gap = sorted_notes[idx + 1].start_sec - note.start_sec
            if gap > 0.02:
                eff_dur = min(eff_dur, gap + 0.012)

        pluck = _synth_single_pluck(
            midi=note.midi,
            velocity=note.velocity,
            duration_sec=eff_dur,
            sr=sr,
            rng=rng,
        )
        end_idx = min(n_total, start_idx + len(pluck))
        mono[start_idx:end_idx] += pluck[: end_idx - start_idx]

    # Shared double-bass wooden body cabinet & ribbon-mic EQ
    hpf = butter(2, 34.0, btype="highpass", fs=sr, output="sos")
    body_a0 = _peaking_biquad(sr, freq=68.0, q=2.6, gain_db=3.5)    # F-hole Helmholtz bloom
    body_t1 = _peaking_biquad(sr, freq=195.0, q=2.4, gain_db=3.6)   # Spruce top-plate wood
    box_cut = _peaking_biquad(sr, freq=340.0, q=2.0, gain_db=-2.8)  # De-boxify
    wood_def = _peaking_biquad(sr, freq=680.0, q=1.8, gain_db=2.2)  # Ebony fingerboard snap
    body_sos = np.vstack([hpf, body_a0, body_t1, box_cut, wood_def])
    mono = sosfilt(body_sos, mono)

    peak = float(np.max(np.abs(mono))) if len(mono) else 0.0
    if peak > 1e-9:
        mono = mono * (0.50 / peak)

    # Keep sub < 130 Hz mono-centered, pan upper wood gently
    sub_sos = butter(2, 130.0, btype="lowpass", fs=sr, output="sos")
    sub = sosfilt(sub_sos, mono)
    upper = mono - sub

    theta = (np.clip(pan, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    stereo = np.empty((n_total, 2), dtype=np.float64)
    stereo[:, 0] = 0.7071 * sub + float(np.cos(theta)) * upper
    stereo[:, 1] = 0.7071 * sub + float(np.sin(theta)) * upper
    return stereo
