# LifeCraft perf: mapbot-14e8132 (20261018-142324)

root `/tmp/mapbot-14e8132` @ ``; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

| spot | phase | rAF fps mean | rAF fps p5 (1 s) | game renders/s | long tasks (>50 ms) | long-task ms total/max | heap MB start/end/max | draw calls | triangles | live GL tex/buf |
|---|---|---|---|---|---|---|---|---|---|---|
| lee_ridge | idle | 0.8 | 0 | 6.0 | 17 | 9592/1328 | 11.0/11.8/11.8 | 33 | 27591 | 15/171 |
| lee_ridge | walk | 1.0 | 0 | 1.4 | 74 | 19280/1704 | 12.6/23.1/40.6 | 37 | 21917 | 40/476 |
| edm_downtown | idle | 0.6 | 0 | 3.9 | 15 | 14554/2722 | 11.0/10.5/11.6 | 32 | 20497 | 30/153 |
| edm_downtown | walk | 1.0 | 0 | 1.4 | 76 | 20035/2627 | 12.4/33.9/40.0 | 36 | 15994 | 41/667 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| lee_ridge | 71.3 | 18.62 | 92.21 | 19 | 203/52/61 |  |
| edm_downtown | 77.8 | 20.39 | 100.09 | 19 | 37/203/63 |  |

Times are ms since navigation start (performance.now). window does not expose the three.js renderer; draw calls/triangles come from realm3d.js stats() via gl3d.mod, texture/buffer counts from a WebGL create/delete hook.
