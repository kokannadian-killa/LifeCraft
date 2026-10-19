# Map Bot handoff r5, 2026-10-18 23:30 MDT. Branch mapbot (web-mapbot) is pushed
## Done
- The avatar follows the player's class. mapsprites.js reads className/gender from the save (localStorage "lifecraft.v1.sanctum", read only). It polls every 1.5 s and also listens for `storage` and the optional `lifecraft:classchange` {detail:{className,gender}} event. It looks for manifest player/<slug>_f, then player/<slug> (necromancer, sorcerer, assassin, barbarian, holy_knight), then falls back to the Wanderer (player/avatar). Refinements: stride rate follows ground speed (walk paced for 1.4 m/s, run for 3.2 m/s, clamped), class-tinted fill light, true height_m, tighter contact shadow.
- **No class has avatar art yet.** All 5 classes (male and female) fall back to the Wanderer. ArtBot needs to deliver player/<slug>[_f] with front/34/back views and idle/walk/run clips; once it does, the swap needs no code changes.
- Merged ArtBot v35 (b4049d97). The manifest is the v35 entries plus the artbot2 props/trees.
- Merged artbot2 v5 (54f1e68). Haunts eyes and dust now load from haunts_ab2 (height_m = full frame height). The old art-drop/haunt-fx copies were removed, and ArtBot's ghost_wagon is unchanged.
- Demon overlays: added a LUT colour-grade post pass (one render target plus a fullscreen quad). It turns itself off for 10 s after about 30 frames over 45 ms; `window.__lcLut=false` disables it. Decals are now scattered per 8 m cell at the density in overlay.json (InstancedMesh, 1 draw call each).
- Spawns: cherry-picked TaskBot 5cb03c2f (random points within 8 m of motorway lanes are rejected, via nearestRoad {lanes:true}). The rest of taskbot/spawn-fix was already in mapbot. app.js is untouched.
## Tests (HEAD)
worker 16/16, sprites 19/19, map3d 30/30, buildings25d 11/11, spawns 53/53, haunts 22/22, rural 11/12, e2e-map 114/116.
- rural_qe2_midpoint "scenery built" fails the same way at 2921a84f (pre-existing; the spot sits on the QEII lanes).
- e2e-map "draw calls <= 60" fails, but it was already at 76 at 2921a84f (pre-existing); HEAD is 79–81.
- London 3D switch: it did not crash in my runs (London passed), so there was nothing to fix map-side.
- visual.py --update: all scenes ok, baselines committed.
## Perf gate vs 2dad590: FAIL
The box was busy with the art bots the whole time.
- lee_ridge heap +27..49% also fails at 2921a84f, so it is noise or pre-existing.
- edm_downtown on the full 60 s walk: GL buffers +31% (264) and long tasks +21%. 2921a84f measured 209 buffers and -4% under the same load.
- A short 30 s downtown run gave 199 buffers at HEAD vs 185 at 2921, and lower long tasks.
- This needs a rerun on an idle box. If it holds up, suspects are the v35/ab2 art merges and the decal/LUT geometry.
## Not done
assets/osm has not been rebuilt for f.mw (motorway flag). The bundled fallback tiles lack it until rebuilt with tools/build_osm_fallback.mjs.
