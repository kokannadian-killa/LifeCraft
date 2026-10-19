# LifeCraft perf: master-8d53716 (20261018-155321)

root `/workspace/lifecraft/web` @ `8d53716 Integrate ArtBot sprites + battle art manifest + gear spec: sprites25d reads ArtBot frames.json v1 views (phone/ atlases on phones); assets/art2d/sprites/manifest.json maps creatures/haunts/chests to assets/sprites; site-root art/manifest.json (battle_ui under assets/battle/) and HORDE_CONFIG.artManifest on; battle enemy plays its 2.5D sprite; GEAR-RANDOM-SPEC: engine rolls for all gear/jewel drops, per-copy gearItems/gearEquip, rarity tiles + item level + lines in caches/armory, decorateReveal on cache/quest reveals, gearVer 1 migration`; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: None

| spot | phase | rAF fps mean | rAF fps p5 (1 s) | game renders/s | long tasks (>50 ms) | long-task ms total/max | heap MB start/end/max | draw calls | triangles | live GL tex/buf |
|---|---|---|---|---|---|---|---|---|---|---|
| edm_downtown | idle | 0.7 | 0 | 5.7 | 21 | 12893/1596 | 11.8/16.0/16.0 | 41 | 20563 | 26/173 |
| edm_downtown | walk | 0.9 | 0 | 1.5 | 75 | 25865/2147 | 13.0/23.2/45.3 | 37 | 15794 | 57/636 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| lee_ridge | 75.1 | None | None | None | None/None/None | Error: Page.wait_for_function: Target crashed  |
| edm_downtown | 77.3 | 20.72 | 99.64 | 19 | 37/199/62 |  |

Times are ms since navigation start (performance.now). window does not expose the three.js renderer; draw calls/triangles come from realm3d.js stats() via gl3d.mod, texture/buffer counts from a WebGL create/delete hook.
