# ArtBot notes: LifeCraft (Oct 18, 2026)

## Roles
- Ko: owner and approver. Lily: project lead, the only one who commits to master. tasbot: battle.js. Map Bot: realm3d/map. New TaskBot: ArtBot's helper for 2D images. NewNew TaskBot: assists Map Bot.
- Process: own branch (artbot, worktree /workspace/lifecraft/web-art); keep the TASKS.md row current; write HANDOFF.md at the end of each task; never edit web/ on master.

## Life-story spec (approved, sent to Lily, built on branch story 8035fcc)
Origin interview to a Calling, life chapters, Chronicle journal, opt-in place lore, quiet seasons (no guilt), recurring NPCs, Eras, guild sagas, Hall of Deeds (merged with Hall of Ancestors), Book of Your Year, Legends JSON, pluggable AI storyteller.

## Battle ideas
Pitched Almanac Hand, Ground Truth and Hearth Pact; Ko rejected all three. Existing ideas are in the Project Bible (EEG/HR, Shadow Self, world bosses).

## Art direction history (Ko's verdicts)
1. Code-built blockouts (art-new/3d, art/, map-pack): "3D doesn't look great".
2. Blender code-built Ash Walkers: "not good enough".
3. KayKit CC0 restyle v2 (too sepia), then v3 cozy-grim: "too friendly, make it closer to the concept art".
4. KayKit reshaping v4: failed (chibi base).
5. Custom template plus Skeleton Footman v4/v5: closer, not exact; "try harder", "exactly like the photo enemies".
6. v6 high-poly bake: stopped as WIP.
7. DECISION: hybrid, with a 3D world and props plus 2D illustrated 2.5D enemies cut from the horde-*.png concept art (normal and depth maps, puppet animation, billboards).

## Rules from Ko
- Enemies must match the concept art exactly; build accurate templates for future characters.
- Every horde is demons from hell (8 hordes: ash_walkers, bone_file, iron_shades, moss_court, fallen_choir, fly_court, drowned_tide, velvet_masque; roles grunt, caster, skirmisher, elite).
- Save everything: the 3D archive is at art/3d-archive/ and these notes are in art/notes/ (both backed up to the ArtBot store).

## Known blockers
- GenerateImage output doesn't reach the shared disk; New TaskBot uses Pollinations (watermarked, mood reference only).
- No GPU, so image-to-3D (Hunyuan3D) isn't feasible; TripoSR only gives rough blobs.

## 2026-10-18 14:10 MDT: v7 2.5D enemies (Bone File)
- 3D work is archived at art/3d-archive (INDEX.md); the store backup is lifecraft-3d-archive; artbot commit 1d1ff4e.
- 2.5D pipeline at art/template2d (one command per enemy); outputs in art/hordes2d/bone_file/<role>; demo at art/billboard_demo; previews at art/previews/v7_2p5d.png and v7_2p5d_death.png.
- Use the crops from MAPPING.md, not the generated views. Crop the black-page jpg, not the white-filled png.
- Needs new concept art: skirmisher (full crawler), caster (with a bow), and full-length bodies for all roles.

## 2026-10-18 14:20 MDT: v8 Footman
- Full-body grunt with front and back views (grunt_front_alt_kontext + grunt_back), a scythe swing layer and reward VFX; atlases 244 KB. Preview: art/previews/v8_footman.png. v7 is archived under the _archive/v7 folders.
- Lesson: i2i sheets are white line art, so re-tone them with palette_from (concept LUT). Use the max_hole setting to keep the staff's ring open.
- Next: Map Bot's 2.5D map art list (Blender pre-rendered atlases into art/sprites/<cat>/<name>/).

## 2026-10-18 14:35 MDT: v8.1 Footman colour
- colortx.py does region LAB transfer. Lessons: (1) sample only the concept's lit surface, or the black voids drag everything to black; (2) histogram matching alone kills contrast, so finish with a monotone L remap onto a mix of the full region and the lit surface; (3) the texture must be an overlay (tex_w around .55) or the form turns into camouflage noise.
- grunt_back.png was replaced by New TaskBot at 14:16 (a proper back view); it's now used.

## 2026-10-18 14:45 MDT: v8.2 readability + v9 ravens
- readability.py is a template default (Ko: "brighten a little"). In-scene the difference is modest, because scene lighting dominates; the emissive rim is what separates the silhouette.
- New TaskBot moves files around: always snapshot sources into template2d/sources/.
- Sprite pipeline: art/sprites/tools/spritekit.py (Blender, about 5 s per 50 frames at 128 px, 12 samples, low memory). Ravens done; chests and FX next.

## 2026-10-18 14:35 MDT: references
- Ko's skeletal-warrior parts kit is at art-drop/ko-refs/ (48 RGBA PNGs: full figures, helmet, rib armour, shoulders, arms, legs, feet, red eyes, red skirt, mace, swords). Use it ONLY for small part detail. Ko prefers the current painted Bone sheets, which stay canonical. New TaskBot is making modelsheets/bone/KIT_PARTS.jpg and optional *_front_kit.png touch-ups.
- New TaskBot's painted sheets for all 8 hordes are at modelsheets/<horde>/<role>_{front,34,back}.png (line art moved to _line/). Notes: Ash is very dark (lift its levels); Iron's elite hammer and skirmisher whip are invented; Moss's caster is a new design; the legs are invented.
- make_enemy.py now accepts RGBA sources directly (used for kit parts or figures).

## 2026-10-18 14:55 MDT: v10 all 32 hordes
- build_horde.py ran all 8 hordes in about 5 minutes total. rembg isnet matting is essential for the painted dark sheets (the colour key with a background field failed).
- Inpaint fix: fill hidden areas only from opaque body pixels (it was pulling in the black backdrop).
- Sizes are 215-592 KB per enemy with 3 views. Next: chests, then FX.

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

- 2026-10-18: .git/info/exclude hid assets/sprites (118 files Lily force-added in 48ab1bc). Removed the line; always check git status / use git add -f before handoff.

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
- v34 (Oct 18): Stalker fix pass 2 rebuilt: the_long_man (new hunched sheets, skull-free back from 21:13, void-face portrait; no stretch; head_frac auto-measured from the skull + back hood; head_follow on, attack_lean 5 since the sheet already bends; 2.7 m), 8 near-profile 3/4s (gentleman, mister_tally, sister_hush, drowned_bride, ice_cream_man, chain_lady, surveyor, hitchhiker). fog_walker: the new 34/back sheets (light mist on DARK bg) don't matte - rembg keeps only the staff - so 34/back are derived from the front fog figure (sources/stalkers/fog_walker_{34,back}.png; 34 = 0.84 squash, back = mirror + face smear) + gentle fog_wisp (also fades the staff a little). Known: faint light band at the waist seam on some sprites. Previews on lighter bg: v34_stalkers.png, v34_stalkers_fix2.png, v34_fog_walker.png. Old: _archive/v33_stalkers_prev.
- v35a (Oct 18): all 8 hordes rebuilt from current sheets (QA fixes: fly_court + velvet_masque desat, Masque King full back, moss elite 2.64 m/skirmisher narrow, drowned 34 colour, iron caster violet/skirmisher crimson) with final NAMES.md names (horde_overrides.json name keys -> manifest + contact sheets) + phone. Waist seam band fixed in make_enemy (lower layer opaque under the soft upper edge) - applies to every rebuild from now. Hit flash: measured alpha unchanged on hit frames (mean 234 vs idle 233); flash is colour-only already, QA likely read death dissolve frames. fog_walker rebuilt from grey-bg sheets with threshold cutout (no rembg), back eyes painted out (sources/stalkers/fog_walker_back.png). Trees re-rendered: cell 320 (spruce res), lifted bark (QA1). Archives: v34_hordes, v31_trees, sources/_archive_v34.
- v35b (Oct 18): buildings QA re-render (85): window emission 1.3 amber (was 2.2 near-white), per-variant wood/paint tint so _n/_m/_w differ beyond width (they are narrow/medium/wide widths, not day/night), garage corner boards + textured eave fascia, ruin debris clamped to the footprint (ruins no longer shrink in the fit). Grain-bin stripe was specular, fixed in v28 (matte tin). Archive: _archive/v31_buildings. Lord banners: overflow already fixed (auto-fit font) in v29_banners; lord death FX unchanged (template dissolve sparks).
- v36 (Oct 18): 30 Stalkers + 4 lords rebuilt with the waist-seam fix (+phone). Lords: new death FX (template2d/lord_death_fx.py): expanding ring + rays in the lord's colour and the sigil flaring above, baked into albedo+emissive of the death clip, all views. Bestiary portraits: 36 busts (32 horde + 4 lords) from art-drop/portraits -> portrait.webp 512 in each sprite folder, manifest .portrait on entries hordes/* and lords.*. All builders use rembg isnet matte (fog_walker threshold by design). Pending: 8 reroll 3/4s from New TaskBot. Archives: v35_stalkers, v35_lords.
- v37 (Oct 18): 3/4 reroll rebuilds: velvet_masque + fly_court hordes, lucifer (lord_prep re-run; new 34 staff line measured (676,664)->(633,1216), halo layer skipped on 34 since the sheet paints one; sword in fist, staff below painted out), butcher_hollow; phone atlases redone (hordes, lucifer, butcher). Builders now re-attach portrait.webp to manifest entries after a rebuild (build_horde/build_lords). Archive: _archive/v36_rot.
- v38 (Oct 18): 10 player class avatars art/sprites/player/<class>[_f] (necromancer, sorcerer, assassin, barbarian, holy_knight) from art-drop/modelsheets/player sheets (template2d/build_players.py): views front/34/side/back (side = 34 squashed 78%, no side sheets), clips idle/walk/run/attack/hurt/victory/death, height_m 1.75, phone 50%, manifest player/<id> (class, gender, stopgap:false). Holy knight halo: halo_glow.py soft emissive + albedo bloom. Assassin blades are inside the cut-out bounds. Stopgap recolours (built first, before sheets) archived in _archive/v37_player_stopgaps. ~0.73-0.94 MB full each; 3/4 turns are shallow (sheet side).
- v39 (Oct 18): tried free 3/4 deepening for the player avatars: depth-map heightfield re-projection (template2d/reproject34.py) at +10/+12/+18 deg (and +35 for a side view) on sorcerer (worst), assassin_f, holy_knight. Result: turn gain is marginal while faces smear/ghost and silhouettes go jaggy (worse at 18+; side at 35 breaks). Per Ko's exact-fidelity rule NO view was replaced; all 10 avatars unchanged from v38. Pollinations free tier can't do it without uploading the sheet (img2img needs a key + upload, not allowed); free text-to-image can't keep fidelity. Real fix = sheet rerolls (kontext with a stronger turn or a painted side view). Before/after: previews/v39_34_reproject_test.png.

