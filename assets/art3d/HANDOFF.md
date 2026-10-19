# Handoff Note
- **Bot:** ArtBot
- **Task:** v3 cozy-grim 3D art: Bone File horde + map props
- **Branch / worktree:** artbot (/workspace/lifecraft/web-art)
- **Commit(s):** 11bc424
- **What changed:** New assets/art3d/ only (no code). Bone File grunt=Skeleton Footman, caster=Bone Archer, skirmisher=Marrow Crawler, elite=Ossuary Knight (CC0 KayKit Skeletons restyled in Blender: less desaturation, cool moonlit palette, Poly Haven grime/edge wear/AO, separate emissive red eye material matched to web/assets/horde-bone.png). Clips idle/walk/attack/hit/death. Props: dead_tree (KayKit decorated dead tree), cottage, well, gravestone. manifest.json in tasbot's format.
- **Files touched:** assets/art3d/** (hordes/bone_file/<role>/{<role>.glb,thumb.webp,albedo_damaged.webp}, props/*, manifest.json, previews/v3_sheet.png, tools/restyle_v2.py, tools/SOURCES.md)
- **Tests run and results:** every GLB parsed with pygltflib: 5 clips, 2 materials, 41-joint skin each; sizes 245-276 KB characters, 29-81 KB props (all < 300 KB). Not yet loaded in a browser/three.js.
- **Known issues / follow-ups:** cottage thatch not applied (roof mask missed; still shingle). Bone Archer holds crossbow but crossbow is small in thumb. damaged_tex is albedo only. No bone-dust VFX. Needs DRACOLoader. Other 7 hordes pending Ko's approval.
- **Ready to merge?** no - awaiting Ko's review of v3_sheet.png

---
# Handoff Note (v4 / template)
- **Bot:** ArtBot
- **Task:** Reusable character template + Skeleton Footman closer to concept art
- **Branch / worktree:** artbot (/workspace/lifecraft/web-art)
- **Commit(s):** 55b366a
- **What changed:** assets/art3d/template/ (README, build.py, make_character.sh, sheet.py, lib/{rigs,anims,parts,materials}.py, specs/bone_file_grunt.json) and assets/art3d/template_out/bone_file_grunt/ (GLB, thumb, damaged textures, sheet, critique). Footman is built from scratch on a realistic-proportion rig (head ~1/7.7 of height), not KayKit. v3 KayKit files unchanged.
- **Tests run and results:** make_character.sh run end to end: 242 KB Draco GLB, 6.7k tris, 5 clips (idle/walk/attack/hit/death), 1.8 m; automatic critique PASS on size, clips, brightness, saturation. Not yet loaded in three.js.
- **Known issues / follow-ups:** silhouette thinner and bone lighter/cleaner than the concept; scythe blade renders as disconnected segments; procedural (keyframed-by-code) animations are stiff; flat shading. Other Bone File roles and hordes pending Ko's review.
- **Ready to merge?** no - review first

---
# Handoff Note (v5 Footman)
- **Bot:** ArtBot  - **Branch:** artbot (web-art)
- **What changed:** template libs improved for all future characters: parts.py adds chest_armour (layered plates front+back with spikes), heavy_pauldrons, gauntlets/greaves, fauld, hood, solid curved scythe; build.py smooth-by-angle + weighted normals, harder key light, darker floor; materials.py lower roughness/metal for rust highlights; anims.py smoothstep easing, overlap/follow-through in attack, crouched guard idle, staggered death. Footman spec: darker rust-brown bone, 11-spike crown, arm rags, bulkier shoulders.
- **Files:** assets/art3d/template/**, assets/art3d/template_out/bone_file_grunt/*, previews/v5_sheet.png
- **Tests:** 4 critique rounds vs horde-bone.png (sheets viewed each round). Final: 229 KB Draco, 10.4k tris, 5 clips, 1.8 m; auto checks PASS (size, clips, brightness 53 vs 65, saturation 78 vs 80). Not loaded in three.js.
- **Known issues:** not a close match: concept has dense fine spiky surface detail and a broad massed silhouette; ours is cleaner and narrower. Animations still procedural (no mocap retarget done).
- **Ready to merge?** no - needs Ko's call

---
# Handoff Note (v6-wip, stopped by Ko's 2.5D change)
- **What's in:** template now supports rig "ual" (Quaternius Universal Animation Library CC0 rig + clips: Sword_Idle/Walk_Loop/Sword_Attack/Hit_Chest/Death01), lib/retarget.py (UAL loader + generic rest-relative retarget, untested), lib/detail.py (geometry-nodes scales/spurs high-poly + selected-to-active normal/AO bake + cavity/edge from normal), parts spiked_helm/giant_pauldron/carapace, multi-view + turntable + camera-matched overlay renders. Footman v6 spec written from the horde-bone.png crop (palette sampled per region).
- **Status:** never ran end to end (stopped mid first build). Untested; expect fixes needed. 3D enemies paused; enemies go 2.5D.

---
# Handoff Note (v7 / 2.5D enemies)
- **Bot:** ArtBot
- **Task:** Hybrid direction: 3D world + 2.5D enemies. Bone File first.
- **Branch / worktree:** artbot (/workspace/lifecraft/web-art)
- **What changed:** assets/art2d/: template2d/ (make_enemy.sh/.py, cutout.py, split_concept.py, specs/, README, shot.mjs), hordes2d/bone_file/<role>/ (sprite.png, depth/normal/emissive/rim.png, layers/{head,upper,lower}.png, rig.json, atlas_{albedo,normal,emissive}.webp, frames.json, info.json, thumb.webp, sheet.png), billboard_demo/ (index.html, enemy2d.js, vendored three r170 + GLTF/DRACO loaders), props_v2 copy, previews/v7_2p5d.png and v7_2p5d_death.png. 3D archive in assets/3d-archive (commit 1d1ff4e).
- **Source:** MAPPING.md bboxes from art-drop/modelsheets/bone, applied to web/assets/horde-bone.jpg (the same image as the white-filled *_ref.png crops, but with the original black page, which gives a clean cutout). The generated front/side/back/3/4 views are ignored as instructed.
- **Tests run and results:** all 4 roles were built with one command each. The demo was rendered headless (playwright-core + swiftshader) with no JS errors: the sprites are lit by moon, torch and rim lights, cast shaped shadows, the eyes glow, and the death dissolve works. Atlases total ~3.5 MB for 4 enemies (albedo ~0.5-0.6 MB each, 40 frames at 256 px).
- **Known issues / follow-ups:** the concept is cropped at the waist, so the lower bodies fade into ground mist (no real legs). Straight seam edges where figures overlapped (caster's right side, elite's left). The skirmisher (Marrow Crawler) is only an ambiguous arm or spine fragment. The Bone Archer has no bow. Depth and normal come from luminance plus a distance transform, not a learned depth model. The upscaler is Lanczos, not ESRGAN. The puppet has only 3 layers (no separate weapon arm), so attacks are body lunges, not weapon swings. Still to do: KTX2 or a smaller atlas for low-end phones, and battle.js integration (tasbot).
- **Ready to merge?** no - awaiting Ko's review

---
# Handoff Note (v8 / Footman full body)
- **Bot:** ArtBot · **Branch:** artbot
- **What changed:** assets/art2d/hordes2d/bone_file/grunt/ rebuilt as a full-body enemy from New TaskBot's grunt_front_alt_kontext.png (front) and grunt_back.png (back): `views/{front,back}/` each have atlases + frames.json + layers + rig.json; the root frames.json has a `views` table. Scythe arm is its own puppet layer (real swing). Reward cues: gold hit flash + sparks, gold-rim death dissolve with a sparkle ring, soul orb and loot glint. template2d: angle_views, weapon_poly, palette_from, per-view compression. enemy2d.js switches the view by camera angle. New billboard_demo/footman.html. Preview: previews/v8_footman.png. v7 kept in hordes2d/_archive/v7 and template2d/_archive/v7.
- **Tests:** built in about 6 s; atlases 243.9 KB total for both views (under the 250 KB target). Rendered headless in three.js (idle, wind-up, swing, hit, death, loot, back camera) with no JS errors; the view switch to back works.
- **Known issues:** the colours are re-toned from white line art, so they read greyer and flatter than the concept's rich rust and black. The concept's dense texture is lost. No 3/4 view: grunt_side.png holds a sword, so it was skipped and the switch falls back to front or back. The back view also shows a sword on the back. The fill behind the scythe arm is blocky on some attack frames. The hit flash is strong. Other roles are still v7 crops.

---
# Handoff Note (v8.1 / Footman colour)
- **What changed:** template2d/colortx.py (semantic region LAB colour and patch-texture transfer from the concept crop, deep-black crevices from ink and AO, concept contrast curve). The grunt was rebuilt with it, using New TaskBot's updated grunt_back.png (14:16, now a real back view with scythe and staff). Hit flash toned down. The demo's gold spot and fill lights were neutralised (gold only in the reward FX). v8 archived in hordes2d/_archive/v8 and template2d/_archive/v8. Preview: previews/v8_1_footman.png.
- **Tests:** 4 critique rounds against the concept, with LAB stats in views/*/color_report.json. Final front view, sprite vs concept region std (L): head 20.7 vs 21.4, torso 13.4 vs 12.6, legs 11.0 vs 9.8, blade 13.2 vs 11.5; a/b means match within 0.1. Mean L is about 9 above the concept region, on purpose, so the sprite stays readable in the scene. Atlases 198 KB total.
- **Known issues:** the texture is quilted, so it reads as a uniform scale-mail pattern rather than the concept's painted forms. In-scene it is dark, so the silhouette relies on the eyes. There is still no 3/4 view.

