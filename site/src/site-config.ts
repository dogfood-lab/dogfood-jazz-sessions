import type { SiteConfig } from '@mcptoolshop/site-theme';

export const config: SiteConfig = {
  title: 'dogfood-jazz-sessions — Algorithmic Jazz, Acoustic DSP & Vocal Character Prosody',
  description: 'Full-length algorithmic jazz compositions, acoustic rhythm-section DSP, and pocket-locked vocal character prosody.',
  logoBadge: 'DJ',
  brandName: 'dogfood-jazz-sessions',
  repoUrl: 'https://github.com/dogfood-lab/dogfood-jazz-sessions',
  nav: [
    { href: '#sessions', label: 'Sessions' },
    { href: '#architecture', label: '5-Layer Engine' },
    { href: '#characters', label: 'Characters' },
    { href: '#usage', label: 'CLI & API' },
  ],
  footerText: 'MIT Licensed — composed &amp; built by <a href="https://mcp-tool-shop.github.io/" style="color:var(--color-muted);text-decoration:underline">MCP Tool Shop</a>',

  hero: {
    badge: '&lt; Jam first. Ship second. /&gt; · 100% Offline CPU · $0.00 Cloud Spend',
    headline: 'Mathematical jazz improvisation,',
    headlineAccent: 'played in a 336 m³ room.',
    description:
      'A zero-dependency 5-layer jazz composition engine, physically modeled acoustic rhythm section, 16-velocity-layer Yamaha C5 Concert Grand + Velvet Midnight Pad, and saved off-mic / in-the-mic vocal character recipes powered by <code>@mcptoolshop/ai-jam-sessions</code> and <code>@mcptoolshop/voice-soundboard-mcp</code>.',
    primaryCta: { href: '#sessions', label: 'Explore the Sessions' },
    secondaryCta: { href: 'handbook/', label: 'Read the Handbook' },
    previews: [
      { label: 'Inspect Album Slate', code: 'npx @dogfood-lab/dogfood-jazz-sessions sessions' },
      { label: 'Inspect Voice Roster', code: 'npx @dogfood-lab/dogfood-jazz-sessions characters' },
      {
        label: 'Export Prosody Directive',
        code: 'npx @dogfood-lab/dogfood-jazz-sessions directive celeste-ribbon --bpm 82 --chord Dm9',
      },
    ],
  },

  sections: [
    {
      kind: 'data-table',
      id: 'sessions',
      title: 'Inaugural Full-Length Studio Slate',
      subtitle:
        'Every performance is named around a narrative theme before composition, arranged across 7 movements (Intro → Head In → Solo 1 → Solo 2 → Upright Bass Feature → Head Out → Coda), and mastered with 0 clipped samples.',
      columns: ['Session', 'Title', 'Form / Mode', 'Tempo & Seed', 'Runtime', 'Master Telemetry'],
      rows: [
        [
          '001',
          'Sodium Rain on Fifth',
          'D Dorian (Dm9 → Em7 → Fmaj7#11 → G13)',
          '82 BPM · seed 19590817',
          '4m 37s (92 bars)',
          '-17.10 LUFS · 18.08 dB crest · 0 clips',
        ],
        [
          '002',
          'Fifty-Second Street Checkout',
          'F Major Bebop (Gm7 → C13 → Fmaj7 → D7alt)',
          '132 BPM · seed 20261214',
          '4m 06s (132 bars)',
          '-16.00 LUFS · 17.06 dB crest · 0 clips',
        ],
        [
          '003',
          'Salt Air & Nylon',
          'A Minor Euclidean Bossa (E(5,16) rotated 3,3,4,3,3)',
          '108 BPM · seed 19610625',
          '4m 07s (108 bars)',
          '-17.38 LUFS · 18.34 dB crest · 0 clips',
        ],
      ],
    },
    {
      kind: 'features',
      id: 'architecture',
      title: 'Five-Layer Mathematical Improv & Acoustic DSP',
      subtitle: 'Deterministic mulberry32 PRNG parity between Python 3.12 and TypeScript — zero sustained avoid clashes across 810 solo notes.',
      features: [
        {
          title: 'Z₁₂ Viterbi Voice-Leading',
          desc: 'Crossing-free L₁ Viterbi comping across Bill Evans So What quartals, 1-semitone Type A/B rootless glides, and 100% ≤ 4-fret playable classical nylon guitar grips.',
        },
        {
          title: 'Enclosures & Schellenberg I-R',
          desc: '100% strong-beat guide/chord/tension anchoring, scale-aware Parker 3- and 4-note enclosures, and two-factor Implication-Realization contour.',
        },
        {
          title: 'Head-Seeded Factor Oracle',
          desc: 'Linear O(N) chord-relative Factor Oracle seeded by each song’s 16-bar A/A′ thematic Head so solos recall and twist recognizable melodic hooks.',
        },
        {
          title: 'Euclidean Claves & KTH Pocket',
          desc: 'Rotated Björklund E(3,8) and E(5,16) (3,3,4,3,3) bossa claves paired with KTH tempo-dependent swing and +10–24 ms laid-back soloist downbeat delay.',
        },
        {
          title: 'Waveguide & Bridge-Force DSP',
          desc: '16-layer Salamander Concert Grand + Velvet Midnight Pad, Karplus-Strong spruce upright bass, Fletcher-Rossing bridge-force nylon guitar, and FM-bronze ribbon brushes.',
        },
        {
          title: '4-Pillar Vocal Prosody Lane',
          desc: '4-step vowel P-center pre-roll (35–185 ms), Void-MLU rest-gap scheduling (0 note collisions), YIN + TD-PSOLA harmonic centering, and 20 ms VAD LUFS staging.',
        },
      ],
    },
    {
      kind: 'data-table',
      id: 'characters',
      title: 'Saved Bandstand & Guest Vocalist Character Roster',
      subtitle:
        'Instrumentalists murmur off-mic from their chairs across the room by default; deliberate close-ribbon in-the-mic placement is reserved for billed Featured Vocalists — with full jazz freedom to bend any recipe.',
      columns: ['Character ID', 'Name & Role', 'Mic Mode', 'Stage Placement', 'Kokoro-82M Style Blend'],
      rows: [
        [
          'carbon-keys',
          'Carbon · Bandleader (Piano & Synth Halo)',
          'off_mic_bandstand',
          '52 cm @ -18° · -12.2 dB direct · 0.62 room',
          '72% am_onyx + 28% am_michael',
        ],
        [
          'ray-wood',
          'Ray · Upright Double Bassist',
          'off_mic_bandstand',
          '56 cm @ +18° · -13.0 dB direct · 0.68 room',
          '65% am_onyx + 35% am_adam',
        ],
        [
          'clara-nylon',
          'Clara · Spanish Classical Nylon Guitarist',
          'off_mic_bandstand',
          '50 cm @ -16° · -12.2 dB direct · 0.62 room',
          '68% af_nicole + 32% af_heart',
        ],
        [
          'celeste-ribbon',
          'Celeste · Featured Jazz Alto Vocalist',
          'in_the_mic_lead_vocalist',
          '16.5 cm @ 0° · -1.8 dB direct · -1.8 dB duck',
          '58% af_heart + 42% af_nicole',
        ],
        [
          'julian-poet',
          'Julian · Featured Spoken-Word / Beat Poet',
          'in_the_mic_lead_vocalist',
          '20.0 cm @ -3° · -2.0 dB direct · -2.0 dB duck',
          '60% am_michael + 40% bm_george',
        ],
        [
          'keith-breath',
          'Keith · Pianist Root/Fifth Tonal Breath',
          'off_mic_bandstand',
          '42 cm @ -22° · -13.5 dB direct · strict 1/5',
          '100% am_onyx',
        ],
      ],
    },
    {
      kind: 'code-cards',
      id: 'usage',
      title: 'Quick Start — Node CLI & Local Python Studio Renderer',
      cards: [
        {
          title: 'Inspect Sessions & Character Recipes (Node >= 22)',
          code: `# List the 3 full-length studio masters & telemetry\ndogfood-jazz sessions\n\n# Inspect saved off-mic & featured-vocalist character recipes\ndogfood-jazz characters\n\n# Export a voice-soundboard MusicalVoiceDirective v1 payload\ndogfood-jazz directive celeste-ribbon --bpm 82 --chord Dm9`,
        },
        {
          title: 'Reproduce Full 44.1 kHz Studio Masters Locally (Python 3.12)',
          code: `uv venv --python 3.12 .venv\nuv pip install --python .venv/Scripts/python.exe numpy scipy pytest kokoro-onnx\n\n# Run all 27 theory, PRNG, SMF-1, and prosody invariant checks\n.venv/Scripts/python.exe -m pytest -v\n\n# Render Session 001 ("Sodium Rain on Fifth", 4m 37s)\nPYTHONPATH=src .venv/Scripts/python.exe src/dogfood_jazz_cli.py \\\n  --session 001 --out sessions/001-sodium-rain-on-fifth`,
        },
      ],
    },
    {
      kind: 'api',
      id: 'api',
      title: 'Programmatic ESM Exports (@dogfood-lab/dogfood-jazz-sessions)',
      apis: [
        {
          signature: 'listSessions(): SessionSummary[]',
          description: 'Returns metadata, harmonic progressions, deterministic seeds, LUFS/crest telemetry, and raw MP3/MIDI URLs for every published session.',
        },
        {
          signature: 'loadCharacterRoster(): CharacterRoster',
          description: 'Loads roster/characters.json containing all saved off-mic bandstand and deliberate in-the-mic vocalist character recipes.',
        },
        {
          signature: 'toMusicalVoiceDirective(idOrAlias: string, options?: { bpm?: number; chord?: string; swingScale?: number }): Record<string, unknown>',
          description: 'Compiles any saved character recipe into a schema-valid @mcptoolshop/voice-soundboard-core@^1.3.0 MusicalVoiceDirective v1 object.',
        },
      ],
    },
  ],
};
