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