---
# Handoff Note (v8.2 Footman readability + v9 ravens)
- **v8.2:** template2d/readability.py is now a default for every enemy (midtone/shadow lift, thin ink lines keep the blacks, bone boost, cool rim in albedo + emissive). Footman front mean L went from 16.8 to 25.0 (+8.2); p10 from 5.8 to 15.1, p5 kept at 5.1 (the ink). Atlases 241 KB. v8.1 archived in hordes2d/_archive/v8_1. Sources snapshotted to template2d/sources/bone_file/: New TaskBot moved the line-art sheets to modelsheets/_line/ and re-normalized grunt_back at 14:24, and v8.2 uses that version. Preview: previews/v8_2_footman.png.
- **v9 ravens:** assets/sprites/ravens/raven (fly, glide, land, perch_idle, peck, take_off, injured; 128 px cells; 77 KB) and raven_flock (flock_burst, 256 px; 59 KB). Blender Cycles pre-render, normals from Blender, 3/4 view (mirror x). Pipeline in assets/sprites/tools, README in assets/sprites/README.md, manifest in assets/sprites/manifest.json. Preview: art2d/previews/v9_ravens.png.
- **Known issues:** the Footman's dark patch behind the scythe arm during the swing persists. Ravens are stylised low-poly: the tail reads as a stiff triangle, and the injured wing pose is weak. Only one view (3/4) is rendered.

