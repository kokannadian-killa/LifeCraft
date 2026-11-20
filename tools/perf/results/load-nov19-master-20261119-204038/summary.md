# LifeCraft cold-load profile: nov19-master (20261119-204038)

`/workspace/lifecraft/taskbot` @ `bbb3be0e tests-haunts: check the whisper right after it is triggered (4 s life; slow evalu`, spot lee_ridge; zoom-at=ready

| run | fcp | shell | tile1 | streets2d | flat | gl_import | gl_mod | gl_frame1 | gl_full | gl_roads | gl_houses | spr_manifest | avatar_cls | spr_player | gl_avatar | playable | spritesIdle | dataReady | settled (last tex) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| phone-cold | 1352 | 1307 | 1995 |  |  | 1492 | 6278 | 6278 | 6278 | 6278 | 6278 | 6692 | 6279 | 8823 | 14048 | 14048 |  | 8823 | 28 tex |
| phone-warm | 2480 | 1721 | 1822 |  |  | 2709 | 5775 | 5775 | 5775 | 5775 | 8409 | 5854 | 5776 | 8409 | 13784 | 13784 |  | 11574 | 99 tex |

| run | requests | KB on wire | long tasks n / total ms / max | long ms before playable | shader compile+link+param ms (n) | tex upload ms (n) | texMB | draw calls | errors |
|---|---|---|---|---|---|---|---|---|---|
| phone-cold | 225 | 6929.8 | 36 / 12547 / 1879 | 9386 | 96 (44) | 231 (37) | 18 | 36 |  |
| phone-warm | 652 | 57.5 | 53 / 23614 / 3650 | 10876 | 43 (40) | 989 (111) | 74.1 | 36 |  |

### phone-cold: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| images-other | 27 | 1787.6 | 0 | 8 | 0 | 9.71 |
| art3d | 19 | 1396.3 | 0 | 0 | 0 | 19.8 |
| sprite-atlases | 55 | 1124.3 | 0 | 0 | 0 | 19.61 |
| terrain | 16 | 925.8 | 0 | 0 | 0 | 18.67 |
| osm-raster-tiles | 30 | 761.7 | 0 | 0 | 0 | 2.32 |
| js | 29 | 531.0 | 0 | 0 | 0 | 3.7 |
| osm-data | 10 | 250.0 | 0 | 0 | 0 | 7.04 |
| fonts | 3 | 58.4 | 0 | 0 | 0 | 2.3 |
| css | 4 | 45.9 | 0 | 0 | 0 | 1.78 |
| sprite-json | 25 | 42.8 | 0 | 0 | 0 | 17.86 |
| json-other | 4 | 3.7 | 0 | 0 | 0 | 9.03 |
| other | 1 | 2.3 | 0 | 0 | 0 | 0.17 |

Biggest texture uploads (start ms, ms, size, src): 10874/48ms 512x512 lucifer/phone/decal_ember_cracks.webp; 12983/37ms 632x896 back/phone/atlas_albedo.webp; 10841/32ms 512x512 lucifer/phone/decal_brimstone.webp; 6392/15ms 245x600 127.0.0.1:34865/assets/npc-moss.webp; 13027/12ms 320x448 back/phone/atlas_normal.webp; 15100/11ms 600x256 front/phone/atlas_albedo.webp; 4723/10ms 256x256 ; 4683/9ms 256x256 

Longest tasks (start ms, ms): 15456:1879, 10552:1345, 3725:1307, 5088:1160, 13215:833, 7156:555, 720:484, 9657:484, 18085:468, 8056:435
First builds: ['first:234', 'full:220', 'ver:99', 'ver:366', 'ver:141', 'ver:129', 'ver:121']

### phone-warm: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| sprite-atlases | 143 | 22.4 | 0 | 140 | 0 | 24.66 |
| sprite-json | 312 | 18.2 | 0 | 282 | 0 | 31.64 |
| js | 29 | 8.7 | 0 | 5 | 0 | 2.97 |
| osm-data | 12 | 4.3 | 0 | 0 | 0 | 10.71 |
| osm-raster-tiles | 43 | 2.1 | 0 | 30 | 0 | 2.27 |
| css | 4 | 1.4 | 0 | 0 | 0 | 2.37 |
| other | 1 | 0.4 | 0 | 0 | 0 | 0.18 |
| fonts | 3 | 0.0 | 0 | 3 | 0 | 0.95 |
| images-other | 25 | 0.0 | 0 | 25 | 0 | 10.94 |
| terrain | 25 | 0.0 | 0 | 25 | 0 | 24.08 |
| json-other | 4 | 0.0 | 0 | 4 | 0 | 10.05 |
| art3d | 33 | 0.0 | 0 | 33 | 0 | 19.76 |

Biggest texture uploads (start ms, ms, size, src): 28621/98ms 512x512 cracked_asphalt_sidewalk/phone/normal.webp; 28742/83ms 512x512 cobblestone/phone/normal.webp; 28498/82ms 512x512 dead_grass/phone/normal.webp; 28847/70ms 512x512 mud_path/phone/normal.webp; 12716/62ms 512x512 lucifer/phone/decal_ember_cracks.webp; 12527/61ms 632x896 back/phone/atlas_albedo.webp; 19870/34ms 512x512 art3d/textures/dead_grass_normal.jpg; 28465/33ms 512x512 dead_grass/phone/albedo.webp

Longest tasks (start ms, ms): 25453:3650, 29104:2062, 19808:1969, 12124:1640, 2980:1410, 4417:1315, 18212:986, 6948:822, 770:734, 16818:686
First builds: ['first:100', 'full:28', 'ver:165', 'ver:130', 'ver:74', 'ver:144', 'ver:87', 'ver:180']
