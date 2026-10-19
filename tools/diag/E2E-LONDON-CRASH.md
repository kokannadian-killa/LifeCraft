# tests-e2e-map.py "Target crashed": diagnosis (mapbot HEAD cd64faa1, read-only archive web-tb-head)

## Verdict
**Not London-specific, and not a WebGL bug in the fixture.** The Chromium processes running the suite get **SIGKILLed by the box's global OOM killer**. That happens when memory runs out across all bots' concurrent browser runs.
- The suite's own process tree peaks at **~4.3 GB**:
  - GPU process: 2.44 GB anon + 0.50 GB shmem
  - renderer: 0.35 GB anon + 0.59 GB shmem
- Chrome children run at oom_score_adj 300, so they are the first victims.
- The crash point moves around, always at a 3D entry (`setZoom(18)`/screenshot):
  - line 228 (London) on 8cdd626
  - line 176 (section 2, Mill Woods) on HEAD
  - line 284 (chase-cam desktop) on HEAD
  - after 15–116 passes depending on the run
- It **still happens on HEAD cd64faa1**.

Two contributors:
1. **Per-3D-view footprint under SwiftShader (dominant).** Every 3D view drives the shared GPU process to 1.0–2.4 GB. Only ~140–310 MB of that is texture uploads; the rest is SwiftShader's CPU-side copies, mip chains, shader JIT and readback for screenshots.
2. **Game-side accumulation within one page (real leak-like growth).**
   - Location switches and zoom cycles keep adding textures and geometries.
   - The sprite registry never shrinks during short sessions.
   - Renderer RSS climbs monotonically.

The test is not the problem by reuse: every section already gets a fresh context. GPU-process memory falls back to ~60 MB between contexts, so nothing leaks across sections. But all contexts share one browser, so one GPU process.

## Evidence (all in tools/diag/)
| what | file | result |
|---|---|---|
| isolated section 4 (Lee Ridge then London) | e2e_london-head-both.jsonl | no crash; London 3D OK: 305 houses / 412 roads, 30k tris, heap 9.5 MB |
| isolated London, `--max-old-space-size=96` | e2e_london-head-london-heap96.jsonl | no crash, heap 9.5 MB, so JS heap is not the cause |
| London fixture | (overpass-london.json) | 2326 elements, largest polygon 99 vertices; nothing pathological |
| full suite + in-page probe + `DEBUG=pw:browser` | e2e_instr-head1.jsonl, /tmp/instr1.log | "GPU process exited unexpectedly: exit_code=9" twice (SIGKILL), then WebGL context lost, then `Page.screenshot: Target crashed`; dmesg: `Out of memory: Killed process … (chrome-headless) anon-rss ~0.3–2.1 GB, shmem-rss ~0.3–0.6 GB, oom_score_adj 300`, global_oom |
| full suite under e2e_guard.py (2 s RSS sampling) | e2e_guard-head.jsonl | GPU anon per 3D section 1.0–2.4 GB, back to ~60 MB after each context closes; MemAvailable fell to 0.8 GB at the crash (box load 9–33 from other bots) |
| texture bytes per 3D view (hooked texImage2D/texStorage2D) | gl_texmem.json | mobile 390x844: 306 live textures, 137 MB; desktop 1366x860: 341 textures, 312 MB. Top costs: 24 x 1920x320 sheets (74 MB), 180 x 128²/256² (18/54 MB), 9 x 1024² (48 MB desktop) |
| one page, 4 location switches + zoom 18/16 cycles (~50 s) | gl_cycle.json | live textures 94 → 475, geometries 36 → 239, sprite registry tex 813 → 1255 with **disposed 0**, renderer RSS 867 → 1060 MB, GPU 1.5–2.0 GB in 3D |

A second cycle run that also waited 45 s for the sprite sweep crashed the same way. It started at 3 GB free, below the guard's 4 GB threshold.

## Root cause in code (game side)
- **`sprites25d.js: sweep()`** frees a def only after 30 s with `refs === 0`, on a 10 s interval.
  - Nothing calls it when the view **leaves 3D** (`setZoom(<18)`) or on a **large location jump**.
  - So every location visited in a session keeps its horde/haunt/prop atlases. The registry went 813 → 1255 entries in 50 s, with 0 disposals.
- **`realm3d.js: build()`** disposes the old group's geometries and InstancedMeshes, but:
  - materials and their maps created per build are not disposed (`o.material`)
  - objects added outside `R.group` (sprites from mapsprites.js, worldfx bursts until they finish, rural3d scenery) persist across rebuilds
  - geometries grew 36 → 239 over 4 rebuilds
