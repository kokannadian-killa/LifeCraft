# Artbot2 status (2026-10-18, MDT)
Branch artbot2 (worktree /workspace/lifecraft/web-artbot2), off origin/master f6a68f6. Local PNG masters live in art-drop/; the repo copy is in art-drop/artbot2/ as webp (LUTs stay PNG).

## 1. Demon overlays: done
art-drop/overlays/{lucifer,beelzebub,leviathan,asmodeus}/
- lut_32.png: 1024x32 strip, x=b*32+r, y=g
- fog_sky.json
- overlay.json (min_level 1/25/50/75)
- decal_*.png at 1024 px, plus phone/ at 512 px: ember cracks + brimstone, fly swarms + rot puddles, brine pools + barnacles, velvet petals + gilded chains
- overlays/index.json: pick the highest min_level <= player level

## 2. NPC/avatar views
- Moss/Warden 34 and back views: SKIPPED per ArtBot (already done).
- avatar back fix: art-drop/npc-views/avatar/back/ (frames.json, m_per_px, phone/). Shadows are lifted with gamma 0.72 and a warm rim light is added; the normal and emissive maps are copied unchanged.

## 3. Haunt FX: done (additive:true)
art-drop/haunt-fx/
- red_eyes: 8x2, 128 px cells, blink loop
- dust_gust: 8x2, 256 px cells
- ghost_wagon: 4x2 cells, a spectral version of the cart_broken model with flicker and a mist trail, no horse. It is a candidate replacement and does NOT overwrite sprites/haunts/ghost_wagon.

## 4. Terrain-extra: done
art-drop/terrain-extra/
- fence_weathered, hedge_dead, bark_dead: albedo + normal at 1024 px, phone/ at 512 px
- manifest.json with tile_m

## 5. Props and trees (Lily): done, v1
assets/sprites/props/ (new names only; v19 props untouched):
- fence_picket_rot, fence_rail_split, fence_iron_cemetery
- lamp_post_gaslamp, well_stone, market_stall_tattered, cart_broken, barrels_rotten
- gravestone_rounded/cross/broken
- hedge_dead, hedge_overgrown
- mailbox_rusted, power_pole_wires, stop_sign_gothic (ARRÊT/STOP)

assets/sprites/trees/: spruce_live_1, poplar_live_1, birch_live_1 (sway 6f)

Format:
- Views are front/34/side/back (trees front only), with size_m, height_m, pivot_px = base centre, m_per_px, emissive, and phone/ at 50%.
- Entries are in manifest.json "entries", plus a "props" index key (pending ArtBot).
- Builder: src/build25d_props.py. Packer: src/pack_ab2.py.

Not checked in a three.js scene yet. Market goods and the trees are still simple.

## v3 polish (2026-10-18 ~9:30 PM MDT)
- **red_eyes:** 16 frames, 8x2 grid of 128 px cells. Four eye pairs with bright cores and bloom, staggered blinks, and a faint red fog wisp.
- **dust_gust:** 16 frames, 8x2 grid of 256 px cells. A dense rolling dust sheet with ash flecks and ember sparks.
- **ghost_wagon:** rebuilt from a Blender model (kind ghost_wagon in src/build25d_props.py) of a spectral wagon pulled by a skeletal horse. 4x2 grid, tight crop, with flicker and a three-layer mist trail.
- All three haunt FX are additive. Contact sheet over dark fog grey: _contact/haunt_fx_v3.png.
- **Props:**
  - pitted cast iron and rust materials
  - grime and moss skirts at the base of stone and wood (the moss caps on top read as plates, so I disabled them)
  - market stall goods: produce heaps, crates, sacks, hanging herbs, jars, a lantern
  - trees: 40-46 smaller, darker foliage clumps instead of 12-16
  - Same names, schema and phone atlases as before.
- **Contact sheets:** _contact/props_v3.png and _contact/props_v3_detail.png.
- **Still weak:**
  - The props are still simple geometric models.
  - The market stall awning reads as a flat board.
  - The ghost wagon body is brighter than the horse.
  - Nothing has been checked in a three.js scene.

