# LifeCraft character template (Blender 4.2 headless, three.js-ready)

One command turns a JSON spec into a game-ready character:
    ./make_character.sh specs/<id>.json
Output in out/<id>/: <id>.glb (Draco, rigged, clips idle/walk/attack/hit/death, Y-up, metres, origin at base, facing +Z),
thumb.webp (concept-lit render), albedo_damaged.webp + emissive_damaged.webp (damage variant), sheet.png (concept | 3D + palettes), critique.md.

## Layout
- lib/rigs.py: shared base rigs by body type: humanoid, large_elite, quadruped, flyer. Proportions are parameters (head_ratio, hunch, limb_len, shoulder_w).
- lib/anims.py: shared animation set per body type (idle, walk, attack, hit, death); attack_style slash | thrust | shoot; aggression scales the guard pose.
- lib/parts.py: modular parts, all rigid-skinned to a named bone so every part animates:
  heads: skull(variant human|horned) / crowns: crown(n,length) / torsos: ribcage(ribs,width), spine_column, pelvis, back_spikes /
  limbs: limbs(r) (bones with knuckles + claw fingers + clavicles) / armour: pauldrons(spikes) / cloth: rags(n,length,anchor), cape /
  weapons: weapon(kind scythe|spear|halberd|sword|bow). Add a part = add a function that returns objects tagged o['bone'], o['mat'].
- lib/materials.py: material library (bone, rust_iron, cloth, ash (emissive cracks), moss_bark, wood) with layered noise, cracks/crevices,
  edge wear (pointiness), stains (rust/blood/soot), AO, bump. Spec "materials" overrides palette entries per material. Baked to 512 px atlas.
- build.py: Blender build (rig -> parts -> join/skin -> smart UV -> bake albedo/normal/emissive + damaged -> NLA clips -> GLB -> render).
- sheet.py: preview sheet + automatic critique numbers. make_character.sh also runs gltf-transform resample/prune/draco (keeps files < 300 KB).

## Spec fields (see specs/bone_file_grunt.json)
id, name, horde, creature (grunt|caster|skirmisher|elite), concept (image path), body, height_m, proportions{}, parts[{part,...opts}],
materials{key:{dark,mid,light,edge,crevice,stain}}, palette (reference hexes), eye_glow [r,g,b], glow_strength, attack_style, aggression,
lighting{bg,key,key_e,fill,fill_e,rim,rim_e} (match the concept's lighting).

## Making a new character from a concept image
1. Study the concept (Read the image): silhouette, head-to-body ratio, posture, key shapes (crown, weapon, cloth), materials, palette, accent/eye colour, lighting.
2. Copy a spec, set concept path, body type, height, proportions; list parts that build the silhouette; set material overrides from the concept palette; eye_glow; lighting.
3. Run ./make_character.sh specs/<id>.json (about 1 min on CPU).
4. Concept-match critique: open out/<id>/sheet.png. critique.md has automatic PASS/FAIL (size, clips, brightness, saturation) plus a manual checklist:
   silhouette, proportions, key shapes, palette & accent, eye glow, grime/wear, pose attitude. Write what differs, adjust the spec (or add a part), re-run. Repeat until it reads like the concept.
5. Copy out/<id>/ into the artbot branch (web-art/assets/art3d/...), update manifest.json, TASKS.md and HANDOFF.md.
