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

## Follow-up 2026-10-19/20: phone/frames.json 404s (Lily batch item 1). Decision: left for Map Bot

- **Cause.** `sprites25d.js` `loadBillboard` asks every view for `views/<v>/phone/frames.json` when `S.phone` is set. A root-only sheet with no views block also gets `<dir>/phone/frames.json`. The disk audit on qa 626c57338 found no phone atlas on any of the 32 root-only entries: 5 chests, 11 haunts, 6 fx and 10 props (gravel_road_*, hay_bale, pumpjack, …). The 2 ravens have the same problem: their only view is a `mirror_of`, so they also fall through to the root probe. Every phone session therefore makes about 34 requests that 404.
- **A tiny QA-side fix exists.** All of these entries keep `maps.albedo` at the root (`atlas_albedo.webp`). Every single-view sheet that does have a phone atlas (the 13 trees) keeps it under `views/<v>/`. So probing only when the albedo regex matches would remove the root-probe 404s without regressing trees.
- **Why it isn't committed on qa.** Map Bot already committed a fix to the same lines: **origin/mapbot e2a947c8e** (2026-10-19 11:51 MDT), "request phone/frames.json only where declared (manifest phone/phone_kb, root frames phone, player/npcs)". It has been run through Map Bot's guarded sprites/haunts/map3d/e2e-map chain. A second edit to `sprites25d.js:87–94` on qa would conflict when master merges mapbot, and it would add nothing. Lily's rule is also not to merge mapbot ourselves. **Action: merge e2a947c8e into master. After it lands, the 404s should be gone.** The 404s still reproduced on qa during the chest-size runs (haunts/*, chests/mimic), as expected.

## Follow-up: chest on-map size at Lee Ridge, Pixel 7 (Lily batch item 2)

Setup: Pixel 7 at 412×915 CSS px (screens are 1082×2202), on the local qa tree with OSM fixtures and the GPS fixed at Lee Ridge. Script: `tools/qa-dev3/chest_size.py`, run via `e2e_guard.py --out chest-size6`, verdict PASS. Raw numbers are in `qa-shots/chest-size/measure.json`. All px below are CSS px.

| View | Chest (marker / sprite) | Nearby building | Ratio |
|---|---|---|---|
| Top-down z16 (DOM map, `.field-cache` art) | 20.7 × 19.8 px ("Way chest") | house footprint next to it, 1.8 px away: 9.3 × 10.2 px. Others 14–20 px wide | chest ≈ 1–2× a house |
| Top-down z17 | 41.4 × 39.6 px ("Bone casket") | house 12 px away: 22.3 × 17.2 px. Others 18–22 px | chest ≈ 2× a house |
| Third-person z19.5 (standing 9 m S, 2.2 m E of the chest; chest 12.8 m from camera target) | projected 1.1 m frame = 57.3 × 49.6 px. **Visible chest ≈ 10–14 px** (crop) | cottage_stone_w 36 m behind it: frame 198 px tall, visible house ~250 px in shot. A house_w 26 m away: frame 665 px | at the same depth, 52 px/m → a 6–8 m house ≈ 310–420 px vs ≈ 25 px for the chest's art box |

Screens: `qa-shots/chest-size/topdown-z16.jpg`, `topdown-z17.jpg`, `third-0-9m.jpg` (and `third-0-9m-crop.jpg`, chest boxed in pink), `third-1-9m.jpg`.

**Verdict.**
- **Top-down: fine.** Chests read as icons, 1–2× a house footprint.
- **Third-person: still too small.** The chest is a ~10–14 px dark lump at 13 m, below the avatar's knee line. The house behind it is ~20× taller. No label shows in the third-0-9m shot. In an earlier run, standing straight behind the chest, the avatar covered it completely; only the "COMMON CHEST" tap label showed.
  - The ArtBot chest sheet fills only 43 % of its frame height (69/160 px) and 49 % of its width. So the r7b `want` of 1.1 m gives a visible chest of only ~0.47 m.
  - Suggested fix (Map Bot, `worldfx.js buildChest`): size on the visible art, not the frame. Use want ≈ 2.4–2.6 m of frame to get ~1.1 m of visible chest, or crop the sheet.
- **Check also:** at measure time `o.sp` was unset on the chest record (`frameH_m` null in measure.json). The shape on screen looks more like the fallback box/GLB than the ArtBot billboard. Map Bot should confirm which path draws phone chests. The `chests/*` `phone/frames.json` 404 (item 1) could delay the sprite.
