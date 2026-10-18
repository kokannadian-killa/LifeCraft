# LifeCraft perf: master (20261018-141637)

root `/workspace/lifecraft/web` @ `d9de1b4 Merge battle-2 (f485944)`; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

| spot | phase | rAF fps mean | rAF fps p5 (1 s) | game renders/s | long tasks (>50 ms) | long-task ms total/max | heap MB start/end/max | draw calls | triangles | live GL tex/buf |
|---|---|---|---|---|---|---|---|---|---|---|
| lee_ridge | idle | 0.8 | 0 | 6.0 | 20 | 11604/1649 | 14.5/14.1/16.4 | 31 | 27279 | 15/141 |
| lee_ridge | walk | 1.1 | 1 | 1.4 | 80 | 14109/495 | 10.2/30.5/44.6 | 28 | 26979 | 18/187 |
| edm_downtown | idle | 1.0 | 0 | 6.7 | 23 | 10761/1750 | 10.5/10.0/12.0 | 30 | 20137 | 15/134 |
| edm_downtown | walk | 1.1 | 1 | 1.4 | 78 | 14030/329 | 10.0/26.2/35.0 | 23 | 20575 | 18/171 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| lee_ridge | 72.0 | 5.88 | 91.25 | 19 | 203/52/62 |  |
| edm_downtown | 76.6 | 5.66 | 96.33 | 19 | 37/197/63 |  |

Times are ms since navigation start (performance.now). window does not expose the three.js renderer; draw calls/triangles come from realm3d.js stats() via gl3d.mod, texture/buffer counts from a WebGL create/delete hook.
