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

## Map Bot, 2026-10-18 (cont.): 3D layer APIs (render + events only)
Rewards are never granted here. Listen to the window CustomEvents instead:
- `lifecraft:chestopened` {id, kind, rarity, lat, lng, meters, revealed}. Cancelable: if you call preventDefault, the legacy `openFieldCache` fallback is skipped.
- `lifecraft:cacheopened` {id, ...}
- `lifecraft:toofar` {id, kind, meters, need}
- `lifecraft:ravenfed` {id, lat, lng, questId}, where questId is the active "crumb" raven quest if any
- `lifecraft:ravenscouted` {id, revealed:[cacheIds]}
- `lifecraft:hordetapped` {id}
- `lifecraft:stage` {type: start|hit|lunge|recoil|injured|victory|victory-done|death|end, ...}

Props: `LifeCraftMap.mapProps()` returns `{chests:[{id,lat,lng,rarity}], caches:[{id,lat,lng}], hordes:[{id,kind,lat,lng,count,level}], ravens:[{id,lat,lng}]}`. Replace it to feed your spawn lists. Ravens default to `ravensNear()`, which is seeded per z17 tile (deterministic) and placed on walkable ground.

Calls:
- `LifeCraftMap.openChest(id)`: range check (chest 25 m, cache 18 m, or 25 m once revealed).
- `feedRaven(id)` (30 m), `scoutRaven(id)` (60 m; reveals up to 3 caches within 250 m), `revealCaches(ids)`.
- `stageBattle({horde:{id,kind,lat,lng,count,level}, player})` returns the hooks `{hit({target,amount,crit}), lunge(), recoil(), injured(pct), victory(), death(), active}`. Use `LifeCraftMap.stage` for the same hooks, and `endStage()` to finish.
- The battle stage camera sits over the hero's shoulder. Its layout is picked so no house blocks the horde or the camera.

Loot caches are smaller, darker, half-sunk and tilted. They only show inside `cacheSpotRange` (30 m) unless a raven reveals them.

Occlusion: tap targets and DOM names hide when a house is between the camera and the item (`occludedAt`). The cutaway is per-house and shader-based. A near wall ahead tips the camera DOWN.

**Enemies are 2.5D billboards.** `sprites25d.js` is a generic SpriteBillboard loader for ArtBot's `frames.json` format: `{cell, cols, rows, atlas, pivot_px, clips{start,count,fps,loop}, maps{albedo,normal,emissive}, additive?, views{front,back,34}?}`, plus an optional `info.json` with `height_m`.
- Billboards are Lambert-lit, use tangent-space normal maps (OpenGL +Y), and rotate about world up to face the camera.
- The view is picked from the camera angle. `additive` gives VFX. The `injured` clip is used under 50% HP (blood tint if the atlas has none).
- Lookup order: `assets/art2d/sprites/manifest.json` entry, then `assets/art2d/sprites/<category>/<name>/`, then `assets/art2d/hordes2d/<horde>/<creature>/` (bone_file grunt/caster/skirmisher/elite from the artbot branch are included).
- Fallbacks: the 4 horde GLBs, then procedural shades. `LifeCraftMap.spriteDemo(true)` forces the procedural placeholder atlas (`assets/art3d/sprites/_demo/`, same schema).
- Haunts look up `spriteFor("haunts", <type>)` first. The per-creature GLB loader and its assets were removed.

Rural and remote areas: `randomWalkablePoint` widens its ring x2 and x4, then snaps to the nearest road within 5 km. If every cell fetch fails, coverage still settles on placeholder ground so spawns don't stall.

Mirrors: overpass-api.de, private.coffee, kumi, osm.jp. maps.mail.ru was dropped. No public Canadian Overpass instance is known, so a self-hosted/CA instance should be added when available.

Bundled offline cells (`assets/osm/`) are Lee Ridge / Mill Woods only.


## Haunts (`haunts.js`, hooked into realm3d.js)
These are random, weighted, cooldown-limited spooky events on the 3D map, in both city and rural areas. The map only renders them and fires events; **app.js grants all loot.**

