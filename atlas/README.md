# dogfood-jazz-sessions: how it works

Mapped at 2027-01-02 from commit 8905696 by Atlas 1.28.0.

## What this is

9 parts, mostly Python (72 files), JavaScript (5), Astro (4), TypeScript (4) and CSS (2). Work enters through 6 doors; the busiest is CI, which reaches 4 parts. It publishes to npm. It deploys a site to GitHub Pages. People run dogfood-jazz and dogfood-jazz-cli. People import @dogfood-lab/dogfood-jazz-sessions.

## What changed since 2027-01-02 (7b938b9)

- build/lib/rhythm_dsp/data/characters.json is now read by build/lib/rhythm_dsp/characters.py.
- roster/characters.json is now also read by build/lib/rhythm_dsp/characters.py.
- site/src/components/JazzListeningRoom.astro is now read by tests/node-cli.test.mjs.
- And 1 more new writer or reader of a place.
- In src/dogfood_jazz_cli.py, `main` lost a step, `load_character_roster`.
- build/lib/dogfood_jazz_cli.py is new and belongs to no part, so atlas check fails on it against the previous map.
- build/lib/jazz_improv/__init__.py is new and belongs to no part, so atlas check fails on it against the previous map.
- build/lib/jazz_improv/arrangement.py is new and belongs to no part, so atlas check fails on it against the previous map.
- And 29 more new files that belong to no part.
- 33 files added and 9 changed content, across 5 parts.

## What comes in

1. **CI.** On a pull request to main; on a push to main; or by hand. Runs site/scripts/stage-media.mjs, src/dogfood_jazz_cli.py, tests/node-cli.test.mjs and 15 more.
2. **Release.** When a tag matching `v*.*.*` is pushed; or by hand. Runs tests/node-cli.test.mjs and tests/.
3. **Deploy site to GitHub Pages.** On a push to main touching 4 paths; or by hand. Runs site/scripts/stage-media.mjs, site/astro.config.mjs and site/src/.
4. **dogfood-jazz** (a command people run). Runs bin/dogfood-jazz.mjs.
5. **@dogfood-lab/dogfood-jazz-sessions** (the package people import). Loads src/index.d.ts and src/index.mjs.
6. **dogfood-jazz-cli** (a command people run). Runs src/dogfood_jazz_cli.py.

## What happens through CI

1. The workflow runs site/scripts/stage-media.mjs, site/astro.config.mjs and site/src/ in the site, src/dogfood_jazz_cli.py in src, and tests/node-cli.test.mjs and tests/ in tests.
   1. Inside src/dogfood_jazz_cli.py, `main` does, in order: `keys` and `improvise_jazz`.
   2. Or, when `args.session is not None`, `main` does `compose_full_arrangement`, `render_trade` and `compose_full_arrangement` instead.
   3. **`compose_full_arrangement`** runs, in order:
      1. `Mulberry32`
      2. `parse_chord`
      3. `solve_viterbi_voicings`
      4. `build_amber_head`
      5. `SoloNoteEvent`
      6. `plan_phrase_structure`
      7. `generate_solo_melody`
      8. `SoloNoteEvent`
      9. `plan_phrase_structure`
      10. `generate_solo_melody`
      11. `build_trumpet_background_pads`
   4. **`render_trade`** runs, in order:
      1. `HornSectionSampler`
      2. `HornNote`
      3. `BassNote`
      4. `render_upright_bass`
      5. `DrumHit`
      6. `render_brushed_drums`
      7. `PianoNote`
      8. `SalamanderGrandSampler`
      9. `StereoStem`
   5. **`compose_full_arrangement`** runs, in order:
      1. `Mulberry32`
      2. `parse_chord`
      3. `solve_viterbi_voicings`
      4. `build_amber_head`
      5. `SoloNoteEvent`
      6. `plan_phrase_structure`
      7. `generate_solo_melody`
      8. `SoloNoteEvent`
      9. `plan_phrase_structure`
      10. `generate_solo_melody`
      11. `build_trumpet_background_pads`
   6. **`improvise_jazz`** runs, in order:
      1. `JazzPreset`
      2. `Mulberry32`
      3. `harmony_viterbi.py` (3 steps)
      4. `rhythm_euclid.py` (3 steps)
      5. `generate_solo_melody`
      6. `apply_solo_microtiming_and_dynamics`
      7. `apply_rhythm_microtiming`
      8. `compute_improv_metrics`
