import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { resolvePythonBin } from "../bin/dogfood-jazz.mjs";
import {
  getCharacter,
  getPackageVersion,
  getSession,
  listSessions,
  loadCharacterRoster,
  toMusicalVoiceDirective,
} from "../src/index.mjs";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const CLI = join(ROOT, "bin", "dogfood-jazz.mjs");

function runCli(args) {
  return spawnSync(process.execPath, [CLI, ...args], {
    cwd: ROOT,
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
  const fromEnv = resolvePythonBin({
    env: { PYTHON: "/custom/bin/python3.12" },
    platform: "linux",
    existsSyncFn: () => true,
    spawnSyncFn: () => ({ status: 0 }),
  });
  assert.equal(fromEnv, "/custom/bin/python3.12");

  const posixFallback = resolvePythonBin({
    env: {},
    platform: "linux",
    existsSyncFn: () => false,
    spawnSyncFn: (cmd) => ({ status: cmd === "python3" ? 0 : 1 }),
  });
  assert.equal(posixFallback, "python3");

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
