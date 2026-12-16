#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import {
  JazzCliError,
  getCharacter,
  getPackageVersion,
  getSession,
  listSessions,
  loadCharacterRoster,
  toMusicalVoiceDirective,
} from "../src/index.mjs";

const PKG_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");

const HELP_TEXT = `dogfood-jazz — Algorithmic jazz compositions, acoustic DSP & vocal character recipes

Usage:
  dogfood-jazz sessions [--json]
  dogfood-jazz characters [--json]
  dogfood-jazz show <session-or-character> [--json]
  dogfood-jazz directive <character-id> [--bpm <n>] [--chord <sym>] [--swing <0..1>]
  dogfood-jazz render --session <001..008> --out <dir> [--no-vocals] [--no-stems]
  dogfood-jazz critic <preflight|audit> [options...]
  dogfood-jazz --version
  dogfood-jazz --help

Exit Codes:
  0  Success
  1  Runtime or synthesis error
  2  Invalid CLI usage or unknown session/character identifier
`;

function formatDuration(sec) {
  const m = Math.floor(sec / 60);
  const s = Math.round(sec - m * 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

function emitError(err, asJson) {
  const structured =
    err instanceof JazzCliError
      ? err
      : new JazzCliError(
          "INTERNAL_ERROR",
          err instanceof Error ? err.message : String(err),
          "Run `dogfood-jazz --help` for usage details.",
          false,
          1,
        );
  if (asJson) {
    process.stderr.write(`${JSON.stringify(structured.toJSON(), null, 2)}\n`);
  } else {
    process.stderr.write(
      `Error [${structured.code}]: ${structured.message}\nHint: ${structured.hint}\n`,
    );
  }
  process.exitCode = structured.exitCode;
}

function parseFlag(args, flag, fallback) {
  const idx = args.indexOf(flag);
  if (idx === -1) return fallback;
  if (idx + 1 >= args.length) {
    throw new JazzCliError(
      "MISSING_FLAG_VALUE",
      `Flag ${flag} requires a value.`,
      "Run `dogfood-jazz --help` for flag syntax.",
      false,
      2,
    );
  }
  return args[idx + 1];
}

function run(argv) {
  const asJson = argv.includes("--json");
  if (argv.length === 0 || argv.includes("--help") || argv.includes("-h")) {
    process.stdout.write(HELP_TEXT);
    return;
  }
  if (argv.includes("--version") || argv.includes("-v")) {
    process.stdout.write(`${getPackageVersion()}\n`);
    return;
  }

  const cmd = argv[0];
  const rest = argv.slice(1).filter((a) => a !== "--json");

  if (cmd === "sessions") {
    const sessions = listSessions();
    if (asJson) {
      process.stdout.write(
        `${JSON.stringify(
          sessions.map(({ manifest: _m, ...summary }) => summary),
          null,
          2,
        )}\n`,
      );
      return;
    }
    for (const s of sessions) {
      process.stdout.write(
        `${s.sessionNumber}  ${s.title} (${s.key}, ${s.bpm} BPM, ${formatDuration(s.durationSec)}) — ${s.lufsIntegrated} LUFS, ${s.clippedSamples} clips\n`,
      );
    }
    return;
  }

  if (cmd === "characters") {
    const roster = loadCharacterRoster();
    if (asJson) {
      process.stdout.write(`${JSON.stringify(roster, null, 2)}\n`);
      return;
    }
    process.stdout.write(`Ethos: ${roster.jazz_ethos}\n\n`);
    for (const ch of roster.characters) {
      const blend = ch.kokoro_blend.map((b) => `${Math.round(b.weight * 100)}% ${b.voice}`).join(" + ");
      process.stdout.write(
        `${ch.id.padEnd(15)} ${ch.name.padEnd(9)} [${ch.mic_mode}] ${ch.acoustics.mic_distance_cm}cm @ ${ch.acoustics.pan_deg}° | ${blend} | ${ch.role}\n`,
      );
    }
    return;
  }

  if (cmd === "show") {
    const target = rest[0];
    if (!target) {
      throw new JazzCliError(
        "TARGET_REQUIRED",
        "Pass a session ID (e.g. 001) or character ID (e.g. carbon-keys) to `dogfood-jazz show`.",
        "Run `dogfood-jazz sessions` or `dogfood-jazz characters` to see valid IDs.",
        false,
        2,
      );
    }
    try {
      const session = getSession(target);
      if (asJson) {
        process.stdout.write(`${JSON.stringify(session, null, 2)}\n`);
      } else {
        process.stdout.write(
          `Session ${session.sessionNumber}: "${session.title}"\nComposer: ${session.composer}\nKey/Tempo: ${session.key} @ ${session.bpm} BPM (seed ${session.seed})\nRuntime: ${formatDuration(session.durationSec)} (${session.lufsIntegrated} LUFS, ${session.crestDb} dB crest)\nStudio Master: ${session.urls.masterStudioMp3}\n`,
        );
      }
      return;
    } catch {
      const ch = getCharacter(target);
      if (asJson) {
        process.stdout.write(`${JSON.stringify(ch, null, 2)}\n`);
      } else {
        process.stdout.write(
          `${ch.name} (${ch.id}) — ${ch.role}\nChair: ${ch.chair}\nMic Mode: ${ch.mic_mode} (${ch.acoustics.mic_distance_cm} cm, ${ch.acoustics.direct_gain_db} dB direct, ${ch.acoustics.reverb_send} room send)\nNotes: ${ch.personality}\n`,
        );
      }
      return;
    }
  }

  if (cmd === "directive") {
    const target = rest[0];
    const bpm = Number(parseFlag(rest, "--bpm", "82"));
    const chord = String(parseFlag(rest, "--chord", "Dm9"));
    const swingScale = Number(parseFlag(rest, "--swing", "0.75"));
    const directive = toMusicalVoiceDirective(target, { bpm, chord, swingScale });
    process.stdout.write(`${JSON.stringify(directive, null, 2)}\n`);
    return;
  }

  if (cmd === "render") {
    const pyScript = join(PKG_ROOT, "src", "dogfood_jazz_cli.py");
    if (!existsSync(pyScript)) {
      throw new JazzCliError(
        "PYTHON_RENDERER_UNAVAILABLE",
        "Local Python DSP renderer (src/dogfood_jazz_cli.py) is only available in a full repository checkout.",
        "Clone https://github.com/dogfood-lab/dogfood-jazz-sessions to render custom WAV/MP3 masters locally.",
        false,
        1,
      );
    }
    const winPy = join(PKG_ROOT, ".venv", "Scripts", "python.exe");
    const nixPy = join(PKG_ROOT, ".venv", "bin", "python");
    const pyBin = existsSync(winPy) ? winPy : existsSync(nixPy) ? nixPy : "python";
    const res = spawnSync(pyBin, [pyScript, ...argv.slice(1)], {
      cwd: PKG_ROOT,
      env: { ...process.env, PYTHONPATH: join(PKG_ROOT, "src") },
      stdio: "inherit",
    });
    if (res.error) {
      throw new JazzCliError(
        "PYTHON_EXEC_FAILED",
        res.error.message,
        "Create the Python 3.12 virtualenv (`uv venv --python 3.12 .venv`) before calling `dogfood-jazz render`.",
        false,
        1,
      );
    }
    process.exitCode = res.status ?? 1;
    return;
  }

  if (cmd === "critic") {
    const criticMod = join(PKG_ROOT, "src", "vocal_critic", "__main__.py");
    if (!existsSync(criticMod)) {
      throw new JazzCliError(
        "PYTHON_CRITIC_UNAVAILABLE",
        "Local Python vocal-critic module (src/vocal_critic/) is only available in a full repository checkout.",
        "Clone https://github.com/dogfood-lab/dogfood-jazz-sessions to run `dogfood-jazz critic` locally.",
        false,
        1,
      );
    }
    const winPy = join(PKG_ROOT, ".venv", "Scripts", "python.exe");
    const nixPy = join(PKG_ROOT, ".venv", "bin", "python");
    const pyBin = existsSync(winPy) ? winPy : existsSync(nixPy) ? nixPy : "python";
    const res = spawnSync(pyBin, ["-m", "vocal_critic", ...argv.slice(1)], {
      cwd: PKG_ROOT,
      env: { ...process.env, PYTHONPATH: join(PKG_ROOT, "src") },
      stdio: "inherit",
    });
    if (res.error) {
      throw new JazzCliError(
        "PYTHON_EXEC_FAILED",
        res.error.message,
        "Create the Python 3.12 virtualenv (`uv venv --python 3.12 .venv`) before calling `dogfood-jazz critic`.",
        false,
        1,
      );
    }
    process.exitCode = res.status ?? 1;
    return;
  }

  throw new JazzCliError(
    "UNKNOWN_COMMAND",
    `Unknown command '${cmd}'.`,
    "Valid commands: sessions, characters, show, directive, render, critic. Run `dogfood-jazz --help`.",
    false,
    2,
  );
}

try {
  run(process.argv.slice(2));
} catch (err) {
  emitError(err, process.argv.includes("--json"));
}
