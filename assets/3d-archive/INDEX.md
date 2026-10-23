# LifeCraft 3D archive (all iterations, 2026-10-18, times MDT). Copies only; originals untouched.
Rebuild needs: /workspace/lifecraft/.artvenv (python: trimesh numpy pillow pygltflib matplotlib), Blender 4.2.3 at /opt (`blender`), gltf-transform at /workspace/lifecraft/.gltft, sources in /workspace/lifecraft/art/sources (KayKit, Poly Haven, Quaternius UAL - see SOURCES.md, licenses/).

| Version | Time | What | Preview | Ko's verdict | Rebuild |
|---|---|---|---|---|---|
| v1 blockouts | ~12:25 | trimesh flat-colour cottages/props/hero/hordes + 8 procedural textures | v1_blockouts_art-new-3d/preview.png | superseded (no UVs) | `.artvenv/bin/python build.py` in that folder |
| v1.5 UV models + map pack | ~12:30 | UV-textured GLBs (trees, fence, well, chapel, stall, chest, camp), 4 box hordes w/ idle anim, 10/18 tiling textures, map-pack props | previews/models.png, hordes.png, textures.png | "current 3D doesn't look great" | `art/build.py` (run in art/) |
| v1.6 Ash Walkers (Blender) | 12:40 | skin-modifier creatures, baked ember-crack textures, code anims | previews/ash_walkers_sheet.png | rejected: "not good enough" | `blender -b -P creature.py -- <role> <out>` |
| v2 KayKit restyle | 12:47 | CC0 KayKit skeletons + props restyled (sepia) | previews/v2_sheet.png (files overwritten by v3) | too sepia | restyle.py + JSON jobs |
| v3 cozy-grim | 13:10 | KayKit Bone File w/ red eyes, 2 mats, <300KB; tree/cottage/well/gravestone | previews/v3_sheet.png | "too friendly, closer to concept" | `blender -b -P restyle_v2.py -- '<json>'` then gltf-transform resample/prune/draco |
| v4 KayKit reshape | 13:25 | bone rescale/spikes on KayKit | v4_kaykit_reshape/hordes_v4/bone_file/grunt/thumb.png | failed (still chibi) | restyle_v3.py |
| v4 template Footman | 13:35 | spec->GLB template, procedural rig/parts/materials/anims | previews/v4_sheet.png | "doesn't match yet" | `v4-v6_template/template/make_character.sh specs/...` (v4 spec lost: overwritten by v5/v6) |
| v5 template Footman | 13:45 | armour layers, solid scythe, smooth normals, eased anims; 4 critique rounds | previews/v5_sheet.png | "Try harder" | same script, git artbot @16acb1a has v5 spec |
| v6-wip | 13:52 | UAL rig + clips, high->low detail bake, model-sheet parts | none (never completed) | stopped: Ko switched enemies to 2.5D | same script with current spec (untested) |
| art v51 pivots | 2026-10-19 ~08:55 MDT | QA-v50 pivot fix: 2-D band CC stance (two lowest leg-like blobs, reject cape/tail/blade); injured own median + re-centre; Fw thresholds; re-unified 80 chars + phone | ../previews/v51_pivots.jpg | pending | stance.py + repack.unify all chars |
| art v52 pivots | 2026-10-19 ~09:20 MDT | QA-v51 N-f/N-g: prefer clean foot mid, torso only on cape/tail/blade merge, blend on disagree; leg lift iron skirm + bone elite front; re-unified + phone | ../previews/v52_pivots.jpg | pending | stance.py v52 + repack.unify |
| art v53 pivots | 2026-10-19 ~09:50 MDT | QA-v52: torso for injured/hurt + chain_lady; body-jump guard ≤0.15 m (feet→torso); keep loco feet; re-unified + phone | ../previews/v53_pivots.jpg | pending | stance.py v53 + repack.unify |
Git: branch artbot in /workspace/lifecraft/web-art (assets/art3d) holds v3 (11bc424), template v4 (55b366a), v5 (16acb1a), v6-wip (4d4f63a).
- v54: QA-v53 — bone_file minimax feet↔torso (IoU+em15, body≤0.15 m); iron grunt front leg lift; re-unified + phone; preview v54_pivots.jpg
- v55: QA-v54 close-out — rendered metric minimax; skirm/elite=v53; caster=v54; grunt side lift; pivot work closing
- v57 barbarian: player anim rollout — idle/walk/run/attack x 4 views from GenerateImage key poses (strips) + in-betweens; side walk 8 distinct keys (IoU≤0.56); preview v57_barbarian_anim.gif/.jpg
- v57 barbarian_f: idle/walk/run/attack x4 views rebuilt from GenerateImage strips (side walk 8 keys, IoU<=0.588, c2 = shoulder-carry); phone re-derived; previews/v57_barbarian_f_anim.gif/.jpg
- v57 assassin: low crouched prowl walk/run + double-dagger cross-slash x4 views from GenerateImage strips (side walk 8 keys, IoU<=0.566); phone re-derived; previews/v57_assassin_anim.gif/.jpg
- v57 assassin_f: crouched prowl walk/run + double-dagger cross-slash x4 views from GenerateImage strips (side walk 8 keys, IoU<=0.592); phone re-derived; previews/v57_assassin_f_anim.gif/.jpg
- v57 holy_knight: upright heavy armoured march + shield-braced longsword attack x4 views from GenerateImage strips (side walk 8 keys, IoU<=0.596; halo glow-disc cleared to the on-model ring); phone re-derived; previews/v57_holy_knight_anim.gif/.jpg
- v57 holy_knight_f: upright armoured march + shield-braced longsword attack x4 views from GenerateImage strips (side walk 8 keys, IoU<=0.595; halo ring hollowed; impact blades tucked to fit the 96px cell); phone re-derived; previews/v57_holy_knight_f_anim.gif/.jpg
- v58 holy_knight: side walk/run/attack re-keyed with the shield carried FORWARD in front of the torso (shield-less GenerateImage keys + on-model shield composited, v58_shield.py); side walk IoU<=0.577; phone re-derived; previews/v58_holy_knight_anim.gif/.jpg
- v58 holy_knight_f: side overhead cape notch filled (v58_patch.py) + back walk/run backdrop sliver beside the leg cleared (v58_bghole.py); side walk IoU<=0.595; phone re-derived; previews/v58_holy_knight_f_anim.gif/.jpg
- v58 holy_knight: side idle + attack ready bookends + hurt/victory/death rebuilt from the shield-forward composite (v58_shield.py hn0/hnrecover + v57_pack opt-in tile fx), no shield pop; phone + v58 preview rebuilt
- v59 merge: origin/artbot2 f0663052 (Artbot2 v14) merged; necro/sorcerer M+F atlases from artbot2 on our frames.json pivots; manifest key/author merge 0 lost; previews/v59_all_classes_walk.gif
- v61 merge: origin/artbot2 88b5d2e6 (Artbot2 v16 necro/sorc M+F key-pose anims) merged on our pivots; side walk IoU 0.885-0.94 (>0.65, ours <=0.6); previews/v61_necro_sorc_anim.gif, previews/v61_all_classes_walk.gif
- v62 necro/sorc walk+run: necromancer c3c11a72d, necromancer_f ebe4d08a5, sorcerer 6a3fb499d, sorcerer_f 772ce8eea rebuilt from 8 GenerateImage key poses per view (v16 idle/attack kept); side walk IoU max .598/.591/.595/.586; tools v62_eval/v62_fit/v62_defringe/v62_mirlow
- v62 previews: previews/v62_necro_sorc_walk.gif (4 classes side/front/back), previews/v62_all_classes_walk.gif (10 classes side walk)
- v63 speed: tatter/land-cracks/npc-* .webp+.avif alongside (8ea655267); player views/<v>/sprite.webp + phone/sprite.webp 256px, 43 views (913e811bf); KTX2 ETC1S albedo/emissive + UASTC normals for player atlases + terrain sets (bba42f6f5, 310 files, toktx 4.4.2)
- v63 FX for Map Bot (e82e1f77b): sprites/fx/loot_beam (beam 64x256 + glint_band + glint_strip), sprites/fx/loot_pop (coin/gem/rune/bone 32px), sprites/ravens/raven_circle (8f from below), sprites/fx/area_banner (ornament 512x64 + @2x); previews/v63_mapbot_fx.jpg