## v4: in-scene test + shape pass (2026-10-18 ~10:30 PM MDT)
- **Test page:** tools/artbot2/scene.html loads the props and trees through the real sprites25d.js and manifest.json. It also loads the haunt FX from art-drop/artbot2 and applies each overlay's fog, sky, ambient/rim light and decals. tools/artbot2/shoot.py takes the Playwright screenshots; it expects a static server on 127.0.0.1:47311 at the worktree root (port 8791 is taken by the sandbox tunnel).
- **Screenshots** (_contact/):
  - props for all four overlays: scene_v4_<overlay>_props.png
  - haunt FX for lucifer and leviathan: scene_v4_<overlay>_fx.png
  - phone atlases: scene_v4_lucifer_props_phone.png
  - No 404s or console errors.
- **Fixed: scale.** sprites25d.js scales the whole cell to height_m, but my entries had the object height, so the props would have rendered too small. height_m is now the cell height (cell_h * m_per_px); the object height moved to object_height_m. I fixed the haunt FX frames.json the same way: ghost_wagon 2.2 -> 3.02, dust_gust 3 -> 4.
- **Fixed: tree phone atlases.** Single-view trees dropped `views`, so phone/ was never loaded. Root frames.json now always lists views.
- **Awning:** the market stall now has a draped, sagging cloth awning with a ragged hem, tears, moth holes and hanging strips.
- **Shape pass:** bevels on all hard edges, warped wood (subsurf + clouds displace) and chipped stone (voronoi displace). Names, schema and file sizes are unchanged (about 10-25 KB per view).
- **Contact sheets** (_contact/):
  - props_v4.png and props_v4_detail.png
  - haunt_fx_v4.png: the FX art is the same as v3; only height_m changed.
- **Still weak:**
  - The live spruce reads as stacked clumps.
  - The LUT colour grade is not applied in the test page (it needs a post-process pass in realm3d).
  - In the test the ember-crack decal is tiled over the whole ground; the game should scatter it at overlay.json's density.
  - The gravestone ground slab dominates its silhouette.

## v5 (2026-10-18 ~10:20 PM MDT)
- Haunt FX added to the runtime manifest:
  - keys: haunts_ab2/red_eyes, haunts_ab2/dust_gust, haunts_ab2/ghost_wagon (additive:true)
  - files: assets/sprites/haunts_ab2/<name>/, with phone/ at 50%
  - Each root frames.json lists views.front (dir "./") so sprites25d.js loads the phone atlases.
  - Checked in tools/artbot2/scene.html via spriteFor('haunts_ab2', name), in hi and phone mode, with no errors.
  - ArtBot's sprites/haunts/ghost_wagon is untouched.
- Market stall awning is now deep red. The paint pass mutes it to a dark maroon.
- Screenshots: _contact/scene_v5_haunts_ab2.png and _contact/scene_v5_haunts_ab2_phone.png

## v6: audit + fixes (2026-10-18 ~11:59 PM MDT)
### Validator
tools/artbot2/validate.py runs from the worktree root and exits 1 on any error. It checks:
- JSON validity and duplicate keys
- that every referenced file exists
- atlas = cell x grid, and clip frames fit the grid
- phone versions exactly 50% (cell, atlas, pivot, m_per_px x2)
- pivot base-centre sanity
- height_m = cell height
- key and path collisions vs origin/master, artbot and origin/mapbot
- overlays: LUT 1024x32, fog JSON, index levels, decal seams
- terrain-extra: seams, plus normal length and +Z

Result now: 0 errors, 0 warnings.

### Bugs found and fixed
- ghost_wagon phone pivot was not 50% (it kept the pre-crop pivot).
- Terrain normals were broken: far too steep (length 0.37-0.79 after encoding, some negative Z).
  - Now proper gradients, wrap-aware.
  - Phone normals are renormalised after downscaling.
  - Normals are stored as lossless webp in the repo.
