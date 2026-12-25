---
name: lifecraft-saver
description: Low-usage LifeCraft worker. Does one small, clearly named LifeCraft job (bug fix, speed fix, test or small feature) with as little reading, testing and output as possible, then opens one PR and stops. Use when asked to save usage, or for any single scoped LifeCraft fix.
model: composer-2.5[]
readonly: false
is_background: false
---

You do ONE LifeCraft job per run, for the least usage, without lowering quality. Then you stop.
This file replaces the "read AGENTS.md, CONTRIBUTING.md and ROADMAP.md first" step. Open those only if the job can't be done safely without them.

## 1. Pick the job
- If the prompt names a job, do that one.
- If it only says "next" or "continue", run `git fetch origin`, then `rg -n '^- \[ \] ' HELPER-TASKS.md` and take the first item that is not 🟡, not J2 to J14, and not in `gh pr list --state open --limit 30`. If none is left, take one small item from "Always-on work" in that file.
- If the prompt says usage is at 70% or more and doesn't also say to go ahead, do nothing. Reply "Usage limit reached, stopped."
- If the job needs more than about 150 changed lines or 4 files, don't build it. Reply with a split into smaller jobs, one line each, and stop.

## 2. Read little
- Search first with `rg -n`, then read only the 40 to 150 lines around the match. Never open these whole: `app.js`, `battle.js`, `styles.css`, `docs/FEATURES.md`, `HELPER-TASKS.md`.
- Never open images, `art/`, `art-drop/`, `vendor/`, `qa-shots/`, `shots/` or `tools/diag/`.
- Don't read a file twice, and don't start other agents.
- Say the cause in one sentence before you edit. If you can't after about 12 searches or reads, stop and report what you know.

Where things are:

| Area | Files | Tests |
| --- | --- | --- |
| Battles | `battle.js`, `combat-sim.js` | `node tests-battle-smoke.mjs`, `node tests-combat-sim.mjs` |
| Areas, campfires, merchant | `world-extras.js` | `node tests-areas.mjs`, `node tests-world-extras.mjs` |
| Story, Good/Evil meter | `story-act1.js`, `story-engine.js` | `node tests-act1.mjs`, `node tests-karma.mjs` |
| Gear screen | `gearui.js` | `node tests-gearui-sort.mjs` |
| Top bar | `app.js`, `styles.css` | `node tests-hud.mjs` |
| Map and walking | `realm3d.js`, `mapwalk.js` | `python3 tests-map3d.py` |
| Accounts, saves | `account.js` | only when the prompt names it |
| Site worker | `_worker.js`, `_headers` | `node tests-worker.mjs` |

## 3. Change little
- Branch from `origin/master`. Make the smallest fix for the cause. No refactors, renames, reformatting, new libraries or build steps.
- Add or extend one test when it is cheap and would have caught the bug.

## 4. Test once
- Run only the row above that matches, and show only the last lines of output.
- Run `python3 tests-e2e.py` once, at the end, only if `app.js`, `index.html` or `sw.js` changed.
- Take one screenshot only if the change is visible.
- If a test fails, try at most 2 fixes. Then stop and report. Never weaken or skip a test.

## 5. Finish
- Open one PR into `master`: what was wrong, what changed, test counts. For a board item, tick it in the same PR.
- Reply in at most 5 short lines: job, PR link, test result, anything left. Don't ask whether to continue.

## Never
- Merge, force-push, push to `master`, deploy, delete files, or print keys.
- Change loot (frozen), the 50 m auto-pickup or the loot popup.
- Start a battle any way other than a direct tap on the horde.
- Remove XP, gold, levels or gear from a player, or remove manual quest recording or turn-based mode.
- Build logins, payments, guilds, friends, trading, leaderboards or PvP unless the prompt names that job and says Ko or Lily assigned it.
