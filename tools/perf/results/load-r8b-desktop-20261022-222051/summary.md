# LifeCraft cold-load profile: r8b-desktop (20261022-222051)

`/workspace/lifecraft/web-mapbot` @ `becb322ef r8b: raven flock prep (ravens3d.js): Catmull-Rom loops, turn-rate banking, flap/`, spot lee_ridge; zoom-at=ready

| run | fcp | shell | tile1 | streets2d | flat | gl_import | gl_mod | gl_frame1 | gl_full | gl_roads | gl_houses | spr_manifest | avatar_cls | spr_player | gl_avatar | playable | spritesIdle | dataReady | settled (last tex) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| desktop-cold | 860 | 386 | 775 |  |  | 1046 | 2360 | 2360 | 2360 | 2360 | 2360 | 2557 | 2360 | 31242 | 38209 | 38209 |  | 32359 | 66 tex |

| run | requests | KB on wire | long tasks n / total ms / max | long ms before playable | shader compile+link+param ms (n) | tex upload ms (n) | texMB | draw calls | errors |
|---|---|---|---|---|---|---|---|---|---|
| desktop-cold | 382 | 19213.2 | 26 / 40129 / 16807 | 34564 | 25 (39) | 429 (78) | 81.4 | 42 |  |

### desktop-cold: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| terrain | 25 | 8927.9 | 0 | 0 | 0 | 39.86 |
| images-other | 24 | 3204.3 | 0 | 8 | 0 | 33.05 |
| art3d | 33 | 2415.8 | 0 | 0 | 0 | 34.02 |
| sprite-atlases | 125 | 2075.9 | 0 | 0 | 0 | 44.9 |
| osm-raster-tiles | 42 | 1043.7 | 0 | 0 | 0 | 0.81 |
| osm-data | 9 | 858.8 | 0 | 0 | 0 | 31.98 |
| js | 27 | 507.5 | 0 | 0 | 0 | 1.65 |
| sprite-json | 68 | 76.0 | 0 | 0 | 0 | 44.93 |
| fonts | 3 | 58.4 | 0 | 0 | 0 | 0.75 |
| css | 3 | 39.4 | 0 | 0 | 0 | 0.12 |
| json-other | 4 | 3.5 | 0 | 0 | 0 | 31.99 |
| other | 1 | 2.0 | 0 | 0 | 0 | 0.05 |

Biggest texture uploads (start ms, ms, size, src): 34567/62ms 1024x1024 overlays/lucifer/decal_ember_cracks.webp; 34275/41ms 1280x640 chests/chest_common/atlas_albedo.webp; 34316/35ms 1280x640 chests/chest_common/atlas_emissive.webp; 34352/29ms 1280x640 chests/chest_common/atlas_normal.webp; 39583/28ms 1024x896 ravens/raven/atlas_albedo.webp; 34399/27ms 1024x896 ravens/raven/atlas_albedo.webp; 34381/16ms 632x896 back/phone/atlas_albedo.webp; 34629/15ms 1024x1024 overlays/lucifer/decal_brimstone.webp

Longest tasks (start ms, ms): 12842:16807, 2607:9783, 33850:4338, 40085:4264, 38232:1120, 1656:674, 29802:526, 12398:440, 1086:204, 32149:198
First builds: ['first:80', 'full:76', 'ver:24', 'ver:100', 'ver:120', 'ver:41', 'ver:55', 'ver:39']
