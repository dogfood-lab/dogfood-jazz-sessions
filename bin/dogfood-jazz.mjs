#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { existsSync, realpathSync } from "node:fs";
import { delimiter, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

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
  dogfood-jazz render --session <001..010> --out <dir> [--no-vocals] [--no-stems]
    Session 010 is instrumental. Use --form rehearsal, club or album (default).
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

function parseSubcommandArgs(subcommand, args, options, { maxPositionals = 0 } = {}) {
  const normalizedArgs = [];
  for (let i = 0; i < args.length; i += 1) {
    const token = args[i];
    if (
      token.startsWith("--") &&
      !token.includes("=") &&
      options[token.slice(2)]?.type === "string" &&
      i + 1 < args.length &&
      /^-(?:\d|\.\d)/.test(args[i + 1])
    ) {
      normalizedArgs.push(`${token}=${args[i + 1]}`);
      i += 1;
    } else {
      normalizedArgs.push(token);
    }
  }

  let parsed;
  try {
    parsed = parseArgs({
      args: normalizedArgs,
      options,
      allowPositionals: true,
      strict: true,
    });
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err);
    const code =
      err?.code === "ERR_PARSE_ARGS_UNKNOWN_OPTION"
        ? "UNKNOWN_FLAG"
        : err?.code === "ERR_PARSE_ARGS_INVALID_OPTION_VALUE"
          ? /argument (missing|is ambiguous)/i.test(msg)
            ? "MISSING_FLAG_VALUE"
            : "INVALID_FLAG_VALUE"
          : "INVALID_ARGS";
    throw new JazzCliError(
      code,
      msg,
      `Run \`dogfood-jazz --help\` for valid \`${subcommand}\` options.`,
      false,
      2,
    );
  }
  if (parsed.positionals.length > maxPositionals) {
    throw new JazzCliError(
      "UNEXPECTED_ARGUMENT",
      `Unexpected positional argument '${parsed.positionals[maxPositionals]}' for \`dogfood-jazz ${subcommand}\`.`,
      "Run `dogfood-jazz --help` for usage details.",
      false,
      2,
    );
  }
  return parsed;
}

function parseNumericFlag(raw, { flag, min, max, fallback }) {
  if (raw === undefined) return fallback;
  if (typeof raw !== "string" || raw.trim() === "") {
    throw new JazzCliError(
      "INVALID_FLAG_VALUE",
      `Invalid value '${raw}' for ${flag}. Expected a finite number between ${min} and ${max}.`,
      `Pass a finite number between ${min} and ${max} for ${flag}.`,
      false,
      2,
    );
  }
  const n = Number(raw);
  if (!Number.isFinite(n) || n < min || n > max) {
    throw new JazzCliError(
      "INVALID_FLAG_VALUE",
      `Invalid value '${raw}' for ${flag}. Expected a finite number between ${min} and ${max}.`,
      `Pass a finite number between ${min} and ${max} for ${flag}.`,
      false,
      2,
    );
  }
  return n;
}

function resolveRenderArgs(rawArgs, callerCwd) {
  const resolved = [...rawArgs];
  for (let i = 0; i < resolved.length; i += 1) {
    if (resolved[i] === "--out" && i + 1 < resolved.length) {
      resolved[i + 1] = resolve(callerCwd, resolved[i + 1]);
      i += 1;
    } else if (resolved[i].startsWith("--out=")) {
      const value = resolved[i].slice("--out=".length);
      if (value.length > 0) {
        resolved[i] = `--out=${resolve(callerCwd, value)}`;
      }
    }
  }
  return resolved;
}

export function resolvePythonBin({
  env = process.env,
  platform = process.platform,
  pkgRoot = PKG_ROOT,
  existsSyncFn = existsSync,
  spawnSyncFn = spawnSync,
} = {}) {
  const envPy = env.PYTHON?.trim();
  if (envPy) return envPy;
  const winPy = join(pkgRoot, ".venv", "Scripts", "python.exe");
  const nixPy = join(pkgRoot, ".venv", "bin", "python");
  if (existsSyncFn(winPy)) return winPy;
  if (existsSyncFn(nixPy)) return nixPy;
  if (platform !== "win32") {
    const probe = spawnSyncFn("python3", ["--version"], { env, stdio: "ignore", shell: false });
    if (probe.status === 0) return "python3";
  }
  return "python";
}

