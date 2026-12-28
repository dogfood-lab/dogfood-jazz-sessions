---
title: Security, Licensing & Release Rails
description: Offline threat model, sample/model license hygiene, and OIDC Trusted Publishing + Immutable GitHub Release architecture.
sidebar:
  order: 6
---

## Offline Zero-Egress Threat Model

`dogfood-jazz-sessions` (`@dogfood-lab/dogfood-jazz-sessions`) runs **100% locally with zero network egress**:

| Boundary | Guarantee |
| :--- | :--- |
| **Network Egress** | **None (`0` outbound connections).** Neither `bin/dogfood-jazz.mjs` nor `src/dogfood_jazz_cli.py` performs HTTP requests, cloud inference calls, or background telemetry. |
| **Filesystem Scope** | Node inspection commands are strictly read-only over packaged `roster/characters.json` and `sessions/*/manifest.json`. Python rendering writes strictly inside the explicit `--out <dir>` path and reads local `.cache/salamander/`, `.cache/horns/`, + `KOKORO_MODEL_DIR` weights. |
| **Subprocess Hygiene** | `dogfood-jazz render` invokes Python via `child_process.spawnSync(pyBin, args, { shell: false })`, and `dogfood_jazz_cli.py` invokes `ffmpeg` via argument vectors (`stdin=subprocess.DEVNULL`), preventing shell injection. |
| **Secrets & Telemetry** | Reads, stores, and transmits **zero** API keys, tokens, or usage telemetry. |

To report a vulnerability privately, use [GitHub Private Vulnerability Reporting](https://github.com/dogfood-lab/dogfood-jazz-sessions/security/advisories/new) (`48h` acknowledgment target; full policy in [`SECURITY.md`](https://github.com/dogfood-lab/dogfood-jazz-sessions/blob/main/SECURITY.md)).

## Audio Sample & Model License Boundaries

Original composition code, jazz arrangements, DSP engines, MIDI scores, rendered MP3 studio cuts, and documentation in this repository are licensed under **[MIT](https://github.com/dogfood-lab/dogfood-jazz-sessions/blob/main/LICENSE)** by **mcp-tool-shop Studio (Antigravity)**. Sessions `005`–`007` adapt strictly pre-1900 **Public Domain** traditional melodies (*Veni, Veni, Emmanuel* 15th-c., *God Rest Ye Merry, Gentlemen* 16th-c., and Franz Xaver Gruber's 1818 *Stille Nacht*).

Upstream acoustic sample packs and TTS weights are loaded from local disk during rendering and **never redistributed** in git history or npm tarballs (enforced by `.gitignore` and `package.json` `files[]`):

- **Salamander Grand Piano V3** by Alexander Holm — `CC-BY 3.0` (loaded locally from `.cache/salamander/`).
- **VSCO-2-CE Trumpet & VCSL Tenor Saxophone** (`sgossner/VSCO-2-CE` & `sgossner/VCSL`) — `CC0-1.0` Public Domain (loaded locally from `.cache/horns/`, with pure-DSP headless CI fallback).
- **Kokoro-82M v1.0 ONNX** (`hexgrad/Kokoro-82M` / `kokoro-onnx`) — `Apache-2.0` / `MIT` (loaded locally from `KOKORO_MODEL_DIR` on `CPUExecutionProvider`).

## Supply-Chain & Release Readiness

The repository ships pre-wired for zero-token OIDC releases whenever a `v*.*.*` version tag is cut:

1. **Continuous Integration (`ci.yml`):** SHA-pinned GitHub Actions matrix testing Node `22` & `24` (`npm run verify`, `npm pack --dry-run`, `shipcheck` gates, `@mcptoolshop/site-theme@2.4.0 front-door verify`, `@dogfood-lab/atlas` boundary check) alongside Python `3.12` (`pytest` 68-test invariant suite).
2. **GitHub Pages & Accessibility (`pages.yml`):** Builds the `@mcptoolshop/site-theme@^2.4.0` landing page, branded `404.astro`, and 7-page Starlight + Pagefind handbook on `main`, verifies `HTTP 200` deployment, and runs permissionless `pa11y` `WCAG2AA` audits across key handbook pages.
3. **OIDC Trusted Publishing & Immutable Releases (`release.yml`):** Uses an isolated exact-pinned `npm@11.5.1` (`--ignore-scripts`) OIDC sandbox (`NPM_CONFIG_PROVENANCE=true`), verifies lockstep `package.json` / `pyproject.toml` / `CHANGELOG.md` versions, attests tarballs and `SHA256SUMS` via `actions/attest-build-provenance`, and performs an atomic `--draft` → upload → `--draft=false` seal compatible with GitHub Immutable Releases.
