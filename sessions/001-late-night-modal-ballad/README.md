# Session 001 — Late-Night Modal Jazz Ballad

> **Key / Mode:** D Dorian (`Dm9 -> Em7 -> Fmaj7#11 -> G13`, 2 bars/chord, 3 choruses / 24 bars)  
> **Tempo:** `82 BPM` (moderated KTH swing $k_{\text{swing}}=0.75$, grid offbeat `+146.2 ms`, laid-back soloist downbeat delay `+24.0 ms`)  
> **Seed:** `19590817` (*Kind of Blue* release date, bit-exact `mulberry32`)  
> **Instrumentation:** 16-velocity-layer Yamaha C5 Salamander Concert Grand (CC-BY 3.0), Karplus-Strong Pizzicato Upright Acoustic Bass, Vintage Ribbon-Mic Brushed Jazz Drums (+ optional subtle analog pad A/B stem)

![Session 001 CQT Spectrogram](spectrogram.png)

## Audition Files

| File | Description |
| :--- | :--- |
| `mix_trio.wav` / `mix_trio.mp3` | **A — Pure Acoustic Trio** (Concert Grand + Upright Bass + Brushed Drums) |
| `mix_trio_pad.wav` / `mix_trio_pad.mp3` | **B — Trio + Velvet Pad** (Concert Grand + warm stereo midnight pad + Upright Bass + Brushed Drums) |
| `ab_trio_vs_pad.wav` / `ab_trio_vs_pad.mp3` | **Direct 24 s A → B Switch** (Bars 1–4 Pure Trio → Bars 5–8 Trio + Velvet Pad) |
| `stems/piano.wav`, `stems/bass.wav`, `stems/drums.wav` | Isolated stereo instrument stems |
| `modal_ballad_piano.mid` | 2-track Solo + Comping SMF-1 (480 PPQN) for native `ai-jam-sessions` playback & inspection |
| `modal_ballad_quartet.mid` | Full 4-track Trio/Quartet SMF-1 (Solo, Comping, Upright Bass ch 2, Brushed Drums ch 9) |
| `piano_roll.svg` | Pitch-class rainbow piano roll rendered via `@mcptoolshop/ai-jam-sessions@2.11.1` |
| `manifest.json` | Complete deterministic seed, Viterbi voicings, MIR telemetry, and acoustic report |

## Mathematical & Acoustic Telemetry

- **Viterbi Voice-Leading (First Chorus):**
  - `Dm9` `[50, 55, 60, 65, 69]` (`D3-G3-C4-F4-A4` *So What*)
  - `Em7` `[52, 57, 62, 67, 71]` (`E3-A3-D4-G4-B4`, $L_1 = 10$ st)
  - `Fmaj7#11` `[53, 59, 64, 69, 72]` (`F3-B3-E4-A4-C5`, $L_1 = 8$ st)
  - `G13` `[53, 59, 64, 69, 74]` (`F3-B3-E4-A4-D5` Tyner quartal, $L_1 = 2$ st)
- **Symbolic & MIR Benchmarks (`seed=19590817`):**
  - `57` solo notes across `8` breath-length phrases (`43.0%` realized rest density; target `42%`)
  - `100.0%` strong-beat guide-tone/tension targeting · `0` sustained avoid notes
  - Mean melodic interval: `2.77` semitones (Weimar Jazz Database human mean: `2.7` st)
  - `10` Factor Oracle associative motif-recall notes across Chorus 2 & 3
  - Rhythm grid BUR `2.332` → Soloist effective BUR `2.003` via `+24 ms` laid-back downbeat pocket
- **Cross-Repo Verification (`@mcptoolshop/ai-jam-sessions@2.11.1`):**
  - `verifyHarmony` melody consonance: `47` chord tones, `17` tensions, `0` chromatic (`ratio 0.000`), key `all diatonic`
  - BS.1770-4 acoustic audit (`mix_trio.wav`): `0` clipped samples, `0` burst defects, `-1.26 dBFS` peak, `18.81 dB` crest factor

## Reproduce Locally

```bash
python src/dogfood_jazz_cli.py \
  --preset modal_ballad \
  --seed 19590817 \
  --choruses 3 \
  --out sessions/001-late-night-modal-ballad
```
