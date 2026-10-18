// LifeCraft map art loader (ArtBot assets in assets/art3d/, see manifest.json there).
// - PBR texture sets -> shared Lambert maps (albedo + normal; roughness skipped for phones) swapped into the realm
//   materials once loaded. Until then (or if anything is missing) realm3d's procedural canvas textures stay.
// - GLB models: Y-up or Z-up auto-detected (our scene is Z-up, metres, origin at base). Materials are shared by
//   name across every GLB (chapel/well/camp embed duplicate textures), converted to Lambert, and the
//   window_candlelit material gets an emissive map in code. Draco + skinned creatures supported.
import * as THREE from "./vendor/three.module.min.js";
import { GLTFLoader } from "./vendor/GLTFLoader.js";
import { DRACOLoader } from "./vendor/DRACOLoader.js";
import * as SkeletonUtils from "./vendor/SkeletonUtils.js";
import { mergeGeometries } from "./vendor/BufferGeometryUtils.js";

const BASE = "assets/art3d/";
const A = { manifest: null, tex: {}, glb: {}, mats: new Map(), ready: false, failed: [], loading: null, pending: 0 };
export const art = A;
let gltf = null;
function loader() {
  if (gltf) return gltf;
  gltf = new GLTFLoader();
  const d = new DRACOLoader(); d.setDecoderPath("vendor/draco/"); d.setDecoderConfig({ type: "wasm" });
  gltf.setDRACOLoader(d);
  return gltf;
}
const texLoader = new THREE.TextureLoader();
function loadTex(url, srgb, repeat) {
  return new Promise((ok) => texLoader.load(BASE + url, (t) => { t.wrapS = t.wrapT = THREE.RepeatWrapping; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; if (repeat) t.repeat.set(repeat[0], repeat[1]); ok(t); }, undefined, () => { A.failed.push(url); ok(null); }));
}
function loadImg(url) { return new Promise((ok) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => { A.failed.push(url); ok(null); }; i.src = BASE + url; }); }

// Shared material per name. GLB materials become Lambert (cheaper on phones); the candle window glows.
export function shareMaterial(m) {
  const key = (m.name || "") + (m.map ? "" : ":nomap") + (m.isSkinned ? ":s" : "");
  const have = A.mats.get(key);
  if (have) { if (have !== m) { if (m.map && m.map !== have.map) m.map.dispose(); if (m.normalMap && m.normalMap !== have.normalMap) m.normalMap.dispose(); } return have; }
  const L = new THREE.MeshLambertMaterial({ name: m.name, map: m.map || null, normalMap: m.normalMap || null, color: m.color ? m.color.clone() : 0xffffff, transparent: !!m.transparent, alphaTest: m.alphaTest || (m.transparent ? 0.4 : 0), side: m.side });
  if (/candle/i.test(m.name || "")) { L.emissive = new THREE.Color(0xffa04a); L.emissiveMap = m.map || null; L.emissiveIntensity = 1.8; }
  if (m.emissiveMap && !L.emissiveMap) { L.emissive = m.emissive.clone(); L.emissiveMap = m.emissiveMap; }
  A.mats.set(key, L);
  return L;
}
// Rotate a loaded scene to Z-up when it was authored Y-up (detected from the bounding box: Z-up data sits on z = 0).
function zUp(root, upM) {
  const b = new THREE.Box3().setFromObject(root), sz = b.getSize(new THREE.Vector3());
  // glTF is Y-up by spec (ArtBot exports metres, origin at base); the old bbox guess failed on skinned bind poses.
  void b; void sz; const yUp = upM !== false;
  const holder = new THREE.Group(); holder.add(root);
  if (yUp) root.rotation.x = Math.PI / 2;
  holder.userData.yUp = yUp;
  return holder;
}
export function loadGLB(path, upM) {
  if (A.glb[path]) return A.glb[path];
  A.pending++;
  A.glb[path] = new Promise((ok) => loader().load(BASE + path, (g) => {
    g.scene.traverse((o) => { if (o.isMesh) { const sk = o.isSkinnedMesh; o.material = Array.isArray(o.material) ? o.material.map((m) => { m.isSkinned = sk; return shareMaterial(m); }) : (o.material.isSkinned = sk, shareMaterial(o.material)); o.frustumCulled = !sk; } });
    A.pending--; ok({ scene: zUp(g.scene, upM), anims: g.animations || [], skinned: g.scene.getObjectByProperty("isSkinnedMesh", true) != null });
  }, undefined, () => { A.pending--; A.failed.push(path); ok(null); }));
  return A.glb[path];
}
// Clone for placement (skinned models need SkeletonUtils so each copy animates on its own).
export function cloneModel(m) {
  if (!m) return null;
  const c = m.skinned ? SkeletonUtils.clone(m.scene) : m.scene.clone(true);
  if (m.skinned) c.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
  return c;
}
// Merge a static model into one geometry per material (for InstancedMesh). Returns [{geo, mat}].
export function mergedParts(m) {
  if (!m) return null;
  if (m.parts) return m.parts;
  m.scene.updateMatrixWorld(true);
  const by = new Map();
  m.scene.traverse((o) => { if (!o.isMesh || o.isSkinnedMesh) return; const g = o.geometry.clone(); g.applyMatrix4(o.matrixWorld); for (const k of Object.keys(g.attributes)) if (!["position", "normal", "uv"].includes(k)) g.deleteAttribute(k); if (!g.attributes.uv) g.setAttribute("uv", new THREE.Float32BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2)); if (!g.attributes.normal) g.computeVertexNormals(); const mat = Array.isArray(o.material) ? o.material[0] : o.material; if (!by.has(mat)) by.set(mat, []); by.get(mat).push(g.index ? g.toNonIndexed() : g); });
  m.parts = [...by.entries()].map(([mat, gs]) => ({ mat, geo: mergeGeometries(gs, false) })).filter((p) => p.geo);
  return m.parts;
}

