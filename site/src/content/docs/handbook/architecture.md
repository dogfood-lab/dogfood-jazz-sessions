---
title: 5-Layer Mathematical Improv & Acoustic DSP
description: Inside the Tymoczko/Viterbi voice-leading solver, Factor Oracle motif memory, waveguide/bridge-force string acoustics, and 4-pillar vocal prosody DSP.
sidebar:
  order: 4
---

`dogfood-jazz-sessions` splits improvisation and sound production into two clean, deterministic layers: a zero-dependency symbolic composition engine (`src/jazz_improv/`) and a `44.1 kHz` physical/sample-hybrid studio DSP engine (`src/rhythm_dsp/`).

## Part I — Five-Layer Symbolic Improvisation (`src/jazz_improv/`)

### Layer 1: Z₁₂ Harmonic Geometry & Crossing-Free L₁ Viterbi Voice-Leading (`harmony_viterbi.py`)

Every chord symbol maps onto a Mark Levine Z₁₂ pitch-class set partitioned into **core chord tones**, **available tensions**, and **avoid notes** (for example, `m7phryg` over D Dorian's `Em7` excludes `C#` and `F#` so *So What* modal planing never leaks into `E Dorian`).

Given a bar-by-bar chord chart `C₁, …, C_T`, the comping solver constructs strictly ordered, crossing-free candidate voicings `v = (p₁ < p₂ < … < p_m)` per chord—5-voice Bill Evans *So What* / McCoy Tyner quartals for modal ballads, 4-voice Bill Evans Type A/B rootless grips for bebop, and ≤ 4-fret monotonic 6-string grips (`E2 A2 D3 G3 B3 E4`) for Bossa Nova—and minimizes global Tymoczko L₁ voice-leading work via dynamic programming:

```text
min_{v₁,…,v_T}  Σ_{t=2..T} ( Σ_{i=1..m} |v_{t,i} − v_{t−1,i}|  +  λ_center · |mean(v_t) − μ_reg| )
```

Across `Gm7 → C13` in Session `002`, the solver finds the classic 1-semitone Type A → Type B guide-tone glide (`[Bb3, D4, F4, A4] → [Bb3, D4, E4, A4]`, `F4 → E4`), while across `Bb13 → Bbm6 → Fmaj9` in Session `004`, it realizes the iconic Crescent City minor-plagal church descent (`[F3, Ab3, D4, G4] → [F3, Bb3, Db4, G4] → [F3, A3, C4, G4]`, `D4 → Db4 → C4` while outer `F3` and `G4` bells hold steady).

### Layer 2: Strong-Beat Target Lookahead, Enclosures, Gospel Slip-Notes & Schellenberg I-R (`melody_ir.py`, `arrangement.py`)

Rather than rolling pitches forward blindly, the soloist anchors strong metrical beats (`Beats 1 & 3`) to guide tones (`3rd`, `7th`, `6th`) or rich upper tensions (`9th`, `11th`/`#11`, `13th`) first, achieving **`97.9%–100.0%` strong-beat consonance and `0` sustained avoid notes** across all `2,397` core solo notes in Sessions `001`–`009` (plus crossing-free two-horn Blue Note 6ths, *So What* 4ths, and 3rds in `quintet_horns.py` where `tenor <= trumpet - 3 st` across Sessions `008` and `009`).

- **Scale-Aware Parker Enclosures & Toussaint Slip-Notes:** Before landing on target `T`, the soloist optionally inserts 3-note (`<U_scale, L_chrom> → T`) or 4-note (`<U_scale, L_diat, L_chrom> → T`) bebop enclosures, using the chord-scale upper neighbor `U_scale` (`Bb4` above `A4` on `Fmaj7`) rather than a blind whole-step (`B4`). On `"gospel_ballad"` takes, `_apply_toussaint_gospel_ornaments` adds feathered `52 ms` chromatic blue-note grace slips (`Ab → A`, `B → C`) and `18 ms` pinky-rolled upper-sixth gospel bell double-stops strictly guarded against same-pitch SMF-1 collisions.
- **Schellenberg Two-Factor Implication-Realization:** Interior notes are scored via Softmax temperature `τ` combining pitch proximity, post-leap direction reversal (≥ 6 semitones), and Frieler-Zaddach `30%` upper/lower tessitura boundary restoration (`mean interval 2.25–2.48 st`).

### Layer 3: Head-Seeded Chord-Relative `O(N)` Factor Oracle (`factor_oracle.py`)

To make solos tell a coherent story rather than noodling endlessly, each song's thematic Head (either an original 16-bar `A/A'` theme or a note-accurate pre-1900 Public-Domain carol score in `carols.py`) feeds an IRCAM OMax / Somax2 linear-time **Factor Oracle** over chord-scale-relative `(degree_offset, duration_class)` tuples (`seed_oracle`). During Solo Choruses 1 and 2, suffix-link jumps (`lrs >= 2` with non-immediate suffix anti-loop guards) recall and transpose recognizable melodic shapes from the Head onto new harmony (`49–108` motif-recall notes per track).

### Layer 4: Rotated Björklund Euclidean Claves & WJD Breathing (`rhythm_euclid.py`)

Comping rhythms and Bossa percussion derive from Toussaint's rotated Björklund Euclidean patterns—including `E(3,8) = [1,0,0,1,0,0,1,0]` (`(3,3,2)` tresillo) and the **3rd-onset rotated `E(5,16)`** yielding the authentic Brazilian Bossa Nova clave `(3, 3, 4, 3, 3)`—paired with Weimar Jazz Database (WJD) phrase/rest breathing (`47.0%–58.3%` realized rest density).

### Layer 5: KTH Swing Grid, Laid-Back Soloist Pocket & Bayesian Accents (`microtiming.py`)

Following Friberg & Sundström's KTH empirical measurements, the rhythm-section eighth-note swing ratio decreases linearly with tempo (`SR_grid(BPM) = -0.01 × BPM + 4.1019`), while the soloist delays downbeats by `+10` to `+26 ms` while locking offbeats closer to the ride cymbal—compressing the soloist's effective Beat-Upbeat Ratio (`2.003` vs. `2.332` grid BUR at `82 BPM`) for a relaxed, laid-back pocket.

---

## Part II — Acoustic Ensemble & 4-Pillar Vocal Prosody DSP (`src/rhythm_dsp/`)

- **Salamander Concert Grand (`PAT-045` Release Gate) & Velvet Midnight Pad (`salamander_piano.py`):** 16-velocity-layer Yamaha C5 SFZ sampler with damper-release samples gated strictly to sustained holds (`note.duration_sec >= 1.35 s` at `<= 0.006` per-voice gain, ported from `dogfood-vocals` `PAT-045` to eliminate periodic key-off clicks on short comping chords), paired with a low-passed stereo detuned sawtooth/triangle midnight pad halo.
- **YIN Pitch-Calibrated Two-Horn Blue Note Frontline (`horns.py`, `quintet_horns.py`):** Multi-velocity `CC0-1.0` Jazz Trumpet (`VSCO-2-CE`) and Tenor Saxophone (`VCSL`) sampler auto-calibrated via YIN fundamental tracking to `0.0 cent` concert `A4 = 440.0 Hz`, single-pass Catmull-Rom `48 kHz -> 44.1 kHz` + pitch resampling, active-body RMS normalization across `stac`/`sus`/`vib` banks, `<= 34 ms` monophonic valve/key legato slurs, delayed terminal vibrato crossfading, Rudy Van Gelder ribbon-mic stage EQ, and a zero-sample pure-DSP lip-reed/conical-bore fallback for headless CI. Session `009` pairs the two-horn frontline with a tucked `-3.0 dB` Hammond B3 Chorale halo.
- **Legato Tonewheel Hammond B3 & Dual-Rotor Leslie 122 Chorale (`hammond_b3.py`):** Free-running synchronous equal-tempered tonewheel organ (`88 8310 000` gospel drawbars with manual octave foldback, 9-contact key click, expression swell-pedal arch, and AO-28/6550 soft tube saturation) routed into an `800 Hz` passive-crossover Dual-Rotor Leslie 122 on *Chorale* (`0.80 Hz` upper horn / `0.69 Hz` wooden bass drum with fractional-delay acoustic Doppler and dipole louver AM).
- **Karplus-Strong Spruce Upright Bass (`upright_bass.py`):** Fractional-delay damped waveguide string coupled into `68 Hz` Helmholtz air and `195 Hz` carved-spruce top-plate formants.
- **Fletcher-Rossing Bridge-Force Spanish Nylon Guitar (`nylon_guitar.py`):** Plucked string modes released from static triangular rest (`cos(ω_k·t)` phase alignment) weighted by **bridge driving force** (`F_k ∝ sin(kπβ) / k^0.76` rather than organ-like `1/k^1.5` displacement), nylon stiffness inharmonicity `sqrt(1 + B·k²)`, dual-polarization bridge beating, and `5.5–8.5 ms` `p-i-m-a` Bossa *batida* finger rolls (`18.34 dB` master crest).
- **4-Pillar `MusicalVoiceDirective` v1 Vocal Conditioner (`vocal_prosody.py`):**
  1. **4-Step Vowel-Band P-Center Pre-Roll (`35–185 ms`):** `-32 dB` silence trim + `300–1200 Hz` zero-phase vowel bandpass + `1 ms`-hop ZCR fricative masking + **Void-MLU rest-gap scheduling** (`>= 150 ms` pre-guard, `>= 250 ms` post-guard, `0` note collisions).
  2. **YIN CMNDF + Formant-Preserving TD-PSOLA Harmonic Centering:** Shifts voiced `2 T_0` Hann glottal grains toward non-avoid chord tones (`-0.72` to `+0.44 st`) without altering vocal-tract formants or speaking duration.
  3. **3-Biquad Spherical-Wave Figure-8 Ribbon-Mic & Off-Mic Room EQ:** Models RCA 44-BX proximity lift at `190 Hz` for close front-mic vocalists (`16.5–20 cm`) and engages `165 Hz` proximity roll-off + `4,350 Hz` air absorption for off-mic bandstand chairs (`42–56 cm`).
  4. **Sub-400 ms Active-Speech K-Weighted VAD LUFS Staging:** Switches from `400 ms` BS.1770-4 blocks to `20 ms` (`-25 dB` relative peak) active-speech VAD sub-blocks on `< 500 ms` interjections (`"Yeah."`, `"Walk it."`) so brief affirms never over-boost.

---

## Part III — Upstream Export to `@mcptoolshop/ai-jam-sessions`

This laboratory exists to stress-test musical algorithms under real acoustic mastering before promoting proven laws into `@mcptoolshop/ai-jam-sessions`:

- **Harmony & Frontline Verification:** `verifyHarmony(..., { voicingStyle: "jazz" })` (Bill Evans rootless & *So What* quartals), `verifyTwoHornFrontline` (`tenor <= trumpet - 3 st` & zero avoid clashes from Sessions `008`–`009`), and `auditArrangementBreath` (rest density & lay-out spotlight guard matching `PAT-044`).
- **Studio Vocal Craft & Lessons Catalog:** `auditStudioVocalScorecard` (5-gate glitch forensics + vibrato mastery + expressiveness/breath-swoosh/de-glare checks from `dogfood-vocals v0.3.0`) and `get_production_lessons` (`JAZZ-001..012` + `PAT-*`).

## Session 010 performed trades

The trade composer keeps authored gates and pickups in beats. It converts each performance once, rounding the attack and release independently to 480 PPQN while retaining seconds for the sampler. The generated timing profile `context_v2` uses neighboring subdivisions for swing and one jitter value per grip. Sessions 001–009 retain the legacy profile.

A `Trade` can name a trumpet `catch_midi` after a piano four. Before a drum solo, an optional horn `ending` uses a cue-relative `PerformedNote`. The arranger checks its gate against the outgoing release and the incoming attack. It yields to a drum pickup on the same subdivision unless `double_pickup=True`. Omitting the ending leaves the phrase open.

The horn sampler restarts its sample sequence at phrase boundaries. Stick replies have an independent noise stream. These choices keep the out-head and later ride strokes stable when a reply changes. The acoustic album uses fixed master gains so an edit cannot change the whole track’s level.