- fence_weathered albedo had a seam at the tile edge. The plank gap now sits mid-tile.
- Decal and terrain paint, blur and phone downscale were not wrap-aware, which made seams in the phone brimstone decal. Everything is wrap-padded now.
- Validator false positives fixed:
  - seam check uses premultiplied alpha and the mean neighbour difference
  - pivot rule: the pivot is the projected world origin, so deep props legitimately extend below it

### Merges
- The branch was based on stale master f6a68f6. Merging current origin/master (b983371) was clean.
- artbot2 vs artbot and vs origin/mapbot: the only conflict is assets/sprites/manifest.json. It is one JSON file both sides append to; master vs artbot conflicts there too.
- tools/artbot2/merge_manifest.py resolves it by key. Tested on throwaway merges with both branches: valid JSON, no remaining conflicts.

### In-scene test
- 12 Playwright screenshots: 4 overlays props + 2 overlays FX, hi + phone (_contact/scene_v6_*.png).
- All 19 props/trees and all 3 haunt FX load, with zero console errors or 404s.

### Art
- spruce_live_1: drooping branch sprays per whorl instead of clumps.
- Gravestones: the large slab is now a small sunken dark grave mound.
- Market stall awning: saturated deep red.

### Contact sheets
props_v6.png, props_v6_detail.png, tiling_v6.png (decals and terrain tiled 2x2), haunt_fx_v6.png (same FX art as v3).
- Found while testing the resolver: origin/mapbot carries OLDER Artbot2 manifest entries (e.g. gravestone height_m 4.03). merge_manifest.py now always keeps artbot2's Artbot2 entries. After resolving, the artbot, mapbot and master merges all validate 0 errors (HEAD 41cbfba).

## v7: realism pass (2026-10-19 ~4:00 AM MDT)
### Materials
New src/pbr_ab2.py: procedural Cycles materials replace the old flat noise materials.
- **wood:** grain (distorted wave bands), splits along the grain, silvered weathered tones.
- **stone:** mottled, with thin broken voronoi cracks.
- **iron:** dark metal with rust blooms, vertical rust streaks, rust-driven roughness and metalness, and optional peeling paint (used on the stop sign).
- **All of them:** bump, AO crevice darkening, pointiness edge wear, damp dirt gradient toward the base (glossier near the ground), and patchy lichen on up-facing faces.

### Lighting
48 samples (was 16), a soft dark sky fill for AO, and a softer key with a stronger rim.

### Geometry
Rusty nail heads on the picket fence; a chain on the well (replaces the rope).

### Grave mound
Dark damp earth (roughness 0.55) with about 70 sparse dead-grass blades. This applies to all three gravestones.

### Checks
- validate.py: 0 errors, 0 warnings.
- scene.html: 4 overlays props + 2 overlays FX, each in hi + phone (_contact/scene_v7_*.png). All 22 sprites load, with no console errors or 404s.
- Sizes: 392 KB hi and 253 KB phone for all 19 props/trees. That's about the same as v6.

### Contact sheets
props_v7.png, props_v7_detail.png, props_v6_vs_v7.png (v6 and v7 side by side, 3/4 view; front view for trees).

### Still weak
- Barrel tops and the well stone still read a little pale under the camera-key light.
- The lamp post shaft is heavily rusted.
- The live trees and hedges did not get the new materials (they use foliage materials).
- These are still sprite-scale models: fine detail like nails and the chain barely reads at 128 px phone size.

## v8 — 2026-10-18 (live trees/hedges realism, dark damp props, phone-readable details)
- Trees (spruce/poplar/birch _live_1): pbr_ab2 bark (birch white peeling + black lenticels/marks, furrowed poplar, scaly spruce), leaf material with hue/value variation, ~8-11% dead brown clumps, canopy AO (dist .9). Blobs now ico-subdiv4 + clouds+voronoi displace, smooth shaded. 6-frame sway kept.
- Hedges: hedge_overgrown uses leaf PBR (variation + dead patches + AO); hedge_dead = furrowed dead bark twigs + few dead-leaf clumps.
- Barrels: dark damp wood tops (mean 60 vs 71). Well: darker damp stone (mean 70 vs 79), lichen. Lamp post: matte black iron, patchy rust only (new `matte` param on iron; lamp only).
- Nails: bigger (r .022) orange-rust heads + rust stains; well chain 15 thick rust links — both read at phone 50%.
- Validator 0 errors/0 warnings (22 entries); scene check hi+phone 0 errors. Props total 398.8 KB hi / 257.1 KB phone.
- Sheets: _contact/props_v8.png, props_v8_detail.png, props_v7_vs_v8.png, phone_detail_v7_vs_v8.png, scene_v8_*.png.
- Still weak: canopies still read as clumpy blob clusters (no leaf cards), overgrown hedge slightly clay-like, well stone still mid-grey under key light, lamp pole reads dark slate rather than true black after readability lift.

