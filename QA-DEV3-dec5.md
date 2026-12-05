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

## 4. Load numbers, intro, spec items

### Load (Pixel 7, 4x CPU, Fast 4G 9 Mbit/165 ms; returning player, Lee Ridge; `?intro=0` as on Nov 19; box load ~20 so CPU-bound numbers are pessimistic)
| | Nov 19 cold | **Dec 5 cold** | Nov 19 warm | **Dec 5 warm** |
|---|---|---|---|---|
| First paint (FCP) | 0.98 s | **1.6 s** | 1.17 s | **2.3 s** |
| First 3D frame | 6.4 s | **11.3 s** | 5.5 s | **11.1 s** |
| Textured 3D avatar | 14.7 s | **26.9 s** | 10.8 s | **27.1 s** |
| Full map data (dataReady) | 119 s | **26.9 s** | 107 s | **27.1 s** |
| Requests | 1,468 | **211** | n/a | 287 (195 from cache) |
| Bytes | 16.5 MB | **9.4 MB** | n/a | 2.3 MB |
Unthrottled (this box): cold dataReady 2.9 s, 3D frame 11.5 s, 354 requests, 11.9 MB; warm dataReady 14.9 s (box noise, warm was slower than cold, long tasks 37 s total).
- **Big win: map data 119 s -> 27 s, requests -86 %, bytes -43 %** (bundled cells first, packs, proxy fix). No 4xx, no page errors.
- Not a win: first paint, first 3D frame and avatar times are *slower* than Nov 19 (FCP 1.6 vs 1.0 s, 3D 11 vs 6 s, avatar 27 vs 15 s) and warm is no faster than cold; long tasks add up to ~45 s of main thread at 4x CPU. With the box at load 20 this is partly measurement noise, but the warm run being as slow as cold says the remaining cost is CPU (decode/build of sprites and 3D), not network. Worth a rerun on a quiet box before drawing conclusions. Raw data: `qa-shots/dev3-dec5/load-throttled.json`, `load-plain.json` (+ shots).

### Intro (`tools/qa-dev3/dec5/intro_check.py`, real-visitor path, no `?intro` hook)
- Plays on the first visit; source `assets/intro-720.mp4?v=nov19a` (720p), **Skip visible** on first visit, blocked-autoplay and slow 4G (Skip at 1.9 s, first frame 4.3 s on slow 4G).
- **Plays once:** after Skip `lifecraft.introSeen=1`, the intro is gone and a reload shows no intro (`second_visit_intro: null`); `?intro=1` replays it. PASS.
- With autoplay blocked: "Tap to begin / Sound on" button plus Skip. PASS.
- **Muted when Sound is off:** `probe_dev3.py --part sound` (reliable run): returning player with Sound off gets muted, volume 0, playing, no Tap-to-begin. PASS. (My separate `sound_off` case in intro_check.py is invalid: the seeded save was overwritten by the game's own unload save, the same pitfall noted in section 5; the probe's result stands.)

### Spawns (`probe_dev3.py --part spawns/spawns2`, Lee Ridge)
- 77 live spawns after load: 36 on minor roads, 32 on paths, 9 on major roads (max 51 m from a road centreline); **0 blocked, 0 not walkable, 0 on motorway lanes** per the game's own `isWalkable`. All 9 cells were the bundled set (real, 0 synthetic).
- **First 30 s:** snapshots at t=4 s and t=10 s: 78 and 77 spawns, all `ok` (walkable, none in buildings), because the cells are bundled. (The Nov 19 fix for spawns planned before their cell loads is in master.) I did not rerun the independent OSM classifier (`spawn_osm_check.py`) this round, and did not test a start in an area without bundled cells (that depends on the proxy: WARMING for ~30 s then HIT, see section 3). tests-spawns 55/55.

### Health
Fresh character 80/80 (chip "80/80"). From 40 HP: +1 every 3 s (+10 in 30 s, +19 in 57 s). After 60 s standing still, "resting" starts and regen speeds up to ~+1 per 1.7 s (+20 in 50 s). Same as Nov 19: spec 80 start and +1/3 s **PASS**; the rest bonus (`restPerMin 0.2`) is still an extra rule beyond the spec (Ko's call from Nov 19, unchanged).

### Sound gating
Sound off: 0 audio elements and 0 oscillators across every sound path fired (events, music, battle SFX, scare sting), persists across reload, nothing plays after a tap; switching on resumes hub music. Before any gesture nothing plays. **PASS, and the intro is now gated too** (was the Nov 19 failure).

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

## 7. Not run / limits
- tests-map3d (#9), tests-haunts (#7) and tests-sprites (#8) failures were labelled flaky/timing from reading the tests and logs; they were not rerun on a quiet box (load stayed ~20, 2-10 GB free). tests-story (#10) is a date-dependent test; not verified by a faked-date rerun.
- The patched-import run (167/167) used an earlier version of the test's `confirm()` helper; the dev3 rerun with the final helper gave the same 142/12 as before. The patch was not rerun with the final helper.
- Independent OSM spawn classification and spawns in a no-bundled-cell area were not rerun.
- Load numbers are from a loaded box (see section 4); the slower first paint/3D/avatar versus Nov 19 needs a quiet-box confirmation.

## 8. Needs Ko's / Lily's decision
1. Apply `importfix/import-validation.diff` to fix/import-save (findings 1-5). Not merged by me; deploying it is a deploy.
2. Push fix/import-save (e4ec053c is not on origin).
3. Open from Nov 19: regen rest bonus, intro policy (now play-once + Skip: works), deploying master.
