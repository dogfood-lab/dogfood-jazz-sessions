---
title: The Inaugural Studio Slate (001–003)
description: Liner notes, 7-movement narrative arcs, harmonic progressions, and studio telemetry for Sessions 001, 002, and 003.
sidebar:
  order: 2
---

Every track in `dogfood-jazz-sessions` is **named and scored around a scene prior to composition**, credited to **`Carbon (Antigravity) · mcp-tool-shop`**, and structured across a **7-movement flow-state jazz architecture** (`4m 06s` to `4m 37s`) so listeners can settle into the room rather than hearing a short loop.

## Shared 7-Movement Form

1. **I. Atmospheric Intro (`8 bars`)** — Sparse pedal upright bass, circular brushed snare stir or nylon clave, soft opening voicings, and an unhurried off-mic bandstand cue setting the room.
2. **II. Thematic Head (`A / A'`, `16 bars`)** — Recognizable melody stated in `A` and subtly inflected in `A'`, seeding the linear $O(N)$ Factor Oracle motif graph.
3. **III. First Solo Chorus (`16–32 bars`)** — Spacious lyric improvisation (`47–58%` rest breathing) drawing motif callbacks from the Head; off-mic pocket affirmation on the turnaround.
4. **IV. Second Solo Chorus — Dynamic Crest (`16–32 bars`)** — Upper-register climb, denser Parker enclosures, 4-beat walking bass, and full swung dark-ride *spang-a-lang*.
5. **V. Upright Double-Bass Feature Solo (`16–24 bars`)** — Lead piano/guitar rests while the Karplus-Strong spruce double bass steps forward (`+3.2 dB`) in singing thumb-position register (`G2–A3`) over whisper brushes and hi-hat foot chick on `2 & 4`.
6. **VI. Head Out — Return Home (`16 bars`)** — Full ensemble reunites on the opening theme (`A + lifted A''`) to resolve the harmonic journey.
7. **VII. Rubato Bell-Tone Coda (`4 bars`)** — Ascending bell harmonics over a deep tonic pedal dissolving into a `2.4 s` cosine fade inside the `0.78 s` wood-paneled room.

---

## Session `001` — *"Sodium Rain on Fifth"*