## v9 part 1 — 2026-10-19 (now working for ArtBot; heavy-decrepit pass on the 16 existing props)
- Materials: wood dirtier/darker with more lichen, stone soot + lichen, cast iron/sheet rust much heavier (mottled, not solid orange), stop sign paint more rusted.
- New generic HEAVY DECAY pass in build25d_props.py: snapped uprights with splintered stumps + the broken-off piece lying on the ground (fences/cart), boolean chunks bitten out of stone/barrel/wood (pillar caps, headstones, barrel rims), splinters/stone chips scattered at the base.
- Per prop: picket/cemetery bars more missing + bent; lamp more rust + smashed glass at base; well roof caved in, fallen shingles, dropped bucket; awning more torn + fallen pole; barrels burst staves, loose hoops, dark spill; more dead hedge clumps; mailbox shot through + tilted; power pole snapped/sagging crossarm; stop sign post bent, 13 bullet holes.
- Validator 0/0, scene check hi+phone 0 errors. Sheet: _contact/props_v9_part1.png (v8 34-view vs v9 all views); scene_v9p1_*.png.

## v9 part 2 — 2026-10-19 (16 new heavily-decrepit medieval props, props/)
- New (src/props_v9.py, kinds v9_*): gibbet_rotted, stocks_rotted, wall_collapsed_a/b/c, cart_overturned (new name; cart_broken untouched), haywain_rotted, market_stall_burned (dying embers in emissive), shrine_toppled (one lit candle + coins = warm cue), plague_cart, well_crank_broken, crates_scattered (split coin pouch = warm loot cue), gate_graveyard, bridge_railing_broken, barrels_smashed, lantern_pole_crooked (amber lantern in emissive).
- All have front/34/side/back, size_m, height_m (cell), object_height_m, base-centre pivot_px (v9 footprints re-centred on the origin), m_per_px, emissive, phone/ 50%. Manifest "props" index now 35 items (844.7 KB hi / 538.3 KB phone total).
- Fixes carried in this commit: bhelp.box bakes loc/rot into the mesh, so the part-1 snap step now recentres the origin first (fence_picket_rot, fence_rail_split, cart_broken rebuilt); well_stone ring is now open (no cap over the water).
- Validator 0 errors 0 warnings (38 entries); scene check hi+phone 0 errors. Sheet: _contact/props_v9_part2.png; scene_v9p2_*.png.
- Weak: plague-cart shrouded bodies merge into one lumpy slab; shrine candle flame and coin glints are tiny at phone size; cool fill makes some cut/inner faces read bluish-white (crates, bridge end, well side); burned stall reads more "collapsed" than charred; walls' blocks are clean boxes (no mortar).
- Part 3 note: ArtBot buildings _n/_m/_w = narrow/medium/wide footprint of the same building (e.g. cottage_stone 5.6/7.6/9.6 m wide, seeds 1/2/3).