| type | big | needs | lootable | what happens |
|---|---|---|---|---|
| face | yes | a house within 45 m | no | A pale face presses to the window of the nearest wall facing you, then withdraws (3D upgrade of the 2D flash) |
| sprint | yes | | no | A shadow figure sprints across the road ahead and vanishes |
| ravens | no | | 25% | A flock bursts from the verge or a dead tree and scatters |
| hands | yes | | no | Five hands claw out of the ground around you and sink back |
| eyes | yes | | no | The torchlight fades out (one slow fade), red eyes open in the fog, then the light returns |
| rider | yes | a gravel road within 90 m | 35% | A headless rider / ghost wagon crosses the range road |
| elevator | yes | a grain elevator nearby | no | The elevator screams; its windows bleed red light (single swell) |
| whisper | no | | no | Italic text whispers at the screen edge, plus `LifeCraftSound.play("whisper")` |
| lantern | no | | yes | A cursed lantern drifts away at walking pace. Chase it to within 6 m, or tap within 25 m |
| mimic | yes | | yes | A chest waits ahead and snaps at 5 m (scare). It can be looted after the snap |
| pumpjack | no | a pumpjack nearby | 20% | A dead pumpjack lurches and groans |
| wisp | no | a loot cache within 260 m | yes | A will-o'-wisp trail leads to the cache and reveals it (`detail.cacheId`) |

Events:
- `lifecraft:haunt` {id, type, big, lootable, pos:{lat,lng}, level, forced, cacheId?}. The mimic fires it again with `phase:"snap"`.
- `lifecraft:hauntclaimed` {id, type, pos, how:"tap"|"chase", cacheId?}, fired once per haunt.
- `lifecraft:toofar` {id, kind:"haunt", meters, need}

API:
- `LifeCraftMap.setScareLevel(0..3)`: 0 is off (accessibility). Default is 2, stored in localStorage `lc.scareLevel`, and it works before the 3D view loads.
- `scareLevel()`, `debugHaunt(type)` (dev/tests: triggers now; ignores the random roll and cooldowns but still honours level 0 and the battle/modal blocks), `claimHaunt(id)`, `hauntState()`, `hauntTypes()`.

Rules (`HCFG` in haunts.js):
- About 1 event per 70 s at level 2, scaled ×0.45 / ×1 / ×1.6 by scare level and up to ×2 by player level.
- At most one BIG scare per 3 min, 25 s between any two events, 2 min per type.
- Nothing happens while a battle is staged, a modal or sheet is open, or the page is hidden.
- Scares use a camera shake, a quick zoom, a red vignette that fades once, and one `navigator.vibrate` pulse (30–60 ms, level ≥ 2).
- No strobe: every light or opacity change is a single slow fade. `body.reduce` hides the vignette.
- Cheap on phones: procedural meshes are created per event and removed after. The scheduler ticks once a second off a 1 fps heartbeat; events run on the ambient ~30 fps loop.

## Rural Alberta (rural3d.js)
- **Query/parse** (app.js + _worker.js): adds landuse farmland/farmyard/orchard, natural grassland/heath, and man_made silo/petroleum_well/storage_tank/water_tower.
  - Fields (`g/field`), farmyards (`g/yard`) and scrub are walkable. Water and wetlands are not, and silos (`t:"s"`) count as buildings.
  - Highways that are tracks, unpaved, or `unclassified` with no surface tag are tagged `gravel`.
- **3D, all instanced:**
  - Dead-wheat blades within 70 m, broken fence posts and rails along field edges (ArtBot fence_segment where loaded), shelterbelts along big fields, and lone dead trees.
  - Gravel range roads (no lanterns), pumpjack ruins, grain bins (some collapsed), and grain elevators as gothic towers with red windows.
- **Prairie fill:** where OSM is sparse (fewer than 14 buildings/roads within 450 m), the Alberta Township System grid is synthesised, 3D only (`syn:1`, so walkability, spawns and the 2D map are unaffected).
  - Gravel range roads every mile and township roads every 2 miles; quarter-section dead fields.
  - Farmsteads (ruined farmhouse, barn, bins, shelterbelt), pumpjacks, lone trees, and the odd elevator. Deterministic per grid cell.
