import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

export interface JazzSection {
  name: string;
  label: string;
  start_bar: number;
  end_bar: number;
  start_sec: number;
  end_sec: number;
}

export interface JazzVocalCue {
  cue_id: string;
  character_id: string;
  character_name: string;
  role: string;
  mic_mode: string;
  text: string;
  wav_start_sec: number;
  wav_end_sec: number;
}

export interface JazzSessionTrack {
  number: string;
  slug: string;
  title: string;
  composer: string;
  story: string;
  keyLabel: string;
  style: string;
  bpm: number;
  totalBars: number;
  seed: number;
  progression: string[];
  durationSec: number;
  lufs: number;
  peakDbfs: number;
  crestDb: number;
  clippedSamples: number;
  strongBeatLabel: string;
  strongBeatValue: string | null;
  soloNoteCount: number;
  motifRecalls: number | null;
  restDensity: number;
  bassSoloNotes: number;
  trumpetNotes: number;
  tenorNotes: number;
  sections: JazzSection[];
  vocalCues: JazzVocalCue[];
  mixes: {
    studio: string;
    instrumental: string | null;
    unplugged: string | null;
  };
  spectrogram: string | null;
  pianoRoll: string | null;
}

export interface JazzCharacter {
  id: string;
  name: string;
  role: string;
  chair: string;
  mic_mode: 'off_mic_bandstand' | 'in_the_mic_lead_vocalist' | string;
  personality: string;
  acoustics: {
    mic_distance_cm: number;
    target_lufs: number;
    pan_deg: number;
    predelay_ms: number;
    duck_comp_db: number;
  };
  signature_lines: string[];
}

function repoRoot(): string {
  // Astro executes from site/ during build/dev
  const cwd = process.cwd();
  if (existsSync(join(cwd, 'sessions')) && existsSync(join(cwd, 'roster'))) {
    return cwd;
  }
  return resolve(cwd, '..');
}

export function loadJazzSessions(baseUrl: string): JazzSessionTrack[] {
  const root = repoRoot();
  const sessionsDir = join(root, 'sessions');
  const normBase = baseUrl.endsWith('/') ? baseUrl : `${baseUrl}/`;

  const slugs = readdirSync(sessionsDir, { withFileTypes: true })
    .filter(
      (d) =>
        d.isDirectory() &&
        /^\d{3}-/.test(d.name) &&
        existsSync(join(sessionsDir, d.name, 'manifest.json')) &&
        existsSync(join(sessionsDir, d.name, 'master_studio.mp3')),
    )
    .map((d) => d.name)
    .sort();

  return slugs.map((slug) => {
    const dir = join(sessionsDir, slug);
    const raw = JSON.parse(readFileSync(join(dir, 'manifest.json'), 'utf8'));
    const theme = raw.theme ?? {};
    const preset = raw.preset ?? {};
    const metrics = raw.metrics ?? {};
    const studio = raw.audio_master_studio ?? raw.audio_master ?? {};
    const mediaBase = `${normBase}media/${slug}/`;

    const vocalCues: JazzVocalCue[] = Array.isArray(raw.vocal_cues)
      ? raw.vocal_cues.map((c: Record<string, unknown>) => ({
          cue_id: String(c.cue_id ?? ''),
          character_id: String(c.character_id ?? c.archetype ?? ''),
          character_name: String(c.character_name ?? c.archetype ?? 'Voice'),
          role: String(c.role ?? ''),
          mic_mode: String(c.mic_mode ?? 'off_mic_bandstand'),
          text: String(c.text ?? ''),
          wav_start_sec: Number(c.wav_start_sec ?? c.anchor_sec ?? 0),
          wav_end_sec: Number(c.wav_end_sec ?? 0),
        }))
      : [];

    const sections: JazzSection[] = Array.isArray(raw.sections)
      ? raw.sections.map((s: Record<string, unknown>) => ({
          name: String(s.name ?? ''),
          label: String(s.label ?? ''),
          start_bar: Number(s.start_bar ?? 0),
          end_bar: Number(s.end_bar ?? 0),
          start_sec: Number(s.start_sec ?? 0),
          end_sec: Number(s.end_sec ?? 0),
        }))
      : [];

    const tension = metrics.strong_beat_guide_or_tension_rate;
    const rate = tension ?? metrics.strong_beat_guide_or_chord_rate;
    const avoids = metrics.sustained_avoid_note_count;
    const chapters = Array.isArray(raw.chapters)
      ? raw.chapters.map((c: JazzSection, i: number) => ({
          ...c, name: c.label,
          end_bar: raw.chapters[i + 1]?.start_bar ?? metrics.total_bars,
          end_sec: raw.chapters[i + 1]?.start_sec ?? studio.duration_sec,
        }))
      : sections;

    return {
      number: String(theme.session_number ?? slug.slice(0, 3)),
      slug,
      title: String(theme.title ?? slug),
      composer: String(theme.composer ?? 'MCP Tool Shop Studio'),
      story: String(theme.story ?? ''),
      keyLabel: String(preset.key_label ?? ''),
      style: String(preset.style ?? metrics.style ?? 'jazz'),
      bpm: Number(preset.bpm ?? metrics.bpm ?? 0),
      totalBars: Number(metrics.total_bars ?? 0),
      seed: Number(theme.seed ?? metrics.seed ?? 0),
      progression: Array.isArray(preset.progression) ? preset.progression.map(String) : [],
      durationSec: Number(studio.duration_sec ?? 0),
      lufs: Number(studio.lufs_integrated ?? 0),
      peakDbfs: Number(studio.peak_dbfs ?? 0),
      crestDb: Number(studio.crest_db ?? 0),
      clippedSamples: Number(studio.clipped_samples ?? 0),
      strongBeatLabel: tension != null ? 'Strong beat · guide or tension' : 'Strong beat · guide or chord',
      strongBeatValue: rate == null ? null : `${(rate * 100).toFixed(1)}%${avoids == null ? '' : ' · ' + avoids + ' avoid'}`,
      soloNoteCount: Number(metrics.solo_note_count ?? 0),
      motifRecalls: metrics.motif_recall_notes ?? null,
      restDensity: Number(metrics.realized_rest_density ?? 0),
      bassSoloNotes: Number(raw.bass_feature_solo_notes ?? 0),
      trumpetNotes: Number(raw.trumpet_notes ?? 0),
      tenorNotes: Number(raw.tenor_sax_notes ?? 0),
      sections: chapters,
      vocalCues,
      mixes: {
        studio: `${mediaBase}master_studio.mp3`,
        instrumental: existsSync(join(dir, 'master_instrumental.mp3'))
          ? `${mediaBase}master_instrumental.mp3`
          : null,
        unplugged: existsSync(join(dir, 'master_unplugged_trio.mp3'))
          ? `${mediaBase}master_unplugged_trio.mp3`
          : null,
      },
      spectrogram: existsSync(join(dir, 'spectrogram.png')) ? `${mediaBase}spectrogram.png` : null,
      pianoRoll: existsSync(join(dir, 'piano_roll.svg')) ? `${mediaBase}piano_roll.svg` : null,
    };
  });
}

export function loadJazzCharacters(): JazzCharacter[] {
  const root = repoRoot();
  const raw = JSON.parse(readFileSync(join(root, 'roster', 'characters.json'), 'utf8'));
  return Array.isArray(raw.characters) ? raw.characters : [];
}
