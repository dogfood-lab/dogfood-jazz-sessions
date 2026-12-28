"""Shared pytest fixtures for offline deterministic DSP and CLI tests."""

from __future__ import annotations

from pathlib import Path
import wave

import numpy as np
import pytest

from rhythm_dsp.salamander_piano import SAMPLE_RATE


def write_stereo_wav_16bit(path: Path, stereo: np.ndarray, sr: int = SAMPLE_RATE) -> Path:
    """Write a float64 stereo [-1, 1] array as a 16-bit signed PCM WAV file."""
    pcm = np.clip(np.round(stereo * 32767.0), -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return path


def build_synthetic_salamander_sfz(
    base_dir: Path,
    *,
    note_duration_sec: float = 1.85,
    release_duration_sec: float = 0.12,
) -> Path:
    """Generate a minimal offline Salamander Grand V3 SFZ + 44.1 kHz stereo WAV set.

    Includes multiple key centers, two velocity layers per key, a damper-release
    group (`trigger=release`) with a deterministic release WAV, plus pedal and
    harmonics groups so `SalamanderGrandSampler` exercises its full SFZ parser
    and release-gating paths without external sample downloads.
    """
    base_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20260417)
    n_note = int(round(note_duration_sec * SAMPLE_RATE))
    t_note = np.arange(n_note, dtype=np.float64) / SAMPLE_RATE

    sfz_lines: list[str] = [
        "// Synthetic Salamander Grand Piano V3 fixture for offline tests",
        "",
        "<group>",
    ]

    key_specs = [
        (48, 21, 54),
        (60, 55, 66),
        (72, 67, 83),
        (90, 84, 108),
    ]
    for kc, lokey, hikey in key_specs:
        freq = 440.0 * (2.0 ** ((kc - 69) / 12.0))
        decay = np.exp(-t_note / 1.15)
        sig_l = decay * (0.42 * np.sin(2.0 * np.pi * freq * t_note) + 0.12 * np.sin(4.0 * np.pi * freq * t_note))
        sig_r = decay * (0.40 * np.sin(2.0 * np.pi * freq * t_note + 0.18) + 0.10 * np.sin(4.0 * np.pi * freq * t_note))
        wav_name = f"key_{kc}.wav"
        write_stereo_wav_16bit(base_dir / wav_name, np.column_stack([sig_l, sig_r]))
        sfz_lines.append(
            f"<region> sample={wav_name} lokey={lokey} hikey={hikey} "
            f"lovel=1 hivel=64 pitch_keycenter={kc}"
        )
        sfz_lines.append(
            f"<region> sample={wav_name} lokey={lokey} hikey={hikey} "
            f"lovel=65 hivel=127 pitch_keycenter={kc}"
        )

    # Distinctive deterministic release WAV for damper-felt release-noise tests
    n_rel = int(round(release_duration_sec * SAMPLE_RATE))
    t_rel = np.arange(n_rel, dtype=np.float64) / SAMPLE_RATE
    rel_env = np.exp(-t_rel / 0.035) * (1.0 - np.exp(-t_rel / 0.002))
    rel_l = 0.75 * rel_env * np.sin(2.0 * np.pi * 1200.0 * t_rel) + 0.08 * rel_env * rng.standard_normal(n_rel)
    rel_r = 0.72 * rel_env * np.cos(2.0 * np.pi * 1200.0 * t_rel) + 0.08 * rel_env * rng.standard_normal(n_rel)
    write_stereo_wav_16bit(base_dir / "rel60.wav", np.column_stack([rel_l, rel_r]))

    sfz_lines.extend(
        [
            "",
            "<group> trigger=release",
            "<region> sample=rel60.wav lokey=60 hikey=60",
            "",
            "<group> on_locc64=64",
            "<region> sample=pedal_noop.wav lokey=21 hikey=108",
            "",
            "<group> volume=-42",
            "<region> sample=harmonics_noop.wav lokey=21 hikey=108",
            "<region> lokey=60 hikey=60",
        ]
    )

    (base_dir / "SalamanderGrandPianoV3.sfz").write_text("\n".join(sfz_lines) + "\n", encoding="utf-8")
    return base_dir


@pytest.fixture
def synthetic_salamander_sfz(tmp_path: Path) -> Path:
    """Reusable pytest fixture providing an offline synthetic Salamander SFZ directory."""
    return build_synthetic_salamander_sfz(tmp_path / "synthetic_salamander")
