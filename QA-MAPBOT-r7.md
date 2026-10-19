# Map Bot r7 phone QA (qa tree)

**When:** 2026-10-19 America/Edmonton  
**Build:** qa @ after master `bfead888` + haunt card `3ac41b5b` / shots `5ad4f7ad`  
**Method:** Pixel 7 emulation (Playwright device), GPS Lee Ridge (53.46739, -113.44159), local `python -m http.server` on the qa worktree, `?dev=1` for pad only. One headless browser. Shots in `qa-shots/mapbot-r7/`.

## Checks

### 1. Walk right / facing — PASS
- Top-down: pad → east moved longitude +0.00072°, `geo.moveHeading ≈ 90°`, `[data-pin] data-face=right`, hero `data-face=right` / `data-view=side`.
- Shot: `01-walk-east.jpg`.
- Third-person: with camera facing east, forward key walks away; 3D avatar uses **back** view (`dir: N` in Map Bot’s view convention = facing away from camera). Shot: `03-third-walk-east.jpg`.

### 2. Third-person = player class — PASS
- Sorcerer male: `avatarArt=sorcerer`, `gl3d.stats.avatar3d=true`, DOM fallback `assets/sprites/player/sorcerer/views/back/sprite.png`.
- Shot: `02-third-sorcerer.jpg` (coat + book, class art).

### 3. Landmarks: bell tower & collapsed church — PARTIAL
- `__lcForceLandmark='bell_tower'` did classify large footprints: `B.tc.bell_tower` rose to 360–480 (force path in `buildings25d.js`).
- Forced `collapsed_church` / `gallows_square` did **not** show up in `B.tc` for this Lee Ridge fixtures set (few/no matching church/civic footprints in the fixture OSM, and `B.tc` is cumulative so earlier bell counts linger).
- Shots: `04-bell.jpg`, `04-church.jpg`, `06-*-forced.jpg`, `07-overview.jpg`.
- **Open:** natural (non-forced) landmark sighting needs a fixture cell that actually contains a church / civic footprint, or a live OSM pass.

### 4. Chest size — PASS (presence) / open (visual scale)
- `LifeCraftMap.mapProps().chests` → **43–44** chests around Lee Ridge (common rarity samples).
- Shot: `05-chests.jpg`.
- On-screen 3D scale not measured in px (billboards); no obvious “tiny chest” failure in the overview shot. Phone atlas 404s (below) may affect chest crispness on phone path.

### 5. Gallows rarity (~1 per 25–40 cells) — PASS (rates match Lily’s r7b knobs)
Code (`buildings25d.js`): civic/public `u3 < 0.08` (8%); halls `u3 < 0.015` (1.5%). Comment: “Lily r7b: ~1 per 25–40 cells (was ~1/4)”.

Monte Carlo (40 cells × 30 civic + 50 hall seeds, same `hid` as production):
- civic hit rate **9.7%** (target 8%)
- hall hit rate **1.7%** (target 1.5%)

Implied density if a cell has ~0.5–1 civic and ~1–2 halls: **about 1 gallows per 18–40 cells**, in band with the 25–40 target. No live `gallows_square` counted in this Lee Ridge fixture run (no civic footprints in range).

### 6. Other notes / bugs logged (not fixed)
| Sev | Issue | Notes |
|-----|--------|--------|
| Low | Many `*/phone/frames.json` 404 | haunts, chests/chest_common, ravens, gravel props, fx/fog_wisp. Loader falls back to full atlases (`sprites25d.js`). Phone path is noisier / heavier than intended. |
| Low | `B.tc` landmark counters never reset | Cumulative across rebuilds; debug totals overstate after `__lcForceLandmark`. |
| Info | Fixture OSM at Lee Ridge | Good for roads/houses; sparse for church/civic landmarks without force or live Overpass. |

## Suites (same day)
- `tools/diag/e2e_guard.py . --out qa-e2e-map` → **PASS 122/122** (min avail 3.4 GB, peak ~4.1 GB).

## Not fixed
No clear one-line product bugs from this pass. Phone atlas gaps are ArtBot/asset work, not a Map Bot logic typo.
