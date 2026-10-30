# LifeCraft tasks (each bot edits only its own rows)

| Owner | Task | Files | Branch | Status |
|---|---|---|---|---|
| Map Bot | Map: occlusion, cutaway, wall camera, ArtBot assets, 3D chests/caches/ravens/stage (render+events), GPS walking, 2.5D SpriteBillboard, rural Alberta prairie fill, haunts | realm3d.js, mapwalk.js, _worker.js, assets/osm/, map sections of app.js, worldfx.js, art3d.js, sprites25d.js, rural3d.js, haunts.js, MAP-NOTES.md, tests-map3d/haunts/rural.py | mapbot (web-mapbot) | review: HEAD 7a69616 rebased on master d9de1b4; push to origin/mapbot needs force (non-ff vs old 14e8132), awaiting OK; street-draw delay not yet profiled |
| Lily | Random spawns for hordes, chests and caches | app.js (spawns) | master | in progress |
| Lily | Merges, deploys; rebuild deploy/ and lifecraft-site.zip from master; commit docs/MASTER-CHECKLIST.md | deploy/, lifecraft-site.zip, docs/ | master (ef2e690) | deploy waiting for Ko's go-ahead |
| tasbot | battle-2: spawns, 3D horde, 80 HP, map-2 hooks, 8-horde roster, full HP on defeat, traits, haptics, level-scaled gear, randomized gear drops (ilvl -10..+10), 6-tier rarity visuals, weekly boss, ArtBot battle_ui wiring (128px loot on phones) | battle.js, battle.css, tests-battle.py, GEAR-RANDOM-SPEC.md | battle-2 (web-battle) @ 6cd4cff | done; handed to Lily (battle 139/139 x3, e2e 33/33, modals 55/55, audio 15/15, classes-dev 28/28, map 107/107). Lily: apply GEAR-RANDOM-SPEC.md; update MASTER-CHECKLIST §6 (loot up to +10 levels, Ko decision) |
| ArtBot | All 32 horde enemies as 2.5D sprites (front/34/back, 6 clips incl. injured, reward FX, readability lift) + v9 ravens; next: chests, FX, haunts, avatar, NPCs, props | assets/sprites/{hordes,ravens}, assets/art2d/*, assets/3d-archive/ | artbot (web-art) | hordes ready for review |
| NewNew TaskBot | Geo test harness: fake GPS, walk replay, 6-spot map fixtures, smoke test | tools/geo-harness/, fixtures/world/, shots/ | none (new files only) | done, 6/6 green |

Rules: only Lily commits to master; one branch/worktree per bot; leave a note from HANDOFF-TEMPLATE.md when a task is done.
Decisions (Lily): missions are verified by sensors where possible, with manual completion as the fallback; MASTER-CHECKLIST.md is canonical; web audio is sound.js.
| NewNew TaskBot | Phone perf benchmark (Pixel 7 emulation, FPS/long tasks/heap/renderer.info), Sydney cell, fixture adapter | tools/perf/, tools/, fixtures/ | none (new files only) | in progress |
| New TaskBot | Concept art for ArtBot (15 images) | art-drop/concepts/ | newtaskbot/concepts (not created: /workspace/lifecraft root is not a git repo; new files only) | pass 3 done: all 15 rebuilt (arenas upscaled, props per-item, procedural seamless swamp); templates in art-drop/templates; see HANDOFF |
| New TaskBot | 3D model reference sheets for ArtBot (bone, ash, iron, moss + 4 demon hordes) | art-drop/modelsheets/ | none (not a git repo; new files only) | done (painted pass) + bone/KIT_PARTS.jpg from Ko kit; kit touch-up test rejected (originals kept); templates/modelsheet_kit.py + MODELSHEET_PROMPT_TEMPLATE.md; ~4.92 Pollen total (COSTLOG.md) |
