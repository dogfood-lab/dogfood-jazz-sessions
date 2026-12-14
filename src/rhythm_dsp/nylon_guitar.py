"""Spanish classical nylon-string guitar synthesizer (44.1 kHz stereo).

Built for Session 003 ('Salt Air & Nylon', 108 BPM Euclidean Bossa Nova):
- Physical Fletcher-Rossing plucked nylon-string modal synthesis across E2..C6
  (silver-wound bass strings E2-D3 vs. clear monofilament nylon G3-E5)
- Rosette pluck-point comb sin(k*pi*beta), finite finger-pad width sinc(k*w),
  nylon stiffness inharmonicity sqrt(1 + B*k^2), and viscoelastic per-harmonic
  two-polarization bridge decay (immediate natural pluck envelope, never organ-gated)
- Thumb + i-m-a Bossa Nova batida micro-roll across simultaneous chord voicings
- Spanish cedar/spruce classical body formants (98 Hz Helmholtz air, 204 Hz soundboard)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
from scipy.signal import butter, sosfilt


SAMPLE_RATE = 44_100


@dataclass(frozen=True)
class GuitarNote:
    """Single classical nylon guitar note event in seconds."""

    start_sec: float
    duration_sec: float
    midi: int
    velocity: int  # 1..127
    is_lead: bool = False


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


def _synth_nylon_pluck(
    midi: int,
    velocity: int,
    ring_sec: float,
    is_lead: bool,
    sr: int,
    rng: np.random.Generator,
) -> np.ndarray:
    vel = float(np.clip(velocity / 127.0, 0.14, 1.0))
    detune_cents = float(rng.normal(0.0, 0.9))
    f0 = _midi_to_hz(midi + detune_cents / 100.0)

    is_wound_bass = midi < 55  # E2, A2, D3 wound silver-copper vs G3, B3, E4 clear nylon
    # Natural string decay constant tau_0 scales smoothly from warm bass (~1.55 s) to singing treble (~0.82 s)
    pitch_scale = float(np.clip((196.0 / max(75.0, f0)) ** 0.42, 0.52, 1.48))
    tau0 = (1.28 if is_lead else 1.12) * (0.85 + 0.30 * vel) * pitch_scale

    # Let string decay naturally across ring_sec + soft finger release tail
    rel_tail = 0.24 if is_lead else 0.32
    total_sec = float(np.clip(ring_sec + rel_tail, 0.24, 3.20))
    n_samples = int(round(total_sec * sr))
    t = np.arange(n_samples, dtype=np.float64) / sr

    # Modal partials up to 10.5 kHz (max 26 harmonics)
    max_k = min(26, max(4, int(10500.0 // max(60.0, f0))))
    ks = np.arange(1, max_k + 1, dtype=np.float64)

    # Bridge driving-force physics (F_k ~ k * displacement_k ~ sin(k*pi*beta) / k^0.78):
    # Harmonics 2, 3, 4 are rich & present on a real cedar-top nylon guitar!
    beta = float(np.clip((0.165 if is_lead else 0.215) + rng.normal(0.0, 0.008), 0.12, 0.28))
    finger_w = (0.016 - 0.005 * vel) if is_lead else (0.028 - 0.008 * vel)
    rolloff_p = (0.76 - 0.12 * vel) if is_lead else (0.94 - 0.12 * vel)

    comb = np.abs(np.sin(ks * np.pi * beta))
    pad_sinc = np.sinc(ks * finger_w)
    # Cedar soundboard radiation boost in 220-1800 Hz sweet spot
    partial_freqs_est = f0 * ks
    rad_curve = (partial_freqs_est / np.sqrt(partial_freqs_est ** 2 + 165.0 ** 2)) * (
        1.0 / np.sqrt(1.0 + (partial_freqs_est / 3600.0) ** 2)
    )
    amps = (comb * np.abs(pad_sinc) * rad_curve) / (ks ** rolloff_p)
    amps /= max(1e-9, float(np.sqrt(np.sum(amps ** 2))))

    # Nylon stiffness inharmonicity + subtle dual-polarization detuning (~0.7 cents) for organic woodiness
    inharm_b = 4.2e-5 if is_wound_bass else 8.5e-5
    freqs = f0 * ks * np.sqrt(1.0 + inharm_b * (ks ** 2))

    # Viscoelastic nylon per-mode decay: crisp percussive pluck melting into warm woody sustain
    alpha1 = 0.11 if is_wound_bass else (0.13 if is_lead else 0.16)
    alpha2 = 0.014 if is_wound_bass else 0.020
    taus = (0.72 * tau0) / (1.0 + alpha1 * (ks - 1.0) + alpha2 * ((ks - 1.0) ** 2))

    # Micro pitch-tension droop on initial pluck displacement (4-8 cents over first 30 ms)
    droop_cents = (4.5 + 5.0 * vel) if is_wound_bass else (2.5 + 3.8 * vel)
    droop_env = 2.0 ** ((droop_cents * np.exp(-t / 0.028)) / 1200.0)
    base_phase = 2.0 * np.pi * np.cumsum(droop_env) / sr

    sig = np.zeros(n_samples, dtype=np.float64)
    pluck_transient_tau = 0.072 if is_wound_bass else (0.058 if is_lead else 0.052)
    for idx in range(max_k):
        a_k = float(amps[idx])
        if a_k < 1e-4:
            continue
        f_k = float(freqs[idx])
        tau_k = float(taus[idx])
        fast_t = min(pluck_transient_tau, 0.38 * tau_k)
        fast_w = 0.68 if idx == 0 else min(0.86, 0.66 + 0.022 * idx)
        # Dual-polarization beating (+0.65 cents orthogonal bridge mode on fundamental & 2nd harmonic)
        if idx <= 2:
            env_k = fast_w * np.exp(-t / fast_t) + (1.0 - fast_w) * (
                0.72 * np.exp(-t / tau_k) + 0.28 * np.exp(-t / (1.45 * tau_k)) * np.cos(2.0 * np.pi * (f_k * 0.00038) * t)
            )
        else:
            env_k = fast_w * np.exp(-t / fast_t) + (1.0 - fast_w) * np.exp(-t / tau_k)
        sig += a_k * env_k * np.cos(f_k * base_phase)

    # Delicate flesh + fingernail pluck transient (< 7 ms) & brief cedar bridge tap (< 18 ms)
    nail_raw = rng.standard_normal(n_samples)
    nail_hi = 3800.0 if is_lead else 2600.0
    nail_bp = butter(2, [520.0, nail_hi], btype="bandpass", fs=sr, output="sos")
    nail_amt = (0.11 if is_lead else 0.065) * (0.4 + 0.6 * vel)
    nail = sosfilt(nail_bp, nail_raw) * np.exp(-t / 0.0042) * (1.0 - np.exp(-t / 0.0008))

    bridge_tap = (
        0.055 * vel * np.sin(2.0 * np.pi * 202.0 * t) * np.exp(-t / 0.015)
        + 0.035 * vel * np.sin(2.0 * np.pi * 98.0 * t) * np.exp(-t / 0.022)
    )
    sig = sig + nail_amt * nail + bridge_tap

    # Smooth 1.8 ms flesh contact attack (zero digital click, crisp guitar pluck transient)
    atk_n = max(6, int(round(0.0018 * sr)))
    sig[:atk_n] *= 0.5 * (1.0 - np.cos(np.pi * np.arange(atk_n) / atk_n))

    # Left-hand soft finger release damping after ring_sec
    off_idx = min(n_samples - 1, max(atk_n, int(round(ring_sec * sr))))
    r_len = n_samples - off_idx
    if r_len > 4:
        u_r = np.arange(r_len, dtype=np.float64) / r_len
        sig[off_idx:] *= np.exp(-3.2 * u_r) * (0.5 * (1.0 + np.cos(np.pi * u_r)))

    return sig * (0.24 + 0.76 * (vel ** 1.12))


def _prepare_bossa_articulation(
    notes: Iterable[GuitarNote],
    rng: np.random.Generator,
) -> list[tuple[float, float, int, int, bool]]:
    """Add authentic Bossa Nova thumb-to-finger batida micro-rolls & natural string ring.

    Simultaneous comping chord tones get a subtle 6-11 ms low-to-high finger roll (`p-i-m-a`)
    and sustain smoothly into the next chord change rather than gating like an organ.
    """
    ordered = sorted(notes, key=lambda n: (n.start_sec, n.midi))
    if not ordered:
        return []

    # Group simultaneous chord voicings (within 12 ms)
    groups: list[list[GuitarNote]] = []
    for n in ordered:
        if groups and (not n.is_lead) and (not groups[-1][0].is_lead) and abs(n.start_sec - groups[-1][0].start_sec) <= 0.012:
            groups[-1].append(n)
        else:
            groups.append([n])

    comp_group_indices = [i for i, g in enumerate(groups) if not g[0].is_lead]
    comp_next_start: dict[int, float] = {}
    for pos, gi in enumerate(comp_group_indices):
        if pos + 1 < len(comp_group_indices):
            comp_next_start[gi] = groups[comp_group_indices[pos + 1]][0].start_sec

    lead_notes = [n for n in ordered if n.is_lead]
    lead_next_map: dict[int, float] = {}
    for li in range(len(lead_notes) - 1):
        lead_next_map[id(lead_notes[li])] = lead_notes[li + 1].start_sec

    articulated: list[tuple[float, float, int, int, bool]] = []
    for gi, grp in enumerate(groups):
        if grp[0].is_lead:
            for n in grp:
                nxt_l = lead_next_map.get(id(n))
                if nxt_l is not None and nxt_l > n.start_sec + 0.04:
                    # Let nylon string ring warmly slightly past next note attack (adjacent-string resonance!)
                    ring = min(1.25, max(n.duration_sec * 1.35, (nxt_l - n.start_sec) * 1.15))
                else:
                    ring = max(n.duration_sec * 1.55, 0.55)
                articulated.append((n.start_sec, ring, n.midi, n.velocity, True))
        else:
            # Bossa batida chord: thumb (lowest note) anchors the pocket; upper i-m-a strings roll gently (5-8 ms/string)
            grp_sorted = sorted(grp, key=lambda x: x.midi)
            step_roll = float(rng.uniform(0.0055, 0.0085)) if len(grp_sorted) >= 3 else 0.003
            nxt_t = comp_next_start.get(gi)
            for str_i, n in enumerate(grp_sorted):
                onset = n.start_sec + str_i * step_roll
                if nxt_t is not None and nxt_t > onset + 0.08:
                    # Ring naturally almost up to the next batida chord pluck!
                    ring = min(1.65, max(n.duration_sec * 1.35, (nxt_t - onset) * 0.92))
                else:
                    ring = max(n.duration_sec * 1.45, 0.62)
                articulated.append((onset, ring, n.midi, n.velocity, False))
    return articulated


def render_nylon_guitar(
    notes: Iterable[GuitarNote],
    total_duration_sec: float,
    sr: int = SAMPLE_RATE,
    seed: int = 19610625,
    pan: float = -0.08,
) -> np.ndarray:
    """Render polyphonic GuitarNote events through a Spanish cedar classical body to stereo [N, 2]."""
    n_total = max(1, int(round(total_duration_sec * sr)))
    mono_lo = np.zeros(n_total, dtype=np.float64)
    mono_hi = np.zeros(n_total, dtype=np.float64)
    rng = np.random.default_rng(seed + 313)

    articulated = _prepare_bossa_articulation(notes, rng=rng)
    for onset_sec, ring_sec, midi, velocity, is_lead in articulated:
        s_idx = max(0, int(round(onset_sec * sr)))
        if s_idx >= n_total:
            continue
        pluck = _synth_nylon_pluck(
            midi=midi,
            velocity=velocity,
            ring_sec=ring_sec,
            is_lead=is_lead,
            sr=sr,
            rng=rng,
        )
        e_idx = min(n_total, s_idx + len(pluck))
        target = mono_hi if midi >= 60 else mono_lo
        target[s_idx:e_idx] += pluck[: e_idx - s_idx]

    # Classical Spanish cedar guitar body resonances
    hpf = butter(2, 70.0, btype="highpass", fs=sr, output="sos")
    air_mode = _peaking_biquad(sr, freq=98.0, q=2.6, gain_db=2.6)     # Soundhole Helmholtz air
    top_mode = _peaking_biquad(sr, freq=204.0, q=2.4, gain_db=2.4)    # Cedar soundboard bloom
    box_cut = _peaking_biquad(sr, freq=360.0, q=2.0, gain_db=-2.6)    # Clear boxiness
    sweet_mid = _peaking_biquad(sr, freq=1350.0, q=1.5, gain_db=1.8)  # Nylon singing presence
    air_lpf = butter(2, 7800.0, btype="lowpass", fs=sr, output="sos")
    body_sos = np.vstack([hpf, air_mode, top_mode, box_cut, sweet_mid, air_lpf])

    lo_eq = sosfilt(body_sos, mono_lo)
    hi_eq = sosfilt(body_sos, mono_hi)
    full = lo_eq + hi_eq
    pk = float(np.max(np.abs(full))) if len(full) else 0.0
    scale = (0.48 / pk) if pk > 1e-9 else 1.0
    lo_eq *= scale
    hi_eq *= scale

    # Subtle stereo spaced-pair classical guitar miking (bass strings slightly left, treble slightly right)
    theta_lo = (np.clip(pan - 0.14, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    theta_hi = (np.clip(pan + 0.16, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    stereo = np.empty((n_total, 2), dtype=np.float64)
    stereo[:, 0] = lo_eq * float(np.cos(theta_lo)) + hi_eq * float(np.cos(theta_hi))
    stereo[:, 1] = lo_eq * float(np.sin(theta_lo)) + hi_eq * float(np.sin(theta_hi))
    return stereo
