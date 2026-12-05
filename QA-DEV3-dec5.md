# QA of dev3.lifecraft.world, Dec 5 2026 (build e4ec053c = master dfa30438 + Options > Import save)

Branch `taskbot/qa-dec5` (from origin/master dfa30438). Live lifecraft.world was never touched. Nothing pushed to master, nothing deployed, nothing deleted.
Box state during the run: load 18-24 (7+ foreign busy-loop `sh -c while :; do :; done` processes, not mine), 2-10 GB free. Suites ran one at a time through `tools/diag/e2e_guard.py --url https://dev3.lifecraft.world/ --max-load 60`.

**Status of this document:** sections marked PENDING were not finished yet when it was first written; see "Not run / still open" at the end.

## 0. dev3 serves the right build
All index stamps are `?v=e4ec053c`. battle.js, engine.js, sound.js, intro.js, mapwalk.js and styles.css are byte-identical to e4ec053c. app.js differs only by the `realm3d.js?v=e4ec053c` import stamp; `_headers` is the build rewrite. e4ec053c (and Lily's 63a4f0a9) are **not on origin** (they live on her local fix/import-save branch). Push that branch or the deployed build can't be reproduced from GitHub.

## 1. Ranked broken list
| # | Sev | Finding | Where | Real bug? |
|---|---|---|---|---|
| 1 | **High** | Import accepts wrong-schema files. `{"name":"x"}` or a package.json (`{"name":"lifecraft","version":..}`) shows "Load x?" and, on confirm, **replaces the character with the demo character blended in**: level 5, 419 gold, demo gear, name "x"/"lifecraft". Cause: `askImport` only needs a string `name`; `load()` then uses `defaultState()` as the base when `begun` is missing. | app.js askImport / load | real |
| 2 | **High** | `inventory` (or `owned`...) that isn't a list makes `load()` throw, the catch returns `defaultState()` (**Alex Mercer, level 5**) and `save()` then writes it over the real save. Same path for `quests` not a list (render breaks: `.map is not a function`) and `owned` as an object (reload never completes). | app.js load / confirm-import | real (tampered files only) |
| 3 | Medium | Tampered numbers are loaded as-is: coins -999999, `"NaN"`, 1e15; level -5 or `"7"`; xp -50. Level 9999 is silently clamped to 10 by the shadow-gate bank, so that one is OK. | app.js confirm-import | real |
| 4 | Medium | No backup: confirm overwrites the previous save with no copy anywhere (the modal only says "Export it first"). | confirm-import | real, design gap |
| 5 | Low | A 12 MB JSON file is accepted into the confirm modal. Confirming fails safely (localStorage quota, toast "Could not save", current save kept). Refuse it before parsing instead. | import-save | real, low |
| 6 | Low | Position after import: the exported `__lastFix` is restored correctly, but any GPS fix overwrites it as soon as the game loads (expected; tests use GPS off). Not a bug. | | n/a |
| 7 | Low | `tests-haunts.py` "scare vignette: single fade" samples `[0,0,0,...]`. | tests-haunts.py | **flaky/outdated test** (the 200 ms-spaced samples start after a slow evaluate on a loaded box; the 4 s scare is already over). haunts.js is untouched since Nov 19. |
| 8 | Low | `tests-sprites.py` "offscreen horde defs disposed by the sweep": `{before:0, after:0, disposed:280}`. 280 defs were already disposed before the check, so `after < before` can't hold. | tests-sprites.py | **flaky/outdated test** (timing: the sweep ran before the test's own `_sweepNow`) |
| 9 | Low | `tests-map3d.py` times out waiting 90 s for `lifecraft:ravenscouted` after the first 10 checks pass. | tests-map3d.py | **flaky under load** (not reproduced as a game bug; rerun when the box is quiet) |
| 10 | Low | `tests-story.py` "Book of Your Year recap" fails (43/44; was 44/44 on Nov 19). The test moves the story clock forward with the dev buttons (+7 d twice, +1 d per place visit, 10-day gap, ...: roughly 27+ days). Today is Dec 5, so the story clock crosses into 2027, while the chapters were finished in 2026; the book only counts the current year. Not verified by a rerun with a faked date, but the arithmetic fits and the failure appears exactly when the calendar gets within ~4 weeks of year end. | tests-story.py | **date-dependent test**, not a game bug (Book of Your Year is correct to list only the current year) |

Items that were broken on Nov 19 and are now fixed on dev3: map suite London failures (125/125 now, was 118/122), proxy answering, intro gating (see below).