- **Mode & Progression:** `D Dorian` (`Dm9 → Em7phryg → Fmaj7#11 → G13`, 2 bars per chord, `92` bars)
- **Tempo & Microtiming:** `82 BPM` · KTH swing $k_{\text{swing}} = 0.75$ (`+146.2 ms` offbeat grid, `2.332` grid BUR → `2.003` laid-back `+24.0 ms` soloist BUR)
- **Deterministic Seed:** `19590817` (*Kind of Blue* release date)
- **Runtime & Master Telemetry:** **`4m 37.4s` (`277.374 s`)** · `-17.10 LUFS` · `-1.26 dBFS` peak · `18.08 dB` crest · **`0` clipped samples**
- **Ensemble & Voices:** 16-layer Yamaha C5 Salamander Grand + Velvet Midnight Pad (`+4.0 dB` `1950 Hz` halo) + Upright Double Bass (`43`-note bass feature) + Brushed Jazz Kit + Off-Mic Bandstand Cues (**Clara** `clara-nylon`, **Ray** `ray-wood`, **Carbon** `carbon-keys`)
- **Harmony & Motif Audit:** `155` solo notes · `100.0%` strong-beat consonance (`0` sustained avoid notes; `@mcptoolshop/ai-jam-sessions` `verifyHarmony` `0.000` chromatic ratio) · `49` Factor Oracle motif-recall notes · `304 st` total Viterbi $L_1$ voice-leading cost
- **Repository Files:** [`sessions/001-sodium-rain-on-fifth/`](https://github.com/dogfood-lab/dogfood-jazz-sessions/tree/main/sessions/001-sodium-rain-on-fifth)

> *2:14 AM in a nearly empty wood-paneled basement club after rain; warm sodium streetlights reflecting on wet asphalt; patient D Dorian So What quartals breathing slowly into a walking second chorus and a singing upright bass feature before drifting back into quiet rain.*

---

## Session `002` — *"Fifty-Second Street Checkout"*

- **Key & Progression:** `F Major` Bebop Turnaround (`Gm7 → C13 → Fmaj7 → D7alt`, 1 bar per chord, `132` bars)
- **Tempo & Microtiming:** `132 BPM` · KTH swing $k_{\text{swing}} = 0.75$ (`+80.3 ms` offbeat grid, `2.093` grid BUR → `1.755` laid-back `+18.0 ms` soloist BUR)
- **Deterministic Seed:** `20261214`
- **Runtime & Master Telemetry:** **`4m 06.3s` (`246.253 s`)** · `-16.00 LUFS` · `-1.23 dBFS` peak · `17.06 dB` crest · **`0` clipped samples**
- **Ensemble & Voices:** 16-layer Salamander Grand (1-semitone Bill Evans Type A/B rootless glides + `85` scale-aware Parker enclosures) + Subtle Vintage Club Halo (`+1.6 dB`) + 4/4 Chromatic-Approach Walking Upright Bass (`89`-note bass feature) + Swung Dark Ride / Brushes + Off-Mic Bandstand Cues (**Carbon** `carbon-keys`, **Ray** `ray-wood`)
- **Harmony & Motif Audit:** `415` solo notes · `100.0%` strong-beat consonance (`72.0%` core guide/chord tones, `0` sustained avoid notes) · `94` Factor Oracle motif-recall notes · `574 st` total Viterbi $L_1$ cost
- **Repository Files:** [`sessions/002-fifty-second-street-checkout/`](https://github.com/dogfood-lab/dogfood-jazz-sessions/tree/main/sessions/002-fifty-second-street-checkout)

> *Brisk midnight club bounce — 1-semitone Bill Evans rootless glides (`Gm7 [Bb3,D4,F4,A4] → C13 [Bb3,D4,E4,A4]`), scale-aware Parker 3- and 4-note chromatic enclosures converging onto Beat 1 & 3 guide tones, driving 4/4 walking upright bass, and joyful bandstand encouragement across chorus turns.*

---

## Session `003` — *"Salt Air & Nylon"*

- **Key & Progression:** `A Minor` / `C Major` Brazilian Cycle (`Am9 → Dm9 → G13 → Cmaj7 → Fmaj7 → Bm7b5 → E7alt → Am9`, 1 bar per chord, `108` bars)
- **Tempo & Microtiming:** `108 BPM` · Straight-16th bossa lilt $k_{\text{swing}} = 0.08$ (`1.084` grid BUR → `1.008` gentle `+10.0 ms` lead pocket)
- **Deterministic Seed:** `19610625`
- **Runtime & Master Telemetry:** **`4m 06.9s` (`246.926 s`)** · `-17.38 LUFS` · `-1.26 dBFS` peak · `18.34 dB` crest · **`0` clipped samples**
- **Ensemble & Voices:** Jobim Salamander Concert Grand right-hand melody (`-6.5 dB` nylon unison double) + Gilberto Physically Modeled Spanish Cedar Classical Nylon-String Guitar (`100.0%` $\le 4$-fret playable monotonic 6-string grips plucking the 3rd-onset rotated $E(5,16)$ `(3,3,4,3,3)` Bossa Nova *batida* clave with `5.5–8.5 ms` `p-i-m-a` finger rolls) + Warm Coastal Velvet Pad (`+0.6 dB`) + Beat `1 & 3` Upright Bass (`43`-note bass feature) + Bossa Brushes + Off-Mic Alto Cues (**Clara** `clara-nylon`)
- **Harmony & Motif Audit:** `240` solo notes · `100.0%` strong-beat consonance (`0` sustained avoid notes) · `82` Factor Oracle motif-recall notes · `100.0%` playable 4-fret guitar voicings
- **Repository Files:** [`sessions/003-salt-air-and-nylon/`](https://github.com/dogfood-lab/dogfood-jazz-sessions/tree/main/sessions/003-salt-air-and-nylon)

> *Warm ocean breeze at dusk — hypnotic 3rd-onset rotated $E(5,16)$ `(3,3,4,3,3)` Euclidean bossa nova clave plucked on playable $\le 4$-fret classical nylon-string guitar grips, lyrical Concert Grand lines, alternating thumb bass, and unhurried coastal air.*