function run(argv) {
  if (argv.length === 0) {
    process.stdout.write(HELP_TEXT);
    return;
  }

  const cmd = argv[0];

  if (cmd !== "render" && (argv.includes("--help") || argv.includes("-h"))) {
    process.stdout.write(HELP_TEXT);
    return;
  }

  if (cmd === "--version" || cmd === "-v") {
    if (argv.length > 1) {
      throw new JazzCliError(
        "UNEXPECTED_ARGUMENT",
        `Unexpected argument '${argv[1]}' with ${cmd}.`,
        "Run `dogfood-jazz --version` with no additional arguments.",
        false,
        2,
      );
    }
    process.stdout.write(`${getPackageVersion()}\n`);
    return;
  }

  const subArgs = argv.slice(1);

  if (cmd === "sessions") {
    const { values } = parseSubcommandArgs(
      "sessions",
      subArgs,
      { json: { type: "boolean", default: false } },
      { maxPositionals: 0 },
    );
    const sessions = listSessions();
    if (values.json) {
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
    const { values } = parseSubcommandArgs(
      "characters",
      subArgs,
      { json: { type: "boolean", default: false } },
      { maxPositionals: 0 },
    );
    const roster = loadCharacterRoster();
    if (values.json) {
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
    const { values, positionals } = parseSubcommandArgs(
      "show",
      subArgs,
      { json: { type: "boolean", default: false } },
      { maxPositionals: 1 },
    );
    const target = positionals[0];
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
      if (values.json) {
        process.stdout.write(`${JSON.stringify(session, null, 2)}\n`);
      } else {
        process.stdout.write(
          `Session ${session.sessionNumber}: "${session.title}"\nComposer: ${session.composer}\nKey/Tempo: ${session.key} @ ${session.bpm} BPM (seed ${session.seed})\nRuntime: ${formatDuration(session.durationSec)} (${session.lufsIntegrated} LUFS, ${session.crestDb} dB crest)\nStudio Master: ${session.urls.masterStudioMp3}\nEnsemble MIDI: ${session.urls.quintetMidi ?? session.urls.quartetMidi}\nPiano MIDI: ${session.urls.pianoMidi}\n`,
        );
      }
      return;
    } catch (err) {
      if (!(err instanceof JazzCliError) || err.code !== "UNKNOWN_SESSION") {
        throw err;
      }
      const ch = getCharacter(target);
      if (values.json) {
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
    const { values, positionals } = parseSubcommandArgs(
      "directive",
      subArgs,
      {
        json: { type: "boolean", default: false },
        bpm: { type: "string" },
        chord: { type: "string" },
        swing: { type: "string" },
      },
      { maxPositionals: 1 },
    );
    const target = positionals[0];
    const bpm = parseNumericFlag(values.bpm, { flag: "--bpm", min: 30, max: 300, fallback: 82 });
    const chord = values.chord !== undefined ? String(values.chord) : "Dm9";
    const swingScale = parseNumericFlag(values.swing, {
      flag: "--swing",
      min: 0,
      max: 1,
      fallback: 0.75,
    });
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
    const callerCwd = process.cwd();
    const renderArgs = resolveRenderArgs(subArgs, callerCwd);
    const srcDir = join(PKG_ROOT, "src");
    const pythonPath = process.env.PYTHONPATH ? `${srcDir}${delimiter}${process.env.PYTHONPATH}` : srcDir;
    const pyBin = resolvePythonBin({ env: process.env, pkgRoot: PKG_ROOT });
    const res = spawnSync(pyBin, [pyScript, ...renderArgs], {
      cwd: callerCwd,
      env: { ...process.env, PYTHONPATH: pythonPath },
      stdio: "inherit",
      shell: false,
    });
    if (res.error) {
      throw new JazzCliError(
        "PYTHON_EXEC_FAILED",
        res.error.message,
        'Create the Python 3.12 virtualenv (`uv venv --python 3.12 .venv` and `uv pip install -e ".[dsp,vocals]"`) or ensure `python3` is on PATH before calling `dogfood-jazz render`.',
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
    "Valid commands: sessions, characters, show, directive, render. Run `dogfood-jazz --help`.",
    false,
    2,
  );
}

function isDirectExecution() {
  if (!process.argv[1]) return false;
  const selfPath = fileURLToPath(import.meta.url);
  try {
    return realpathSync(process.argv[1]) === realpathSync(selfPath);
  } catch {
    return resolve(process.argv[1]) === resolve(selfPath);
  }
}

if (isDirectExecution()) {
  try {
    run(process.argv.slice(2));
  } catch (err) {
    emitError(err, process.argv.includes("--json"));
  }
}
