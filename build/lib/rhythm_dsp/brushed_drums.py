"""Intimate vintage ribbon-mic brushed acoustic jazz drum kit (44.1 kHz stereo).

Tuned specifically for late-night acoustic jazz (Bill Evans / Miles Davis trio):
- Silky dark bronze ride cymbal (FM-modulated high-band metallic texture > 3.2 kHz
  + delicate hickory stick-tip ping, zero harsh low-mid sine ringing!)
- Warm coated-head wire brushes: soft velvet-filtered sweeping stir (1.1-5.6 kHz,
  warmly rolled off above 6 kHz so it never sounds like white-noise static) +
  gentle coated-head brush taps & accented swishes
- Tight intimate hi-hat foot chick on Beats 2 and 4
- Feather-soft 18" bop kick drum
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Iterable

import numpy as np
from scipy.fft import irfft, next_fast_len, rfft, rfftfreq
from scipy.signal import butter, sosfilt


SAMPLE_RATE = 44_100

GM_KICK = 36
GM_SIDE_STICK = 37
GM_BRUSH_TAP = 38
GM_SNARE_STICK = 39
GM_BRUSH_SWISH = 40
GM_HIHAT_PEDAL = 44
GM_RIDE_PING = 51
GM_RIDE_BELL = 53


@dataclass(frozen=True)
class DrumHit:
    """Single percussion event in seconds."""

    start_sec: float
    midi: int
    velocity: int  # 1..127
    duration_sec: float = 0.25
    stream: int = 0  # independent variation for a reply or fill


def _pan_stereo(mono: np.ndarray, pan: float) -> np.ndarray:
    theta = (np.clip(pan, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    out = np.empty((len(mono), 2), dtype=np.float64)
    out[:, 0] = mono * float(np.cos(theta))
    out[:, 1] = mono * float(np.sin(theta))
    return out


_TILT_CACHE_MAX_FFT = 131_072


@lru_cache(maxsize=64)
def _butter_sos(
    order: int,
    cutoff: float | tuple[float, float],
    btype: str,
    sr: int,
) -> np.ndarray:
    """Design and cache second-order-section Butterworth filter coefficients."""
    return butter(order, cutoff, btype=btype, fs=sr, output="sos")


@lru_cache(maxsize=16)
def _kit_overhead_sos(sr: int) -> np.ndarray:
    """Warm vintage ribbon overhead rolloff (42 Hz HPF, silky 9.2 kHz LPF)."""
    return np.vstack([
        _butter_sos(2, 42.0, "highpass", sr),
        _butter_sos(2, 9_200.0, "lowpass", sr),
    ])


@lru_cache(maxsize=32)
def _cached_pinkish_tilt(n_fft: int, sr: int) -> np.ndarray:
    freqs = rfftfreq(n_fft, d=1.0 / sr)
    # 1 / f^0.55 tilt (~ -3.3 dB/oct) for natural acoustic brush/cymbal silkiness
    tilt = 1.0 / np.maximum(freqs, 40.0) ** 0.55
    tilt[0] = 0.0
    tilt.flags.writeable = False
    return tilt


def _pinkish_tilt(n_fft: int, sr: int = SAMPLE_RATE) -> np.ndarray:
    if n_fft <= _TILT_CACHE_MAX_FFT:
        return _cached_pinkish_tilt(n_fft, sr)
    freqs = rfftfreq(n_fft, d=1.0 / sr)
    tilt = 1.0 / np.maximum(freqs, 40.0) ** 0.55
    tilt[0] = 0.0
    return tilt


def _pinkish_noise(
    n: int,
    rng: np.random.Generator,
    sr: int = SAMPLE_RATE,
) -> np.ndarray:
    """Smooth 1/f-tilted velvet noise via padded FFT spectral shaping (warm, non-hissy)."""
    if n <= 0:
        return np.zeros(0, dtype=np.float64)
    white = rng.standard_normal(n)
    if n == 1:
        return np.zeros(1, dtype=np.float64)
    n_fft = next_fast_len(n, real=True)
    spec = rfft(white, n=n_fft)
    tilt = _pinkish_tilt(n_fft, sr)
    shaped = irfft(spec * tilt, n=n_fft)[:n]
    std = float(np.std(shaped))
    return shaped / std if std > 1e-9 else shaped


def _synth_feathered_kick(velocity: int, sr: int, rng: np.random.Generator) -> np.ndarray:
    """Feather-soft 18-inch acoustic jazz bop kick (felt beater, warm pillow thump)."""
    vel = float(np.clip(velocity / 127.0, 0.12, 1.0))
    n = int(0.28 * sr)
    t = np.arange(n, dtype=np.float64) / sr

    f_start = 94.0 + 14.0 * vel
    f_end = 52.0
    freq = f_end + (f_start - f_end) * np.exp(-t / 0.028)
    phase = 2.0 * np.pi * np.cumsum(freq) / sr

    body = np.sin(phase) * np.exp(-t / (0.105 + 0.035 * vel))
    raw = rng.standard_normal(n)
    beater_bp = _butter_sos(2, (110.0, 340.0), "bandpass", sr)
    beater = sosfilt(beater_bp, raw) * np.exp(-t / 0.015) * 0.22

    sig = (body + beater) * (0.24 + 0.76 * (vel ** 1.35))
    atk = max(6, int(0.003 * sr))
    sig[:atk] *= 0.5 * (1.0 - np.cos(np.pi * np.arange(atk) / atk))
    return sig * 0.34


def _synth_hihat_chick(velocity: int, sr: int, rng: np.random.Generator) -> np.ndarray:
    """Intimate, dry vintage hi-hat foot chick on Beats 2 and 4."""
    vel = float(np.clip(velocity / 127.0, 0.14, 1.0))
    n = int(0.068 * sr)
    t = np.arange(n, dtype=np.float64) / sr

    # Velvety pink-tilted noise bandpassed to crisp bronze chick range (no piercing >10k fizz)
    pink = _pinkish_noise(n, rng, sr=sr)
    hh_bp = _butter_sos(3, (3400.0, 8200.0), "bandpass", sr)
    chick = sosfilt(hh_bp, pink)

    # Subtle high-band metallic modulation for genuine brass cymbal bite
    fm_mod = np.sin(2.0 * np.pi * 5180.0 * t + 2.4 * np.sin(2.0 * np.pi * 3690.0 * t))
    fm_bp = _butter_sos(2, (4200.0, 8500.0), "bandpass", sr)
    metal = sosfilt(fm_bp, fm_mod)

    env = np.exp(-t / (0.013 + 0.007 * vel))
    atk = max(5, int(0.002 * sr))
    env[:atk] *= np.linspace(0.0, 1.0, atk)
    sig = (0.82 * chick + 0.18 * metal) * env * (0.20 + 0.80 * vel)
    return sig * 0.22


def _synth_side_stick(velocity: int, sr: int, rng: np.random.Generator) -> np.ndarray:
    """Crisp hickory cross-stick maple-rim click (Horace Silver / Roy Hargrove soul-jazz pocket)."""
    vel = float(np.clip(velocity / 127.0, 0.14, 1.0))
    n = int(0.095 * sr)
    t = np.arange(n, dtype=np.float64) / sr

    # Coupled maple rim + hickory shoulder modal resonances (~790 Hz, 1680 Hz, 2940 Hz)
    modes = (
        0.52 * np.sin(2.0 * np.pi * 792.0 * t) * np.exp(-t / 0.014)
        + 0.64 * np.sin(2.0 * np.pi * 1685.0 * t + 0.4) * np.exp(-t / 0.0095)
        + 0.36 * np.sin(2.0 * np.pi * 2940.0 * t + 1.1) * np.exp(-t / 0.0055)
    )
    pink = _pinkish_noise(n, rng, sr=sr)
    wood_bp = _butter_sos(2, (950.0, 4200.0), "bandpass", sr)
    snap = sosfilt(wood_bp, pink) * np.exp(-t / 0.0065)

    sig = (0.72 * modes + 0.48 * snap) * (0.22 + 0.78 * (vel ** 1.15))
    atk = max(4, int(0.0012 * sr))
    sig[:atk] *= np.linspace(0.0, 1.0, atk)
    return sig * 0.24


def _synth_snare_stick(velocity: int, sr: int, rng: np.random.Generator) -> np.ndarray:
    """Articulate Blue Note hickory-stick jazz snare hit & ghost-comping pop."""
    vel = float(np.clip(velocity / 127.0, 0.12, 1.0))
    n = int(0.20 * sr)
    t = np.arange(n, dtype=np.float64) / sr

    # Coated 14" jazz snare fundamental (~188 Hz) + 1st drumhead overtone (~302 Hz)
    f_head = 186.0 + 32.0 * vel * np.exp(-t / 0.012)
    ph1 = 2.0 * np.pi * np.cumsum(f_head) / sr
    body = (
        0.68 * np.sin(ph1) * np.exp(-t / 0.052)
        + 0.32 * np.sin(1.61 * ph1 + 0.5) * np.exp(-t / 0.031)
    )

    # Crisp snare-wire rattle under the bottom head (1.3 - 6.2 kHz)
    pink = _pinkish_noise(n, rng, sr=sr)
    wire_bp = _butter_sos(2, (1300.0, 6200.0), "bandpass", sr)
    wires = sosfilt(wire_bp, pink) * np.exp(-t / (0.042 + 0.036 * vel))

    sig = (0.46 * body + (0.48 + 0.36 * vel) * wires) * (0.16 + 0.84 * (vel ** 1.25))
    atk = max(4, int(0.0015 * sr))
    sig[:atk] *= np.linspace(0.0, 1.0, atk)
    return sig * 0.25


def _synth_brush_tap(velocity: int, sr: int, rng: np.random.Generator) -> np.ndarray:
    """Warm coated-snare wire-brush tap (ribbon-mic smoky whisper-tap)."""
    vel = float(np.clip(velocity / 127.0, 0.12, 1.0))
    n = int(0.15 * sr)
    t = np.arange(n, dtype=np.float64) / sr

    # Subtle coated drumhead skin tone (warm ~175 Hz, fast natural damp)
    f_head = 172.0 + 26.0 * np.exp(-t / 0.011)
    head_phase = 2.0 * np.pi * np.cumsum(f_head) / sr
    head = np.sin(head_phase) * np.exp(-t / 0.042)

    # Warm pink-tilted wire-bristle slap rolled off smoothly above 5.8 kHz
    pink = _pinkish_noise(n, rng, sr=sr)
    bristle_bp = _butter_sos(2, (1100.0, 5600.0), "bandpass", sr)
    bristles = sosfilt(bristle_bp, pink)

    b_env = np.exp(-t / (0.032 + 0.020 * vel))
    atk = max(8, int(0.006 * sr))
    b_env[:atk] *= 0.5 * (1.0 - np.cos(np.pi * np.arange(atk) / atk))

    sig = (0.26 * head + 0.88 * bristles * b_env) * (0.18 + 0.82 * vel)
    sig[:atk] *= 0.5 * (1.0 - np.cos(np.pi * np.arange(atk) / atk))
    return sig * 0.20


def _synth_brush_swish(
    velocity: int,
    duration_sec: float,
    sr: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Silky rhythmic wire-brush sweep across a coated snare head (shhh-ka)."""
    vel = float(np.clip(velocity / 127.0, 0.14, 1.0))
    dur = float(np.clip(duration_sec, 0.18, 0.62))
    n = int(round(dur * sr))
    t = np.arange(n, dtype=np.float64) / sr

    pink = _pinkish_noise(n, rng, sr=sr)
    warm_bp = _butter_sos(2, (1100.0, 3400.0), "bandpass", sr)
    silk_bp = _butter_sos(2, (3000.0, 5800.0), "bandpass", sr)
    warm = sosfilt(warm_bp, pink)
    silk = sosfilt(silk_bp, pink)

    u = t / dur
    # Smooth breath-like arch peaking gently near 32% of the stroke
    env = (np.sin(np.pi * np.clip(u, 0.0, 1.0)) ** 1.45) * (
        0.75 + 0.45 * np.exp(-((u - 0.30) / 0.16) ** 2)
    )
    sig = ((0.92 - 0.40 * u) * warm + (0.28 + 0.55 * u) * silk) * env
    return sig * (0.18 + 0.62 * vel) * 0.17


