---
title: CLI & Programmatic Reference
description: Complete command, flag, exit-code, and TypeScript/ESM API reference for @dogfood-lab/dogfood-jazz-sessions.
sidebar:
  order: 5
---

## Node CLI (`dogfood-jazz`)

Binary entrypoint: `bin/dogfood-jazz.mjs` (`dogfood-jazz` when installed via npm). Requires **Node.js `>= 22.0.0`** (`0` runtime dependencies).

### Synopsis

```text
dogfood-jazz sessions [--json]
dogfood-jazz characters [--json]
dogfood-jazz show <session-or-character> [--json]
dogfood-jazz directive <character-id> [--bpm <n>] [--chord <sym>] [--swing <0..1>]
dogfood-jazz render --session <001..010> --out <dir> [--form <form>] [--no-vocals] [--no-stems]
dogfood-jazz --version
dogfood-jazz --help
```

### Subcommands

| Subcommand | Arguments & Flags | Description |
| :--- | :--- | :--- |
| `sessions` | `[--json]` | Lists all published studio sessions (`001`–`010`) with key, tempo, duration, integrated LUFS, crest factor, clip count, and raw MP3/MIDI URLs. |
| `characters` | `[--json]` | Lists all saved voice characters in `roster/characters.json` with their stage chair, `mic_mode`, virtual mic distance, pan angle, and Kokoro-82M blend weights. |
| `show` | `<id-or-slug> [--json]` | Prints full liner notes, telemetry, or saved voice recipe for a session (`001`–`010` or slug) or character (`carbon-keys`, `ray-wood`, `clara-nylon`, `celeste-ribbon`, `julian-poet`, `otis-crescent`, `keith-breath`, `marcus-brass`, `coleman-reed`). |
| `directive` | `<character-id> [--bpm <n>] [--chord <sym>] [--swing <0..1>]` | Compiles a saved character recipe into a `@mcptoolshop/voice-soundboard-core@^1.3.0` `MusicalVoiceDirective` v1 JSON payload (defaults: `--bpm 82 --chord Dm9 --swing 0.75`). |
| `render` | `--session <001..010> --out <dir> [--form <form>] [--seed <int>] [--no-vocals] [--no-stems]` | Delegates to the local Python 3.12 DSP studio renderer (`src/dogfood_jazz_cli.py`) inside a repository checkout. |

### Exit Codes & Structured Error Envelope

| Exit Code | Meaning |
| ---: | :--- |
| `0` | Success |
| `1` | Runtime or local synthesis failure (`PYTHON_RENDERER_UNAVAILABLE`, `PYTHON_EXEC_FAILED`, `ROSTER_NOT_FOUND`, `RENDER_FAILED`) |
| `2` | Invalid CLI usage or unknown identifier (`UNKNOWN_COMMAND`, `TARGET_REQUIRED`, `UNKNOWN_SESSION`, `UNKNOWN_CHARACTER`, `MISSING_FLAG_VALUE`, `MISSING_OUT_DIR`) |

When `--json` is passed, errors write a structured JSON envelope to `stderr` with zero raw stack traces:

```json
{
  "code": "UNKNOWN_CHARACTER",
  "message": "No saved jazz character matched 'unknown-voice'.",
  "hint": "Choose one of: carbon-keys, ray-wood, clara-nylon, celeste-ribbon, julian-poet, keith-breath, otis-crescent, marcus-brass, coleman-reed",
  "retryable": false
}
```

---

## Programmatic ESM API (`@dogfood-lab/dogfood-jazz-sessions`)

Typed via `src/index.d.ts`:

```ts
import {
  getPackageVersion,
  listSessions,
  getSession,
  loadCharacterRoster,
  getCharacter,
  toMusicalVoiceDirective,
  JazzCliError,
} from '@dogfood-lab/dogfood-jazz-sessions';

const s001 = getSession('001');
console.log(s001.title, s001.lufsIntegrated, s001.urls.masterStudioMp3);

const directive = toMusicalVoiceDirective('celeste-ribbon', {
  bpm: 82,
  chord: 'Dm9',
  swingScale: 0.75,
});
```

---

## Python Studio Renderer CLI (`src/dogfood_jazz_cli.py`)

```bash
python src/dogfood_jazz_cli.py [options]
```

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--list-characters` | `false` | Print `roster/characters.json` resolved recipes as JSON and exit `0`. |
| `--session <001..010>` | `None` | Render a catalog session from a checkout. |
| `--form <form>` | `album` | Session 010 only. Choose `rehearsal`, `club` or `album`. |
| `--preset <modal_ballad\|bebop_swing\|euclidean_bossa\|gospel_ballad\|modal_emmanuel\|guaraldi_bop_merry\|crescent_silent_night\|wake_up_quintet\|amber_on_the_ledger>` | `modal_ballad` | Render a short-form prototype preset take when `--session` is omitted. |
| `--out <path>` | *(required for render)* | Target directory for `.wav`, `.mp3`, `.mid`, and `manifest.json` outputs. |
| `--seed <uint32>` | Theme/preset seed | Override deterministic `mulberry32` seed. |
| `--choruses <int>` | Preset default | Override chorus count on short-form `--preset` renders. |
| `--bpm <float>` | Preset default | Override tempo on short-form `--preset` renders. |
| `--no-vocals` | `false` | Skip Kokoro-82M vocal synthesis (renders instrumental & unplugged masters cleanly without ONNX weights). |
| `--no-pad` | `false` | Skip `mix_trio_pad` A/B render on short-form `--preset` runs. |
| `--no-stems` | `false` | Skip writing isolated `stems/{piano,pad,bass,drums,vocals}.wav` files. |

## Session 010 artifacts

`urls.pianoMidi` links to the piano score. `urls.quintetMidi` links to the 010 ensemble score and is null for earlier sessions. For compatibility, `urls.quartetMidi` always links to the ensemble score. The raw manifest uses `artifacts.quintet_midi` for 010. Its two alternate MP3 URLs are null. The npm package includes both MIDI files, the manifest and liner notes. Audio streams from the repository.
