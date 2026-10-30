// LifeCraft SpriteBillboard: generic 2.5D sprite for the 3D map (hordes, ravens, chests/mimic, caches, haunts, FX,
// avatar, NPCs, rural props). Lit (Lambert), normal-mapped, camera-facing about the world up axis, animation clips.
// Reads ArtBot's atlas format (artbot branch, art/sprites/README.md). Runtime index: assets/sprites/manifest.json
//   { format, entries: { "<category>/<name>": { category, dir, frames: "frames.json"|"directions.json", clips, views,
//     additive, height_m } } }
//   frames.json { cell:[w,h], cols, rows, atlas:[W,H], pivot_px:[x,y] (feet = bottom centre),
//                 clips:{ name:{start,count,fps,loop} }, maps:{albedo,normal,emissive} (relative to that frames.json),
//                 views?:{ front|34|back: { dir:"views/<v>/", cell } } -> views/<v>/frames.json (+ views/<v>/phone/) }
//   frame idx = start+i; col = idx % cols, row = floor(idx / cols). Normals: tangent-space, OpenGL +Y.
//   directions.json { directions:{S,SE,E,NE,N: "dirs/<d>/frames.json"}, mirror:{SW:"SE",W:"E",NW:"NE"} }
// Phones / low-end devices load the 50% atlases in views/<v>/phone/ or, for single-sheet defs, <dir>phone/
// (sprites.phone; ?sprites=phone|hi overrides). Phone mode never falls back to a full-size sheet when a phone/ one exists.
// Memory: textures are cached per URL and every billboard clones them (clones share one GPU upload, the offset is a
// per-material uniform); defs are ref-counted and disposed 30 s after their last billboard is released.
// Legacy paths (assets/art2d/...) and the procedural demo (assets/art3d/sprites/_demo) stay as fallbacks.
import * as THREE from "./vendor/three.module.min.js";

