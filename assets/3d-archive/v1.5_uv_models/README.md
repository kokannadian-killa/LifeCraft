# LifeCraft art (three.js, Y-up, metres, origin at base). Rebuild: ../.artvenv/bin/python build.py
- textures/: 10 seamless 512 px sets (albedo jpg / webp for alpha decals, normal jpg, roughness jpg). Tile size is in manifest.json (tile_m).
- models/: 11 UV-textured GLBs with embedded 256 px textures, all < 300 KB.
- hordes/: 4 GLBs with separate named parts (torso, head, arm_l/r, leg_l/r + extras) under a "rig" node with a baked 2 s looping "idle" bob/sway clip.
  three.js: const mx = new THREE.AnimationMixer(gltf.scene); mx.clipAction(gltf.animations[0]).play(); mx.update(dt) each frame.
- previews/: textures.png, models.png, hordes.png
