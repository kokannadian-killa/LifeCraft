# ArtBot -> Map Bot hand-off: raven v65 (final v65g), 2026-10-23

Branch `raven-v65` (worktree /workspace/lifecraft/web-raven), committed, NOT pushed / not merged (Lily merges to master).

## Paths (repo-relative)
- Sprite: `assets/sprites/ravens/raven_v65/` (manifest entry `ravens/raven_v65`, kb 6225.0)
  - root `frames.json` (shared clip table + notes), `thumb.webp` (perch_idle)
  - `views/<view>/frames.json` + `atlas_albedo.webp` (alpha lives here), `atlas_normal.webp` (camera-space normal, +Y up, OpenGL), `atlas_emissive.webp` (ember eye glint only)
  - `views/<view>/phone/` same files at 96 px cells (50 %); pivots/sizes in that frames.json are already scaled
  - `_png/` lossless masters (not needed at runtime)
- Previews: `assets/previews/v65g_raven_review.jpg`, `v65g_perched_closeup.jpg`, per clip/view GIFs `v65_raven_<clip>_<view>.gif`
- Source: `assets/template3d/raven/` (raven_build/scene/clips/render/pack.py, raven.blend, QA raven_qa.py + raven_qa2.py)

## Views / faces
| view | faces | use |
|---|---|---|
| side | left | 70-115 deg from heading (mirror x for the other side) |
| 34 | left | 30-70 deg (mirror x) |
| front | front | abs(angle) <= 30 |
| back | back | > 150 (115-150 -> use side) |
| below | up | camera > 60 deg below the bird; head toward image-up |
Mirror rule: `mir = faces==="left" ? rel>0 : rel<0`. Full text in `view_rule` / `faces_note`.

## Atlas layout
192x192 cells, 8 cols x 15 rows (1536x2880), 113 frames per view, clip order below; frame k at col k%8, row k//8.

## Clips (identical in every view; `clips[c]` in frames.json)
| clip | start | count | fps | loop | pivot | cell_m = height_m | scale_vs_flight |
|---|---|---|---|---|---|---|---|
| flap | 0 | 16 | 12 | yes | body | 1.24 | 1.0 |
| glide | 16 | 8 | 8 | yes | body | 1.24 | 1.0 |
| bank_left | 24 | 8 | 8 | yes | body | 1.24 | 1.0 |
| bank_right | 32 | 8 | 8 | yes | body | 1.24 | 1.0 |
| takeoff | 40 | 27 | 14 | no | body | 1.24 | 1.0 |
| land | 67 | 16 | 12 | no | body | 1.24 | 1.0 |
| perch_idle | 83 | 12 | 6 | yes | feet | 0.58 | 0.4677 |
| hop | 95 | 10 | 12 | yes | feet | 0.80 | 0.6452 |
| caw | 105 | 8 | 9 | yes | feet | 0.66 | 0.5323 |
- `cell_m`/`height_m` = world metres covered by the square cell for that clip; draw the cell at `cell_m * pixels_per_metre` so the raven keeps one world size across clips. Top-level `cell_m`/`height_m` (1.24) = flight; perched clips override per clip.
- Real bird: figure_height_m 0.62, wingspan_m 1.2.

## Pivots (`clips[c].pivot_px`, cell pixels, full 192 px cells; halve for phone)
- Flight clips: body centre = cell centre [96, 96].
- Perched clips: FEET = measured perch contact (QA1: 0.00 px off for perch_idle/caw, hop <= 0.23 px). Per view:
  - perch_idle: side [79.52,132.9], 34 [91.49,137.1], front [99.5,136.38], back [92.5,121.97], below [99.5,85.48]
  - hop: side [82.75,129.91], 34 [65.4,134.78], front [99.03,134.38], back [92.97,121.61], below [99.03,90.65]
  - caw: side [78.15,130.1], 34 [88.96,133.68], front [98.93,132.43], back [93.07,121.78], below [98.93,83.81]
  - pivot_y is an EDGE coordinate (bottom edge of the contact row). Back/below: the contact is hidden behind the body/tail, the pivot is still the projected contact point.
- hop keeps the feet pivot fixed; the bird rises inside the cell.
- takeoff/land carry `root_offset_m[frame] = [forward, side, up]` metres of the body centre relative to the perch contact: move the sprite along the real path. takeoff frame 0 == perch_idle frame 0 and its last frame chains into flap frame 0; land starts from glide frame 0 and ends on perch_idle frame 0.
- root `views[v].pivot_feet_px` = perch_idle feet pivot per view.

## Legacy
`ravens/raven` and `ravens/raven_circle` are `legacy: true` with legacy_note: "kept for old references; new code should use ravens/raven_v65 (raven_circle ~ raven_v65 view below, clip glide/flap moved along an orbit)". `ravens/raven_flock` is unchanged and not marked legacy.

## Notes
- Normal map camera-space +Y up (OpenGL); alpha in albedo; emissive = ember-red eye glint only (gothic spec, intentional).
- Version history in root frames.json `anim` (v65 ... v65g).
