# LifeCraft cold-load profile: after-desktop (20261022-205813)

`/workspace/lifecraft/web-mapbot` @ `03c96d8bd fix(r8): compileAsync only with KHR_parallel_shader_compile (blocking compile cr`, spot lee_ridge; zoom-at=ready

| run | fcp | shell | tile1 | streets2d | flat | gl_import | gl_mod | gl_frame1 | gl_full | gl_roads | gl_houses | spr_manifest | avatar_cls | spr_player | gl_avatar | playable | spritesIdle | dataReady | settled (last tex) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| desktop-cold | 424 | 252 | 597 |  |  | 451 | 1561 | 1561 | 1561 | 1561 | 1561 | 1706 | 1561 | 1810 | 6071 | 6071 |  | 3538 | 105 tex |

| run | requests | KB on wire | long tasks n / total ms / max | long ms before playable | shader compile+link+param ms (n) | tex upload ms (n) | texMB | draw calls | errors |
|---|---|---|---|---|---|---|---|---|---|
| desktop-cold | 679 | 25819.3 | 17 / 10753 / 2621 | 3812 | 14 (39) | 682 (123) | 124.9 | 41 |  |

### desktop-cold: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| terrain | 25 | 14640.1 | 0 | 0 | 0 | 9.49 |
| images-other | 24 | 3204.3 | 0 | 8 | 0 | 6.32 |
| sprite-atlases | 130 | 2700.3 | 0 | 0 | 0 | 13.79 |
| art3d | 33 | 2415.8 | 0 | 0 | 0 | 11.49 |
| osm-raster-tiles | 42 | 1044.0 | 0 | 0 | 0 | 0.69 |
| osm-data | 9 | 858.8 | 0 | 0 | 0 | 2.02 |
| js | 26 | 497.7 | 0 | 0 | 0 | 1.29 |
| sprite-json | 361 | 355.0 | 0 | 0 | 0 | 16.53 |
| fonts | 3 | 58.4 | 0 | 0 | 0 | 0.67 |
| css | 3 | 39.4 | 0 | 0 | 0 | 0.1 |
| json-other | 4 | 3.5 | 0 | 0 | 0 | 3.47 |
| other | 1 | 2.0 | 0 | 0 | 0 | 0.04 |

Biggest texture uploads (start ms, ms, size, src): 9983/117ms 1024x1024 terrain/cracked_asphalt_sidewalk/normal.webp; 9875/95ms 1024x1024 terrain/dead_grass/normal.webp; 10138/70ms 1024x1024 terrain/cobblestone/normal.webp; 4658/38ms 1024x1024 overlays/lucifer/decal_ember_cracks.webp; 10101/37ms 1024x1024 terrain/cobblestone/albedo.webp; 9847/28ms 1024x1024 terrain/dead_grass/albedo.webp; 4696/27ms 1024x1024 overlays/lucifer/decal_brimstone.webp; 9824/23ms 1024x1024 terrain/snow_dusting/albedo.webp

Longest tasks (start ms, ms): 13643:2621, 4327:1467, 11318:1461, 1902:1460, 8804:898, 10261:877, 9789:469, 7128:271, 1288:260, 5814:253
First builds: ['first:20', 'full:23', 'ver:17', 'ver:21', 'ver:17', 'ver:26', 'ver:18', 'ver:17']
