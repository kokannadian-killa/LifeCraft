# LifeCraft cold-load profile: before-trace (20261022-192517)

`/workspace/lifecraft/web-mapbot` @ `025d10562 QA-MAPBOT-r7: request phone/frames.json only where declared (manifest phone/phon`, spot lee_ridge; zoom-at=ready

| run | fcp | shell | tile1 | streets2d | flat | gl_import | gl_mod | gl_frame1 | gl_full | gl_roads | gl_houses | gl_avatar | playable | dataReady | settled (last tex) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| phone-cold | 1460 | 1437 | 2644 |  |  | 2644 | 9489 | 9489 | 9489 | 9489 | 9489 | 53153 | 53153 | 43104 | 283 tex |
| phone-warm | 8360 | 1172 | 1510 | 1510 | 1510 | 5418 | 8146 | 8146 | 8146 | 8146 | 8146 | 26301 | 26301 | 1511 | 289 tex |

| run | requests | KB on wire | long tasks n / total ms / max | long ms before playable | shader compile+link+param ms (n) | tex upload ms (n) | texMB | draw calls | errors |
|---|---|---|---|---|---|---|---|---|---|
| phone-cold | 1374 | 16281.1 | 92 / 43246 / 2952 | 38072 | 80 (50) | 1342 (292) | 87 | 36 |  |
| phone-warm | 1529 | 13.4 | 40 / 32562 / 4756 | 22035 | 81 (55) | 1437 (318) | 92.1 | 36 |  |

### phone-cold: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| sprite-atlases | 827 | 4547.8 | 0 | 0 | 0 | 51.71 |
| terrain | 25 | 3827.1 | 0 | 0 | 0 | 54.06 |
| images-other | 24 | 2916.8 | 0 | 8 | 0 | 25.42 |
| art3d | 33 | 2415.8 | 0 | 0 | 0 | 53.73 |
| osm-data | 9 | 858.8 | 0 | 0 | 0 | 39.94 |
| osm-raster-tiles | 30 | 762.6 | 0 | 0 | 0 | 2.29 |
| js | 25 | 484.3 | 0 | 0 | 0 | 4.95 |
| sprite-json | 372 | 364.6 | 0 | 11 | 0 | 53.32 |
| fonts | 3 | 58.4 | 0 | 0 | 0 | 2.27 |
| css | 3 | 39.4 | 0 | 0 | 0 | 0.46 |
| json-other | 4 | 3.5 | 0 | 0 | 0 | 16.86 |
| other | 1 | 2.0 | 0 | 0 | 0 | 0.17 |

Biggest texture uploads (start ms, ms, size, src): 32175/135ms 512x512 lucifer/phone/decal_ember_cracks.webp; 32109/65ms 512x512 lucifer/phone/decal_brimstone.webp; 54896/56ms 512x512 dead_grass/phone/normal.webp; 54963/49ms 512x512 cracked_asphalt_sidewalk/phone/normal.webp; 55028/45ms 512x512 cobblestone/phone/normal.webp; 52370/40ms 608x896 back/phone/atlas_albedo.webp; 47800/33ms 600x256 34/phone/atlas_albedo.webp; 31333/31ms 960x160 front/phone/atlas_albedo.webp

Longest tasks (start ms, ms): 56252:2952, 48216:2890, 4992:2771, 40964:1992, 30495:1914, 7828:1643, 15274:1404, 23460:1402, 18876:1218, 32585:1216
First builds: ['first:452', 'full:233', 'ver:249', 'ver:271', 'ver:223', 'ver:314', 'ver:220', 'ver:152']

### phone-warm: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| js | 25 | 7.2 | 0 | 5 | 0 | 6.61 |
| osm-raster-tiles | 60 | 4.7 | 0 | 30 | 0 | 1.98 |
| css | 3 | 1.1 | 0 | 0 | 0 | 0.38 |
| other | 1 | 0.4 | 0 | 0 | 0 | 0.17 |
| fonts | 3 | 0.0 | 0 | 3 | 0 | 0.66 |
| images-other | 24 | 0.0 | 0 | 24 | 0 | 15.17 |
| sprite-atlases | 836 | 0.0 | 0 | 836 | 0 | 31.09 |
| sprite-json | 497 | 0.0 | 0 | 497 | 0 | 31.28 |
| terrain | 25 | 0.0 | 0 | 25 | 0 | 14.06 |
| json-other | 4 | 0.0 | 0 | 4 | 0 | 14.98 |
| art3d | 33 | 0.0 | 0 | 33 | 0 | 12.12 |

Biggest texture uploads (start ms, ms, size, src): 14706/53ms 512x512 dead_grass/phone/normal.webp; 13178/51ms 512x512 art3d/textures/tree_bark_normal.jpg; 14773/51ms 512x512 cracked_asphalt_sidewalk/phone/normal.webp; 26096/43ms 608x896 back/phone/atlas_albedo.webp; 16025/42ms 960x160 front/phone/atlas_albedo.webp; 14635/40ms 512x512 snow_dusting/phone/albedo.webp; 14842/39ms 512x512 cobblestone/phone/normal.webp; 16380/39ms 512x512 lucifer/phone/decal_ember_cracks.webp

Longest tasks (start ms, ms): 18706:4756, 32957:4092, 26770:3639, 15375:3205, 1953:3156, 8436:2355, 6622:1471, 31498:1399, 12479:1224, 37049:699
First builds: ['first:127', 'full:119', 'ver:170', 'first:116', 'first:124', 'full:146', 'ver:119', 'first:94']
