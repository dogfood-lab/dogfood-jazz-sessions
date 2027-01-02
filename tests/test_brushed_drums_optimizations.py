"""Unit and performance regression tests for brushed_drums FFT padding and filter caching."""

from __future__ import annotations

import time
from unittest.mock import patch

import numpy as np
import pytest
from scipy.fft import next_fast_len
from scipy.signal import butter

from rhythm_dsp import brushed_drums
from rhythm_dsp.brushed_drums import (
    DrumHit,
    GM_BRUSH_SWISH,
    GM_BRUSH_TAP,
    GM_HIHAT_PEDAL,
    GM_KICK,
    GM_RIDE_BELL,
    GM_RIDE_PING,
    GM_SIDE_STICK,
    GM_SNARE_STICK,
    SAMPLE_RATE,
    _butter_sos,
    _cached_pinkish_tilt,
    _kit_overhead_sos,
    _pinkish_noise,
    _synth_continuous_brush_stir,
    render_brushed_drums,
)


def _reference_unpadded_pinkish_noise(n: int, rng: np.random.Generator, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Original unpadded NumPy FFT pink-tilted noise reference."""
    white = rng.standard_normal(n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, d=1.0 / sr)
    tilt = 1.0 / np.maximum(freqs, 40.0) ** 0.55
    tilt[0] = 0.0
    shaped = np.fft.irfft(spec * tilt, n=n)
    std = float(np.std(shaped))
    return shaped / std if std > 1e-9 else shaped


def test_pinkish_noise_exact_parity_on_smooth_lengths_and_edge_cases() -> None:
    """Padded _pinkish_noise matches unpadded reference to 1e-12 on smooth lengths and handles n<=1."""
    assert _pinkish_noise(0, np.random.default_rng(1)).shape == (0,)
    single = _pinkish_noise(1, np.random.default_rng(1))
    assert single.shape == (1,)
    assert float(single[0]) == 0.0

    for n in (1024, 4096, 8192):
        ref = _reference_unpadded_pinkish_noise(n, np.random.default_rng(1234))
        got = _pinkish_noise(n, np.random.default_rng(1234))
        assert got.shape == (n,)
        assert got.dtype == np.float64
        assert float(np.max(np.abs(got - ref))) < 1e-12


def test_pinkish_noise_spectral_parity_and_padding_on_prime_lengths() -> None:
    """Prime lengths are padded to next_fast_len and preserve unit variance and 1/f^0.55 spectral tilt."""
    # Test both cached (n <= 131_072) and uncached (n > 131_072) tilt paths on prime lengths
    for n in (4099, 200_003):
        expected_n_fft = next_fast_len(n, real=True)
        assert expected_n_fft >= n

        with patch.object(brushed_drums, "rfft", wraps=brushed_drums.rfft) as spy_rfft:
            got = _pinkish_noise(n, np.random.default_rng(999))
            assert spy_rfft.call_count == 1
            assert spy_rfft.call_args.kwargs["n"] == expected_n_fft

        assert got.shape == (n,)
        assert got.dtype == np.float64
        assert np.isfinite(got).all()
        assert float(np.std(got)) == pytest.approx(1.0, abs=1e-6)

        # Verify spectral tilt exhibits strong 1/f^1.1 power rolloff (low-mid vs high band)
        n_psd = next_fast_len(n, real=True)
        freqs = np.fft.rfftfreq(n_psd, d=1.0 / SAMPLE_RATE)
        psd_got = np.abs(np.fft.rfft(got, n=n_psd)) ** 2
        low_mask = (freqs >= 100.0) & (freqs <= 1000.0)
        high_mask = (freqs >= 4000.0) & (freqs <= 12000.0)
        ratio_got = float(np.mean(psd_got[low_mask]) / np.mean(psd_got[high_mask]))
        assert ratio_got > 8.0

        if n == 4099:
            ref = _reference_unpadded_pinkish_noise(n, np.random.default_rng(999))
            psd_ref = np.abs(np.fft.rfft(ref, n=n_psd)) ** 2
            ratio_ref = float(np.mean(psd_ref[low_mask]) / np.mean(psd_ref[high_mask]))
            assert ratio_got == pytest.approx(ratio_ref, rel=0.05)


def test_butterworth_filter_coefficients_are_cached_across_hits_and_renders() -> None:
    """Repeated drum hits and repeated renders reuse cached Butterworth SOS coefficients."""
    _butter_sos.cache_clear()
    _kit_overhead_sos.cache_clear()
    _cached_pinkish_tilt.cache_clear()

    all_voices = (
        GM_KICK,
        GM_HIHAT_PEDAL,
        GM_SIDE_STICK,
        GM_BRUSH_TAP,
        GM_SNARE_STICK,
        GM_BRUSH_SWISH,
        GM_RIDE_PING,
        GM_RIDE_BELL,
    )
    hits: list[DrumHit] = []
    for rep in range(10):
        for idx, midi in enumerate(all_voices):
            hits.append(
                DrumHit(
                    start_sec=0.02 + rep * 0.12 + idx * 0.01,
                    midi=midi,
                    velocity=64 + (rep * 5) % 50,
                    duration_sec=0.24,
                    stream=rep % 2,
                )
            )
    # Include an unrecognized MIDI note and an out-of-range hit to exercise skip branches
    hits.append(DrumHit(start_sec=0.10, midi=99, velocity=80))
    hits.append(DrumHit(start_sec=5.00, midi=GM_KICK, velocity=80))

    with patch.object(brushed_drums, "butter", wraps=butter) as spy_butter:
        out_a = render_brushed_drums(hits, total_duration_sec=1.5, bpm=92.0, sr=SAMPLE_RATE, seed=42)
        first_render_butter_calls = spy_butter.call_count
        out_b = render_brushed_drums(hits, total_duration_sec=1.5, bpm=92.0, sr=SAMPLE_RATE, seed=42)
        second_render_butter_calls = spy_butter.call_count - first_render_butter_calls

    # 15 unique Butterworth filter designs across all 8 voices + continuous stir + overhead HPF/LPF
    assert first_render_butter_calls <= 15
    assert second_render_butter_calls == 0

    # Deterministic, finite, non-clipping stereo output
    assert out_a.shape == (int(round(1.5 * SAMPLE_RATE)), 2)
    assert out_a.dtype == np.float64
    assert np.isfinite(out_a).all()
    assert np.array_equal(out_a, out_b)
    assert float(np.sqrt(np.mean(out_a ** 2))) > 1e-3
    assert float(np.max(np.abs(out_a))) <= 1.0

    # Cached SOS arrays match fresh scipy.signal.butter and return the same cached object
    cached_sos = _butter_sos(2, (110.0, 340.0), "bandpass", SAMPLE_RATE)
    assert cached_sos is _butter_sos(2, (110.0, 340.0), "bandpass", SAMPLE_RATE)
    fresh_sos = butter(2, [110.0, 340.0], btype="bandpass", fs=SAMPLE_RATE, output="sos")
    assert np.array_equal(cached_sos, fresh_sos)
    assert not _cached_pinkish_tilt(4096, SAMPLE_RATE).flags.writeable

    # Zero continuous stir level returns silence cleanly when no hits are present
    silent = render_brushed_drums([], total_duration_sec=0.25, continuous_stir_level=0.0)
    assert silent.shape == (int(round(0.25 * SAMPLE_RATE)), 2)
    assert float(np.max(np.abs(silent))) == 0.0


def test_continuous_brush_stir_prime_length_performance_regression() -> None:
    """Full-track continuous brush stir on a large prime sample count avoids slow prime-length FFT stalls."""
    prime_samples = 1_000_003  # Large prime (~22.68s at 44.1 kHz)
    dur_sec = prime_samples / SAMPLE_RATE

    t0 = time.perf_counter()
    stir = _synth_continuous_brush_stir(
        total_duration_sec=dur_sec,
        bpm=82.0,
        sr=SAMPLE_RATE,
        rng=np.random.default_rng(2026),
        level=0.042,
    )
    elapsed = time.perf_counter() - t0

    assert stir.shape == (prime_samples, 2)
    assert stir.dtype == np.float64
    assert np.isfinite(stir).all()
    assert float(np.sqrt(np.mean(stir ** 2))) > 1e-4
    # Padded FFT + sosfilt completes in ~0.2s; <5.0s guards against prime-length O(N^2) stalls
    assert elapsed < 5.0
