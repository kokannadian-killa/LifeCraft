# LifeCraft cold-load profile: r8b-phone (20261022-223745)

`/workspace/lifecraft/web-mapbot` @ `2afcfdc4b r8b: flock size capped by draw budget (60, 2 held back); tools/perf/ravens_gif.p`, spot lee_ridge; zoom-at=ready

| run | fcp | shell | tile1 | streets2d | flat | gl_import | gl_mod | gl_frame1 | gl_full | gl_roads | gl_houses | spr_manifest | avatar_cls | spr_player | gl_avatar | playable | spritesIdle | dataReady | settled (last tex) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| phone-cold | 1340 | 1252 | 1985 |  |  | 1798 | 5314 | 5314 | 5314 | 5315 | 5315 | 5378 | 5315 | 12360 | 20253 | 20253 |  | 15103 | 24 tex |

| run | requests | KB on wire | long tasks n / total ms / max | long ms before playable | shader compile+link+param ms (n) | tex upload ms (n) | texMB | draw calls | errors |
|---|---|---|---|---|---|---|---|---|---|
| phone-cold | 204 | 8202.5 | 56 / 21339 / 4007 | 15577 | 85 (41) | 300 (34) | 16.7 | 35 |  |

### phone-cold: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| images-other | 24 | 2916.8 | 0 | 8 | 0 | 15.77 |
| art3d | 23 | 1432.9 | 0 | 0 | 0 | 26.81 |
| osm-data | 9 | 858.8 | 0 | 0 | 0 | 11.47 |
| sprite-atlases | 46 | 848.0 | 0 | 0 | 0 | 22.42 |
| osm-raster-tiles | 30 | 762.8 | 0 | 0 | 0 | 2.22 |
| terrain | 12 | 736.2 | 0 | 0 | 0 | 13.16 |
| js | 27 | 507.5 | 0 | 0 | 0 | 4.0 |
| fonts | 3 | 58.4 | 0 | 0 | 0 | 2.23 |
| css | 3 | 39.4 | 0 | 0 | 0 | 0.45 |
| sprite-json | 20 | 36.2 | 0 | 0 | 0 | 20.49 |
| json-other | 4 | 3.5 | 0 | 0 | 0 | 12.88 |
| other | 1 | 2.0 | 0 | 0 | 0 | 0.18 |

Biggest texture uploads (start ms, ms, size, src): 19827/78ms 632x896 back/phone/atlas_albedo.webp; 16981/35ms 512x512 lucifer/phone/decal_brimstone.webp; 17017/35ms 512x512 lucifer/phone/decal_ember_cracks.webp; 19918/21ms 320x448 back/phone/atlas_normal.webp; 17765/20ms 632x896 ; 4855/19ms 256x256 ; 4932/17ms 128x128 ; 4954/13ms 128x128 

Longest tasks (start ms, ms): 22180:4007, 17723:1482, 4026:1201, 13456:977, 7565:932, 6141:887, 15376:806, 10303:784, 19421:745, 12780:643
First builds: ['first:250', 'full:112', 'ver:184', 'ver:132', 'ver:381', 'ver:255', 'ver:193', 'ver:431']