2. That reaches bin (1 file).
3. It writes to site/public/media/, which is not tracked.

## Who reads the results

CI writes only to site/public/media/, which is not tracked.

## The other doors

**Release** runs tests/node-cli.test.mjs and tests/, reaches bin and src, publishes to npm, creates a GitHub release, and uploads *.tgz and SHA256SUMS to the release.

**Deploy site to GitHub Pages** runs site/scripts/stage-media.mjs, site/astro.config.mjs and site/src/, writes to site/public/media/, which is not tracked, and deploys the site.

**dogfood-jazz** (a command people run) runs bin/dogfood-jazz.mjs and reaches src.

**@dogfood-lab/dogfood-jazz-sessions** (the package people import) loads src/index.d.ts and src/index.mjs.

**dogfood-jazz-cli** (a command people run) runs src/dogfood_jazz_cli.py.

## What breaks what

- **src** is imported by 1 part (bin), and by 1 more only from tests; it sits on the path of 5 doors.
- **bin** is imported only from tests, by 1 part (tests), and sits on the path of 3 doors.
- **the site** is imported by no other part and sits on the path of 2 doors.
- **tests** is imported by no other part and sits on the path of 2 doors.

## What tends to change together

- **bin/dogfood-jazz.mjs** and **tests/node-cli.test.mjs** changed together in 6 of 8 commits, and the tests part imports the bin part.
- **bin/dogfood-jazz.mjs** and **site/src/site-config.ts** changed together in 5 of 7 commits, though neither part imports the other.
- **src/dogfood_jazz_cli.py** and **src/rhythm_dsp/__init__.py** changed together in 7 of 11 commits, inside the src part.
- **src/rhythm_dsp/__init__.py** and **tests/test_improv_invariants.py** changed together in 7 of 11 commits, and the tests part imports the src part.
- **tests/node-cli.test.mjs** and **tests/test_improv_invariants.py** changed together in 7 of 11 commits, inside the tests part.

Confidence is low: fewer than 25 source files reach 10 revisions in the window.

Window: 180 days; a pair counts from 3 shared commits, since 2 source files reach 10 revisions; the floor rises to 10 when 25 do.

## What no test touches

Every code part is imported by at least one test.

## Written but never read

No place this map can see is written, so none goes unread.

## Helpers that look duplicated

No two parts export a helper that looks alike.

## Generated, never hand-edited

Nothing in this repository writes to a tracked place this map can see.

## Hand-authored

People write .github/, the repository root, sessions/ and site/. Nothing in this repository writes to them. The data in assets/ and roster/ is written by no code this map names.

## Where to start

.github/workflows/ci.yml → src/dogfood_jazz_cli.py → src/jazz_improv/__init__.py → src/jazz_improv/arrangement.py → src/jazz_improv/harmony_viterbi.py → src/jazz_improv/prng.py

Read those in order to follow one pull request end to end.

Beside the path, src/dogfood_jazz_cli.py also calls src/jazz_improv/engine.py and src/rhythm_dsp/trade_render.py. Beside the path, src/jazz_improv/arrangement.py also calls src/jazz_improv/quintet_horns.py, src/jazz_improv/melody_ir.py, src/jazz_improv/rhythm_euclid.py and src/jazz_improv/trade.py.

## What this map cannot see

- 2 imports could not be resolved: `src/dogfood_jazz_cli.py` imports a path built at run time; `src/rhythm_dsp/__init__.py` imports a path built at run time.
- 2 reads use paths built at run time and are not named here.
- 2 writes go to places this repository does not track, so they are not listed as generated.
- 10 writes and 8 reads go to a path their caller passes, not to this repository.
- 11 reads go to the directory the command is run in (roster/ and sessions/), not to this repository.
- 2 commands are built at run time and not followed, 1 of them in tests.
- 32 files belong to no part: build/lib/dogfood_jazz_cli.py, build/lib/jazz_improv/__init__.py, build/lib/jazz_improv/arrangement.py and 29 more.
- Statistics confidence is low: fewer than 25 source files reach 10 revisions in the window.

Regenerate with `npx --yes @dogfood-lab/atlas map`.
