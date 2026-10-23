# LifeCraft cold-load profile: r8b-desktop (20261022-223715)

`/workspace/lifecraft/web-mapbot` @ `2afcfdc4b r8b: flock size capped by draw budget (60, 2 held back); tools/perf/ravens_gif.p`, spot lee_ridge; zoom-at=ready

| run | fcp | shell | tile1 | streets2d | flat | gl_import | gl_mod | gl_frame1 | gl_full | gl_roads | gl_houses | spr_manifest | avatar_cls | spr_player | gl_avatar | playable | spritesIdle | dataReady | settled (last tex) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| desktop-cold | 448 | 272 | 630 |  |  | 388 | 1624 | 1624 | 1624 | 1624 | 1624 | 1890 | 1624 | 2086 | 7923 | 7923 |  | 4094 | 97 tex |

| run | requests | KB on wire | long tasks n / total ms / max | long ms before playable | shader compile+link+param ms (n) | tex upload ms (n) | texMB | draw calls | errors |
|---|---|---|---|---|---|---|---|---|---|
| desktop-cold | 478 | 25326.3 | 25 / 15305 / 3858 | 5567 | 29 (57) | 614 (133) | 133 | 44 |  |

### desktop-cold: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| terrain | 25 | 14640.1 | 0 | 0 | 0 | 13.91 |
| images-other | 25 | 3204.3 | 0 | 9 | 0 | 6.82 |
| art3d | 33 | 2415.8 | 0 | 0 | 0 | 14.09 |
| sprite-atlases | 125 | 2376.3 | 0 | 0 | 0 | 14.21 |
| osm-raster-tiles | 42 | 1043.7 | 0 | 0 | 0 | 0.7 |
| osm-data | 9 | 858.8 | 0 | 0 | 0 | 2.25 |
| js | 27 | 507.5 | 0 | 0 | 0 | 1.25 |
| sprite-json | 163 | 176.5 | 0 | 1 | 0 | 14.83 |
| fonts | 3 | 58.4 | 0 | 0 | 0 | 0.62 |
| css | 3 | 39.4 | 0 | 0 | 0 | 0.11 |
| json-other | 4 | 3.5 | 0 | 0 | 0 | 2.3 |
| other | 1 | 2.0 | 0 | 0 | 0 | 0.04 |

Biggest texture uploads (start ms, ms, size, src): 14028/52ms 1024x1024 terrain/dead_grass/normal.webp; 5462/48ms 1024x1024 overlays/lucifer/decal_ember_cracks.webp; 14094/47ms 1024x1024 terrain/cracked_asphalt_sidewalk/normal.webp; 14161/37ms 1024x1024 terrain/cobblestone/normal.webp; 5511/35ms 1024x1024 overlays/lucifer/decal_brimstone.webp; 7026/32ms 1024x896 ravens/raven/atlas_albedo.webp; 14000/28ms 1024x1024 terrain/dead_grass/albedo.webp; 13977/23ms 1024x1024 terrain/snow_dusting/albedo.webp

Longest tasks (start ms, ms): 14735:3858, 10942:2457, 8509:1758, 2142:1616, 4214:1198, 6814:1093, 18762:906, 5433:438, 1249:362, 13937:286
First builds: ['first:25', 'full:55', 'ver:27', 'ver:28', 'ver:42', 'ver:45', 'ver:25', 'ver:26']
