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
import { peek, manifest, manifestJSON, sprites as SPR, mirrorFor, fogScaleOf, applyFogScale } from "./sprites25d.js";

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
// Stable per-building seed: the OSM id, else the first vertex (the bundled assets/osm tiles carry no id / b / am / mm,
// and "(f.id || 1)" made every bundled building hash to the same constant: one variant, one buildings_v2 verdict).
export const seedOf = (f) => f.id || (f.c && f.c[0] ? Math.round(f.c[0][0] * 1e5) * 3 + Math.round(f.c[0][1] * 1e5) * 7 : 1);
export function typeOf(f, A) { const t = typeOf0(f, A); B.tc[t] = (B.tc[t] || 0) + 1; return t; }
// QA-MAPBOT-r7: type counts are per build (realm3d calls this at the start of each rebuild), not cumulative.
export function resetCounts() { B.tc = {}; }
function typeOf0(f, A) {
  // Debug: window.__lcForceLandmark = "bell_tower" (etc.) places that landmark on ~1 in 8 large footprints.
  const force = typeof window !== "undefined" && window.__lcForceLandmark;
  f._A = A; const sd = seedOf(f);
  if (force && has(force) && (f._A || 40) > 40 && (sd % 3) === 0) return force;
  const b = String(f.b || "").toLowerCase(), k = f.k || "", lv = f.lv || 0, h = f.h || 0, am = f.am || "", mm = f.mm || "", u = hid({ id: sd * 13 + 5 });
  const pick = (want, fb) => (has(want) ? want : fb);
  if (f.t === "s") return h > 15 || ELEV_RE.test(f.n || "") ? "elevator" : "grain_bins";
  // v42 buildings_v2 (deterministic per OSM id via u2): ruined/abandoned or a sparse flavour share of the matching kind
  const u2 = hid({ id: sd * 29 + 11 }), ab = !!(f.ab || f.dm);
  // a039105b landmarks (buildings/<id>_m): rare, only where the OSM building suits them; own seed u3
  const u3 = hid({ id: sd * 41 + 17 }), nm = String(f.n || ""), church = k === "chapel" || /^(church|chapel|cathedral)$/.test(b) || am === "place_of_worship";
  if ((/^(gatehouse|castle|fort|military|barracks)$/.test(b) || /\b(gate|fort|castle|armou?ry|barracks)\b/i.test(nm)) && has("ruined_gatehouse")) return "ruined_gatehouse";
  if (/^(bell_tower|campanile)$/.test(b) && has("bell_tower")) return "bell_tower";
  if (church && (b === "cathedral" || A > 250) && (ab || u3 < 0.22) && has("collapsed_church")) return "collapsed_church";
  if (church && u3 >= 0.22 && u3 < 0.3 && has("bell_tower")) return "bell_tower";
  // Lily r7b: ~1 per 25–40 cells (was ~1/4); civic 8%, halls 1.5%.
  if ((/^(townhall|courthouse|marketplace)$/.test(am) || /^(civic|public|government|courthouse)$/.test(b)) && u3 < 0.08 && has("gallows_square")) return "gallows_square";
  if (k === "hall" && u3 < 0.015 && has("gallows_square")) return "gallows_square";
  if ((/^(barn|farm_auxiliary)$/.test(b) || (!b && k === "barn")) && A > 250 && u3 < 0.2 && has("tithe_barn")) return "tithe_barn";
  if (/^(detached|house|yes|)$/.test(b) && A > 230 && lv < 3 && (ab ? u3 < 0.5 : u3 < 0.02) && has("burned_manor")) return "burned_manor";
  if (/^(windmill|watermill|mill)$/.test(mm) || /^(mill|windmill|watermill)$/.test(b)) return pick("rotted_mill", pick("barn", "house"));
  if (/^(pub|bar|restaurant|biergarten)$/.test(am)) return (ab || u2 < 0.3) && has("burned_tavern") ? "burned_tavern" : pick("tavern", "shop");
  if (/^(tower|water_tower)$/.test(b) || /^(tower|water_tower)$/.test(mm)) return (ab || u2 < 0.35) && has("sagging_watchtower") ? "sagging_watchtower" : pick("watchtower", "house");
  if ((k === "chapel" || /^(church|chapel|cathedral)$/.test(b) || am === "place_of_worship") && (ab || u2 < 0.25) && has("collapsed_chapel")) return "collapsed_chapel";
  if (ab && A >= 50 && A <= 400 && /^(detached|house|yes|residential|)$/.test(b) && u2 < 0.4 && has("plague_house")) return "plague_house";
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
  if (u2 < 0.025 && A >= 60 && A <= 250 && has("plague_house")) return "plague_house"; // rare flavour among ordinary houses
  return u < 0.16 ? pick("cottage_timber", "house") : u < 0.28 ? pick("cottage_stone", "house") : "house"; // medieval variety
}
const hid = (f) => { const v = f.id || (f.c && f.c[0] ? f.c[0][0] * 1e5 + f.c[0][1] * 1e3 : 1); const x = Math.sin(v * 12.9898) * 43758.5453; return x - Math.floor(x); };
const TREES = { live: ["spruce_live_1", "poplar_live_1", "birch_live_1"], spruce: ["dead_spruce_1", "dead_spruce_2"], poplar: ["dead_poplar_1", "dead_poplar_2"], birch: ["dead_birch_1", "dead_birch_2"], shrub: ["bare_shrub_1", "bare_shrub_2"], stump: ["stump_1", "stump_2"] };
const VIEWS = ["front", "34", "side", "back"];
const B = { types: new Map(), tdefs: null, held: new Set(), mats: new Map(), stats: { buildings: 0, trees: 0, meshes: 0 }, plane: null, tc: {}, live: {}, used: new Map(), pruned: 0 };
window.__lcBuildings = B;

