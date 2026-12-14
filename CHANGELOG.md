# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **Session `004` — *"Old Soul, New Orleans"* (`sessions/004-old-soul-new-orleans/`):**
  - 84-bar (`4m 46s`, `72 BPM`, `seed=19580218`) Crescent City after-hours gospel-blues soul ballad (`Fmaj9 -> A7alt -> Dm9 -> F13 -> Bb13 -> Bbm6 -> Fmaj9 -> C13`) culminating in a 4-bar Minor-Plagal (`Bb13 -> Bbm6 -> Fmaj9`) Amen Coda (`-17.55 LUFS`, `18.35 dB` crest, `0` clipped samples).
  - Added minor-plagal `m6` (Melodic Minor) and `maj9` chord-scale specs, `generate_gospel_soul_candidates` Viterbi church voicings (`D4 -> Db4 -> C4` chromatic descent across `Bb13 -> Bbm6 -> Fmaj9`), `12/8` slow-drag gospel upright bass, New Orleans **Big-Four** (`1, 2&, 4`) brushed drum pocket, and Allen Toussaint / Ellis Marsalis `52 ms` chromatic blue-note slip & upper-sixth bell piano ornamentation.
- **Legato Tonewheel Hammond B3 & Dual-Rotor Leslie 122 Chorale (`src/rhythm_dsp/hammond_b3.py`):**
  - Free-running equal-tempered tonewheel organ (`88 8310 000`), expression swell-pedal breathing, 9-contact key click, AO-28/6550 soft tube saturation, and `800 Hz` passive-crossover asynchronous dual-rotor Leslie 122 Chorale (`0.80 Hz` upper horn / `0.69 Hz` wooden bass rotor).
- **Saved Vocal Character `otis-crescent` (*Otis* · Featured Crescent City Soul Baritone, `roster/characters.json`):**
  - Room-blended `22.0 cm` vintage RCA 44-BX ribbon recipe (`5,100 Hz` dark Bessel rolloff, `-5.6 dB` direct stem, `0.44` wood-room send, `-1.3 dB` midrange comping ducking) with local Crescent City `"New Orlins"` G2P normalization and per-character saved stem acoustic routing in `dogfood_jazz_cli.py`.

## [0.1.0] - 2026-12-14

### Added

- **Zero-Dependency 5-Layer Mathematical Jazz Improvisation Engine (`src/jazz_improv/`):**
  - Mark Levine $\mathbb{Z}_{12}$ chord-scales (including modal `m7phryg` and Lydian `maj7#11`), crossing-free $L_1$ Viterbi voice-leading (*So What* quartals, Bill Evans Type A/B rootless glides, `100%` $\le 4$-fret playable monotonic 6-string Bossa grips), and metric-hierarchy walking/ballad bass.
  - Strong-beat target lookahead (`0` sustained avoid notes), scale-aware Parker 3- and 4-note enclosures, Schellenberg two-factor Implication-Realization contour, Head-seeded linear $O(N)$ Factor Oracle motif memory, rotated Björklund Euclidean claves ($E(3,8)$ and 3rd-onset rotated $E(5,16)$ `(3,3,4,3,3)`), and KTH swing grid vs. laid-back soloist pocket + Bayesian dynamic accents.
  - Bit-exact `mulberry32` PRNG parity with `@mcptoolshop/ai-jam-sessions` and zero-dependency 480 PPQN SMF-1 `.mid` encoder.
- **Acoustic Quartet & Nylon Guitar DSP (`src/rhythm_dsp/`):**
  - 16-velocity-layer Yamaha C5 Salamander Concert Grand SFZ sampler + Velvet Midnight Pad (`piano+synth` halo), fractional-delay Karplus-Strong pizzicato upright double bass (`68 Hz` / `195 Hz` body modes), Fletcher-Rossing bridge-force modal Spanish cedar classical nylon-string guitar (`nylon_guitar.py`), FM-bronze dark ride + `1/f^0.55` velvet ribbon brushes, and 336 m³ geometric pre-delay club room mixer (`RT60 = 0.78 s`).
- **Named Bandstand & Featured Vocalist Character Roster (`roster/characters.json`, `characters.py`, `vocal_prosody.py`):**
  - Saved voice recipes and stage chairs for **Carbon** (`carbon-keys`), **Ray** (`ray-wood`), **Clara** (`clara-nylon`), **Celeste** (`celeste-ribbon`), **Julian** (`julian-poet`), and **Keith** (`keith-breath`), distinguishing default `off_mic_bandstand` room murmurs (`50–56 cm`, `165 Hz` HPF, `4.35 kHz` air absorption, `0 dB` ducking) from deliberate `in_the_mic_lead_vocalist` close-ribbon features (`16.5–20 cm`, `-1.8 dB` midrange comping ducking) and exporting `MusicalVoiceDirective` v1 payloads for `@mcptoolshop/voice-soundboard-core@^1.3.0`.
- **Inaugural 3-Session Full-Length Studio Slate (`sessions/`):**
  - `001` — *"Sodium Rain on Fifth"* (`D Dorian`, `82 BPM`, `4m 37s`, `-17.10 LUFS`, `0` clips)
  - `002` — *"Fifty-Second Street Checkout"* (`F Major` Bebop, `132 BPM`, `4m 06s`, `-16.00 LUFS`, `0` clips)
  - `003` — *"Salt Air & Nylon"* (`A Minor` Euclidean Bossa, `108 BPM`, `4m 07s`, `-17.38 LUFS`, `0` clips)
- **Node `>= 22` CLI & Package (`@dogfood-lab/dogfood-jazz-sessions`, `bin/dogfood-jazz.mjs`):**
  - `dogfood-jazz sessions`, `characters`, `show`, `directive`, and `render` subcommands with structured JSON error envelopes, Astro/Starlight landing page & 7-page handbook, and OIDC Trusted Publishing + Immutable Release workflows.
