# template2d: 2.5D enemy pipeline (concept image to a lit, animated billboard)

One command: `./make_enemy.sh specs/bone_file_grunt.json` (or `./make_enemy.sh specs/`), about 5 s per enemy on CPU.
Output goes to `art/hordes2d/<horde>/<role>/`.

## Spec (JSON)
| key | meaning |
|---|---|
| horde, creature, name, height_m | ids: creature is the role (grunt, caster, skirmisher, elite); height in metres for the billboard |
| concept | source image on a flat background (black page or grey studio sheet; the background is estimated from the border) |
| bbox | [l,t,r,b] crop in the concept (take it from New TaskBot's `art-drop/modelsheets/<horde>/MAPPING.md`) |
| seams | `{"left":x,"right":x}` = approximate x where a neighbouring figure overlaps; a min-alpha seam is cut near it |
| close, max_hole | silhouette solidity (raise them for dark armour on a black page, e.g. 14 / 40000) |
| island_frac | drop detached bits smaller than this fraction of the main body |
| mist_fade | bottom fraction faded out (concepts are cropped at the waist, so the game hides it in ground mist) |
| head_r, waist | puppet rig: head radius (fraction of height, centred on the glowing eyes) and waist line (fraction) |
| upscale, max_h, cell_h, webp_q | quality/size knobs (defaults 2, 1024, 256, 72) |
| views | optional per-angle sheets `{front,34,side,back: path}`; they are recorded in info.json when they exist (see below) |

## Steps (make_enemy.py)
1. **Cutout** (`cutout.py`): solid core (threshold, closing, small-hole fill, island removal) plus a soft smoothstep fringe so rags and smoke stay wispy; seams split overlapping figures (`split_concept.py`, a DP min-cost path).
2. **Upscale**: Lanczos ×2 + unsharp mask (no Real-ESRGAN or waifu2x binary offline; drop one into `cutout.upscale` if available).
3. **Maps**: depth = sqrt distance-transform volume + luminance relief (height-from-luminance fallback, no MiDaS offline); normal from the depth gradient (OpenGL +Y); emissive = red-glow mask (eyes, souls); rim mask.
4. **Puppet**: head disc around the eye glow, plus upper and lower layers split at the waist. The area under the head is inpainted by nearest-colour fill + blur, so the head can move without a hole. Saved as `layers/*.png` + `rig.json` (offsets, pivots, draw order) for an in-engine cutout rig.
5. **Animation** (cutout transforms baked to an atlas): idle (breathing, head bob), walk (bob/sway), attack (wind-up, lunge, recover), hit (flinch + white flash), death (sinks, then noise dissolve from the feet up with an ember rim and bone-dust motes). Each clip is baked into three matched atlases (`atlas_albedo/normal/emissive.webp`, 8 columns) + `frames.json` (cell, clips with start/count/fps/loop, pivot = feet).
6. `sheet.png` contact sheet, `thumb.webp`, `info.json` (manifest entry).

## In three.js
`art/billboard_demo/enemy2d.js` → `Enemy2D.load(THREE, dir, {height})`, `.play('attack', onEnd)`, `.update(dt, camera)`. It uses MeshStandardMaterial (map, normalMap, emissiveMap, alphaTest), so scene lights, fog and shadows apply; customDepthMaterial casts shadows in the sprite's shape; Y-axis billboard.
Demo: serve `art/` over HTTP and open `billboard_demo/index.html` (`?clip=death`, `?shot&t=N` for a deterministic screenshot). Headless render: `node shot.mjs <url> out.png` (playwright-core in /workspace/lifecraft/.pw, swiftshader).

## New enemy from a concept
1. Put the concept in `web/assets/` or `art-drop/`; read off its bbox (or use MAPPING.md).
2. Copy a spec, then edit bbox, seams, height and the head/waist values.
3. Run `./make_enemy.sh specs/x.json` and open `sheet.png`. If the body has holes, raise close/max_hole; if neighbour bits leak in, move the seams or raise island_frac.
4. **Critique step:** put `sprite.png` next to the concept crop and check the silhouette, the eye glow and anything missing, then re-run.

## Per-angle views
If `art-drop/modelsheets/<horde>/<role>_<view>.png` sheets that are faithful to the concept appear, add them under `views`. Run each view as its own spec (bbox = the full sheet) and the game picks the atlas by camera angle (front, 3/4, side, back; mirror for the other side). The Bone File generated views were judged inaccurate (MAPPING.md), so they are NOT used; only the concept crops are.

## v8 additions (Footman)
- `angle_views`: `{front:{src,bbox?,weapon_poly,weapon_pivot,body_x}, back:{src}, 34:{src}}`. Each view is built into `views/<v>/` with its own atlases and frames.json. The root `frames.json` lists the `views`, and `enemy2d.js` switches by camera angle (within 60° of facing = front, 60–120° = 34 mirrored, beyond 120° = back; it falls back to the nearest view).
- `weapon_poly`/`weapon_pivot` (source px): the weapon arm becomes its own puppet layer, drawn on top and rotated about the shoulder. Attack = wind-up, scythe arc, recover. The gap is filled only inside the body outline.
- `palette_from`: re-tones line-art model sheets to the concept's colours (luminance histogram match + colour LUT sampled from the concept crop); `lift` brightens.
- Reward cues (`reward`: true by default, per style.json motivation_rule): warm hit flash with gold edge and impact sparks; death = gold-rim dissolve, sparkle ring, rising soul orb and a loot glint; demo has a warm god-ray, a gold spot light and a loot gem.
- Phone size: `cell_h`, `webp_q`, `alpha_q`, `aux_scale` (half-res normal/emissive), `normal_q`, `emissive_q`, all also settable per view. `info.json.atlas_total_kb` reports the result.
- Demo: `billboard_demo/footman.html` (`?cam=close|back&clip=...&shot&t=N`).
- v7 is kept at `art/hordes2d/_archive/v7/` and `art/template2d/_archive/v7/`.

## v8.1 colour transfer (`colortx.py`, spec key `color_transfer` + per-view `regions`)
Each region pairs a polygon on the model sheet with a box on the concept crop (head→skull, torso/legs→armour, weapon/staff→blade). For each region:
1. Sample the concept's lit surface, leaving out the black background and the red eyes.
2. Quilt concept patches over the region (patch-based texture transfer).
3. Match the L histogram and the a/b mean and standard deviation to the concept.
4. Multiply by the ink lines, cavity AO and a form light taken from the silhouette volume.
5. Apply a final monotone L curve onto a mix of the concept's full region (deep blacks) and its lit surface (`dark_mix`).

`views/<v>/color_report.json` stores the LAB mean and standard deviation per region for the concept and the sprite. Gold is now used only in the reward FX.

## v8.2 readability lift (`readability.py`, on by default; spec key `readability`, `{"off":true}` disables it)
- `mid_lift` 11: raises L in shadows and midtones, fading out by L 70.
- `crevice_open` .35: opens broad black masses; thin ink lines keep the deepest blacks.
- `bone_boost` 8: extra L on low-chroma (bone) pixels.
- `rim` .2 / `rim_px` 2: subtle cool edge tint in the albedo.
- `emissive_rim` .5: cool edge glow in the emissive map, so the silhouette separates even in dark scenes.

Hue and palette are unchanged. The eyes are untouched.

Model-sheet sources are now snapshotted in `template2d/sources/<horde>/`, so later edits upstream don't change builds.
