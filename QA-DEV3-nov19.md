# QA pass: dev3.lifecraft.world, 19 Nov 2026 (Lilys Taskbot)

- Branch `taskbot/qa-nov19` (fresh blob:none clone of origin/master `bbb3be0e` at /workspace/lifecraft/taskbot). Nothing pushed to master, nothing deployed, nothing deleted.
- **dev3 serves build `46ed3293` (19 Oct), 92 commits behind master.** Checked: app.js, battle.js, engine.js, styles.css on dev3 are byte-identical to `46ed3293`, not master. So every result below is for the old build unless marked "local master".
- Setup: Playwright Chromium headless shell 1248 (installed today; `/workspace/lifecraft/.venv` no longer exists, user-site playwright 1.64 used), SwiftShader WebGL. Probes use Playwright `Pixel 7` (412x839, DPR 2.625, touch) with GPS at Lee Ridge Road, Mill Woods (53.46739, -113.44159). Shared box (load 4-9); absolute ms are noisy.
- Fixtures: `web/fixtures` was gone; restored into this clone's (gitignored) `fixtures/` from origin `backup/2026-10-29/fixtures-files`.
- Raw data: `tools/qa-dev3/nov19/*.json`, screenshots `qa-shots/dev3-nov19/`, guard logs `tools/diag/e2e_guard-nov19-*.jsonl`.

## Summary (ranked)

