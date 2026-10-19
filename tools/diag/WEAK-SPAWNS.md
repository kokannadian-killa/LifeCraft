# Weak on-road spawns: diagnosis (mapbot 8cdd626, read-only, served from web-tb-cur)

Tool: `tools/diag/weak_spawns.py` replays randomWalkablePoint's decision path 200x with a seeded rnd (same logic as
mapwalk.js) and classifies each outcome. Raw data: `weak_spawns-oldspots.json`, `weak_spawns-newspots.json`.
Ring = smoke's call `randomWalkablePoint(pos, 50, 600)`. "on-road" = the point is within 30 m of a road (smoke metric).

## Replay outcomes (out of 200 spawns)

| spot | OSM ways within 650 m | bias skipped (r>=0.72) | no road in snap limit | road outside ring | snapped | snapped onto a motorway/major road |
|---|---|---|---|---|---|---|
| hughenden (old spot 52.585,-110.785) | **0** | 59 | 76 | 63 | 2 | 0 |
| hughenden (fixed 52.5108,-110.9633) | 50 (residential/tertiary) | 59 | 49 | 2 | 90 | 25 |
| qe2_midpoint (old 52.06,-113.993) | 1 unclassified (625 m) | 59 | 68 | 44 | 29 (all grid) | 0 |
| qe2_midpoint (fixed 52.0527,-113.8973) | 21 (motorway, service, unclassified) | 67 | 38 | 6 | 89 | **37** |
| la_crete_farms (58.19,-116.37) | 13 (unclassified 410 m, service 493, residential 520, cycleway 635) | 59 | 70 | 30 | 41 | 0 |
| elk_island (53.61,-112.87) | 13 (footway 369 m, unclassified 539), lake polygon at 256 m | 53 | 13 | 56 | 75 | 0 (315 raw samples rejected as water) |

## Causes

1. **Wrong spot coordinates (harness, now fixed in tools/geo-harness/spots.json).**
   - Hughenden's spot was about 12 km east of the village, in empty farmland with 0 OSM features. It's moved to the village (52.5108, -110.9633).
   - The "QEII midpoint" spot was about 6.5 km west of Highway 2 and had no motorway in range. It's moved onto the QEII (motorway ref 2, 52.0527, -113.8973). Fixtures were fetched for both.
2. **The snap falls through to an off-road point instead of resampling** (`mapwalk.js: randomWalkablePoint`, lines 95-99).
   - When the nearest road is missing or outside the ring, the function returns the raw point right away. This covers "no road in snap limit" and "road outside ring" in the table, and it's the biggest loss in every weak spot.
   - The x2/x4 widening only runs when all 60 tries are unwalkable, so on open land it never runs.
3. **The snap limit is 150 m unless the sample point counts as "sparse"** (`mapwalk.js: sparseAt` with the 14-feature / 450 m test, used at line 96).
   - On a town fringe (La Crete) or in a park with trails (Elk Island), more than 14 real features nearby turn off both the 900 m limit and the survey grid. Meanwhile the real roads are 360-540 m away. Result: 70 of 200 at La Crete get "no road".
4. **The 28% raw share by design** (line 95, `r() < 0.72`). Each sparse spot loses about 59 of 200 to this, and in empty land almost none of those raw points happen to be within 30 m of a road. So rural on-road spawns top out near 14 of 20, even after fixes 2 and 3. Note this is intentional. Lee Ridge only hits 20 of 20 because roads are within 30 m of everything.
5. **Motorways are valid snap targets** (`app.js: realmParse`, line ~1784, and `mapwalk.js: nearestRoad`).
   - realmParse maps motorway, motorway_link and trunk to `k: "major"`, the same kind as primary, secondary and tertiary roads. So nearestRoad can't tell them apart.
   - At the fixed QEII spot, 37 of 89 snapped spawns land on the QEII's lanes. That's a real bug: spawns should go to service roads or the shoulder, never the lanes.
6. **Water and wetland masks** (`app.js: realmParse`, line 1788: `natural=wetland` becomes a water area; `mapwalk.js: index/blockedBy`). At Elk Island they reject 315 raw samples, but the 60-try loop absorbs that, so it isn't a main cause. Only 3 snapped road points fell inside water. No unrecognized highway tags turned up in the 4 spots (track, footway and cycleway are all mapped).

## Suggested changes (NOT applied)

```diff
--- a/app.js   (realmParse)
+++ b/app.js
       const k = /motorway|trunk|primary|secondary|tertiary/.test(h) ? "major" : ...
       if (!k) continue;
       f = { t: "r", k };
+      if (/^(motorway|motorway_link)$/.test(h) || (h === "trunk" && t.motorroad === "yes")) f.mw = 1; // no pedestrians on the lanes
```

```diff
--- a/mapwalk.js
+++ b/mapwalk.js
-  function nearestRoad(lat, lng, maxM) {
+  function nearestRoad(lat, lng, maxM, opt) {
+    const foot = opt && opt.foot;   // walkers: skip motorway lanes (spawns, standing spots)
     ...
-        if (f.t !== "r" || !f.c) continue;
+        if (f.t !== "r" || !f.c || (foot && f.mw)) continue;
 ...
   function randomWalkablePoint(center, minM, maxM, rnd) {
     ...
     for (const k of [1, 2, 4]) {
       const lo = minM, hi = Math.min(maxM * k, 5000);
+      let fallback = null;
       for (let i = 0; i < 60; i++) {
         ...
         if (!api.isWalkable(p.lat, p.lng)) continue;
         if (r() < 0.72) {
-          const rd = nearestRoad(p.lat, p.lng, sparseAt(p.lat, p.lng) ? 900 : 150);
+          // Snap as far as the ring allows (900 m cap), not only on the sparse grid, and never to motorway lanes.
+          const rd = nearestRoad(p.lat, p.lng, sparseAt(p.lat, p.lng) ? 900 : Math.min(900, hi), { foot: true });
           if (rd) { ...in ring and walkable... return q; }
+          if (!fallback) fallback = p; continue;   // resample instead of returning an off-road point
         }
         if (k > 1) p.widened = k; return p;
       }
+      if (fallback) { if (k > 1) fallback.widened = k; return fallback; }
     }
-    const road = nearestRoad(lat0, lng0, 5000);
+    const road = nearestRoad(lat0, lng0, 5000, { foot: true });
```

Also pass `{ foot: true }` in `edgePoints` (skip `f.mw` features, or offset 12 m to the shoulder) and in the standing-spot helper, so the player never stands on QEII lanes.
Expected effect from the replay: "no road" plus "outside ring" (100-140 of 200 at the weak spots) mostly turns into snaps. Rural spots should reach the ~72% cap (14 of 20) unless the 0.72 bias is raised in sparse areas.