// Wall bay (3 x 3 m, one window) composed from plank albedo + boarded window decal; the lit layer gets the candle
// window decal on black (additive = emissive glow).
function bayCanvas(plank, decal, lit) {
  const c = document.createElement("canvas"); c.width = c.height = 512; const g = c.getContext("2d");
  if (lit) { g.fillStyle = "#000"; g.fillRect(0, 0, 512, 512); }
  else if (plank) { for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) g.drawImage(plank, i * 341, j * 341, 341, 341); g.fillStyle = "rgba(10,8,6,0.35)"; g.fillRect(0, 0, 512, 512); g.fillStyle = "#1e1a17"; g.fillRect(0, 440, 512, 72); }
  if (decal) { const w = 512 / 3 * 1.05, h = 512 / 3 * 1.25; g.save(); if (lit) g.filter = "brightness(1.6) saturate(1.3)"; g.drawImage(decal, 256 - w / 2, 512 * 0.45 - h / 2, w, h); g.restore(); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}

// Swap realm materials to the ArtBot texture sets. uv: realm3d UV units per metre-scale (see realm3d.build).
export async function loadArt(R) {
  if (A.loading) return A.loading;
  A.loading = (async () => {
    try { A.manifest = await (await fetch(BASE + "manifest.json")).json(); } catch { A.manifest = null; A.failed.push("manifest.json"); return A; }
    const T = A.manifest.textures || {};
    const set = async (name, rep) => { const t = T[name]; if (!t) return null; const [m, n] = await Promise.all([loadTex(t.albedo, true, rep), t.normal ? loadTex(t.normal, false, rep) : null]); return m ? { map: m, normal: n, tile: t.tile_m } : null; };
    const r = (uv, tile) => [uv / tile, uv / tile];
    const [cob, dirt, dirtP, grass, ground, marsh, roof, stone, hedge, bark, fence] = await Promise.all([
      set("cobblestone", r(3, 2)), set("dirt_path", r(6, 2)), set("dirt_path", r(4, 2)), set("dead_grass", r(10, 3)), set("dead_grass", [1, 1]), set("marsh_water", r(12, 4)),
      set("shingle_roof", r(3, 2)), set("mossy_stone_wall", [1.5, 0.9]), set("hedge", [1 / 1.5, 1 / 1.5]), set("tree_bark", [1, 1]), set("picket_fence", [1, 1])]);
    const [plankI, boardI, candleI] = await Promise.all([loadImg((T.plank_wall || {}).albedo || "x"), loadImg((T.window_boarded || {}).albedo || "x"), loadImg((T.window_candlelit || {}).albedo || "x")]);
    const plankN = T.plank_wall ? await loadTex(T.plank_wall.normal, false, [1.5, 1.5]) : null;
    const M = R.M, put = (m, s, tint) => { if (!m || !s) return; m.map = s.map; if (s.normal) { m.normalMap = s.normal; m.normalScale = new THREE.Vector2(0.8, 0.8); } if (tint) m.color = new THREE.Color(tint); m.needsUpdate = true; };
    put(M.cobble, cob, 0x9a9088); put(M.dirt, dirt, 0x8c7e70); put(M.path, dirtP, 0x958676); put(M.grass, grass, 0x7a7466); put(M.marsh, marsh, 0x80908a);
    put(M.roof, roof, 0x9a8a84); put(M.stone, stone, 0xa09890); put(M.hedge, hedge, 0x8a9a80); put(M.tree, bark, 0x9a8a7a);
    if (fence) { put(M.fence, fence, 0x9a8a78); M.fence.alphaTest = 0.45; }
    if (ground) { put(M.ground, ground, 0x6a6258); R.groundTile = ground.tile || 3; R.T.ground = ground.map; }
    if (plankI) { M.wall.map = bayCanvas(plankI, boardI, false); if (plankN) M.wall.normalMap = plankN; M.wall.color = new THREE.Color(0xb0a090); M.wall.needsUpdate = true; }
    if (candleI) { M.lit.map = bayCanvas(null, candleI, true); M.lit.needsUpdate = true; }
    // models used by the realm (trees, lamps, props); worldfx loads chests / camps / hordes on demand
    const MM = A.manifest.models || {}, PP = A.manifest.props || {};
    const up = (e) => e && e.size_m && e.size_m.y_up;
    const want = { tree1: MM.dead_tree_1, tree2: MM.dead_tree_2, tree3: MM.dead_tree_3, lamp: PP.lantern_post || MM.lamp_post, grave: PP.gravestone, barrel: PP.barrel, cart: PP.cart, stall: MM.market_stall, well: PP.well || MM.well, fence: MM.fence_segment };
    const got = await Promise.all(Object.entries(want).map(async ([k, e]) => [k, e ? await loadGLB(e.file, up(e)) : null]));
    A.models = Object.fromEntries(got);
    A.ready = true; R.dirty = true; R.built = null; // rebuild once with instanced art props
    return A;
  })();
  return A.loading;
}
export { THREE, SkeletonUtils };
