# LifeCraft cold-load profile: a1 (20261022-193007)

`/workspace/lifecraft/web-mapbot` @ `025d10562 QA-MAPBOT-r7: request phone/frames.json only where declared (manifest phone/phon`, spot lee_ridge; zoom-at=ready

| run | fcp | shell | tile1 | streets2d | flat | gl_import | gl_mod | gl_frame1 | gl_full | gl_roads | gl_houses | gl_avatar | playable | spritesIdle | dataReady | settled (last tex) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| phone-cold | 3144 | 3337 | 3705 |  |  | 5593 | 16774 | 16775 | 16775 | 16775 | 16775 | 56965 | 56965 |  | 41790 | 153 tex |

| run | requests | KB on wire | long tasks n / total ms / max | long ms before playable | shader compile+link+param ms (n) | tex upload ms (n) | texMB | draw calls | errors |
|---|---|---|---|---|---|---|---|---|---|
| phone-cold | 396 | 14154.5 | 179 / 72674 / 4135 | 51079 | 229 (47) | 3854 (173) | 156.3 | 36 |  |

### phone-cold: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| terrain | 25 | 3827.1 | 0 | 0 | 0 | 83.62 |
| images-other | 24 | 2916.8 | 0 | 8 | 0 | 43.74 |
| sprite-atlases | 119 | 2668.4 | 0 | 0 | 0 | 82.48 |
| art3d | 33 | 2415.8 | 0 | 0 | 0 | 45.49 |
| osm-data | 9 | 858.8 | 0 | 0 | 0 | 35.06 |
| osm-raster-tiles | 30 | 762.7 | 0 | 0 | 0 | 3.36 |
| js | 25 | 486.6 | 0 | 0 | 0 | 9.64 |
| sprite-json | 102 | 115.0 | 0 | 0 | 0 | 87.58 |
| fonts | 3 | 58.4 | 0 | 0 | 0 | 3.39 |
| css | 3 | 39.4 | 0 | 0 | 0 | 0.51 |
| json-other | 4 | 3.5 | 0 | 0 | 0 | 37.15 |
| other | 1 | 2.0 | 0 | 0 | 0 | 0.19 |

Biggest texture uploads (start ms, ms, size, src): 49065/183ms 608x896 side/phone/atlas_albedo.webp; 52882/149ms 1024x896 ravens/raven/atlas_normal.webp; 48927/134ms 608x896 back/phone/atlas_albedo.webp; 86237/126ms 512x512 dead_grass/phone/normal.webp; 43937/125ms 608x896 34/phone/atlas_albedo.webp; 51467/115ms 608x896 back/phone/atlas_albedo.webp; 86523/115ms 512x512 cobblestone/phone/normal.webp; 53031/109ms 1024x896 ravens/raven/atlas_emissive.webp

Longest tasks (start ms, ms): 44673:4135, 52751:3611, 13195:3467, 9657:3371, 23236:2529, 84664:2416, 64915:2288, 72319:2043, 6970:1952, 62249:1600
First builds: ['first:482', 'full:557', 'ver:675', 'ver:254', 'ver:367', 'ver:392', 'ver:258', 'ver:409']