- **Spawn parity:** `randomWalkablePoint` widens ×2/×4, then snaps to the nearest road. `tests-rural.py` checks LifeCraftSpawns totals at rural spots are within 30% of Lee Ridge, using `fixtures/mapbot/` (rural-aware query, `tools/mapbot/fetch_rural.mjs`).

## ArtBot sprites on the map (sprites25d.js, mapsprites.js, ambient3d.js)
- Runtime index: `assets/sprites/manifest.json` (artbot branch; binaries are NOT in mapbot, Lily merges artbot alongside).
  Local dev: `assets/sprites` is an untracked symlink to `../web-art/assets/sprites` (excluded via info/exclude).
- Loader: `spriteFor(category, name)` (e.g. `("hordes","bone_file/grunt")`, `("chests","mimic")`, `("player","avatar")`),
  `peek()` for render loops. Views `front/34/back` from `views/<v>/frames.json` (34 mirrored for the other side);
  legacy `directions.json` (5 dirs + mirror) still supported. cols/rows always read from frames.json.
- Phones / low-end (deviceMemory<=4, small screen, coarse pointer + <=6 cores): `views/<v>/phone/` 128 px atlases.
  Override: `?sprites=phone|hi` or `localStorage lc.sprites`.
- Memory: textures cached per URL; billboards clone (shared GPU upload). Defs ref-counted; `release()` on offscreen;
  sweep every 10 s disposes defs unused for 30 s (haunt atlases are kept, they are small and scares are short).
  Hordes load lazily per horde type when one is within 110 m.
- Wiring: hordes (8 hordes x 4 roles, kind->horde map in worldfx HORDE_ART), battle stage (avatar hero with
  attack/hurt/victory, creature hit/death, fx hit_spark/blood_splat/ember/loot_sparkle), chests (closed -> anticipation
  shake -> opening -> loot_burst -> open + light burst), loot cache (hidden -> found -> found_loop, sealing on open),
  ravens (perch_idle/peck/take_off/fly/glide/land, bob + preen), haunts (HAUNT_ART in haunts.js; mimic = chests/mimic,
  ravens = raven_flock, whisper_vignette = CSS overlay), avatar (view facing from the walking direction, walk/run/idle;
  DOM hero art + DOM torch glow hidden while the 3D avatar draws), NPCs (moss, warden, blacksmith by art src; other
  wanderers keep painted standees), rural props (elevator/pumpjack/bins replace the nearest instances; barns replace the
  box; hay, fence, shelterbelt sampled from the scatter), gravel road decals (instanced along gravel roads <80 m).
  Every sprite has a procedural / 3D fallback while it loads or if missing.
- Grounding: pivot = feet, soft contact shadow per sprite, heights from manifest `height_m`.
- Ambient (ambient3d.js): torch flicker, embers/ash/leaves; Oct-Mar (device date; `lc.season` override) first snow +
  dusting; red ground-fog wisps; firelit puddles under lanterns; crows on lamp tops. Sound hooks use
  `LifeCraftSound.play` only for names in `LifeCraftSound.events` (footstep/creak start working once added).
- Rarity glows: common grey, rare blue, epic red-gold, legendary gold. Loot cache invisible beyond 25 m, rune pulse inside.
- Tests: tests-sprites.py (every manifest entry loads, phone atlases, each map feature uses its art, sweep disposal,
  city + rural screenshots).