const ROOT = "assets/sprites/", LEGACY = "assets/art2d/";
const S = { defs: new Map(), tex: new Map(), manifest: undefined, man: null, legacy: null, demo: false, phone: detectPhone(), loads: 0, disposed: 0 };
export const sprites = S;
window.__lcSprites = S;
function detectPhone() {
  try {
    const q = new URLSearchParams(location.search).get("sprites") || localStorage.getItem("lc.sprites");
    if (q === "phone") return true; if (q === "hi") return false;
    const mem = navigator.deviceMemory || 8, small = Math.min(screen.width, screen.height) <= 520;
    return mem <= 4 || small || (matchMedia && matchMedia("(pointer:coarse)").matches && (navigator.hardwareConcurrency || 8) <= 6);
  } catch { return false; }
}
export function setPhone(on) { S.phone = !!on; }
const texL = new THREE.TextureLoader();
function baseTex(url, srgb) {
  let e = S.tex.get(url);
  if (!e) { let ok; e = { t: null, refs: 0, ready: new Promise((r) => (ok = r)) }; e.t = texL.load(url, () => { S.loads++; ok(true); }, undefined, () => { e.failed = true; ok(false); }); if (srgb) e.t.colorSpace = THREE.SRGBColorSpace; e.t.anisotropy = 4; S.tex.set(url, e); }
  return e;
}
const absU = (dir, f) => (f ? (/^(data:|blob:|\/|https?:)/.test(f) || f.startsWith("assets/") ? f : dir + f) : null);
async function getJSON(u) { try { const r = await fetch(u); return r.ok ? await r.json() : null; } catch { return null; } }
async function settle(sheets) { // resolve once atlases decode (clones made before an image exists never upload)
  await Promise.all(sheets.flatMap((sh) => Object.values(sh.maps).filter(Boolean).map((m) => m.e.ready)));
  for (const sh of sheets) for (const k of Object.keys(sh.maps)) if (sh.maps[k] && sh.maps[k].e.failed) sh.maps[k] = null;
  return sheets.every((sh) => sh.maps.albedo);
}
// Shared prop atlas (nn-perf prototype, tools/perf/build_prop_atlas.py): single-sheet prop atlases packed into 2048 px
// pages; a packed sheet samples its page through rect = [u0, v0, uw, vh] (UV, v up). ?propatlas=0 / lc.propatlas=0 opts out.
const PATLAS = ROOT + "props/_atlas/";
function propAtlasOn() { try { const q = new URLSearchParams(location.search).get("propatlas") || localStorage.getItem("lc.propatlas"); return q !== "0"; } catch { return true; } }
function packed(dir) { const A = S.patlas; if (!A || !dir.startsWith(PATLAS.slice(0, -7))) return null; for (const t of Object.values(A.tiers)) { const e = t.sheets[dir]; if (e) return { e, page: t.pages[e.page], P: t.pages[e.page].size || A.page }; } return null; }
export const uvRect = (sh) => (sh && sh.rect) || [0, 0, 1, 1];
function sheet(dir, meta) { // one atlas: meta + base textures (shared, never mutated)
  const m = meta.maps || {};
  const T = (f, srgb) => { const u = absU(dir, f); if (!u) return null; const e = baseTex(u, srgb); return { url: u, e }; };
  const pk = packed(dir);
  if (pk) { // same page textures for every packed sheet; maps the sheet lacks stay null (unchanged material setup)
    const [x, y, w, h] = pk.e.rect, P = pk.P, has = (k) => m[k] && pk.e.maps.includes(k), U = (k, srgb) => (has(k) ? T(PATLAS + pk.page[k], srgb) : null);
    return { dir, meta, rect: [x / P, 1 - (y + h) / P, w / P, h / P], maps: { albedo: U("albedo", true), normal: U("normal", false), emissive: U("emissive", true) } };
  }
  return { dir, meta, maps: { albedo: T(m.albedo, true), normal: T(m.normal, false), emissive: T(m.emissive, true) } };
}
// Load one billboard definition from a directory (cached). Resolves to null if the frames file is missing.
export function loadBillboard(dir, opts = {}) {
  if (!dir.endsWith("/")) dir += "/";
  const key = dir + (S.phone ? "#phone" : "");
  if (S.defs.has(key)) { const d = S.defs.get(key); d.last = performance.now(); return d.p; }
  const rec = { p: null, def: null, refs: 0, last: performance.now() };
  rec.p = (async () => {
    if ((opts.frames || "").endsWith("directions.json")) return loadDirectional(dir, opts, rec);
    const meta = await getJSON(dir + (opts.frames || "frames.json")); if (!meta || !meta.cell) return null;
    const info = meta.height_m ? null : await getJSON(dir + "info.json");
    const views = {};
    for (const [k, v] of Object.entries(meta.views && typeof meta.views === "object" ? meta.views : {})) {
      if (!v) continue;
      if (v.cell && v.maps) { views[k] = sheet(dir, v); continue; } // inline view (legacy)
      if (!v.dir || v.mirror_of) continue;
      const vd = dir + v.dir; let vm = S.phone ? await getJSON(vd + "phone/frames.json") : null, base = vm ? vd + "phone/" : vd;
      if (!vm) vm = await getJSON(vd + "frames.json");
      if (vm && vm.cell) views[k] = sheet(base, vm);
    }
    let main = views.front;
    if (!main) { // single-sheet def (haunts, fx, chests, ravens, flat props): phone mode uses <dir>phone/ (50% atlas) when present
      const pm = S.phone && (!opts.frames || opts.frames === "frames.json") ? await getJSON(dir + "phone/frames.json") : null;
      main = pm && pm.cell && pm.maps ? sheet(dir + "phone/", { ...pm, clips: pm.clips || meta.clips }) : sheet(dir, meta);
    }
    if (!(await settle([main, ...Object.values(views)]))) return null;
    const def = { dir, key, rec, meta: main.meta, sheet: main, views, additive: opts.additive != null ? !!opts.additive : !!meta.additive,
      height: opts.height_m || (info && info.height_m) || meta.height_m || 1.8, entry: opts };
    rec.def = def; return def;
  })();
  S.defs.set(key, rec);
  return rec.p;
}
async function loadDirectional(dir, opts, rec) {
  const dj = await getJSON(dir + "directions.json"); if (!dj || !dj.directions) return null;
  const dirs = {};
  await Promise.all(Object.entries(dj.directions).map(async ([d, f]) => { const sub = dir + f.replace(/frames\.json$/, ""); const pm = S.phone ? await getJSON(sub + "phone/frames.json") : null; const m = pm || await getJSON(sub + "frames.json"); if (m && m.cell) dirs[d] = sheet(pm ? sub + "phone/" : sub, m); }));
  const main = dirs.S || Object.values(dirs)[0]; if (!main || !(await settle(Object.values(dirs)))) return null;
  const def = { dir, key: rec && dir, rec, meta: main.meta, sheet: main, views: {}, dirs, mirror: dj.mirror || { SW: "SE", W: "E", NW: "NE" }, additive: false, height: opts.height_m || 1.8, entry: opts };
  if (rec) rec.def = def; return def;
}
export function manifest() { return S.manP || (S.manP = loadManifest()); }
async function loadManifest() {
  const j = await getJSON(ROOT + "manifest.json");
  const M = {};
  if (j && j.entries) for (const [k, e] of Object.entries(j.entries)) M[k] = e;
  S.manifest = j; S.man = M;
  const lj = await getJSON(LEGACY + "sprites/manifest.json"); const L = {};
  if (Array.isArray(lj)) for (const e of lj) L[e.category + "/" + e.name] = e; else Object.assign(L, lj || {});
  S.legacy = L;
  S.patlas = propAtlasOn() ? await getJSON(PATLAS + "atlas.json") : null;
  return j;
}
export function entry(category, name) { return S.man && S.man[category + "/" + name]; }
export function entries() { return S.man || {}; }
// Resolve a sprite by category/name ("hordes","bone_file/grunt"; "chests","mimic"; "player","avatar"): manifest entry,
// then the legacy folders. Returns a def promise (null when nothing is there).
export function spriteFor(category, name) {
  if (S.demo && (category === "hordes" || category === "creatures")) return loadBillboard("assets/art3d/sprites/_demo/", { height_m: 1.9 });
  const go = () => {
    const e = entry(category, name);
    if (e) return loadBillboard(e.dir.startsWith("assets/") ? e.dir : ROOT + e.dir, e);
    const l = S.legacy && S.legacy[category + "/" + name];
    if (l) return loadBillboard(l.dir ? (l.dir.startsWith("assets/") ? l.dir : LEGACY + l.dir) : LEGACY + "sprites/" + category + "/" + name, l);
    return Promise.resolve(null);
  };
  return S.man ? go() : manifest().then(go);
}
export function hordeCreature(horde, creature) {
  if (S.demo) return loadBillboard("assets/art3d/sprites/_demo/", { height_m: 1.9 });
  return spriteFor("hordes", horde + "/" + creature).then((d) => d || loadBillboard(LEGACY + "hordes2d/" + horde + "/" + creature + "/"));
}
export function hordeNames() { return [...new Set(Object.values(S.man || {}).filter((e) => e.category === "hordes").map((e) => e.horde))]; }
export function setDemo(on) { S.demo = !!on; }
// Synchronous helper for render loops: the def if loaded, else null (starts the load; onReady fires once it lands).
const ready = new Map();
export function peek(category, name, onReady) {
  const k = category + "/" + name; let r = ready.get(k);
  if (!r) { r = { def: undefined, cbs: [] }; ready.set(k, r); spriteFor(category, name).then((d) => { r.def = d || null; r.cbs.splice(0).forEach((f) => f(r.def)); }); }
  if (r.def === undefined && onReady && !r.cbs.includes(onReady)) r.cbs.push(onReady);
  return r.def || null;
}
// Dispose defs with no live billboards for 30 s (offscreen hordes etc.) so phones keep only what is in view.
function sweep() {
  const now = performance.now();
  for (const [k, rec] of S.defs) {
    if (!rec.def || rec.refs > 0 || now - rec.last < 30000 || rec.def.entry.keep) continue;
    const sheets = [rec.def.sheet, ...Object.values(rec.def.views || {}), ...Object.values(rec.def.dirs || {})];
    for (const sh of sheets) for (const m of Object.values(sh.maps)) if (m && m.e) { m.e.refs--; if (m.e.refs <= 0) { m.e.t.dispose(); S.tex.delete(m.url); } }
    rec.def.disposed = true; S.defs.delete(k); S.disposed++;
    for (const [rk, r] of ready) if (r.def === rec.def) ready.delete(rk);
  }
}
setInterval(sweep, 10000);
export function _sweepNow(ageMs = 0) { for (const rec of S.defs.values()) rec.last = Math.min(rec.last, performance.now() - 30000 - ageMs); sweep(); }

