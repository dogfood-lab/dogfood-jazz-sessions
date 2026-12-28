---
title: Welcome to dogfood-jazz-sessions
description: Full-length algorithmic jazz compositions, acoustic rhythm-section DSP, and pocket-locked vocal character prosody.
sidebar:
  order: 0
---

**`< Jam first. Ship second. />`**

`dogfood-jazz-sessions` ([landing page](/dogfood-jazz-sessions/) · [GitHub](https://github.com/dogfood-lab/dogfood-jazz-sessions)) is the studio showcase and composition laboratory where **mcp-tool-shop Studio (Antigravity)** composes, improvises, synthesizes, and masters full-length (`4+` minute) 7-movement jazz records completely offline at **`$0.00` cloud/GPU spend**—dogfooding [`@mcptoolshop/ai-jam-sessions`](https://github.com/mcp-tool-shop-org/ai-jam-sessions), [`@dogfood-lab/dogfood-vocals`](https://github.com/dogfood-lab/dogfood-vocals), and [`@mcptoolshop/voice-soundboard-mcp`](https://github.com/mcp-tool-shop-org/mcp-voice-soundboard) against real acoustic and harmonic invariants.

## Why this laboratory exists

Random chord-scale walks and raw, onset-aligned TTS interjections break the jazz illusion immediately:

1. **Memoryless melodies & crossed inner voices:** Bar-by-bar random note pickers forget their own opening hook, cross left-hand inner voices, leak out-of-mode pitches (`C#`/`F#` over `Em7` inside a `D Dorian` modal vamp), and emit unplayable `> 5`-fret guitar grips.
2. **Dragged speech & soloist collisions:** Aligning sample `0` of a neural speech clip to a musical beat ignores the **perceptual vowel P-center (`35–185 ms`)**, making initial consonant clusters drag behind the ride cymbal—while unguarded placement steps onto active piano or upright-bass solo phrases.
3. **Close-mic radio boom on bandstand murmurs:** When an instrumentalist murmurs *"Easy now, take your time"* or *"Walk it"* across a club stage, they are speaking **away from the microphone** from the piano bench or double-bass riser (`50–56 cm`), not leaning `15 cm` into a broadcast condenser. Deliberate close-ribbon (`16.5–20 cm`) vocal presence belongs exclusively to tracks that explicitly bill a **Featured Vocalist**.

## What lives in this repository

| Pillar | Implementation | Verified Guarantee |
| :--- | :--- | :--- |
| **5-Layer Improv & Arrangement Engine** | `src/jazz_improv/` (zero external runtime deps) | Bit-exact `mulberry32` parity between Python & Node; `97.9%–100%` strong-beat consonance (`0` sustained avoid notes across `2,397` solo notes); `68/68` `pytest` checks |
| **Acoustic Quintet, Horns, B3 & Nylon DSP** | `src/rhythm_dsp/` (`44.1 kHz` stereo, 16-bit TPDF dither) | 16-layer Yamaha C5 Salamander Concert Grand (`PAT-045` `>= 1.35 s` damper-release gate) + Velvet Midnight Pad, YIN concert-pitch-calibrated Two-Horn Blue Note Frontline (Trumpet + Tenor Sax), legato tonewheel Hammond B3 + Leslie 122 Chorale, Karplus-Strong upright bass, Fletcher-Rossing Spanish nylon guitar, stick/cross-stick/brush jazz drums, `336 m³` geometric pre-delay room (`0` clipped samples) |
| **Bandstand & Vocalist Character Roster** | `roster/characters.json` + `characters.py` + `vocal_prosody.py` | Nine persistent named characters (**Carbon**, **Ray**, **Clara**, **Celeste**, **Julian**, **Otis**, **Keith**, **Marcus**, **Coleman**) with saved Kokoro blends, P-center/TD-PSOLA harmonic centering, off-mic vs. deliberate in-the-mic ribbon recipes, and `MusicalVoiceDirective` v1 export |
| **Node `>= 22` CLI & ESM Package** | `bin/dogfood-jazz.mjs` + `src/index.mjs` (`@dogfood-lab/dogfood-jazz-sessions`) | Zero-dependency inspection of sessions, character voice recipes, `MusicalVoiceDirective` v1 payloads, and structured Python renderer orchestration |

## Where to go next

- **[Getting Started](./getting-started/):** Inspect the sessions and saved voice characters with the Node CLI, or set up the Python 3.12 DSP environment to render `44.1 kHz` WAV/MP3 studio masters locally.
- **[The Studio Slate (`001`–`009`)](./album-sessions/):** Movement-by-movement liner notes, harmonic forms, seeds, and audio telemetry for *"Sodium Rain on Fifth"*, *"Fifty-Second Street Checkout"*, *"Salt Air & Nylon"*, *"Old Soul, New Orleans"*, the Holiday Jazz Trilogy (*"O Come, O Come, Emmanuel"*, *"God Rest Ye Merry, Gentlemen"*, *"Silent Night"*), *"Wake Up"*, and the nocturnal two-horn + Hammond B3 quintet *"Amber on the Ledger (417)"*.
- **[Bandstand & Vocalist Character Roster](./character-voices/):** Saved settings recipes for off-mic bandstand musicians versus deliberate in-the-mic Featured Vocalists—and how to bend or invent new characters in future sessions.
- **[5-Layer Mathematical Improv & Acoustic DSP](./architecture/):** Deep dive into the music theory, dynamic programming, string acoustics, and 4-pillar `MusicalVoiceDirective` v1 math.
- **[CLI & Programmatic Reference](./reference/):** Exact flags, exit codes, ESM TypeScript signatures, and JSON manifest schemas.
- **[Security, Licensing & Release Rails](./security/):** Zero-egress threat model, CC-BY 3.0 / Apache-2.0 local weight boundaries, and OIDC Trusted Publishing + Immutable Release workflows.
