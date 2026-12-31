import { existsSync, readdirSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const PKG_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const RAW_BASE = "https://raw.githubusercontent.com/dogfood-lab/dogfood-jazz-sessions/main";

export class JazzCliError extends Error {
  /**
   * @param {string} code
   * @param {string} message
   * @param {string} hint
   * @param {boolean} [retryable=false]
   * @param {number} [exitCode=1]
   */
  constructor(code, message, hint, retryable = false, exitCode = 1) {
    super(message);
    this.name = "JazzCliError";
    this.code = code;
    this.hint = hint;
    this.retryable = retryable;
    this.exitCode = exitCode;
  }

  toJSON() {
    return {
      code: this.code,
      message: this.message,
      hint: this.hint,
      retryable: this.retryable,
    };
  }
}

export function getPackageVersion() {
  const pkg = JSON.parse(readFileSync(join(PKG_ROOT, "package.json"), "utf8"));
  return String(pkg.version);
}

export function loadCharacterRoster() {
  const p = join(PKG_ROOT, "roster", "characters.json");
  if (!existsSync(p)) {
    throw new JazzCliError(
      "ROSTER_NOT_FOUND",
      `Character roster file missing at ${p}`,
      "Ensure roster/characters.json is present in the package tree.",
      false,
      1,
    );
  }
  return JSON.parse(readFileSync(p, "utf8"));
}

export function getCharacter(idOrAlias) {
  const query = String(idOrAlias || "").trim().toLowerCase();
  if (!query) {
    throw new JazzCliError(
      "CHARACTER_REQUIRED",
      "A character ID, name, or archetype is required.",
      "Run `dogfood-jazz characters` to see available saved voice characters.",
      false,
      2,
    );
  }
  const roster = loadCharacterRoster();
  for (const ch of roster.characters) {
    if (
      ch.id.toLowerCase() === query ||
      ch.name.toLowerCase() === query ||
      (Array.isArray(ch.legacy_archetypes) &&
        ch.legacy_archetypes.some((a) => String(a).toLowerCase() === query))
    ) {
      return ch;
    }
  }
  const ids = roster.characters.map((c) => c.id).join(", ");
  throw new JazzCliError(
    "UNKNOWN_CHARACTER",
    `No saved jazz character matched '${idOrAlias}'.`,
    `Choose one of: ${ids}`,
    false,
    2,
  );
}

function validateNumericOption(raw, { name, min, max, fallback }) {
  if (raw === undefined) return fallback;
  if (
    typeof raw === "boolean" ||
    raw === null ||
    (typeof raw === "string" && raw.trim() === "")
  ) {
    throw new JazzCliError(
      "INVALID_OPTION_VALUE",
      `Invalid ${name} value '${raw}'. Expected a finite number between ${min} and ${max}.`,
      `Pass a finite number between ${min} and ${max} for ${name}.`,
      false,
      2,
    );
  }
  const n = typeof raw === "number" ? raw : Number(raw);
  if (!Number.isFinite(n) || n < min || n > max) {
    throw new JazzCliError(
      "INVALID_OPTION_VALUE",
      `Invalid ${name} value '${raw}'. Expected a finite number between ${min} and ${max}.`,
      `Pass a finite number between ${min} and ${max} for ${name}.`,
      false,
      2,
    );
  }
  return n;
}

/**
 * Compile a saved character recipe into a `@mcptoolshop/voice-soundboard-core@^1.3.0`
 * `MusicalVoiceDirective` v1 payload.
 */
export function toMusicalVoiceDirective(idOrAlias, options = {}) {
  const ch = getCharacter(idOrAlias);
  const bpm = validateNumericOption(options.bpm, {
    name: "bpm",
    min: 30,
    max: 300,
    fallback: 82,
  });
  const chord = options.chord ? String(options.chord) : "Dm9";
  const swingScale = validateNumericOption(options.swingScale, {
    name: "swingScale",
    min: 0,
    max: 1,
    fallback: 0.75,
  });
  const validArchetypes = new Set([
    "midnight_aside",
    "bandstand_affirm",
    "bandstand_breath",
    "beat_poet",
  ]);
  const rawArch = ch.legacy_archetypes?.[0] ?? "";
  const archetype = validArchetypes.has(rawArch)
    ? rawArch
    : ch.mic_mode === "in_the_mic_lead_vocalist"
      ? "beat_poet"
      : "midnight_aside";

  return {
    schemaVersion: "musical-voice-directive/v1",
    characterId: ch.id,
    characterName: ch.name,
    role: ch.role,
    micMode: ch.mic_mode,
    archetype,
    kokoroBlend: ch.kokoro_blend,
    piperVoice: ch.piper_fallback_voice,
    bpm,
    swingScale,
    laybackMult: ch.prosody.layback_mult,
    harmonicCenter: {
      chord,
      dampingEta: ch.prosody.eta,
      maxShiftSemitones: ch.prosody.max_shift_st,
      strictRootFifth: Boolean(ch.prosody.strict_root_fifth),
    },
    stageAcoustics: {
      micDistanceCm: ch.acoustics.mic_distance_cm,
      hpfHz: ch.acoustics.hpf_hz,
      lpfHz: ch.acoustics.lpf_hz,
      targetLufs: ch.acoustics.target_lufs,
      panDeg: ch.acoustics.pan_deg,
      predelayMs: ch.acoustics.predelay_ms,
      directGainDb: ch.acoustics.direct_gain_db,
      reverbSend: ch.acoustics.reverb_send,
      duckCompDb: ch.acoustics.duck_comp_db,
    },
  };
}

export function listSessions() {
  const sessionsRoot = join(PKG_ROOT, "sessions");
  if (!existsSync(sessionsRoot)) {
    return [];
  }
  const entries = readdirSync(sessionsRoot, { withFileTypes: true })
    .filter((d) => d.isDirectory())
    .map((d) => d.name)
    .sort();

  const out = [];
  for (const slug of entries) {
    const manifestPath = join(sessionsRoot, slug, "manifest.json");
    if (!existsSync(manifestPath)) continue;
    let raw;
    try {
      raw = JSON.parse(readFileSync(manifestPath, "utf8"));
    } catch (err) {
      throw new JazzCliError(
        "MANIFEST_PARSE_ERROR",
        `Failed to parse session manifest at ${manifestPath}: ${err instanceof Error ? err.message : String(err)}`,
        `Verify the JSON syntax in ${manifestPath}.`,
        false,
        1,
      );
    }
    if (!raw.theme || !raw.theme.session_number) continue;
    const artifacts = raw.artifacts ?? {};
    const artifactUrl = (filename) =>
      typeof filename === "string" && filename.length > 0
        ? `${RAW_BASE}/sessions/${slug}/${filename}`
        : null;
    out.push({
      sessionNumber: raw.theme.session_number,
      slug: raw.theme.slug,
      title: raw.theme.title,
      composer: raw.theme.composer,
      key: raw.preset.key_label,
      style: raw.preset.style,
      bpm: raw.preset.bpm,
      seed: raw.theme.seed,
      durationSec: raw.audio_master_studio.duration_sec,
      lufsIntegrated: raw.audio_master_studio.lufs_integrated,
      crestDb: raw.audio_master_studio.crest_db,
      clippedSamples: raw.audio_master_studio.clipped_samples,
      vocalCues: raw.vocal_cues.length,
      bassFeatureSoloNotes: raw.bass_feature_solo_notes,
      urls: {
        masterStudioMp3: artifactUrl(artifacts.master_studio_mp3),
        masterInstrumentalMp3: artifactUrl(artifacts.master_instrumental_mp3),
        masterUnpluggedMp3: artifactUrl(artifacts.master_unplugged_mp3),
        pianoMidi: artifactUrl(artifacts.piano_midi),
        quintetMidi: artifactUrl(artifacts.quintet_midi),
        // Legacy consumers use quartetMidi as the full-band link.
        quartetMidi: artifactUrl(artifacts.quartet_midi ?? artifacts.quintet_midi),
      },
      manifest: raw,
    });
  }
  return out;
}

export function getSession(idOrSlug) {
  const q = String(idOrSlug || "").trim().toLowerCase();
  if (!q) {
    throw new JazzCliError(
      "SESSION_REQUIRED",
      "A session number (e.g. 001) or slug is required.",
      "Run `dogfood-jazz sessions` to list all published studio sessions.",
      false,
      2,
    );
  }
  const sessions = listSessions();
  const hit = sessions.find(
    (s) =>
      s.sessionNumber.toLowerCase() === q ||
      s.slug.toLowerCase() === q ||
      s.title.toLowerCase() === q,
  );
  if (!hit) {
    const valid = sessions.map((s) => `${s.sessionNumber} (${s.slug})`).join(", ");
    throw new JazzCliError(
      "UNKNOWN_SESSION",
      `No themed jazz session matched '${idOrSlug}'.`,
      `Available sessions: ${valid}`,
      false,
      2,
    );
  }
  return hit;
}
