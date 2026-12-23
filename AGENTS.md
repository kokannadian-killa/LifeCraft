# AGENTS.md: LifeCraft rules for coding agents and bots

Read this file fully before changing anything. It applies to every human and AI agent (Grok Bot, Cursor, Claude, etc.) working on this repo.
Also read `CONTRIBUTING.md` (how to clone/run/test/PR) and `ROADMAP.md` (what to work on, known issues).

**Full scope list:** `docs/FEATURES.md` lists every feature and option ever discussed, built or planned, in full detail. Check it before saying something is out of scope.

**Helpers (including JackieSaid's Cursor):** start at the **START HERE** section of `HELPER-TASKS.md`, which explains the next item and the steps with no background needed. Hands-off setup: `HELPER-SETUP.md`.

## 1. What LifeCraft is
A **location-based dark-fantasy RPG** that turns real-life effort into an adventure. Web build (static site, vanilla JS ES modules + three.js, no build step) is canonical.
- The player picks one of five classes (Barbarian, Holy Knight, Necromancer, Sorcerer, Assassin; male/female) and plays quests across four life pillars: **Mind, Body, Skills, Connect**.
- Quests can be sealed by device sensors (GPS, motion, compass), and **manual record always remains available beside sensors**.
- A 3D map (`realm3d.js`, `mapwalk.js`) shows the avatar walking where the player really is, among painted 2.5D billboard sprites: buildings, trees, props, 32+ horde enemies, stalkers, four demon lords, ravens, chests, haunts.
- Loop: do a real-life quest, earn XP and gold, level up (to 100), get loot (gear, runes, rings, torcs, quest items), fight turn-based horde battles (Strike / Guard / Leave), open caches, join guilds, spend talent points.

### Player-experience goals (judge every change against these)
1. **Feels good and fast on a phone.** Quick load, smooth map walking, no jank, no crashes. Target: phone time-to-playable at or below about 7.5 s on the reference profile (see `ROADMAP.md`).
2. **Rewarding, never punishing.** Worth is never a streak, a sensor or a quest count. **No XP, gold, level, skill or gear is ever lost** for inactivity, declining a quest, or losing a battle. No shadow-self/companion corruption or punitive streaks. No pay-to-win stat or drop.
3. **Moody and coherent art.** Decrepit gothic dark fantasy on real streets (rural Alberta, Mill Woods). Painted 2.5D look (Blender render at about 16 degree camera elevation, then Kuwahara paint pass; views front/34/side/back plus phone atlases). Four demonic map overlays switch at levels 25/50/75 (Lucifer, Beelzebub, Leviathan, Asmodeus). Sanctum UI uses parchment, tatter, fiber, scroll and mask textures. New art must match; do not restyle.
4. **Honest and private.** Local-first saves, no tracking, no ads, no loot-box SDKs, no card numbers collected.
5. **Finishing the game beats adding ideas.** Prefer closing roadmap items and known bugs over new features.

## 2. Non-negotiable rules for bots
**Scope and direction**
- Work **only** on items in `ROADMAP.md`, items in `docs/MASTER-CHECKLIST.md` that the roadmap lists, items on `HELPER-TASKS.md`, or a clearly scoped bug fix. If you have a new idea, open a GitHub Issue or ask in a PR comment. Do not build it unasked.
- **Do not change the game's direction, rules, vision or design guardrails** (section 1). Items in the checklist's "Design only, not a current feature" section stay out unless the owner asks.
- **One focused change per PR**, on its own branch (`fix/...`, `feat/...`, `perf/...`, `docs/...`). No drive-by refactors, reformatting, renames, mass edits or dependency churn. Small diffs the owner can review in minutes.
- Keep the existing architecture, file layout and code style. **No new frameworks, bundlers, build steps, transpilers or runtime dependencies.** Do not rewrite working modules.

**Git**
- **Never push to `master`** (or any branch you didn't create). Never merge your own PR. Never force-push or rewrite pushed history. Never change repo settings, collaborators, secrets or visibility.
- Open PRs against `master` using the PR template. The owner reviews and merges.

**Assets and art**
- **Never delete, overwrite, rename, move, regenerate or recompress anything under `assets/`, `art/`, `art-drop/`, `qa-shots/` or other art folders unless the task explicitly says so.** Add new files beside old ones with a new version suffix instead of replacing.
- Don't add huge files (keep every file far below GitHub's 100 MB limit; ask before adding anything over 5 MB). Do not commit generated output: perf traces, screenshots dumps, `tools/diag/*.jsonl`, `tools/perf/results/`, `__pycache__/`, `.pyc`.
- Don't spend paid image or model generation credits unless the task says so.

**Safety and privacy**
- No telemetry, analytics, tracking pixels, remote logging, third-party scripts or network calls to new hosts.
- **Planned backend, not built yet:** player accounts and cloud saves will use **Supabase** (sign in with Google or email); **Render** comes later, for live multiplayer (Ko, Dec 23, 2026). This is Lily's work. Don't add either service, or any other backend, unless Lily assigns it.
- **Planned social features, not built yet (Ko, Dec 23, 2026):** players create every guild, each with its own priorities and team values, and guild tasks and rewards follow them, with good and evil in mind. Also friends, everyone online visible on the map, guild and friend missions, trading and selling, leaderboards and stats, and later PvP and team horde hunts. Details: `docs/FEATURES.md` items 70, 76, 92 and 94–100. This is Lily's work; don't build any of it unless Lily assigns it.
- No secrets, tokens, API keys, personal data, local absolute paths or private hostnames in code, docs, logs, PR text or screenshots.
- Do not touch `_worker.js`, `_headers`, `manifest.webmanifest`, deploy files or any deployment config unless the task is specifically about them. **Do not deploy anything.**

**Quality**
- **Run the tests that cover what you changed and paste pass/fail counts in the PR.** Start with `python3 tests-e2e.py` (must stay 33/33) plus the matching suite (see `CONTRIBUTING.md`). A fix that makes any previously passing test fail is not ready.
- Never weaken, delete or skip a test to make it pass. If a test is wrong, explain why in the PR and fix the test narrowly.
- If a Chromium renderer reports "Target crashed", the machine is overloaded; rerun on an idle machine and say so. Don't report it as a pass.
- **Visual or UI change: include before/after screenshots** in the PR (phone 390x844 and desktop 1280x720). Don't commit the screenshots into the repo; attach them to the PR.
- Performance change: report before/after numbers using `tools/perf/` (alternate A/B runs, note machine load).
- **When unsure, ask in the PR (or a draft PR) instead of guessing.** A question costs less than a wrong direction.

## 3. How to pick work
1. Read `ROADMAP.md`, top to bottom. Take the highest-priority item that is not owned by an open PR (check open PRs and Issues first).
2. State in the PR which roadmap item it addresses.
3. Reproduce a bug before fixing it; add or extend a test when practical.
4. Stop at the item's scope. Note follow-ups in the PR instead of doing them.

## 4. Map of the code
`index.html` / `app.js` (UI, state, sheets) / `engine.js` (rules, XP, loot) / `battle.js` + `battle.css` / `haunts.js`, `hauntloot.js` / `story.js` / `sound.js` / `realm3d.js`, `mapwalk.js`, `terrain3d.js`, `backdrop3d.js`, `rural3d.js`, `ambient3d.js`, `worldfx.js`, `overlay3d.js` (3D map) / `sprites25d.js`, `mapsprites.js`, `buildings25d.js` (2.5D sprites) / `_worker.js` (edge worker) / `tests-*.py`, `tests-*.mjs` / `tools/` (perf, QA, fixtures).
Design notes: `MAP-NOTES.md`, `QA-NOTES.md`, `STALKERS-SPEC.md`, `SHADOW-SPEC.md`, `GEAR-RANDOM-SPEC.md`, `docs/MASTER-CHECKLIST.md`, `tools/perf/LOAD-PROFILE.md`.
