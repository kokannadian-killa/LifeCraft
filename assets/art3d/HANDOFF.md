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
