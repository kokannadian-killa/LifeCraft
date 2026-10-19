# LifeCraft perf: idle-control-8cdd626 (20261019-001410)

root `/workspace/lifecraft/web-tb-cur` @ ``; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

| spot | phase | **long-task ms total** / max (count) | heap MB start/end/max | rAF fps mean / p5 | draw calls | triangles | textures | geometries | programs | live GL tex/buf (hook) |
|---|---|---|---|---|---|---|---|---|---|---|
| lee_ridge | idle | **11980** / 2076 (16) | 12.6/18.1/18.1 | 0.6 / 0 | 36 | 27847 | 13 | 32 | 13 | 17/179 |
| lee_ridge | walk | **19086** / 1357 (75) | 13.7/13.9/20.7 | 0.9 / 0 | 47 | 22260 | 51 | 38 | 20 | 55/204 |
| edm_downtown | idle | **11185** / 1204 (23) | 11.7/15.7/16.9 | 0.9 / 0 | 35 | 20753 | 13 | 31 | 14 | 17/169 |
| edm_downtown | walk | **14105** / 781 (80) | 18.2/13.0/18.2 | 1.1 / 0 | 50 | 18660 | 59 | 42 | 21 | 63/214 |

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| lee_ridge | 42.9 | 20.35 | 61.18 | 19 | 199/53/61 |  |
| edm_downtown | 48.0 | 20.71 | 65.83 | 19 | 38/211/71 |  |

Primary metric: long-task total ms (the count mostly tracks frames under SwiftShader). Draw calls/triangles/textures/geometries/programs from window.__lcGLStats() (three.js renderer.info) when present, else realm3d.js stats() (textures/geometries/programs blank). Live GL tex/buf from a WebGL create/delete hook. Times are s since navigation start.
