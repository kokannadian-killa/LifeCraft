# LifeCraft 3D assets - notes for Lily (web/ untouched)
Rebuild: /workspace/lifecraft/.artvenv/bin/python build.py

## Textures (512x512, seamless, albedo + tangent-space normal, OpenGL +Y)
In realm3d.js makeTextures(), swap each canvasTex(...) for a loader (manifest.json gives the mapping, e.g. cobble->T.cobble, deadwoods->T.ground, moss->T.grass, water->T.marsh, wood->T.fence):
  const L = new THREE.TextureLoader();
  function img(name){ const a=L.load(`assets/3d/textures/${name}_albedo.png`), n=L.load(`assets/3d/textures/${name}_normal.png`);
    for (const t of [a,n]) { t.wrapS=t.wrapT=THREE.RepeatWrapping; t.anisotropy=4; }  a.colorSpace=THREE.SRGBColorSpace; return {map:a, normalMap:n}; }
  // material: new THREE.MeshStandardMaterial({...img('cobble'), roughness:.9})
Callers that do `map: T.cobble` need `...T.cobble` (or keep T.x = albedo and add T.xN = normal).

## Models (.glb, Y-up, metres, origin at ground centre, coloured by face colour, no UVs)
  import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
  new GLTFLoader().load('assets/3d/models/horde_bone_file.glb', g => { scene.add(g.scene); });
Battle: arena_ground_disc + arena_ruins/rocks as the stage, hero_base facing horde_*; clone() a horde for packs. World: instance cottage_a/b/c on OSM building footprints (scale x/z to footprint), dead_tree in parks, fence along boundaries.