## 2. Suite results vs dev3 (Nov 19 in brackets)
| Suite | Dec 5 | Nov 19 |
|---|---|---|
| tests-battle | **244/244** | 244 |
| tests-e2e | **33/33** | 33 |
| tests-e2e-modals | **55/55** | 55 |
| tests-spawns | **55/55** | 53 |
| tests-audio | **16/16** | 15 |
| tests-features | **48/48** | skew |
| tests-hauntloot | **31/31** | 31 |
| tests-story | 43/44 (#10, outdated test) | 44 |
| tests-e2e-classes-dev | **28/28** | 28 |
| tests-engine-names (new) | **9/9** | n/a |
| tests-e2e-map | **125/125** | 118/122 |
| tests-buildings25d | **11/11** | not run |
| tests-rural | **12/12** | not run |
| tests-haunts | 21/22 (#7 flaky) | aborted (memory) |
| tests-sprites | 19/20 (#8 flaky) | not run |
| tests-map3d | 10 pass then timeout (#9 flaky) | not run |
| tests-save-import (new) | see section 5 | n/a |

Harness suites (haunts, buildings25d, sprites, map3d, rural) load the game from dev3 with OSM served from fixtures (my `LC_URL` hook in tools/geo-harness/harness.py). Logs: `qa-shots/dev3-dec5/logs/`, `tools/diag/e2e_guard-dec5-*.jsonl`.

## 3. Proxy fix (`/api/osm`)
Checked with curl against dev3:
- Uncached cells (London 15/16372/10895, Paris 15/16597/11273) answer in **3.1 s** with `{"warming":true,"direct":true,"retry":30,"degraded":true}` and `X-Cache: WARMING` (was 25 s on Nov 19). Matches the new `RESPOND=3000`.
- **The cache does fill now:** Lee Ridge and London were `HIT` (773 KB, 0.11-0.16 s) on the next request a minute later. (Nov 19: never filled.) Overpass itself takes ~35 s for the London cell from this box (2.9 MB), so the first visit to a new area still shows the direct-fetch path for ~30 s; after that it is cached for 30 days.
- Paris cell: still WARMING on the first retry (job needs ~30 s); not re-polled.

## 4. Intro, load numbers, spec items
PENDING: see "Not run / still open".

## 5. Save system
Test: `tests-save-import.py` (Playwright, honours `LC_URL`; 167 checks). Old saves are real saves **generated by running old builds from git history** (`tools/qa-dev3/dec5/oldsave_gen.py` serves code from `git show REV:path`, creates a Sorcerer, records quests, adds 777 gold; dumps are in `qa-shots/dev3-dec5/oldsaves/`): 017dcb4e (18 Oct import, before `begun`/hpVer/gearVer), 8c031ead, 2c19cbd6, 46ed3293 (19 Oct), 2d15b8eb (22 Oct), f250ca33 (19 Nov), 90e9df3f (1 Dec), dfa30438 (master).

**What works on dev3 (e4ec053c):**
- Export gives `lifecraft-save.json` with level, coins, inventory, quests, history, equipped and `__lastFix`.
- Export -> import -> reload round trip keeps name, class, level, xp, gold, inventory, owned, quests, history, equipped **and position** (GPS off). Survives a second reload. No page errors.
- Old saves: all 8 revisions keep name/level/xp/gold/inventory/owned/quests/position both when stored directly and when imported, and migrate (hpVer 2, hp 80, gearVer 1) with no demo-graft.
- Refused with "That file is not a LifeCraft save.", current save unchanged, no page errors: malformed JSON, not JSON, truncated export, empty file, JSON array/null/number, `{}`, unrelated object, `{"level":"5"}`, PNG (as .png and renamed .json), CSV.
- HTML/script in name, quest title, item name and img attributes, `__proto__` pollution and a bad `__lastFix`: no script ran, no pollution, game renders (esc() everywhere it matters).

**What fails on dev3:** findings 1-5 above. Run results: 142 passed / 12 failed on dev3 (the 12 are all in findings 1-3 and 5; log `qa-shots/dev3-dec5/logs/e2e_guard-dec5-save-import-0.log`).

**Proposed fix (not merged, not deployed):** `tools/qa-dev3/dec5/importfix/import-validation.diff` (against e4ec053c app.js, 49 lines). It adds `importProblem()` (requires name string, level 0-200, coins 0-1e9, quests list, list/object types for the rest), refuses files over 3 MB before reading them, and keeps one backup of the replaced save in `lifecraft.v1.sanctum.backup`. I tested it without deploying anything: `importfix/serve_patched.py` proxies dev3 and swaps in the patched app.js. Result: **167/167 pass** with the patch (all 12 failures gone, old saves and the round trip still pass). Decision for Lily/Ko: apply the diff on fix/import-save (I did not merge into lily's branch; her commits aren't on origin).

## 6. Map Bot files
No Map Bot files touched (mapsprites.js, haunts.js, sprites25d.js, buildings25d.js unchanged). Only tools/geo-harness/harness.py got the `LC_URL` hook.

## 7. Not run / still open
- Load numbers (Pixel 7 slow 4G cold/warm vs Nov 19: 119/107 s map data, 1,468 requests, 16.5 MB), intro checks (plays once, Skip, 720p, muted when Sound is off), spawn first-30-s timeline, health 80 / +1 per 3 s, sound gating: see the update commits after this one; if this section is unchanged they did not run (memory/load).
- Map and haunts suites were rerun this time (125/125 and 21/22). map3d needs a quiet box to confirm #9.