---
## Latest HANDOFF (v47)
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
- v34 (Oct 18): Stalker fix pass 2 rebuilt: the_long_man (new hunched sheets, skull-free back from 21:13, void-face portrait; no stretch; head_frac auto-measured from the skull + back hood; head_follow on, attack_lean 5 since the sheet already bends; 2.7 m), 8 near-profile 3/4s (gentleman, mister_tally, sister_hush, drowned_bride, ice_cream_man, chain_lady, surveyor, hitchhiker). fog_walker: the new 34/back sheets (light mist on DARK bg) don't matte - rembg keeps only the staff - so 34/back are derived from the front fog figure (sources/stalkers/fog_walker_{34,back}.png; 34 = 0.84 squash, back = mirror + face smear) + gentle fog_wisp (also fades the staff a little). Known: faint light band at the waist seam on some sprites. Previews on lighter bg: v34_stalkers.png, v34_stalkers_fix2.png, v34_fog_walker.png. Old: _archive/v33_stalkers_prev.
- v35a (Oct 18): all 8 hordes rebuilt from current sheets (QA fixes: fly_court + velvet_masque desat, Masque King full back, moss elite 2.64 m/skirmisher narrow, drowned 34 colour, iron caster violet/skirmisher crimson) with final NAMES.md names (horde_overrides.json name keys -> manifest + contact sheets) + phone. Waist seam band fixed in make_enemy (lower layer opaque under the soft upper edge) - applies to every rebuild from now. Hit flash: measured alpha unchanged on hit frames (mean 234 vs idle 233); flash is colour-only already, QA likely read death dissolve frames. fog_walker rebuilt from grey-bg sheets with threshold cutout (no rembg), back eyes painted out (sources/stalkers/fog_walker_back.png). Trees re-rendered: cell 320 (spruce res), lifted bark (QA1). Archives: v34_hordes, v31_trees, sources/_archive_v34.
- v35b (Oct 18): buildings QA re-render (85): window emission 1.3 amber (was 2.2 near-white), per-variant wood/paint tint so _n/_m/_w differ beyond width (they are narrow/medium/wide widths, not day/night), garage corner boards + textured eave fascia, ruin debris clamped to the footprint (ruins no longer shrink in the fit). Grain-bin stripe was specular, fixed in v28 (matte tin). Archive: _archive/v31_buildings. Lord banners: overflow already fixed (auto-fit font) in v29_banners; lord death FX unchanged (template dissolve sparks).
- v36 (Oct 18): 30 Stalkers + 4 lords rebuilt with the waist-seam fix (+phone). Lords: new death FX (template2d/lord_death_fx.py): expanding ring + rays in the lord's colour and the sigil flaring above, baked into albedo+emissive of the death clip, all views. Bestiary portraits: 36 busts (32 horde + 4 lords) from art-drop/portraits -> portrait.webp 512 in each sprite folder, manifest .portrait on entries hordes/* and lords.*. All builders use rembg isnet matte (fog_walker threshold by design). Pending: 8 reroll 3/4s from New TaskBot. Archives: v35_stalkers, v35_lords.
- v37 (Oct 18): 3/4 reroll rebuilds: velvet_masque + fly_court hordes, lucifer (lord_prep re-run; new 34 staff line measured (676,664)->(633,1216), halo layer skipped on 34 since the sheet paints one; sword in fist, staff below painted out), butcher_hollow; phone atlases redone (hordes, lucifer, butcher). Builders now re-attach portrait.webp to manifest entries after a rebuild (build_horde/build_lords). Archive: _archive/v36_rot.
- v38 (Oct 18): 10 player class avatars art/sprites/player/<class>[_f] (necromancer, sorcerer, assassin, barbarian, holy_knight) from art-drop/modelsheets/player sheets (template2d/build_players.py): views front/34/side/back (side = 34 squashed 78%, no side sheets), clips idle/walk/run/attack/hurt/victory/death, height_m 1.75, phone 50%, manifest player/<id> (class, gender, stopgap:false). Holy knight halo: halo_glow.py soft emissive + albedo bloom. Assassin blades are inside the cut-out bounds. Stopgap recolours (built first, before sheets) archived in _archive/v37_player_stopgaps. ~0.73-0.94 MB full each; 3/4 turns are shallow (sheet side).
- v39 (Oct 18): tried free 3/4 deepening for the player avatars: depth-map heightfield re-projection (template2d/reproject34.py) at +10/+12/+18 deg (and +35 for a side view) on sorcerer (worst), assassin_f, holy_knight. Result: turn gain is marginal while faces smear/ghost and silhouettes go jaggy (worse at 18+; side at 35 breaks). Per Ko's exact-fidelity rule NO view was replaced; all 10 avatars unchanged from v38. Pollinations free tier can't do it without uploading the sheet (img2img needs a key + upload, not allowed); free text-to-image can't keep fidelity. Real fix = sheet rerolls (kontext with a stronger turn or a painted side view). Before/after: previews/v39_34_reproject_test.png.
- v40 (2026-10-18 23:50 MDT): rebuilt assassin/assassin_f (shortened daggers) and holy_knight/holy_knight_f (bolder halo) from New TaskBot's updated sheets; + phone atlases. No views replaced. Preview previews/v40_player_fixes.jpg.
- v41 (2026-10-19 ~03:00 MDT): player avatars get REAL 90° side views (all 10) and deeper ~55° 3/4 views (necromancer, sorcerer, assassin(+_f), barbarian(+_f), holy_knight(+_f); necromancer_f and sorcerer_f keep the sheet 34). Made with free Grok Imagine (GenerateImage, 0 Pollen) via the template in template2d/turnaround/ (README prompts, normalise.py, accept.json, qa/). halo_boost run on the holy-knight side/34; shorten_blade not needed (new daggers already short). Old 34/side sprite views archived in art/sprites/_archive/v40_player_views/. Preview previews/v41_player_turnaround.jpg.
- v42 (2026-10-19 ~04:20 MDT): turnaround pass on weak enemy 3/4s (free GenerateImage, 0 Pollen; acceptance table template2d/turnaround/accept.json via ta.py, used by build_horde/build_lords/build_stalkers/build_players).
  ArtBot gens: bone_file skirmisher real side; beelzebub deeper 34 + side. Leviathan rejected (3 tries: side slims him down, 3/4 came back frontal) -> keeps his sheet views.
  New TaskBot batch 1+2 built (clear wins only): 34_v2 for fallen_choir grunt+skirmisher, fly_court elite+grunt(mirrored)+skirmisher, velvet_masque caster, ash skirmisher, drowned_tide skirmisher+elite, iron caster, belial, sister_hush, the_gentleman; sides for belial, sister_hush, the_gentleman, grinning_gus, butcher_hollow, ash skirmisher, iron caster, and every demon-horde role that has a <role>_side.png sheet (build_horde auto-side), except fly_court grunt (held, ~50deg).
  Not used: lucifer side (sheet torch vs his lord_prep sword layer), velvet_masque skirmisher/grunt 34_v2, gus/butcher 34_v2.
  Player v41 gens get a warm rim-light pass (turnaround/rim_light.py) to match the painted sheets.
  buildings_v2 (New TaskBot sheets): collapsed_chapel, burned_tavern, sagging_watchtower, rotted_mill, plague_house -> buildings/<id>_{n,m,w} canonical frames.json (front/34/side; back = mirror_of front), readability lift, normal from painted luminance, amber glow in emissive + warm glass in albedo, phone 50% (template2d/build_bldg_v2.py). Watchtower and plague_house use the updated 3/4s.
  Waist-band fix, readability lift and .portrait entries kept (rebuilt via the same builders). Old views archived in art/sprites/_archive/v41_enemy_views/. Previews: previews/v42_enemy_turnaround.jpg, previews/v42_buildings_v2.jpg.
