"""Vintage Tonewheel Hammond B3 Gospel Organ & Dual-Rotor Leslie 122 Chorale (44.1 kHz stereo).

Models an authentic late-1950s Crescent City gospel-soul B3 pairing behind a Concert Grand:
- Free-running synchronous tonewheel generator tapped at equal-tempered gear wheels
  for classic warm gospel drawbar registration `88 8310 000` (16', 5 1/3', 8', 4', whisper 2 2/3')
- Feather-soft 3.5 ms silver-busbar key-contact click on chord attacks + expression swell-pedal arch
- Warm AO-28 / 6550 push-pull tube saturation and mahogany louver rolloff (1,820 Hz)
- Dual-rotor Leslie 122 cabinet on Chorale (slow speed, 800 Hz passive crossover):
  asynchronous upper horn (0.80 Hz) and lower wooden drum (0.69 Hz) with fractional-delay
  acoustic Doppler pitch warmth and stereo dipole louver modulation.
"""

from __future__ import annotations

from typing import Iterable

import numpy as np
from scipy.signal import butter, sosfilt

from .salamander_piano import PianoNote


SAMPLE_RATE = 44_100

# Gospel church registration 88 8310 000 mapped to equal-tempered tonewheel semitone offsets & gains
_GOSPEL_DRAWBARS: tuple[tuple[int, float], ...] = (
    (-12, 0.92),   # 16' sub-octave warmth (8/8)
    (-5, 0.66),    # 5 1/3' quint thickness (8/8, scaled for clear low-mid balance)
    (0, 1.00),     # 8' fundamental core (8/8)
    (12, 0.30),    # 4' gentle octave sheen (3/8)
    (19, 0.08),    # 2 2/3' whisper twelfth air (1/8)
)


def _fractional_delay_mod(
    sig: np.ndarray,
    delay_samples: np.ndarray,
) -> np.ndarray:
    """Vectorized linear-interpolated time-varying delay line for Leslie rotor Doppler."""
    n = len(sig)
    idx = np.arange(n, dtype=np.float64) - delay_samples
    idx = np.clip(idx, 0.0, max(0.0, float(n - 2)))
    i0 = np.floor(idx).astype(np.int64)
    frac = idx - i0
    return (1.0 - frac) * sig[i0] + frac * sig[i0 + 1]


def apply_leslie_122_chorale(
    mono: np.ndarray,
    sr: int = SAMPLE_RATE,
    horn_hz: float = 0.80,
    drum_hz: float = 0.69,
) -> np.ndarray:
    """Pass mono B3 preamp signal through an 800 Hz crossover Dual-Rotor Leslie 122 on Chorale."""
    n = len(mono)
    if n == 0:
        return np.zeros((0, 2), dtype=np.float64)

    t = np.arange(n, dtype=np.float64) / sr

    # Passive 800 Hz 2nd-order crossover into upper horn & lower wooden baffle rotor
    lp_sos = butter(2, 800.0, btype="lowpass", fs=sr, output="sos")
    hp_sos = butter(2, 800.0, btype="highpass", fs=sr, output="sos")
    drum_in = sosfilt(lp_sos, mono)
    horn_in = sosfilt(hp_sos, mono)

    # Upper horn (0.80 Hz ~ 48 RPM Chorale): stereo mic pair at +-68 deg around cabinet
    th_h_l = 2.0 * np.pi * horn_hz * t + 0.35
    th_h_r = th_h_l + 2.38  # ~136 deg mic separation
    # Acoustic radius ~17 cm -> max excursion ~0.50 ms (~22 samples @ 44.1k -> +-3.4 cents @ 0.8 Hz)
    d_horn_l = 24.0 + 18.0 * np.sin(th_h_l)
    d_horn_r = 24.0 + 18.0 * np.sin(th_h_r)
    horn_l = _fractional_delay_mod(horn_in, d_horn_l) * (0.80 + 0.20 * np.cos(th_h_l))
    horn_r = _fractional_delay_mod(horn_in, d_horn_r) * (0.80 + 0.20 * np.cos(th_h_r))

    # Lower bass rotor (0.69 Hz ~ 41 RPM Chorale): heavier wooden drum, gentler Doppler & AM
    th_d_l = 2.0 * np.pi * drum_hz * t + 1.10
    th_d_r = th_d_l + 2.20
    d_drum_l = 18.0 + 8.5 * np.sin(th_d_l)
    d_drum_r = 18.0 + 8.5 * np.sin(th_d_r)
    drum_l = _fractional_delay_mod(drum_in, d_drum_l) * (0.88 + 0.12 * np.cos(th_d_l))
    drum_r = _fractional_delay_mod(drum_in, d_drum_r) * (0.88 + 0.12 * np.cos(th_d_r))

    stereo = np.empty((n, 2), dtype=np.float64)
    stereo[:, 0] = drum_l + horn_l
    stereo[:, 1] = drum_r + horn_r

    # Wood-louver cabinet warmth (125 Hz HPF clears upright-bass sub fundamentals; 2,350 Hz LPF silk)
    cab_hp = butter(2, 125.0, btype="highpass", fs=sr, output="sos")
    cab_lp = butter(2, 2350.0, btype="lowpass", fs=sr, output="sos")
    cab_sos = np.vstack([cab_hp, cab_lp])
    stereo[:, 0] = sosfilt(cab_sos, stereo[:, 0])
    stereo[:, 1] = sosfilt(cab_sos, stereo[:, 1])
    return stereo


