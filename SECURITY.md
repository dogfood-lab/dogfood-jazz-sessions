# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :--- |
| `0.1.x` (`main`) | Yes |

## Reporting a Vulnerability

Please report security vulnerabilities privately through **GitHub Private Vulnerability Reporting**:

- **Report URL:** <https://github.com/dogfood-lab/dogfood-jazz-sessions/security/advisories/new>

Include:
- Description of the vulnerability and affected component (`bin/dogfood-jazz.mjs`, `src/jazz_improv/`, or `src/rhythm_dsp/`)
- Minimal reproduction command or input file
- Version or commit SHA affected
- Potential impact

### Response Timeline

| Action | Target |
| :--- | :--- |
| Acknowledge report | 48 hours |
| Assess severity & triage | 7 days |
| Release fix & advisory | 30 days |

## Threat Model & Data Scope

`dogfood-jazz-sessions` (`@dogfood-lab/dogfood-jazz-sessions`) operates **100% locally and offline**:

- **Data touched:** Reads packaged JSON/MIDI session manifests (`sessions/*/manifest.json`), character voice recipes (`roster/characters.json`), and—when running the local Python DSP renderer—local sample directories (`.cache/salamander/`, `KOKORO_MODEL_DIR`) and user-specified `--out <dir>` output directories.
- **Data NOT touched:** Does not read browser cookies, SSH keys, cloud credentials, environment secrets, or files outside the repository and explicit `--out` target path.
- **Network egress:** **Off (`0` outbound requests).** Both the Node CLI (`dogfood-jazz`) and the Python 5-layer improvisation & DSP renderer execute completely offline with zero telemetry, zero analytics, and zero cloud inference calls.
- **Subprocess boundaries:** `dogfood-jazz render` invokes the local Python interpreter via `child_process.spawnSync` with an argument array (`shell: false`, preventing shell metacharacter injection), and `dogfood_jazz_cli.py` invokes `ffmpeg` (if installed) via `subprocess.run([...], stdin=subprocess.DEVNULL)` without `shell=True`.

## Artifact Verification (Release Readiness)

Published npm releases (`@dogfood-lab/dogfood-jazz-sessions`) and GitHub Immutable Releases are built via GitHub Actions OIDC Trusted Publishing with Sigstore provenance and SLSA build attestations:

```bash
npm audit signatures
gh attestation verify <tarball.tgz> --owner dogfood-lab
```
