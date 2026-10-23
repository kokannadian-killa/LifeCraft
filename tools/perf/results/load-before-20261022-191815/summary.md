# LifeCraft cold-load profile: before (20261022-191815)

`/workspace/lifecraft/web-mapbot` @ `025d10562 QA-MAPBOT-r7: request phone/frames.json only where declared (manifest phone/phon`, spot lee_ridge; zoom-at=ready

| run | fcp | shell | tile1 | streets2d | flat | gl_import | gl_mod | gl_frame1 | gl_full | gl_roads | gl_houses | gl_avatar | playable | dataReady | settled (last tex) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| phone-cold | 1204 | 1119 | 1803 |  |  | 1353 | 5993 | 5993 | 5993 | 5993 | 5993 | 42659 | 42660 | 19241 | 63 tex |
| phone-warm | 4824 | 2186 | 2569 | 2332 | 3621 | 3621 | 9997 | 9997 | 9997 | 9997 | 9997 | 65050 | 65050 | 2569 | 85 tex |
| desktop-cold | 2988 | 412 | 764 |  |  | 830 | 2127 | 2127 | 2127 | 2127 | 2127 | 16318 | 16319 | 26339 | 294 tex |
| desktop-warm | 3820 | 365 | 1704 | 390 | 1704 | 1704 | 3501 | 3501 | 3501 | 3501 | 3501 | 24148 | 24148 | 1704 | 301 tex |

| run | requests | KB on wire | long tasks n / total ms / max | long ms before playable | shader compile+link+param ms (n) | tex upload ms (n) | texMB | draw calls | errors |
|---|---|---|---|---|---|---|---|---|---|
| phone-cold | 1990 | 15031.5 | 93 / 27807 / 708 | 23688 | 33 (47) | 329 (72) | 35.9 | 36 |  |
| phone-warm | 2069 | 19291.8 | 85 / 68925 / 10127 | 45602 | 118 (55) | 1733 (251) | 64.7 | 37 |  |
| desktop-cold | 1375 | 29188.1 | 31 / 29697 / 5086 | 10919 | 8 (45) | 1329 (342) | 138.1 | 45 |  |
| desktop-warm | 2087 | 30023.0 | 23 / 42884 / 12375 | 16294 | 27 (60) | 2307 (545) | 144.2 | 43 |  |

### phone-cold: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| sprite-atlases | 1248 | 4540.0 | 0 | 0 | 0 | 44.33 |
| images-other | 24 | 4442.0 | 0 | 0 | 0 | 20.96 |
| terrain | 20 | 1892.3 | 0 | 0 | 0 | 45.59 |
| art3d | 22 | 1395.7 | 0 | 0 | 0 | 20.02 |
| osm-data | 9 | 858.8 | 0 | 0 | 0 | 19.02 |
| osm-raster-tiles | 30 | 762.7 | 0 | 0 | 0 | 2.16 |
| sprite-json | 599 | 552.4 | 0 | 0 | 0 | 50.82 |
| js | 25 | 484.3 | 0 | 0 | 0 | 4.69 |
| fonts | 3 | 58.4 | 0 | 0 | 0 | 2.13 |
| css | 3 | 39.4 | 0 | 0 | 0 | 0.43 |
| json-other | 4 | 3.5 | 0 | 0 | 0 | 10.24 |
| other | 1 | 2.0 | 0 | 0 | 0 | 0.17 |

Biggest texture uploads (start ms, ms, size, src): 21787/46ms 512x512 lucifer/phone/decal_ember_cracks.webp; 41836/39ms 608x896 back/phone/atlas_albedo.webp; 21757/29ms 512x512 lucifer/phone/decal_brimstone.webp; 6760/11ms 245x600 127.0.0.1:44993/assets/npc-moss.png; 37168/11ms 600x256 34/phone/atlas_albedo.webp; 22852/10ms 960x160 front/phone/atlas_albedo.webp; 22879/10ms 960x160 front/phone/atlas_albedo.webp; 22915/10ms 960x160 front/phone/atlas_albedo.webp

Longest tasks (start ms, ms): 20389:708, 41942:698, 5332:648, 23038:645, 4691:640, 22016:627, 14710:590, 30505:586, 26170:564, 27308:550
First builds: ['first:86', 'full:84', 'ver:57', 'ver:128', 'ver:127', 'ver:67', 'ver:81', 'ver:74']

### phone-warm: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| sprite-atlases | 1214 | 6576.4 | 0 | 0 | 0 | 91.22 |
| images-other | 24 | 4442.0 | 0 | 0 | 0 | 29.6 |
| terrain | 25 | 3827.1 | 0 | 0 | 0 | 57.84 |
| art3d | 33 | 2415.8 | 0 | 0 | 0 | 32.11 |
| osm-raster-tiles | 30 | 762.6 | 0 | 0 | 0 | 2.93 |
| sprite-json | 689 | 681.2 | 0 | 0 | 0 | 87.15 |
| js | 25 | 484.3 | 0 | 0 | 0 | 5.54 |
| fonts | 3 | 57.5 | 0 | 0 | 0 | 2.91 |
| css | 3 | 39.4 | 0 | 0 | 0 | 0.62 |
| json-other | 4 | 3.5 | 0 | 0 | 0 | 14.98 |
| other | 1 | 2.0 | 0 | 0 | 0 | 0.18 |