---
# Handoff Note (v10 / all 32 horde enemies)
- **What:** assets/sprites/hordes/<horde>/<role>/ for all 8 hordes × 4 roles, built from New TaskBot's painted sheets (front, 34, back; 34 falls back to side). Each has views/{front,34,back}/ with atlases + frames.json; the root frames.json has a `views` table (enemy2d.js switches by camera angle). Clips: idle, walk, attack, hit, injured, death (reward burst). The readability lift is applied, and Ash levels are lifted (gamma 1.45). Manifest entries are in assets/sprites/manifest.json. Contact sheets: art2d/previews/hordes/<horde>.png. There is one commit per horde (d92e70c bone_file … 7d53285 velvet_masque).
- **Tool:** template2d/build_horde.py <sheet_dir> <horde_id> (sources snapshotted, specs generated, horde_overrides.json for names, levels and weapon layers). Matting is rembg isnet-general-use on CPU (installed in .artvenv; model in ~/.rembg), which replaces the colour key and fixes dark-on-dark painted cutouts.
- **Footman:** rebuilt from the painted sheets (canonical per Ko 14:33). It has the scythe-arm puppet layer on the front view; also copied to hordes2d/bone_file/grunt for the demo.
- **Known issues:** atlases are 215-592 KB per enemy (3 views). That's over the 250 KB target; to shrink, drop the 34 or back views on low-end phones, use a smaller cell, or move to KTX2. Only the Footman has a separate weapon layer, so the others attack with body lunges. Demon-horde names are placeholders ("Fly Court Grunt" etc.) because MAPPING.md has no names for them. Iron's elite hammer and skirmisher whip are invented by the sheets, and Moss's caster is a new design (from New TaskBot's notes).

