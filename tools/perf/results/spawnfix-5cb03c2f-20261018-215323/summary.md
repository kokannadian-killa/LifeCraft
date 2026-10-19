# LifeCraft perf: spawnfix-5cb03c2f (20261018-215323)

root `/workspace/lifecraft/web-tb-spawnfix` @ `5cb03c2f Map: spawn rejection sampling never keeps a point on motorway lanes (nearestRoad {lanes:true})`; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: None

| spot | phase | **long-task ms total** / max (count) | heap MB start/end/max | rAF fps mean / p5 | draw calls | triangles | textures | geometries | programs | live GL tex/buf (hook) |
|---|---|---|---|---|---|---|---|---|---|---|

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| lee_ridge | 43.6 | None | None | None | None/None/None | Error: Page.wait_for_function: Target crashed  |
| edm_downtown | 49.1 | None | None | None | None/None/None | Error: Page.evaluate: Target crashed  |

Primary metric: long-task total ms (the count mostly tracks frames under SwiftShader). Draw calls/triangles/textures/geometries/programs from window.__lcGLStats() (three.js renderer.info) when present, else realm3d.js stats() (textures/geometries/programs blank). Live GL tex/buf from a WebGL create/delete hook. Times are s since navigation start.
