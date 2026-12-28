---
title: Bandstand & Vocalist Character Roster
description: Saved voice recipes, 3D stage chairs, and off-mic vs. deliberate in-the-mic ribbon placement for future jazz performances.
sidebar:
  order: 3
---

Every spoken or sung cue in `dogfood-jazz-sessions` belongs to a **named musician or billed guest vocalist** stored in [`roster/characters.json`](https://github.com/dogfood-lab/dogfood-jazz-sessions/blob/main/roster/characters.json)—never an anonymous random TTS preset.

> [!IMPORTANT]
> **The Bandstand vs. Lead Vocalist Guideline (and the Jazz Escape Hatch):**  
> By default, **instrumentalists speak off-mic from their chairs across the room** (`mic_mode: "off_mic_bandstand"`, `42–56 cm` virtual ribbon distance, `165 Hz` proximity roll-off, `4.35 kHz` air absorption, `-12.2` to `-13.5 dB` direct stem, `0.55–0.68` room reverb send, `0.0 dB` piano ducking).  
> Deliberate **close-miked vocals** (`mic_mode: "in_the_mic_lead_vocalist"`, `16.5–20 cm` RCA 44-BX Figure-8 ribbon proximity bloom, `-1.8` to `-2.0 dB` direct stem, `-1.8` to `-2.0 dB` midrange comping ducking) are reserved for sessions that explicitly bill a **Featured Vocalist** or **Spoken-Word Guest**.  
> *At the same time, this is Jazz:* every chair, blend, and mic distance in `roster/characters.json` is an expressive starting point meant to be bent whenever a song calls for it.

## Saved Character Recipes (`roster/characters.json`)

### 1. Instrumental Bandstand Ensemble (`off_mic_bandstand`)

| Character | ID | Stage Chair & Pan | Kokoro-82M Blend (`Piper Fallback`) | Prosody (`speed` / `layback` / `η`) | Off-Mic Room Recipe |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Carbon** *(Bandleader · Piano & Synth Halo)* | `carbon-keys` | Piano bench (`-18°`) | `72% am_onyx + 28% am_michael` (`en_US-norman-medium`) | `0.86x` · `1.48×` lag · `η = 0.45` (`±1.8 st`) | `52 cm` · `-24.5 LUFS` · `-12.2 dB` direct · `0.62` room · `0 dB` duck |
| **Ray** *(Upright Double Bassist)* | `ray-wood` | Spruce bass riser (`+18°`) | `65% am_onyx + 35% am_adam` (`en_US-ryan-high`) | `0.96x` · `0.42×` lag · `η = 0.38` (`±1.4 st`) | `56 cm` · `-25.5 LUFS` · `-13.0 dB` direct · `0.68` room · `0 dB` duck |
| **Clara** *(Spanish Nylon-String Guitarist)* | `clara-nylon` | Cedar guitar chair (`-16°`) | `68% af_nicole + 32% af_heart` (`en_US-kristin-medium`) | `0.86x` · `1.48×` lag · `η = 0.45` (`±1.8 st`) | `50 cm` · `-24.5 LUFS` · `-12.2 dB` direct · `0.62` room · `0 dB` duck |
| **Keith** *(Pianist Tonal Breath Double)* | `keith-breath` | Piano overhang (`-22°`) | `100% am_onyx` (`en_US-norman-medium`) | `0.90x` · `1.16×` lag · `η = 1.00` *(strict root/5th)* | `42 cm` · `-26.0 LUFS` · `-13.5 dB` direct · `0.55` room · `0 dB` duck |
| **Marcus** *(Frontline Jazz Trumpeter)* | `marcus-brass` | Frontline brass stand (`-14°`) | `58% am_eric + 42% am_onyx` (`en_US-bryce-medium`) | `0.94x` · `0.55×` lag · `η = 0.42` (`±1.6 st`) | `48 cm` · `-24.8 LUFS` · `-12.0 dB` direct · `0.60` room · `0 dB` duck |
| **Coleman** *(Frontline Tenor Saxophonist)* | `coleman-reed` | Frontline reed stand (`+14°`) | `62% am_michael + 38% bm_lewis` (`en_GB-northern_english_male-medium`) | `0.88x` · `1.24×` lag · `η = 0.46` (`±1.8 st`) | `49 cm` · `-24.8 LUFS` · `-12.2 dB` direct · `0.62` room · `0 dB` duck |

### 2. Billed Front-of-Stage Vocalists (`in_the_mic_lead_vocalist`)

When a track bills a vocalist at the front microphone, `dogfood_jazz_cli.py` honors each character's exact saved `direct_gain_db`, `reverb_send`, `predelay_ms`, `hpf_hz`, and `lpf_hz` from `roster/characters.json` and gently ducks `250–2,500 Hz` comping midrange by `duck_comp_db` while they sing or speak—letting **Celeste** (`celeste-ribbon` on Sessions `005` & `009`) and **Otis** (`otis-crescent` on Sessions `004` & `007`) lean into warm `19.5–22 cm` RCA 44-BX ribbons (`5.1–5.4 kHz` Bessel rolloff, `-5.5` to `-5.6 dB` direct, `0.43–0.44` wood-room send) so their voices live naturally inside the wood-paneled club alongside off-mic bandstand murmurs from **Carbon**, **Ray**, **Marcus**, and **Coleman**:

| Character | ID | Stage Position | Kokoro-82M Blend (`Piper Fallback`) | Prosody (`speed` / `layback` / `η`) | In-The-Mic Ribbon Recipe |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Celeste** *(Featured Jazz Alto Vocalist)* | `celeste-ribbon` | Room-blended RCA 44-BX (`0°`) | `58% af_heart + 42% af_nicole` (`en_US-lessac-high`) | `0.84x` · `1.35×` lag · `η = 0.68` (`±2.6 st`) | `19.5 cm` · `5.4 kHz` LPF · `-20.8 LUFS` · `-5.5 dB` direct · `0.43` room · `-1.2 dB` duck |
| **Julian** *(Featured Spoken-Word / Beat Poet)* | `julian-poet` | Front ribbon (`-3°`) | `60% am_michael + 40% bm_george` (`en_GB-alan-medium`) | `0.91x` · `0.95×` lag · `η = 0.60` (`±2.5 st`) | `20.0 cm` · `-18.5 LUFS` · `-2.0 dB` direct · `0.20` room · `-2.0 dB` duck |
| **Otis** *(Featured Crescent City Soul Baritone)* | `otis-crescent` | Room-blended RCA 44-BX (`-4°`) | `78% am_onyx + 22% bm_fable` (`en_US-joe-medium`) | `0.83x` · `1.56×` lag · `η = 0.56` (`±2.2 st`) | `22.0 cm` · `5.1 kHz` LPF · `-21.0 LUFS` · `-5.6 dB` direct · `0.44` room · `-1.3 dB` duck |

## Inspecting & Exporting Recipes via CLI

List the full roster or inspect any individual character:

```bash
dogfood-jazz characters
dogfood-jazz show celeste-ribbon
dogfood-jazz show ray-wood --json
```

Compile any character recipe directly into a [`@mcptoolshop/voice-soundboard-core@^1.3.0`](https://github.com/mcp-tool-shop-org/mcp-voice-soundboard) **`MusicalVoiceDirective` v1** JSON payload for live MCP sessions:

```bash
dogfood-jazz directive celeste-ribbon --bpm 82 --chord Dm9 --swing 0.75
```

```json
{
  "schemaVersion": "musical-voice-directive/v1",
  "characterId": "celeste-ribbon",
  "characterName": "Celeste",
  "role": "Featured Jazz Alto Vocalist",
  "micMode": "in_the_mic_lead_vocalist",
  "archetype": "beat_poet",
  "kokoroBlend": [
    { "voice": "af_heart", "weight": 0.58 },
    { "voice": "af_nicole", "weight": 0.42 }
  ],
  "piperVoice": "en_US-lessac-high",
  "bpm": 82,
  "swingScale": 0.75,
  "laybackMult": 1.35,
  "harmonicCenter": {
    "chord": "Dm9",
    "dampingEta": 0.68,
    "maxShiftSemitones": 2.6,
    "strictRootFifth": false
  },
  "stageAcoustics": {
    "micDistanceCm": 19.5,
    "hpfHz": 120,
    "lpfHz": 5400,
    "targetLufs": -20.8,
    "panDeg": 0,
    "predelayMs": 14.4,
    "directGainDb": -5.5,
    "reverbSend": 0.43,
    "duckCompDb": -1.2
  }
}
```

## Casting Characters in a New Session

In `src/jazz_improv/arrangement.py`, each `SongThemeSpec` takes a `vocal_script` tuple of `(section_anchor, character_id, spoken_line)` entries:

```python
vocal_script=(
    ("intro", "celeste-ribbon", "Midnight rain on warm stone."),
    ("piano_solo_1_end", "ray-wood", "Yeah."),
    ("bass_feature_start", "carbon-keys", "Let that bass walk."),
    ("head_out_start", "celeste-ribbon", "Hold the twilight one bar longer."),
)
```

Notice you can freely mix **deliberate front-mic lead vocals** (`celeste-ribbon`) with **off-mic bandstand murmurs** (`ray-wood`, `carbon-keys`) inside the same performance—the Void-MLU scheduler guarantees zero collisions with solo notes and consecutive vocal lines, while the 3D stage mixer places each person at their exact chair and microphone distance in the `336 m³` club.

## Full-Length Sung Sessions (`SemBridge 44.1 kHz White-Box v4.1` — Monograph II & `dogfood-vocals v0.3.0`)

For full-length sung lead vocals, `src/rhythm_dsp/vocal_prosody.py` enforces the **White-Box v4.1** invariants codified in [`dogfood-lab/dogfood-vocals` Monograph II](https://github.com/dogfood-lab/dogfood-vocals/blob/main/papers/2026-12-17-whitebox-flow-matching-svs-forensics-vocal-shape-atlas-and-scorescope.md) and Waves 18–26 (`PAT-001`–`PAT-046`), now also exported upstream into `@mcptoolshop/ai-jam-sessions` (`vocal_studio_scorecard` and `get_production_lessons`):

1. **Single-Stage Native `44.1 kHz` `ASLP-lab/SemBridge` (`Apache-2.0`) Standard:** Cast character prompts via `Qwen3-TTS-12Hz-1.7B-VoiceDesign` (`06_qwen3_gravel_sage` baritone in `Dm9`, `MIDI 50–65`) or `Kokoro-82M` (`celeste-ribbon` alto in `Fm9` / `Db Major`, `MIDI 53–68`) with deterministic spherical prompt mode `√64 · m / ‖m‖₂` and `M_tail = 3 > C_ctx = 2` patches (`240 ms`) of `-85 dBFS` silent KV-cache padding (`verify_whitebox_svs_boundary_hygiene`).
2. **FP32 Explicit Midpoint (`RK2`) + Tikhonov `CFG-Zero*` (`λ = 6.4`):** Replaces 10-step `bfloat16` Euler and unregularized `CFG-Zero*`, paired with pre-append `stop_head > 0.5` cutoff, `<= 1.20x` patch cap, whole-word `GTSinger` `note_type=3` slurs (`0.0%` Whisper WER), and zero audible synthetic noise breaths (`PAT-035` / `PAT-042` `-32 dB` cosine-ducking of `>= 110 ms` unvoiced `<SP>` gaps).
3. **Zero-Phase Envelope-Coupled Spectral Tilt (`apply_zero_phase_envelope_coupled_tilt`) & 3-Engine Studio Scorecard:** Forward-backward `sosfiltfilt` dual-path tilt keeps `r(RMS, α) ∈ [+0.45, +0.72]` with zero parallel phase-comb notches, gated by 5-gate glitch forensics (incl. Gate 5 octave-jump & `PAT-028` rubato tolerance), vibrato mastery (`PAT-006`/`007`), and expression/de-glare/RMS-cliff checks (`PAT-032`/`036`) before mixing.