let PLANE = null, FLAT = null, SHADOW = null;
const V = new THREE.Vector3();
const DIR8 = ["S", "SE", "E", "NE", "N", "NW", "W", "SW"];
const wrap = (a) => ((a + Math.PI * 3) % (Math.PI * 2)) - Math.PI;
// Instantiate a billboard from a loaded def. Interface (shared with GLB creatures in worldfx.js):
// { node, sprite:true, play(name, once), update(dt, camPos), hurt(), release(), face (world radians, travel/facing dir) }
// opts: { height, i (seed), flat (ground decal), mirror (force mirror), shared (static: one material for all) }
const sharedMats = new Map();
export function makeBillboard(def, opts = {}) {
  if (!PLANE) { PLANE = new THREE.PlaneGeometry(1, 1).rotateX(Math.PI / 2); FLAT = new THREE.PlaneGeometry(1, 1); }
  const add = !!def.additive, rec = def.rec; if (rec) { rec.refs++; rec.last = performance.now(); }
  const touch = (sh) => { for (const m of Object.values(sh.maps)) if (m && m.e && !m.counted) { m.counted = true; m.e.refs++; } };
  const tex = (sh) => { touch(sh); const own = (m, srgb) => { if (!m) return null; const c = m.e.t.clone(), R = uvRect(sh); c.repeat.set(R[2] / sh.meta.cols, R[3] / sh.meta.rows); if (sh.rect) c.offset.set(R[0], R[1] + R[3] * (1 - 1 / sh.meta.rows)); c.needsUpdate = true; return c; }; return { map: own(sh.maps.albedo), normalMap: add ? null : own(sh.maps.normal), emissiveMap: add ? null : own(sh.maps.emissive) }; };
  const mkMat = (T) => add
    ? new THREE.MeshBasicMaterial({ map: T.map, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: true })
    : new THREE.MeshLambertMaterial({ map: T.map, alphaTest: 0.4, side: THREE.DoubleSide, normalMap: T.normalMap || null, emissiveMap: T.emissiveMap || null, emissive: T.emissiveMap ? 0xffffff : 0x120202 });
  let T, mat;
  if (opts.shared && sharedMats.has(def.key)) ({ T, mat } = sharedMats.get(def.key));
  else { T = tex(def.sheet); mat = mkMat(T); if (!add && T.normalMap) mat.normalScale = new THREE.Vector2(1.2, 1.2); if (opts.shared) sharedMats.set(def.key, { T, mat }); }
  const meta0 = def.meta, [cw, ch] = meta0.cell, h = opts.height || def.height, w = h * cw / ch, piv = meta0.pivot_px || [cw / 2, ch];
  const mesh = new THREE.Mesh(opts.flat ? FLAT : PLANE, mat);
  if (opts.flat) { mesh.scale.set(opts.width || h, h, 1); mesh.position.z = 0.03; mesh.renderOrder = 1; mat.depthWrite = false; mat.polygonOffset = true; mat.polygonOffsetFactor = -2; }
  else { mesh.scale.set(w, 1, h); mesh.position.set((0.5 - piv[0] / cw) * w, 0, h / 2 - (ch - piv[1]) / ch * h); }
  mesh.renderOrder = add ? 3 : mesh.renderOrder;
  const tilt = new THREE.Group(); tilt.add(mesh);
  const node = new THREE.Group(); node.add(tilt); node.userData.billboard = true;
  let shadow = null; // soft contact shadow under the feet (shared geometry + material), so sprites sit on the ground
  if (!opts.flat && !add && opts.shadow !== false) {
    if (!SHADOW) { const c = document.createElement("canvas"); c.width = c.height = 64; const g = c.getContext("2d"), gr = g.createRadialGradient(32, 32, 1, 32, 32, 31); gr.addColorStop(0, "rgba(0,0,0,0.7)"); gr.addColorStop(0.55, "rgba(0,0,0,0.35)"); gr.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
      SHADOW = { geo: new THREE.PlaneGeometry(1, 1), mat: new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, fog: true, polygonOffset: true, polygonOffsetFactor: -4 }) }; }
    shadow = new THREE.Mesh(SHADOW.geo, SHADOW.mat); const sw = Math.min(w, h * 0.7) * (opts.shadowScale || 0.95); shadow.scale.set(sw, sw * 0.42, 1); shadow.position.z = 0.025; shadow.renderOrder = 1; node.add(shadow);
  }
  const seed = (opts.i || 0) * 1.7, pup = Object.assign({ bob: def.dirs || opts.flat || opts.shared ? 0 : 0.03, lean: 0.12 }, opts.puppet || {});
  let cur = def.sheet, curKey = def.dirs ? "S" : "front", mirrored = false;
  const sheetT = new Map([[curKey, { T, mat }]]);
  const clipOf = (n) => (cur.meta.clips || {})[n] || null;
  const swap = (k, sh) => { // switch atlas (view / direction); materials per sheet are built once and kept
    if (k === curKey) return; let s = sheetT.get(k);
    if (!s) { const T2 = tex(sh), m2 = mkMat(T2); if (!add && T2.normalMap) m2.normalScale = new THREE.Vector2(1.2, 1.2); s = { T: T2, mat: m2 }; sheetT.set(k, s); }
    curKey = k; cur = sh; T = s.T; mesh.material = s.mat; cr.mat = s.mat; cr.clip = clipOf(cr.curAnim) || clipOf("idle") || cr.clip;
  };
  const cr = { node, shadow, sprite: true, mixer: null, mat, mesh, tilt, def, injured: false, curAnim: "idle", clip: null, t: seed, once: false, done: false, face: 0, view: curKey, released: false,
    has: (n) => !!clipOf(n),
    play(name, once) {
      if (name === "idle" && cr.injured && clipOf("injured")) name = "injured";
      const first = Object.keys(cur.meta.clips || {})[0];
      cr.curAnim = name; cr.clip = clipOf(name) || clipOf("idle") || (first && cur.meta.clips[first]); cr.t = 0; cr.done = false;
      cr.once = once != null ? !!once : !!(cr.clip && cr.clip.loop === false);
      return !!clipOf(name) || name === "idle";
    },
    index() { const c = cr.clip || { start: 0, count: 1, fps: 1 }; let k = Math.floor(cr.t * (c.fps || 8)); if (cr.once || c.loop === false) { if (k >= c.count) { k = c.count - 1; cr.done = true; } } else k %= c.count; return c.start + k; },
    update(dt, camPos) {
      cr.t += dt;
      if (camPos && !opts.flat) {
        node.updateWorldMatrix(true, false); node.getWorldPosition(V); if (S.world && S.world.matrixWorld) S.world.worldToLocal(V); /* camPos is in world-group metres */ const a = Math.atan2(camPos.y - V.y, camPos.x - V.x), rel = wrap(cr.face - a);
        let mir = !!opts.mirror;
        if (def.dirs) { // 8 directions from 5 drawn + mirrors: rel 0 = facing the camera (S), +pi/2 = screen right (E)
          const d8 = DIR8[((Math.round(rel / (Math.PI / 4)) % 8) + 8) % 8], src = def.mirror[d8] || d8, sh = def.dirs[src] || def.dirs.S;
          mir = !!def.mirror[d8]; swap(src, sh); cr.dir = d8;
        } else if (Object.keys(def.views).length > 1) { // front / 34 / back; 34 mirrored when facing screen-left
          const ad = Math.abs(rel), v = ad <= 1.05 ? "front" : ad >= 2.1 ? "back" : "34", k = def.views[v] ? v : "front";
          swap(k, def.views[k] || def.sheet); if (k === "34") mir = rel < 0; cr.view = k;
          cr.dir = k === "front" ? (ad < 0.4 ? "S" : rel > 0 ? "SE" : "SW") : k === "back" ? (ad > 2.75 ? "N" : rel > 0 ? "NE" : "NW") : rel > 0 ? "E" : "W";
        } else if (opts.faceMirror) mir = rel < 0;
        if (mir !== mirrored) { mirrored = mir; mesh.scale.x = -mesh.scale.x; mesh.position.x = -mesh.position.x; }
        node.rotation.z = a + Math.PI / 2 - (node.parent ? node.parent.rotation.z : 0);
      }
      if (opts.shared && cur.meta.clips && Object.values(cur.meta.clips).every((c) => c.count <= 1) && cr._static) return;
      const mm = cur.meta, idx = cr.index(), cols = mm.cols, rows = mm.rows, c = idx % cols, r = Math.floor(idx / cols);
      const R = uvRect(cur); for (const k of ["map", "normalMap", "emissiveMap"]) if (T[k]) T[k].offset.set(R[0] + c / cols * R[2], R[1] + (1 - (r + 1) / rows) * R[3]);
      cr._static = true;
      if (!pup.bob && !pup.lean) return;
      const n = cr.curAnim, has = !!clipOf(n); let sz = 1 + Math.sin(cr.t * 4.8 + seed) * pup.bob, lean = 0;
      if (!has && n === "attack") lean = -Math.sin(Math.min(1, cr.t / 0.6) * Math.PI) * pup.lean * 3;
      if (!has && n === "hit") lean = Math.sin(Math.min(1, cr.t / 0.4) * Math.PI) * pup.lean * 2;
      if (!has && n === "death") lean = Math.min(1, cr.t / 0.8) * 1.45;
      if (n === "death") sz = 1;
      tilt.scale.set(1 / Math.sqrt(sz), 1, sz); tilt.rotation.x = lean;
    },
    hurt() { // under 50% HP: the injured clip if the atlas has one, else a blood tint
      if (cr.injured) return false; cr.injured = true;
      if (clipOf("injured")) { if (cr.curAnim === "idle") cr.play("injured"); } else if (mesh.material.color) mesh.material.color.setRGB(1, 0.62, 0.58);
      return true;
    },
    release() { // drop GPU clones; the def is disposed by the sweep once nothing uses it
      if (cr.released) return; cr.released = true; if (node.parent) node.parent.remove(node);
      if (!opts.shared) for (const s of sheetT.values()) { for (const t of Object.values(s.T)) if (t) t.dispose(); s.mat.dispose(); }
      if (rec) { rec.refs--; rec.last = performance.now(); }
    }
  };
  cr.play(opts.clip || "idle");
  return cr;
}
