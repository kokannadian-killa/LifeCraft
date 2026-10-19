# QA notes (New Bot, qa branch)

## Task 2: map tests 'hero proportions' / 'tap-to-move'
- 2026-10-18 ~23:00 MDT, host load avg 8-13 on 8 cores (other agents running).
- Unmodified tests-e2e-map.py: f6a68f6 116/116 PASS (run 1); 48ab1bc 116/116 PASS (run alongside); f6a68f6 run 2 (in parallel with base) -> renderer "Target crashed" after 60 PASS (resource exhaustion, not an assertion).
- Couldn't reproduce either assertion failure deterministically -> both are timing races that only show up when the CPU is starved, not app bugs:
  - hero proportions: read the DOM hero mid way through its 0.25 s opacity transition / before the 3D avatar is up (gl3d.full is true before gl3d.stats.avatar3d).
  - tap-to-move: fixed 450 ms wait; at ~1 fps rAF the walk hasn't finished yet when stand() is read.
- Fix (test-only): wait for opacity to settle or avatar3d to be live; require avatar3d for the "faded is OK" exemption; wait for !geo.walk && !geo.raf instead of 450 ms. Patched test 116/116 PASS on f6a68f6.

## Task 1: perf interleaved reruns (edm_downtown, idle 20 s + walk 60 s, 4x CPU, Fast 3G)
- Earlier interrupted sessions (no load recorded; host load 8-13 throughout): long-task ms total, A=48ab1bc, B=f6a68f6 (3d2c56a = f6a68f6 + test-only change)
  - qa-48ab-r1-20261018-211048 lee_ridge ERR Error: Page.wait_for_function: Target crashed 
  - qa-48ab-r2-20261018-212430 lee_ridge ERR Error: Page.wait_for_function: Target crashed 
  - qa-48ab-r2-20261018-213432 48ab1bc lee_ridge idle: n=14 lt=14966 fps=0.3 walk: n=63 lt=36289 fps=0.5
  - qa-48ab-r3-20261018-214117 lee_ridge ERR Error: Page.wait_for_function: Target crashed 
  - qa-48ab-r3-20261018-215119 lee_ridge ERR Error: Page.wait_for_function: Target crashed 
  - qa-48ab-r3-20261018-220119 48ab1bc lee_ridge idle: n=19 lt=12137 fps=0.7 walk: n=77 lt=26435 fps=0.9
  - qa-base-r1-20261018-230819 48ab1bc lee_ridge idle: n=16 lt=9955 fps=0.6 walk: n=87 lt=18937 fps=1.1
  - qa-base-r1-20261018-230819 48ab1bc edm_downtown idle: n=25 lt=11009 fps=1.1 walk: n=88 lt=20658 fps=1.2
  - qa-base-r2-20261018-232047 48ab1bc lee_ridge idle: n=26 lt=11789 fps=1.0 walk: n=82 lt=25522 fps=1.0
  - qa-base-r2-20261018-232047 48ab1bc edm_downtown idle: n=20 lt=15033 fps=0.5 walk: n=73 lt=28690 fps=0.8
  - qa-f6a6-r1-20261018-212104 f6a68f6 lee_ridge idle: n=21 lt=16178 fps=0.3
  - qa-f6a6-r2-20261018-213831 f6a68f6 lee_ridge idle: n=17 lt=14657 fps=0.4
  - qa-f6a6-r3-20261018-220455 lee_ridge ERR Error: Page.wait_for_function: Target crashed 
  - qa-f6a6-x1-20261018-223935 f6a68f6 lee_ridge idle: n=24 lt=10885 fps=1.0 walk: n=87 lt=18181 fps=1.1
  - qa-f6a6-x2-20261018-224220 f6a68f6 lee_ridge idle: n=22 lt=10850 fps=0.9 walk: n=82 lt=16840 fps=1.1
  - qa-qa-r1-20261018-231513 3d2c56a lee_ridge idle: n=20 lt=11944 fps=0.8 walk: n=80 lt=16306 fps=1.1
  - qa-qa-r1-20261018-231513 3d2c56a edm_downtown idle: n=20 lt=11865 fps=0.8 walk: n=86 lt=16401 fps=1.2
  - qa-qa-r2-20261018-232931 3d2c56a lee_ridge idle: n=22 lt=12991 fps=0.8 walk: n=79 lt=19743 fps=1.0
  - qa-qa-r2-20261018-232931 3d2c56a edm_downtown idle: n=11 lt=12241 fps=0.3 walk: n=69 lt=20305 fps=0.8
- run 1 48ab load start [14.69 11.43 10.97] end [10.26 12.86 12.90] dir /workspace/lifecraft/qa/tools/perf/results/qa-48ab-r1-20261018-234110 :: FAILED: Error: Page.wait_for_function: Target crashed  
- run 1 f6a6 load start [10.26 12.86 12.90] end [15.34 15.27 13.92] dir /workspace/lifecraft/qa/tools/perf/results/qa-f6a6-r1-20261018-235212 ::  idle  lt= 13178/3695  n= 14  fps= 0.5 ;  walk  lt= 23647/2025  n= 66  fps= 0.8 ; 
- run 2 48ab load start [15.34 15.27 13.92] end [2.43 3.05 7.87] dir  :: FAILED: 
- run 2 f6a6 load start [2.39 3.03 7.84] end [7.48 5.04 7.79] dir /workspace/lifecraft/qa/tools/perf/results/qa-f6a6-r2-20261019-000914 ::  idle  lt= 13532/1526  n= 21  fps= 0.8 ;  walk  lt= 16652/1215  n= 80  fps= 1.1 ; 

## Task 1 conclusion (2026-10-19 03:40 MDT)
- Pooled valid runs (lee_ridge + edm_downtown, host load 8-15, 4x CPU, Fast 3G). Long-task total ms:
  - idle: 48ab1bc n=6 mean 12482 (range 9955-15033); f6a68f6/3d2c56a n=10 mean 12832 (range 10850-16178) -> +3%, inside noise.
  - walk: 48ab1bc n=6 mean 26089 (range 18937-36289); f6a68f6/3d2c56a n=8 mean 18509 (range 16306-23647) -> -29%.
- Run-to-run spread (about 50% on 48ab walk) is far bigger than the reported +11%/+25% gap, and many runs hit renderer "Target crashed" from host resource exhaustion. The reported regression is noise from a contended host; no perf fix committed.
- The final run 3 hung for 3 h (load avg 44) and was killed.
- Recommend re-measuring on a quiet host (load < 1) before acting on future small long-task deltas.
