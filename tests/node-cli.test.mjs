import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import {
  chmodSync,
  copyFileSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { delimiter, dirname, join, resolve } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { resolvePythonBin } from "../bin/dogfood-jazz.mjs";
import {
  JazzCliError,
  getCharacter,
  getPackageVersion,
  getSession,
  listSessions,
  loadCharacterRoster,
  toMusicalVoiceDirective,
} from "../src/index.mjs";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const CLI = join(ROOT, "bin", "dogfood-jazz.mjs");

function runCli(args, options = {}) {
  return spawnSync(process.execPath, [CLI, ...args], {
    cwd: options.cwd ?? ROOT,
    env: options.env ?? process.env,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
    ...options,
  });
}

test("the listening room exposes a named, keyboard-focusable piano roll scroller", () => {
  const source = readFileSync(join(ROOT, "site/src/components/JazzListeningRoom.astro"), "utf8");
  const stage = source.match(/<div\b[^>]*class="jlr-roll-stage"[^>]*>/)?.[0] ?? "";
  assert.match(stage, /\btabindex="0"/);
  assert.match(stage, /\brole="region"/);
  assert.match(stage, /\baria-label="[^"]*piano roll[^"]*"/i);
  assert.match(source, /\.jlr-roll-stage\s*\{[^}]*overflow:\s*auto/);
  assert.match(source, /\.jlr-roll-stage:focus-visible\s*\{[^}]*outline:\s*\d+px solid/);
  // WCAG 2.2 SC 2.4.3 Focus Order: mobile layout must not visually reorder .jlr-deck above .jlr-rail
  assert.doesNotMatch(source, /\.jlr-deck\s*\{[^}]*\border\s*:\s*-/);
});

test("character roster persists off-mic bandstand and deliberate in-the-mic vocalist recipes", () => {
  const roster = loadCharacterRoster();
  assert.equal(roster.schema_version, "dogfood-jazz-character-roster/v1");
  assert.ok(roster.characters.length >= 9);

  const marcus = getCharacter("marcus-brass");
  assert.equal(marcus.mic_mode, "off_mic_bandstand");
  assert.equal(marcus.name, "Marcus");
  const coleman = getCharacter("coleman-reed");
  assert.equal(coleman.mic_mode, "off_mic_bandstand");
  assert.equal(coleman.name, "Coleman");

  const carbon = getCharacter("carbon-keys");
  assert.equal(carbon.mic_mode, "off_mic_bandstand");
  assert.ok(carbon.acoustics.mic_distance_cm >= 45);
  assert.equal(carbon.acoustics.duck_comp_db, 0);

  const celeste = getCharacter("celeste-ribbon");
  assert.equal(celeste.mic_mode, "in_the_mic_lead_vocalist");
  assert.ok(celeste.acoustics.mic_distance_cm <= 22);
  assert.ok(celeste.acoustics.duck_comp_db < 0);

  const otis = getCharacter("otis-crescent");
  assert.equal(otis.mic_mode, "in_the_mic_lead_vocalist");
  assert.equal(otis.acoustics.mic_distance_cm, 22);
  assert.ok(otis.acoustics.reverb_send >= 0.4);
  const otisDirective = toMusicalVoiceDirective("otis-crescent", { bpm: 72, chord: "Bbm6", swingScale: 0.86 });
  assert.equal(otisDirective.archetype, "beat_poet");
  assert.equal(otisDirective.characterId, "otis-crescent");

  // Legacy archetype alias backward compatibility
  assert.equal(getCharacter("bandstand_affirm").id, "ray-wood");
  assert.equal(getCharacter("midnight_aside_alto").id, "clara-nylon");

  const directive = toMusicalVoiceDirective("celeste-ribbon", { bpm: 82, chord: "Dm9" });
  assert.equal(directive.schemaVersion, "musical-voice-directive/v1");
  assert.equal(directive.characterId, "celeste-ribbon");
  assert.equal(directive.micMode, "in_the_mic_lead_vocalist");
});

test("published sessions expose ten studio masters with zero clipped samples", () => {
  const sessions = listSessions();
  assert.equal(sessions.length, 10);
  for (const s of sessions) {
    if (s.sessionNumber === "010") assert.equal(s.durationSec, 226.485);
    else assert.ok(s.durationSec >= 240, `${s.slug} duration < 240s`);
    assert.equal(s.clippedSamples, 0);
    assert.ok(s.urls.masterStudioMp3.endsWith("/master_studio.mp3"));
  }
  assert.equal(getSession("001").title, "Sodium Rain on Fifth");
  assert.equal(getSession("002").title, "Fifty-Second Street Checkout");
  assert.equal(getSession("003").title, "Salt Air & Nylon");
  assert.equal(getSession("004").title, "Old Soul, New Orleans");
  assert.equal(getSession("005").title, "O Come, O Come, Emmanuel");
  assert.equal(getSession("006").title, "God Rest Ye Merry, Gentlemen");
  assert.equal(getSession("007").title, "Silent Night");
  assert.equal(getSession("008").title, "Wake Up");
  assert.equal(getSession("009").title, "Amber on the Ledger (417)");
});

test("010 exposes the quintet to both new and legacy MIDI clients", () => {
  const s = getSession("010");
  assert.equal(s.title, "Stroll & Trade");
  assert.equal(s.vocalCues, 0);
  assert.equal(s.urls.masterInstrumentalMp3, null);
  assert.equal(s.urls.masterUnpluggedMp3, null);
  assert.equal(s.urls.quartetMidi, s.urls.quintetMidi);
  assert.match(s.urls.quintetMidi, /_quintet\.mid$/);
  assert.match(s.urls.pianoMidi, /_piano\.mid$/);
  assert.equal(getSession("009").urls.quintetMidi, null);
  assert.match(getSession("009").urls.quartetMidi, /_quartet\.mid$/);
  for (const id of [s.sessionNumber, s.slug]) {
    const res = runCli(["show", id, "--json"]);
    assert.equal(res.status, 0);
    assert.deepEqual(JSON.parse(res.stdout), s);
  }
  for (const file of Object.values(s.manifest.artifacts)) {
    assert.ok(existsSync(join(ROOT, "sessions", s.slug, file)), file);
  }
});

test("shipped CLI binary satisfies --version, --help, JSON commands, and structured exit code 2 on bad args", () => {
  const ver = runCli(["--version"]);
  assert.equal(ver.status, 0);
  assert.equal(ver.stdout.trim(), getPackageVersion());

  const chars = runCli(["characters", "--json"]);
  assert.equal(chars.status, 0);
  const parsedChars = JSON.parse(chars.stdout);
  assert.ok(parsedChars.characters.some((c) => c.id === "celeste-ribbon"));

  const sess = runCli(["sessions", "--json"]);
  assert.equal(sess.status, 0);
  assert.equal(JSON.parse(sess.stdout).length, 10);

  const showChar = runCli(["show", "ray-wood", "--json"]);
  assert.equal(showChar.status, 0);
  assert.equal(JSON.parse(showChar.stdout).name, "Ray");

  const bad = runCli(["unknown-subcommand", "--json"]);
  assert.equal(bad.status, 2);
  const errObj = JSON.parse(bad.stderr);
  assert.equal(errObj.code, "UNKNOWN_COMMAND");
  assert.equal(typeof errObj.hint, "string");
  assert.equal(errObj.retryable, false);
});

test("CLI --help, -h, empty args, and -v print usage and version", () => {
  for (const args of [[], ["--help"], ["-h"]]) {
    const res = runCli(args);
    assert.equal(res.status, 0);
    assert.match(res.stdout, /Usage:/);
    assert.match(res.stdout, /dogfood-jazz render --session/);
  }

  const shortVer = runCli(["-v"]);
  assert.equal(shortVer.status, 0);
  assert.equal(shortVer.stdout.trim(), getPackageVersion());
});

test("CLI text-mode sessions, characters, and show format human-readable output and errors", () => {
  const sessions = runCli(["sessions"]);
  assert.equal(sessions.status, 0);
  assert.match(sessions.stdout, /001\s+Sodium Rain on Fifth/);
  assert.match(sessions.stdout, /\d+:\d{2}/);
  assert.match(sessions.stdout, /LUFS, 0 clips/);

  const characters = runCli(["characters"]);
  assert.equal(characters.status, 0);
  assert.match(characters.stdout, /^Ethos:/);
  assert.match(characters.stdout, /celeste-ribbon/);
  assert.match(characters.stdout, /in_the_mic_lead_vocalist/);

  const showSessionText = runCli(["show", "001"]);
  assert.equal(showSessionText.status, 0);
  assert.match(showSessionText.stdout, /Session 001: "Sodium Rain on Fifth"/);
  assert.match(showSessionText.stdout, /Runtime: \d+:\d{2}/);

  const showSessionJson = runCli(["show", "001", "--json"]);
  assert.equal(showSessionJson.status, 0);
  assert.equal(JSON.parse(showSessionJson.stdout).title, "Sodium Rain on Fifth");

  const showCharText = runCli(["show", "ray-wood"]);
  assert.equal(showCharText.status, 0);
  assert.match(showCharText.stdout, /Ray \(ray-wood\)/);
  assert.match(showCharText.stdout, /Mic Mode: off_mic_bandstand/);

  const missingTargetJson = runCli(["show", "--json"]);
  assert.equal(missingTargetJson.status, 2);
  assert.equal(JSON.parse(missingTargetJson.stderr).code, "TARGET_REQUIRED");

  const missingTargetText = runCli(["show"]);
  assert.equal(missingTargetText.status, 2);
  assert.match(missingTargetText.stderr, /Error \[TARGET_REQUIRED\]:/);
  assert.match(missingTargetText.stderr, /Hint:/);

  const unknownText = runCli(["show", "does-not-exist"]);
  assert.equal(unknownText.status, 2);
  assert.match(unknownText.stderr, /Error \[UNKNOWN_CHARACTER\]:/);
  assert.match(unknownText.stderr, /Hint:/);
});

test("CLI directive parses default and custom flags and rejects missing flag values", () => {
  const defaultDir = runCli(["directive", "celeste-ribbon"]);
  assert.equal(defaultDir.status, 0);
  const parsedDefault = JSON.parse(defaultDir.stdout);
  assert.equal(parsedDefault.characterId, "celeste-ribbon");
  assert.equal(parsedDefault.bpm, 82);
  assert.equal(parsedDefault.harmonicCenter.chord, "Dm9");

  const customDir = runCli([
    "directive",
    "otis-crescent",
    "--bpm",
    "96",
    "--chord",
    "Cm9",
    "--swing",
    "0.65",
  ]);
  assert.equal(customDir.status, 0);
  const parsedCustom = JSON.parse(customDir.stdout);
  assert.equal(parsedCustom.characterId, "otis-crescent");
  assert.equal(parsedCustom.bpm, 96);
  assert.equal(parsedCustom.harmonicCenter.chord, "Cm9");
  assert.equal(parsedCustom.swingScale, 0.65);

  const missingVal = runCli(["directive", "celeste-ribbon", "--bpm"]);
  assert.equal(missingVal.status, 2);
  assert.match(missingVal.stderr, /Error \[MISSING_FLAG_VALUE\]:/);

  const missingValJson = runCli(["directive", "celeste-ribbon", "--chord", "--json"]);
  assert.equal(missingValJson.status, 2);
  assert.equal(JSON.parse(missingValJson.stderr).code, "MISSING_FLAG_VALUE");
});

test("CLI render delegates to src/dogfood_jazz_cli.py and handles missing renderer and python errors", () => {
  const tmpPkg = mkdtempSync(join(tmpdir(), "dogfood-jazz-cli-pkg-"));
  const shimDir = mkdtempSync(join(tmpdir(), "dogfood-jazz-py-shim-"));
  try {
    mkdirSync(join(tmpPkg, "bin"));
    mkdirSync(join(tmpPkg, "src"));
    const linkedCli = join(tmpPkg, "bin", "dogfood-jazz.mjs");
    let usedSymlink = true;
    const linkOrCopy = (src, dest) => {
      try {
        symlinkSync(src, dest);
      } catch (err) {
        if (process.platform === "win32" && err?.code === "EPERM") {
          usedSymlink = false;
          copyFileSync(src, dest);
        } else {
          throw err;
        }
      }
    };
    linkOrCopy(CLI, linkedCli);
    linkOrCopy(join(ROOT, "src", "index.mjs"), join(tmpPkg, "src", "index.mjs"));

    const runLinked = (args, env = process.env) => {
      const nodeArgs = usedSymlink ? ["--preserve-symlinks-main", linkedCli, ...args] : [linkedCli, ...args];
      return spawnSync(process.execPath, nodeArgs, {
        cwd: tmpPkg,
        env,
        encoding: "utf8",
        stdio: ["ignore", "pipe", "pipe"],
      });
    };

    // 1. Missing src/dogfood_jazz_cli.py -> PYTHON_RENDERER_UNAVAILABLE (exit 1)
    const missingPy = runLinked(["render", "--session", "001", "--json"]);
    assert.equal(missingPy.status, 1);
    assert.equal(JSON.parse(missingPy.stderr).code, "PYTHON_RENDERER_UNAVAILABLE");

    // 2. Present src/dogfood_jazz_cli.py without .venv -> delegates to python3/python on PATH
    writeFileSync(
      join(tmpPkg, "src", "dogfood_jazz_cli.py"),
      [
        "import json, os, signal, sys",
        'if len(sys.argv) > 1 and sys.argv[1] == "--list-characters":',
        '    print(json.dumps({"delegated": True, "script": __file__, "pythonpath": os.environ.get("PYTHONPATH", "")}))',
        "    raise SystemExit(0)",
        'if len(sys.argv) > 1 and sys.argv[1] == "--kill-self":',
        '    if hasattr(signal, "SIGTERM") and os.name != "nt":',
        "        os.kill(os.getpid(), signal.SIGTERM)",
        "    raise SystemExit(1)",
        'sys.stderr.write(\'{"code":"MISSING_OUT_DIR"}\\n\')',
        "raise SystemExit(2)",
      ].join("\n") + "\n",
      "utf8",
    );

    // 2a. Missing python binary on PATH -> PYTHON_EXEC_FAILED (exit 1)
    const noPy = runLinked(["render", "--list-characters", "--json"], { PATH: "" });
    assert.equal(noPy.status, 1);
    assert.equal(JSON.parse(noPy.stderr).code, "PYTHON_EXEC_FAILED");

    // 2b. Fast python shim at BOTH python3 and python verifies script path, PYTHONPATH, args, exit codes, and signal null status
    const posixShimBody =
      [
        "#!/bin/sh",
        'if [ "$1" = "--version" ]; then',
        '  echo "Python 3.12.0"',
        "  exit 0",
        "fi",
        'if [ "$2" = "--list-characters" ]; then',
        '  printf \'{"delegated":true,"script":"%s","pythonpath":"%s"}\\n\' "$1" "$PYTHONPATH"',
        "  exit 0",
        "fi",
        'if [ "$2" = "--kill-self" ]; then',
        "  kill -TERM $$",
        "fi",
        'printf \'{"code":"MISSING_OUT_DIR"}\\n\' >&2',
        "exit 2",
      ].join("\n") + "\n";

    for (const binName of ["python3", "python"]) {
      const shimPath = join(shimDir, binName);
      writeFileSync(shimPath, posixShimBody, "utf8");
      chmodSync(shimPath, 0o755);
      if (process.platform === "win32") {
        writeFileSync(join(shimDir, `${binName}.cmd`), "@python %*\r\n", "utf8");
      }
    }

    const { PYTHON: _ignoredPy, ...baseEnv } = process.env;
    const shimEnv = {
      ...baseEnv,
      PATH: `${shimDir}${delimiter}${process.env.PATH ?? ""}`,
    };

    const listRes = runLinked(["render", "--list-characters"], shimEnv);
    assert.equal(listRes.status, 0, listRes.stderr);
    const delegated = JSON.parse(listRes.stdout);
    assert.equal(delegated.delegated, true);
    assert.ok(delegated.script.endsWith(join("src", "dogfood_jazz_cli.py")));
    assert.ok(delegated.pythonpath.endsWith("src"));

    const missingOut = runLinked(["render", "--session", "001"], shimEnv);
    assert.equal(missingOut.status, 2);
    assert.equal(JSON.parse(missingOut.stderr).code, "MISSING_OUT_DIR");

    const killed = runLinked(["render", "--kill-self"], shimEnv);
    assert.equal(killed.status, 1);
  } finally {
    rmSync(tmpPkg, { recursive: true, force: true });
    rmSync(shimDir, { recursive: true, force: true });
  }
});

test("resolvePythonBin honors PYTHON env override and falls back to python3 on POSIX", () => {
  const probeEnv = { PATH: "/custom/shim" };
  let capturedOpts;
  const fromEnv = resolvePythonBin({
    env: { PYTHON: "/custom/bin/python3.12" },
    platform: "linux",
    existsSyncFn: () => true,
    spawnSyncFn: () => ({ status: 0 }),
  });
  assert.equal(fromEnv, "/custom/bin/python3.12");

  const posixFallback = resolvePythonBin({
    env: probeEnv,
    platform: "linux",
    existsSyncFn: () => false,
    spawnSyncFn: (cmd, _args, opts) => {
      capturedOpts = opts;
      return { status: cmd === "python3" ? 0 : 1 };
    },
  });
  assert.equal(posixFallback, "python3");
  assert.equal(capturedOpts?.env, probeEnv);

  const posixNoPython3 = resolvePythonBin({
    env: {},
    platform: "darwin",
    existsSyncFn: () => false,
    spawnSyncFn: () => ({ status: 1 }),
  });
  assert.equal(posixNoPython3, "python");

  const winFallback = resolvePythonBin({
    env: {},
    platform: "win32",
    existsSyncFn: () => false,
    spawnSyncFn: () => {
      throw new Error("should not probe python3 on win32");
    },
  });
  assert.equal(winFallback, "python");
});

test("CLI strictly rejects unknown flags, unexpected arguments, and invalid numeric options with exit code 2", () => {
  const bogus = runCli(["sessions", "--bogus-flag", "--json"]);
  assert.equal(bogus.status, 2);
  assert.equal(JSON.parse(bogus.stderr).code, "UNKNOWN_FLAG");

  const extraPos = runCli(["sessions", "extra-arg", "--json"]);
  assert.equal(extraPos.status, 2);
  assert.equal(JSON.parse(extraPos.stderr).code, "UNEXPECTED_ARGUMENT");

  const showExtra = runCli(["show", "001", "extra-arg", "--json"]);
  assert.equal(showExtra.status, 2);
  assert.equal(JSON.parse(showExtra.stderr).code, "UNEXPECTED_ARGUMENT");

  const nanBpm = runCli(["directive", "carbon-keys", "--bpm", "notanumber", "--json"]);
  assert.equal(nanBpm.status, 2);
  assert.equal(JSON.parse(nanBpm.stderr).code, "INVALID_FLAG_VALUE");

  const negBpm = runCli(["directive", "carbon-keys", "--bpm", "-50", "--swing", "999", "--json"]);
  assert.equal(negBpm.status, 2);
  assert.equal(JSON.parse(negBpm.stderr).code, "INVALID_FLAG_VALUE");

  const eqBounds = runCli(["directive", "carbon-keys", "--bpm=-50", "--swing=999", "--json"]);
  assert.equal(eqBounds.status, 2);
  assert.equal(JSON.parse(eqBounds.stderr).code, "INVALID_FLAG_VALUE");

  const badSwing = runCli(["directive", "carbon-keys", "--bpm", "90", "--swing", "1.5", "--json"]);
  assert.equal(badSwing.status, 2);
  assert.equal(JSON.parse(badSwing.stderr).code, "INVALID_FLAG_VALUE");

  const missingBpm = runCli(["directive", "carbon-keys", "--bpm"]);
  assert.equal(missingBpm.status, 2);
  assert.match(missingBpm.stderr, /Error \[MISSING_FLAG_VALUE\]:/);

  const missingChordJson = runCli(["directive", "carbon-keys", "--chord", "--json"]);
  assert.equal(missingChordJson.status, 2);
  assert.equal(JSON.parse(missingChordJson.stderr).code, "MISSING_FLAG_VALUE");

  // Library-level validation in toMusicalVoiceDirective()
  for (const invalidOpts of [
    { bpm: Number.NaN },
    { bpm: -50 },
    { bpm: 29 },
    { bpm: 301 },
    { bpm: "notanumber" },
    { swingScale: Number.NaN },
    { swingScale: -0.1 },
    { swingScale: 999 },
    { swingScale: "bad" },
  ]) {
    assert.throws(
      () => toMusicalVoiceDirective("carbon-keys", invalidOpts),
      (err) => err instanceof JazzCliError && err.exitCode === 2 && err.code === "INVALID_OPTION_VALUE",
    );
  }

  // Inclusive boundary values succeed
  const minDirective = toMusicalVoiceDirective("carbon-keys", { bpm: 30, swingScale: 0 });
  assert.equal(minDirective.bpm, 30);
  assert.equal(minDirective.swingScale, 0);
  const maxDirective = toMusicalVoiceDirective("carbon-keys", { bpm: 300, swingScale: 1 });
  assert.equal(maxDirective.bpm, 300);
  assert.equal(maxDirective.swingScale, 1);
});

test("show surfaces MANIFEST_PARSE_ERROR instead of UNKNOWN_CHARACTER on malformed manifest JSON", () => {
  const badSessionDir = join(ROOT, "sessions", "999-test-malformed-manifest");
  mkdirSync(badSessionDir, { recursive: true });
  writeFileSync(join(badSessionDir, "manifest.json"), "{ invalid json", "utf8");
  try {
    assert.throws(
      () => listSessions(),
      (err) =>
        err instanceof JazzCliError &&
        err.code === "MANIFEST_PARSE_ERROR" &&
        err.message.includes("999-test-malformed-manifest"),
    );

    const res = runCli(["show", "001", "--json"]);
    assert.equal(res.status, 1);
    const errObj = JSON.parse(res.stderr);
    assert.equal(errObj.code, "MANIFEST_PARSE_ERROR");
    assert.ok(errObj.message.includes("999-test-malformed-manifest"));
  } finally {
    rmSync(badSessionDir, { recursive: true, force: true });
  }
});

test("render forwards --help to Python renderer and works from an external caller CWD", () => {
  const callerCwd = mkdtempSync(join(tmpdir(), "dogfood-jazz-cwd-"));
  try {
    const help = runCli(["render", "--help"], { cwd: callerCwd });
    assert.equal(help.status, 0, help.stderr);
    assert.ok(help.stdout.includes("--list-characters"));
    assert.ok(help.stdout.includes("--out OUT"));

    const chars = runCli(["render", "--list-characters"], { cwd: callerCwd });
    assert.equal(chars.status, 0, chars.stderr);
    const parsed = JSON.parse(chars.stdout);
    assert.equal(parsed.schema_version, "dogfood-jazz-character-roster/v1");
  } finally {
    rmSync(callerCwd, { recursive: true, force: true });
  }
});

test("session 001-late-night-modal-ballad manifest references only artifacts present on disk", () => {
  const sessionDir = join(ROOT, "sessions", "001-late-night-modal-ballad");
  const manifest = JSON.parse(readFileSync(join(sessionDir, "manifest.json"), "utf8"));
  assert.equal("trio_wav" in manifest.artifacts, false);
  assert.equal("trio_pad_wav" in manifest.artifacts, false);
  for (const [key, filename] of Object.entries(manifest.artifacts)) {
    assert.equal(
      existsSync(join(sessionDir, String(filename))),
      true,
      `Missing artifact ${key}: ${filename}`,
    );
  }
});

test("site media staging and session loader match 010 and higher three-digit session folders", () => {
  const stageMediaSrc = readFileSync(join(ROOT, "site", "scripts", "stage-media.mjs"), "utf8");
  const sessionsLibSrc = readFileSync(join(ROOT, "site", "src", "lib", "sessions.ts"), "utf8");

  assert.equal(stageMediaSrc.includes("/^00[1-9]-/"), false);
  assert.equal(sessionsLibSrc.includes("/^00[1-9]-/"), false);
  assert.equal(stageMediaSrc.includes("/^\\d{3}-/"), true);
  assert.equal(sessionsLibSrc.includes("/^\\d{3}-/"), true);

  const pattern = /^\d{3}-/;
  assert.equal(pattern.test("001-sodium-rain-on-fifth"), true);
  assert.equal(pattern.test("010-new-track"), true);
  assert.equal(pattern.test("123-future-session"), true);
  assert.equal(pattern.test("notes"), false);
});
