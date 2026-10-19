# Artbot2 status (2026-10-18, MDT)
Branch artbot2 (worktree /workspace/lifecraft/web-artbot2), off origin/master f6a68f6. Local PNG masters live in art-drop/; the repo copy is in art-drop/artbot2/ as webp (LUTs stay PNG).

## 1. Demon overlays: done
art-drop/overlays/{lucifer,beelzebub,leviathan,asmodeus}/
- lut_32.png: 1024x32 strip, x=b*32+r, y=g
- fog_sky.json
- overlay.json (min_level 1/25/50/75)
- decal_*.png at 1024 px, plus phone/ at 512 px: ember cracks + brimstone, fly swarms + rot puddles, brine pools + barnacles, velvet petals + gilded chains
- overlays/index.json: pick the highest min_level <= player level

## 2. NPC/avatar views
- Moss/Warden 34 and back views: SKIPPED per ArtBot (already done).
- avatar back fix: art-drop/npc-views/avatar/back/ (frames.json, m_per_px, phone/). Shadows are lifted with gamma 0.72 and a warm rim light is added; the normal and emissive maps are copied unchanged.

## 3. Haunt FX: done (additive:true)
art-drop/haunt-fx/
- red_eyes: 8x2, 128 px cells, blink loop
- dust_gust: 8x2, 256 px cells
- ghost_wagon: 4x2 cells, a spectral version of the cart_broken model with flicker and a mist trail, no horse. It is a candidate replacement and does NOT overwrite sprites/haunts/ghost_wagon.

## 4. Terrain-extra: done
art-drop/terrain-extra/
- fence_weathered, hedge_dead, bark_dead: albedo + normal at 1024 px, phone/ at 512 px
- manifest.json with tile_m

## 5. Props and trees (Lily): done, v1
assets/sprites/props/ (new names only; v19 props untouched):
- fence_picket_rot, fence_rail_split, fence_iron_cemetery
- lamp_post_gaslamp, well_stone, market_stall_tattered, cart_broken, barrels_rotten
- gravestone_rounded/cross/broken
- hedge_dead, hedge_overgrown
- mailbox_rusted, power_pole_wires, stop_sign_gothic (ARRÊT/STOP)

assets/sprites/trees/: spruce_live_1, poplar_live_1, birch_live_1 (sway 6f)

Format:
- Views are front/34/side/back (trees front only), with size_m, height_m, pivot_px = base centre, m_per_px, emissive, and phone/ at 50%.
- Entries are in manifest.json "entries", plus a "props" index key (pending ArtBot).
- Builder: src/build25d_props.py. Packer: src/pack_ab2.py.

Not checked in a three.js scene yet. Market goods and the trees are still simple.
