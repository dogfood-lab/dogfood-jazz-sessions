---
title: Getting Started
description: Install and run the dogfood-jazz Node CLI and local Python 3.12 studio DSP renderer.
sidebar:
  order: 1
---

`dogfood-jazz-sessions` offers two complementary entrypoints:

1. **Zero-Dependency Node `>= 22` CLI & ESM Library (`dogfood-jazz`):** Inspect published sessions, liner notes, deterministic MIDI scores, saved character voice recipes, and `MusicalVoiceDirective` v1 payloads with zero Python or audio binaries required.
2. **Local Python `>= 3.11` Acoustic Studio Renderer (`src/dogfood_jazz_cli.py`):** Deterministically compose, improvise, synthesize, and master full `44.1 kHz` stereo WAV and `256 kbps` MP3 studio cuts on pure CPU (`$0.00` GPU/cloud spend).

## 1. Clone & Inspect via Node CLI

Requirements: **Node.js `>= 22.0.0`**.

```bash
git clone https://github.com/dogfood-lab/dogfood-jazz-sessions.git
cd dogfood-jazz-sessions

# Run the Node CLI verification suite
npm test

# List the 9-session studio slate
node bin/dogfood-jazz.mjs sessions

# Inspect Session 009 ("Amber on the Ledger (417)")
node bin/dogfood-jazz.mjs show 009

# Inspect the saved Bandstand & Featured Vocalist character roster
node bin/dogfood-jazz.mjs characters

# Export a @mcptoolshop/voice-soundboard-core MusicalVoiceDirective v1 payload
node bin/dogfood-jazz.mjs directive celeste-ribbon --bpm 94 --chord Cm9
```

Example output from `node bin/dogfood-jazz.mjs sessions`:

```text
001  Sodium Rain on Fifth (D Dorian, 82 BPM, 4:37) — -17.1 LUFS, 0 clips
002  Fifty-Second Street Checkout (F Major, 132 BPM, 4:06) — -16 LUFS, 0 clips
003  Salt Air & Nylon (A Minor, 108 BPM, 4:07) — -17.38 LUFS, 0 clips
004  Old Soul, New Orleans (F Major / D Minor, 72 BPM, 4:46) — -17.55 LUFS, 0 clips
005  O Come, O Come, Emmanuel (E Dorian / G Lydian, 88 BPM, 4:46) — -18 LUFS, 0 clips
006  God Rest Ye Merry, Gentlemen (F Minor / Ab Major, 136 BPM, 4:34) — -16.63 LUFS, 0 clips
007  Silent Night (Eb Major / C Minor, 58 BPM, 4:32) — -19.96 LUFS, 0 clips
008  Wake Up (G Minor / Bb Major, 124 BPM, 4:22) — -16 LUFS, 0 clips
009  Amber on the Ledger (417) (C Minor / Eb Major, 94 BPM, 4:01) — -18.15 LUFS, 0 clips
010  Stroll & Trade (B-flat minor, 156 BPM, 3:46) — -18.49 LUFS, 0 clips
```

## 2. Set Up the Local Python 3.12 DSP Studio

To synthesize full `44.1 kHz` audio masters from scratch, create a Python 3.12 virtual environment and install the CPU-only scientific/TTS packages:

```bash
uv venv --python 3.12 .venv

# Linux / macOS
source .venv/bin/activate

# Windows (PowerShell)
# .venv\Scripts\Activate.ps1

pip install -e ".[dsp,vocals,dev]"
```

Run the music-theory, PRNG parity, SMF-1 MIDI, two-horn quintet harmony, Public-Domain carol head, Hammond B3 Chorale, PAT-045 SFZ damper-release gate, character-roster, and ribbon-EQ invariant suite (`~2.0 s`, no sample packs required):

```bash
pytest -v
```

## 3. Local Acoustic Assets (Never Redistributed in Git)

