# LifeCraft perf: spawnfix-dt-r3 (20261018-222219)

root `/workspace/lifecraft/web-tb-spawnfix` @ `5cb03c2f Map: spawn rejection sampling never keeps a point on motorway lanes (nearestRoad {lanes:true})`; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

| spot | phase | **long-task ms total** / max (count) | heap MB start/end/max | rAF fps mean / p5 | draw calls | triangles | textures | geometries | programs | live GL tex/buf (hook) |
|---|---|---|---|---|---|---|---|---|---|---|
| edm_downtown | idle | **12281** / 1830 (18) | 12.7/15.9/17.9 | 0.7 / 0 | 37 | 20757 | 14 | 30 | 14 | 18/169 |
| edm_downtown | walk | **16509** / 903 (85) | 12.0/12.2/16.0 | 1.1 / 1 | 40 | 16749 | 59 | 47 | 21 | 63/238 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| edm_downtown | 47.8 | 20.4 | 65.97 | 19 | 39/211/66 |  |

Primary metric: long-task total ms (the count mostly tracks frames under SwiftShader). Draw calls/triangles/textures/geometries/programs from window.__lcGLStats() (three.js renderer.info) when present, else realm3d.js stats() (textures/geometries/programs blank). Live GL tex/buf from a WebGL create/delete hook. Times are s since navigation start.
