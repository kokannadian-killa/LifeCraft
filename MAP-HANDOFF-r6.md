# Map Bot handoff: round 6 (2026-10-19)

Branch `mapbot` (web-mapbot), pushed to origin/mapbot only. HEAD: see git log (handoff commit on top of cd64faa1).

## Done
- **Draw calls** (85febe90, 7b1ac59f):
  - Contact shadows collect into one InstancedMesh (scene.onBeforeRender).
  - Flat ground kinds are merged across quadrants.
  - Building variants share meshes via a multi-atlas pick chain (2 per mesh only when maxTextures ≥ 32; knob `__lcFacedPer`).
  - Tree variants are batched with in-shader sway (`__lcTreePer`).
  - e2e mobile went from 66 to 36 calls (draws 19). Desktop was 88 (profiler 100), and the profiler showed 66 at 1 variant/mesh. Desktop e2e has not been re-measured since 2/mesh because the box was overloaded.
- **Rural QEII midpoint** (001511c6): near() tests segments, and motorway lanes no longer count against sparse().
  - tests-rural 12/12.
  - assets/osm was not rebuilt for `f.mw`; that's optional.
- **Avatar clips** (41cd4ae8):
  - The stage hero uses class art and plays "attack" when stageBattle opens.
  - "victory" plays on lifecraft:hauntclaimed, chestopened and cacheopened; walking cancels it.
  - `__lcMapSprites.cheer(clip)` triggers a clip. No battle logic was added.
- **Merges:**
  - artbot2 c9ebb3a (25960661).
  - ArtBot v42 52a3d506 (b1fc767d), then v43 ba461367 (cd64faa1, clean, includes v42).
  - validate.py: 22 Artbot2 entries, 0 errors, 0 warnings.
- **Side band:** sprites25d uses front/34/side/34/back when a sprite's views include `side` (side and 34 mirrored facing left). Otherwise it uses front/34/back. Leviathan has no side view (v43 rejected it), so it falls back to 3/4.
- **buildings_v2** (269209cb): mapping is deterministic per OSM id and guarded by has(kind). Instanced, so it adds no extra draw calls per kind group.
  - mills → rotted_mill
  - pubs: abandoned or 30% → burned_tavern
  - towers: abandoned or 35% → sagging_watchtower
  - church/chapel: ruined or 25% → collapsed_chapel
  - abandoned houses 50–400 m² at 40%, plus 2.5% flavour → plague_house

## Tests (2026-10-19 04:40–04:57 MDT, box load 14–155 from the art bots, about 0.7 GB RAM free, no swap)
- PASS: rural 12/12, haunts 22/22. map3d chest/cache events passed before the renderer crashed.
- CRASH ("Target crashed", the Chrome renderer was OOM-killed): sprites, buildings25d. The old commit 412c187d (/tmp/wtold) crashes the same way, so this is the environment, not a regression. Rerun on an idle box.
- spawns: needs `python3 -m http.server 8765` running. Not rerun.
- e2e-map: earlier run, mobile batched PASS (36 calls). Full run pending.
- visual.py: baselines predate the class art (Wanderer) and the fake clock loads no art under load. Run `--update` on an idle box. My own A/B: old-vs-old SSIM 0.97, old-vs-new 0.925 (diffs are HUD, snow, avatar frame and tree sway only).
- **Perf gate vs 2dad590: SKIPPED.** Box load was well above 3 the whole round. The last idle pair (v41): buffers +13%, long tasks −6%.
- Shots round6-city/rural/victory: not captured (renderer crash or timeout under load). Use /tmp/shot6.py `<spot> <out> [v]` when idle.

## Next
- On an idle box: run all suites, e2e-map, visual `--update`, the perf gate and the round6 shots.
- Optional: rebuild assets/osm so motorway lanes carry `mw`.