def render_hammond_b3(
    comp_notes: Iterable[PianoNote],
    total_duration_sec: float,
    sr: int = SAMPLE_RATE,
    seed: int = 19580218,
    min_midi: int = 48,
) -> np.ndarray:
    """Render comping chord voicings on a warm Crescent City Hammond B3 + Leslie 122 Chorale."""
    n_total = max(1, int(round(total_duration_sec * sr)))
    mono = np.zeros(n_total, dtype=np.float64)
    rng = np.random.default_rng(seed + 1958)

    # Free-running tonewheel shaft initial phases per MIDI wheel (12..108)
    wheel_phases = {m: float(rng.uniform(0.0, 2.0 * np.pi)) for m in range(12, 120)}
    click_bp = butter(2, [950.0, 2700.0], btype="bandpass", fs=sr, output="sos")
    seen_onsets: set[int] = set()

    # Filter to primary sustained chord changes (>= 0.90 s, skipping short piano jabs) and extend
    # legato right into the next chord onset so the organist pedals smoothly without barline gaps!
    sustained = sorted(
        [n for n in comp_notes if n.midi >= min_midi and n.duration_sec >= 0.90],
        key=lambda x: (x.start_sec, x.midi),
    )
    if not sustained:
        sustained = sorted([n for n in comp_notes if n.midi >= min_midi], key=lambda x: (x.start_sec, x.midi))

    # Group chord onset clusters (within 45 ms) to compute exact legato sustain to next chord change
    chord_starts: list[float] = []
    for n in sustained:
        if not chord_starts or (n.start_sec - chord_starts[-1]) > 0.08:
            chord_starts.append(n.start_sec)

    def _legato_hold_for(note_start: float, base_dur: float) -> float:
        for cs in chord_starts:
            if cs > note_start + 0.15:
                gap_to_next = cs - note_start
                if gap_to_next <= 4.6:
                    return max(base_dur, gap_to_next - 0.02)
                break
        return max(0.65, base_dur * 1.12)

    for note in sustained:
        start_idx = max(0, int(round(note.start_sec * sr)))
        if start_idx >= n_total:
            continue

        # Gospel organ sustains legato across the barline with soft 0.22 s crossfade release
        hold_sec = _legato_hold_for(note.start_sec, note.duration_sec)
        rel_sec = 0.22
        n = min(n_total - start_idx, int(round((hold_sec + rel_sec) * sr)))
        if n <= 32:
            continue

        t = np.arange(n, dtype=np.float64) / sr
        t_abs = note.start_sec + t

        voice_sig = np.zeros(n, dtype=np.float64)
        for st_off, db_gain in _GOSPEL_DRAWBARS:
            wheel_midi = int(np.clip(note.midi + st_off, 24, 108))
            # Foldback on top/bottom tonewheel octaves (authentic B3 manual foldback!)
            while wheel_midi < 36:
                wheel_midi += 12
            while wheel_midi > 96:
                wheel_midi -= 12
            f_wheel = 440.0 * (2.0 ** ((wheel_midi - 69.0) / 12.0))
            ph0 = wheel_phases[wheel_midi]
            voice_sig += db_gain * np.sin(2.0 * np.pi * f_wheel * t_abs + ph0)

        # Smooth electromagnetic key gate + right-foot expression swell arch across the hold
        atk_n = min(n, max(8, int(0.024 * sr)))
        hold_n = min(n, int(round(hold_sec * sr)))
        env = np.ones(n, dtype=np.float64)
        if atk_n > 1:
            env[:atk_n] = 0.5 * (1.0 - np.cos(np.pi * np.arange(atk_n) / atk_n))
        if hold_n < n:
            r_len = n - hold_n
            u_r = np.arange(r_len, dtype=np.float64) / max(1, r_len)
            env[hold_n:] *= 0.5 * (1.0 + np.cos(np.pi * u_r))

        # Expression pedal breath: blooms +22% gently into the middle of sustained gospel chords
        u_swell = np.clip(t / max(0.4, hold_sec), 0.0, 1.0)
        swell = 0.84 + 0.22 * np.sin(np.pi * u_swell)

        vel_gain = 0.026 * (0.42 + 0.58 * (note.velocity / 127.0))
        mono[start_idx : start_idx + n] += voice_sig * env * swell * vel_gain

        # Subtle 9-contact silver-busbar key click once per chord attack (~5 ms bucket)
        onset_bucket = start_idx // max(1, int(0.012 * sr))
        if onset_bucket not in seen_onsets:
            seen_onsets.add(onset_bucket)
            ck_n = min(n, int(0.010 * sr))
            if ck_n > 12:
                ck_t = np.arange(ck_n, dtype=np.float64) / sr
                ck_raw = rng.standard_normal(ck_n)
                ck = sosfilt(click_bp, ck_raw) * np.exp(-ck_t / 0.0024)
                mono[start_idx : start_idx + ck_n] += ck * (0.0045 * (note.velocity / 127.0))

    # Warm AO-28 / 6550 tube preamp soft saturation before the Leslie 122 crossover
    peak = float(np.max(np.abs(mono)))
    if peak > 1e-8:
        normed = mono / peak
        driven = np.tanh(1.18 * normed + 0.05 * (normed ** 2))
        driven -= float(np.mean(driven))
        mono = driven * peak * 0.92

    return apply_leslie_122_chorale(mono, sr=sr)
