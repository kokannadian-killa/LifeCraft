# LifeCraft perf: spawnfix-5cb03c2f-r2 (20261018-220506)

root `/workspace/lifecraft/web-tb-spawnfix` @ `5cb03c2f Map: spawn rejection sampling never keeps a point on motorway lanes (nearestRoad {lanes:true})`; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: None

| spot | phase | **long-task ms total** / max (count) | heap MB start/end/max | rAF fps mean / p5 | draw calls | triangles | textures | geometries | programs | live GL tex/buf (hook) |
|---|---|---|---|---|---|---|---|---|---|---|
| edm_downtown | idle | **16086** / 3592 (19) | 11.1/11.9/13.7 | 0.6 / 0 | 37 | 20757 | 14 | 30 | 14 | 18/169 |
| edm_downtown | walk | **20513** / 1484 (63) | 12.0/12.4/16.5 | 0.7 / 0 | 36 | 16417 | 71 | 38 | 20 | 75/202 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| lee_ridge | 43.0 | None | None | None | None/None/None | Error: Page.wait_for_function: Target crashed  |
| edm_downtown | 50.7 | 20.48 | 68.55 | 19 | 39/204/66 |  |

Primary metric: long-task total ms (the count mostly tracks frames under SwiftShader). Draw calls/triangles/textures/geometries/programs from window.__lcGLStats() (three.js renderer.info) when present, else realm3d.js stats() (textures/geometries/programs blank). Live GL tex/buf from a WebGL create/delete hook. Times are s since navigation start.
