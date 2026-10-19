# LifeCraft perf: mapbot-8cdd626 (20261018-191754)

root `/workspace/lifecraft/web-tb-cur` @ ``; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

| spot | phase | **long-task ms total** / max (count) | heap MB start/end/max | rAF fps mean / p5 | draw calls | triangles | textures | geometries | programs | live GL tex/buf (hook) |
|---|---|---|---|---|---|---|---|---|---|---|
| lee_ridge | idle | **10065** / 961 (21) | 15.3/16.0/18.4 | 0.9 / 1 | 36 | 27847 | 13 | 33 | 13 | 17/187 |
| lee_ridge | walk | **18640** / 643 (70) | 16.1/13.8/19.4 | 0.8 / 0 | 38 | 22257 | 39 | 36 | 20 | 43/194 |
| edm_downtown | idle | **14000** / 1846 (20) | 11.8/17.6/17.6 | 0.7 / 0 | 42 | 20767 | 20 | 35 | 16 | 24/189 |
| edm_downtown | walk | **13064** / 1101 (73) | 12.6/12.3/17.3 | 1.0 / 1 | 35 | 15609 | 69 | 39 | 21 | 73/204 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| lee_ridge | 43.3 | 19.47 | 60.87 | 19 | 200/53/61 |  |
| edm_downtown | 47.8 | 21.71 | 66.25 | 19 | 39/193/64 |  |

Primary metric: long-task total ms (the count mostly tracks frames under SwiftShader). Draw calls/triangles/textures/geometries/programs from window.__lcGLStats() (three.js renderer.info) when present, else realm3d.js stats() (textures/geometries/programs blank). Live GL tex/buf from a WebGL create/delete hook. Times are s since navigation start.
