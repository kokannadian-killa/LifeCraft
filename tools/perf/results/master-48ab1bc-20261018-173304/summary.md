# LifeCraft perf: master-48ab1bc (20261018-173304)

root `/workspace/lifecraft/web` @ `48ab1bc tests-e2e-map: DOM hero may be faded when the 3D avatar is live`; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

| spot | phase | rAF fps mean | rAF fps p5 (1 s) | game renders/s | long tasks (>50 ms) | long-task ms total/max | heap MB start/end/max | draw calls | triangles | live GL tex/buf |
|---|---|---|---|---|---|---|---|---|---|---|
| lee_ridge | idle | 0.8 | 0 | 5.9 | 19 | 11448/1362 | 15.4/18.0/18.0 | 36 | 27847 | 17/179 |
| lee_ridge | walk | 1.0 | 0 | 1.4 | 75 | 22956/1139 | 17.4/31.5/45.8 | 36 | 21877 | 48/549 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| lee_ridge | 72.2 | 19.24 | 94.42 | 19 | 202/52/61 |  |

Times are ms since navigation start (performance.now). window does not expose the three.js renderer; draw calls/triangles come from realm3d.js stats() via gl3d.mod, texture/buffer counts from a WebGL create/delete hook.
