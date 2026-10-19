# LifeCraft perf: mapbot (20261018-143750)

root `/workspace/lifecraft/web-mapbot` @ `7a69616 MAP-NOTES: SpriteBillboard format, haunt spec, rural Alberta`; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

| spot | phase | rAF fps mean | rAF fps p5 (1 s) | game renders/s | long tasks (>50 ms) | long-task ms total/max | heap MB start/end/max | draw calls | triangles | live GL tex/buf |
|---|---|---|---|---|---|---|---|---|---|---|
| lee_ridge | idle | 0.4 | 0 | 5.6 | 13 | 9629/2458 | 14.0/12.5/17.0 | 38 | 27649 | 34/187 |
| lee_ridge | walk | 1.0 | 1 | 1.5 | 40 | 11711/716 | 21.8/30.9/40.0 | 34 | 21620 | 40/331 |
| edm_downtown | idle | 0.7 | 0 | 5.6 | 13 | 9593/2030 | 13.3/10.9/13.4 | 32 | 20497 | 15/153 |
| edm_downtown | walk | 0.9 | 0 | 1.4 | 40 | 12183/1687 | 11.3/11.8/29.2 | 38 | 17412 | 39/351 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| lee_ridge | 74.5 | 18.94 | 95.64 | 19 | 200/53/60 |  |
| edm_downtown | 76.5 | 20.36 | 98.91 | 19 | 38/214/71 |  |

Times are ms since navigation start (performance.now). window does not expose the three.js renderer; draw calls/triangles come from realm3d.js stats() via gl3d.mod, texture/buffer counts from a WebGL create/delete hook.
