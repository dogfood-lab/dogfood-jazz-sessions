export interface KokoroVoiceWeight {
  voice: string;
  weight: number;
}

export interface CharacterVoiceRecipe {
  id: string;
  name: string;
  role: string;
  chair: string;
  mic_mode: "off_mic_bandstand" | "in_the_mic_lead_vocalist";
  legacy_archetypes: string[];
  kokoro_blend: KokoroVoiceWeight[];
  piper_fallback_voice: string;
  prosody: {
    speed: number;
    layback_mult: number;
    eta: number;
    max_shift_st: number;
    strict_root_fifth: boolean;
    min_gap_ms: number;
  };
  acoustics: {
    mic_distance_cm: number;
    hpf_hz: number;
    lpf_hz: number;
    target_lufs: number;
    pan_deg: number;
    predelay_ms: number;
    direct_gain_db: number;
    reverb_send: number;
    duck_comp_db: number;
  };
  personality: string;
  signature_lines: string[];
}

export interface CharacterRoster {
  schema_version: string;
  jazz_ethos: string;
  characters: CharacterVoiceRecipe[];
}

export interface MusicalVoiceDirectiveOptions {
  bpm?: number;
  chord?: string;
  swingScale?: number;
}

export interface SessionSummary {
  sessionNumber: string;
  slug: string;
  title: string;
  composer: string;
  key: string;
  style: string;
  bpm: number;
  seed: number;
  durationSec: number;
  lufsIntegrated: number;
  crestDb: number;
  clippedSamples: number;
  vocalCues: number;
  bassFeatureSoloNotes: number;
  urls: {
    masterStudioMp3: string;
    masterInstrumentalMp3: string | null;
    masterUnpluggedMp3: string | null;
    pianoMidi: string;
    quintetMidi: string | null;
    /** Full ensemble MIDI, including the quintet for Session 010. */
    quartetMidi: string;
  };
  manifest: Record<string, unknown>;
}

export declare class JazzCliError extends Error {
  code: string;
  hint: string;
  retryable: boolean;
  exitCode: number;
  constructor(code: string, message: string, hint: string, retryable?: boolean, exitCode?: number);
  toJSON(): { code: string; message: string; hint: string; retryable: boolean };
}

export declare function getPackageVersion(): string;
export declare function loadCharacterRoster(): CharacterRoster;
export declare function getCharacter(idOrAlias: string): CharacterVoiceRecipe;
export declare function toMusicalVoiceDirective(
  idOrAlias: string,
  options?: MusicalVoiceDirectiveOptions,
): Record<string, unknown>;
export declare function listSessions(): SessionSummary[];
export declare function getSession(idOrSlug: string): SessionSummary;