function plane() { if (!B.plane) { B.plane = new THREE.PlaneGeometry(1, 1).rotateX(Math.PI / 2).translate(0, 0, 0.5); B.plane.userData.keep = true; } return B.plane; }
function hold(def) { if (def && def.rec && !B.held.has(def)) { def.rec.refs++; B.held.add(def); } }
function gather(cat, names, onReady, exact) {
  const out = {}; let ok = true;
  for (const n of names) { const d = peek(cat, n, onReady, exact); if (!d || d.disposed) ok = false; else out[n] = d; }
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
  // keyed by atlas resolution (sprites25d detail switch): the current one is loaded exactly; until it lands the other
  // resolution's set (if any) keeps drawing, so a zoom in / out never drops the buildings back to boxes
  const res = (p) => type + (p ? "#p" : ""), live = (t) => t && t.defs && !Object.values(t.defs).some((d) => d.disposed);
  const t = B.types.get(res(SPR.phone)); if (live(t)) return t.defs;
  const defs = gather("buildings", namesOf(type), onReady, true);
  if (defs) { Object.values(defs).forEach(hold); B.types.set(res(SPR.phone), { defs, phone: SPR.phone }); const now = performance.now(); for (const d of Object.values(defs)) B.used.set(d, now); return defs; }
  const o = B.types.get(res(!SPR.phone)); return live(o) ? o.defs : null;
}
const allDefs = () => { const o = {}, cur = [...B.types.values()].sort((a, b) => (a.phone === SPR.phone) - (b.phone === SPR.phone)); for (const t of cur) Object.assign(o, t.defs); return o; }; // current resolution wins
const sheetOf = (def, v) => (def.views && def.views[v]) || (v === "front" ? def.sheet : null);
function mat(key, sh, cut, fogScale) { // shared per (variant, view): base textures, no clones
  const fs = (fogScale < 1 ? fogScale : 1), ck = key + (fs < 1 ? "|f" + fs : "");
  let m = B.mats.get(ck); if (m) return m;
  const T = { ...sh.maps }; if (/^prop-/.test(key)) { T.normal = null; if (!/lamp/.test(key)) T.emissive = null; } // props: albedo only (lamps keep their glow) - 1/3 the textures on phones
  m = new THREE.MeshLambertMaterial({ map: T.albedo.e.t, normalMap: T.normal ? T.normal.e.t : null, emissiveMap: T.emissive ? T.emissive.e.t : null, emissive: T.emissive ? 0xffffff : 0x000000, alphaTest: 0.4, side: THREE.DoubleSide });
  if (m.normalMap) m.normalScale = new THREE.Vector2(1.1, 1.1);
  if (sh.meta.cols > 1) { m.map = m.map.clone(); m.map.repeat.set(1 / sh.meta.cols, 1 / sh.meta.rows); m.map.needsUpdate = true; if (m.normalMap) { m.normalMap = m.normalMap.clone(); m.normalMap.repeat.copy(m.map.repeat); m.normalMap.needsUpdate = true; } if (m.emissiveMap) { m.emissiveMap = m.emissiveMap.clone(); m.emissiveMap.repeat.copy(m.map.repeat); m.emissiveMap.needsUpdate = true; } m.userData.anim = true; }
  m = cut ? cut(m) : m; applyFogScale(m, fs); m.userData.sheet = sh; B.mats.set(ck, m); return m;
}
// variant: the painted widths closest to the footprint (within 1.5 m of the best), then one of those by OSM id; ruin slot
// ruin roll per OSM id: ~12 %, 65 % for abandoned / disused / ruins=yes; rubble for demolished or tiny footprints
export function ruinState(f, A) { const u = hid(f); if (f.dm || (f.ab && A < 30)) return "rubble"; return u < (f.ab ? RUIN_ABANDONED : RUIN_CHANCE) ? (A < 22 ? "rubble" : "ruin") : ""; }
function pickVariant(type, w, f) {
  const tt = B.types.get(type + (SPR.phone ? "#p" : "")) || B.types.get(type + (SPR.phone ? "" : "#p")), defs = tt.defs, K = KINDS[type], st = ruinState(f, f._A || w * w);
  const ok = (l) => (l || []).filter((n) => defs[n]), rub = ok(KINDS.rubble && KINDS.rubble.base), ru = ok(K.ruin);
  let pool = st === "rubble" && rub.length ? rub : st === "ruin" && ru.length ? ru : st === "ruin" && f.ab && rub.length ? rub : ok(K.base);
  if (!pool.length) pool = ok(K.base);
  const dw = (n) => Math.abs(sizeOf(defs[n])[0] - w), best = Math.min(...pool.map(dw)), near = pool.filter((n) => dw(n) <= best + 1.5); // width class from the footprint
  return near[Math.floor(hid({ id: seedOf(f) * 7 + 3 }) * near.length) % near.length];
}
// footprint the art stands for: real_size_m (a039105b: size_m became the painted width incl. overhang), else size_m
function sizeOf(def) { const m = def.root || def.meta || {}; return m.real_size_m || m.size_m || [8, m.height_m || 8, 10]; }
const heightOf = (def) => (def.root && def.root.height_m) || sizeOf(def)[1];
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
// r9 ravens: perch anchors per view in a tree / building frames.json ("perch_px": [[x, y], ...] in that sheet's cell pixels,
// feet contact on a branch / ridge, phone sheets pre-scaled; trees also "perch_px_frames"[f][i] per sway frame). Mapped with
// exactly place()'s card transform for the view / mirror the camera at (cx, cy) currently sees (mirror = x' = cell_w - x about
// the pivot) -> { pts: [[x, y, z], ...] world-group metres, key: view id (anchors are not matched across views: re-pick when it
// changes) }. pts [] = this view has no valid perch; null = the art has no perch_px at all (callers use their fallback).
function anchorsOf(grp, it, cx, cy) {
  const a = Math.atan2(cy - it.y, cx - it.x), b = grp.userData.by.get(it.name); if (!b) return null; let sh, mir, sx, sy, v = "front", f = 0;
  if (grp.userData.kind === "trees") { sh = b.shs[b.names.indexOf(it.name)]; mir = it.mir; sx = sy = it.s || 1;
    const c = sh && sh.meta.clips && (sh.meta.clips.sway || sh.meta.clips.idle), U = b.im.material.userData.treeU; // the shader's sway frame
    if (c && U) f = ((Math.floor(U.uTime.value * (c.fps || 5) + (it.phase || 0) * 3) % (c.count || 1)) + (c.count || 1)) % (c.count || 1); }
  else { const rel = wrap(it.face - a), ad = Math.abs(rel), ni = b.names.indexOf(it.name); v = ad <= 0.52 ? "front" : ad <= 1.22 ? "34" : ad <= 1.92 ? "side" : "back";
    sh = b.im.userData.shs[ni * 4 + VIEWS.indexOf(v)]; const fc = sh && (sh.meta.faces || b.faces[ni]); mir = (v === "34" || v === "side") && mirrorFor(fc, rel); sx = it.sx; sy = it.sy; }
  const m = sh && sh.meta; if (!m || !Array.isArray(m.perch_px)) return null;
  const P = (m.perch_px_frames && m.perch_px_frames[f]) || m.perch_px, key = v + (mir ? "m" : "");
  const mpp = m.m_per_px || 0.05, piv = m.pivot_px || [m.cell[0] / 2, m.cell[1]], ux = -Math.sin(a), uy = Math.cos(a); // card x axis = RZ(a + pi/2)
  return { key, pts: P.map((q) => { const lx = (mir ? -1 : 1) * (q[0] - piv[0]) * mpp * sx, z = (piv[1] - q[1]) * mpp * sy; return [it.x + ux * lx, it.y + uy * lx, z]; }) };
}
export { anchorsOf };
// r9 ravens: the billboard rect of a tree / building card as the camera at (cx, cy) sees it (same view / mirror / sheet as
// anchorsOf) -> { x, y, ax, ay (card x axis), l0, l1 (lateral extent, m), z0, z1 (height range, m) } or null. Cell rect, not the
// painted silhouette: used to keep raven flight paths out from behind cards (occlusion scoring), so erring large is fine.
function cardRect(grp, it, cx, cy) {
  const a = Math.atan2(cy - it.y, cx - it.x), b = grp.userData.by.get(it.name); if (!b) return null; let sh, mir, sx, sy;
  if (grp.userData.kind === "trees") { sh = b.shs[b.names.indexOf(it.name)]; mir = it.mir; sx = sy = it.s || 1; }
  else { const rel = wrap(it.face - a), ad = Math.abs(rel), ni = b.names.indexOf(it.name), v = ad <= 0.52 ? "front" : ad <= 1.22 ? "34" : ad <= 1.92 ? "side" : "back";
    sh = b.im.userData.shs[ni * 4 + VIEWS.indexOf(v)]; const fc = sh && (sh.meta.faces || b.faces[ni]); mir = (v === "34" || v === "side") && mirrorFor(fc, rel); sx = it.sx; sy = it.sy; }
  const m = sh && sh.meta; if (!m || !m.cell) return null;
  const mpp = m.m_per_px || 0.05, piv = m.pivot_px || [m.cell[0] / 2, m.cell[1]], e0 = -piv[0] * mpp * sx, e1 = (m.cell[0] - piv[0]) * mpp * sx;
  return { x: it.x, y: it.y, ax: -Math.sin(a), ay: Math.cos(a), l0: mir ? -e1 : e0, l1: mir ? -e0 : e1, z0: (piv[1] - m.cell[1]) * mpp * sy, z1: piv[1] * mpp * sy };
}
export { cardRect };

