# LifeCraft map: cold-load profile (round 8)

Tool: `tools/perf/loadprofile.py` (run through `tools/diag/e2e_guard.py`). It uses headless Chromium with SwiftShader WebGL, spot `lee_ridge`, and an empty cache.
- **phone**: 4x CPU throttle plus Fast 4G network emulation.
- **desktop**: no throttle.

Milestones are ms after navigation. `playable` means the 3D map is up and the textured ArtBot avatar has been drawn.

- **Before:** `025d10562`, in `results/load-before-20261022-191815/`.
- **After:** `03c96d8bd`, in `results/load-after-phone-20261022-205740/` and `results/load-after-desktop-20261022-205813/`.

## Before / after (cold)

| metric | phone before | phone after | speed-up | desktop before | desktop after | speed-up |
|---|---|---|---|---|---|---|
| first contentful paint | 1204 | 1104 | 1.1x | 2988 | 424 | 7.0x |
| first OSM raster tile | 1803 | 1740 | 1.0x | 764 | 597 | 1.3x |
| 3D module ready / first GL frame | 5993 | 4861 | 1.2x | 2127 | 1561 | 1.4x |
| player sprite sheets loaded | n/a | 10131 | | n/a | 1810 | |
| **playable (textured avatar in 3D)** | **42660** | **15598** | **2.7x** | **16319** | **6071** | **2.7x** |
| dataReady (OSM cells in) | 19241 | 12128 | 1.6x | 26339 | 3538 | 7.4x |
| long tasks before playable (ms) | 23688 | 10116 | 2.3x | 10919 | 3812 | 2.9x |
| requests to playable+settle | 1990 | 200 | | 1375 | 679 | |
| KB on wire | 15032 | 6974 | | 29188 | 25819 | |
| texture memory (MB) | 35.9 | 18.1 | | 138.1 | 124.9 | |
| draw calls (settled) | 36 | 36 | | 45 | 41 | |

### Caveats
- The box is shared, and its load average was 12–30 during these runs. Each number is a single run, so treat differences under about 15% as noise. The playable speed-ups (2.7x on both profiles) are far outside that.
- SwiftShader has no `KHR_parallel_shader_compile`, so the headless runs exercise the fallback path. On real phones, shader linking happens off-thread.
- The request and KB counts are not one-to-one. The run stops at `playable` + settle, so the much shorter after-run sees fewer of the lazy loads that happen after playable. The real reductions come from only fetching on-screen sprite views and phone variants, and from deferring art3d and terrain until after the first build.

## What changed (r8)
1. **Prioritised sprite loader** (`sprites25d.js`).
   - Four priority queues: player, then active figures (npc, chest, raven, fx, horde), then town (trees, haunts, terrain), then the rest.
   - Concurrency is 6 on phone and 12 on desktop. A slot covers fetch plus decode.
   - The player sheet no longer queues behind ~1200 town atlas requests. This alone accounts for most of the phone gain from 42.7 s to 15.6 s.
2. **Off-thread decode.**
   - `createImageBitmap` (flipY at decode) is used only for the player's front sheets and the town atlases. Everything else uses `<img>.decode()`, which keeps the decode cache purgeable.
   - Only the player's sheets are pre-uploaded to the GPU, paced at 2 per frame on phone and 4 on desktop.
   - An earlier version pre-uploaded every town atlas. That left a backlog of about 550 uploads and the GPU process ran out of memory in tests, so it was removed.
3. **`renderer.compileAsync` only when `KHR_parallel_shader_compile` exists.** Without the extension the compile blocks, and it crashed the SwiftShader renderer in `tests-sprites`.
4. **Load order.**
   - art3d (1.4 MB) and ArtBot terrain (1.9 MB phone, 14.6 MB desktop) load after the first 3D build.
   - OSM cell fetch concurrency was raised.
   - `modulepreload` covers all 3D modules, including `juice3d.js`, plus a `preload` of the sprite manifest.
   - The worker serves stale-while-revalidate for map data.
5. **No service worker this round.** Cache-first for atlases would mostly help warm loads, and it adds update and invalidation risk next to the Cloudflare worker. Revisit once the assets are content-hashed.

## Remaining bottlenecks (after)
1. **Phone: the avatar is first drawn 5.5 s after its sheets are loaded** (spr_player 10.1 s, gl_avatar 15.6 s). The main thread is saturated: there are 37 long tasks totalling 13.7 s, the longest 1675 ms at 16.3 s and 1243 ms at 14.3 s. Most of this is app-side work on each mapdata event:
   - `battle.js` `revalidateHordes`, about 880 ms per event under 4x throttle;
   - `syncSpawns`;
   - the full streets rebuild per OSM cell.

   These are outside the map files; this is the next win (incremental per-cell build, or idle-callback slicing).
2. **Legacy DOM PNGs** (`images-other`, 2.9 MB on phone): `tatter.png` 444 KB, `npc-*.png` about 200 KB each, `land-cracks.jpg` 209 KB. These could become WebP or AVIF at about 25% of the size. They are not map files; flagged for ArtBot.
3. **Texture upload of 1024² terrain normals on desktop**: 70–117 ms per upload on the main thread. KTX2 / Basis (UASTC normals, ETC1S albedo) would upload with no decode and use about 4–8x less VRAM. There are no `toktx`/`basisu` tools on the box, so this is an ArtBot request.
4. **The phone back-view player sheet** (`player/sorcerer/views/back/sprite.png`, 420 KB PNG) is fetched in the first 4 s. A phone WebP variant would be much smaller.

## Research sources
- three.js `WebGLRenderer.compileAsync` / `initTexture`: https://threejs.org/docs/#api/en/renderers/WebGLRenderer
- KHR_parallel_shader_compile: https://registry.khronos.org/webgl/extensions/KHR_parallel_shader_compile/
- three.js KTX2Loader: https://threejs.org/docs/#examples/en/loaders/KTX2Loader
- Don McCurdy, "Choosing texture formats for WebGL and WebGPU applications": https://www.donmccurdy.com/2024/02/11/web-texture-formats/
- Brandon Jones (toji), "Using image textures in WebGL / ImageBitmap": https://toji.dev/webgpu-best-practices/img-textures
- MDN `HTMLImageElement.decode()`: https://developer.mozilla.org/en-US/docs/Web/API/HTMLImageElement/decode
- MDN `createImageBitmap()`: https://developer.mozilla.org/en-US/docs/Web/API/Window/createImageBitmap
- web.dev, "Optimize resource loading with the Fetch Priority API": https://web.dev/articles/fetch-priority
- MDN `rel=modulepreload`: https://developer.mozilla.org/en-US/docs/Web/HTML/Attributes/rel/modulepreload
- Cloudflare Pages headers / serving and Cache API: https://developers.cloudflare.com/pages/configuration/headers/ , https://developers.cloudflare.com/pages/configuration/serving-pages/ , https://developers.cloudflare.com/workers/runtime-apis/cache/
- Overpass API commons (fair use and rate limits): https://dev.overpass-api.de/overpass-doc/en/preface/commons.html
- web.dev, "Service worker caching strategies": https://web.dev/articles/offline-cookbook

## Reproduce
```
cd /workspace/lifecraft; W=$PWD/web-mapbot
python3 $W/tools/diag/e2e_guard.py $W --out load-phone --suite tools/perf/loadprofile.py --retries 0 -- $W --label after-phone --profiles phone
python3 $W/tools/diag/e2e_guard.py $W --out load-desktop --suite tools/perf/loadprofile.py --retries 0 -- $W --label after-desktop --profiles desktop
```
