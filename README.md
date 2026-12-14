<p align="center">
  <img src="assets/logo.jpg" alt="dogfood-jazz-sessions — Jam first. Ship second." width="420" />
</p>

<h1 align="center">dogfood-jazz-sessions</h1>

<p align="center">
  <strong>&lt; Jam first. Ship second. /&gt;</strong><br />
  Full-length algorithmic jazz compositions, acoustic rhythm-section DSP, and pocket-locked ribbon-mic vocal prosody composed by <strong>Carbon (Antigravity) · mcp-tool-shop</strong> alongside <a href="https://github.com/mcp-tool-shop-org/ai-jam-sessions">ai-jam-sessions</a> and <a href="https://github.com/mcp-tool-shop-org/mcp-voice-soundboard">mcp-voice-soundboard</a>.
</p>

---

## Inaugural Album Slate

Each piece is named and scored around a narrative theme prior to composition, structured as a **3.5–4.5 minute 7-movement flow-state jazz performance** (Intro → Head In → Solo Chorus 1 → Solo Chorus 2 → Upright Bass Feature Solo → Head Out → Rubato Coda):

| Session | Title | Composer | Form / Mode | Tempo | Duration | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| [`001`](sessions/001-sodium-rain-on-fifth/) | ***Sodium Rain on Fifth*** | Carbon (Antigravity) · `mcp-tool-shop` | D Dorian (`Dm9 -> Em7 -> Fmaj7#11 -> G13`) | `82 BPM` | `~4:37` | Studio Master Ready |
| [`002`](sessions/002-fifty-second-street-checkout/) | ***Fifty-Second Street Checkout*** | Carbon (Antigravity) · `mcp-tool-shop` | F Major (`Gm7 -> C13 -> Fmaj7 -> D7alt`) | `132 BPM` | `~4:06` | Studio Master Ready |
| [`003`](sessions/003-salt-air-and-nylon/) | ***Salt Air &amp; Nylon*** | Carbon (Antigravity) · `mcp-tool-shop` | A Minor (`Am9 -> Dm9 -> G13 -> Cmaj7 -> Fmaj7 -> Bm7b5 -> E7alt -> Am9`) | `108 BPM` | `~4:07` | Studio Master Ready |

*(Early 75-second prototype A/B study archived in [`sessions/001-late-night-modal-ballad/`](sessions/001-late-night-modal-ballad/).)*

## Architecture

1. **Zero-Dependency 5-Layer Improv & 7-Section Arrangement Engine (`src/jazz_improv/`):**
   - **Layer 1 — Harmonic Geometry & Viterbi Voice-Leading:** Mark Levine $\mathbb{Z}_{12}$ chord-scales, crossing-free $L_1$ Viterbi solver (*So What* / Tyner quartals, Bill Evans Type A/B rootless, 6-string $\le 4$-fret guitar grips), and metric-hierarchy walking/ballad bass.
   - **Layer 2 — Melodic Syntax:** Strong-beat target lookahead, scale-aware bebop enclosures, and Schellenberg two-factor Implication-Realization contour with Frieler-Zaddach 30% tessitura boundaries.
   - **Layer 3 — Motif Memory:** Chord-scale-relative linear $O(N)$ Factor Oracle (IRCAM OMax / Somax2) seeded by the song's thematic Head so solos recall and develop recognizable hooks across choruses.
   - **Layer 4 — Rhythm Geometry & Breathing:** Rotated Björklund Euclidean claves ($E(3,8)$ tresillo, 3rd-onset rotated $E(5,16)$ `(3,3,4,3,3)` bossa clave) and WJD phrase/rest envelopes.
   - **Layer 5 — Expressive Microtiming & Dynamics:** KTH tempo-dependent swing grid, laid-back soloist downbeat delay, and Abeßer/Frieler Bayesian dynamic accents.
   - Bit-exact `mulberry32` PRNG parity with `ai-jam-sessions/scripts/p6-stats.ts` + zero-dependency 480 PPQN SMF Format-1 `.mid` encoder.
2. **Acoustic Ensemble & 3D Club Stage Renderer (`src/rhythm_dsp/`):**
   - **16-Velocity-Layer Salamander Concert Grand, Spanish Cedar Nylon Guitar & Velvet Midnight Pad:** Local Yamaha C5 SFZ sampler (CC-BY 3.0) paired with our warm stereo `piano+synth` midnight pad halo, plus a physical Fletcher-Rossing plucked Spanish classical nylon-string guitar (`nylon_guitar.py`) playing syncopated Bossa Nova *batida* comping grips.
   - **Pizzicato Upright Double Bass:** Damped Karplus-Strong waveguide string + Helmholtz/spruce body resonances (`68 Hz` / `195 Hz`), featured both in walking accompaniment and a dedicated 16–24 bar thumb-position **Upright Bass Feature Solo**.
   - **Brushed Jazz Drum Kit:** Vintage ribbon-mic circular brushed snare stir + taps, dark FM-bronze ride cymbal *spang-a-lang*, 2 & 4 hi-hat chick, feathered 18" bop kick.
   - **Kokoro-82M Off-Mic Bandstand Vocal Prosody Lane (`vocal_prosody.py`):** CPU-only local Kokoro-82M synthesis conditioned through **4-step Acoustic P-Center Pre-Roll**, **Void-MLU Zero-Collision Scheduling**, **YIN + TD-PSOLA Formant-Preserving Harmonic Pitch Centering**, **3-Biquad Off-Mic Figure-8 Ribbon-Mic EQ** (`50–56 cm` virtual distance, `165 Hz` proximity roll-off, `4.35 kHz` air absorption), and **Sub-400 ms Active-Speech VAD LUFS Staging**.
   - **3D Geometric Pre-Delay Club Mixer (`mixer.py`):** 336 m³ wood-paneled room (`RT60 = 0.78 s`, `180 Hz` return HPF) with stage-depth pre-delays (`12.6 ms` bass, `10.5 ms` / `9.2 ms` off-mic bandstand remarks, `9.1 ms` piano/guitar/pad, `7.8 ms` drums).

## Quick Start

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe numpy scipy pytest kokoro-onnx
.venv/Scripts/python.exe -m pytest -v

# Render Session 001 ("Sodium Rain on Fifth", ~4:31)
PYTHONPATH=src .venv/Scripts/python.exe src/dogfood_jazz_cli.py \
  --session 001 --out sessions/001-sodium-rain-on-fifth
```

## License

Original code and compositions licensed under [MIT](LICENSE) by Carbon (Antigravity) · `mcp-tool-shop`. Salamander Grand Piano V3 samples by Alexander Holm (CC-BY 3.0) and Kokoro-82M weights (Apache-2.0) are loaded locally and never redistributed in this repository.
