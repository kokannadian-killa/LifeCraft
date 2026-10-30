// ArtBot "2.5D everything": OSM buildings and trees drawn as painted billboards (instanced, one atlas per view).
// Schema (ArtBot frames.json, canonical; see MAP-NOTES "Building / tree billboard spec"):
//   root: size_m [w,h,d], height_m, kind, view_rule, views { front|34|side|back: { dir } }, phone/ = 50 % atlases
//   view: cell [w,h], pivot_px (base centre = model centre on the ground), m_per_px, maps { albedo, normal, emissive (lit windows) }
// Buildings: the 3D footprint box stays in the scene depth-only (colorWrite false) for depth, CPU occlusion /
// picking (R.occ) and the cutaway; the billboard stands at the footprint centre, turned to the camera, with the view
// picked from the angle between the building front and the camera (front <=30, 34 30-70, side 70-110 (both
// mirrored on the other side), back >110). Width is scaled to the footprint, height to OSM (height / levels).
// Trees: single view, instanced, sway clip (all instances of a variant share the frame, two phase groups).
// Nothing swaps in until every atlas of the set has loaded; until then realm3d keeps the 3D cottages / trees.
import * as THREE from "./vendor/three.module.min.js";
import { peek, manifest, manifestJSON } from "./qa-tasbot-sprites25d.js";

// ArtBot v27 building types -> variant letters (assets/sprites/buildings/<type>_<v>/). Loaded per type, on first use.
// v28: names come from the sprite manifest, never a hard-coded list. "<kind>_<n|m|w>" (narrow/medium/wide) and
// "<kind>_ruin_<n|m|w>"; legacy letters ("elevator_a") still index. KINDS[kind] = { base: [...], ruin: [...] }; "rubble" is a kind.
export const KINDS = {}; export let RUIN_CHANCE = 0.12, RUIN_ABANDONED = 0.65;
export function setRuins(_map, chance) { if (chance != null) RUIN_CHANCE = chance; }
let idxP = null;
export function indexReady(onReady) {
  if (Object.keys(KINDS).length) return true;
  if (!idxP) idxP = manifest().then(() => { const j = manifestJSON(); for (const k of Object.keys((j && j.entries) || {})) { const m = /^buildings\/(.+?)(_ruin)?_([nmw]|[a-z])$/.exec(k); if (!m) continue; const K = KINDS[m[1]] || (KINDS[m[1]] = { base: [], ruin: [] }); K[m[2] ? "ruin" : "base"].push(k.slice(10)); } }).catch(() => {});
  if (onReady) idxP.then(onReady); return false;
}
export const has = (kind) => !!(KINDS[kind] && KINDS[kind].base.length);
const ELEV_RE = /elevator|pool|ugg|cargill|richardson|viterra|parrish|p&h|paterson|louis dreyfus|bunge/i;
// OSM tags (f.b raw building=, f.am amenity, f.lv levels, f.h metres, f.k realmParse kind, f.t "s" = silo) -> type
export function typeOf(f, A) {
  f._A = A;
  const b = String(f.b || "").toLowerCase(), k = f.k || "", lv = f.lv || 0, h = f.h || 0, am = f.am || "", mm = f.mm || "", u = hid({ id: (f.id || 1) * 13 + 5 });
  const pick = (want, fb) => (has(want) ? want : fb);
  if (f.t === "s") return h > 15 || ELEV_RE.test(f.n || "") ? "elevator" : "grain_bins";
  if (/^(pub|bar|restaurant|biergarten)$/.test(am)) return pick("tavern", "shop");
  if (/^(tower|water_tower)$/.test(b) || /^(tower|water_tower)$/.test(mm)) return pick("watchtower", "house");
  if (/^(garage|garages|carport)$/.test(b)) return "garage";
  if (/^(shed|hut)$/.test(b)) return "shed";
  if (/^(apartments|dormitory)$/.test(b)) return "apartment";
  if (/^(retail|commercial|shop|supermarket|kiosk)$/.test(b)) return "shop";
  if (k === "chapel" || /^(church|chapel|cathedral)$/.test(b) || am === "place_of_worship") return "chapel";
  if (/^(school|kindergarten|college|university)$/.test(b) || k === "hall") return "school";
  if (/^(farm|farm_auxiliary)$/.test(b)) return "farmhouse";
  if (/^(barn|cowshed|stable)$/.test(b) || (!b && k === "barn")) return "barn";
  if (/^(silo|storage_tank)$/.test(b)) return h > 15 || ELEV_RE.test(f.n || "") ? "elevator" : "grain_bins";
  if (/^(industrial|warehouse)$/.test(b)) return "warehouse";
  if (A > 600) return "warehouse"; // big untyped "yes" boxes (malls, depots) never read as a cottage
  if (/^(detached|house|yes|)$/.test(b) && A > 230 && lv < 3) return pick("manor", "two_storey"); // large detached
  if (lv >= 2 || h >= 7.5 || A > 170) return "two_storey";
  return u < 0.16 ? pick("cottage_timber", "house") : u < 0.28 ? pick("cottage_stone", "house") : "house"; // medieval variety
}
const hid = (f) => { const v = f.id || (f.c && f.c[0] ? f.c[0][0] * 1e5 + f.c[0][1] * 1e3 : 1); const x = Math.sin(v * 12.9898) * 43758.5453; return x - Math.floor(x); };
const TREES = { live: ["spruce_live_1", "poplar_live_1", "birch_live_1"], spruce: ["dead_spruce_1", "dead_spruce_2"], poplar: ["dead_poplar_1", "dead_poplar_2"], birch: ["dead_birch_1", "dead_birch_2"], shrub: ["bare_shrub_1", "bare_shrub_2"], stump: ["stump_1", "stump_2"] };
const VIEWS = ["front", "34", "side", "back"];
const B = { types: new Map(), tdefs: null, held: new Set(), mats: new Map(), stats: { buildings: 0, trees: 0, meshes: 0 }, plane: null };
window.__lcBuildings = B;

