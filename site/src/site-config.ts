import type { SiteConfig } from '@mcptoolshop/site-theme';

export const config: SiteConfig = {
  title: 'dogfood-jazz-sessions — Algorithmic Jazz, Acoustic DSP & Vocal Character Prosody',
  description: 'Full-length algorithmic jazz compositions, acoustic rhythm-section DSP, and pocket-locked vocal character prosody.',
  logoBadge: 'DJ',
  brandName: 'dogfood-jazz-sessions',
  handbookUrl: 'handbook/',
  handbookLabel: 'Handbook',
  repoUrl: 'https://github.com/dogfood-lab/dogfood-jazz-sessions',
  packageUrl: 'https://www.npmjs.com/package/@dogfood-lab/dogfood-jazz-sessions',
  packageLabel: 'npm',
  npmUrl: 'https://www.npmjs.com/package/@dogfood-lab/dogfood-jazz-sessions',
  nav: [
    { href: 'listen/', label: 'Listening Room' },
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
    primaryCta: { href: '#listen', label: 'Enter Listening Room' },
    secondaryCta: { href: 'handbook/', label: 'Read the Handbook' },
    previews: [
      { label: 'Inspect Album Slate', code: 'npx @dogfood-lab/dogfood-jazz-sessions sessions' },
      { label: 'Inspect Voice Roster', code: 'npx @dogfood-lab/dogfood-jazz-sessions characters' },
      {
        label: 'Export Prosody Directive',
        code: 'npx @dogfood-lab/dogfood-jazz-sessions directive celeste-ribbon --bpm 94 --chord Cm9',
      },
    ],
  },

  sections: [
    {
      kind: 'data-table',
      id: 'sessions',
      title: 'Full-Length Studio Slate (001–010)',
      subtitle:
        'Sessions 001–009 follow a seven-movement arc. The tenth opens with a stop-time call, trades fours and ends on a B♭m6/9 chord.',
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
        [
          '004',
          'Old Soul, New Orleans',
          'F Major / D Minor Gospel-Soul (Bb13 → Bbm6 → Fmaj9 Amen)',
          '72 BPM · seed 19580218',
          '4m 46s (84 bars)',
          '-17.55 LUFS · 18.35 dB crest · 0 clips',
        ],
        [
          '005',
          'O Come, O Come, Emmanuel',
          'E Dorian / G Lydian Modal Carol (Em9 → Am9 → Gmaj7#11 → Bm7)',
          '88 BPM · seed 18511224',
          '4m 46s (102 bars)',
          '-18.00 LUFS · 18.79 dB crest · 0 clips',
        ],
        [
          '006',
          'God Rest Ye Merry, Gentlemen',
          'F Minor / Ab Major Guaraldi Hard-Bop (Fm9 → Bbm9 → Dbmaj7#11 → C7b9)',
          '136 BPM · seed 19651209',
          '4m 34s (152 bars)',
          '-16.63 LUFS · 17.59 dB crest · 0 clips',
        ],
        [
          '007',
          'Silent Night',
          'Eb Major / C Minor 12/8 Crescent City Hymn (Abm6 → Ebmaj9 Amen)',
          '58 BPM · seed 18181224',
          '4m 32s (64 bars)',
          '-19.96 LUFS · 20.73 dB crest · 0 clips',
        ],
        [
          '008',
          'Wake Up',
          'G Minor / Bb Major Blue Note Soul-Jazz & Hard-Bop Quintet',
          '124 BPM · seed 19640410',
          '4m 22s (132 bars)',
          '-16.00 LUFS · 16.99 dB crest · 0 clips',
        ],
        [
          '009',
          'Amber on the Ledger (417)',
          'C Minor / Eb Major Nocturnal Two-Horn Quintet + Hammond B3 (4–1–7 Motif)',
          '94 BPM · seed 20261227',
          '4m 01s (92 bars)',
          '-18.15 LUFS · 19.25 dB crest · 0 clips',
        ],
        [
          '010',
          'Stroll & Trade',
          'B♭ minor · instrumental quintet trading fours',
          '156 BPM · seed 101031',
          '3m 46s (147 bars)',
          '-18.49 LUFS · 19.77 dB crest · 0 clips',
        ],
      ],
    },
    {
      kind: 'features',
      id: 'architecture',
      title: 'Five-Layer Mathematical Improv & Acoustic DSP',
      subtitle: 'Deterministic mulberry32 PRNG parity between Python 3.12 and TypeScript — the trade arranger preserves performed attacks and releases for both MIDI and audio.',
      features: [
        {
          title: 'Z₁₂ Viterbi Voice-Leading',
          desc: 'Crossing-free L₁ Viterbi comping across Bill Evans So What quartals, 1-semitone Type A/B rootless glides, Bb13 → Bbm6 → Fmaj9 plagal church glides, and ≤ 4-fret nylon guitar grips.',
        },
        {
          title: 'Enclosures, Slip-Notes & I-R',
          desc: '100% strong-beat guide/chord/tension anchoring, scale-aware Parker enclosures, Allen Toussaint 52 ms chromatic gospel slip-notes, and Schellenberg I-R contour.',
        },
        {
          title: 'Head-Seeded Factor Oracle',
          desc: 'Linear O(N) chord-relative Factor Oracle seeded by each song’s thematic Head so solos recall and twist recognizable melodic hooks (49–108 recalls per track).',
        },
        {
          title: 'Euclidean Claves & KTH Pocket',
          desc: 'Rotated Björklund E(3,8) and E(5,16) (3,3,4,3,3) bossa claves paired with KTH tempo-dependent swing and +10–26 ms laid-back soloist downbeat delay.',
        },
        {
          title: 'Two-Horn Frontline, B3 & PAT-045 DSP',
          desc: '16-layer Salamander Concert Grand with PAT-045 ≥ 1.35 s damper-release click gating, YIN-calibrated Two-Horn Frontline (Trumpet + Tenor Sax), Hammond B3 + Leslie 122 Chorale, Karplus-Strong upright bass, Fletcher-Rossing nylon guitar, and jazz drums.',
        },
        {
          title: '4-Pillar Prosody & Upstream Export',
          desc: 'Vowel P-center pre-roll (35–185 ms), Void-MLU zero-collision scheduling, YIN + TD-PSOLA centering, and 20 ms VAD LUFS staging — exported alongside dogfood-vocals PAT-001..046 into @mcptoolshop/ai-jam-sessions.',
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
          '19.5 cm @ 0° · -5.5 dB direct · 0.43 room · -1.2 dB duck',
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
          'otis-crescent',
          'Otis · Featured Crescent City Soul Baritone',
          'in_the_mic_lead_vocalist',
          '22.0 cm @ -4° · -5.6 dB direct · 0.44 room · -1.3 dB duck',
          '78% am_onyx + 22% bm_fable',
        ],
        [
          'keith-breath',
          'Keith · Pianist Root/Fifth Tonal Breath',
          'off_mic_bandstand',
          '42 cm @ -22° · -13.5 dB direct · strict 1/5',
          '100% am_onyx',
        ],
        [
          'marcus-brass',
          'Marcus · Frontline Jazz Trumpeter',
          'off_mic_bandstand',
          '48 cm @ -14° · -12.0 dB direct · 0.60 room',
          '58% am_eric + 42% am_onyx',
        ],
        [
          'coleman-reed',
          'Coleman · Frontline Tenor Saxophonist',
          'off_mic_bandstand',
          '49 cm @ +14° · -12.2 dB direct · 0.62 room',
          '62% am_michael + 38% bm_lewis',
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
          code: `# List all 10 full-length studio masters & telemetry\ndogfood-jazz sessions\n\n# Inspect Session 010 (Stroll & Trade)\ndogfood-jazz show 010\n\n# Export a voice-soundboard MusicalVoiceDirective v1 payload\ndogfood-jazz directive celeste-ribbon --bpm 94 --chord Cm9`,
        },
        {
          title: 'Reproduce Full 44.1 kHz Studio Masters Locally (Python 3.12)',
          code: `uv venv --python 3.12 .venv\nsource .venv/bin/activate      # Linux / macOS (.venv\\Scripts\\Activate.ps1 on Windows)\npip install -e ".[dsp,vocals,dev]"\n\n# Run theory, PRNG, SMF-1, two-horn, B3, PAT-045 & prosody checks\npytest -v\n\n# Render Session 010 (Stroll & Trade, 3m 46s)\npython src/dogfood_jazz_cli.py \\\n  --session 010 --form album --out scratch/010-album --no-stems`,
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
