# LifeCraft perf: idle-spawnfix-5cb03c2f (20261019-000747)

root `/workspace/lifecraft/web-tb-spawnfix` @ `5cb03c2f Map: spawn rejection sampling never keeps a point on motorway lanes (nearestRoad {lanes:true})`; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

| spot | phase | **long-task ms total** / max (count) | heap MB start/end/max | rAF fps mean / p5 | draw calls | triangles | textures | geometries | programs | live GL tex/buf (hook) |
|---|---|---|---|---|---|---|---|---|---|---|
| lee_ridge | idle | **10106** / 730 (23) | 16.9/16.9/18.2 | 1.0 / 0 | 36 | 27847 | 13 | 32 | 13 | 17/179 |
| lee_ridge | walk | **17426** / 752 (77) | 13.4/12.8/18.5 | 1.0 / 0 | 47 | 22260 | 52 | 38 | 20 | 56/204 |
| edm_downtown | idle | **12800** / 1785 (21) | 12.3/16.3/17.6 | 0.7 / 0 | 35 | 20753 | 13 | 29 | 13 | 17/161 |
| edm_downtown | walk | **16011** / 914 (80) | 13.2/12.3/16.1 | 1.1 / 0 | 54 | 18974 | 66 | 41 | 20 | 70/210 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| lee_ridge | 45.6 | 19.81 | 63.08 | 19 | 199/53/61 |  |
| edm_downtown | 47.7 | 20.83 | 65.85 | 19 | 38/218/72 |  |

Primary metric: long-task total ms (the count mostly tracks frames under SwiftShader). Draw calls/triangles/textures/geometries/programs from window.__lcGLStats() (three.js renderer.info) when present, else realm3d.js stats() (textures/geometries/programs blank). Live GL tex/buf from a WebGL create/delete hook. Times are s since navigation start.