// houses: [{ x, y, w, d, face, h (OSM metres or 0), type, f }] (metres, world group). Returns a Group or null.
export function buildHouses(R, list, cut) {
  if (!list.length) return null; const D = allDefs();
  const g = new THREE.Group(); g.name = "buildings25d";
  const items = list.map((o) => {
    const name = pickVariant(o.type, o.w, o.f), def = D[name], sz = sizeOf(def);
    const sx = Math.max(0.6, Math.min(1.8, o.w / sz[0])), sy = o.h ? Math.max(0.7, Math.min(1.7, o.h / heightOf(def))) : sx;
    return { x: o.x, y: o.y, face: o.face, type: o.type, name, def, sx, sy };
  });
  instFaced(g, items, D, cut, "bb-", R); markLive("bb", items.map((i) => i.def)); B.stats.buildings = items.length; B.stats.meshes = g.userData.groups.length;
  return g;
}
// shared: one InstancedMesh per (name, view), capacity = items of that name; update() re-buckets by camera angle
function instFaced(g, items, D, cut, pre, R) { // the 4 view atlases of a variant are bound together and a per-instance index (variant * 4 + view) picks one in the shader; on GPUs with enough sampler units (desktop: 32) several variants share one InstancedMesh
  const cnt = new Map(); for (const it of items) cnt.set(it.name, (cnt.get(it.name) || 0) + 1);
  const names = [...cnt.keys()].filter((n) => sheetOf(D[n], "front"));
  const maxT = (R && R.renderer && R.renderer.capabilities.maxTextures) || 16, per = window.__lcFacedPer || (maxT >= 32 ? 2 : 1); // 2 variants x 4 views x (albedo + emissive) = 16 samplers: only on 32-unit GPUs // 4 views x (albedo + emissive)
  // Don't batch a landmark with a regular building: they share one material, so fogScale would leak.
  const buckets = []; { const m = new Map(); for (const n of names) { const k = fogScaleOf(D[n]); if (!m.has(k)) { const a = []; m.set(k, a); buckets.push(a); } m.get(k).push(n); } }
  const by = new Map(), groups = [];
  for (const list of buckets) for (let gi = 0; gi * per < list.length; gi++) {
    const gn = list.slice(gi * per, gi * per + per), n = gn.reduce((a, k) => a + cnt.get(k), 0);
    const shs = gn.flatMap((k) => { const f = sheetOf(D[k], "front"); return VIEWS.map((v) => sheetOf(D[k], v) || f); });
    const geo = plane().clone(); geo.userData = {}; /* the clone inherited keep: realm3d's group teardown never freed it (~24 per rebuild) */ geo.setAttribute("aView", new THREE.InstancedBufferAttribute(new Float32Array(n), 1));
    const im = new THREE.InstancedMesh(geo, matV(pre + gn.map((k) => D[k].key || k).join("+"), shs, cut, fogScaleOf(D[gn[0]])), n); im.count = 0; im.name = pre + gn.join("+"); im.frustumCulled = false; im.userData.shs = shs; im.userData.sh = shs[0];
    const b = { im, names: gn, faces: gn.map((k) => (D[k].root && D[k].root.faces) || null) }; im.material.userData.defs = gn.map((k) => D[k]); groups.push(b); g.add(im); for (const k of gn) by.set(k, b);
  }
  g.userData.items = items; g.userData.by = by; g.userData.groups = groups; g.userData.kind = "faced"; g.userData.camKey = ""; g.userData.anchorsOf = (it, cx, cy) => anchorsOf(g, it, cx, cy); g.userData.cardOf = (it, cx, cy) => cardRect(g, it, cx, cy);
}
let BLACK = null;
// r8 streaming rise-in: every faced/tree material grows out of the ground (base pivot) over ~0.45 s the first time it
// draws, so art that streams in mid-walk "rises" instead of popping. One float uniform per material, no extra draws.
const GROW = []; const GROW_MS = 450;
const growU = () => { const u = { value: 0 }; GROW.push({ u, t0: 0 }); return u; };
const growVS = (vs) => "uniform float uGrow;\n" + vs.replace("#include <begin_vertex>", "#include <begin_vertex>\ntransformed.z *= uGrow; transformed.xy *= mix(0.6, 1.0, clamp(uGrow, 0.0, 1.0));");
export function tickGrow(now) {
  for (let i = GROW.length - 1; i >= 0; i--) { const g = GROW[i]; if (!g.t0) g.t0 = now; const k = Math.min(1, (now - g.t0) / GROW_MS), c = k - 1; g.u.value = k >= 1 ? 1 : 1 + 2.4 * c * c * c + 1.4 * c * c; if (k >= 1) GROW.splice(i, 1); }
  return GROW.length;
}
export const growing = () => GROW.length;
function matV(key, shs, cut, fogScale) {
  const fs = (fogScale < 1 ? fogScale : 1), ck = key + (fs < 1 ? "|f" + fs : "");
  let m = B.mats.get(ck); if (m) return m;
  const prop = /^prop-/.test(key), em = (sh) => (sh.maps.emissive && !(prop && !/lamp/.test(key)) ? sh.maps.emissive.e.t : null), anyEm = shs.some(em);
  if (anyEm && !BLACK) { BLACK = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); BLACK.needsUpdate = true; }
  m = new THREE.MeshLambertMaterial({ map: shs[0].maps.albedo.e.t, emissiveMap: anyEm ? em(shs[0]) || BLACK : null, emissive: anyEm ? 0xffffff : 0x000000, alphaTest: 0.4, side: THREE.DoubleSide });
  m = cut ? cut(m) : m; const prev = m.onBeforeCompile, U = {};
  U.uGrow = growU(); const NV = shs.length; for (let i = 1; i < NV; i++) { U["uMap" + i] = { value: shs[i].maps.albedo.e.t }; if (anyEm) U["uEm" + i] = { value: em(shs[i]) || BLACK }; }
  m.onBeforeCompile = (sh, r) => {
    if (prev) prev.call(m, sh, r); Object.assign(sh.uniforms, U);
    sh.vertexShader = "attribute float aView;\nvarying float vView;\n" + growVS(sh.vertexShader).replace("#include <begin_vertex>", "#include <begin_vertex>\nvView = aView;");
    const pick = (a, b) => { let e = `texture2D(${a}, vMapUv)`; for (let i = 1; i < NV; i++) e = `(vView < ${i - 0.5} ? ${e} : texture2D(${b}${i}, vMapUv))`; return e; };
    const decl = (b) => "uniform sampler2D " + Array.from({ length: NV - 1 }, (_, i) => b + (i + 1)).join(", ") + ";\n";
    sh.fragmentShader = "varying float vView;\n" + decl("uMap") + (anyEm ? decl("uEm") : "") + sh.fragmentShader
      .replace("#include <map_fragment>", "#ifdef USE_MAP\n  diffuseColor *= " + pick("map", "uMap") + ";\n#endif")
      .replace("#include <emissivemap_fragment>", anyEm ? "#ifdef USE_EMISSIVEMAP\n  totalEmissiveRadiance *= " + pick("emissiveMap", "uEm") + ".rgb;\n#endif" : "#include <emissivemap_fragment>");
  };
  const pk = m.customProgramCacheKey ? m.customProgramCacheKey.bind(m) : () => "";
  m.customProgramCacheKey = () => pk() + "|views" + shs.length + (anyEm ? "e" : "");
  applyFogScale(m, fs); m.userData.sheet = shs[0]; B.mats.set(ck, m); return m;
}
// ---- props (Artbot2: lamps, poles, mailboxes, stop signs, fences, hedges, wells, carts, stalls, gravestones, barrels)
const P = { defs: {} };
export function propDefs(names, onReady) { // the subset of names already loaded (lazy: each loads on first request)
  const out = {}; for (const n of new Set(names)) { const d = peek("props", n, onReady); if (d && !d.disposed) { hold(d); out[n] = d; if (!B.used.has(d)) B.used.set(d, performance.now()); } } return out;
}
// items: [{ x, y, face, name, s? }]; real size from the atlas (m_per_px); items whose art is not loaded yet are skipped
export function buildProps(R, items, cut) {
  const D = propDefs(items.map((i) => i.name)); const list = items.filter((i) => D[i.name]).map((i) => ({ x: i.x, y: i.y, face: i.face || 0, name: i.name, sx: i.s || 1, sy: i.s || 1 }));
  if (!list.length) return null; const g = new THREE.Group(); g.name = "props25d"; instFaced(g, list, D, cut, "prop-", R); markLive("prop", list.map((i) => D[i.name]));
  B.stats.props = list.length; return g;
}
// trees: [{ x, y, r (0..1 hash), kind? ("spruce"|"poplar"|"birch"|"shrub"|"stump"), s (scale) }]
export function buildTrees(R, list, cut) {
  if (!B.tdefs || !list.length) return null;
  const g = new THREE.Group(); g.name = "trees25d";
  const items = list.map((t) => {
    const kinds = t.kind && TREES[t.kind] ? TREES[t.kind] : t.r < 0.05 ? TREES.stump : t.r < 0.16 ? TREES.shrub : t.r < 0.42 ? TREES.spruce : t.r < 0.6 ? TREES.poplar : t.r < 0.75 ? TREES.birch : TREES.live; // ~25 % live (Artbot2), the rest dead
    const name = kinds[Math.floor(t.r * 997) % kinds.length], phase = Math.floor(t.r * 131) % 2;
    return { ...t, name, k: name, phase, mir: t.r * 7 % 1 < 0.5 };
  }).filter((it) => sheetOf(B.tdefs[it.name], "front"));
  // Batched: several variants share one InstancedMesh, each with its own atlas bound as a sampler; a per-instance
  // (variant, phase) attribute picks the atlas and the sway frame is computed in the vertex shader (uTime).
  // Group size from the GPU's sampler budget (3 maps per variant): 16 units -> 4 variants per draw.
  const names = [...new Set(items.map((i) => i.name))];
  const maxT = (R && R.renderer && R.renderer.capabilities.maxTextures) || 16, per = window.__lcTreePer || Math.max(1, Math.min(6, Math.floor((maxT - 3) / 3)));
  const by = new Map(), groups = [];
  for (let gi = 0; gi * per < names.length; gi++) groups.push(names.slice(gi * per, gi * per + per));
  for (const gn of groups) {
    const shs = gn.map((n) => sheetOf(B.tdefs[n], "front")), n = items.filter((i) => gn.includes(i.name)).length;
    const geo = plane().clone(); geo.userData = {}; /* the clone inherited keep: realm3d's group teardown never freed it (~24 per rebuild) */ geo.setAttribute("aTP", new THREE.InstancedBufferAttribute(new Float32Array(n * 2), 2));
    const im = new THREE.InstancedMesh(geo, treeMat("trees|" + gn.join(","), shs, cut), n); im.count = 0; im.name = "trees-" + gn.join("+"); im.frustumCulled = false;
    const b = { im, names: gn, shs }; g.add(im); for (const nm of gn) by.set(nm, b);
  }
  g.userData.items = items; g.userData.by = by; g.userData.groups = [...new Set(by.values())]; g.userData.kind = "trees"; g.userData.camKey = ""; g.userData.anchorsOf = (it, cx, cy) => anchorsOf(g, it, cx, cy); g.userData.cardOf = (it, cx, cy) => cardRect(g, it, cx, cy);
  B.stats.trees = items.length; B.stats.treeDraws = g.userData.groups.length;
  return g;
}
let FLATN = null;
function treeMat(key, shs, cut) {
  let m = B.mats.get(key); if (m) return m;
  const N = shs.length, anyN = shs.some((h) => h.maps.normal), anyE = shs.some((h) => h.maps.emissive);
  if ((anyN || anyE) && !FLATN) { FLATN = new THREE.DataTexture(new Uint8Array([128, 128, 255, 255]), 1, 1); FLATN.needsUpdate = true; }
  if (anyE && !BLACK) { BLACK = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); BLACK.needsUpdate = true; }
  const tx = (h, k, d) => (h.maps[k] ? h.maps[k].e.t : d);
  m = new THREE.MeshLambertMaterial({ map: tx(shs[0], "albedo"), normalMap: anyN ? tx(shs[0], "normal", FLATN) : null, emissiveMap: anyE ? tx(shs[0], "emissive", BLACK) : null, emissive: anyE ? 0xffffff : 0x000000, alphaTest: 0.4, side: THREE.DoubleSide });
  if (m.normalMap) m.normalScale = new THREE.Vector2(1.1, 1.1);
  m = cut ? cut(m) : m; const prev = m.onBeforeCompile;
  const U = { uTime: { value: 0 }, uClip: { value: shs.map((h) => { const c = (h.meta.clips && (h.meta.clips.sway || h.meta.clips.idle)) || { start: 0, count: 1, fps: 1 }; return new THREE.Vector4(c.start || 0, Math.max(1, c.count || 1), c.fps || 5, 0); }) },
    uGrid: { value: shs.map((h) => new THREE.Vector2(h.meta.cols || 1, h.meta.rows || 1)) }, uGrow: growU() };
  for (let i = 1; i < N; i++) { U["uA" + i] = { value: tx(shs[i], "albedo") }; if (anyN) U["uN" + i] = { value: tx(shs[i], "normal", FLATN) }; if (anyE) U["uE" + i] = { value: tx(shs[i], "emissive", BLACK) }; }
  const pick = (base, pre, uvv) => { let e = `texture2D(${base}, ${uvv})`; for (let i = 1; i < N; i++) e = `(vTex < ${i - 0.5} ? ${e} : texture2D(${pre}${i}, ${uvv}))`; return e; };
  const decl = (pre) => (N > 1 ? "uniform sampler2D " + Array.from({ length: N - 1 }, (_, i) => pre + (i + 1)).join(", ") + ";\n" : "");
  m.onBeforeCompile = (sh, r) => {
    if (prev) prev.call(m, sh, r); Object.assign(sh.uniforms, U);
    sh.vertexShader = `attribute vec2 aTP;\nuniform float uTime;\nuniform vec4 uClip[${N}];\nuniform vec2 uGrid[${N}];\nvarying float vTex;\nvarying vec2 vTUv;\n` + growVS(sh.vertexShader).replace("#include <uv_vertex>", `#include <uv_vertex>
  { int ti = int(aTP.x + 0.5); vec4 c = uClip[0]; vec2 gr = uGrid[0];
    for (int k = 1; k < ${N}; k++) { if (k == ti) { c = uClip[k]; gr = uGrid[k]; } }
    float f = c.x + mod(floor(uTime * c.z + aTP.y * 3.0), c.y), col = mod(f, gr.x), row = floor(f / gr.x);
    vTex = aTP.x; vTUv = uv / gr + vec2(col / gr.x, 1.0 - (row + 1.0) / gr.y); }`);
    let fs = "varying float vTex;\nvarying vec2 vTUv;\n" + decl("uA") + (anyN ? decl("uN") : "") + (anyE ? decl("uE") : "") + sh.fragmentShader;
    fs = fs.replace("#include <map_fragment>", "#ifdef USE_MAP\n  diffuseColor *= " + pick("map", "uA", "vTUv") + ";\n#endif");
    if (anyN) fs = fs.replace("#include <normal_fragment_maps>", THREE.ShaderChunk.normal_fragment_maps.split("texture2D( normalMap, vNormalMapUv )").join(pick("normalMap", "uN", "vTUv")).split("vNormalMapUv").join("vTUv"));
    if (anyE) fs = fs.replace("#include <emissivemap_fragment>", "#ifdef USE_EMISSIVEMAP\n  totalEmissiveRadiance *= " + pick("emissiveMap", "uE", "vTUv") + ".rgb;\n#endif");
    sh.fragmentShader = fs;
  };
  const pk = m.customProgramCacheKey ? m.customProgramCacheKey.bind(m) : () => "";
  m.customProgramCacheKey = () => pk() + "|trees" + N + (anyN ? "n" : "") + (anyE ? "e" : "");
  m.userData.sheet = shs[0]; m.userData.treeU = U; B.mats.set(key, m); return m;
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
  if (GROW.length) tickGrow(performance.now());
  if (!grp || !R.camW) return;
  const [cx, cy] = R.camW, key = Math.round(cx * 4) + "," + Math.round(cy * 4);
  if (grp.userData.kind === "trees") for (const b of grp.userData.groups) { const U = b.im.material.userData.treeU; if (U) U.uTime.value = t; } // sway frame computed in-shader
  if (grp.userData.camKey === key) return; grp.userData.camKey = key;
  for (const b of grp.userData.groups) b.im.count = 0;
  for (const it of grp.userData.items) {
    const a = Math.atan2(cy - it.y, cx - it.x);
    if (grp.userData.kind === "trees") { const b = grp.userData.by.get(it.name); if (!b) continue; const s = it.s || 1, n = b.im.count++, vi = b.names.indexOf(it.name), A = b.im.geometry.attributes.aTP.array; A[n * 2] = vi; A[n * 2 + 1] = it.phase; place(b.im, n, it.x, it.y, a, b.shs[vi], s, s, it.mir); continue; }
    const rel = wrap(it.face - a), ad = Math.abs(rel), v = ad <= 0.52 ? "front" : ad <= 1.22 ? "34" : ad <= 1.92 ? "side" : "back";
    const b = grp.userData.by.get(it.name); if (!b) continue; const vi = b.names.indexOf(it.name) * 4 + VIEWS.indexOf(v), n = b.im.count++;
    const fc = b.im.userData.shs[vi].meta.faces || b.faces[b.names.indexOf(it.name)]; // per-view faces (left / right / front), as sprites25d
    b.im.geometry.attributes.aView.array[n] = vi; place(b.im, n, it.x, it.y, a, b.im.userData.shs[vi], it.sx, it.sy, (v === "34" || v === "side") && mirrorFor(fc, rel));
  }
  for (const b of grp.userData.groups) { b.im.instanceMatrix.needsUpdate = true; const at = b.im.geometry.attributes.aView || b.im.geometry.attributes.aTP; if (at) at.needsUpdate = true; b.im.visible = b.im.count > 0; }
}
export function stats() { return { ...B.stats, mats: B.mats.size, held: B.held.size, types: B.types.size, pruned: B.pruned, typeCounts: { ...B.tc } }; }
// ---- texture budget: building / prop atlases are held while a live group uses them; once no group has used a variant
// for maxAge ms its materials are disposed and its def released (sprites25d's sweep then frees the GPU textures).
function markLive(kind, defs) { B.live[kind] = new Set(defs); const t = performance.now(); for (const d of defs) B.used.set(d, t); }
// 3D view suspended: no group is live any more (prune(0) then frees every building / prop set)
export function forget() { B.live = {}; }
export function prune(maxAge = 60000) {
  const now = performance.now(), live = new Set(Object.values(B.live).flatMap((x) => [...x])), trees = new Set(Object.values(B.tdefs || {}));
  const stale = (d) => !live.has(d) && !trees.has(d) && now - (B.used.get(d) || 0) > maxAge;
  for (const [k, m] of B.mats) { const ds = m.userData.defs; if (!ds || !ds.every(stale)) continue; m.dispose(); B.mats.delete(k); }
  for (const d of [...B.held]) { if (!stale(d)) continue; if (d.rec) { d.rec.refs--; d.rec.last = now; } B.held.delete(d); B.used.delete(d); B.pruned++; }
  for (const [t, v] of B.types) if (Object.values(v.defs).some((d) => !B.held.has(d))) { for (const d of Object.values(v.defs)) if (B.held.has(d) && !live.has(d)) { if (d.rec) d.rec.refs--; B.held.delete(d); } B.types.delete(t); }
}
setInterval(() => { try { prune(); } catch (e) {} }, 20000);
