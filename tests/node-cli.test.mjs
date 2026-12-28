import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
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
  });
}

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

test("published sessions expose all nine 4+ minute studio masters with zero clipped samples", () => {
  const sessions = listSessions();
  assert.equal(sessions.length, 9);
  for (const s of sessions) {
    assert.ok(s.durationSec >= 240, `${s.slug} duration < 240s`);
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
  assert.equal(JSON.parse(sess.stdout).length, 9);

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