def _synth_ride_cymbal(
    velocity: int,
    sr: int,
    rng: np.random.Generator,
    bell: bool = False,
) -> np.ndarray:
    """Dark hand-hammered jazz ride cymbal (silky bronze wash + wood-tip ping).

    Avoids artificial low-mid sine ringing by generating dense inharmonic FM
    bronze clusters strictly above 3.2 kHz blended with velvety dark shimmer noise.
    """
    vel = float(np.clip(velocity / 127.0, 0.12, 1.0))
    dur = 1.25 if not bell else 1.05
    n = int(round(dur * sr))
    t = np.arange(n, dtype=np.float64) / sr

    # 1. Crisp hickory wood-tip stick ping (focused high-mid transient, 22-40 ms)
    pink = _pinkish_noise(n, rng, sr=sr)
    wood_bp = _butter_sos(3, (2300.0, 4600.0), "bandpass", sr)
    wood_click = sosfilt(wood_bp, pink) * np.exp(-t / 0.0075)

    # Tiny focused metallic ping sheen (Strictly high-frequency, short decay!)
    ping_f1 = (3820.0 if not bell else 2440.0) + float(rng.uniform(-18.0, 18.0))
    ping_f2 = (5470.0 if not bell else 3710.0) + float(rng.uniform(-22.0, 22.0))
    ping_tone = (
        0.55 * np.sin(2.0 * np.pi * ping_f1 * t + float(rng.uniform(0, 6.28)))
        + 0.45 * np.sin(2.0 * np.pi * ping_f2 * t + float(rng.uniform(0, 6.28)))
    ) * np.exp(-t / (0.048 if not bell else 0.11))

    # 2. Dense inharmonic bronze wash via coupled FM oscillators (high-passed > 3.2 kHz!)
    #    Coupled irrational FM ratios produce hundreds of dense cymbal sidebands naturally.
    c1 = 4120.0 + float(rng.uniform(-15.0, 15.0))
    m1 = 2917.0 + float(rng.uniform(-12.0, 12.0))
    c2 = 6380.0 + float(rng.uniform(-20.0, 20.0))
    m2 = 4513.0 + float(rng.uniform(-15.0, 15.0))
    mod_idx = 3.2 * np.exp(-t / 0.45) + 1.1
    bronze_fm = (
        np.sin(2.0 * np.pi * c1 * t + mod_idx * np.sin(2.0 * np.pi * m1 * t))
        + 0.72 * np.sin(2.0 * np.pi * c2 * t + mod_idx * np.sin(2.0 * np.pi * m2 * t))
    )
    bronze_bp = _butter_sos(3, (3200.0, 9200.0), "bandpass", sr)
    bronze = sosfilt(bronze_bp, bronze_fm)

    # 3. Silky ribbon-mic bronze air shimmer (warmly rolled off above 8.2 kHz)
    air_bp = _butter_sos(3, (3600.0, 8200.0), "bandpass", sr)
    shimmer = sosfilt(air_bp, _pinkish_noise(n, rng, sr=sr))

    wash_tau = (0.20 + 0.18 * vel) if not bell else 0.22
    wash_env = (1.0 - np.exp(-t / 0.014)) * np.exp(-t / wash_tau)
    wash = (0.48 * bronze + 0.52 * shimmer) * wash_env

    # Focused dark-bronze jazz stick-tip ping sitting cleanly above a restrained shimmer wash
    sig = (0.58 * wood_click + 0.36 * ping_tone) + 0.40 * wash
    atk = max(5, int(0.0018 * sr))
    sig[:atk] *= np.linspace(0.0, 1.0, atk)
    return sig * (0.18 + 0.82 * (vel ** 1.15)) * 0.20