Biggest texture uploads (start ms, ms, size, src): 66125/150ms 512x512 cracked_asphalt_sidewalk/phone/normal.webp; 65997/91ms 512x512 dead_grass/phone/normal.webp; 33298/83ms 512x512 lucifer/phone/decal_brimstone.webp; 33386/79ms 512x512 lucifer/phone/decal_ember_cracks.webp; 65916/79ms 512x512 dead_grass/phone/albedo.webp; 66309/78ms 512x512 cobblestone/phone/normal.webp; 63321/68ms 608x896 back/phone/atlas_albedo.webp; 31300/67ms 512x512 art3d/textures/dead_grass_normal.jpg

Longest tasks (start ms, ms): 85317:10127, 31160:7886, 56996:6508, 13704:5987, 52236:4127, 67291:2992, 79762:2944, 5552:2196, 7748:2024, 77894:1868
First builds: ['first:396', 'full:511', 'ver:458', 'first:154', 'full:186', 'first:339', 'full:280', 'ver:283']

### desktop-cold: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| terrain | 25 | 14640.1 | 0 | 0 | 0 | 18.51 |
| images-other | 24 | 4729.6 | 0 | 0 | 0 | 11.28 |
| sprite-atlases | 827 | 4547.8 | 0 | 0 | 0 | 15.31 |
| art3d | 33 | 2415.8 | 0 | 0 | 0 | 17.26 |
| osm-raster-tiles | 42 | 1043.8 | 0 | 0 | 0 | 0.9 |
| osm-data | 9 | 858.8 | 0 | 0 | 0 | 23.03 |
| js | 25 | 484.3 | 0 | 0 | 0 | 1.68 |
| sprite-json | 361 | 364.6 | 0 | 0 | 0 | 13.03 |
| fonts | 3 | 58.4 | 0 | 0 | 0 | 0.74 |
| css | 3 | 39.4 | 0 | 0 | 0 | 0.13 |
| json-other | 4 | 3.5 | 0 | 0 | 0 | 4.77 |
| other | 1 | 2.0 | 0 | 0 | 0 | 0.05 |

Biggest texture uploads (start ms, ms, size, src): 21097/85ms 1024x1024 terrain/dead_grass/normal.webp; 21233/80ms 1024x1024 terrain/cracked_asphalt_sidewalk/normal.webp; 21039/58ms 1024x1024 terrain/dead_grass/albedo.webp; 13614/52ms 1024x1024 overlays/lucifer/decal_ember_cracks.webp; 21183/48ms 1024x1024 terrain/cracked_asphalt_sidewalk/albedo.webp; 21349/47ms 1024x1024 terrain/cobblestone/normal.webp; 21313/36ms 1024x1024 terrain/cobblestone/albedo.webp; 18567/35ms 1024x896 ravens/raven/atlas_albedo.webp

Longest tasks (start ms, ms): 32507:5086, 22928:3158, 37881:2557, 10191:2516, 18493:2419, 13840:2401, 27831:1891, 20937:1725, 7381:1515, 30716:1014
First builds: ['first:49', 'full:68', 'ver:60', 'ver:54', 'ver:26', 'ver:33', 'ver:37', 'ver:44']

### desktop-warm: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| terrain | 25 | 14640.1 | 0 | 0 | 0 | 25.6 |
| sprite-atlases | 1235 | 5939.0 | 0 | 0 | 0 | 50.84 |
| images-other | 24 | 4729.6 | 0 | 0 | 0 | 17.48 |
| art3d | 33 | 2415.8 | 0 | 0 | 0 | 23.85 |
| osm-raster-tiles | 42 | 1043.6 | 0 | 0 | 0 | 0.8 |
| sprite-json | 674 | 668.1 | 0 | 0 | 0 | 45.19 |
| js | 25 | 484.3 | 0 | 0 | 0 | 2.38 |
| fonts | 3 | 57.6 | 0 | 0 | 0 | 0.79 |
| css | 3 | 39.4 | 0 | 0 | 0 | 0.13 |
| json-other | 4 | 3.5 | 0 | 0 | 0 | 12.02 |
| other | 1 | 2.0 | 0 | 0 | 0 | 0.05 |

Biggest texture uploads (start ms, ms, size, src): 39033/838ms 1024x1024 terrain/cracked_asphalt_sidewalk/albedo.webp; 38831/117ms 1024x1024 terrain/dead_grass/albedo.webp; 39871/92ms 1024x1024 terrain/cracked_asphalt_sidewalk/normal.webp; 38948/83ms 1024x1024 terrain/dead_grass/normal.webp; 18252/58ms 1024x1024 overlays/lucifer/decal_ember_cracks.webp; 39994/57ms 1024x1024 terrain/cobblestone/normal.webp; 38779/52ms 1024x1024 terrain/snow_dusting/albedo.webp; 18310/40ms 1024x1024 overlays/lucifer/decal_brimstone.webp

Longest tasks (start ms, ms): 25101:12375, 3788:6872, 44951:4727, 37609:3931, 19449:3811, 52437:2941, 41546:1515, 16349:1268, 418:1176, 2387:1103
First builds: ['first:77', 'full:155', 'first:39', 'first:47', 'full:76', 'ver:73', 'first:37', 'full:70']