function plane() { if (!B.plane) { B.plane = new THREE.PlaneGeometry(1, 1).rotateX(Math.PI / 2).translate(0, 0, 0.5); B.plane.userData.keep = true; } return B.plane; }
function hold(def) { if (def && def.rec && !B.held.has(def)) { def.rec.refs++; B.held.add(def); } }
function gather(cat, names, onReady) {
  const out = {}; let ok = true;
  for (const n of names) { const d = peek(cat, n, onReady); if (!d || d.disposed) ok = false; else out[n] = d; }
  return ok ? out : null;
}
// All building / tree defs, or null while any is still loading (onReady fires when one lands).
export function ready(onReady) {
  if (!B.tdefs) { B.tdefs = gather("trees", Object.values(TREES).flat(), onReady); if (B.tdefs) Object.values(B.tdefs).forEach(hold); }
  return { trees: B.tdefs };
}
const namesOf = (type) => KINDS[type] ? KINDS[type].base.concat(KINDS[type].ruin, (KINDS.rubble && KINDS.rubble.base) || []) : [];
// Defs for every variant of one building type (null while loading; onReady fires as each lands).
export function defsFor(type, onReady) {
  if (!indexReady(onReady) || !has(type)) return null;
  let t = B.types.get(type); if (t && t.defs && !Object.values(t.defs).some((d) => d.disposed)) return t.defs;
  const defs = gather("buildings", namesOf(type), onReady); if (defs) { Object.values(defs).forEach(hold); B.types.set(type, { defs }); }
  return defs;
}
const allDefs = () => { const o = {}; for (const t of B.types.values()) Object.assign(o, t.defs); return o; };
const sheetOf = (def, v) => (def.views && def.views[v]) || (v === "front" ? def.sheet : null);
function mat(key, sh, cut) { // shared per (variant, view): base textures, no clones
  let m = B.mats.get(key); if (m) return m;
  const T = { ...sh.maps }; if (/^prop-/.test(key)) { T.normal = null; if (!/lamp/.test(key)) T.emissive = null; } // props: albedo only (lamps keep their glow) - 1/3 the textures on phones
  m = new THREE.MeshLambertMaterial({ map: T.albedo.e.t, normalMap: T.normal ? T.normal.e.t : null, emissiveMap: T.emissive ? T.emissive.e.t : null, emissive: T.emissive ? 0xffffff : 0x000000, alphaTest: 0.4, side: THREE.DoubleSide });
  if (m.normalMap) m.normalScale = new THREE.Vector2(1.1, 1.1);
  if (sh.meta.cols > 1) { m.map = m.map.clone(); m.map.repeat.set(1 / sh.meta.cols, 1 / sh.meta.rows); m.map.needsUpdate = true; if (m.normalMap) { m.normalMap = m.normalMap.clone(); m.normalMap.repeat.copy(m.map.repeat); m.normalMap.needsUpdate = true; } if (m.emissiveMap) { m.emissiveMap = m.emissiveMap.clone(); m.emissiveMap.repeat.copy(m.map.repeat); m.emissiveMap.needsUpdate = true; } m.userData.anim = true; }
  m = cut ? cut(m) : m; m.userData.sheet = sh; B.mats.set(key, m); return m;
}
// variant: the painted widths closest to the footprint (within 1.5 m of the best), then one of those by OSM id; ruin slot
// ruin roll per OSM id: ~12 %, 65 % for abandoned / disused / ruins=yes; rubble for demolished or tiny footprints
export function ruinState(f, A) { const u = hid(f); if (f.dm || (f.ab && A < 30)) return "rubble"; return u < (f.ab ? RUIN_ABANDONED : RUIN_CHANCE) ? (A < 22 ? "rubble" : "ruin") : ""; }
function pickVariant(type, w, f) {
  const defs = B.types.get(type).defs, K = KINDS[type], st = ruinState(f, f._A || w * w);
  const ok = (l) => (l || []).filter((n) => defs[n]), rub = ok(KINDS.rubble && KINDS.rubble.base), ru = ok(K.ruin);
  let pool = st === "rubble" && rub.length ? rub : st === "ruin" && ru.length ? ru : st === "ruin" && f.ab && rub.length ? rub : ok(K.base);
  if (!pool.length) pool = ok(K.base);
  const dw = (n) => Math.abs(sizeOf(defs[n])[0] - w), best = Math.min(...pool.map(dw)), near = pool.filter((n) => dw(n) <= best + 1.5); // width class from the footprint
  return near[Math.floor(hid({ id: (f.id || 1) * 7 + 3 }) * near.length) % near.length];
}
function sizeOf(def) { const m = def.root || def.meta || {}; return m.size_m || [8, m.height_m || 8, 10]; }
const heightOf = (def) => (def.root && def.root.height_m) || sizeOf(def)[1];
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