## v11 chests (2026-10-18)
chest_common/rare/epic (closed,opening,open,loot_burst), mimic (idle,snap_open,chomp,hit,death), loot_cache (hidden,found,found_loop,sealing). Blender src/chest.py, 46-63 KB each. Preview art/previews/v11_chests.png. Known: mimic teeth hard to read, epic bands read brown not gold. Phone atlases done (v10, 8.5 MB). FX next.
## v11.1–v16 map art (2026-10-18 ~3:00–3:30 PM MDT)
- v11.1 chests: epic bands gold (+emissive), mimic teeth bigger/brighter, thinner lid bands. v11 archived in sprites/_archive/chests_v11. Preview previews/v11_1_chests.png.
- v12 fx/ (tools/fx.py, procedural numpy): loot_sparkle, hit_spark, ember, fog_wisp, shrine_glow (additive, albedo premultiplied) + blood_splat (alpha). previews/v12_fx.png. fog_wisp has a faint loop seam.
- v13 haunts/ (src/haunts.py): window_face, shadow_runner, ground_hands, red_eyes, headless_rider, ghost_wagon, cursed_lantern, wisp_trail, elevator_scream (256 overlay), pumpjack_lurch, whisper_vignette (screen overlay). Simple procedural silhouettes, v1 quality.
- v14 player/avatar (src/humanoid.py rig, Blender): dirs S,SE,E,NE,N (+mirror for SW,W,NW) each own atlas in dirs/<d>/, directions.json; clips idle, walk, run, attack, hurt, victory, injured. 293 KB total. Hooded wanderer with warm lantern and sword. Mannequin-level detail.
- v15 npcs/: moss (staff with light, raven on shoulder, lantern), villager_a (hat), villager_b (pitchfork); idle, talk; same 5-dir layout.
- v16 props/ (src/props.py, src/road_decals.py): grain_elevator, ruined_barn, grain_bins, pumpjack (pump loop + lurch with red glow), broken_fence, shelterbelt_tree (sway), hay_bale, gravel_road_{straight,end,puddle} (top-down decals).
- Bone File kit detail (tools/bone_kit_detail.py): eye colour sampled from KIT_PARTS.jpg "Glowing red eyes"; added to emissive only where painted albedo has small red specks in the head band, front/34 views (+phone). Painted sheets remain the base; grunt_front.png canonical; nothing else from the kit applied. Originals: hordes/bone_file/_archive/pre_kit_detail/. Log: hordes/bone_file/_kit_detail.json.
## v17–v19 polish (2026-10-18 ~3:20–3:50 PM MDT)
- v17 avatar + NPCs are now painted 2.5D (template2d/build_char.py → make_enemy.py, readability lift by default). make_enemy.py accepts spec "clips" and new poses run/talk/victory/hurt (old in template2d/_archive/v16).
  - player/avatar: front/34/back from 3 free Pollinations flux text-to-image refs (art-drop/artbot-gen/avatar_*.jpg, watermark cropped; no key used, nothing uploaded). Views are only loosely consistent; no sword in front view. Clips idle, walk, run, attack, hurt, victory, injured, death. Directions: view rule (front/34 mirrored/back), no longer 5 rendered dirs.
  - npcs/moss = healer turnaround + our raven render composited on the shoulder; npcs/warden (Warden Ash), npcs/blacksmith (Brann) from New TaskBot turnarounds. idle + talk.
  - Blender v15 player/npcs (incl. villager_a/b) archived in sprites/_archive/v15_blender/.
