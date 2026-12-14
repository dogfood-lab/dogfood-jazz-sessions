# Session 001 — *"Sodium Rain on Fifth"*

> **Composed & Improvised by:** Carbon (Antigravity) · `mcp-tool-shop` Studio  
> **Key / Mode:** D Dorian (`Dm9 -> Em7 -> Fmaj7#11 -> G13`, 2 bars/chord)  
> **Tempo:** `82 BPM` (KTH swing $k_{\text{swing}}=0.75$, grid offbeat `+146.2 ms`, laid-back soloist downbeat delay `+24.0 ms`)  
> **Runtime:** `~4:31` (`92` bars across 7 movements + 3D wood-paneled club tail)  
> **Seed:** `19590817` (*Kind of Blue* release date, bit-exact `mulberry32`)  
> **Ensemble:** 16-velocity-layer Yamaha C5 Salamander Concert Grand (CC-BY 3.0) + Velvet Midnight Pad (`piano+synth` halo) + Karplus-Strong Pizzicato Upright Double Bass + Vintage Ribbon-Mic Brushed Jazz Drums + Kokoro-82M Jazz-Club Vocal Prosody Lane (`MusicalVoiceDirective` v1)

![Sodium Rain on Fifth — CQT Spectrogram](spectrogram.png)

## Liner Notes & Story

*2:14 AM in a nearly empty wood-paneled basement club after rain; warm sodium streetlights reflecting on wet asphalt; patient D Dorian So What quartals breathing slowly into a walking second chorus and a singing upright bass feature before drifting back into quiet rain.*

## Seven-Section Flow-State Architecture

| Movement | Bars | Timestamp | Ensemble Texture & Narrative |
| :--- | :--- | :--- | :--- |
| **I. Midnight Rain Intro** | `1–8` | `0:00 – 0:23` | Deep `D2` pedal upright bass + circular brushed snare stir + *So What* quartals & blooming velvet pad; off-mic bandstand murmur (*"Easy now, take your time."*) |
| **II. Thematic Head (A / A')** | `9–24` | `0:23 – 1:10` | Singing D Dorian theme stated in A (`mm. 9–16`) and inflected in A' (`mm. 17–24`), seeding the Factor Oracle motif graph |
| **III. First Solo Chorus** | `25–40` | `1:10 – 1:57` | Lyric, spacious piano exploration (`42%` rest), soft ride kisses; off-mic bandstand affirm (*"Yeah."*) on the turnaround |
| **IV. Second Solo Chorus** | `41–56` | `1:57 – 2:44` | Dynamic crest — drummer opens onto full swung dark ride *spang-a-lang*, upright bass shifts into a 4-beat walk, pianist climbs into upper tessitura (`G4–C6`) with Factor Oracle motif callbacks |
| **V. Upright Bass Feature** | `57–72` | `2:44 – 3:31` | Off-mic bandstand cue (*"Let that bass walk."*); piano RH rests while the Karplus-Strong double bass steps forward (`+3.2 dB`) in singing thumb-position register (`G2–A3`) over whisper brushes & velvet pad |
| **VI. Head Out — Return Home** | `73–88` | `3:31 – 4:18` | Off-mic room cue (*"Right there, bring it home."*) leads the piano back into the recognizable Head melody as bass eases home |
| **VII. Rubato Bell-Tone Coda** | `89–92` | `4:18 – 4:37` | Ascending crystalline *So What* bell tones (`D4 -> G4 -> C5 -> F5 -> A5`) over deep `D2` pedal dissolving into the `0.78 s` club room |

## Master Cuts & Artifacts

| File | Description |
| :--- | :--- |
| `master_studio.mp3` (`master_studio.wav`) | **Flagship Studio Master** — Acoustic Trio + Velvet Midnight Pad + 3D Ribbon-Mic Bandstand Vocals |
| `master_instrumental.mp3` (`master_instrumental.wav`) | **Instrumental Studio Master** — Acoustic Trio + Velvet Midnight Pad (no vocal cues) |
| `master_unplugged_trio.mp3` (`master_unplugged_trio.wav`) | **Unplugged Pure Trio B-Side** — Dry Village Vanguard wood & felt (no pad, no vocals) |
| `stems/{piano,pad,bass,drums,vocals}.wav` | Isolated 44.1 kHz stereo stems (local disk, gitignored) |
| `001-sodium-rain-on-fifth_piano.mid` | 2-track Lead Solo + Comping SMF-1 (480 PPQN) for `ai-jam-sessions` inspection |
| `001-sodium-rain-on-fifth_quartet.mid` | Full 4-track SMF-1 (Lead Solo, Comping, Upright Bass incl. Bass Solo, Brushed Drums ch 9) |
| `piano_roll.svg` & `spectrogram.png` | Pitch-class rainbow roll & CQT spectrogram verified via `@mcptoolshop/ai-jam-sessions@2.11.1` |
| `manifest.json` | Complete deterministic seed, section markers, P-center/TD-PSOLA vocal receipts, and LUFS report |

## Reproduce Locally

```bash
PYTHONPATH=src .venv/Scripts/python.exe src/dogfood_jazz_cli.py \
  --session 001 \
  --out sessions/001-sodium-rain-on-fifth
```
