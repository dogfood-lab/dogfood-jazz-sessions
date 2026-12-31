# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.5.0] - 2026-12-31

### Added

- [Stroll & Trade](https://dogfood-lab.github.io/dogfood-jazz-sessions/listen/?session=010), a 147-bar instrumental quintet in B♭ minor at 156 BPM. The 3:46.485 studio master comes with piano and quintet MIDI, a spectrogram, a piano roll and liner notes.
- A trade arranger with 19-bar rehearsal, 51-bar club and 147-bar album charts, optional horn resolutions and custom fours. Performed onsets and releases drive both the MIDI and acoustic render.
- Context-sensitive swing and chord rolls, phrase-based horn sample selection and a separate drum reply stream. Regression tests cover the final tenor-to-snare handoff and the 18 MIDI baselines for Sessions 001–009.

### Changed

- Both players open on 010 and respect session links. The controls, measurements, visualizations and cues follow the selected recording.
- The npm catalog includes ten sessions. `urls.pianoMidi` and `urls.quintetMidi` expose the scores, and `urls.quartetMidi` remains the full-band link for existing clients. Rendering remains a checkout feature.

## [0.4.0] - 2026-12-28

### Added & Changed

- **Interactive Jazz Listening Room & WCAG 2.2 Accessibility (`#14`, `#17`, `#26`):**
  - Added the interactive Jazz Listening Room across the landing page and `/listen/`, resolved ARIA tablist keyboard navigation, mute-state sync, and `<main>` landmark defects (`#14`, `#17`), and enabled PR-gated `site` CI validation with build, `npm audit`, and local `pa11y@9.1.1` checks (`#26`).
- **DSP Performance Optimizations (`#15`, `#16`):**
  - Bounded Salamander piano pitch resampling, cached shifted sample prefixes, and indexed SFZ regions (`~6.4x` faster resampling, `#15`).
  - Cached linear reverb buses and vectorized loudness gating in `mix_quartet` (`#16`).
- **CLI, Packaging & Cross-Platform Reliability (`#18`, `#19`, `#20`, `#21`, `#22`, `#23`, `#24`, `#25`):**
  - Declared `[project.scripts]` (`dogfood-jazz-cli`), fixed `[dev]` and `[vocals]` extras, migrated `pyproject.toml` to PEP 639 SPDX `license = "MIT"`, and adopted universal `uv.lock` + `uv sync --frozen` across Python `3.11`/`3.12` CI matrices (`#18`, `#20`, `#21`, `#23`, `#24`).
  - Enforced strict CLI validation, caller CWD preservation, fail-closed `_encode_mp3()` error propagation, cross-platform `resolvePythonBin()` / `isDirectExecution()`, and removed legacy machine-specific Kokoro paths (`#19`, `#21`).
  - Added `.nvmrc` (`22`) and `site` `engines.node >= 22.23.4` (`#22`), plus deterministic DSP and CLI test suites with synthetic SFZ fixtures (`108` pytest + `13` Node tests, `#25`).

## [0.3.0] - 2026-12-27

### Added

- **Session `009` — *"Amber on the Ledger (417)"* Nocturnal Two-Horn Blue Note Quintet + Hammond B3 (`src/jazz_improv/quintet_horns.py`, `presets.py`, `arrangement.py`, `dogfood_jazz_cli.py`, `sessions/009-amber-on-the-ledger/`):**
  - Composed and mastered a `92`-bar (`4m 01s`) C Minor / Eb Major (`94 BPM`, seed `20261227`) 7-movement nocturnal quintet featuring a lyrical `4–1–7` two-horn frontline theme (`build_amber_head`, crossing-free `tenor <= trumpet - 3 st`, `0` sustained avoid notes, `100.0%` strong-beat consonance), Salamander Concert Grand solo (`66` Factor Oracle motif recalls), smoky Tenor Saxophone solo backed by soft Trumpet pads, Ray's `30`-note Upright Bass feature, a `-3.0 dB` Hammond B3 + Leslie 122 Chorale halo, and `4` Void-MLU zero-collision vocal cues from **Celeste**, **Ray**, and **Marcus** (`-18.15 LUFS`, `-1.26 dBFS` peak, `19.25 dB` crest, `0` clips).
- **PAT-045 SFZ Key-Release Sample Gate (`src/rhythm_dsp/salamander_piano.py`):**
  - Ported `dogfood-vocals` `v0.3.0` `PAT-045`: gated `rel*.wav` damper-release noise strictly to sustained holds (`note.duration_sec >= 1.35 s` at `<= 0.006` per-voice gain) so short rhythmic comping chords stay completely free of periodic mechanical key-off clicks (`68/68` `pytest` checks).
- **Landing Page, Handbook & `site-theme@^2.4.0` Polish (`site/`, `README.md`):**
  - Upgraded `@mcptoolshop/site-theme` to `^2.4.0`, wired concise `config.nav` + top-level `Handbook` and `npm` links in `site/src/pages/index.astro`, added branded trailing-slash-safe `site/src/pages/404.astro`, refreshed all 7 handbook pages for the `001`–`009` slate, and documented the cross-repo lessons export into `@mcptoolshop/ai-jam-sessions`.

## [0.2.1] - 2026-12-17

### Added

- **White-Box SVS v4.1 Vocal Prosody & Zero-Phase Envelope-Tilt Laws (`src/rhythm_dsp/vocal_prosody.py`, `character-voices.md`, `#10`):**
  - Codified Dogfood-Lab Vocal Monograph II invariants (`WHITEBOX_SEMBRIDGE_V4_1_SPEC`, `WhiteBoxSvsSpec`), `verify_whitebox_svs_boundary_hygiene` ($M_{\text{tail}} = 3 > C_{\text{ctx}} = 2$ silent KV-cache prompt tail guard $\le -80\text{ dBFS}$ + $0.0\%$ YIN-voiced breath template check), and `apply_zero_phase_envelope_coupled_tilt` (`sosfiltfilt` zero-phase dual-path `RMS ↔ Spectral Tilt` coupling with $4.2\text{–}12\text{ kHz}$ consonant bypass and $61/61$ `pytest` coverage).

## [0.2.0] - 2026-12-14

### Added

- **Session `008` — *"Wake Up"* Five-Piece Blue Note Soul-Jazz & Hard-Bop Quintet (`src/rhythm_dsp/horns.py`, `src/jazz_improv/quintet_horns.py`, `brushed_drums.py`, `arrangement.py`, `roster/characters.json`):**
  - `HornSectionSampler` (`render_jazz_trumpet`, `render_tenor_sax`) loading local `CC0-1.0` multi-velocity Trumpet (`VSCO-2-CE`) and Tenor Saxophone (`VCSL`) WAVs from `.cache/horns/` with YIN `0.0 cent` concert `A4 = 440.0 Hz` micro-tuning, single-pass Catmull-Rom `48 kHz -> 44.1 kHz` resampling, active-body RMS normalization across `stac`/`sus`/`vib` banks, `<= 34 ms` monophonic valve/key legato slurs, delayed terminal vibrato crossfading, Rudy Van Gelder ribbon-mic stage EQ, and a zero-sample pure-DSP lip-reed/conical-bore fallback for headless CI.
  - Two-horn frontline arranger (`build_wake_up_head`, `harmonize_tenor_frontline`, `build_quintet_shout_chorus`, `build_trumpet_background_pads`) guaranteeing crossing-free Blue Note 6ths, *So What* 4ths, and 3rds (`tenor <= trumpet - 3 st`, `0` sustained avoid clashes), paired with hickory maple-rim cross-stick (`GM_SIDE_STICK = 37`), coated 14" stick snare (`GM_SNARE_STICK = 39`), and swinging ride-bell accents (`GM_RIDE_BELL = 53`).
  - Added two saved `off_mic_bandstand` frontline horn characters to `roster/characters.json` (`9` total): **Marcus** (`marcus-brass`, Frontline Jazz Trumpeter, `48 cm @ -14°`, `58% am_eric + 42% am_onyx`) and **Coleman** (`coleman-reed`, Frontline Tenor Saxophonist, `49 cm @ +14°`, `62% am_michael + 38% bm_lewis`).
  - Published `008` — *"Wake Up"* (`G Minor / Bb Major`, `124 BPM`, `132` bars, `4m 22s`, `-16.00 LUFS`, `-1.33 dBFS` peak, `16.99 dB` crest, `0` clips) with 7-track SMF-1 MIDI export (`Frontline Trumpet` & `Frontline Tenor Sax`) and `60/60` `pytest` invariant coverage.
- **Holiday Jazz Trilogy (`Sessions 005–007`, `src/jazz_improv/carols.py`, `presets.py`, `arrangement.py`):**
  - Note-accurate pre-1900 Public-Domain Christmas carol Head scorers (`build_carol_head_events`) that seed the chord-relative $O(N)$ Factor Oracle (`seed_oracle`) so Solo Choruses 1 & 2 improvise authentic thematic variations across three distinct jazz traditions:
    - `005` — *"O Come, O Come, Emmanuel"* (*Veni, Veni, Emmanuel*, 15th-c. Public Domain): Coltrane / Bill Evans `E Dorian / G Lydian` modal ballad (`88 BPM`, `102` bars, `4m 46s`, `-18.00 LUFS`, `0` clips) featuring **Celeste** (`celeste-ribbon`), **Carbon**, and **Ray**.
    - `006` — *"God Rest Ye Merry, Gentlemen"* (16th-c. English carol, Public Domain): Vince Guaraldi / Fifty-Second Street `F Minor / Ab Major` hard-bop club swing (`136 BPM`, `152` bars, `4m 34s`, `-16.63 LUFS`, `0` clips) with natural `ii-V` turnaround breaths and **Carbon** + **Ray** bandstand dialogue.
    - `007` — *"Silent Night"* (*Stille Nacht*, Franz Xaver Gruber 1818, Public Domain): Crescent City `Eb Major / C Minor` `12/8` gospel-soul hymn (`58 BPM`, `64` bars, `4m 32s`, `-19.96 LUFS`, `0` clips) with Allen Toussaint `52 ms` chromatic slip-notes, Tonewheel Hammond B3 + Dual-Rotor Leslie 122 Chorale, key-generalized `Ebmaj9 -> Ab13 -> Abm6 -> Ebmaj9` Minor-Plagal Amen Coda (`C5 -> B4 -> Bb4`), and **Otis** (`otis-crescent`) + **Carbon**.
- **Room-Blended Vintage RCA 44-BX Alto Recipe for Celeste (`roster/characters.json`):**
  - Tuned `celeste-ribbon` (`19.5 cm`, `5,400 Hz` Bessel LPF, `-20.8 LUFS`, `-5.5 dB` direct, `0.43` room send, `14.4 ms` pre-delay, `-1.2 dB` duck) so her snowlit modal alto blends naturally inside the `336 m³` wood-paneled club.

## [0.1.0] - 2026-12-14

### Added

- **Zero-Dependency 5-Layer Mathematical Jazz Improvisation Engine (`src/jazz_improv/`):**
  - Mark Levine $\mathbb{Z}_{12}$ chord-scales (including modal `m7phryg`, Lydian `maj7#11`, minor-plagal `m6` Melodic Minor, and `maj9`), crossing-free $L_1$ Viterbi voice-leading (*So What* quartals, Bill Evans Type A/B rootless glides, Crescent City `Bb13 -> Bbm6 -> Fmaj9` chromatic inner-voice church glides, `100%` $\le 4$-fret playable monotonic 6-string Bossa grips), and metric-hierarchy walking, ballad, and slow-drag `12/8` gospel bass.
  - Strong-beat target lookahead (`0` sustained avoid notes across `969` core solo notes), scale-aware Parker 3- and 4-note enclosures, Allen Toussaint / Ellis Marsalis `52 ms` chromatic gospel slip-notes & `18 ms` pinky-rolled upper-sixth bell double-stops, Schellenberg two-factor Implication-Realization contour, Head-seeded linear $O(N)$ Factor Oracle motif memory, rotated Björklund Euclidean claves ($E(3,8)$ and 3rd-onset rotated $E(5,16)$ `(3,3,4,3,3)`), and KTH swing grid vs. laid-back soloist pocket + Bayesian dynamic accents.
  - Bit-exact `mulberry32` PRNG parity with `@mcptoolshop/ai-jam-sessions` and zero-dependency 480 PPQN SMF-1 `.mid` encoder.
- **Acoustic Quartet, Tonewheel Hammond B3 Chorale & Nylon Guitar DSP (`src/rhythm_dsp/`):**
  - 16-velocity-layer Yamaha C5 Salamander Concert Grand SFZ sampler + Velvet Midnight Pad (`piano+synth` halo), legato free-running tonewheel Hammond B3 (`88 8310 000`) through an `800 Hz` passive-crossover asynchronous Dual-Rotor Leslie 122 on *Chorale* (`hammond_b3.py`), fractional-delay Karplus-Strong pizzicato upright double bass (`68 Hz` / `195 Hz` body modes), Fletcher-Rossing bridge-force modal Spanish cedar classical nylon-string guitar (`nylon_guitar.py`), FM-bronze dark ride + `1/f^0.55` velvet ribbon brushes + Crescent City **Big-Four** (`1, 2&, 4`) pulse, and 336 m³ geometric pre-delay club room mixer (`RT60 = 0.78 s`).
- **Named Bandstand & Featured Vocalist Character Roster (`roster/characters.json`, `characters.py`, `vocal_prosody.py`):**
  - Saved voice recipes and stage chairs for **Carbon** (`carbon-keys`), **Ray** (`ray-wood`), **Clara** (`clara-nylon`), **Celeste** (`celeste-ribbon`), **Julian** (`julian-poet`), **Otis** (`otis-crescent`), and **Keith** (`keith-breath`), distinguishing default `off_mic_bandstand` room murmurs (`50–56 cm`, `165 Hz` HPF, `4.35 kHz` air absorption, `0 dB` ducking) from deliberate `in_the_mic_lead_vocalist` ribbon features (`16.5–22 cm`, including Otis's room-blended `5.1 kHz` vintage RCA 44-BX Crescent City soul baritone and local `"New Orlins"` G2P normalization) and exporting `MusicalVoiceDirective` v1 payloads for `@mcptoolshop/voice-soundboard-core@^1.3.0`.
- **Inaugural 4-Session Full-Length Studio Slate (`sessions/`):**
  - `001` — *"Sodium Rain on Fifth"* (`D Dorian`, `82 BPM`, `4m 37s`, `-17.10 LUFS`, `0` clips)
  - `002` — *"Fifty-Second Street Checkout"* (`F Major` Bebop, `132 BPM`, `4m 06s`, `-16.00 LUFS`, `0` clips)
  - `003` — *"Salt Air & Nylon"* (`A Minor` Euclidean Bossa, `108 BPM`, `4m 07s`, `-17.38 LUFS`, `0` clips)
  - `004` — *"Old Soul, New Orleans"* (`F Major / D Minor` Gospel-Soul Ballad, `72 BPM`, `4m 46s`, `-17.55 LUFS`, `0` clips)
- **Node `>= 22` CLI & Package (`@dogfood-lab/dogfood-jazz-sessions`, `bin/dogfood-jazz.mjs`):**
  - `dogfood-jazz sessions`, `characters`, `show`, `directive`, and `render` subcommands with structured JSON error envelopes, Astro/Starlight landing page & 7-page handbook, and OIDC Trusted Publishing + Immutable Release workflows.
