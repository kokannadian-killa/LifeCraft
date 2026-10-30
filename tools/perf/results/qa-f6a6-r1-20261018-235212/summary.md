# LifeCraft perf: qa-f6a6-r1 (20261018-235212)

root `/workspace/lifecraft/qa-f6a6` @ `f6a68f67 NPC/folk map figures stay eager (they show over the 3D view); only gate/life marker art is deferred`; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

| spot | phase | rAF fps mean | rAF fps p5 (1 s) | game renders/s | long tasks (>50 ms) | long-task ms total/max | heap MB start/end/max | draw calls | triangles | live GL tex/buf |
|---|---|---|---|---|---|---|---|---|---|---|
| edm_downtown | idle | 0.5 | 0 | 4.7 | 14 | 13178/3695 | 11.2/11.5/12.4 | 37 | 20757 | 18/169 |
| edm_downtown | walk | 0.8 | 0 | 1.4 | 66 | 23647/2025 | 12.1/12.8/17.4 | 38 | 16421 | 59/208 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| edm_downtown | 45.1 | 21.34 | 62.86 | 19 | 39/204/66 |  |

Times are ms since navigation start (performance.now). window does not expose the three.js renderer; draw calls/triangles come from realm3d.js stats() via gl3d.mod, texture/buffer counts from a WebGL create/delete hook.
