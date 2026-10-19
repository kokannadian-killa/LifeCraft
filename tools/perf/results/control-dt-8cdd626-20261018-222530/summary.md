# LifeCraft perf: control-dt-8cdd626 (20261018-222530)

root `/workspace/lifecraft/web-tb-cur` @ ``; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

| spot | phase | **long-task ms total** / max (count) | heap MB start/end/max | rAF fps mean / p5 | draw calls | triangles | textures | geometries | programs | live GL tex/buf (hook) |
|---|---|---|---|---|---|---|---|---|---|---|
| edm_downtown | idle | **12789** / 1299 (22) | 16.4/15.1/16.9 | 0.9 / 0 | 35 | 20753 | 13 | 30 | 14 | 17/165 |
| edm_downtown | walk | **17425** / 973 (79) | 16.6/12.8/18.0 | 1.0 / 0 | 36 | 16743 | 59 | 39 | 21 | 63/204 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| edm_downtown | 47.8 | 21.31 | 66.31 | 19 | 39/212/65 |  |

Primary metric: long-task total ms (the count mostly tracks frames under SwiftShader). Draw calls/triangles/textures/geometries/programs from window.__lcGLStats() (three.js renderer.info) when present, else realm3d.js stats() (textures/geometries/programs blank). Live GL tex/buf from a WebGL create/delete hook. Times are s since navigation start.
