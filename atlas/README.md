# dogfood-jazz-sessions: how it works

Mapped at 2026-12-28 from commit b6fc825 by Atlas 1.29.0.

## What this is

9 parts, mostly Python (28 files), JavaScript (5), Astro (4), TypeScript (4) and CSS (2). Work enters through 5 doors; the busiest is CI, which reaches 4 parts. It publishes to npm. It deploys a site to GitHub Pages. People run dogfood-jazz. People import @dogfood-lab/dogfood-jazz-sessions.

## What changed since 2026-12-28 (84ddf35)

- CI now also runs site/astro.config.mjs, site/scripts/stage-media.mjs, site/src/ and 3 more.
- CI no longer runs tests/.
- Release now also runs tests/test_improv_invariants.py, tests/test_mixer_optimizations.py and tests/test_salamander_piano.py.
- And 1 more change to a door.
- 1 file added, 1 removed and 4 changed content, across 3 parts.

## What comes in

1. **CI.** On a pull request to main; on a push to main; or by hand. Runs site/scripts/stage-media.mjs, tests/node-cli.test.mjs, site/astro.config.mjs and 6 more.
2. **Release.** When a tag matching `v*.*.*` is pushed; or by hand. Runs tests/node-cli.test.mjs, tests/test_improv_invariants.py, tests/test_mixer_optimizations.py and 1 more.
3. **Deploy site to GitHub Pages.** On a push to main touching 4 paths; or by hand. Runs site/scripts/stage-media.mjs, site/astro.config.mjs and site/src/.
4. **dogfood-jazz** (a command people run). Runs bin/dogfood-jazz.mjs.
5. **@dogfood-lab/dogfood-jazz-sessions** (the package people import). Loads src/index.d.ts and src/index.mjs.

## What happens through CI

1. The workflow runs site/scripts/stage-media.mjs, site/astro.config.mjs and site/src/ in the site and 4 files in tests.
2. That reaches bin (1 file) and src (26 files).
3. It writes to site/public/media/, which is not tracked.

## Who reads the results

CI writes only to site/public/media/, which is not tracked.

## The other doors

**Release** runs tests/node-cli.test.mjs, tests/test_improv_invariants.py, tests/test_mixer_optimizations.py and 1 more, reaches bin and src, publishes to npm, creates a GitHub release, and uploads *.tgz and SHA256SUMS to the release.

**Deploy site to GitHub Pages** runs site/scripts/stage-media.mjs, site/astro.config.mjs and site/src/, writes to site/public/media/, which is not tracked, and deploys the site.

**dogfood-jazz** (a command people run) runs bin/dogfood-jazz.mjs and reaches src.

**@dogfood-lab/dogfood-jazz-sessions** (the package people import) loads src/index.d.ts and src/index.mjs.

## What breaks what

- **src** is imported by 1 part (bin), and by 1 more only from tests; it sits on the path of 4 doors.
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

bin/dogfood-jazz.mjs → src/index.mjs

Read those in order to follow one run of dogfood-jazz end to end. This path follows dogfood-jazz (a command people run) from its entry, since CI runs only tests and scripts that import no code here.

## What this map cannot see

- 2 reads use paths built at run time and are not named here.
- 2 writes go to places this repository does not track, so they are not listed as generated.
- 7 writes and 7 reads go to a path their caller passes, not to this repository.
- 11 reads go to the directory the command is run in (roster/ and sessions/), not to this repository.
- 1 command is built at run time and not followed.
- Statistics confidence is low: fewer than 30 qualifying commits in the window, and fewer than 25 source files reach 10 revisions.

Regenerate with `npx --yes @dogfood-lab/atlas map`.
