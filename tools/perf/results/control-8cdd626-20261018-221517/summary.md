# LifeCraft perf: control-8cdd626 (20261018-221517)

root `/workspace/lifecraft/web-tb-cur` @ ``; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

| spot | phase | **long-task ms total** / max (count) | heap MB start/end/max | rAF fps mean / p5 | draw calls | triangles | textures | geometries | programs | live GL tex/buf (hook) |
|---|---|---|---|---|---|---|---|---|---|---|
| lee_ridge | idle | **11872** / 1380 (20) | 12.7/11.8/13.2 | 0.7 / 0 | 36 | 27847 | 13 | 32 | 13 | 17/181 |
| lee_ridge | walk | **20077** / 1608 (74) | 13.8/13.0/20.6 | 0.9 / 0 | 40 | 22264 | 38 | 37 | 20 | 42/200 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| lee_ridge | 46.6 | 27.15 | 63.5 | 19 | 200/53/61 |  |

Primary metric: long-task total ms (the count mostly tracks frames under SwiftShader). Draw calls/triangles/textures/geometries/programs from window.__lcGLStats() (three.js renderer.info) when present, else realm3d.js stats() (textures/geometries/programs blank). Live GL tex/buf from a WebGL create/delete hook. Times are s since navigation start.