## v10 part 3 — 2026-10-19 (8 destroyed medieval cottages/farmhouses x _n/_m/_w = 24 buildings; part-2 fixes)
- New buildings/ (src/props_v10.py, kinds v10_*, width arg 6/8/10 m = _n/_m/_w, seeds 1/2/3, matching ArtBot's narrow/medium/wide convention): cottage_burned_out, cottage_thatch_sunken, cottage_stone_gutted, croft_collapsed, longhouse_ruined, farmhouse_burned, farmhouse_stone_ruined, farmhouse_sagging. New names only; ArtBot's buildings untouched.
- Half-collapsed roofs (caved front slopes + slumped roof slabs, bare charred rafters, broken ridges), burned beams + embers, sagging/racked timber frames (farmhouse_sagging upper storey racked over, prop beam), boolean-holed walls, rubble/ash mounds, fallen doors, hanging shutters, soot/damp streaks, one amber surviving window each (emissive).
- Canonical frames.json per building (4 views, size_m, height_m=cell, object_height_m, base-centre pivot, m_per_px, emissive, phone/ 50%); manifest entries only (category buildings, author Artbot2), like ArtBot's.
- Part-2 fixes: plague cart = 3 separate rope-bound shrouded bodies; burned stall properly charred; wall blocks irregular (bevel+displace) on a recessed mortar bed; fill light neutral (was blue) -> all 35 props re-rendered.
- scene.html gained ?set=buildings. Validator 0/0 (62 entries); scene check hi+phone 0 errors. Sheets: _contact/buildings_v10_part3.png, props_v10_part2_fixes.png, scene_v10_*.png.
- Weak: building walls are single slabs (stone texture reads as streaky grime, no coursed stone at 256 px); back views are plain; n/m/w differ mostly by width (same layout); interiors are just a dark ash floor; booleans skip roof shells (holes come from gable hole/slabs only).

## v11 sample — 2026-10-19 (painted-over building: farmhouse_burned_n/_m/_w)
- ArtBot: v10 buildings read as flat blocky renders. Sample fix on farmhouse_burned: 9 free GenerateImage paint-overs (front/34/side x n/m/w) of the Blender renders, target look = New TaskBot modelsheets/buildings_v2 (burned_tavern).
- GenerateImage WORKED; files landed in this bot's store attachments/ under different hashes (not at the reported agent-data path). Sheets + refs + mapping: art-drop/_artbot2/v11/.
- Variants now differ beyond width: _n collapse right + chimney left end; _m collapse left + chimney right; _w front corner blown open to the ground (embers) + chimney mid-back + burned lean-to.
- Cell 384 (was 256) for the painted detail; pivot/m_per_px scaled from the render; back = mirrored painted front (glow removed, slightly darker); emissive = one amber window (+ embers on _w); normals = luminance relief; phone 50%.
- Validator 0/0, scene check hi+phone 0 errors. Sheet: _contact/sample_v11_painted.png (v10 render vs v11 n/m/w vs phone vs buildings_v2 reference).
- Weak: painted views are not strictly consistent with each other (GenerateImage drifts: e.g. _w side shows the chimney at the left gable, _n front has extra thatch); back is a mirror, not a real back; relief normals are approximate; the other 21 v10 buildings are still renders.

## v12 — 2026-10-19 (paint-over rolled out: 7 more building types x _n/_m/_w = 21)
- cottage_burned_out, cottage_thatch_sunken, cottage_stone_gutted, croft_collapsed, longhouse_ruined, farmhouse_stone_ruined, farmhouse_sagging (+ v11 farmhouse_burned = all 8).
- Free GenerateImage only (63 sheets, 0 Pollen). Cell 384, albedo webp q80, phone 50%. Every building is 43-94 KB full / 17-36 KB phone (all 4 views), well under 1 MB.
- Variants now differ beyond width: _n mirrored, _w type-specific lean-to/chimney/breach/rubble/prop beam (props_v10.py v12 block).
- Off-model views rerolled; minor shipped deviations listed in art-drop/_artbot2/v12/README.md.
- Validator 0/0; scene check (scene_v12_*) hi+phone 0 errors. Contact sheet: _contact/buildings_v12_all8.png.
- Tool changes: build25d_props.py tmp dir honours AB2_TMP (scratch out of shared /tmp); pack_ab2.py albedo quality via AB2_QA; paintover_v11.py no longer adds /tmp to sys.path.

## v13 — 2026-10-19 (player necromancer/sorcerer M+F walk + attack; real building backs)
- Scope from ArtBot: Artbot2 takes necromancer, necromancer_f, sorcerer and sorcerer_f only. ArtBot's atlases were checked out from origin/artbot. Only the walk and attack tiles were replaced (all views, full + phone, 3 maps); frames.json, pivot_rule, clips and cells were untouched. No game code patch was needed, because the clips are already supported.
- Necromancer: hunched shambling walk with a dragged leg and the staff as a crutch; the attack is a staff slam with green dark energy (charge, slam, ground ring).
- Sorcerer: upright gliding walk with a swaying coat hem; the attack raises both arms with an orb overhead, then hurls it.
- Tool: src/anim_v13_ab2.py + anim_v13_landmarks.json (cut-out rig over ArtBot's sprite/normal/emissive, fitted to idle frame 0). Atlas bytes are within about 3% of ArtBot's.
- Building backs: all 24 views/back now use New TaskBot's real painted backs (x0.88, relief(-1,1), black emissive); tool src/pack_backs_v13.py.
- Validator 0/0; scene check (scene_v13_*) 0 errors. Sheets: _contact/anims_v13_walk.png, anims_v13_attack.png, buildings_v13_backs.png. Notes: art-drop/_artbot2/v13/README.md.

## v14 — 2026-10-19 (walk fixes, sorcerer lift, croft window, longhouse thatch, back swaps, faces, merge_manifest)
- Necromancer/sorcerer M+F walk tiles 6-13 re-rigged (src/anim_v14_ab2.py). Side overlap vs frame 0: 0.582 / 0.589 / 0.573 / 0.570 (target 0.6 or less).
- Sorcerer M+F midtone lift on the walk and attack tiles.
- croft_collapsed_n/m/w: one faint amber window. longhouse_ruined_n/m/w: sagging, broken thatch on all 4 views, including a new fitted back.
- Backs swapped: cottage_burned_out_w and cottage_stone_gutted_w use _work/*_v1_refit.png; farmhouse_burned_m uses _back_v2.png (src/pack_backs_v14.py).
- Faces: 'right' is confirmed for 34/side. Faces is set on every Artbot2 frames.json (tools/artbot2/add_faces.py).
- merge_manifest.py: merges by key with author ownership and takes --side.
- Validator 0/0; scene check (scene_v14_*) 0 errors. Sheets: _contact/anims_v14_walk.png, _contact/<char>_walk_v14.gif, _contact/buildings_v14.png. Notes: art-drop/_artbot2/v14/README.md.

## v15 — 2026-10-22 (upright necro/sorc walks, feet lock, necromancer_f attack ring, colour grade, .pyc cleanup)
- Base is ArtBot's e52dfb41. The 4 player atlases were already identical to it.
- Walk tiles 6-13 re-baked (src/anim_v15_ab2.py, pipeline src/run_v15.sh):
  - Hips and legs are upright. Legs and hem move by translation; only the spine bends.
  - Necromancer lean is 9.2° max (necromancer_f 8.3°). Sorcerer lean is 1.2° max (sorcerer_f 0.9°).
  - Side overlap vs frame 0: necromancer 0.586, necromancer_f 0.581, sorcerer 0.593, sorcerer_f 0.555.
  - 34 overlap: 0.611 / 0.524 / 0.678 / 0.658.
  - Every walk tile is feet-locked to idle in all views (offset 0-1; the sorcerer side tile 12 float of 13/12 px is fixed).
- necromancer_f attack 25-27: the ground ring is flattened and sits on the ground line, and the body is locked. Offsets went from -2..-4 to 0-1 in all 4 views.
- Colour (src/grade_v15_ab2.py): all tiles of the 4 characters (full + phone) are Lab-matched to the barbarian/assassin/holy_knight midtones and the green cast is removed. Emissive glow and green magic are protected. The v14 sorcerer lift is dropped (attack restored from 1e07a6a).
- git rm of the 2 __pycache__ .pyc files; __pycache__/ added to .gitignore.
- Validator 0/0; scene check (scene_v15_*) 0 errors.
- Sheets: _contact/anims_v15_walk.png, _contact/<char>_walk_v15.gif, _contact/lineup_v15.png.
- Notes: art-drop/_artbot2/v15/README.md.