def _synth_continuous_brush_stir(
    total_duration_sec: float,
    bpm: float,
    sr: int,
    rng: np.random.Generator,
    level: float = 0.045,
) -> np.ndarray:
    """Whisper-soft figure-8 circular brush stir synced to the beat.

    Filtered like a warm vintage Coles 4038 ribbon overhead (1.0-5.4 kHz),
    providing intimate room motion underneath ballad piano without ever hissing.
    """
    n = max(1, int(round(total_duration_sec * sr)))
    if level <= 0.0:
        return np.zeros((n, 2), dtype=np.float64)

    t = np.arange(n, dtype=np.float64) / sr
    beat_hz = bpm / 60.0

    pink_l = _pinkish_noise(n, rng, sr=sr)
    pink_r = 0.72 * pink_l + 0.69 * _pinkish_noise(n, rng, sr=sr)

    dark_bp = _butter_sos(2, (950.0, 2900.0), "bandpass", sr)
    silk_bp = _butter_sos(2, (2400.0, 5400.0), "bandpass", sr)
    dark_l, silk_l = sosfilt(dark_bp, pink_l), sosfilt(silk_bp, pink_l)
    dark_r, silk_r = sosfilt(dark_bp, pink_r), sosfilt(silk_bp, pink_r)

    # Smooth 2-beat figure-8 motion, brightening subtly toward Beats 2 and 4
    phase_2b = 2.0 * np.pi * (beat_hz * 0.5) * t
    silk_mix = 0.36 - 0.24 * np.cos(phase_2b)
    pulse = 0.70 + 0.30 * np.sin(np.pi * beat_hz * t - np.pi / 2.0) ** 2
    amp = level * pulse

    fade_in = min(n, int(0.45 * sr))
    fade_out = min(n, int(1.30 * sr))
    env = np.ones(n, dtype=np.float64)
    if fade_in > 1:
        env[:fade_in] = 0.5 * (1.0 - np.cos(np.pi * np.arange(fade_in) / fade_in))
    if fade_out > 1:
        env[-fade_out:] *= 0.5 * (1.0 + np.cos(np.pi * np.arange(fade_out) / fade_out))

    out = np.empty((n, 2), dtype=np.float64)
    out[:, 0] = ((1.0 - 0.45 * silk_mix) * dark_l + silk_mix * silk_l) * amp * env
    out[:, 1] = ((1.0 - 0.45 * silk_mix) * dark_r + silk_mix * silk_r) * amp * env
    return out


