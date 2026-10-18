# Map notes (handover for Map Bot)

## Pieces
- **_worker.js** (Cloudflare Pages advanced mode): `/api/osm?bbox=` for z15 cells, plus `/api/interpreter`. It queries Overpass mirrors hedged 2.5 s apart (Promise.any) and passes the raw text through (no JSON.parse, to stay under the CPU limit). It uses the Cache API. Stale entries are served right away while ctx.waitUntil refreshes them. A cold miss that takes longer than 25 s returns `200 {f:[],degraded:true,warming:true,retry:20}` with `Retry-After: 20`, and the job keeps filling the cache in the background (90 s budget). The worker never returns 502. Tests: `tests-worker.mjs` (`WEB=./web node test_worker.mjs` from /workspace/lifecraft).
- **app.js map code** (realm*): the cell fetch order is proxy, then bundled `assets/osm/15_x_y.json` (index.json, 56 cells around Mill Woods, about 7.9 MB), then direct mirrors (skipped while the worker reports warming). When a cell fails, it gets a deterministic **placeholder village** (`LifeCraftMap.syntheticCell`, features carry `syn:1`). The placeholder appears in 3D only; the flat SVG and isWalkable ignore it. The cell is retried with backoff of 20/40/80/160 s. Cells are cached in localStorage under `lifecraft.realm2.`. Every load fires the `lifecraft:mapdata` window event.
- **Camera**: the CSS 3D chase camera turns on at zoom 18 and above (PITCH3D 64, life-size zoom `zp()`). realm3d's GL camera reproduces the CSS camera exactly (PERSP 600 px, setViewOffset principal point), so DOM sprites and labels line up with the GL scene. `#world` classes: `gl-on`/`gl-full` (WebGL visible), `gl-figs` (DOM sprite art hidden, GL standees drawn), `deep` (tiles/SVG skipped above zp 20.5).
- **realm3d.js** (three.js 0.170, `vendor/`, dynamically imported):
  - Builds the 210 m radius around the player from realm features: extruded houses with roofs and lit windows, roads, sidewalks, fences, dead trees.
  - Geometry is batched per material per quadrant, so frustum culling works on the quadrants.
  - Houses past 110 m get a cheap LOD (flat roof, no windows).
  - DPR is capped at 1.25 on phones and 1.5 otherwise, and adaptive resolution steps between 0.6 and the cap.
  - A **cutaway** clipping plane removes walls, roofs and trees between the camera and the player. The house the player is standing inside is skipped.
  - Figures (NPCs, hordes, caches, gates) are drawn as **depth-tested cylindrical standees** with shadow decals. Up to 7 ambient **wanderers** walk the sidewalks within 70 m.
  - `gl3d.stats` reports houses, draws, calls, tris, dpr, figures and wanderers.
- **mapwalk.js** (`window.LifeCraftMap`):
  - Queries: `isWalkable`, `randomWalkablePoint(center,minM,maxM)` (returns {lat,lng} or null), `nearestRoad`/`nearestPath`, `edgePoints(lat,lng,radiusM)` (walkable sidewalk, path and park-edge points), `believableSpot` (where NPCs get snapped).
  - Data state: `dataReady` (getter; true once a real, non-placeholder cell is loaded), `syntheticCell`.
  - Place lore: `lingerCheck` runs every 30 s. After 5 min within 40 m of one spot it calls `LifeCraftStory.placeVisit({lat,lng,tags})` once.
- Tests: `tests-e2e-map.py` (canonical copy at /workspace/lifecraft/e2e_map.py; `LC_URL` overrides the URL).

## Open issues
- DOM labels and tap targets still sit above the GL scene, so names can show through houses. Only the art is occluded.
- The cutaway plane can slice nearby houses in odd-looking ways. The camera is never moved, because moving it would break DOM alignment.
- Facing a big building at close range (e.g. Knottwood school) fills the screen with wall. There is no camera pull-in.
- The placeholder village is fake. It is shown only until real data arrives.
- 8 of the 64 cells in the planned 8x8 bundle failed to fetch (Overpass 504s), so the bundle has 56. Re-run `tools/fetch_cells.mjs` and `WEB=web node tools/build_osm_fallback.mjs`.
- Perf has only been checked in headless Chromium (software GL). It has not been profiled on a real phone with CPU throttling.
- Heading uses a 6 m / half-accuracy threshold on GPS moves. It has not been tested with real GPS noise.

## Map Bot, 2026-10-18: data readiness (geo harness fixes)
- `LifeCraftMap.dataReady` is now true only when **every z15 cell overlapping a 650 m box around the player** (`LifeCraftMap.SPAWN_R`) has resolved: real data, or a placeholder whose fetch already failed (retried with backoff). `LifeCraftMap.coverage(lat?, lng?, r?)` returns `{need, real, synthetic, loading, cells, ready}`. `LifeCraftMap.anyData()` keeps the old "any real cell" meaning.
- `randomWalkablePoint` returns `null` while there's no real data. Callers should retry on `lifecraft:mapdata`. `isWalkable` with no data is unchanged (true), since tests depend on it.
- A 404 or non-JSON response from `/api/osm` no longer disables the proxy for the whole session: `realm.noProxyUntil` backs off 30 s, 60 s, ... up to 10 min, and any OK response clears it.
- Cells are fetched every 250 ms while the spawn radius isn't covered yet (1.6 s after that), and the streets are painted as soon as each cell lands.
- The `deep` themed-ground fallback (no streets) is only used when WebGL can't take over.
