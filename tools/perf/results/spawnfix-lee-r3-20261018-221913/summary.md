# LifeCraft perf: spawnfix-lee-r3 (20261018-221913)

root `/workspace/lifecraft/web-tb-spawnfix` @ `5cb03c2f Map: spawn rejection sampling never keeps a point on motorway lanes (nearestRoad {lanes:true})`; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

| spot | phase | **long-task ms total** / max (count) | heap MB start/end/max | rAF fps mean / p5 | draw calls | triangles | textures | geometries | programs | live GL tex/buf (hook) |
|---|---|---|---|---|---|---|---|---|---|---|
| lee_ridge | idle | **11272** / 1022 (23) | 14.8/12.6/18.7 | 0.9 / 0 | 36 | 27847 | 13 | 32 | 13 | 17/181 |
| lee_ridge | walk | **17402** / 1137 (81) | 15.4/12.8/24.6 | 1.1 / 1 | 40 | 22289 | 42 | 37 | 20 | 46/200 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| lee_ridge | 45.6 | 19.46 | 63.5 | 19 | 200/53/61 |  |

Primary metric: long-task total ms (the count mostly tracks frames under SwiftShader). Draw calls/triangles/textures/geometries/programs from window.__lcGLStats() (three.js renderer.info) when present, else realm3d.js stats() (textures/geometries/programs blank). Live GL tex/buf from a WebGL create/delete hook. Times are s since navigation start.
