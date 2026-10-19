# LifeCraft perf: mapbot-2dad590-base (20261018-191113)

root `/workspace/lifecraft/web-tb-base` @ ``; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

| spot | phase | **long-task ms total** / max (count) | heap MB start/end/max | rAF fps mean / p5 | draw calls | triangles | textures | geometries | programs | live GL tex/buf (hook) |
|---|---|---|---|---|---|---|---|---|---|---|
| lee_ridge | idle | **13561** / 2677 (16) | 11.1/13.4/13.4 | 0.4 / 0 | 38 | 27851 | 14 | 33 | 14 | 18/187 |
| lee_ridge | walk | **26576** / 2469 (62) | 14.1/13.0/23.0 | 0.6 / 0 | 40 | 22264 | 41 | 37 | 20 | 45/200 |
| edm_downtown | idle | **12867** / 3925 (20) | 12.3/13.2/14.1 | 0.5 / 0 | 42 | 20767 | 22 | 36 | 16 | 26/193 |
| edm_downtown | walk | **13593** / 1516 (66) | 16.6/12.8/20.7 | 0.9 / 0 | 35 | 15307 | 67 | 39 | 21 | 71/202 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| lee_ridge | 44.0 | 20.3 | 62.99 | 19 | 200/53/61 |  |
| edm_downtown | 47.8 | 23.15 | 67.52 | 19 | 39/188/63 |  |

Primary metric: long-task total ms (the count mostly tracks frames under SwiftShader). Draw calls/triangles/textures/geometries/programs from window.__lcGLStats() (three.js renderer.info) when present, else realm3d.js stats() (textures/geometries/programs blank). Live GL tex/buf from a WebGL create/delete hook. Times are s since navigation start.
