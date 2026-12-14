# Ship Gate

> No repo is "done" until every applicable line is checked.
> Copy this into your repo root. Check items off per-release.

**Tags:** `[all]` every repo · `[npm]` `[pypi]` `[vsix]` `[desktop]` `[container]` published artifacts · `[mcp]` MCP servers · `[cli]` CLI tools

---

## A. Security Baseline

- [x] `[all]` SECURITY.md exists (report email, supported versions, response timeline) — executed by `npx @mcptoolshop/shipcheck security-docs` (2026-12-14: GitHub Private Vulnerability Reporting enabled + documented)
- [x] `[all]` README includes threat model paragraph (data touched, data NOT touched, permissions required) — executed by `npx @mcptoolshop/shipcheck security-docs` (2026-12-14)
- [x] `[all]` No secrets, tokens, or credentials in source or diagnostics output — executed by `npx @mcptoolshop/shipcheck secrets` & `identity-scan.py` `RESULT CLEAN` (2026-12-14)
- [x] `[all]` No telemetry by default — state it explicitly even if obvious (2026-12-14)

### Default safety posture

- [ ] `[cli|mcp|desktop]` SKIP: CLI performs no destructive kill, delete, or service-restart operations
- [x] `[cli|mcp|desktop]` File operations constrained to known directories (`roster/`, `sessions/`, and explicit `--out <dir>`) (2026-12-14)
- [ ] `[mcp]` SKIP: not an MCP server
- [ ] `[mcp]` SKIP: not an MCP server

## B. Error Handling

- [x] `[all]` Errors follow the Structured Error Shape: `code`, `message`, `hint`, `cause?`, `retryable?` (`JazzCliError` in `src/index.mjs` & JSON stderr envelopes in `dogfood_jazz_cli.py`, 2026-12-14)
- [x] `[cli]` Exit codes: 0 ok · 1 runtime error · 2 usage/validation error (verified in `tests/node-cli.test.mjs`, 2026-12-14)
- [x] `[cli]` No raw stack traces without `--debug` (2026-12-14)
- [ ] `[mcp]` SKIP: not an MCP server
- [ ] `[mcp]` SKIP: not an MCP server
- [ ] `[desktop]` SKIP: not a desktop GUI application
- [ ] `[vscode]` SKIP: not a VS Code extension

## C. Operator Docs

- [x] `[all]` README is current: what it does, install, usage, supported platforms + runtime versions (2026-12-14)
- [x] `[all]` CHANGELOG.md (Keep a Changelog format, `[0.1.0] - 2026-12-14`)
- [x] `[all]` LICENSE file present and repo states support status (`MIT`, 2026-12-14)
- [x] `[cli]` `--help` output accurate for all commands and flags (`bin/dogfood-jazz.mjs` & `src/dogfood_jazz_cli.py`, 2026-12-14)
- [x] `[cli|mcp|desktop]` Logging levels defined: clean stdout / `--json` machine output / structured stderr — zero secrets handled (2026-12-14)
- [ ] `[mcp]` SKIP: not an MCP server
- [x] `[complex]` Comprehensive 7-page Starlight Handbook (`site/src/content/docs/handbook/`): getting started, sessions, character voices, 5-layer DSP architecture, CLI reference, security & release rails (2026-12-14)

## D. Shipping Hygiene

- [x] `[all]` `verify` script exists (`npm run verify` + CI Python `pytest`, 2026-12-14)
- [x] `[all]` Version in manifest matches git tag (`0.1.0` lockstep across `package.json` & `pyproject.toml`, pre-release untagged `main` verified via `shipcheck manifest`, 2026-12-14)
- [x] `[all]` Dependency scanning runs in CI (`dependabot.yml` + GitHub vulnerability alerts + `pages.yml` `npm audit`, 2026-12-14)
- [x] `[all]` No known high/critical vulnerabilities in any dependency tree, and Dependabot alerts are enabled (`0` vulnerabilities in `/` and `/site`, verified via `shipcheck deps`, 2026-12-14)
- [x] `[all]` Automated dependency **update** mechanism exists (`.github/dependabot.yml` configured across npm `/`, `/site`, and `github-actions`, 2026-12-14)
- [x] `[npm]` Published via OIDC trusted publishing with `--provenance` — configured in `.github/workflows/release.yml` (`npm@11.5.1` OIDC sandbox + `NPM_CONFIG_PROVENANCE=true` + `actions/attest-build-provenance`, ready for `v0.1.0` tag cut)
- [x] `[npm]` **Every publishable package** passes `npx @mcptoolshop/shipcheck pack` (`@dogfood-lab/dogfood-jazz-sessions@0.1.0`, 2026-12-14)
- [x] `[npm]` `engines.node` set (`>=22.0.0`) · `[pypi]` `requires-python` set (`>=3.11`) (2026-12-14)
- [x] `[npm]` Lockfile committed (`package-lock.json` & `site/package-lock.json`, 2026-12-14)
- [ ] `[vsix]` SKIP: not a VS Code extension
- [ ] `[desktop]` SKIP: not a desktop installer

## E. Identity (soft gate — does not block ship)

- [x] `[all]` Logo in README header (`mcp-tool-shop-org/brand` `logos/dogfood-jazz-sessions/readme.png`, `1024x1024`, 2026-12-14)
- [ ] `[all]` SKIP: 7-language README translations deferred until `v0.1.0` npm/GitHub release cut per held-publish rule
- [x] `[org]` Landing page (`@mcptoolshop/site-theme@2.3.0`) + 7-page Starlight Handbook (`https://dogfood-lab.github.io/dogfood-jazz-sessions/`, 2026-12-14)
- [x] `[all]` GitHub repo metadata: description, homepage, topics (`dogfood-lab/dogfood-jazz-sessions`, 2026-12-14)
