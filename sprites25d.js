// LifeCraft 2.5D enemies: camera-facing, normal-mapped, lit billboard sprites (art direction 2026-10-18).
// The world and props stay 3D; hordes and the battle stage use these. Data: assets/art3d/sprites/manifest.json
//   { "<horde>": [ { "name": "grunt", "atlas": "bone_file/grunt.png", "normal": "bone_file/grunt_n.png",
//       "injured": "bone_file/grunt_hurt.png", "frame": [256, 256], "cols": 4, "height_m": 1.8, "pivot": [0.5, 0.02],
//       "anims": { "idle": { "frames": [0,1,2,3], "fps": 6 }, "walk": {...}, "attack": {...}, "hit": {...}, "death": {...} },
//       "puppet": { "bob": 0.04, "lean": 0.12 } } ] }
// Missing anims fall back to idle; a one-frame atlas still moves through the procedural puppet layer (bob, squash,
// lean, lunge tilt, death fall). If no sprite entry exists for a horde, worldfx falls back to the horde GLB, then to procedural shapes.
import * as THREE from "./vendor/three.module.min.js";

const BASE = "assets/art3d/sprites/";
const S = { manifest: undefined, tex: new Map(), geo: null, loading: null };
export const sprites = S;
export function loadSpriteManifest(url) {
  if (S.loading) return S.loading;
  S.loading = fetch(url || BASE + "manifest.json").then((r) => (r.ok ? r.json() : null)).catch(() => null).then((m) => { S.manifest = m || {}; return S.manifest; });
  return S.loading;
}
export function useManifest(m, base) { S.manifest = m || {}; S.base = base || BASE; S.loading = Promise.resolve(S.manifest); }
function tex(path, srgb) {
  if (!path) return null;
  const url = /^(data:|blob:|\/|https?:)/.test(path) ? path : (S.base || BASE) + path;
  let t = S.tex.get(url);
  if (!t) { t = new THREE.TextureLoader().load(url); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; S.tex.set(url, t); }
  return t;
}
export function entriesFor(horde) { const m = S.manifest; return (m && m[horde]) || null; }
// One plane per creature: lit (Lambert + normal map), alpha-tested, rotated about Z to face the camera every frame.
export function makeSpriteCreature(entry, i) {
  if (!S.geo) S.geo = new THREE.PlaneGeometry(1, 1).rotateX(Math.PI / 2); // XZ plane, normal -Y, upright in Z-up world
  const [fw, fh] = entry.frame || [256, 256], cols = entry.cols || 1, rows = entry.rows || Math.ceil(Math.max(1, ...Object.values(entry.anims || { a: { frames: [0] } }).flatMap((a) => a.frames || [0])) / cols + 1e-9) || 1;
  const map = tex(entry.atlas, true), nrm = tex(entry.normal, false);
  const mk = (m) => { const t = m && m.clone(); if (t) { t.repeat.set(1 / cols, 1 / rows); t.needsUpdate = true; } return t; };
  const mat = new THREE.MeshLambertMaterial({ map: mk(map), alphaTest: 0.35, transparent: false, side: THREE.DoubleSide, emissive: 0x120202 });
  if (nrm) { mat.normalMap = mk(nrm); mat.normalScale = new THREE.Vector2(1, 1); }
  const h = entry.height_m || 1.8, w = h * fw / fh, piv = entry.pivot || [0.5, 0.02];
  const mesh = new THREE.Mesh(S.geo, mat); mesh.scale.set(w, 1, h); mesh.position.set((0.5 - piv[0]) * w, 0, (0.5 - piv[1]) * h);
  const tilt = new THREE.Group(); tilt.add(mesh);
  const node = new THREE.Group(); node.add(tilt); node.userData.billboard = true;
  const pup = Object.assign({ bob: 0.035, lean: 0.12 }, entry.puppet || {}), seed = (i || 0) * 1.7;
  const cr = { node, mixer: null, entry, i, injured: false, sprite: true, anim: "idle", t: seed, once: false, done: false, mat, mesh, tilt,
    play(name, once) { const a = (entry.anims || {})[name]; cr.anim = a ? name : "idle"; cr.once = !!once; cr.t = 0; cr.done = false; cr.curAnim = name; return a || (name === "idle" ? {} : null) || true; },
    frame() { const a = (entry.anims || {})[cr.anim] || (entry.anims || {}).idle || { frames: [0], fps: 1 }, fr = a.frames || [0], n = fr.length;
      let k = Math.floor(cr.t * (a.fps || 8)); if (cr.once) { if (k >= n) { k = n - 1; cr.done = true; } } else k %= n; return fr[k] || 0; },
    update(dt, camPos) {
      cr.t += dt;
      const f = cr.frame(), cx = f % cols, cy = Math.floor(f / cols);
      for (const m of [mat.map, mat.normalMap]) if (m) m.offset.set(cx / cols, 1 - (cy + 1) / rows);
      // puppet layer
      const ph = cr.t * 2.4 + seed, n = cr.curAnim;
      let sz = 1 + Math.sin(ph * 2) * pup.bob, lean = 0;
      if (n === "attack") lean = -Math.sin(Math.min(1, cr.t / 0.6) * Math.PI) * pup.lean * 3;
      if (n === "hit") lean = Math.sin(Math.min(1, cr.t / 0.4) * Math.PI) * pup.lean * 2;
      if (n === "death") { lean = Math.min(1, cr.t / 0.8) * 1.45; sz = 1; }
      tilt.scale.set(1 / Math.sqrt(sz), 1, sz); tilt.rotation.x = lean;
      if (camPos) { const wp = node.getWorldPosition(V); node.rotation.z = Math.atan2(camPos.y - wp.y, camPos.x - wp.x) + Math.PI / 2 - (node.parent ? node.parent.rotation.z : 0); }
    },
    hurt() { if (cr.injured || !entry.injured) return false; cr.injured = true; const t = mk(tex(entry.injured, true)); mat.map = t; mat.needsUpdate = true; return true; }
  };
  return cr;
}
const V = new THREE.Vector3();
