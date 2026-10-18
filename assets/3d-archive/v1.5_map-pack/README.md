# LifeCraft map pack (512 px, three.js/phone-ready)
Rebuild: `/workspace/lifecraft/.artvenv/bin/python /workspace/lifecraft/art/build.py` (run from art/). Albedo .jpg (alpha decals .webp), normal .jpg (OpenGL +Y), roughness .jpg. RepeatWrapping, texture.repeat = surface_metres / tile_m; albedo SRGB, normal/roughness linear.

| texture | use | tile (m) | files | KB |
|---|---|---|---|---|
| cobblestone | roads | 2.0 | cobblestone_albedo.jpg, cobblestone_normal.jpg, cobblestone_roughness.jpg | 185 |
| dirt_path | footpaths/tracks | 2.0 | dirt_path_albedo.jpg, dirt_path_normal.jpg, dirt_path_roughness.jpg | 217 |
| dead_grass | parks, default ground | 3.0 | dead_grass_albedo.jpg, dead_grass_normal.jpg, dead_grass_roughness.jpg | 220 |
| marsh_water | water/wetland | 4.0 | marsh_water_albedo.jpg, marsh_water_normal.jpg, marsh_water_roughness.jpg | 86 |
| plank_wall | cottage walls | 2.0 | plank_wall_albedo.jpg, plank_wall_normal.jpg, plank_wall_roughness.jpg | 114 |
| mossy_stone_wall | stone buildings, walls | 2.0 | mossy_stone_wall_albedo.jpg, mossy_stone_wall_normal.jpg, mossy_stone_wall_roughness.jpg | 181 |
| cracked_plaster | cottage walls alt | 2.0 | cracked_plaster_albedo.jpg, cracked_plaster_normal.jpg, cracked_plaster_roughness.jpg | 232 |
| shingle_roof | roofs | 2.0 | shingle_roof_albedo.jpg, shingle_roof_normal.jpg, shingle_roof_roughness.jpg | 178 |
| thatch_roof | roofs alt | 2.0 | thatch_roof_albedo.jpg, thatch_roof_normal.jpg, thatch_roof_roughness.jpg | 216 |
| tree_bark | tree trunks | 1.0 | tree_bark_albedo.jpg, tree_bark_normal.jpg, tree_bark_roughness.jpg | 200 |
| hedge | hedges | 1.5 | hedge_albedo.jpg, hedge_normal.jpg, hedge_roughness.jpg | 232 |
| wood_door | door decal 1x2 m (non-tiling) | 1.0 | wood_door_albedo.jpg, wood_door_normal.jpg, wood_door_roughness.jpg | 87 |
| window_boarded | alpha window decal ~1x1.2 m | 1.0 | window_boarded_albedo.webp, window_boarded_normal.jpg, window_boarded_roughness.jpg | 36 |
| window_candlelit | alpha window decal, warm emissive accent | 1.0 | window_candlelit_albedo.webp, window_candlelit_normal.jpg, window_candlelit_roughness.jpg | 22 |
| picket_fence | alpha fence card, tiles horizontally | 2.0 | picket_fence_albedo.webp, picket_fence_normal.jpg, picket_fence_roughness.jpg | 251 |
| tree_card_1 | alpha dead tree billboard ~6 m | 6.0 | tree_card_1_albedo.webp | 21 |
| tree_card_2 | alpha dead tree billboard ~6 m | 6.0 | tree_card_2_albedo.webp | 18 |
| tree_card_3 | alpha dead tree billboard ~6 m | 6.0 | tree_card_3_albedo.webp | 28 |

| prop (GLB, Y-up, metres, origin at base, UV-textured, embedded 160 px textures) | size x/y/z (m) | KB |
|---|---|---|
| props/gravestone.glb | 0.6 / 1.09 / 0.15 | 54.3 |
| props/lantern_post.glb | 0.74 / 3.0 / 0.25 | 47.6 |
| props/well.glb | 2.2 / 2.6 / 1.95 | 123.2 |
| props/cart.glb | 3.3 / 0.88 / 1.18 | 46.5 |
| props/barrel.glb | 0.68 / 0.9 / 0.65 | 88.8 |

preview.png: contact sheet of all textures. manifest.json: machine-readable version.