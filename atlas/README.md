# dogfood-jazz-sessions: how it works

Mapped at 2026-12-28 from commit e4c52f5 by Atlas 1.29.0.

## What this is

9 parts, mostly Python (28 files), JavaScript (5), Astro (4), TypeScript (4) and CSS (2). Work enters through 6 doors; the busiest is CI, which reaches 4 parts. It publishes to npm. It deploys a site to GitHub Pages. People run dogfood-jazz and dogfood-jazz-cli. People import @dogfood-lab/dogfood-jazz-sessions.

## What changed since 2026-12-28 (b6fc825)

- CI now also runs src/dogfood_jazz_cli.py and tests/.
- CI no longer runs tests/test_improv_invariants.py, tests/test_mixer_optimizations.py and tests/test_salamander_piano.py.
- Release now also runs tests/.
- And 2 more changes to doors.
- LICENSE is now read by pyproject.toml.
- README.md is now read by pyproject.toml.
- pyproject.toml is now read by .github/workflows/release.yml.
- 1 file added, across 1 part.

## What comes in

1. **CI.** On a pull request to main; on a push to main; or by hand. Runs site/scripts/stage-media.mjs, src/dogfood_jazz_cli.py, tests/node-cli.test.mjs and 8 more.
2. **Release.** When a tag matching `v*.*.*` is pushed; or by hand. Runs tests/node-cli.test.mjs and tests/.
3. **Deploy site to GitHub Pages.** On a push to main touching 4 paths; or by hand. Runs site/scripts/stage-media.mjs, site/astro.config.mjs and site/src/.
4. **dogfood-jazz** (a command people run). Runs bin/dogfood-jazz.mjs.
5. **@dogfood-lab/dogfood-jazz-sessions** (the package people import). Loads src/index.d.ts and src/index.mjs.
6. **dogfood-jazz-cli** (a command people run). Runs src/dogfood_jazz_cli.py.

## What happens through CI

1. The workflow runs site/scripts/stage-media.mjs, site/astro.config.mjs and site/src/ in the site, src/dogfood_jazz_cli.py in src, and tests/node-cli.test.mjs and tests/ in tests.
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

- **src/rhythm_dsp/__init__.py** and **tests/test_improv_invariants.py** changed together in 5 of 8 commits, and the tests part imports the src part.
- **src/rhythm_dsp/__init__.py** and **src/rhythm_dsp/vocal_prosody.py** changed together in 4 of 7 commits, inside the src part.
- **src/dogfood_jazz_cli.py** and **src/rhythm_dsp/__init__.py** changed together in 5 of 9 commits, inside the src part.
- **src/dogfood_jazz_cli.py** and **tests/test_improv_invariants.py** changed together in 5 of 10 commits, and the tests part imports the src part.
- **site/src/site-config.ts** and **tests/test_improv_invariants.py** changed together in 4 of 8 commits, though neither part imports the other.

Confidence is low: fewer than 30 qualifying commits in the window, and fewer than 25 source files reach 10 revisions.

Window: 180 days; a pair counts from 3 shared commits, since the window holds fewer than 30 qualifying commits.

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

Beside the path, src/dogfood_jazz_cli.py also calls src/rhythm_dsp/characters.py, src/rhythm_dsp/salamander_piano.py, src/rhythm_dsp/upright_bass.py, src/rhythm_dsp/brushed_drums.py and 3 more files. Beside the path, src/jazz_improv/arrangement.py also calls src/jazz_improv/quintet_horns.py, src/jazz_improv/melody_ir.py and src/jazz_improv/rhythm_euclid.py.

## What this map cannot see

- 2 reads use paths built at run time and are not named here.
- 2 writes go to places this repository does not track, so they are not listed as generated.
- 7 writes and 7 reads go to a path their caller passes, not to this repository.
- 11 reads go to the directory the command is run in (roster/ and sessions/), not to this repository.
- 1 command is built at run time and not followed.
- Statistics confidence is low: fewer than 30 qualifying commits in the window, and fewer than 25 source files reach 10 revisions.

Regenerate with `npx --yes @dogfood-lab/atlas map`.
