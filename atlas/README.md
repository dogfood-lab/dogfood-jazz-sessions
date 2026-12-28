# dogfood-jazz-sessions: how it works

Mapped at 2026-12-28 from commit 3db414d by Atlas 1.29.0.

## What this is

9 parts, mostly Python (28 files), JavaScript (5), Astro (4), TypeScript (4) and CSS (2). Work enters through 5 doors; Release and dogfood-jazz each reach 2 parts, and Release is followed because it is a workflow, where the others are installed for people to use. It publishes to npm. It deploys a site to GitHub Pages. People run dogfood-jazz and dogfood-jazz-cli. People import @dogfood-lab/dogfood-jazz-sessions.

## What changed since 2026-12-28 (84ddf35)

- CI (.github/workflows/ci.yml) is no longer a door.
- LICENSE is now read by pyproject.toml.
- 1 file added, 1 removed and 3 changed content, across 3 parts.

## What comes in

1. **Release.** When a tag matching `v*.*.*` is pushed; or by hand. Runs tests/node-cli.test.mjs and tests/.
2. **Deploy site to GitHub Pages.** On a push to main touching 4 paths; or by hand. Runs site/scripts/stage-media.mjs, site/astro.config.mjs and site/src/.
3. **dogfood-jazz** (a command people run). Runs bin/dogfood-jazz.mjs.
4. **@dogfood-lab/dogfood-jazz-sessions** (the package people import). Loads src/index.d.ts and src/index.mjs.
5. **dogfood-jazz-cli** (a command people run). Runs src/dogfood_jazz_cli.py.

## What happens through Release

1. The workflow runs tests/node-cli.test.mjs and tests/ in tests.
2. That reaches src (26 files).
3. It publishes to npm.
4. It creates a GitHub release.
5. It uploads *.tgz and SHA256SUMS to the release.

## Who reads the results

Release writes nothing this map can see.

## The other doors

**Deploy site to GitHub Pages** runs site/scripts/stage-media.mjs, site/astro.config.mjs and site/src/, writes to site/public/media/, which is not tracked, and deploys the site.

**dogfood-jazz** (a command people run) runs bin/dogfood-jazz.mjs and reaches src.

**@dogfood-lab/dogfood-jazz-sessions** (the package people import) loads src/index.d.ts and src/index.mjs.

**dogfood-jazz-cli** (a command people run) runs src/dogfood_jazz_cli.py.

## What breaks what

- **src** is imported by 1 part (bin), and by 1 more only from tests; it sits on the path of 4 doors.

## What tends to change together

- **src/rhythm_dsp/__init__.py** and **tests/test_improv_invariants.py** changed together in 5 of 7 commits, and the tests part imports the src part.
- **src/dogfood_jazz_cli.py** and **src/rhythm_dsp/__init__.py** changed together in 5 of 9 commits, inside the src part.
- **src/dogfood_jazz_cli.py** and **tests/test_improv_invariants.py** changed together in 5 of 9 commits, and the tests part imports the src part.

Confidence is low: fewer than 30 qualifying commits in the window, and fewer than 25 source files reach 10 revisions.

Window: 180 days; a pair counts from 3 shared commits, since the window holds fewer than 30 qualifying commits.

## What no test touches

Every code part is touched by at least one test.

bin is touched by tests only through a spawn: a test runs its files as a child process.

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

Read those in order to follow one run of dogfood-jazz end to end. This path follows dogfood-jazz (a command people run) from its entry, since Release runs only tests.

## What this map cannot see

- 2 reads use paths built at run time and are not named here.
- 2 writes go to places this repository does not track, so they are not listed as generated.
- 7 writes and 7 reads go to a path their caller passes, not to this repository.
- 11 reads go to the directory the command is run in (roster/ and sessions/), not to this repository.
- 1 command is built at run time and not followed.
- Statistics confidence is low: fewer than 30 qualifying commits in the window, and fewer than 25 source files reach 10 revisions.

Regenerate with `npx --yes @dogfood-lab/atlas map`.
