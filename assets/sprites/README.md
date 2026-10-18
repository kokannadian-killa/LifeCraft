# art/sprites: pre-rendered 2.5D map art (Map Bot list)

Each asset is at `<category>/<name>/` with:
- `frames.json`
- `atlas_albedo.webp` (RGBA, lit)
- `atlas_normal.webp` (camera-space normals, +Y up, +Z toward the camera)
- `atlas_emissive.webp`
- `thumb.webp`
- `_png/` (lossless masters)

`manifest.json` indexes every entry by category and name, with clips, KB, `additive` and `views`.

## frames.json (same as the enemy format)
`{cell:[w,h], cols, rows, atlas:[w,h], pivot_px:[x,y] (ground contact), clips:{name:{start,count,fps,loop}}, maps:{albedo,normal,emissive}, height_m, views?, additive?}`
- Frame i sits at column `i % cols`, row `floor(i / cols)` (rows run top-down, so in three.js `offset.y = 1 - (row+1)/rows`).
- `additive:true`: VFX atlas; draw with AdditiveBlending, with no lighting and no depth write (albedo is the colour on black).
- Views: rendered at 3/4 (camera elevation 35°, yaw 45°, orthographic). Mirror x for the other side unless `views` lists more.
- Atlases are 2048 px or less and phone-light (see the KB in the manifest).
- `billboard_demo/enemy2d.js` plays these directly (`Enemy2D.load(THREE, dir, {height})`).

## Tools
- `tools/spritekit.py`: Blender (Cycles CPU) kit: scene reset, materials, lights, ortho camera, keyframes, render the clips, pack the passes.
- `src/<asset>.py`: one script per asset family: `blender -b -P src/raven.py -- <outdir>` (`SK_SAMPLES`, `SK_CELL` env).
- `tools/pack.py <dir> <cat> <name>`: PNG masters to webp, thumb, manifest entry.
- `tools/preview.py <cat> <png>`: category preview sheet.
- `tools/flock.py`: raven flock burst composited from the fly clip.
- `tools/fx.py`: procedural additive VFX (numpy).