// houses: [{ x, y, w, d, face, h (OSM metres or 0), type, f }] (metres, world group). Returns a Group or null.
export function buildHouses(R, list, cut) {
  if (!list.length) return null; const D = allDefs();
  const g = new THREE.Group(); g.name = "buildings25d";
  const items = list.map((o) => {
    const name = pickVariant(o.type, o.w, o.f), def = D[name], sz = sizeOf(def);
    const sx = Math.max(0.6, Math.min(1.8, o.w / sz[0])), sy = o.h ? Math.max(0.7, Math.min(1.7, o.h / heightOf(def))) : sx;
    return { x: o.x, y: o.y, face: o.face, type: o.type, name, def, sx, sy };
  });
  instFaced(g, items, D, cut, "bb-"); B.stats.buildings = items.length; B.stats.meshes = g.userData.by.size;
  return g;
}
// shared: one InstancedMesh per (name, view), capacity = items of that name; update() re-buckets by camera angle
const ROOTF = new Map();
function instFaced(g, items, D, cut, pre) { for (const k in D) if (D[k] && D[k].root) ROOTF.set(k, D[k].root.faces); /* QA-v47 */ // one InstancedMesh per variant; the 4 view atlases are bound together and a per-instance view index picks one in the shader (4x fewer draw calls)
  const by = new Map();
  for (const it of items) { if (!by.has(it.name)) by.set(it.name, { n: 0, name: it.name }); by.get(it.name).n++; }
  for (const [k, b] of by) {
    const f = sheetOf(D[b.name], "front"); if (!f) { by.delete(k); continue; }
    const shs = VIEWS.map((v) => sheetOf(D[b.name], v) || f), geo = plane().clone(); geo.setAttribute("aView", new THREE.InstancedBufferAttribute(new Float32Array(b.n), 1));
    const im = new THREE.InstancedMesh(geo, matV(pre + k, shs, cut), b.n); im.count = 0; im.name = pre + k; im.frustumCulled = false; im.userData.shs = shs; im.userData.sh = f; b.im = im; g.add(im);
  }
  g.userData.items = items; g.userData.by = by; g.userData.kind = "faced"; g.userData.camKey = "";
}
let BLACK = null;
function matV(key, shs, cut) {
  let m = B.mats.get(key); if (m) return m;
  const prop = /^prop-/.test(key), em = (sh) => (sh.maps.emissive && !(prop && !/lamp/.test(key)) ? sh.maps.emissive.e.t : null), anyEm = shs.some(em);
  if (anyEm && !BLACK) { BLACK = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); BLACK.needsUpdate = true; }
  m = new THREE.MeshLambertMaterial({ map: shs[0].maps.albedo.e.t, emissiveMap: anyEm ? em(shs[0]) || BLACK : null, emissive: anyEm ? 0xffffff : 0x000000, alphaTest: 0.4, side: THREE.DoubleSide });
  m = cut ? cut(m) : m; const prev = m.onBeforeCompile, U = {};
  for (let i = 1; i < 4; i++) { U["uMap" + i] = { value: shs[i].maps.albedo.e.t }; if (anyEm) U["uEm" + i] = { value: em(shs[i]) || BLACK }; }
  m.onBeforeCompile = (sh, r) => {
    if (prev) prev.call(m, sh, r); Object.assign(sh.uniforms, U);
    sh.vertexShader = "attribute float aView;\nvarying float vView;\n" + sh.vertexShader.replace("#include <begin_vertex>", "#include <begin_vertex>\nvView = aView;");
    const pick = (a, b) => `(vView < 0.5 ? texture2D(${a}, vMapUv) : vView < 1.5 ? texture2D(${b}1, vMapUv) : vView < 2.5 ? texture2D(${b}2, vMapUv) : texture2D(${b}3, vMapUv))`;
    sh.fragmentShader = "varying float vView;\nuniform sampler2D uMap1, uMap2, uMap3;\n" + (anyEm ? "uniform sampler2D uEm1, uEm2, uEm3;\n" : "") + sh.fragmentShader
      .replace("#include <map_fragment>", "#ifdef USE_MAP\n  diffuseColor *= " + pick("map", "uMap") + ";\n#endif")
      .replace("#include <emissivemap_fragment>", anyEm ? "#ifdef USE_EMISSIVEMAP\n  totalEmissiveRadiance *= " + pick("emissiveMap", "uEm") + ".rgb;\n#endif" : "#include <emissivemap_fragment>");
  };
  const pk = m.customProgramCacheKey ? m.customProgramCacheKey.bind(m) : () => "";
  m.customProgramCacheKey = () => pk() + "|views4" + (anyEm ? "e" : "");
  m.userData.sheet = shs[0]; B.mats.set(key, m); return m;
}
// ---- props (Artbot2: lamps, poles, mailboxes, stop signs, fences, hedges, wells, carts, stalls, gravestones, barrels)
const P = { defs: {} };
export function propDefs(names, onReady) { // the subset of names already loaded (lazy: each loads on first request)
  const out = {}; for (const n of new Set(names)) { const d = peek("props", n, onReady); if (d && !d.disposed) { hold(d); out[n] = d; } } return out;
}
// items: [{ x, y, face, name, s? }]; real size from the atlas (m_per_px); items whose art is not loaded yet are skipped
export function buildProps(R, items, cut) {
  const D = propDefs(items.map((i) => i.name)); const list = items.filter((i) => D[i.name]).map((i) => ({ x: i.x, y: i.y, face: i.face || 0, name: i.name, sx: i.s || 1, sy: i.s || 1 }));
  if (!list.length) return null; const g = new THREE.Group(); g.name = "props25d"; instFaced(g, list, D, cut, "prop-");
  B.stats.props = list.length; return g;
}
// trees: [{ x, y, r (0..1 hash), kind? ("spruce"|"poplar"|"birch"|"shrub"|"stump"), s (scale) }]
export function buildTrees(R, list, cut) {
  if (!B.tdefs || !list.length) return null;
  const g = new THREE.Group(); g.name = "trees25d"; const by = new Map();
  const items = list.map((t) => {
    const kinds = t.kind && TREES[t.kind] ? TREES[t.kind] : t.r < 0.05 ? TREES.stump : t.r < 0.16 ? TREES.shrub : t.r < 0.42 ? TREES.spruce : t.r < 0.6 ? TREES.poplar : t.r < 0.75 ? TREES.birch : TREES.live; // ~25 % live (Artbot2), the rest dead
    const name = kinds[Math.floor(t.r * 997) % kinds.length], phase = Math.floor(t.r * 131) % 2;
    return { ...t, name, k: name + "|" + phase, mir: t.r * 7 % 1 < 0.5 };
  });
  for (const it of items) { if (!by.has(it.k)) by.set(it.k, { n: 0, name: it.name, phase: +it.k.split("|")[1] }); by.get(it.k).n++; }
  for (const [k, b] of by) {
    const def = B.tdefs[b.name], sh = sheetOf(def, "front"); if (!sh) { by.delete(k); continue; }
    const m = mat("tree|" + k, sh, cut); const im = new THREE.InstancedMesh(plane(), m, b.n); im.count = 0; im.name = "tree-" + k; im.frustumCulled = false; im.userData.sh = sh; im.userData.phase = b.phase; b.im = im; g.add(im);
  }
  g.userData.items = items; g.userData.by = by; g.userData.kind = "trees"; g.userData.camKey = "";
  B.stats.trees = items.length;
  return g;
}
const M4 = new THREE.Matrix4(), T1 = new THREE.Matrix4(), T2 = new THREE.Matrix4(), RZ = new THREE.Matrix4(), SC = new THREE.Matrix4();
function place(im, i, x, y, a, sh, sx, sy, mir) { // plane faces the camera direction a; pivot_px at (x, y, 0)
  const [cw, ch] = sh.meta.cell, mpp = sh.meta.m_per_px || 0.05, piv = sh.meta.pivot_px || [cw / 2, ch];
  const W = cw * mpp * sx, H = ch * mpp * sy, ox = (0.5 - piv[0] / cw) * W * (mir ? -1 : 1), oz = -(ch - piv[1]) / ch * H;
  T1.makeTranslation(x, y, 0); RZ.makeRotationZ(a + Math.PI / 2); T2.makeTranslation(ox, 0, oz); SC.makeScale(mir ? -W : W, 1, H);
  M4.copy(T1).multiply(RZ).multiply(T2).multiply(SC); im.setMatrixAt(i, M4);
}
// Per frame: re-face to the camera and re-bucket by view; skipped while the camera has not moved.
export function update(R, grp, t) {
  if (!grp || !R.camW) return;
  const [cx, cy] = R.camW, key = Math.round(cx * 4) + "," + Math.round(cy * 4);
  if (grp.userData.kind === "trees") { // sway: one frame index per variant phase (cheap, no per-instance attribute)
    for (const b of grp.userData.by.values()) { const m = b.im.material, sh = b.im.userData.sh, c = sh.meta.clips && (sh.meta.clips.sway || sh.meta.clips.idle); if (c && c.count > 1 && m.map) { const f = c.start + Math.floor(t * (c.fps || 5) + b.phase * 3) % c.count, col = f % sh.meta.cols, row = Math.floor(f / sh.meta.cols); m.map.offset.set(col / sh.meta.cols, 1 - (row + 1) / sh.meta.rows); if (m.normalMap) m.normalMap.offset.copy(m.map.offset); if (m.emissiveMap) m.emissiveMap.offset.copy(m.map.offset); } }
  }
  if (grp.userData.camKey === key) return; grp.userData.camKey = key;
  for (const b of grp.userData.by.values()) b.im.count = 0;
  for (const it of grp.userData.items) {
    const a = Math.atan2(cy - it.y, cx - it.x);
    if (grp.userData.kind === "trees") { const b = grp.userData.by.get(it.k); if (!b) continue; const s = it.s || 1; place(b.im, b.im.count++, it.x, it.y, a, b.im.userData.sh, s, s, it.mir); continue; }
    const rel = wrap(it.face - a), ad = Math.abs(rel), v = ad <= 0.52 ? "front" : ad <= 1.22 ? "34" : ad <= 1.92 ? "side" : "back";
    const b = grp.userData.by.get(it.name); if (!b) continue; const vi = VIEWS.indexOf(v), n = b.im.count++;
    b.im.geometry.attributes.aView.array[n] = vi; const fc = (b.im.userData.shs[vi].meta && b.im.userData.shs[vi].meta.faces) || ROOTF.get(it.name) || "left"; it.lastFaces = fc; it.lastMir = (v === "34" || v === "side") && (fc === "right" ? rel < 0 : rel > 0); it.lastView = v; /* QA-v47 faces (tasbot patch) */
    place(b.im, n, it.x, it.y, a, b.im.userData.shs[vi], it.sx, it.sy, it.lastMir);
  }
  for (const b of grp.userData.by.values()) { b.im.instanceMatrix.needsUpdate = true; if (b.im.geometry.attributes.aView) b.im.geometry.attributes.aView.needsUpdate = true; b.im.visible = b.im.count > 0; }
}
export function stats() { return { ...B.stats, mats: B.mats.size }; }