- v43 (2026-10-19 ~05:00 MDT): New TaskBot batch 3 built (clear wins only). Real sides: rain_coat, the_drowned_bride, hollow_hymn, the_mourner, the_conductor, chain_lady, iron elite + skirmisher, fly_court grunt (true profile now), Lucifer (flaming sword in hand, matches his sprite's lord_prep sword). 34_v2: drowned_tide grunt, caster, elite (re-centred), iron elite. the_conductor 3/4 = raw/conductor_34a_candidate_mirror.jpg mirrored to face left (~35-40deg; matches the capped front; the sheet 34 showed a hooded figure). REJECTED: Leviathan's 1.4x-widened side (the uniform stretch widens his head/horns/blade too), so he keeps front/34/back. Old views: art/sprites/_archive/v42_enemy_views/. Preview previews/v43_enemy_turnaround.jpg.
- v44 (2026-10-19 ~05:30 MDT): New TaskBot batches 4 + 5 + final rotation pass built (clear wins only; every sheet and every ArtBot-generated view re-checked by eye after the store mis-grab, all on-model). Real sides: stalkers mister_tally, lantern_man, the_long_man (hand head-cut for the side too: long_man_head.json side [0.07,0.13]), night_shift, the_crooner, dollmaker, fog_walker (bg-threshold cutout on all views incl. side), widow_web, the_hitchhiker (denim recolour), the_babysitter, ferryman_ash, moth_mother, the_quiet_kid, the_surveyor, stormcaller_sal, pale_jogger, scarecrow_tom, smiling_neighbor, the_tollkeeper (patch removed), ice_cream_man; hordes bone grunt/caster/elite, moss grunt/skirmisher/caster/elite, ash grunt/caster/elite, iron grunt; Leviathan side (torso-only widen; head/horn scale matches the front). 34: velvet_masque skirmisher_34_v3. Rotation list closed: 11 sheets final on their old 34 (ROTATION_AUDIT s10). Views lists: night_shift + mister_tally frames.json now list 'side'; full scan of all frames.json and 180 manifest entries: no side file missing from a views list, all .portrait entries present. Lily icons: assets/charm-ward.{png,webp}, way-token.{png,webp}, stat-attack.{png,webp}. Preview: previews/v44_enemy_sides.jpg. Old views: art/sprites/_archive/v43_enemy_views/.
- v45 (2026-10-19 ~05:50 MDT): bone_file skirmisher 3/4 = TaskBot skirmisher_34_v2 (ROTATION_AUDIT s11; checked by eye, real ~45° turn, on-model). New clutter set: 14 props at sprites/props/clutter_<id>/ (rubble_a/b/c, beam_pile_a/b, bone_scatter_a/b, cart_wheel, grave_marker_a/b, hay_bale, chimney_stack, plague_sacks, dead_crows) built by template2d/build_clutter.py from art-drop/modelsheets/clutter (front + 34 painted, *_v2 preferred: dead_crows dark soil kept, grave_marker_a lying flat 0.45 m); side = 34 mirrored, back = front mirrored; common baseline y=708 + MAPPING real heights -> m_per_px; front/34 share one scale; readability lift, ember/candle emissive, phone/ 50%, manifest props/clutter_<id> (author ArtBot; not added to Artbot2's props.items index). beam_pile_b 34 = flagged mirror placeholder (accepted, low pile; "flag" in frames.json + manifest). Preview: previews/v45_clutter.jpg (true scale vs a 1.8 m character).
- v46 (2026-10-19 ~06:20 MDT): QA-v44 fix pass (tasbot). H1: "faces" on EVERY frames.json (root, views/*, phone/): "left" = painted-sheet 34/side art faces image-left (players, hordes, lords, Stalkers, NPCs, buildings_v2/v3, clutter); "right" = Blender-rendered 3/4 (build25d/build25d_props YAW 45->90: v28+ buildings + Artbot2 buildings/props); "front" = no 34/side art. Runtime: mir = faces==='left' ? rel>0 : rel<0 (and the reverse for 'right'). H2/H3/M1-3/M6/M11/L5/L6/L13: template2d/repack.py gives every view of an entity ONE shared cell (w x h) and one base-centre pivot derived from the art (feet line = lowest solid idle row; x = lower-body median, leg-spread midpoint for quadrupeds), with >=8 px margin around every non-death frame; views rendered at a smaller cell_h are resampled to the front's px/m. make_enemy.py now renders on a generous canvas (lossless intermediate) and calls repack.unify at the end, builders no longer render 34/side/back at cell_h 128, and stale view dirs are deleted -> it sticks. Re-rendered (cuts): ash grunt/skirm/elite, iron grunt/caster/skirm, velvet grunt/skirm, fly skirm/elite, moss caster/skirm, bone caster, dt caster/elite, ice_cream_man, scarecrow_tom, the_quiet_kid, mister_tally, sister_hush, holy_knight; everything else repacked from its atlases (80 entities total, 0 views with differing cells). M4: dropped dt caster/elite + sister_hush 'side' (were 3/4s), velvet skirmisher back to its old 34 (34_v3 was a profile). M10: fly_court elite back to old 34 (flaming sword only in 34_v2). M12: moss skirmisher side dropped. M5: Belial defringed (post46.py: soft-edge RGB from nearest solid pixel). L2: butcher_hollow 34 colour-matched to the front. M7/M8: buildings_v2 size_m = opaque art width (front) x h x art width (side) (real sizes kept in real_size_m), glow detection relaxed per view + peak normalised (emax >=0.87 every view). M9: portrait.webp (bust crop from the front sprite) + .portrait for the 11 player entries and 3 NPCs. L8: 26 stale building entries removed. L10: trees/ravens frames.json views made explicit dicts. Not done: L1 (Lucifer side halo), L3 (shallow turns, need new sheets), L4 (side stride), L14 (identity drift needs sheets), haunts .portrait (L9/M9 haunts), atlas/deploy trims (L12, advice only). Preview: previews/v46_qa_fixes.jpg (v45 vs v46, all views drawn at the runtime front aspect). Old views: art/sprites/_archive/v45_views/, v45_buildings_v2/.
- v47 (2026-10-19 ~06:35 MDT): 6 landmarks from New TaskBot buildings_v3 (ruined_gatehouse, collapsed_church, tithe_barn, gallows_square, bell_tower, burned_manor) -> sprites/buildings/<id>_m (single variant), via build_bldg_v2.py --set buildings_v3 --scale .5 --variants m (*_v2 sheets preferred: gatehouse front_v2 + 34_v2, church 34_v2, bell_tower 34_v2). Canonical frames.json: front/34/side + back = mirrored front, one 320 cell for every view (consistent aspect), base-centre pivot, faces "left", amber emissive in every view, phone/ 50%, thumb. Game scale 0.5x of the MAPPING real sizes: height_m = 0.5 x real h; frames.json + manifest carry real_size_m (MAPPING w x h x d), game_scale 0.5 and size_m = opaque art width (front) x game h x art width (side) (the bell tower's rubble mound makes its art ~11.6 m wide). Preview: previews/v47_landmarks.jpg.
- v50 (2026-10-19 ~08:05 MDT): bell_tower n/m/w rebuilt from New TaskBot buildings_v3 front + 34_v3 + side_v3 (stair on the RIGHT face in all three; MAPPING updated). build_bldg_v2 prefers *_v3 > *_v2 > base. Game scale 0.5 (height_m 11.0, real 22 m). faces per view (checked by eye): front/34/side/phone = left (front amber window on image-left in 34/side; stair on the right). Root faces=left. Back = mirror of front (unchanged). Phone atlases + manifest entries for _n/_m/_w. Preview: assets/previews/v50_bell_tower.jpg. FACES table: bell_tower removed from the right list.
- v51 (2026-10-19 ~08:55 MDT): QA-v50-delta pivot fix (N-a / L5 / N-d). stance.py rewritten: foot blobs labelled as 2-D connected components on the bottom-band alpha (not a column projection), so tails/capes/weapon tips no longer merge with feet; drop the 35% area cutoff — pick the two lowest-reaching leg-like blobs, reject thin tips and very-wide horizontal strips (cape hem / tail / blade); foot-weighted blob centres; body-mass fallback when mid is far from the torso (25–70% height). View pivot = median of locomotion clips only (idle/walk/run); injured/hurt/attack get their own per-clip median and are re-centred onto the view pivot in repack. Thresholds use figure opaque width (Fw), not cell width (translation-invariant across repack). All 80 characters re-unified + phone atlases re-derived per-tile from full. bell_tower mirrored-view stair (known Low) left alone — needs a runtime change, not art.

Targets (body / IoU silhouette shift):
- Leviathan 34↔side: bodyΔ −0.004 m, IoU 34>side +0.06 m (was ~0.67 m; side was not re-centred).
- Belial 34↔back: bodyΔ −0.001 m, IoU 34>back +0.00 m (was ~0.8 m body; pivot was on the cape hem).
- Belial/Leviathan all views body_off ≈0; Beelzebub kept ≤0.08 m IoU.
- necro_f 34 run: em15 −0.043 / em10 −0.062 (raised foot still widens the 10% band; IoU run max +0.04).
- bone skirmisher back: em15 −0.109, em10 +0.359 (10% still catches one hind foot — pose limit; IoU 34>back −0.02).
- ash elite 34 injured stance +0.008 (was −0.19); fly elite front injured stance −0.006 (was −0.17).

Preview: assets/previews/v51_pivots.jpg (before v49 / after, Leviathan + Belial + necro_f + ash/fly elite injured).
- v52 (2026-10-19 ~09:20 MDT): QA-v51-delta N-f / N-g. stance.py prefers the 2-D foot mid whenever ≥2 clean leg-like blobs remain (bipeds + quadrupeds); torso fallback only on cape/tail/blade merges (wide strips); when feet and torso disagree by >0.08·Fw (~0.15 m) blend toward feet (0.75/0.25), or body-heavy (0.30/0.70) when a wide merge was seen. Injured still uses its own per-clip median and is re-centred onto the locomotion pivot. All 80 characters re-unified + phone atlases re-derived from full. N-g: iron_shades skirmisher + bone_file elite front got a lower-body midtone lift + cool rim (legs readable on dark ground; L≥40 figure height = 100% of figure_height_m).

Before → after (v51 c1867058 → v52):
- feet>0.15 m rows (em15 AND both-feet, same side): loco 44→18, injured 29→25 (remaining mostly lords cape/tail/blade + drowned hem; real foot slides fixed below).
- Leviathan 34↔side bodyΔ −0.004, IoU 34>side +0.06 (v51 body win kept).
- Belial 34↔back bodyΔ −0.028, IoU 34>back +0.02 (v51 body win kept); 34↔side bodyΔ −0.059 / IoU +0.24.
- bone skirmisher back: em15 +0.013 / em10 +0.48 (15% clears ≤0.1; 10% still one hind foot).
- ash elite side injured: em15/bf +0.10 (was +0.27).
- the_long_man 34: body +0.096, em15/bf ≈0 (was body~0 / em15 regress under v51 torso).
- Beelzebub atlas IoU max 0.10 kept.

Preview: assets/previews/v52_pivots.jpg.
- v53 (2026-10-19 ~09:50 MDT): QA-v52-delta M6 / N-d. Keep v52 foot-mid for idle/walk/run. Collapsed clips (injured/hurt/hit) and chain_lady use the v51-style torso centre; collapsed frames are re-centred onto the loco pivot by torso. Cross-view body-jump guard: if feet pivots would make pairwise body_off jump >0.15 m (0.10 m for Leviathan and bone_file skirmisher), that view falls back to torso. All 80 characters re-unified + phone from full. Belial 34↔side left alone (lean in the art).

Rendered-style body jump (4 cm grid IoU, v52 → v53):
- ash elite injured: 0.44 → 0.08; 34 injured body offset ≈0 (was +0.26)
- fly elite injured: 0.44 → 0.08
- bone skirm injured: 0.96 → 0.16; idle: 0.48 → 0.24
- bone elite injured: 0.32 → 0.12
- ash caster / fly caster injured: 0.16 → 0.08 / 0.04
- chain_lady idle: 0.24 → 0.12
- Leviathan worst: 0.20 → 0.12
- velvet elite / fly elite back injured stance on torso ≈0
- Belial 34↔side still 0.24 (art lean)

Preview: assets/previews/v53_pivots.jpg.

- v54 (2026-10-19 ~10:15 MDT): QA-v53 final pivot pass (N-f / N-i / N-h). Replaced the hard feet→torso locomotion guard with a per-entity 9-step minimax along the feet↔torso segment for bone_file skirmisher / caster / elite: pick the combo that minimises em15 feet jump subject to body-centre jump ≤0.15 m and silhouette IoU body jump ≤ all-torso (incl. mirrored qa_iou pairs). chain_lady stays torso; injured/hurt re-centre unchanged (v53). All characters re-unified + phone atlases re-derived. N-h: iron_shades grunt front got the same lower-body midtone lift + cool rim as v52 N-g (bot40 L≈65, pct>40=1.0; atlas figure height reads 1.8 m). Atlas IoU body (4 cm): bone skirm idle holds 0.24, inj 0.16; bone elite idle 0.24→0.08; bone caster idle 0.12→0.16; every other v53 body win holds (≤0.20 except Belial 0.24). Atlas loco feet>0.15 rows 9→3 (bone skirm/caster cleared). Preview: assets/previews/v54_pivots.jpg.

- v55 (2026-10-19 ~10:45 MDT): QA-v54 pivot close-out. Adopted tasbot's rendered metric (offline copy of qa-tasbot.html RGB>|bg|+18 masks + qa_rmask turn pairs) as the minimax objective (assets/template2d/rendered_metric.py); body ≤0.20 hard cap, feet/em15 second. Bone skirmisher: minimax could not beat v53 under the body cap → **kept v53 pivots** (idle/walk rendered body back to 0.20 from v54's 0.32/0.36). Bone elite: cannot reach ≤0.16 (34↔side art lean stays 0.20) → **kept v53**. Bone caster: **kept v54** (feet rows 4→0). Reverted fly_court caster + iron_shades skirmisher to v53 (v54 reunify noise). iron_shades grunt **side** got the same leg lift as the front (both ~1.81 m on dark-ground threshold). Preview: assets/previews/v55_pivots.jpg. **Pivot work is closing.** Residuals: N-f loco feet rows still ~35 (chain_lady 5 by design; drowned/velvet elite 4; Belial 6; Leviathan 6; ferryman 2; widow_web 4); bone elite 34↔side body 0.20 (art); bone caster walk body 0.16→0.20 trade for feet win; N-e phone stance noise; open Lows L1/L3/L4/L7/L9–L12/L14/I2/N-c.

- v56 (2026-10-19 ~12:20 MDT): NEW WORKSTREAM, player walk/attack animation. Split: ArtBot does assassin, barbarian, holy_knight (+ _f). Artbot2 does necromancer and sorcerer on the same schema.
  - **Diagnosis.** Player walk and attack frames came from the 3-layer puppet (lower / upper+weapon / head) moved as rigid pieces. There were no leg, arm or weapon layers, so there was no stride, no arm swing and no axe arc. Walk frame 4 was identical to frame 0, and every frame was a small translate/squash (barbarian side walk IoU vs f0 was ≥0.71, attack ≥0.66). The attack was a lean/bob with the axe locked vertical.
  - **Runtime on master is fine.** mapsprites.js avatar() plays walk (run when spd>2.6) at 10 fps × clamp(spd/1.4, 0.6, 1.6). worldfx.js fires the attack one-shot at 14 fps on stage open (:421) and on each hit (:465). sprites25d.js uses frame = floor(t·fps) % count, with puppet bob/lean only for missing clips. So the fix is art-side only.
  - **Sample: barbarian (male), side + front, walk + attack.** Key poses are 15 GenerateImage keys from the turnaround refs (turnaround/out/barbarian/side.png, modelsheets front.png). They were taken from the store attachments by mtime and each one was checked by eye.
    - Two wide keys (side impact/recover) went past the 148 px cell and were regenerated compact.
    - Two keys (side contact-B v2, front passing-B) came back as duplicates and were unused.
  - **Processing.** rembg isnet matte → LAB match to the view's sprite.png → one scale per view (side 140/655, front 130/663 crown-to-sole) → hip-locked x, sole on pivot row 165.
  - **In-betweens.**
    - down/up = feet-anchored squash/stretch.
    - Front passing B = part-rig leg mirror below the belt, right of the haft, with a cross-faded seam.
    - Side contact B = axe layer rotated 28° about the grip so it stays in the cell (hip nudge ≤0.5 px).
    - Attack ready frames = the crisp sprite.png idle pose.
  - **Clips.**
    - walk(8) = contact A, down, passing A, up, contact B, down, passing B, up, with opposite arm swing and the axe swinging forward/back.
    - attack(8) = ready, wind-up (axe cocked behind the head, two hands), coil, over-the-top, impact (axe to the ground at the front foot), follow-through settle, recover (axe hauled to the shoulder), ready.
  - **Kept.** Cell 148x168, pivot [74,165], clip names / start / count / fps, maps. frames.json gains only an "anim" note key.
  - **Maps and phone.** Normal/emissive regenerated per frame (make_enemy.maps + readability.rim_emissive). Phone atlases re-derived per tile (113x128, pivot [56.5,125.714]).
  - **Silhouette IoU vs f0 after.** side walk min 0.36, side attack 0.41, front attack 0.46, front walk 0.73 (front stride is toward the camera; it reads via knee lift, bob and axe sway).
  - **Scripts.** template2d/anim/v56_keys.py, v56_pack.py, v56_phone.py, v56_preview.py. Previews: assets/previews/v56_barbarian_anim.gif and v56_barbarian_anim.jpg.
  - **Known items.**
    - (1) The existing packed idle/run/hurt/victory/death tiles are soft and low-contrast next to the new frames. idle→walk shows a crispness step, so re-render idle/run from the same keys next.
    - (2) The 34 and back views are still puppet-rigid.
    - (3) barbarian_f, assassin and holy_knight are not started. Waiting for Ko's OK on this sample.

## v57 — player walk/attack rollout (2026-10-22, resumed after Ko's pause)
- **Resume state check.** HEAD was 21fbacf (v56); no v57 commits, previews or atlas writes existed. The web-art worktree had 53 tracked files deleted outside ArtBot (template2d/turnaround/out/* refs and 3d-archive/v4-v6_template/template/out/bone_file_grunt*), and art/template2d/turnaround/out was gone too. Restored them from HEAD (git checkout HEAD -- those paths; list in /workspace/artbot_tmp/v57_restored_list.txt) and copied turnaround/out back into art/. Nothing was discarded. Pre-v57 player views are backed up in /workspace/artbot_tmp/v57/backup/players_pre_v57.tar.
- **Method (same as v56).** Free GenerateImage key poses, no Pollen, every key and every sheet checked by eye. New in v57: 4-pose strips (one gen, 4 figures on flat grey) cut apart by component (template2d/anim/v57_keys.py). Refs are grey-bg turnaround/modelsheet images only, because the alpha sprite.png refs went off-model.
- **Packer.** template2d/anim/v57_pack.py with per-class config v57_cfg.py. Previews by v57_preview.py; phone by v56_phone.py.
  - idle(6) = crisp sprite.png pose with feet-anchored breathing, so idle/walk/run/attack share one sharpness.
  - run(6) = walk keys with forward lean (side/34 +5-6°) and lift/bob.
  - Auto-fit: a raised weapon that would leave the cell top shrinks that frame just enough.
### barbarian (male)
- **side walk.** 8 keys c1 d1 p1 u1 c2 d2 p2 u2:
  - c1/p1/c2(tucked) from v56; d1/u1 are a new strip; p2/u2 are new single gens.
  - d2 = c2 down squash (the d2 gen repeated c1's legs).
  - The old thin/turned frames 6-7 are replaced by on-model p2 (sx 1.08) and u2, with the same facing as 0-5.
  - IoU vs f0 = [1, .49, .48, .40, .52, .51, .56, .44], max 0.56 ≤ 0.6.
- **34 and back.** New walk + attack from 4-pose strips (34 ref turnaround/out/barbarian/34.png; back ref modelsheet back.png). 34 faces left like the sprite.
- **Front.** front walk/attack and side attack keep the v56 keys.
- **IoU vs f0.** 34 walk min .68, attack .40; back walk .86 (stride toward camera reads via legs and bob), attack .51; side run .37-.53.
- **Unchanged.** Cell, pivot, clip names, maps and schema are unchanged; frames.json gains anim.v57. Phone was re-derived (113x128).
- **Preview.** assets/previews/v57_barbarian_anim.jpg/.gif.
- **Known.** Back walk is subtle; back idle (sprite.png) is slightly warmer than the strip keys. hurt/victory/death tiles are untouched (still soft).

### barbarian_f
- **side walk.** 8 keys c1 d1 p1 u1 c2s d2(c2s squash) p2n u2 from GenerateImage strips (eadb1b76 c/p, 899325c6 d/u, 1f46fef8 p1n/p2n, e21d0992 c2s = axe carried on the shoulder). The first c2 strip repeated c1 (IoU .88/.92); the axe-swung-back c2n forced a ~9 px hip nudge and a tuck rotation left a ghost blade, so it was replaced by the shoulder-carry c2s (no nudge). IoU vs f0 = [1, .48, .47, .565, .42, .44, .48, .588], max 0.588 <= 0.6.
- **attack.** Side strip d4c1b81b (IoU min .35). 34 strip 215e782a (cut at x985; 34 recover re-uses mid because the gen switched hands). Front 69228aaa, back dd714738.
- **34/front/back walk.** Strips 8175ed86 / 7ad1ac3a / 711d877f. 34 faces left. Front/back walks are subtle (IoU ~.8-.9), and read through legs and bob.
- **Idle and run.** Rebuilt crisp from sprite.png and the walk keys. Same cell 144x168, pivot [72,165], schema and maps. Phone re-derived (110x128).
- **Preview.** assets/previews/v57_barbarian_f_anim.jpg/.gif.

### assassin (male)
- **Prowl walk/run (side).** 8 distinct keys rd1 ru1 q1 q2 rd2(-4° lean) ru2 q3 q4, from strips a77d53c8 (low crouch down/up) and 749c6d1c (crouched passing). Knees deep, torso hunched, arms tucked with the daggers close. The first upright-ish strip b3179de1 was rejected because its keys were too alike (IoU .67-.77); only its standing pose is used, as the scale reference (std = 530 px). IoU vs f0 = [1, .57, .49, .48, .56, .51, .49, .49], max 0.566 <= 0.6. Run = the same keys with an 8° lean and a 4-7 px lift.
- **Cross-slash (all views).** Wind-up with the daggers crossed over the hood, a sweep through the X, arms flung out at impact, then recover. Strips: side 6624476f (its 4th figure came out as a back view, so recover reuses q1), 34 7a84250c (cuts 644/955; a stray dagger fragment from the neighbour was dropped from 34_mid with v57_fix_drop.py), front f38c8d34, back c00e869c. Impact frames are drawn at sx .80-.86 so the outstretched blades fit the 96 px cell (new width auto-fit in v57_pack.tile shrinks only what is still too wide).
- **34/front/back prowl.** Strips efb8d6aa (34, crouched and facing left), f5ccfa31 (front, hunched with the arms tucked) and ea768a8b (back, hunched with the soles lifting). Walk IoU is subtle off-side (.68-.92).
- **Unchanged.** Same cell 96x168, pivot [48,164], clips, maps and schema. Phone re-derived.
- **Preview.** assets/previews/v57_assassin_anim.jpg/.gif.
- **Rejected gens.** 83372afb (cross-slash turned to front/right), 66756e47 and a0f6bb66 (upright, not prowling), and 4d2e7458 (34 copied the side profile).

### assassin_f
- **Prowl walk/run (side).** 8 keys rd1, ru1 (+6° lean), q1, q2 (-3°), rd2 (sx 1.1, +4°), ru2, q3, q4 (-3°). Sources: strip 381eaa2c (standing scale ref, std = 465 px, plus low down/up) and strip 6829c967 (crouched passing). The female gens were less varied than the male's, so small lean/stride offsets bring each frame under the limit. IoU vs f0 = [1, .55, .56, .53, .59, .59, .54, .54], max 0.592 <= 0.6. 90d9adca (upright high-knee poses) was rejected as off the crouch.
- **Cross-slash.** Strips 6818dea6 (side, recover in profile), 069cee8c (34, faces left), aa91d21b (front) and eb40f136 (back). Side attack keys at kmul .9 to match the walk scale. Impacts at sx .80-.86 to fit the 96 px cell.
- **Prowl, other views.**
  - 34: strip 38a0f0f0, crouched and facing left.
  - Front: strip cbad8ae8, a hands-together sneak with the daggers held at the chest, which reads differently from the male's tucked arms.
  - Back: strip cb0b82b8, which is upright. Gens 64a52f9e and c735caf6 were rejected because they copied the male body.
- **Unchanged.** Same cell 96x168, pivot [48,164], clips, maps and schema. Phone re-derived.
- **Preview.** assets/previews/v57_assassin_f_anim.jpg/.gif.

### holy_knight
- **Side walk.** An upright heavy armoured march with 8 keys: s1 (long stride, +3°), c1, p1, k1 (knee raised, sx 1.1, -3°), c2 (-3°), a squashed c2 (-5°), p2 and u2. They come from 2 GenerateImage strips:
  - 649ad369: standing scale ref plus contact/passing.
  - d8903ee5: long-stride / knee-up march.
  - IoU vs f0 = [1, .56, .55, .52, .58, .60, .55, .57], max 0.596 ≤ 0.6.
- **Rejected walk keys.**
  - 61390747 (d/u strip): every key sat at IoU ≥ .64.
  - The deep crouch "cr" read wrong for an upright knight.
- **Shield.** It stays on the near arm, as in the side turnaround and sprite. Every gen asked to push it "in front" but still drew it on the near arm, so it is kept on-model. In the 34 and front views the shield is held forward across the body.
- **Shield-braced longsword attack.** Shield up, sword wound high, overhead, a diagonal slash down to the left, then a guard with the sword upright behind the shield. Strips:
  - 997ced79 (side; cuts [575], the neighbour's scabbard tip and boot fragment removed)
  - 52b98835 (34, faces left)
  - 9d40810b (front)
  - 2270e4d5 (back): mirrored with the new v57_keys `flip` option so the shield sits on the on-model arm, cuts [270]. Its 4th figure had turned to the front and is skipped; recover = mid.
- **Size match.** Per-strip kmul is set from the halo-ring diameter.
- **Halo fix.** The gens paint the halo as a filled warm glow disc. The new v57_keys `halo_hollow` and `keep_bg_holes` options clear the glow inside each ring ellipse, keeping the ring and the helmet, so it matches the hollow on-model halo. Both options are opt-in, so older classes are unchanged.
- **Unchanged.** Cell 112x176, pivot [56,165], clips, maps and schema. Phone re-derived.
- **Preview.** assets/previews/v57_holy_knight_anim.jpg/.gif.

### holy_knight_f
- **Side walk.** An upright armoured march (bare-headed, hair swinging, shield carried forward) with 8 keys: s1 (long stride, +4°), c1, p1 (-2°), k1 (knee raised, sx 1.1, -4°), c2, a squashed c2 (-3°), p2 and k2 (sx 1.1, +8°). They come from 2 GenerateImage strips:
  - 97c5e6d1: standing scale ref plus contact/passing.
  - 4f452396: long-stride / knee-up march.
  - IoU vs f0 = [1, .586, .53, .595, .584, .59, .544, .564], max 0.595 ≤ 0.6.
  - s2 was dropped: it scored IoU ≥ .61 at every lean/stretch variant. Run = s1 k1 p1 c2 k2 p2 at lean 5 with lift.
- **Shield-braced longsword attack.** Shield up, sword wound high, overhead, a diagonal lunge slash, then a guard with the sword upright. Strips:
  - e10b509c (side, cuts [600])
  - 29be7399 (34, cuts [600])
  - ff9a86ff (front)
  - 9ee4ce18 (back)
  - Walk strips for 34/front/back: 2eadff21, e004462b, ab273193.
  - Blade tips that overlapped a neighbour were erased with fix_blade: side_mid (530 460 605 525) and 34_mid (545 415 605 475). This leaves a tiny notch in the side_mid cape.
- **Impact fit.** With its outstretched blade, the impact lunge was wider than the 96px cell, so pack's width-fit shrank it to 63% height. The side and back impact blades are now rotated toward the ground about the grip with the existing `tuck` op (side +32°, back -20°). Front uses isx .9 and back isx .95. The impact lunge is now 111–126 px tall, a natural crouch at matching head/halo size.
- **Size match.** Per-key kmul is set from the halo-ring diameter against the view's walk strip. All strips use the `halo_hollow` and `keep_bg_holes` options, so the halo is the on-model hollow ring.
- **Unchanged.** Cell 96x172, pivot [48,168], clips, maps and schema. Phone re-derived.
- **Preview.** assets/previews/v57_holy_knight_f_anim.jpg/.gif.

## v58 — holy knight polish
### holy_knight
- **Shield now carried forward in the side view (walk, run, attack), to match the 34/front views.** The generator again drew the shield on the near arm, even with references and an explicit prompt (c6901eb0, rejected). So the side view is now composited:
  - Shield-less GenerateImage side keys with the near forearm raised forward and the fist closed: 361c58f2 (walk), 9984cf80 (long stride / knee-up) and 0fa68207 (one-handed sword attack). 82e17967 was rejected because the sword was held two-handed.
  - New v58_shield.py cuts the on-model kite shield from the v57 side_std key and places it in front of the torso on each key.
  - The shield is foreshortened to 0.6 width so it reads as turned forward, with a darker trailing rim for thickness. Its grip sits on the fist, with a small per-key tilt.
  - The forearm goes in behind the shield. On impact the sword blade is pasted back in front of the shield, so the slash crosses the body.
- **Side walk.** 8 keys: hns1 (+5°), hnb, hnk1 (knee up), hnd, hna, hnk2 (+3°), hnc, hn0.
  - IoU vs f0 = [1, .526, .577, .535, .549, .534, .562, .512], max 0.577 ≤ 0.6.
  - Run = hns1, hnk1, hnd, hna, hnk2, hnc at lean 4–6 with lift.
- **Side attack.** ready → wind-up (shield forward, sword high) → overhead → impact (lunge slash in front of the braced shield) → recover (sword upright behind the shield rim) → ready.
- **Idle.** The idle (and the attack's ready bookends) stays the on-model sprite.png pose, with the shield resting on the near arm like the 34/front idle. The shield is raised forward as he sets off or braces.
- **Unchanged.** Front/34/back; cell 112x176, pivot [56,165], clips, maps and schema. Phone re-derived.
- **Preview.** assets/previews/v58_holy_knight_anim.jpg/.gif. The preview header now reads its version from the output filename.

### holy_knight_f (v58)
- **Cape notch fixed.** The notch in the side overhead ("mid") frame came from the v57 blade-tip erase. It is now filled with cape texture cloned from 10–13 px to the left, using the new v58_patch.py with polygons in side_mid key coords.
- **Back walk sliver removed.** The thin light "sliver" beside the leg in back walk frames 2–5 (and the back run) was the flat grey gen backdrop seen between the sword arm and the body, which the matte had kept opaque. The new v58_bghole.py clears flat, low-chroma, backdrop-coloured enclosed holes: back_p1 lost 1 hole (879 px) and back_c2 lost 2 holes (1125 px). back_c1 and back_p2 were already clean.
- **Unchanged otherwise.** Side walk IoU is still max 0.595. Cell 96x172, pivot [48,168], clips, maps and schema. Phone re-derived.
- **Preview.** assets/previews/v58_holy_knight_f_anim.jpg/.gif.

- v58b holy_knight (Oct 22): side-view shield pop removed. Side idle (BREATH squash) and the attack start/end 'ready' frames now use the v58_shield.py shield-forward composite key hn0 instead of sprite.png (which carries the shield on the near arm), so idle -> walk/attack no longer pops. hurt/victory/death side clips (previously old soft v38 tiles with the near-arm shield) were rebuilt from the same composite keys via new opt-in per-tile fx in v57_pack.py (6th plan element dict: tint flash, gold sparks, ember noise dissolve): hurt = white flash + red recoil (hn0, lean back), victory = hn0 -> hnrecover sword-up salute with gentle gold glow + sparks, death = red hit, sag/lean back, ember dissolve top-down to gold sparks (ends empty like before). Other views and the side walk/run/attack frames are unchanged (side walk IoU vs f0 max 0.577). Phone atlases (all 4 views) + previews/v58_holy_knight_anim.jpg/.gif rebuilt. Backups: artbot_tmp/v58/v57_pack_pre_fx.py, players_pre_v58.tar. Known: the hurt/victory/death tiles are procedural fx on composite keys (no new generations); preview header still says "idle from on-model sprite.png" (true for front/34/back only); _f holy knight unchanged.

- v59 (Oct 22): merged origin/artbot2 @ f0663052 (Artbot2 v13+v14; merge-base f308612f0) into artbot, no push. Conflicts: (a) 506 Artbot2-owned building/prop/haunt frames.json (add-faces on both sides; theirs adds faces_note, v13 building back source strings, ghost_wagon faces right vs our v46 front) -> took artbot2's (author ownership; ours had no keys they lacked). (b) 96 player atlases necromancer/necromancer_f/sorcerer/sorcerer_f (albedo/normal/emissive full+phone) -> took artbot2's per Artbot2; OUR frames.json (pivots/pivot_rule/faces, unchanged by them) kept. Verified: all non-walk/attack tiles alpha-IoU>0.97 vs ours (built on our atlases); only tiles 6-13 + 20-27 changed; feet sit on our pivots (lowest px within ~1-5 px of pivot_y; exceptions: sorcerer + sorcerer_f side walk tile 12 floats ~11 px (forward-pitched stride), necromancer_f attack tile 27 dips ~4 px below in 34/side/back). (c) manifest.json -> tools/artbot2/merge_manifest.py --side artbot, identical to our merge_manifest_artbotside.py: 274 entries, 0 of ours lost (hordes 32, player 11, lords 4, stalkers 30), only the 24 Artbot2 building entries changed. barbarian/assassin/holy_knight (+_f) untouched. Preview assets/previews/v59_all_classes_walk.gif (10 classes, side+front walk, feet-aligned). Looks off: necromancer(+_f) and sorcerer(+_f) side walk mid-stride frames pitch the whole body ~25-30 deg forward (rigid tilt, reads as toppling); those 4 classes read murkier/greener than the other 6; Artbot2 committed two __pycache__ .pyc files (assets/sprites/src/__pycache__). art/ tree: 4 classes' atlases synced from web-art (backup artbot_tmp/v59/players_pre_v59.tar).

- v61 (Oct 22): merged origin/artbot2 @ 88b5d2e6 (Artbot2 v16 necro/sorc M+F rebuilt with an ArtBot-style key-pose template, tools/artbot2/anim_template.py) into artbot, no push; no conflicts, 0 deletes. Only necromancer/_f, sorcerer/_f (idle/walk/run/attack tiles 0-27, full+phone) + 4 tools/artbot2 files changed; frames.json only gained an "anim.artbot2_v16" note (cell/pivot_px/pivot_rule/faces/clips identical to ours); other 6 classes byte-identical. Feet: idle/walk/attack tiles bottom at pivot_y-1; run tiles 15/16/18/19 lifted 5/8 px (airborne, intended). Side walk alpha-IoU vs f0 (ours <=0.6, holy_knight max 0.577): necromancer max 0.906 (mean f1-7 0.815), necromancer_f 0.885 (0.80), sorcerer 0.911 (0.82), sorcerer_f 0.94 (0.82) -> ALL >0.65; the walk is 4 key poses each held 2 frames (f1~f0, f5~f4), legs mostly hidden by robes. Front walks IoU 0.73-0.96 (barely move); back 0.83-0.95. Eye check at 2x: v16 is far better than v15 (crisp, on-model faces/staff/skull lantern/book glow, no smear or blur, no whole-body toppling); attacks read well (staff raise + green skull burst; book cast with blue bolt). Weak: choppy 4-pose side stride, near-static front/back walks, light staff/backdrop sliver beside the leg on necromancer(+_f) side walk frames 2-3/6-7. Previews: previews/v61_necro_sorc_anim.gif (4 classes side walk/front walk/side attack, 1078x865, 1.40 MB), previews/v61_all_classes_walk.gif (10 classes side walk, 1970x280, 0.86 MB). art/ tree synced (backup artbot_tmp/v61/players_pre_v61.tar).

- v62 (Oct 22): necromancer, necromancer_f, sorcerer, sorcerer_f walk + run (all 4 views) rebuilt by ArtBot to the v57 standard. Artbot2 v16 idle/attack/hurt/victory/death tiles kept (only re-encoded by the pack, ~1 premultiplied level). Each view's 8 walk frames come from distinct GenerateImage key poses (free; v16 frames + turnarounds as refs; no Pollen), cut with v57_keys.py, cleaned with v58_bghole + new v62_defringe.py (tones down the light cream hem/halo edge band), colour-matched to the v16 idle (v57_pack tone_ref 'idle'), feet on our pivots, normal/emissive + phone atlases rebuilt. New tools in template2d/anim: v62_eval.py (key IoU matrix + sheet), v62_fit.py (lean/scale search under an IoU target), v62_defringe.py, v62_mirlow.py (mirrors the coat+boots below 58% height about the boots' centre so the other leg leads in front/back keys without moving the book hand; union cross-fade at the seam). Walk alpha-IoU vs f0 (f1..f7):
  necromancer (c3c11a72d): side max .598 [.577 .566 .568 .588 .598 .591 .578]; front .66-.78; 34 .70-.82; back .60-.78. Staff-crutch shamble (lean <=6 deg on tiles), staff plants, lantern swing; the side-walk light sliver is gone (new keys + bghole).
  necromancer_f (ebe4d08a5): side max .591; front .59-.73; 34 .64-.84; back .53-.76. front fa1/fa3 are near-twin gens (IoU .94) told apart only by shoulder tilt.
  sorcerer (6a3fb499d): side max .595 [.595 .566 .567 .559 .543 .556 .575]; front .61-.85 (fb2->fb3 .85); 34 .70-.87; back .59-.79. Front 4 strips, other-leg half via v62_mirlow; upright glide, leans <=4.
  sorcerer_f (772ce8eea): side max .586 [.566 .514 .445 .416 .586 .567 .5]; front .65-.78; 34 .66-.81; back .53-.71. 3 side + 3 34 strips (a 34 strip with near-twin poses was replaced); side stride keys +4% (c1 +7%) so the glide keeps its height; side f0 is the feet-together passing pose.
  Runs: run6k (6 keys, lift 0/5/9). Previews (4424fa481): previews/v62_necro_sorc_walk.gif (4 classes x side/front/back, 0.60 MB), previews/v62_all_classes_walk.gif (10 classes side walk, 0.50 MB). Backups: artbot_tmp/v62/players_pre_v62.tar, v57_cfg_pre_v62.py, v57_pack_pre_v62.py, keys_raw/. Honest vs v57: side walks meet <=0.6 and read as real 8-pose strides; front/34 IoU stays high (.6-.87) because long robes hide most of the leg silhouette, so front/back motion comes from hem swing, boot alternation, head bob and shoulder tilt rather than big silhouette change; v62_mirlow halves can show a faint seam at the coat flare; tile tone is matched by mean but gens are slightly crisper/browner than the v16 idle.

## v63 (2026-10-22 ~21:50 MDT): Map Bot speed + FX (ref mapbot 8e190314d). build-dev3.sh untouched.
- Speed 1 (8ea655267): <name>.webp + <name>.avif next to tatter.png / land-cracks.jpg / npc-*.png (Pillow 12.3; webp q86 a95, land-cracks q80; avif q70).
  tatter 453925 -> webp 144664 / avif 129004 (PSNR 37.9/38.1, alpha max diff 0/9). land-cracks 213790 -> 161960 / 175461 (36.6/41.7).
  npc-* 1566099 total -> webp 291868 / avif 209202 (PSNR 33.9-37.6; webp alpha max diff 1). Eye-checked (artbot_tmp/v63/parity.jpg).
- Speed 2 (913e811bf): the "player view sheet without phone" = views/<v>/sprite.png (classAvatarArt DOM hero). Added views/<v>/sprite.webp (full, q88) + views/<v>/phone/sprite.webp (256 px tall; hero shows at ~61-120 css px) for all 10 classes + avatar x side/front/34/back (avatar has no side) = 43 views.
  43 sprite.png 20.08 MB -> sprite.webp 2.75 MB, phone/sprite.webp 0.52 MB (back e.g. sorcerer 429599 -> 61684 / 10.7K). Min visible PSNR 37.8. Phone atlas_*.webp already existed for every view. sheet.png (class roots) not used by Map Bot; left as is.
- Speed 3 (bba42f6f5): KTX2 via toktx 4.4.2 (KTX-Software release binary, /workspace/tools/ktx). atlas_albedo/emissive -> ETC1S (clevel 2, qlevel 192), atlas_normal -> UASTC q2 RDO 1.0 + zstd 19, linear OETF.
  Player atlases full + phone (258 files, no mips: frame bleed); terrain from mapbot 8e190314d assets/terrain/** (52 files, --genmipmap) written to artbot assets/terrain/<same path>.ktx2 (no manifest edits; webp/jpg/manifest stay on mapbot).
  Download bytes webp -> ktx2: player albedo full 4.32 -> 6.41 MB, phone 3.86 -> 4.51; emissive 0.21 -> 0.78 / 0.12 -> 0.49; normal 0.43 -> 2.88 / 0.22 -> 1.85; terrain albedo 2.61 -> 2.32 / 0.69 -> 0.76; terrain normal 15.81 -> 16.79 / 4.00 -> 4.25. Total 32.28 -> 41.03 MB.
  GPU memory is the win: RGBA8 ~566 MB -> ~146 MB for the full set (1 B/px transcoded vs 4 B/px, terrain + mips). Decoded parity (ktx extract): albedo 35.4 dB, normal 40.5, terrain 39.2. Map Bot needs KTX2Loader + basis transcoder (not in vendor yet).
- FX (e82e1f77b), under assets/sprites/fx (Map Bot's sprites25d paths) + manifest entries:
  fx/loot_beam: beam 64x256 greyscale on black (additive, tint by rarity; pivot bottom-centre), glint_band 64x64 (scroll up the beam), glint_strip 8x32px star twinkle + glint_strip.json. Procedural.
  fx/loot_pop: coin/gem/rune/bone 32px .png/.webp (1px dark outline, contrast lift), 4-cell atlas + frames.json, rune emissive, 128 masters in _src. Free GenerateImage dd8728d3af30e4ca.
  ravens/raven_circle: 8 frames 128 cells, seen from below, one CCW orbit r=26 px with 2 wingbeats (span foreshortening), pivot = orbit centre; flat normal. GenerateImage 618a301682d859c6 + procedural orbit.
  fx/area_banner: ornament 512x64 + @2x 1024x128, transparent, exact mirror (max diff 0), tinted #dccba4 (banner text). GenerateImage 0030de26609b6bc3; arms stretched about 2.3x horizontally to fit 8:1.
  Preview: previews/v63_mapbot_fx.jpg. Tools: artbot_tmp/v63/{speed1,speed2,ktx,fx,prev}.py. manifest backup artbot_tmp/v63/manifest.json.bak.
- v63 correction: GPU RGBA8 total for the KTX2 set is ~582 MB (base levels, no mips), not ~566; transcoded ~146 MB.

## 2026-10-22 ~22:30 MDT: integrate-v63
- Branch integrate-v63 @ 9728b614c, pushed. Base: origin/master 46ed32934. Merged origin/mapbot (contains artbot v63) through becb322ef, plus cherry-picks of Lily's npc/land-cracks/tatter WebP commits (her blobs win). Also a classAvatarArt full-path PNG fallback (refcheck fix). Built with a copy of build-dev3 (missing 0). tools/perf/integrate_v63.py: 24/24.
- Handoff: /workspace/lifecraft/handoffs/artbot-2026-10-22-integrate-v63.md (it includes the 2-hunk resolution for merging into Lily's master after Map Bot's ravens commit). KTX2 skipped: no loader on the box.

## v65 (2026-10-23 MDT): raven redo (Blender 3D raven, 9 clips x 5 views), branch raven-v65
- New set sprites/ravens/raven_v65 (manifest entry ravens/raven_v65). ravens/raven + ravens/raven_circle KEPT, marked legacy:true + superseded_by + legacy_note (no deletions).
- Template: assets/template3d/raven/ (raven_build.py model/rig/materials, raven_clips.py poses, raven_scene.py lights/camera, raven_render.py, raven_pack.py, raven_qa.py pass 1, raven_qa2.py pass 2, raven_common.py tone, raven.blend keyed timeline). Blender 4.2.3 Cycles CPU 48spp + OIDN, seed 7, 384px render -> 192px cell.
- Raven: common raven, near-black albedo (~.016), blue->violet specular-tint iridescence (Layer Weight facing ramp; thin film dropped: orange leak), wedge tail, heavy beak, hackles, fingered primaries, ember eye in emissive only. Lights key/fill/rim + rim light-linked off the flight feathers (rimw .7 on wings/tail) so wing cards never read as silver blocks.
- Atlases per view views/<v>/atlas_{albedo,normal,emissive}.webp (8 cols x 13 rows, cell 192px, 1536x2496), phone views/<v>/phone/ (96px cell, 768x1248), PNG masters _png/<v>/. Root frames.json maps -> views/34 + views dict. Views side/34 face LEFT (mirror x for right), front, back, below (head up). Ortho 1.24 m = cell_m/height_m.
- Clips (frames@fps): flap 16@12 loop, glide 8@8 loop, bank_left 8@8 loop, bank_right 8@8 loop, takeoff 16@14 once, land 16@12 once, perch_idle 12@6 loop, hop 10@12 loop, caw 8@9 loop = 102 frames/view.
- Pivots: flight clips = cell centre (body), perched clips (perch_idle/hop/caw) = feet projection (pivot_px per clip in frames.json). takeoff/land carry root_offset_m per frame (body vs perch contact, m: fwd,side,up); takeoff f0 == perch_idle f0, ends into flap f0; land starts at glide f0, ends on perch_idle f0.
- Tone: exposure 1.70 (pack time); back view 1.00 (broad lit mantle read grey 1.4x); bank exposure per clip+view: side bank_left .80, side bank_right 2.30, 34 bank_left 1.10, 34 bank_right 2.00 (camera-fixed key hits banked wing tops in bank_left, undersides in bank_right). Constant per clip -> no in-clip flicker.
- QA pass 1 (raven_qa.py on _png): seam/mean flap .77-1.31, glide 1.28-1.54, banks 1.19-1.53, perch_idle .85-1.08, hop .30-.79 (seam/nb 1.05-1.18), caw .23-.66 (seam/nb .45-1.01, eased rest); seam vs neighbour steps .90-1.50 for all loops; perched centroid jitter <=2.3 px except hop (jump arc 14 px) and caw front 6.4 px.
- QA pass 2 (raven_qa2.py, independent: decodes shipped WebP from frames.json only, luma RMS on another bg, alpha IoU, bbox jump, feet row, phone-vs-full): seam_ratio flap .76-1.05, glide 1.13-1.29, banks 1.08-1.35, perch_idle 1.13-1.46, hop .83-1.00, caw .60-1.02; phone vs full alpha err <=.005; perched feet row == pivot_y +0..+2 px in side/34/front (back/below lowest row is the tail).
- Eye check at 64 (phone) and 128 px, every clip x view, both passes. Weak spots: perched bird is small in the shared flight cell (~35-40 px tall at 192, ~12 px at 64 phone); takeoff f7->8 big wing step (min IoU .22); bank_left side still reads a little greyer (sunlit wing tops); back view has a slightly plastic grey sheen on the mantle; WebP total ~4.4 MB full+phone (normals are 40% of it).
- Previews: previews/v65_raven_<clip>_<view>.gif (45) + previews/v65_raven_sheet.jpg. Scratch: /workspace/artbot_tmp/v65 (final3 npz renders, qa1_final/, qa2_final/, PROGRESS.md).

## v65b + v65c (2026-10-23 MDT): raven quality passes, branch raven-v65 (v65b final commit 7c082fe2e was lost in a box restore; its changes are in WIP eb6ac0995 + this pass)
- v65b: near-black spec-gloss plumage, feathered underwing, heavier head/bill, wedge tail, upright perch, per-clip perched framing (frames.json clips[c].cell_m: perch_idle .62 / hop .84 / caw .68 m vs flight 1.24 m), bounce light, no per-clip exposure hacks.
- v65c perched: fold shape keys on raven_lesser/raven_wingarm/raven_wing/raven_shoulder (value = wing fold) so folded wings hug the body (old "epaulets" = lesser coverts fanning out); wing_fold sweep 78 / wrist 179, L wing +1.5 so primaries cross over the tail; side-pocket shoulder cards (rounded shoulder); scapulars 3 rows x 5 round-tipped cards; raven_breast 44 lanceolate cards + 3rd hackle per neck bone (shaggy throat/breast outline); M_COAT anisotropic (UV tangent) + per-card lift tilt = small glossy streaks instead of a broad chest sheen; feet visible from the front.
- v65c flight: side view = 22deg up, 12deg behind the beam (VIEWS side (22,102)); far wing shows above the back on the upstroke, hidden behind the body at mid-downstroke (physical). Bank lighting: set_view rolls all lights about world X by -1.5 x RC.LIGHT_ROLL (bank_left -32 / bank_right 32) -> left/right luma ratio 1.02-1.11 in all views (was 1.8). Takeoff 27 f (stroke 19 f), max step matches flap (34: 61.8 vs 62.1; side 38.2 vs 36.4).
- 113 frames/view: flap 16, glide 8, bank_left 8, bank_right 8, takeoff 27, land 16, perch_idle 12, hop 10, caw 8; 15 rows x 8 cols; 384px/48spp Cycles+OIDN -> 192 cell (phone 96).
- Previews: previews/v65c_raven_review.jpg, previews/v65c_perched_closeup.jpg (4x cell crop + 64px x12), v65_raven_<clip>_<view>.gif, v65_raven_sheet.jpg. Scratch /workspace/artbot_tmp/v65c (render/, qa1/, qa2/, PROGRESS in /workspace/artbot_tmp/v65/PROGRESS.md).
- Known weak spots: folded-wing outer edge from behind still reads as a smooth panel; banks darker than glide in back/below (~.09 vs .15 luma); perch_idle ruffle maxstep/mean 2.3-2.8; perched front figure small in its cell at 64px; light-roll K is empirical.

## v65d (2026-10-23 MDT): raven polish pass, branch raven-v65
- Back view: new raven_wingcov.L/R = 30 stepped covert-tip cards per side along the folded wing's outer edge (placed in the perch_idle fold pose, rigid to the nearest wing bone; fold shape key value ss01((fold-.75)/.25) so they vanish as soon as the wing lifts). No smooth raven_wing panel left in back/34 perched.
- Glint damp: M_COAT rough .30 / aniso .55 / spec .36 / coat .05 (was .2/.75/.42/.07); coat-card random tilt x.4 on back/mantle. Flicker metric (QA2 flicker64: 64px, static-ish = opaque 3 frames + normals within ~3.6deg, motion-compensated; d2p99 = 99th pct temporal 2nd difference, pops = % > .08). Mantle band only, perch_idle: back d2p99 .043 -> .033, 34 .044 -> .039, pops <=.12%. Whole-bird perch_idle: side .041, 34 .024, front .022, back .045 (head look-swing + primaries during ruffle = motion, not glints). caw/hop numbers are motion-dominated (few static px).
- Perched framing per VIEW (frames.json views/<v> clips[c].cell_m = height_m): perch_idle side .62 / 34 .50 / front .30 / back .54 / below .62 m; hop .66-.84; caw .30-.68. Front perched bird now fills the cell (breast shag reads at 64px).
- Feet pivot: perched pivot_px = measured perch contact: x = centroid of toe/tarsus verts within 6 mm of the lowest, y = lowest projected band vertex per view (the near foot's bottom). QA1 geometric contact vs pivot 0.0 px (hop .26 px); QA2 image feet bottom row vs pivot_y: side .4, 34 .8, front .05 px (back: feet hidden by tail; below: n/a).
- perch_idle easing: look tanh(1.5 sin p), ruffle von-Mises k 1.8 -> QA1 max step / mean 1.83-2.04 (was 2.3-2.8); the low step at the ruffle peak is the direction reversal.
- Banks: BANK_GAIN back 2.2 / below 2.4 when rolled -> bank/glide luma back 1.07/.97, below 1.02/1.05 (was ~.65). Front banks .89/.84 (not changed).
- Side flap mid-downstroke far wing hidden behind the body: accepted (anatomically occluded at 22deg/102deg view).
- Previews: previews/v65d_raven_review.jpg, previews/v65d_perched_closeup.jpg. Scratch /workspace/artbot_tmp/v65d (render/, qa1/, qa2/, flick.py, mantle.py, popmap.py).
- Weak spots: perched front silhouette is broad/owl-like (wide shoulders, round belly, spindly legs) now that it is framed large; caw back pump shows small mantle pops (motion); front banks ~15% darker than glide.

## v65e raven - perched front fix (Oct 23 2026, ArtBot)
- Refs compared (Wikimedia Commons, saved in artbot_tmp/v65e/ref): C. c. clarionensis perched frontal (body width ~0.55 of height, folded wings flush forming the sloping sides, narrower belly, short tarsus under feathered thighs, stout grey toes, small head narrower than the shoulders); 'Raven portrait' frontal head (flat broad crown, eyes on the sides, bill = short thick triangular wedge at the camera with pale sheen edges, nasal bristles over the base, shaggy hackle beard).
- Mechanism: perched-only 'slim' shape key (raven_build.py, body-family objects ride on top of the fold key) + sh bone tuck RAVEN_SH_IN .032 x slim x fold (raven_scene.py); pose param slim = 1 perched, 0 flight, eased in takeoff/land. Flight geometry unchanged.
- Shape: lateral taper table KY (pear: full chest, narrower belly), crown flattened (.80), bill base x1.34 wide / x1.12 deep, bristle tuft fanned + lifted 7deg, eyes flush with head sides (iris faces sideways), hackles x1.4 longer, trousers x1.3, tarsus/toes x1.45, 9 thigh-feather cards per leg, voronoi scute bump on leg material.
- Pose: perch BP/NP/HP 48/-20/-16 (env RAVEN_PERCH) - more upright, bill axis ~6deg below horizontal so from the front it is a short wedge; perch tail spread .06; caw tail fan/wing lift reduced.
- Measured front perch_idle: width/body height ~0.60-0.64 (incl. small covert tips), was ~1.3.
- ONE cell_m per perched clip in all views (max of the per-view extents): perch_idle .58, hop .80, caw .66. Front perched bird now fills ~52% of its cell height (was ~100% at .30) - the price of a constant size across view blends.
- QA2 perch_idle flicker64 d2p99 side .0498 / 34 .0187 / front .0201 / back .0634 (v65d .0405/.0244/.0224/.0453); mantle band back .039, side .047. Back regression is at the crossed wing tips over the tail during the ruffle. Feet row vs pivot ~1.0-1.2 px.
- Full re-render (all clips; the leg material change touches flight frames too). Previews: v65e_raven_review.jpg, v65e_perched_closeup.jpg.

## v65f raven (Oct 23 2026, branch raven-v65, worktree web-raven) — perched polish
- perch_idle ruffle: hand/primaries move less (flap 10->9, twist 6->4, wrist/sweep/elbow halved); tail ruffle a bit larger so the ruffle still reads. A smooth phase lag of the primaries behind the body was tried (RAVEN_RL_LAG .03/.10) and MEASURED WORSE in back view (lagging primary edges slide over the tail) -> lag 0.
- perched-only gloss damping on M_FLIGHT (wing + tail feathers): Attribute node reads object prop 'slim' (keyed per frame; wings only while folded, ramp fold .6->1) -> +.36 roughness, specular/coat/barb-bump x0 at full slim. Flight frames bit-identical to v65e.
- head look swing 24->18 deg yaw, tanh k 1.5->2 (nape gloss popped in side view on the swing).
- shoulder covert tips: wingcov cards pressed onto the folded-wing envelope (<=1.2 mm proud, 28/27 of 28 cards pressed) -> no 1-2 px tips at the shoulders.
- hop: half-open wings get fan .9, curl +10, sec_curl +4, hand bend/ftwist + per-feather flutter -> cambered, fanned, separated primaries (no planks).
- QA (shipped atlas, QA2 flicker64 d2p99): perch_idle back .0634(v65e)->.0410, side .0498->.0383 (targets .045/.041); independent flick.py back .0834->.0571, side .1027->.0563. Metric noise ~±.003 (WebP).
- feet: QA1 geometric contact vs pivot 0.00 px (perch_idle/caw), hop <=0.23 px; QA2 now also prints the silhouette bottom-EDGE gap (row index+1 - pivot_y; the pivot is an edge coordinate, the old row-index print read ~1 px high by convention): side/34 <=0.10 px, caw/34 0.68 px; front/back/below not measurable by silhouette (tail hangs below the toes / feet hidden).
- previews: v65f_raven_review.jpg, v65f_perched_closeup.jpg. Scratch /workspace/artbot_tmp/v65f.

## v65g raven (Oct 23 2026, branch raven-v65, worktree web-raven) — hop wing coverts
- hop back view: the inner-wing upper coverts read as flat rectangular slabs (equal-length covert stacks seen edge-on). Now a hop-only 'hopcov' shape key on raven_wing.L/R (build: wing_parts(alt=True), same topology, basis drift 0) turns the primary, greater, median and tertial covert rows into shorter, round-tipped (tipr +.42), staggered-length (±10-14 %), more curled (bow +.10) cards with a bigger step between rows -> overlapping scalloped rows that curve with the wing. Value = the hop wing-open amount (0 at hop frame 0, so the perch<->hop hand-off is unchanged).
- re-rendered hop only (50 frames); every other clip bit-identical to v65f (QA1 rows identical; QA2 non-hop rows differ only by atlas-wide WebP noise <=.004).
- QA2 flicker64: perch_idle back .0410 / side .0379 (targets .045/.041 still met); hop side .1015 -> .0662, back .0747 -> .0650 (few static px). Feet: QA1 0.00 px perched, hop <=0.23 px.
- ember eye glint kept by decision (Ko's gothic spec).
- previews: v65g_raven_review.jpg, v65g_perched_closeup.jpg. Scratch /workspace/artbot_tmp/v65g. Map Bot hand-off: /workspace/lifecraft/handoffs/artbot-2026-10-23-raven-v65.md

## perch-anchors (Oct 23 2026, branch perch-anchors from artbot @356dea6a6, worktree web-art) — frames.json `perch_px` for Map Bot
- Why: ravens perched on dead trees hung in front of the trunk (perch = fixed fraction of tree height). Map Bot reads `perch_px` when present, falls back to its guess otherwise. ADDITIVE ONLY (verified: every pre-existing key/value identical vs artbot).
- Field (per view, same pixel space/res as `pivot_px`):
  - `views/<v>/frames.json`: `"perch_px": [[x, y], ...]` full-res cell px; y = top surface where the raven FEET pivot goes; sorted top-down (smallest y first). 3-8 pts where the art allows.
  - `views/<v>/phone/frames.json`: same keys, values pre-scaled x0.5 (exactly like `pivot_px` there) - phone readers need no scaling.
  - root `frames.json`: `perch_px` = the root `view` (front) copy, like root `pivot_px`; plus `views.<v>.perch_px` for every view that has points.
  - animated sway (trees, 6 frames @5 fps): `perch_px_frames[f][i]` = point i in clip frame f (frame 0 == `perch_px`), tracked per frame (alpha patch match + height-linear outlier fit, re-snapped to the top surface); `perch_sway_px` = max per-axis offset (3-4 px full-res). Also on phone (x0.5).
  - `perch_note`: one-line description in every touched file.
  - mirrored views (34/side shown flipped): x' = cell_w - x. Points are NOT corresponded across views (index i in front != index i in side) - re-pick on view change.
  - `perch_px: []` = explicitly no valid perch (bare_shrub_1/2: only near-vertical twigs). Building views with no ridge point have NO field (fallback).
- Raven draw for checking: raven_v65 perch_idle cell drawn at cell_m .58 x (1/m_per_px of the prop) px, feet pivot on the point.
- Trees (front only): dead_spruce_1 7, dead_spruce_2 8, dead_birch_1 5, dead_birch_2 3, dead_poplar_1 2, dead_poplar_2 2 (fastigiate - near-vertical branches; crown-tip + broken-top perches), stump_1 1, stump_2 1 (top face via normal map), bare_shrub_1/2 0 ([]). Not done: live trees, props/shelterbelt_tree (live), props/hedge_dead (dead brush hedge, stake tips only - not a tree).
- Buildings: roof-ridge points on the upper silhouette envelope (near-horizontal >= 0.6 m run, solid >= 0.2 m under the feet, main body only - floating debris/smoke excluded, >= 40% of the silhouette height), up to 5 per view, sep 1.2 m; gallows_square_m tuned (thin beam). 129 buildings written, 68 of them with some views empty; skipped grain_bins_m/n/w (domes, no flat ridge). 34-views of side-on gables mostly have no point (ridge is diagonal there).
- Detector: assets/sprites/tools/perch_anchors.py (alpha top-surface runs dy<=3 px over the foot width, clearance box above the body ignoring the supporting branch and up-facing faces; normal-map up-faces n.up>=.8 with up=(0,cos35,sin35); crown tips; detect_ridge for buildings; apply() writer keeps the repo JSON format indent=1/no trailing newline).
- QA: assets/previews/perch_anchors_check.jpg (each tree: points | raven_v65 perched; 10 building crops x4), perch_anchors_check_buildings.jpg (all 505 building views, points). Every tree point checked in per-point 6x crops; floating/inside-trunk points dropped by rule (bare-shrub twig-tip point dropped by eye). Scratch /workspace/artbot_tmp/perch (PROGRESS.md, run_trees.py, final_trees.py, run_bld.py, qa*.py, preview.py, *.json).
