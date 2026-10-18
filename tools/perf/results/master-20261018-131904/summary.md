# LifeCraft perf: master (20261018-131904)

root `/workspace/lifecraft/web` @ `79c9ab7 Merge battle-2 (00737fb)`; Pixel 7 412x915 DPR 2.6; CPU 4x=True; Fast 3G=True; headless Chromium, WebGL: None

| spot | phase | rAF fps mean | rAF fps p5 (1 s) | game renders/s | long tasks (>50 ms) | long-task ms total/max | heap MB start/end/max | draw calls | triangles | live GL tex/buf |
|---|---|---|---|---|---|---|---|---|---|---|

| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |
|---|---|---|---|---|---|---|
| lee_ridge | 72.0 | None | None | None | None/None/None | Error: Page.evaluate: Target crashed  |

Times are ms since navigation start (performance.now). window does not expose the three.js renderer; draw calls/triangles come from realm3d.js stats() via gl3d.mod, texture/buffer counts from a WebGL create/delete hook.