| Sev | Issue | Where | Status |
|---|---|---|---|
| **High** | OSM proxy `/api/osm` on dev3 never fills its cache: uncached cells answer `{"warming":true}` after **25 s**, every time (Lee Ridge home cell 15/6058/10603 and London 15/16372/10895 each tried 2-4x over ~30 min, always WARMING). Old client fetches cells one at a time and waits for the proxy before its bundled copy, so the 9 spawn-radius cells at Lee Ridge take **107-139 s** to load. Outside the bundled Mill Woods set (e.g. London) there are no houses/streets at all for minutes and the 3D view shows prairie wheat instead. | `_worker.js` upstream (Cloudflare -> Overpass), dev3 client | open: needs Cloudflare logs; client side already better on master (bundled first, 3 in flight) |
| **High** | Load time: full map data 107-139 s (above); ~1,470 requests / 16.5 MB to settle on a cold phone load; ~1,040 of them tiny sprite files | dev3 | see Load time |
| **High (UX/load)** | The 16.2 MB, 44.7 s intro film plays on **every** visit and has no Skip outside dev | intro.js (same on master) | open, needs Ko's call |
| Medium | Intro film ignores the Sound option: with "Sound and music" off it still shows "Tap to begin · Sound on" and plays unmuted | intro.js | **fixed on branch** |
| Medium | Spawns placed before their OSM cell loads can sit inside houses: 6 of 79 live spawns were inside OSM buildings at t=18 s; revalidation moved them by t=33 s | app.js planCell | **fixed on branch** |
| Low | HP regen is faster than "+1 every 3 s" after standing still 60 s (rest bonus +20% max HP/min stacks): ~+1 per 1.9 s | battle.js `restRegenPerMin` | needs Ko's call |
| Low | Dark rectangle drawn over the Sanctum sheet while the 3D view is on behind it (same as QA b9833716 #12) | 3D / sheet layering | needs device check (`qa-shots/dev3-nov19/spawns-3d.jpg`) |
| Info | dev3 code files cached only 4 h (`max-age=14400`); master `_headers` makes them immutable | deploy | fixed on master, not deployed |
| Info | battle.js keeps a second mute (`lifecraft.sfx.mute`) with no UI; harmless (state.sound is still checked) | battle.js | none |

## 1. E2E suites against dev3

Run with master's tests (`bbb3be0e`) through `tools/diag/e2e_guard.py --url https://dev3.lifecraft.world/` one at a time (new `--url` option on this branch: no local server, sets LC_URL/BASE_URL/BASE). tests-e2e.py, tests-e2e-modals.py and tests-e2e-classes-dev.py had `http://localhost:8765/` hard-coded; they now honor `LC_URL` (default unchanged).

| Suite | dev3 result | Notes |
|---|---|---|
| tests-battle.py | **244/244 PASS** | |
| tests-e2e.py | **33/33 PASS** | |
| tests-e2e-map.py | run 1: 47 pass, 2 fail, then the script crashed; run 2: **118/122** | see below |
| tests-e2e-modals.py | **55/55 PASS** | |
| tests-spawns.py | **53/53 PASS** | |
| tests-audio.py | **15/15 PASS** | |
| tests-hauntloot.py | **31/31 PASS** | |
| tests-story.py | **44/44 PASS** | |
| tests-e2e-classes-dev.py | **28/28 PASS** | |
| tests-features.py | 0 pass, 2 fail, crash | **version skew, not a bug**: gearui.js / questguide.js / features.css are master-only (48/48 PASS on local master) |
| harness suites (buildings25d, haunts, sprites, map3d, rural) | not run on dev3 | they serve the folder themselves with fixtures by design |

tests-e2e-map.py failures, all **real on dev3** (the proxy issue above), none flaky:
- Run 1: `realm leeridge: houses and streets drawn from OSM` -> `{'b':0,'r':0,...}` after the test's 9 s wait, and `realm leeridge: cached by cell`. The next step then threw `TypeError: Cannot read properties of undefined (reading 'c')` because no building existed. **Test robustness fix on branch:** that registration check now reports "no building drawn yet" instead of aborting the remaining ~70 checks.
- Run 2 (Lee Ridge cells had meanwhile come from the bundled set): `realm london: houses and streets drawn from OSM` (0 drawn), `geo-anchored`, `street names readable`, `houses stand up in 3D` (`houses: 2, prairie: 593, rural wheat: 696` = rural filler in central London). Cause: proxy WARMING (25 s per cell, verified with curl), no bundled London cells, and the old client skips direct Overpass mirrors while the proxy says "warming".

## 2. Load time (dev3, Pixel 7, returning player)

`tools/qa-dev3/nov19/load_dev3.py`. "Throttled" = 4x CPU + DevTools Fast 4G (9 Mbit/s, 165 ms RTT), like Map Bot's LOAD-PROFILE phone profile. Cold = HTTP cache cleared; warm = new page, same cache. Times in seconds after navigation.

| Milestone | box cold | box warm | phone-throttled cold | phone-throttled warm |
|---|---|---|---|---|
| TTFB (ms) | 42 | 14 | 28 | 12 |
| First contentful paint | 0.37 | 0.82 | 0.98 | 1.17 |
| Largest contentful paint | 0.61 | 0.90 | 8.4 | 1.5 |
| App shell / flat map | 0.26 | 0.22 | 0.92 | 0.96 |
| First 3D frame | 8.2 | 2.0 | 6.4 | 5.5 |
| Textured 3D avatar | 4.3 | 7.3 | 14.7 | 10.8 |
| First spawns | 8.2 | 7.3 | 11.8 | 10.8 |
| **All spawn-radius OSM cells (dataReady)** | **139** | **136** | **119** | **107** |
| `load` event | 0.46 | 0.52 | 14.7 | 1.3 |
| Requests / MB (to settle) | 1474 / 16.6 | 1488 / 0.01 (1462 from cache) | 1468 / 16.5 | 1477 / 0.01 |
| Long tasks total / max (ms) | 105,674 / 2,348 | 105,682 / 12,705 | 96,899 / 4,017 | 87,531 / 3,059 |

Bytes by area (cold): terrain/extra 1.51 MB (5 files), art3d textures 1.46 MB, sprites/props **443 requests** 1.13 MB, sprites/hordes 1.0 MB, sprites/buildings **600 requests** 0.9 MB, OSM raster tiles 0.74 MB, art3d models 0.72 MB, player sprites 0.7 MB. By type: 996 images = 14.2 MB, 444 fetch = 1.8 MB, 26 scripts = 0.49 MB.
Biggest files: `terrain/extra/phone/hedge_dead_normal.webp` 724 KB, `bark_dead_normal.webp` 718 KB, `assets/tatter.png` 444 KB, `sprites/player/sorcerer/views/back/sprite.png` 420 KB (PNG), `overlays/lucifer/phone/decal_ember_cracks.webp` 238 KB, `npc-warden/friend/jon/moss.png` ~205-225 KB each, `land-cracks.jpg` 209 KB.
Blocking: Google Fonts CSS + 3 stylesheets in `<head>`; 8 classic sync scripts at the end of `<body>` (intro, engine, sound, battle, app, story, mapwalk, hauntloot). No 4xx, no console errors. Text is brotli-compressed everywhere.
Not in the table: the intro film (16.2 MB, 44.7 s) that real visitors get on every visit before any of this is usable (the measurement used `?intro=0`).

**Local master for comparison** (`tools/perf/loadprofile.py . --profiles phone --warm`, same 4x CPU + Fast 4G; served locally like Pages with `/api/osm` answered from fixtures as a warm edge hit, so the proxy problem is left out; results `tools/perf/results/load-nov19-master-20261119-204038/`):

| | dev3 46ed3293, throttled cold | master bbb3be0e, local phone cold | master, local phone warm |
|---|---|---|---|
| FCP | 0.98 s | 1.35 s | 2.48 s |
| first 3D frame | 6.4 s | 6.3 s | 5.8 s |
| textured avatar / playable | 14.7 s | 14.0 s | 13.8 s |
| dataReady (all spawn-radius cells) | **119 s** | **8.8 s** | 11.6 s |
| requests / KB on wire | **1468 / 16,900** | **225 / 6,930** | 652 / 58 |
| long tasks total / max (ms) | 96,899 / 4,017 | 12,547 / 1,879 | 23,614 / 3,650 |

So master already gives ~6.5x fewer requests and ~2.4x fewer bytes. Map data goes from minutes to ~9 s *if* the proxy or bundled cells answer quickly. Time to a playable avatar is ~14 s on both builds under throttling; that is the next target (main-thread long tasks, texture uploads).

### Recommendations, ranked (estimated savings)

1. **Fix the OSM proxy and stop waiting on it** (saves ~100 s to full map, and London-type areas go from "no map" to a map). Master already loads bundled cells first and 3 cells at a time; deploy that (Ko's yes). Then: find out why the worker's Overpass job never completes from Cloudflare (Workers logs); keep cells in KV/R2 rather than the per-colo Cache API; drop RESPOND from 25 s to ~3 s, and let the client go straight to Overpass while the proxy is warming (from the box, overpass-api.de answered a 2x2 km query in ~10 s). Pre-bake cells for all of Edmonton as static files like the Mill Woods set.
2. **Intro film once, not every visit** (saves ~45 s per returning visit and 16 MB on a cold first load). Play it on the first visit only (or once a day), with Skip after the first view; re-encode to 720p ~1 Mbit/s (~5-6 MB); load it only after the app shell. Ko's call.
3. **Deploy master** (r8/r8b load work): sprite priority queue, deferred art3d/terrain, WebP, immutable caching. LOAD-PROFILE r8 measured 2.7x faster to a playable avatar on the throttled phone (42.7 s to 15.6 s locally).
4. **Atlas the small sprites** (saves ~1,000 requests; on a real phone, per-request and decode overhead is seconds). props (443) and buildings (600) views as a few atlases per kind (`nn-perf` phone atlases are a start).
5. **Phone texture diet** (saves ~1.5 MB cold): terrain normals at 512² on phone (the two 720 KB normals), WebP/AVIF for tatter.png, the sorcerer back sheet and the NPC PNGs (~25% of the size).
6. **Main-thread work per map-data event** (long tasks 87-106 s per session here, partly SwiftShader and a busy box): master coalesces revalidateHordes/syncSpawns; streets rebuild per cell is still open (Map Bot).
7. **Music** 3.4-3.8 MB MP3 per track (hub track loads on the first tap): 96 kbps AAC/Opus is ~1 MB (saves ~2.5 MB per track).
8. Small: self-host the two font families or `preload` them; `defer` the 8 scripts; a service worker for warm loads after assets are content-hashed.

## 3. Spawns on streets and open ground: PASS once map data is in, transient FAIL while it loads (fixed on branch)

Spawn code: `app.js` `SPAWN` / `planCell` (250 m cells, 3 h window, 1-2 hordes + 1-2 chests + 22% loot cache per cell) and `mapwalk.js` `randomWalkablePoint` (rejection sampling with `isWalkable` = not inside a building or water polygon, never on motorway lanes, 72% snapped onto the nearest road or path). Points are only re-checked when map data changes (`revalidateSpawns`).

Evidence on dev3 (`probe-spawns*.json`, independent check `spawn_osm_check.py` against raw Overpass data fetched today for ±1.1 km around Lee Ridge):
- **Live spawns after the map loaded: 82/82 OK**: 32 on streets (≤6 m from a road centreline), 31 on paths, 15 open ground near a road, 4 park/green. 0 in buildings, 0 in water, 0 on motorway lanes; the game's own `isWalkable` agreed for all 82.
- **996 planned points** (25 cells x 12 windows = the next 36 h): 458 street, 360 path, 116 open near road, 34 park, 12 parking, 11 open ground, **5 inside buildings**. All 5 were in cells still loading at the time.
- **Timeline** (`spawn-timeline-osm.json`): at t=18 s, 79 spawns were placed while only 1 of 9 cells had loaded; **6 sat inside OSM building footprints** (5 in cells not yet requested, 1 loading). By t=33 s revalidation had moved all of them; t=33-113 s: 0 bad.
- **Fix on branch (app.js, not a Map Bot file):** `spawnCellReady(p)`: a sampled point is only used when its own z15 OSM cell has data (real or the failed-fetch placeholder). Otherwise `planCell` returns null and retries with the same seed, so the final spawns are identical. After `SPAWN.cellWaitMs` (60 s from boot) it places anyway, so remote areas still get spawns. Exposed as `LifeCraftSpawns.cellReady`; tests-spawns.py has a new check and sets `cellWaitMs=0` because it stubs OSM empty and teleports.
- Map Bot's motorway-lane guard (`taskbot/spawn-fix`) is still unmerged; 0 lane hits at Lee Ridge.

## 4. Health: PASS (80 start, +1 per 3 s), one spec question

Code: `battle.js` `youHpBase 60.7 + 13.8/level + 5.5/skill` (a new character counts as level 1 with 1 skill = 80); `regenEveryMs 3000, regenAmount 1` outside battle; no regen in battle; rest bonus `restRegenPerMin 0.2` after `restAfterMs 60 s` of no movement. dev3 has the same values as master.
In-browser on dev3 (`probe-health.json`, new Sorcerer, HP set to 40, standing still):
- Fresh character: `playerHp 80 / playerMaxHp 80`, chip "♥ 80/80" (`health-fresh.jpg`).
- +1 at 3 s, 6 s, 9 s...; **+10 in 30 s, +19 in 57 s**: exactly +1 every 3 s.
- At 61.5 s "resting" starts and regen speeds up: 60 -> 67 HP in 13 s (~+1 per 1.9 s) until the cap at 80/80. **Not in Ko's spec.** Keep the rest bonus or make regen a flat +1 per 3 s? Ko's call.

## 5. Sound-option gating: game audio PASS, intro film FAIL (fixed on branch)

Spec found: Ko's audio handoff (`/home/box/Downloads/lifecraft-audio/AUDIO-ASSETS.md`, and his message to Lily): "All playback respects `soundEnabled` (the in-game sound option). **Never force audio.**" Plus the event map (quest/cache complete, XP/gold, strikes, horde answer, raven, pane-face, Sanctum/Guild music). MASTER-CHECKLIST: "Options: sound". The Unity checklist adds "No chime plays if sound is off, including the first session."
Implementation: `sound.js` gate `LifeCraftSound.setGate(() => !!state.sound)`, unlocked only on the first pointer/key/touch, silent during the intro; app.js synth `tone()`/`chime()` check `state.sound`; battle.js `SFX.play` checks `state.sound`. Options -> "Sound and music" checkbox, saved in `lifecraft.v1.sanctum`; the default is on.
In-browser on dev3 (`probe-sound.json`, `Audio` and `AudioContext.createOscillator` instrumented):
- Before any gesture: 0 plays (music wanted "hub", but locked). After one tap: `sanctum-hub-2.mp3`, looping. PASS
- Options toggle off (real checkbox): `state.sound=false`, saved; music stopped (`track: null`). PASS
- With it off, firing every SFX event, `music('hub')`, `music('combat')`, battle `SFX.play(attack/victory/crit)`, `chime()`, `fanfare()`, `tone()` and `stalker-sting` with Scares 3: **0 audio plays, 0 oscillators**. PASS
- Reload with it off, then tap: still 0 plays. Persisted. PASS
- Toggle back on: hub music resumes. PASS
- **Intro film with Sound off: FAIL.** The returning player with `state.sound=false` gets "TAP TO BEGIN / SOUND ON"; after the tap the video plays `muted:false, volume 1` (`sound-intro-sound-off.jpg`). Fix on branch (`intro.js`): if the saved sound option is off, the film plays muted (muted autoplay needs no tap) and the label says "Sound off". tests-audio.py has a new check (16/16 local).

## Changes on this branch

- `tools/diag/e2e_guard.py`: `--url <host>` to test a deployed host.
- `tests-e2e.py`, `tests-e2e-modals.py`, `tests-e2e-classes-dev.py`: honor `LC_URL`.
- `tests-e2e-map.py`: realm registration check no longer aborts the suite when no building is drawn.
- `app.js`: `spawnCellReady` / `SPAWN.cellWaitMs` / `LifeCraftSpawns.cellReady` (spawns wait for their OSM cell).
- `intro.js`: intro film muted when Sound and music is off.
- `tests-spawns.py`, `tests-audio.py`: new checks.
- **No Map Bot files touched** (mapsprites.js, haunts.js, sprites25d.js, buildings25d.js unchanged).
- Tools: `tools/qa-dev3/nov19/` (load_dev3.py, probe_dev3.py, spawn_osm_check.py, spawn_shots.py) and their JSON output.

## Regression runs of this branch (local, through e2e_guard)

- tests-spawns.py **55/55** (with the new cell-wait check), tests-audio.py **16/16** (with the new intro check), tests-battle.py **244/244**, tests-e2e.py **33/33**, tests-e2e-modals.py **55/55**, tests-features.py **48/48**, tests-rural.py **12/12** (planCell spawn counts unchanged).
- tests-e2e-map.py: **108 passed, 0 failed**, then a `Page.screenshot` 30 s timeout. MemAvailable was down to 1.7 GB because another bot's e2e-map run (`r10b`) was going at the same time. Box pressure, not a failure; rerun on a quiet box.
- tests-haunts.py: 2 passed, then aborted at 0.9 GB free (same contention). Not caused by this branch: haunts.js is untouched, and app.js changed only in spawn placement. Rerun when quiet.
- The first local tests-spawns run (3/8) was before its `cellWaitMs=0` setup line was added. The test teleports to Tokyo/London with OSM stubbed, so cells there never "load".
