# dogfood-jazz-sessions: how it works

Mapped at 2026-12-16 from commit 5ec4b6c by Atlas 1.29.0.

## What this is

9 parts, mostly Python (35 files), JavaScript (4), TypeScript (3), CSS (2) and Astro (1). Work enters through 6 doors; CI, Release and dogfood-jazz each reach 2 parts, and CI is followed because a pull request goes through it. It publishes to npm. It deploys a site to GitHub Pages. People run dogfood-jazz and dogfood-jazz-critic. People import @dogfood-lab/dogfood-jazz-sessions.

## What changed since 2026-12-15 (4aa7752)

- dogfood-jazz now also runs src/vocal_critic/__main__.py.
- dogfood-jazz-critic (pyproject.toml) is a new command. It runs src/vocal_critic/cli.py.
- src/vocal_critic/__main__.py is now read by bin/dogfood-jazz.mjs.
- 9 files added and 7 changed content, across 4 parts.

## What comes in

1. **CI.** On a pull request to main; on a push to main; or by hand. Runs tests/node-cli.test.mjs and tests/.
2. **Release.** When a tag matching `v*.*.*` is pushed; or by hand. Runs tests/node-cli.test.mjs and tests/.
3. **Deploy site to GitHub Pages.** On a push to main touching 2 paths; or by hand. Runs site/astro.config.mjs and site/src/.
4. **dogfood-jazz** (a command people run). Runs bin/dogfood-jazz.mjs and src/vocal_critic/__main__.py.
5. **@dogfood-lab/dogfood-jazz-sessions** (the package people import). Loads src/index.d.ts and src/index.mjs.
6. **dogfood-jazz-critic** (a command people run). Runs src/vocal_critic/cli.py.

## What happens through CI

1. The workflow runs tests/node-cli.test.mjs and tests/ in tests.
2. That reaches src (31 files).

## Who reads the results

CI writes nothing this map can see.

## The other doors

**Release** runs tests/node-cli.test.mjs and tests/, reaches src, publishes to npm, creates a GitHub release, and uploads *.tgz and SHA256SUMS to the release.

**Deploy site to GitHub Pages** runs site/astro.config.mjs and site/src/, and deploys the site.

**dogfood-jazz** (a command people run) runs bin/dogfood-jazz.mjs and src/vocal_critic/__main__.py.

**@dogfood-lab/dogfood-jazz-sessions** (the package people import) loads src/index.d.ts and src/index.mjs.

**dogfood-jazz-critic** (a command people run) runs src/vocal_critic/cli.py.

## What breaks what

- **src** is imported by 1 part (bin), and by 1 more only from tests, is run as a child process by 1 part (bin), and sits on the path of 5 doors.
- **tests** is imported by no other part and sits on the path of 2 doors.

## What tends to change together

- **src/dogfood_jazz_cli.py** and **src/rhythm_dsp/__init__.py** changed together in 5 of 6 commits, inside the src part.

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

Read those in order to follow one run of dogfood-jazz end to end. This path follows dogfood-jazz (a command people run) from its entry, since CI runs only tests.

## What this map cannot see

- 2 reads use paths built at run time and are not named here.
- 9 writes and 10 reads go to a path their caller passes, not to this repository.
- 1 command is built at run time and not followed.
- Statistics confidence is low: fewer than 30 qualifying commits in the window, and fewer than 25 source files reach 10 revisions.

Regenerate with `npx --yes @dogfood-lab/atlas map`.
