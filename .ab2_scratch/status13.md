
## v13 — 2026-10-19 (player necromancer/sorcerer M+F walk + attack; real building backs)
- Scope from ArtBot: Artbot2 takes necromancer, necromancer_f, sorcerer and sorcerer_f only. ArtBot's atlases were checked out from origin/artbot. Only the walk and attack tiles were replaced (all views, full + phone, 3 maps); frames.json, pivot_rule, clips and cells were untouched. No game code patch was needed, because the clips are already supported.
- Necromancer: hunched shambling walk with a dragged leg and the staff as a crutch; the attack is a staff slam with green dark energy (charge, slam, ground ring).
- Sorcerer: upright gliding walk with a swaying coat hem; the attack raises both arms with an orb overhead, then hurls it.
- Tool: src/anim_v13_ab2.py + anim_v13_landmarks.json (cut-out rig over ArtBot's sprite/normal/emissive, fitted to idle frame 0). Atlas bytes are within about 3% of ArtBot's.
- Building backs: all 24 views/back now use New TaskBot's real painted backs (x0.88, relief(-1,1), black emissive); tool src/pack_backs_v13.py.
- Validator 0/0; scene check (scene_v13_*) 0 errors. Sheets: _contact/anims_v13_walk.png, anims_v13_attack.png, buildings_v13_backs.png. Notes: art-drop/_artbot2/v13/README.md.
