# LifeCraft cold-load profile: after-phone (20261022-205740)

`/workspace/lifecraft/web-mapbot` @ `03c96d8bd fix(r8): compileAsync only with KHR_parallel_shader_compile (blocking compile cr`, spot lee_ridge; zoom-at=ready

| run | fcp | shell | tile1 | streets2d | flat | gl_import | gl_mod | gl_frame1 | gl_full | gl_roads | gl_houses | spr_manifest | avatar_cls | spr_player | gl_avatar | playable | spritesIdle | dataReady | settled (last tex) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| phone-cold | 1104 | 1042 | 1740 |  |  | 1192 | 4861 | 4861 | 4861 | 4861 | 4861 | 5099 | 4861 | 10131 | 15597 | 15598 |  | 12128 | 28 tex |

| run | requests | KB on wire | long tasks n / total ms / max | long ms before playable | shader compile+link+param ms (n) | tex upload ms (n) | texMB | draw calls | errors |
|---|---|---|---|---|---|---|---|---|---|
| phone-cold | 200 | 6974.3 | 37 / 13739 / 1675 | 10116 | 17 (42) | 250 (37) | 18.1 | 36 |  |

### phone-cold: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| images-other | 24 | 2916.8 | 0 | 8 | 0 | 13.01 |
| sprite-atlases | 46 | 1235.6 | 0 | 0 | 0 | 18.55 |
| osm-data | 9 | 858.8 | 0 | 0 | 0 | 8.47 |
| osm-raster-tiles | 30 | 762.7 | 0 | 0 | 0 | 2.09 |
| terrain | 11 | 563.7 | 0 | 0 | 0 | 19.88 |
| js | 26 | 497.7 | 0 | 0 | 0 | 4.08 |
| fonts | 3 | 58.4 | 0 | 0 | 0 | 2.1 |
| css | 3 | 39.4 | 0 | 0 | 0 | 0.41 |
| sprite-json | 22 | 33.9 | 0 | 0 | 0 | 15.86 |
| json-other | 4 | 3.5 | 0 | 0 | 0 | 10.7 |
| other | 1 | 2.0 | 0 | 0 | 0 | 0.17 |
| art3d | 19 | 1.8 | 0 | 0 | 0 | 18.44 |

Biggest texture uploads (start ms, ms, size, src): 14584/72ms 512x512 lucifer/phone/decal_ember_cracks.webp; 14479/40ms 608x896 back/phone/atlas_albedo.webp; 13108/29ms 512x512 lucifer/phone/decal_brimstone.webp; 14519/17ms 304x448 back/phone/atlas_emissive.webp; 14536/13ms 304x448 back/phone/atlas_normal.webp; 20016/13ms 600x256 34/phone/atlas_albedo.webp; 5075/11ms 245x600 127.0.0.1:39263/assets/npc-moss.png; 4627/10ms 256x256 

Longest tasks (start ms, ms): 16267:1675, 14310:1243, 5250:1043, 12900:888, 11098:785, 4082:750, 7217:740, 18381:711, 7971:698, 8670:615
First builds: ['first:148', 'full:85', 'ver:94', 'ver:199', 'ver:123', 'ver:111', 'ver:108', 'ver:158']