def render_brushed_drums(
    hits: Iterable[DrumHit],
    total_duration_sec: float,
    bpm: float = 82.0,
    sr: int = SAMPLE_RATE,
    seed: int = 20261214,
    continuous_stir_level: float = 0.042,
) -> np.ndarray:
    """Render DrumHit events + whisper-soft ballad brush stir to stereo [N, 2]."""
    n_total = max(1, int(round(total_duration_sec * sr)))
    rng = np.random.default_rng(seed + 7919)

    stereo = _synth_continuous_brush_stir(
        total_duration_sec=total_duration_sec,
        bpm=bpm,
        sr=sr,
        rng=rng,
        level=continuous_stir_level,
    )

    streams = {0: rng}
    for hit in sorted(hits, key=lambda h: h.start_sec):
        start_idx = max(0, int(round(hit.start_sec * sr)))
        if start_idx >= n_total:
            continue

        if hit.stream not in streams:
            streams[hit.stream] = np.random.default_rng(seed + 7919 + hit.stream)
        rng = streams[hit.stream]
        if hit.midi == GM_KICK:
            mono = _synth_feathered_kick(hit.velocity, sr, rng)
            pan = 0.0
        elif hit.midi == GM_HIHAT_PEDAL:
            mono = _synth_hihat_chick(hit.velocity, sr, rng)
            pan = -0.24
        elif hit.midi == GM_SIDE_STICK:
            mono = _synth_side_stick(hit.velocity, sr, rng)
            pan = -0.10
        elif hit.midi == GM_BRUSH_TAP:
            mono = _synth_brush_tap(hit.velocity, sr, rng)
            pan = -0.10
        elif hit.midi == GM_SNARE_STICK:
            mono = _synth_snare_stick(hit.velocity, sr, rng)
            pan = -0.11
        elif hit.midi == GM_BRUSH_SWISH:
            mono = _synth_brush_swish(hit.velocity, hit.duration_sec, sr, rng)
            pan = -0.08
        elif hit.midi == GM_RIDE_PING:
            mono = _synth_ride_cymbal(hit.velocity, sr, rng, bell=False)
            pan = 0.28
        elif hit.midi == GM_RIDE_BELL:
            mono = _synth_ride_cymbal(hit.velocity, sr, rng, bell=True)
            pan = 0.26
        else:
            continue

        end_idx = min(n_total, start_idx + len(mono))
        stereo[start_idx:end_idx] += _pan_stereo(mono[: end_idx - start_idx], pan)

    # Warm vintage ribbon overhead rolloff (42 Hz HPF, silky 9.2 kHz LPF)
    kit_sos = _kit_overhead_sos(sr)
    stereo[:, 0] = sosfilt(kit_sos, stereo[:, 0])
    stereo[:, 1] = sosfilt(kit_sos, stereo[:, 1])
    return stereo
