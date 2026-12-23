# Contributing to LifeCraft

LifeCraft is a static web game (vanilla JS ES modules + three.js, 2.5D sprites and 3D map, no build step).
This file is written for human collaborators **and their AI bots (e.g. Grok Bot)**.

## Golden rules
1. **Never push directly to `master`** (or any shared branch). Work on your own branch and open a Pull Request. The owner (Ko) reviews and merges.
2. `master` is the canonical branch. (The GitHub default branch may still show an older branch, so always clone/check out `master` explicitly.)
3. Treat repo contents with care. Do not paste saves, keys or anyone's personal details anywhere, and never put personal or health details about team members in the repo, issues or PRs.
4. Do not commit secrets, API keys or personal data. Do not commit big generated output (traces, screenshots, `tools/perf/results/`, `tools/diag/*.jsonl`).
5. Do not rewrite shared history (no force-push to shared branches, no rebase of pushed commits).
6. Keep individual files well under 100 MB (GitHub hard limit). Ask before adding large binaries.

## Clone
```bash
git clone --branch master https://github.com/kokannadian-killa/LifeCraft.git
cd LifeCraft
```
The checkout is ~430 MB of working files (mostly `assets/`) and the full history is ~3 GB. For a faster start, use `git clone --depth 1 --branch master ...`. You must be added as a collaborator first, and authenticated (`gh auth login` or a personal access token with `repo` scope).

## Run
```bash
python3 -m http.server 8765      # in the repo root
# open http://localhost:8765/
```
- Save data lives in browser localStorage (`lifecraft.v1.sanctum`; guild/market board: `lifecraft.commons`).
- Dev mode (testing without GPS/motion sensors): open `/?dev=1` (turn off with `?dev=0`).
- If some UI art is missing, the UI falls back to parchment panels and placeholders.

## Test
Tests are Playwright (Python) and Node scripts in the repo root (`tests-*.py`, `tests-worker.mjs`). Keep `python3 -m http.server 8765` running, then:
```bash
pip install playwright && playwright install chromium
python3 tests-e2e.py            # core flow (create character, quests, views, mobile layout, no 404s/JS errors)
python3 tests-e2e-map.py        # map / 3D (heavier)
python3 tests-battle.py
python3 tests-haunts.py
node tests-worker.mjs           # Cloudflare worker (_worker.js)
```
Test environment variables (all optional; see `lc_testpaths.py`):
- `LC_SHOTS=<dir>`: where test screenshots are written (default `./test-output/`, gitignored).
- `LC_FIXTURES=<dir>`: folder with `overpass-leeridge.json` and `overpass-london.json` (large OSM captures, gitignored). `tests-e2e-map.py` prints `SKIP` and exits 0 when they are missing, so a SKIP is **not** a pass. Ask the owner for the fixtures if you need that suite.
- `LC_URL` / `BASE_URL`: test a server other than `http://localhost:8765/`.
- `tests-e2e.py` checks every image in `missing-assets.txt` if that file exists; otherwise it checks all top-level images under `assets/`.

Notes:
- Map/3D suites are CPU/GPU hungry. A "Target crashed" from the Chromium renderer on a busy or low-RAM machine is an environment problem, not necessarily a regression; rerun on an idle machine.
- Run the suites relevant to the files you changed, and report results in the PR.

## Submitting a fix (branch + PR)
```bash
git fetch origin
git checkout -b fix/<short-description> origin/master     # or feat/..., docs/...
# ...make small, focused changes...
git add <specific files>
git commit -m "Short imperative summary of the fix"
git push -u origin fix/<short-description>
gh pr create --base master --title "Fix: ..." --body-file PR.md   # or open it in the GitHub UI
```
PR checklist (put it in the PR description, see `HANDOFF-TEMPLATE` style):
- What was broken (error message / steps to reproduce) and what changed.
- Files touched.
- Tests run and results (paste pass/fail counts).
- Known issues / follow-ups.
- Whether it is ready to merge.

Keep PRs small, one bug per PR. Do not edit unrelated files; other contributors and bots work in parallel.

## Where to look first
- `HELPER-TASKS.md` **START HERE** section, for helpers (hands-off setup: `HELPER-SETUP.md`)
- `docs/FEATURES.md` full list of every feature and option ever discussed
- `README.md` quick start
- `MAP-NOTES.md`, `QA-NOTES.md`, `STALKERS-SPEC.md`, `SHADOW-SPEC.md`, `GEAR-RANDOM-SPEC.md` design and QA notes
- `docs/`, `tools/perf/LOAD-PROFILE.md` performance profiling
- Main code: `app.js` (UI/state), `engine.js` (rules), `battle.js`, `realm3d.js` + `mapwalk.js` (3D map), `sprites25d.js`/`mapsprites.js` (2.5D sprites), `story.js`, `_worker.js` (edge worker).
