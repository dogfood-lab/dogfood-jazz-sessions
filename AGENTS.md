# AGENTS.md

Operating contract for coding agents working in `dogfood-lab/dogfood-jazz-sessions`.

## Verification Commands

- Node CLI & manifest tests (`Node >= 22`): `npm run verify`
- Package tarball check: `npm run pack:check`
- Python 5-layer theory & DSP invariants (`Python >= 3.11`): `PYTHONPATH=src .venv/Scripts/python.exe -m pytest -v` (or `.venv/bin/python -m pytest -v`)
- Site & Starlight handbook build: `cd site && npm run build`

## Repository Boundaries

- Keep `.cache/` (CC-BY 3.0 Salamander Grand V3 WAVs), lossless `sessions/**/*.wav`, `scratch/`, and `.venv/` untracked in `.gitignore`.
- Store all vocal character recipes and mic modes (`off_mic_bandstand` vs. `in_the_mic_lead_vocalist`) in `roster/characters.json`.
- Regenerate `atlas/` (`npx @dogfood-lab/atlas@1.29.0 map`) whenever tracked files or module boundaries change.