Full audio rendering uses three open-licensed local asset directories (all excluded via `.gitignore`):

| Asset | License | Expected Local Path | Fallback Behavior |
| :--- | :--- | :--- | :--- |
| **Salamander Grand Piano V3** (`44.1 kHz` 16-bit WAV, 16 velocity layers, Alexander Holm) | `CC-BY 3.0` | `.cache/salamander/SalamanderGrandPianoV3_44.1khz16bit/` (or `SALAMANDER_SFZ_DIR` env var; auto-resolved across git worktrees) | Required for acoustic grand renders (raise structured `RENDER_FAILED` hint if absent) |
| **VSCO-2-CE Trumpet & VCSL Tenor Saxophone** (multi-velocity staccato, sustain & vibrato WAVs) | `CC0-1.0` | `.cache/horns/{trumpet,tenor_sax}/` (auto-resolved across git worktrees; YIN micro-tuned to `A4 = 440.0 Hz`) | Pure-DSP lip-reed brass & conical-bore reed synthesis (`horns.py`) for headless CI |
| **Kokoro-82M v1.0 ONNX** (`kokoro-v1.0.onnx` + `voices-v1.0.bin`) | `Apache-2.0` | `KOKORO_MODEL_DIR` (defaults to local model cache) | Pass `--no-vocals` to render instrumental & unplugged trio masters without ONNX weights |

> [!TIP]
> Ensure `ffmpeg` is available on your `PATH` if you want `dogfood_jazz_cli.py` to automatically encode `256 kbps` `.mp3` masters alongside the lossless 16-bit TPDF-dithered `.wav` files.

## 4. Render Stroll & Trade from a checkout

Use FFmpeg, the DSP extra and Salamander Grand Piano V3. For acoustic horns set `JAZZ_HORNS_CACHE_DIR` to a local directory with VSCO-2-CE `trumpet/{sus,susvib,stac,harmonM-sus}` and VCSL `tenor_sax/{Non-Vibrato,Vibrato,Staccato}` WAV folders. The sampler falls back to synthesized horns without those banks.

```bash
node bin/dogfood-jazz.mjs render --session 010 --form rehearsal --out scratch/010-rehearsal
node bin/dogfood-jazz.mjs render --session 010 --form club --out scratch/010-club
node bin/dogfood-jazz.mjs render --session 010 --form album --out scratch/010-album
```

The 19-, 51- and 147-bar forms each write one instrumental mix, piano and quintet MIDI, a manifest and optional stems. Album is the default.

## 5. Render an earlier session

```bash
# Render Session 009 ("Amber on the Ledger (417)", ~4m 01s) via the Node CLI bridge
node bin/dogfood-jazz.mjs render --session 009 --out scratch/009 --no-stems

# Or invoke the Python renderer directly (with .venv activated)
python src/dogfood_jazz_cli.py \
  --session 009 \
  --out scratch/009 \
  --no-stems
```

Sessions 001–009 write three distinct masters plus deterministic MIDI and auditable receipts:

- `master_studio.{wav,mp3}` — **Flagship Studio Master** (Acoustic Quartet/Trio + Velvet Midnight Pad + Character Vocals)
- `master_instrumental.{wav,mp3}` — **Instrumental Studio Master** (Acoustic Quartet/Trio + Velvet Midnight Pad, no vocals)
- `master_unplugged_trio.{wav,mp3}` — **Pure Unplugged B-Side** (Dry acoustic wood, nylon, felt, and bronze—no synth pad, no vocals)
- `<slug>_piano.mid` & `<slug>_quartet.mid` — 480 PPQN Standard MIDI File Format 1 scores
- `manifest.json` — Seed, 7-section bar/second markers, MIR metrics, per-cue P-center/TD-PSOLA receipts, and BS.1770-4 LUFS reports

Return to the [landing page](/dogfood-jazz-sessions/) or continue to [The Studio Slate (`001`–`010`)](../album-sessions/).