## Perf / data robustness (2026-10-18, 2dad590)
- realm3d keeps its own metre anchor (`R.anchor`), re-anchored only 3 km out. app.js's origin (HERE) moves with every GPS fix, and keying the scene on it rebuilt everything once a second while walking.
- Rebuild teardown calls `InstancedMesh.dispose()` (instance buffers leaked about 65 per rebuild). `R.rebuilds` counts the reason for each rebuild.
- `window.__lcGLStats()` is a read-only debug hook (draw calls, triangles, textures, geometries, programs, sprite cache).
- 2D deep art (`asrc()` / `artHydrate()` in app.js) is deferred until the first 3D streets and while gl3d.full. Haunt atlases preload 8 s after the first haunt tick. Tile staining runs in a Worker.
- Coverage: `realmWant` also requests every cell `coverage()` needs. North of about 55°, 650 m spans 4 tile columns (Whitehorse). realmFetch has a 60 s watchdog that turns a stuck cell into a synthetic placeholder, and the abort timer now covers body reads.
- Survey-grid roads: where OSM is sparse (fewer than 14 real b/r within 450 m), mapwalk's `nearestRoad`/`edgePoints` include the prairie-fill range roads (every mile) and township roads (every 2 miles), on the same 0.5° band grid as rural3d.js. `randomWalkablePoint` snaps 72% of picks to a road (150 m; 900 m on the grid) when that stays inside the ring.
- The scare level is stored in `lifecraft.scares` (hauntloot's key). `lc.scareLevel` is migrated once and then removed.

## Building / tree billboard spec ("2.5D everything", ArtBot schema is canonical)
**Files:** `assets/sprites/buildings/<type>_<v>/` and `assets/sprites/trees/<name>/`, listed in `manifest.json`.
- Root `frames.json`: `size_m [w,h,d]`, `height_m`, `kind`, `view_rule`, `views {front|34|side|back: {dir}}`.
- Each `views/<v>/frames.json`: `cell [w,h]`, `cols`, `rows`, `pivot_px` (the base centre, i.e. the model centre on the ground), `m_per_px`, `clips`, and `maps {albedo, normal (camera space), emissive (lit windows)}`.
- `views/<v>/phone/`: 50 % atlases with the same fields. Phones load these (`sprites25d` `S.phone`).

**Views** (angle between the building front and the camera): front ≤30°, 34 30–70°, side 70–110°, back >110°. 34 and side are mirrored in x for the other side. Trees have a single view and are mirrored at random by hash.
- Front = the long footprint side that faces the nearest road.

**Types** (`buildings25d.js` `typeOf`, from OSM `building=` / `amenity` / `building:levels` / `height` / footprint area):

| OSM tags | Type |
|---|---|
| house / detached / residential / bungalow / yes | house (`two_storey` when levels ≥2, height ≥7.5 m or area >170 m²) |
| untyped, area >600 m² | warehouse |
| garage / garages / carport | garage |
| shed / hut | shed |
| apartments / dormitory | apartment |
| retail / commercial / shop / supermarket / kiosk | shop |
| church / chapel / cathedral / amenity=place_of_worship | chapel |
| school / kindergarten / college / university | school |
| farm / farm_auxiliary | farmhouse |
| barn / cowshed / stable | barn |
| man_made=silo / storage_tank | grain_bins, or elevator when height >15 m or the name matches a grain company / "elevator" |
| industrial / warehouse | warehouse |
| anything else | house |

**Variants:** pick the painted widths (`size_m[0]`) within 1.5 m of the closest to the footprint width, then choose one of those by OSM id (deterministic).
- **Scale:** x = footprint width / `size_m[0]` (0.6–1.8). y = OSM height / `height_m` (0.7–1.7), else the same as x.
- **Ruin slot:** `RUINS[type] = "ab"` adds `<type>_ruin_<v>`. A building becomes a ruin with chance `RUIN_CHANCE` (0.12), deterministic by id, once that art exists (`setRuins`).

**Rendering**
- One InstancedMesh per variant × view, with a shared material (base textures, no clones) and the shared plane. Instances are re-bucketed only when the camera moves.
- The footprint prism stays in the scene depth-only (`colorWrite: false`, renderOrder 2, cutaway shader). `R.occ` and `occludedAt` still do CPU occlusion and picking.
- A type's art is lazy-loaded the first time it appears in view. That type stays 3D until all of its variants have landed, then one debounced rebuild swaps it in.
- **Trees:** dead_spruce, dead_poplar, dead_birch, bare_shrub and stump (_1/_2). The `sway` clip is shared per variant with two phase groups. All trees are instanced.

**Asks for ArtBot**
- Ruin / medieval variants named `<type>_ruin_<v>`.
- Optional: species-tagged trees (OSM `leaf_type` / `genus`).
- Atlases: keep 256 px cells for buildings (phone 128 px) and 192 px for trees (phone 96 px). Keep `pivot_px` at the base centre and give `m_per_px` per view.

## Round 4 (2026-10-18): v28 buildings, props, overlays, terrain/backdrops

**Buildings (v28, `buildings25d.js`).** The mapping is built at runtime from `assets/sprites/manifest.json` keys: `buildings/<kind>[_ruin]_<n|m|w>` (legacy `_a` letters still index). Nothing is hard-coded, and a kind with no art falls back to the old type or to 3D.
- **Width class:** the closest atlas width to the footprint width (±1.5 m), then hashed by OSM id.
- **OSM → kind:** amenity pub/bar/restaurant/biergarten → tavern; building or man_made tower/water_tower → watchtower; detached/house/yes over 230 m² → manor; plain small houses get cottage_timber (16%) or cottage_stone (12%). The rest follow the v27 table.
- **Ruins** (`ruinState(f, A)`):
  - 12% by OSM id, or 65% when `f.ab` (abandoned=yes, disused=yes, ruins=yes, building=ruins, abandoned:/disused:building).
  - Rubble for `f.dm` (demolished), abandoned under 30 m², or a ruin roll under 22 m².
  - Kinds without `_ruin` art stay intact unless abandoned (then rubble).
- **Manifest:** v28 left its building entries stale, so on merge I regenerated them from each `buildings/*/frames.json`. ArtBot: please keep the manifest in sync.

**Instancing.** One InstancedMesh per variant. The four view atlases (albedo + emissive) are bound to one material, and a per-instance `aView` attribute picks the view in the fragment shader. It chains after the cutaway `onBeforeCompile`. Normal maps are dropped on billboards; props are albedo-only except lamps.

**Props (Artbot2, `assets/sprites/props/`).** Lazy per prop (`propDefs`), with the 3D model kept until each prop's art lands. Scatter is deterministic (from OSM ids and positions):
- **Roadsides:** lamps from the existing lamp spots; power poles every 45 m on the far verge of major and gravel roads; stop signs where at least 2 road ends meet; mailboxes at the front of each house, two-storey or farmhouse.
- **Lot lines:** picket fences, dead hedges or overgrown hedges on 55% of houses.
- **Farms:** a well, a cart and a split-rail front fence at each farmhouse or barn.
- **Churches:** 9 gravestones and an iron cemetery fence behind each chapel.
- **Town centres:** stalls and barrels from the existing market spots.

**Live trees.** About 25% of trees use the `*_live_1` variants.

**Overlays (`overlay3d.js`, `assets/overlays/` copied from art-drop/artbot2).**
- **Selection:** `index.json` "highest min_level <= level".
- **Level source:** a `lifecraft:level` event, else `LifeCraft.level()`, else app `state.level` (read-only). No public getter exists yet; one is needed from the app owner.
- **Grade:** baked into fog, hemisphere and moon tints (no LUT post pass on any device; the LUT strip is unused for now).
- **Decals:** each is one tileable alpha layer on the ground plane (1 draw call).
- **Debug:** `__lcOverlay.force = "leviathan"`.

**Terrain and backdrops.** `terrain3d.js` maps OSM tags to ArtBot tiles, with a snow overlay Oct–Mar and a procedural fallback. `backdrop3d.js` picks the battle-stage backdrop by biome (river_valley, forest, city, suburb, prairie, plus mountain bboxes for Banff/Jasper/Canmore/Kananaskis).

**Bugs fixed this round.**
- A trailing comment swallowed `R.built = {...}`, so the scene rebuilt every frame from the terrain commit until 1794dea.
- Artbot2 root frames.json files carry doubled paths (`views/front/views/front/...`). The loader now collapses them.
