# Scorecard

**Repo:** `dogfood-lab/dogfood-jazz-sessions`
**Date:** `2026-12-14`
**Type tags:** `[all] [npm] [cli] [pypi]`

## Pre-Remediation Assessment

| Category | Score | Notes |
| :--- | :--- | :--- |
| A. Security | 5/10 | Offline Python DSP codebase only; lacked `SECURITY.md`, README threat model, and Private Vulnerability Reporting. |
| B. Error Handling | 5/10 | Python `argparse` exited raw on missing `--out`; no Node CLI or structured JSON error envelope. |
| C. Operator Docs | 6/10 | Session `README.md` liner notes present, but no `CHANGELOG.md`, character roster docs, or searchable Starlight handbook. |
| D. Shipping Hygiene | 4/10 | No `package.json`, lockfile, CI matrix, dependency alerts, or OIDC/Immutable Release workflow. |
| E. Identity (soft) | 4/10 | Local `assets/logo.jpg` and GitHub topics present; not registered in `brand` and no landing page/handbook. |
| **Overall** | **24/50** | Initial showcase commit (`213e060`). |

## Key Gaps Remediated

1. Saved persistent vocal character recipes (`roster/characters.json`) separating default `off_mic_bandstand` musicians from deliberate `in_the_mic_lead_vocalist` guests, and wired `@dogfood-lab/dogfood-jazz-sessions@0.1.0` Node `>= 22` CLI + ESM API.
2. Added `SECURITY.md` (with GitHub Private Vulnerability Reporting enabled), `CHANGELOG.md`, `.github/dependabot.yml`, `SHIP_GATE.md`, and structured JSON error envelopes (`0`/`1`/`2` exit codes).
3. Registered `logos/dogfood-jazz-sessions/readme.png` in `mcp-tool-shop-org/brand` (`#142`), scaffolded the `@mcptoolshop/site-theme@2.3.0` landing page + 7-page Starlight/Pagefind handbook (`0` vulnerabilities across `/` and `/site`), and wired SHA-pinned `ci.yml`, `pages.yml` (`pa11y` `WCAG2AA`), and `release.yml` (OIDC + SLSA + atomic Immutable Release).

## Post-Remediation

| Category | Before | After |
| :--- | ---: | ---: |
| A. Security | 5/10 | 10/10 |
| B. Error Handling | 5/10 | 10/10 |
| C. Operator Docs | 6/10 | 10/10 |
| D. Shipping Hygiene | 4/10 | 10/10 |
| E. Identity (soft) | 4/10 | 8/10 *(translations deferred until `v0.1.0` release cut)* |
| **Overall** | **24/50** | **48/50** |
