# LifeCraft cold-load profile: r8b-phone (20261022-221622)

`/workspace/lifecraft/web-mapbot` @ `becb322ef r8b: raven flock prep (ravens3d.js): Catmull-Rom loops, turn-rate banking, flap/`, spot lee_ridge; zoom-at=ready

| run | fcp | shell | tile1 | streets2d | flat | gl_import | gl_mod | gl_frame1 | gl_full | gl_roads | gl_houses | spr_manifest | avatar_cls | spr_player | gl_avatar | playable | spritesIdle | dataReady | settled (last tex) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| phone-cold | 1540 | 1459 | 2062 |  |  | 2069 | 4528 |  |  |  |  | 4532 |  |  |  |  |  |  | None tex |

| run | requests | KB on wire | long tasks n / total ms / max | long ms before playable | shader compile+link+param ms (n) | tex upload ms (n) | texMB | draw calls | errors |
|---|---|---|---|---|---|---|---|---|---|
| phone-cold | 96 | 8664.7 | 54 / 7847 / 516 | 7847 | 0 (0) | 0 (0) | None | None | TimeoutError: Page.wait_for_function: Timeout 240000ms exceeded. |

### phone-cold: bytes by type

| type | n | KB | 304 | cache/SW | failed | last done s |
|---|---|---|---|---|---|---|
| images-other | 23 | 6824.2 | 0 | 0 | 0 | 25.73 |
| osm-raster-tiles | 30 | 762.8 | 0 | 0 | 0 | 2.43 |
| js | 27 | 507.5 | 0 | 0 | 0 | 4.16 |
| osm-data | 4 | 442.1 | 0 | 0 | 0 | 5.11 |
| fonts | 3 | 58.4 | 0 | 0 | 0 | 2.45 |
| css | 3 | 39.4 | 0 | 0 | 0 | 0.46 |
| sprite-json | 1 | 17.1 | 0 | 0 | 0 | 4.0 |
| sprite-atlases | 1 | 9.8 | 0 | 0 | 0 | 3.22 |
| other | 1 | 2.0 | 0 | 0 | 0 | 0.17 |
| json-other | 1 | 1.4 | 0 | 0 | 0 | 4.75 |

Longest tasks (start ms, ms): 779:516, 8177:356, 161283:354, 209284:332, 169286:309, 57283:282, 4214:276, 49283:251, 25282:233, 1674:229
First builds: None
