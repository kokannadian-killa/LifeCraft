# LifeCraft perf: qa-f6a6-r2 (20261019-000914)

root `/workspace/lifecraft/qa-f6a6` @ `f6a68f67 NPC/folk map figures stay eager (they show over the 3D view); only gate/life marker art is deferred`; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

| spot | phase | rAF fps mean | rAF fps p5 (1 s) | game renders/s | long tasks (>50 ms) | long-task ms total/max | heap MB start/end/max | draw calls | triangles | live GL tex/buf |
|---|---|---|---|---|---|---|---|---|---|---|
| edm_downtown | idle | 0.8 | 0 | 5.7 | 21 | 13532/1526 | 12.7/15.6/16.9 | 35 | 20753 | 17/161 |
| edm_downtown | walk | 1.1 | 0 | 1.6 | 80 | 16652/1215 | 14.4/12.6/18.0 | 51 | 18973 | 63/248 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| edm_downtown | 43.3 | 20.93 | 61.34 | 19 | 39/217/71 |  |

Times are ms since navigation start (performance.now). window does not expose the three.js renderer; draw calls/triangles come from realm3d.js stats() via gl3d.mod, texture/buffer counts from a WebGL create/delete hook.
