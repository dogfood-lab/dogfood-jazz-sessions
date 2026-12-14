<p align="center">
  <img src="assets/logo.jpg" alt="dogfood-jazz-sessions — Jam first. Ship second." width="420" />
</p>

<h1 align="center">dogfood-jazz-sessions</h1>

<p align="center">
  <strong>&lt; Jam first. Ship second. /&gt;</strong><br />
  Five-layer mathematical jazz improvisation lab, acoustic rhythm-section DSP (pizzicato upright bass &amp; brushed jazz drums), and curated audio showcases built alongside <a href="https://github.com/mcp-tool-shop-org/ai-jam-sessions">ai-jam-sessions</a>.
</p>

---

## Architecture

1. **Zero-Dependency 5-Layer Improv Engine (`src/jazz_improv/`):**
   - **Layer 1 — Harmonic Geometry & Viterbi Voice-Leading:** Mark Levine $\mathbb{Z}_{12}$ chord-scales, crossing-free $L_1$ Viterbi solver (*So What* / Tyner quartals, Bill Evans Type A/B rootless, 6-string $\le 4$-fret guitar grips), and metric-hierarchy walking/ballad bass.
   - **Layer 2 — Melodic Syntax:** Strong-beat target lookahead, scale-aware bebop enclosures, and Schellenberg two-factor Implication-Realization contour with Frieler-Zaddach 30% tessitura boundaries.
   - **Layer 3 — Motif Memory:** Chord-scale-relative linear $O(N)$ Factor Oracle (IRCAM OMax / Somax2) with post-suffix loop invariants.
   - **Layer 4 — Rhythm Geometry & Breathing:** Rotated Björklund Euclidean claves ($E(3,8)$ tresillo, 3rd-onset rotated $E(5,16)$ `(3,3,4,3,3)` bossa clave) and WJD phrase/rest envelopes.
   - **Layer 5 — Expressive Microtiming & Dynamics:** KTH tempo-dependent swing grid, laid-back soloist downbeat delay, and Abeßer/Frieler Bayesian dynamic accents.
   - Bit-exact `mulberry32` PRNG parity with `ai-jam-sessions/scripts/p6-stats.ts` + zero-dependency 480 PPQN SMF Format-1 `.mid` encoder.
2. **Acoustic Trio/Quartet Renderer (`src/rhythm_dsp/`):**
   - **Pizzicato Upright Acoustic Bass:** Damped Karplus-Strong waveguide string + double-bass Helmholtz/spruce body resonances.
   - **Brushed Jazz Drum Kit:** Vintage ribbon-mic circular brushed snare stir + taps, dark FM-bronze ride cymbal *spang-a-lang*, 2 & 4 hi-hat chick, feathered bop kick.
   - **16-Velocity-Layer Salamander Concert Grand:** Local SFZ sampler (CC-BY 3.0 Yamaha C5 samples kept untracked in `.cache/salamander/`) + optional velvet ambient pad A/B stem.
   - **Stereo Jazz-Club Mixer:** Shared wood-room reverb, BS.1770-4 loudness metering, and transparent peak ceiling.

## Sessions

| Session | Title | Form / Mode | Tempo | Seed | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [`001`](sessions/001-late-night-modal-ballad/) | Late-Night Modal Jazz Ballad | D Dorian (`Dm9 -> Em7 -> Fmaj7#11 -> G13`) | `82 BPM` | `19590817` | Ready for ear-check |
| `002` | Medium-Swing Bebop ii–V–I Solo | F Major (`Gm7 -> C13 -> Fmaj7 -> D7alt`) | `132 BPM` | `20261214` | Preset wired (`pytest` green) |
| `003` | Euclidean Bossa / Fingerstyle Improv | A Minor (`Am9 -> Dm9 -> G13 -> Cmaj7 -> Fmaj7 -> Bm7b5 -> E7alt -> Am9`) | `108 BPM` | `20261214` | Preset wired (`pytest` green) |

## Quick Start

```bash
uv venv .venv
uv pip install --python .venv/Scripts/python.exe numpy scipy pytest
.venv/Scripts/python.exe -m pytest -v

# Render Session 001 (requires local Salamander Grand V3 SFZ in .cache/salamander/ or SALAMANDER_SFZ_DIR)
PYTHONPATH=src .venv/Scripts/python.exe src/dogfood_jazz_cli.py \
  --preset modal_ballad --seed 19590817 --choruses 3 \
  --out sessions/001-late-night-modal-ballad
```

## License

Code licensed under [MIT](LICENSE). Salamander Grand Piano V3 samples by Alexander Holm are CC-BY 3.0 and are loaded locally from `.cache/salamander/` (never redistributed in this repository).