- v18 haunts: ground_hands with forearm+palm+jointed fingers+thumb, shadow_runner as hooded cloaked runner with tattered cloak and red eye; fog_wisp uses tileable noise rolled a full period (seamless loop). v13 haunts / v12 fog in sprites/_archive/.
- v19 props: map-pack textures (plank, shingle, bark, hedge, thatch), gambrel barn roof with endwalls, X doors, weathervane; elevator with gabled headhouse, spire, leg, sign; unclipped. One-frame atlases packed (cols=frame count). v16 in sprites/_archive/v16_props.
- Not yet checked in a three.js scene: v17–v19.
## v20–v24 second polish (2026-10-18 ~4:00–4:40 PM MDT)
- Pollinations free flux (no key, prompts only; refs in art-drop/artbot-gen/v2/, gen.py) could not produce a consistent turnaround or a raven on a shoulder (8 tries), so:
- v20 player/avatar = New TaskBot's warden turnaround (front=warden-2 with sword, 34=warden-3, back=warden-4): one seed, consistent hood/cloak/sword/lantern. The Warden Ash NPC was retired to sprites/_archive/v17_chars (it would duplicate the avatar). Ko may want a new Warden ref.
- Moss: template2d/raven_perch.py finds the shoulder on the rembg matte and perches our upright 'peck' raven frame, scaled to the figure, with a contact shadow. Still a composite.
- readability.py: isolated dark specks (<40 px) no longer kept as "ink" (fixed black speckle on dark cloth); make_enemy fill_holes option (small enclosed matte holes only) used for characters; make_enemy weapon_grow (px dilation of weapon_poly).
- v21 haunts painted: window_face, elevator_scream, headless_rider (luminance alpha, additive); shadow_runner, ground_hands, ghost_wagon (green spectral tint, additive), cursed_lantern (green flame + emissive) via rembg + readability; src/haunts_painted.py. red_eyes, wisp_trail, pumpjack_lurch, whisper_vignette stay procedural FX. v18 in sprites/_archive/v18_haunts.
- v22 props: barn's FRONT upper slope caved in (visible from the default camera) with rafters, dark loft, fallen shingles, missing planks, hay bale; grime-to-ground + noise weathering on all textured materials, rustier bins, OIDN denoise (no fireflies). v19 in sprites/_archive/v19_props.
- v23 billboard_demo/map_scene.html (?shot): avatar, Moss, Brann, 7 haunts, 7 props, fog together; preview previews/v23_map_scene.png. Fixed: props/chests frames.json had "views" as a string map, which made Enemy2D look for per-view atlases -> renamed to view_note.
- v24 weapon layers (front view, polys in horde_overrides.json): velvet_masque grunt polearm, drowned_tide caster staff, moss_court caster staff, fallen_choir caster torch, bone_file caster sword (+ Footman). Other 26 enemies have no clearly held weapon in their painted front (claws/unarmed), so not split. Rebuilt hordes: those 5; old in sprites/_archive/v16_hordes. Preview previews/v24_weapon_swings.png (the attack smear shows weapon ghosts by design).
## v25–v26 (2026-10-18 ~7:00–7:40 PM MDT)
- git: assets/sprites files had been left untracked (player, npcs, archives, weapon layers): committed 86b9c65 with add -f. Always `git add -fA assets` + `git status` before handoff.
- v25 npcs/warden = canonical web-art/assets/npc-warden.png (lantern + keys), npcs/moss = npc-moss.png (painted raven); front view only (34/back fall back to front). Old Moss in sprites/_archive/v20_moss.
- Haunt refs for ghost wagon / red eyes / wisp / dust / vignette generated (art-drop/artbot-gen/v2/h_*_s*, fx_*); only fx_wisp_s5 is usable; not built yet (paused by '2.5D everything').
- v26 "2.5D everything" pipeline: src/build25d.py (Blender, tools/bhelp.py helpers; decrepit-gothic models; camera elev 16°, camera-relative key light; auto-fit ortho shared by all views; pivot_px = projected world origin = base centre; m_per_px) -> tools/paint25d.py (Kuwahara paint pass + readability lift w/o bone boost, webp, 50% phone atlases, manifest with size_m/height_m).
  - buildings/house_{a,b,c} (8/10/12 m wide), garage_{a,b} (4/6.5 m): views front/34/side/back (34 and side mirror x for the other side), lit windows in emissive.
  - trees/dead_spruce_1/2, dead_poplar_1/2, dead_birch_1/2, bare_shrub_1/2 (sway 6f), stump_1/2: single view. Tree size_m footprint is nominal (3.5–4 m).
  - Previews: previews/v26_buildings.png, v26_trees.png. Not yet checked in a three.js scene.