- **No 3D teardown on leaving 3D.** The renderer, its textures and render lists stay alive at zoom 16. Textures kept climbing while flat (350 → 475), as the lazy loaders finished.

## Suggested fix (NOT applied)
```diff
--- a/sprites25d.js
+++ b/sprites25d.js
@@
-function sweep() {
+function sweep(force) {
   const now = performance.now();
   for (const [k, rec] of S.defs) {
-    if (!rec.def || rec.refs > 0 || now - rec.last < 30000 || rec.def.entry.keep) continue;
+    if (!rec.def || rec.refs > 0 || (!force && now - rec.last < 30000) || rec.def.entry.keep) continue;
@@
 setInterval(sweep, 10000);
+// Called by realm3d when 3D is left or the player jumps far: drop every def nothing shows right now.
+export function sweepUnused() { sweep(true); }
```
```diff
--- a/realm3d.js
+++ b/realm3d.js
@@ function build(s, cx, cy, skip, rad) {
-  if (R.group) { R.world.remove(R.group); R.group.traverse((o) => { if (o.geometry && o.geometry !== R.treeGeo && !o.geometry.userData.keep) o.geometry.dispose(); if (o.isInstancedMesh) o.dispose(); }); }
+  if (R.group) { R.world.remove(R.group); R.group.traverse((o) => {
+    if (o.geometry && o.geometry !== R.treeGeo && !o.geometry.userData.keep) o.geometry.dispose();
+    if (o.isInstancedMesh) o.dispose();
+    for (const m of [].concat(o.material || [])) if (m && !m.userData.shared) { for (const k of ["map", "normalMap", "emissiveMap", "alphaMap"]) if (m[k] && !m[k].userData.shared) m[k].dispose(); m.dispose(); }
+  }); }
+  // Far jump (> 1 km from the last build centre): release sprite atlases of the old area too.
+  if (R.lastBuild && Math.hypot(cx - R.lastBuild[0], cy - R.lastBuild[1]) > 1000) { try { SPR.sweepUnused(); } catch (e) {} }
+  R.lastBuild = [cx, cy];
@@
+// Leaving 3D (app.js applyCamera when zoom drops below the 3D threshold): free what only the 3D view uses.
+export function suspend() {
+  try { SPR.sweepUnused(); } catch (e) {}
+  R.renderer.renderLists.dispose();
+  // optional on phones: R.renderer.forceContextLoss() + rebuild on resume, if memory stays high
+}
```
```diff
--- a/app.js   (where gl3d.full turns false on zoom-out)
+++ b/app.js
-    gl3d.full = false;
+    gl3d.full = false; try { gl3d.mod && gl3d.mod.suspend && gl3d.mod.suspend(); } catch {}
```
Mark textures shared across builds (ArtBot ground sets from art3d.js, R.treeGeo materials) with `userData.shared = true` so build() leaves them alone.

**Asset side:**
- 24 x 1920x320 horde sheets (74 MB) are loaded even on phones. Load them per horde in view.
- The 180 per-type 128²/256² prop textures could share one atlas: 180 textures to about 2.

## Test side (committed on taskbot/map-tests: tools/diag/e2e_guard.py)
- **Memory preflight:** waits (up to 30 min) for MemAvailable >= 4 GB and load < 2 x nproc before starting.
- **Telemetry:** samples its own process tree every 2 s (GPU / renderer anon+shmem).
- **Crash classification:**
  - OOM-KILLED: dmesg names one of its pids
  - OOM-LIKELY: MemAvailable < 1.2 GB during the run; the dmesg ring rotates quickly on this box
  - otherwise a real CRASH
- **Retry:** once, after the preflight, if the crash was OOM.
- Run: `.venv/bin/python tools/diag/e2e_guard.py <web_root> --out <name>`

Suggested in-suite change for Map Bot's tests-e2e-map.py (not applied; the file lives on mapbot):
```diff
-    b = p.chromium.launch()
+    b = p.chromium.launch(args=['--renderer-process-limit=1'])
+    def fresh_browser():  # SwiftShader's GPU process holds 1-2.4 GB after a 3D section; a new browser per 3D section returns it to the OS
+        global b
+        try: b.close()
+        except Exception: pass
+        b = p.chromium.launch(args=['--renderer-process-limit=1'])
```
Call `fresh_browser()` before sections 1, 4 and the chase-cam loop, and run the suite through e2e_guard.py on the shared box.
