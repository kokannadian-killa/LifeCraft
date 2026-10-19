# QA notes (New Bot, qa branch)

## Task 2: map tests 'hero proportions' / 'tap-to-move'
- 2026-10-18 ~23:00 MDT, host load avg 8-13 on 8 cores (other agents running).
- Unmodified tests-e2e-map.py: f6a68f6 116/116 PASS (run 1); 48ab1bc 116/116 PASS (run alongside); f6a68f6 run 2 (in parallel with base) -> renderer "Target crashed" after 60 PASS (resource exhaustion, not an assertion).
- Couldn't reproduce either assertion failure deterministically -> both are timing races that only show up when the CPU is starved, not app bugs:
  - hero proportions: read the DOM hero mid way through its 0.25 s opacity transition / before the 3D avatar is up (gl3d.full is true before gl3d.stats.avatar3d).
  - tap-to-move: fixed 450 ms wait; at ~1 fps rAF the walk hasn't finished yet when stand() is read.
- Fix (test-only): wait for opacity to settle or avatar3d to be live; require avatar3d for the "faded is OK" exemption; wait for !geo.walk && !geo.raf instead of 450 ms. Patched test 116/116 PASS on f6a68f6.