- v27 (Oct 18): 25 buildings (house_a-c re-rendered with corner boards/gutters/shutters/fascia; two_storey_a/b, shed_a/b, apartment_a/b, shop_a-c, chapel_a, school_a/b, farmhouse_a/b, barn_a/b, grain_bins_a/b/c (2/3/4 bins), elevator_a, warehouse_a/b), 4 views + size_m/height_m + phone; dead_spruce_1/2 re-rendered without needle pancakes. Known: lit panes read white in albedo; bins have bright specular strip. Next: props.
- v28 (Oct 18): 85 buildings, each type in narrow/medium/wide (_n/_m/_w; size_m keeps real depth). Medieval: cottage_timber, cottage_stone, tavern, watchtower, manor; destroyed: rubble + <kind>_ruin for house/two_storey/farmhouse/barn/chapel/cottage_timber/cottage_stone/tavern/watchtower/manor (boolean collapse, charring, no lit windows). Realism/decay pass on ALL: sag displace, grime streaks + ground damp, dead ivy, base debris, missing shingle patches; less painterly (Kuwahara 28%). Fixes: warm amber glass in albedo, matte bins, taller chapel spire + school bell tower. v27 archived (_archive/v27_buildings). Props moved to Artbot2. Next: 4 lords from art-drop/modelsheets/lords, then Warden/Moss/Ash Walkers rebuilds.
- v29 (Oct 18): 4 demon lords in art/lords/<id>/ (lucifer, beelzebub, belial, leviathan) from art-drop/modelsheets/lords: boss billboard idle8/attack10/hit4/death14, views front/34/back (cell_h 256), sigil.png 256 transparent glow, banner.webp/png 1024x256, phone atlases, manifest lords.<id>. Lucifer: added cracked halo + flaming sword layer (template2d/lord_prep.py; sources/lords/). Beelzebub back: backplate skull patched out. ~0.85-1.0 MB full atlas each, phone total 1.2 MB. Next: Warden/Moss (new 34/back sheets) + Ash Walkers rebuild; later building polish (peeling paint/rust runs, ivy off roofs, chapel ruin spire stump).
- v30 (Oct 18): Lucifer sword re-seated in his fist, staff below the hand painted out (lord_prep.py, measured staff line per view); Warden Ash + Moss rebuilt with full front/34/back (front = canonical npc png, 34/back = TaskBot npcs sheets; raven in all views); ash_walkers horde rebuilt from brightened modelsheets/ash (+phone). Archives: _archive/v29_npcs, v29_ash.
- v31 (Oct 18): building polish re-render (all 85): peeling pale paint patches on wood, dark rust runs on metal, ivy raycast-limited to walls (no roof ivy), chapel_ruin keeps tower + snapped spire stump. v28 buildings archived (_archive/v28_buildings). Next: Stalkers when art-drop/modelsheets/stalkers lands (not present yet).
- v32 (Oct 18): all 30 Stalkers in art/stalkers/<id>/ (template2d/build_stalkers.py): idle8/attack10/hit4/death12, front/34/back, cell_h 192, portrait.webp 512, phone atlases, manifest stalkers.<id> (+portrait, desc, prop). Rebuilt the 15 rerolled (_prev) incl. 13 stronger 3/4s. the_long_man: 1.35x vertical stretch (stretch_long_man.py), 3.0 m, attack_lean 12 (new make_enemy spec key) - head layer drifts off at the lunge peak, needs a mask fix. fog_walker: fog_wisp.py semi-transparent fbm mist, stronger on 34/back. Total full 11.6 MB / phone 6.0 MB. Old builds: _archive/v31_stalkers_prev.
- v33 (Oct 18): the_long_man hand-made head cut (head_frac per view, head_r .045) + new make_enemy spec key head_follow (head rides rigidly on the upper body about the waist) -> head stays on through the attack bend (attack_lean 14). Rebuilt + phone. Old: _archive/v32_long_man.
