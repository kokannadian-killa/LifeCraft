// LifeCraft SpriteBillboard: generic 2.5D sprite for the 3D map (hordes, ravens, chests/mimic, caches, haunts, FX,
// avatar, NPCs, rural props). Lit (Lambert), normal-mapped, camera-facing about the world up axis, animation clips.
// Reads ArtBot's atlas format (artbot branch, art/sprites/README.md). Runtime index: assets/sprites/manifest.json
//   { format, entries: { "<category>/<name>": { category, dir, frames: "frames.json"|"directions.json", clips, views,
//     additive, height_m } } }
//   frames.json { cell:[w,h], cols, rows, atlas:[W,H], pivot_px:[x,y] (feet = bottom centre),
//                 clips:{ name:{start,count,fps,loop} }, maps:{albedo,normal,emissive} (relative to that frames.json),
//                 views?:{ front|34|back: { dir:"views/<v>/", cell } } -> views/<v>/frames.json (+ views/<v>/phone/) }
//                 Optional landmark:true or fogScale (0..1) on the manifest entry or root frames.json:
//                 tall landmarks keep a readable silhouette in fog (applied in makeBillboard + buildings25d).
//   frame idx = start+i; col = idx % cols, row = floor(idx / cols). Normals: tangent-space, OpenGL +Y.
//   directions.json { directions:{S,SE,E,NE,N: "dirs/<d>/frames.json"}, mirror:{SW:"SE",W:"E",NW:"NE"} }
// Phones / low-end devices load the 128 px atlases in views/<v>/phone/ (sprites.phone; ?sprites=phone|hi overrides).
// Memory: textures are cached per URL and every billboard clones them (clones share one GPU upload, the offset is a
// per-material uniform); defs are ref-counted and disposed 30 s after their last billboard is released.
// Legacy paths (assets/art2d/...) and the procedural demo (assets/art3d/sprites/_demo) stay as fallbacks.
import * as THREE from "./vendor/three.module.min.js";

const ROOT = "assets/sprites/", LEGACY = "assets/art2d/";
const S = { defs: new Map(), tex: new Map(), manifest: undefined, man: null, legacy: null, demo: false, phone: true, loads: 0, disposed: 0, capped: 0, near: false };
// Texture budget (Chrome's GPU process was OOM-killed at 2 GB on desktop): the device class decides the ceiling.
//  - phones / low-memory: always the phone (50 %) atlases;
//  - desktop: phone atlases at normal zoom too; full-resolution atlases only close up (setDetail(true) from realm3d
//    when a character covers enough screen pixels). ?sprites=phone|hi (or localStorage lc.sprites) pins either.
//  - every decoded atlas is capped by device and DPR (S.cap px on its long side) before upload.
S.force = forced(); S.devPhone = detectPhone(); S.phone = S.force ? S.force === "phone" : true;
S.lowGPU = S.force ? S.force === "phone" : S.devPhone; // device class for full-screen textures (terrain, overlays, battle backdrops)
S.cap = (() => { const d = Math.min(window.devicePixelRatio || 1, 2); return S.devPhone ? 1024 : d >= 1.5 ? 2048 : 1536; })();
export const sprites = S;
window.__lcSprites = S;
function forced() { try { const q = new URLSearchParams(location.search).get("sprites") || localStorage.getItem("lc.sprites"); return q === "phone" || q === "hi" ? q : null; } catch { return null; } }
function detectPhone() {
  try {
    const mem = navigator.deviceMemory || 8, small = Math.min(screen.width, screen.height) <= 520;
    return mem <= 4 || small || (matchMedia && matchMedia("(pointer:coarse)").matches && (navigator.hardwareConcurrency || 8) <= 6);
  } catch { return false; }
}
export function setPhone(on) { S.phone = !!on; }
// Desktop detail switch (realm3d, from on-screen pixels per metre): true = close up, full-resolution atlases. New loads
// use the new resolution; peek() keeps returning the other resolution's def until the new one lands (no pop / blank),
// existing billboards keep theirs and the sweep frees the old atlases once nothing uses them. Returns true on change.
export function setDetail(near) {
  near = !!near; if (S.force || S.devPhone || near === S.near) return false;
  S.near = near; S.phone = !near; S.detailSwaps = (S.detailSwaps || 0) + 1; return true;
}
// downscale an atlas whose long side exceeds S.cap (UVs are normalised, so the frames.json cell math is unchanged).
// createImageBitmap resize, not a 2D canvas: canvas-backed textures blew up SwiftShader renderers. The bitmap is
// flipped at decode (WebGL ignores UNPACK_FLIP_Y for ImageBitmap), so flipY is turned off on the texture.
function capImage(t) {
  const im = t.image; if (!im || !im.width || typeof createImageBitmap !== "function") return null; const big = Math.max(im.width, im.height); if (big <= S.cap) return null;
  const k = S.cap / big, w = Math.max(1, Math.round(im.width * k)), h = Math.max(1, Math.round(im.height * k));
  return createImageBitmap(im, { resizeWidth: w, resizeHeight: h, resizeQuality: "high", imageOrientation: "flipY", premultiplyAlpha: "none" })
    .then((bm) => { t.image = bm; t.flipY = false; t.needsUpdate = true; S.capped++; }).catch(() => {});
}
// ---- load scheduler (r8 load profile, tools/perf/LOAD-PROFILE.md): every sprite JSON and atlas goes through one
// priority queue with a concurrency cap. Before, a cold phone start fired ~1,300 building / prop requests at once and
// the player's own atlases (requested last, one view at a time) landed after 32-44 s. Priorities: 0 the player,
// 1 npcs / chests / ravens / fx / hordes, 2 trees / haunts / terrain, 3 buildings / props (FIFO = near-first build order).
// Decoded atlases reach WebGL a few per frame (renderer.initTexture) instead of all in the first draw that uses them.
const LQ = { run: 0, max: S.devPhone ? 6 : 12, res: 8, q: [[], [], [], []], seq: 0, done: 0, peak: 0, waitMs: 0, up: [], upMax: S.devPhone ? 2 : 4, upT: 0, uploaded: 0 };
S.lq = LQ; S.renderer = null; // realm3d sets the renderer (upload budget); without one textures upload on first draw
const prioOf = (u) => /\/player\//.test(u) ? 0 : /\/(npcs|chests|ravens|fx|hordes|creatures)\//.test(u) ? 1 : /\/(trees|haunts|haunts_ab2)\/|terrain/.test(u) ? 2 : 3;
// r10: the player's own jobs (prio 0) get LQ.res slots above the cap. On a cold phone start the 6 slots were all held by
// npc / haunt / prop fetch+decodes with ~90 jobs waiting, so each hop of the avatar chain (frames.json, 4 views, 12 atlases)
// waited for a slot: the textured avatar (= playable) came ~2 s after its bytes could have landed.
function lqPump() {
  while (LQ.run < LQ.max || (LQ.q[0].length && LQ.run < LQ.max + LQ.res)) {
    const q = LQ.run < LQ.max ? LQ.q.find((x) => x.length) : LQ.q[0]; if (!q) break; const j = q.shift();
    LQ.run++; LQ.peak = Math.max(LQ.peak, LQ.run); LQ.waitMs += performance.now() - j.t;
    let fin = false; const end = () => { if (!fin) { fin = true; LQ.run--; LQ.done++; lqPump(); } };
    Promise.resolve().then(j.fn).then((v) => { end(); j.ok(v); }, () => { end(); j.ok(null); });
  }
}
// queue fn (returns a promise) under url's priority; resolves to its value, or null if it threw
export function schedule(url, fn, prio) {
  return new Promise((ok) => { const p = prio != null ? prio : prioOf(url || ""); LQ.q[Math.max(0, Math.min(3, p))].push({ s: LQ.seq++, t: performance.now(), fn, ok }); lqPump(); });
}
export function loadIdle() { return LQ.run === 0 && !LQ.q.some((x) => x.length) && !LQ.up.length; }
// spread GPU uploads: at most upMax textures per animation frame (a 120 ms timer stands in when no frame comes)
function lqUpload(t, done) {
  LQ.up.push([t, done]); if (LQ.upT) return;
  const step = () => { LQ.upT = 0; const n = Math.min(LQ.upMax, LQ.up.length);
    for (let i = 0; i < n; i++) { const [tt, cb] = LQ.up.shift(); try { if (S.renderer && S.renderer.initTexture && tt.image) { S.renderer.initTexture(tt); LQ.uploaded++; } } catch {} cb(); }
    if (LQ.up.length) arm(); };
  const arm = () => { let fired = false; const go = () => { if (!fired) { fired = true; clearTimeout(LQ.upTo); step(); } }; LQ.upT = requestAnimationFrame(go); LQ.upTo = setTimeout(go, 120); };
  arm();
}
// fetch + decode off the main thread (createImageBitmap from the blob, flipped at decode: WebGL ignores UNPACK_FLIP_Y
// for bitmaps); downscaled to S.cap in the same pass. Falls back to an <img> + decode() where bitmaps are missing.
const BMP = typeof createImageBitmap === "function" && typeof fetch === "function";
const BOPT = { premultiplyAlpha: "none", colorSpaceConversion: "none" };
async function loadBitmap(url) {
  const r = await fetch(url); if (!r.ok) return null; return bitmapOf(await r.blob());
}
async function bitmapOf(blob) {
  let bm = await createImageBitmap(blob, { ...BOPT, imageOrientation: "flipY" }); const big = Math.max(bm.width, bm.height);
  if (big > S.cap) { const k = S.cap / big; try { const sm = await createImageBitmap(bm, { ...BOPT, resizeWidth: Math.max(1, Math.round(bm.width * k)), resizeHeight: Math.max(1, Math.round(bm.height * k)), resizeQuality: "high" }); bm.close && bm.close(); bm = sm; S.capped++; } catch {} }
  return bm;
}
const loadImg = (url) => new Promise((res) => { const img = new Image(); img.decoding = "async"; img.onload = () => res(img); img.onerror = () => res(null); img.src = url; });
const decImg = (url) => loadImg(url).then((img) => (img && img.decode ? img.decode().then(() => img, () => img) : img));
// ---- v72 request packs (tools/packs/build_packs.py -> assets/sprites/packs.json + _packs/<category>/*.bin): per sprite
// definition and tier, the exact files loadBillboard asks for, the original bytes concatenated (nothing re-encoded).
// A member URL resolves to its pack (one fetch per pack, shared by every member); JSON parses from the slice and atlases
// decode from a Blob of the original webp bytes, so each texture is the same image as on the per-file path (same size,
// UVs, mips, filtering; frames.json is untouched). Not in the index, a failed pack, or a size mismatch -> the per-file
// URL as before. Off: ?packs=0 / localStorage lc.packs=0, or delete packs.json (rollback).
const PK = { on: packsOn(), ready: null, map: new Map(), fetched: 0, hits: 0, falls: 0, failed: 0 };
S.packs = PK;
function packsOn() { try { const q = new URLSearchParams(location.search).get("packs"); return (q != null ? q : localStorage.getItem("lc.packs")) !== "0"; } catch { return true; } }
const urlKey = (u) => { try { return new URL(u, document.baseURI).pathname; } catch { return String(u); } };
const PACKABLE = /\/assets\/sprites\/[^/]+\/./; // only files inside a category folder can be members (manifest.json never waits)
function packIndex() {
  if (PK.ready) return PK.ready;
  if (!PK.on || typeof fetch !== "function") return (PK.ready = Promise.resolve(null));
  return (PK.ready = fetch(ROOT + "packs.json").then((r) => (r.ok ? r.json() : null)).catch(() => null).then((j) => {
    if (!j || j.format !== "lc-packs-1" || !Array.isArray(j.packs)) return null;
    for (const p of j.packs) {
      const rec = { f: p.f, n: p.n, t: p.t, g: p.g || null, m: p.m.length, p: null, got: null, bad: false, tm: 0 }; let off = 0;
      for (const [rel, len] of p.m) { const k = urlKey(p.d + rel); let a = PK.map.get(k); if (!a) PK.map.set(k, (a = [])); a.push([rec, off, len]); off += len; }
      if (off !== p.n) rec.bad = true;
    }
    return j;
  }));
}
// the member's pack: one already fetched / in flight, else the current tier's (root frames.json sits in both tiers' packs)
// v73: g = a call-site group (DIRECT packs in build_packs.py): its own pack first; call-site packs never serve loadBillboard
function packOf(k, g) {
  const a = PK.map.get(k); if (!a) return null; const ok = a.filter((x) => !x[0].bad && (g ? true : !x[0].g)); if (!ok.length) return null;
  return (g && ok.find((x) => x[0].g === g)) || ok.find((x) => x[0].p) || ok.find((x) => x[0].t === (S.phone ? "phone" : "hi")) || ok[0];
}
function packBuf(rec) { // one fetch per pack, under the pack URL's priority; the buffer is dropped once every member was read (or after 30 s)
  if (!rec.p) {
    rec.got = new Set();
    rec.p = schedule(rec.f, async () => { const r = await fetch(rec.f); if (!r.ok) throw new Error(r.status); const b = await r.arrayBuffer(); if (b.byteLength !== rec.n) throw new Error("size"); return b; })
      .then((b) => { if (!b) { rec.bad = true; rec.p = null; PK.failed++; return null; } PK.fetched++; rec.tm = setTimeout(() => { rec.p = null; }, 30000); return b; });
  }
  return rec.p;
}
async function packGet(u, g) { // Uint8Array of the member's original bytes, or null (not packed / pack failed: caller fetches the file)
  if (!PK.on) return null; const k = urlKey(u); if (!PACKABLE.test(k)) return null;
  await packIndex(); const h = packOf(k, g); if (!h) return null;
  const [rec, off, len] = h, b = await packBuf(rec); if (!b) { PK.falls++; return null; }
  PK.hits++; rec.got.add(off); if (rec.got.size >= rec.m && rec.p) { clearTimeout(rec.tm); rec.p = null; }
  return new Uint8Array(b, off, len);
}
const MIME = { webp: "image/webp", png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg" };
export const _packs = { packGet, packIndex, urlKey }; // tests
// r16 load pass: start a sprite's pack fetch (player priority slots apply) as soon as packs.json is in, without waiting for
// the manifests and frames.json hop; loadBillboard then reads the members from the same in-flight buffer. Uses the
// default <category>/<name>/ folder; resolves true when a pack was found (false: not packed, nothing fetched).
export function warmSprite(category, name) {
  if (!PK.on || typeof fetch !== "function") return Promise.resolve(false);
  return packIndex().then(() => { const h = packOf(urlKey(ROOT + category + "/" + name + "/frames.json")); if (!h) return false; packBuf(h[0]); return true; }).catch(() => false);
}
// v73: for modules that load sprite-folder files themselves (juice3d loot_pop / raven_circle, worldfx loot_beam): the same
// result as fetch(u).json() / THREE.TextureLoader.load(u), from the call site's pack g when there is one, else the file.
export function packText(u, g) {
  return packGet(u, g).catch(() => null).then((b) => (b ? new TextDecoder().decode(b) : fetch(u).then((r) => (r.ok ? r.text() : null))));
}
export function packTexture(u, g, onLoad, onError) {
  const t = new THREE.Texture(), done = (img) => { if (!img) { if (onError) onError(); return; } t.image = img; t.needsUpdate = true; if (onLoad) onLoad(t); };
  packGet(u, g).catch(() => null).then((b) => {
    if (!b) return loadImg(u).then(done); // per-file, as THREE.TextureLoader (an <img>, flipY on)
    const ou = URL.createObjectURL(new Blob([b], { type: MIME[(/\.(\w+)$/.exec(u) || [])[1]] || "" }));
    loadImg(ou).then((img) => (img ? done(img) : (URL.revokeObjectURL(ou), loadImg(u).then(done)))); // blob: URL kept for the page's life (these load once)
  });
  return t;
}
function baseTex(url, srgb) {
  let e = S.tex.get(url);
  if (!e) {
    let ok; e = { t: new THREE.Texture(), refs: 0, ready: new Promise((r) => (ok = r)) };
    if (srgb) e.t.colorSpace = THREE.SRGBColorSpace; e.t.anisotropy = 4; S.tex.set(url, e);
    const ent = e;
    // the slot covers fetch + decode, so a decoded image never waits behind the network queue
    // ImageBitmap decode (off-thread, but non-purgeable memory) only for what draws as soon as it lands: the player's front
    // sheets and the town atlases (houses / trees / props bind every view). Only the player's sheets are pre-uploaded
    // (paced, 2-4 per frame) so the first textured avatar frame has no upload hitch; everything else uploads on first draw.
    // NPC / horde / chest / fx / haunt sheets and back / 3/4 / side views stay <img> (purgeable decode cache).
    const town = /\/(buildings|trees|props)\//.test(url), pre = /\/player\//.test(url) && !/\/views\/(?!front\/)/.test(url);
    const job = BMP && (pre || town) ? () => loadBitmap(url).catch(() => loadImg(url)) : () => decImg(url);
    // v72 packs: decode the member's original bytes (bitmap / <img> split unchanged; <img> keeps a blob: URL, revoked on
    // dispose); a failed pack or decode falls back to the per-file job
    const fromPack = (bytes) => { const blob = new Blob([bytes], { type: MIME[(/\.(\w+)$/.exec(url) || [])[1]] || "" });
      if (BMP && (pre || town)) return bitmapOf(blob).catch(() => null).then((im) => im || job());
      const ou = URL.createObjectURL(blob); return decImg(ou).then((im) => { if (im) { ent.obj = ou; return im; } URL.revokeObjectURL(ou); return job(); }); };
    packGet(url).catch(() => null).then((bytes) => schedule(url, bytes ? () => fromPack(bytes) : job)).then(async (img) => {
      if (!img) { ent.failed = true; ok(false); return; }
      ent.t.image = img; if (typeof ImageBitmap !== "undefined" && img instanceof ImageBitmap) ent.t.flipY = false;
      ent.t.needsUpdate = true; S.loads++;
      if (!(typeof ImageBitmap !== "undefined" && img instanceof ImageBitmap)) { const p = capImage(ent.t); if (p) await p; }
      if (pre) lqUpload(ent.t, () => ok(true)); else ok(true);
    });
  }
  return e;
}
const absU = (dir, f) => (f ? (/^(data:|blob:|\/|https?:)/.test(f) || f.startsWith("assets/") ? f : dir + f) : null);
const fetchJSON = (u) => schedule(u, async () => { try { const r = await fetch(u); return r.ok ? await r.json() : null; } catch { return null; } });
function getJSON(u) { // v72: from its pack when packed (no request of its own), else the file
  return packGet(u).then((bytes) => { if (!bytes) return fetchJSON(u); try { return JSON.parse(new TextDecoder().decode(bytes)); } catch { return null; } }, () => fetchJSON(u));
}
async function settle(sheets) { // resolve once atlases decode (clones made before an image exists never upload)
  await Promise.all(sheets.flatMap((sh) => Object.values(sh.maps).filter(Boolean).map((m) => m.e.ready)));
  for (const sh of sheets) for (const k of Object.keys(sh.maps)) if (sh.maps[k] && sh.maps[k].e.failed) sh.maps[k] = null;
  return sheets.every((sh) => sh.maps.albedo);
}
function sheet(dir, meta) { // one atlas: meta + base textures (shared, never mutated)
  const m = meta.maps || {};
  const T = (f, srgb) => { if (f) f = f.replace(/(views\/[^/]+\/)\1+/g, "$1"); // Artbot2 roots repeat the view dir ("views/front/views/front/...")
    const u = absU(dir, f); if (!u) return null; const e = baseTex(u, srgb); return { url: u, e }; };
  return { dir, meta, maps: { albedo: T(m.albedo, true), normal: T(m.normal, false), emissive: T(m.emissive, true) } };
}
// Phone (50 %) atlases are declared by the manifest entry ("phone" / "phone_kb") or the root frames.json ("phone").
// ArtBot's template2d characters (player/*, npcs/*) always ship views/<v>/phone/ but some entries don't declare it yet.
const PHONE_CATS = new Set(["player", "npcs"]);
// r10 load pass: the 34 nn-perf single-sheet defs now declare "phone" in the manifest (artbot f74da07e, r13), so the
// hard-coded NN_PHONE list is gone: declared only, no 404 probing.
function hasPhone(e, meta, dir) { return !!((e && (e.phone || e.phone_kb || PHONE_CATS.has(e.category))) || (meta && meta.phone)); }
// Load one billboard definition from a directory (cached). Resolves to null if the frames file is missing.
export function loadBillboard(dir, opts = {}) {
  if (!dir.endsWith("/")) dir += "/";
  const key = dir + (S.phone ? "#phone" : "");
  if (S.defs.has(key)) { const d = S.defs.get(key); d.last = performance.now(); return d.p; }
  const rec = { p: null, def: null, refs: 0, last: performance.now() };
  rec.p = (async () => {
    if ((opts.frames || "").endsWith("directions.json")) return loadDirectional(dir, opts, rec);
    const meta = await getJSON(dir + (opts.frames || "frames.json")); if (!meta || !meta.cell) return null;
    const infoP = meta.height_m != null ? null : getJSON(dir + "info.json"); // 0 is a real value (screen overlays), not "missing"
    const ph = S.phone && hasPhone(opts, meta, dir); // QA-MAPBOT-r7: request phone/ only where it is declared (no 404 probing)
    const views = {}, lazy = {};
    // r8: the views' frames.json load in parallel (they were fetched one after another: 3 round trips per character).
    // Lily perf: billboard-only defs (hordes, NPCs, haunts) load just the front view up front; 34 / side / back load the
    // first time a billboard turns to them (def.want) and show the front until then. The player avatar and everything
    // buildings25d batches (buildings, props, trees bind all 4 views into one material at build time) stay eager.
    const eager = opts.eagerViews != null ? !!opts.eagerViews : !LAZY_VIEW_CATS.has(opts.category);
    const ents = Object.entries(meta.views && typeof meta.views === "object" ? meta.views : {}).filter(([, v]) => v);
    const hasFront = ents.some(([k, v]) => k === "front" && v.dir && !v.mirror_of);
    const vs = await Promise.all(ents.map(async ([k, v]) => {
      if (v.cell && v.maps) return [k, sheet(dir, v)]; // inline view (legacy)
      if (!v.dir || v.mirror_of) return null;
      if (!eager && hasFront && k !== "front") { lazy[k] = dir + v.dir; return null; }
      const sh = await viewSheet(dir + v.dir, ph); return sh ? [k, sh] : null;
    }));
    for (const kv of vs) if (kv) views[kv[0]] = kv[1]; // manifest order (front, 34, back), not arrival order
    const info = infoP ? await infoP : null;
    // single-view roots (trees, some props): no views block, maps point into views/<v>/; phones / desktop-normal-zoom
    // take that view's phone/ (50 %) atlas instead of the full sheet (8 dead trees x 3 maps were 1920x320 on phones)
    let rootSheet = null;
    if (!views.front && ph) { const m = /^(views\/[^/]+\/)/.exec((meta.maps && meta.maps.albedo) || ""), pd = dir + (m ? m[1] : "") + "phone/", pm = await getJSON(pd + "frames.json"); if (pm && pm.cell) rootSheet = sheet(pd, pm); }
    const main = views.front || rootSheet || sheet(dir, meta);
    if (!(await settle([main, ...Object.values(views)]))) return null;
    const h0 = opts.height_m || (info && info.height_m) || meta.height_m || 1.8;
    const figH = opts.figure_height_m || (info && info.figure_height_m) || meta.figure_height_m || h0;
    const def = { dir, key, rec, root: meta, meta: main.meta, sheet: main, views, additive: opts.additive != null ? !!opts.additive : !!meta.additive,
      height: h0, figureHeight: figH, hasHeight: !!(opts.height_m || (info && info.height_m) || meta.height_m), entry: opts };
    if (Object.keys(lazy).length) { def.lazy = lazy; def.want = (k) => wantView(def, k, ph); }
    rec.def = def; return def;
  })();
  S.defs.set(key, rec);
  return rec.p;
}
const LAZY_VIEW_CATS = new Set(["hordes", "npcs", "haunts", "haunts_ab2", "creatures", "lords", "stalkers"]);
async function viewSheet(vd, phone) { // one view's sheet: its phone/ (50 %) atlas in phone mode, else the full one
  let vm = phone ? await getJSON(vd + "phone/frames.json") : null; const base = vm ? vd + "phone/" : vd;
  if (!vm) vm = await getJSON(vd + "frames.json");
  return vm && vm.cell ? sheet(base, vm) : null;
}
function wantView(def, k, phone) { // on-demand view load (see loadBillboard); a def swept meanwhile frees what landed
  const vd = def.lazy && def.lazy[k]; if (!vd) return; delete def.lazy[k]; S.lazyViews = (S.lazyViews || 0) + 1;
  viewSheet(vd, phone).then(async (sh) => {
    if (!sh || !(await settle([sh]))) return;
    if (def.disposed) { for (const m of Object.values(sh.maps)) if (m && m.e && m.e.refs <= 0 && S.tex.get(m.url) === m.e) { m.e.t.dispose(); if (m.e.obj) URL.revokeObjectURL(m.e.obj); S.tex.delete(m.url); } return; }
    def.views[k] = sh;
  });
}
async function loadDirectional(dir, opts, rec) {
  const dj = await getJSON(dir + "directions.json"); if (!dj || !dj.directions) return null;
  const dirs = {};
  const ph = S.phone && hasPhone(opts, dj);
  await Promise.all(Object.entries(dj.directions).map(async ([d, f]) => { const sub = dir + f.replace(/frames\.json$/, ""); const pm = ph ? await getJSON(sub + "phone/frames.json") : null; const m = pm || await getJSON(sub + "frames.json"); if (m && m.cell) dirs[d] = sheet(pm ? sub + "phone/" : sub, m); }));
  const main = dirs.S || Object.values(dirs)[0]; if (!main || !(await settle(Object.values(dirs)))) return null;
  const h0 = opts.height_m || 1.8, figH = opts.figure_height_m || h0;
  const def = { dir, key: rec && dir, rec, meta: main.meta, sheet: main, views: {}, dirs, mirror: dj.mirror || { SW: "SE", W: "E", NW: "NE" }, additive: false, height: h0, figureHeight: figH, hasHeight: !!opts.height_m, entry: opts };
  if (rec) rec.def = def; return def;
}
export const manifestJSON = () => S.manifest;
export function manifest() { packIndex(); return S.manP || (S.manP = loadManifest()); } // v72: packs.json loads alongside the manifest
async function loadManifest() {
  const ljP = getJSON(LEGACY + "sprites/manifest.json"); // r16: both manifests in parallel (the legacy one waited a round trip + a busy main thread, ~0.3-1 s on a cold phone)
  const j = await getJSON(ROOT + "manifest.json");
  const M = {};
  if (j && j.entries) for (const [k, e] of Object.entries(j.entries)) M[k] = e;
  S.manifest = j; S.man = M;
  const lj = await ljP; const L = {};
  if (Array.isArray(lj)) for (const e of lj) L[e.category + "/" + e.name] = e; else Object.assign(L, lj || {});
  S.legacy = L;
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
// exact: only the current resolution (else the other resolution's def stands in while the current one loads).
export function peek(category, name, onReady, exact) {
  const base = category + "/" + name, k = base + (S.phone ? "#p" : ""); let r = ready.get(k);
  if (!r) { r = { def: undefined, cbs: [] }; ready.set(k, r); spriteFor(category, name).then((d) => { r.def = d || null; r.cbs.splice(0).forEach((f) => f(r.def)); }); }
  if (r.def === undefined && onReady && !r.cbs.includes(onReady)) r.cbs.push(onReady);
  if (r.def === undefined && !exact) { const o = ready.get(base + (S.phone ? "" : "#p")); if (o && o.def && !o.def.disposed) return o.def; }
  return r.def || null;
}
// Dispose defs with no live billboards for 30 s (offscreen hordes etc.) so phones keep only what is in view.
function sweep(force) {
  const now = performance.now();
  for (const [k, rec] of S.defs) {
    if (!rec.def || rec.refs > 0 || (!force && now - rec.last < 30000) || rec.def.entry.keep) continue;
    const sheets = [rec.def.sheet, ...Object.values(rec.def.views || {}), ...Object.values(rec.def.dirs || {})];
    for (const sh of sheets) for (const m of Object.values(sh.maps)) if (m && m.e) { m.e.refs--; if (m.e.refs <= 0) { m.e.t.dispose(); const im = m.e.t.image; if (im && im.close) try { im.close(); } catch {} if (m.e.obj) URL.revokeObjectURL(m.e.obj); S.tex.delete(m.url); } }
    rec.def.disposed = true; S.defs.delete(k); S.disposed++;
    for (const [rk, r] of ready) if (r.def === rec.def) ready.delete(rk);
  }
}
setInterval(sweep, 10000);
// Free a removed subtree's own geometries / materials (procedural fallbacks, per-event meshes). Skips billboard
// subtrees (release() owns those), anything in `shared` (values, one level of nesting) and userData.keep / .shared.
export function freeTree(root, shared) {
  if (!root) return; const keep = new Set();
  for (const v of Object.values(shared || {})) { if (v && typeof v === "object") { keep.add(v); if (!v.isBufferGeometry && !v.isMaterial && !v.isTexture) for (const w of Object.values(v)) keep.add(w); } }
  const own = (x) => x && !keep.has(x) && !(x.userData && (x.userData.keep || x.userData.shared));
  const walk = (o) => { if (o.userData && o.userData.billboard) return;
    if (o.geometry && own(o.geometry)) o.geometry.dispose(); if (o.isInstancedMesh) o.dispose();
    for (const m of [].concat(o.material || [])) if (own(m)) m.dispose();
    for (const c of o.children) walk(c); };
  walk(root);
}
// realm3d calls this on a location jump and when the 3D view is left: drop every def nothing shows right now
export function sweepUnused() { const n = S.disposed; sweep(true); return S.disposed - n; }
export function _sweepNow(ageMs = 0) { for (const rec of S.defs.values()) rec.last = Math.min(rec.last, performance.now() - 30000 - ageMs); sweep(); }

let PLANE = null, FLAT = null, SHADOW = null;
// ---- batched contact shadows: billboards hold an Object3D proxy; scene.onBeforeRender (after matrixWorld update,
// before projection) copies every visible, attached proxy into one InstancedMesh at the scene root.
const SHADOWS = new Set(); let SHIM = null;
function shown(o, scene) { for (let p = o; p; p = p.parent) { if (!p.visible) return false; if (p === scene) return true; } return false; }
export function flushShadows(scene) {
  if (!SHADOW) return;
  if (!SHIM || SHIM.userData.cap < SHADOWS.size) {
    const cap = Math.max(64, Math.ceil(SHADOWS.size * 1.5)); if (SHIM) { SHIM.parent && SHIM.parent.remove(SHIM); SHIM.dispose(); }
    SHIM = new THREE.InstancedMesh(SHADOW.geo, SHADOW.mat, cap); SHIM.userData.cap = cap; SHIM.name = "shadows25d"; SHIM.frustumCulled = false; SHIM.renderOrder = 1; SHIM.count = 0;
  }
  if (SHIM.parent !== scene) scene.add(SHIM);
  let n = 0; for (const o of SHADOWS) if (shown(o, scene)) SHIM.setMatrixAt(n++, o.matrixWorld);
  SHIM.count = n; SHIM.visible = n > 0; SHIM.instanceMatrix.needsUpdate = true;
}
export function shadowCount() { return SHIM ? SHIM.count : 0; }
const V = new THREE.Vector3();
const DIR8 = ["S", "SE", "E", "NE", "N", "NW", "W", "SW"];
const wrap = (a) => ((a + Math.PI * 3) % (Math.PI * 2)) - Math.PI;
// Instantiate a billboard from a loaded def. Interface (shared with GLB creatures in worldfx.js):
// { node, sprite:true, play(name, once), update(dt, camPos), hurt(), release(), face (world radians, travel/facing dir) }
// opts: { height, i (seed), flat (ground decal), mirror (force mirror), shared (static: one material for all),
//   colorLift (albedo multiplier), matHook(mat, T) (called once per material built, every view sheet) }
const sharedMats = new Map();
export const mirrorFor = (faces, rel) => (faces === "left" ? rel > 0 : faces === "right" ? rel < 0 : faces === "front" ? false : rel < 0);
// Visible feet-to-head (v48): labels, hit areas and HP-bar anchors use this; the billboard itself draws at height_m (cell).
export const figureHeightOf = (def) => (def && (def.figureHeight || def.height)) || 1.75;
if (typeof window !== 'undefined' && window.__lcSprites) window.__lcSprites.figureHeightOf = figureHeightOf;
// view bands in |rel| (0 = facing the camera), for opts.viewHyst
const VB = { front: [[0, 1.05]], "34": [[1.05, 2.1]], back: [[2.1, Math.PI]] }, VB_SIDE = { front: [[0, 0.5]], "34": [[0.5, 1.2], [1.95, 2.6]], side: [[1.2, 1.95]], back: [[2.6, Math.PI]] };
const BANDS = new WeakMap(); // opts.viewBands -> { view: [[lo, hi], ...] } for the hysteresis test
function bandsOf(L) { let o = BANDS.get(L); if (!o) { o = {}; let lo = 0; for (const [v, hi] of L) { (o[v] = o[v] || []).push([lo, Math.min(hi, Math.PI)]); lo = hi; } BANDS.set(L, o); } return o; }

// Landmark fog (v74): tall sprites (grain elevators, towers, chapels) stay readable at distance on phones
// without popping out of the atmosphere. Default on; ?landmarkFog=0 or localStorage lc.landmarkFog=0 turns it
// off; a number 0..1 overrides the default scale (LANDMARK_FOG_SCALE) for flagged sprites. An explicit
// fogScale on the def always wins when the feature is on.
export const LANDMARK_FOG_SCALE = 0.42;
function landmarkFogOpt() {
  try {
    const q = new URLSearchParams(location.search).get("landmarkFog");
    const v = (q != null && q !== "") ? q : (typeof localStorage !== "undefined" ? localStorage.getItem("lc.landmarkFog") : null);
    if (v == null || v === "") return true;
    if (v === "0" || v === "off" || v === "false") return false;
    if (v === "1" || v === "on" || v === "true") return true;
    const n = parseFloat(v); return Number.isFinite(n) && n >= 0 && n < 1 ? n : true;
  } catch { return true; }
}
export function fogScaleOf(def) {
  const opt = landmarkFogOpt(); if (opt === false) return 1;
  const r = (def && def.root) || {}, e = (def && def.entry) || {}, m = (def && def.meta) || {};
  const raw = [r.fogScale, e.fogScale, m.fogScale].find((x) => x != null && x !== "");
  if (raw != null) { const n = +raw; return Number.isFinite(n) ? Math.max(0, Math.min(1, n)) : 1; }
  if (r.landmark || e.landmark || m.landmark) return (typeof opt === "number") ? opt : LANDMARK_FOG_SCALE;
  return 1;
}
// Scale Three's linear/exp2 fogFactor on this material. Chains any existing onBeforeCompile (cut / views / grow).
export function applyFogScale(mat, scale) {
  if (!mat || !(scale < 1)) return mat;
  const prev = mat.onBeforeCompile, u = { uFogScale: { value: scale } };
  mat.userData.fogScale = scale;
  mat.onBeforeCompile = (sh, r) => {
    if (prev) prev.call(mat, sh, r);
    sh.uniforms.uFogScale = u.uFogScale;
    sh.fragmentShader = "uniform float uFogScale;\n" + sh.fragmentShader.replace("#include <fog_fragment>",
      "#ifdef USE_FOG\n#ifdef FOG_EXP2\n  float fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );\n#else\n  float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );\n#endif\n  fogFactor *= uFogScale;\n  gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, fogFactor );\n#endif");
  };
  const pk = mat.customProgramCacheKey ? mat.customProgramCacheKey.bind(mat) : () => "";
  mat.customProgramCacheKey = () => pk() + "|fogScale" + scale;
  mat.needsUpdate = true;
  return mat;
}
export function makeBillboard(def, opts = {}) {
  if (!PLANE) { PLANE = new THREE.PlaneGeometry(1, 1).rotateX(Math.PI / 2); FLAT = new THREE.PlaneGeometry(1, 1); PLANE.userData.keep = FLAT.userData.keep = true; } // shared by every billboard: realm3d's group teardown must not dispose them
  const add = !!def.additive, rec = def.rec; if (rec) { rec.refs++; rec.last = performance.now(); }
  const touch = (sh) => { for (const m of Object.values(sh.maps)) if (m && m.e && !m.counted) { m.counted = true; m.e.refs++; } };
  const tex = (sh) => { touch(sh); const own = (m, srgb) => { if (!m) return null; const c = m.e.t.clone(); c.repeat.set(1 / sh.meta.cols, 1 / sh.meta.rows); c.needsUpdate = true; return c; }; return { map: own(sh.maps.albedo), normalMap: add || opts.noNormal ? null : own(sh.maps.normal), emissiveMap: add ? null : own(sh.maps.emissive) }; };
  const mkMat = (T) => add
    ? new THREE.MeshBasicMaterial({ map: T.map, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: true })
    : new THREE.MeshLambertMaterial({ map: T.map, alphaTest: 0.4, side: THREE.DoubleSide, normalMap: T.normalMap || null, emissiveMap: T.emissiveMap || null, emissive: T.emissiveMap ? 0xffffff : 0x120202 });
  let T, mat;
  // per-material setup, for the first sheet AND every view / direction sheet built later by swap() (colorLift used to reach only
  // the first, so the ravens' side / 34 / back views drew 1/1.7 as bright as front and popped in brightness at view switches)
  const prep = (m, T0) => { if (!add && T0.normalMap) m.normalScale = new THREE.Vector2(1.2, 1.2); if (!add && opts.colorLift) m.color.setScalar(opts.colorLift); applyFogScale(m, fogScaleOf(def)); if (opts.matHook) opts.matHook(m, T0); return m; };
  if (opts.shared && sharedMats.has(def.key)) ({ T, mat } = sharedMats.get(def.key));
  else { T = tex(def.sheet); mat = prep(mkMat(T), T); if (opts.shared) sharedMats.set(def.key, { T, mat }); }
  // Height (Lily r7): the manifest / frames height_m (= the shared cell height) sizes every billboard; a spawn-time
  // opts.height is only a fallback for art without one, opts.heightScale a deliberate scale (e.g. a haunt dust gust).
  const meta0 = def.meta, [cw, ch] = meta0.cell, h = (def.hasHeight ? def.height : (opts.height || def.height)) * (opts.heightScale || 1), w = h * cw / ch, piv = meta0.pivot_px || [cw / 2, ch];
  const mesh = new THREE.Mesh(opts.flat ? FLAT : PLANE, mat);
  if (opts.flat) { mesh.scale.set(opts.width || h, h, 1); mesh.position.z = 0.03; mesh.renderOrder = 1; mat.depthWrite = false; mat.polygonOffset = true; mat.polygonOffsetFactor = -2; }
  // Each view is sized by its OWN cell aspect / pivot (and m_per_px when both sheets carry one), never the front's:
  // ArtBot packs 34 / side / back cells at different widths, and stretching them to the front aspect distorted 57
  // entities by >15 % (QA-v44 H2). Height stays h (cells are cropped to the figure, so heights already match).
  // r9 (raven v65): opts.clipFit sizes / pivots the cell per CLIP when the clip carries cell_m (+ pivot_px): perched clips are
  // framed tighter than flight clips, so drawing every cell at clip.cell_m keeps one world size across clips.
  let crRef = null;
  const fit = (sh) => { if (opts.flat) return; const cc = opts.clipFit && crRef && crRef.clip && crRef.clip.cell_m ? crRef.clip : null;
    const [vw, vh] = sh.meta.cell, vp = (cc && cc.pivot_px) || sh.meta.pivot_px || [vw / 2, vh], mv = sh.meta.m_per_px, m0 = meta0.m_per_px;
    const hv = cc ? cc.cell_m * (opts.heightScale || 1) : mv && m0 ? h * (vh * mv) / (ch * m0) : h, wv = hv * vw / vh, sg = mirrored ? -1 : 1;
    mesh.scale.set(wv * sg, 1, hv); mesh.position.set((0.5 - vp[0] / vw) * wv * sg, 0, hv / 2 - (vh - vp[1]) / vh * hv); };
  mesh.renderOrder = add ? 3 : mesh.renderOrder;
  const tilt = new THREE.Group(); tilt.add(mesh);
  const node = new THREE.Group(); node.add(tilt); node.userData.billboard = true;
  let shadow = null; // soft contact shadow under the feet (shared geometry + material), so sprites sit on the ground
  if (!opts.flat && !add && opts.shadow !== false) {
    if (!SHADOW) { const c = document.createElement("canvas"); c.width = c.height = 64; const g = c.getContext("2d"), gr = g.createRadialGradient(32, 32, 1, 32, 32, 31); gr.addColorStop(0, "rgba(0,0,0,0.7)"); gr.addColorStop(0.55, "rgba(0,0,0,0.35)"); gr.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
      SHADOW = { geo: new THREE.PlaneGeometry(1, 1), mat: new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, fog: true, polygonOffset: true, polygonOffsetFactor: -4 }) }; }
    shadow = new THREE.Object3D(); shadow.material = SHADOW.mat; SHADOWS.add(shadow); const sw = Math.min(w, h * 0.7) * (opts.shadowScale || 0.95); shadow.scale.set(sw, sw * 0.42, 1); shadow.position.z = 0.025; node.add(shadow); // a transform proxy: every contact shadow is one instance of a shared InstancedMesh (1 draw for all)
  }
  const seed = (opts.i || 0) * 1.7, pup = Object.assign({ bob: def.dirs || opts.flat || opts.shared ? 0 : 0.03, lean: 0.12 }, opts.puppet || {});
  let cur = def.sheet, curKey = def.dirs ? "S" : "front", mirrored = false;
  fit(cur);
  // Facing (QA-v44 H1, Lily's spec): frames.json "faces" per view (else the root): "left" art is mirrored when the
  // sprite turns screen-RIGHT (rel > 0), "right" art when it turns screen-left, "front" never; missing keeps the old rule.
  const rootFaces = (def.root && def.root.faces) || (def.entry && def.entry.faces) || null;
  const facesOf = (sh) => (sh && sh.meta && sh.meta.faces) || rootFaces;
  const sheetT = new Map([[curKey, { T, mat }]]);
  const clipOf = (n) => (cur.meta.clips || {})[n] || null;
  // r9 (ravens): opts.xfade (s) - a view / mirror / clip switch dissolves the outgoing frame out over xfade instead of
  // snapping: a ghost card (same plane, alpha-blended over the new pose in the transparent pass, frozen on the last drawn frame +
  // its scale / mirror) under tilt (a hashed dissolve read as sparkle in the probe).
  // One extra draw call per billboard only while a fade runs; the ghost textures are clones (shared GPU image, no upload).
  // r9b: the ghost is depth-offset BEHIND the new pose (the opaque new frame hides it wherever the two overlap, so the new head /
  // body stay crisp and only the outgoing silhouette's spill fades) and starts at XF0 (a full-opacity first frame was a clean double).
  let gh = null; const XF0 = 0.75;
  const snap = () => { if (!opts.xfade || opts.flat || add || !cr || cr.gk < 1) return;
    if (!gh) { const gm = prep(new THREE.MeshLambertMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, emissive: 0xffffff, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 2 }), T); gh = { m: new THREE.Mesh(PLANE, gm), t: 0 }; gh.m.renderOrder = mesh.renderOrder; }
    const gm = gh.m.material; for (const k of ["map", "normalMap", "emissiveMap"]) { if (gm[k]) gm[k].dispose(); gm[k] = T[k] ? T[k].clone() : null; }
    gm.emissive.setHex(T.emissiveMap ? 0xffffff : 0x120202); gm.needsUpdate = true;
    gh.m.scale.copy(mesh.scale); gh.m.position.copy(mesh.position); gh.t = opts.xfade; gm.opacity = XF0; if (!gh.m.parent) tilt.add(gh.m); };
  const fade = (dt) => { if (!gh || !gh.m.parent) return; gh.t -= dt; if (gh.t <= 0) { tilt.remove(gh.m); return; } const k = gh.t / opts.xfade; gh.m.material.opacity = XF0 * k * k; }; // fast-out: a half-faded double exposure (side vs 3-4 head) reads worse than a short one
  const swap = (k, sh) => { // switch atlas (view / direction); materials per sheet are built once and kept
    if (k === curKey) return; snap(); let s = sheetT.get(k);
    if (!s) { const T2 = tex(sh), m2 = prep(mkMat(T2), T2); s = { T: T2, mat: m2 }; sheetT.set(k, s); }
    curKey = k; cur = sh; T = s.T; mesh.material = s.mat; cr.mat = s.mat; cr.clip = clipOf(cr.curAnim) || clipOf("idle") || cr.clip; fit(sh);
  };
  const cr = { node, shadow, sprite: true, mixer: null, mat, mesh, tilt, def, figureHeight: def.figureHeight || def.height, injured: false, curAnim: "idle", clip: null, t: seed, once: false, done: false, face: 0, view: curKey, released: false,
    has: (n) => !!clipOf(n), isMirrored: () => mirrored,
    play(name, once) {
      if (name === "idle" && cr.injured && clipOf("injured")) name = "injured";
      if (opts.xfade && name !== cr.curAnim && cr.clip) snap();
      const first = Object.keys(cur.meta.clips || {})[0];
      cr.curAnim = name; cr.clip = clipOf(name) || clipOf("idle") || (first && cur.meta.clips[first]); cr.t = 0; cr.done = false;
      cr.once = once != null ? !!once : !!(cr.clip && cr.clip.loop === false);
      if (opts.clipFit) fit(cur);
      return !!clipOf(name) || name === "idle";
    },
    index() { const c = cr.clip || { start: 0, count: 1, fps: 1 }; let k = Math.floor(cr.t * (c.fps || 8)); if (cr.once || c.loop === false) { if (k >= c.count) { k = c.count - 1; cr.done = true; } } else k %= c.count; return c.start + k; },
    update(dt, camPos) {
      cr.t += dt * (cr.rate || 1); if (gh) fade(dt);
      if (cr.gk < 1) { // r8: streamed-in sprites pop up from the ground (ease-out-back, ~0.32 s) instead of appearing
        cr.gk = Math.min(1, cr.gk + Math.min(dt, 0.1) / 0.32); const c = cr.gk - 1; cr.gs = cr.gk >= 1 ? 1 : Math.max(0.05, 1 + 2.4 * c * c * c + 1.4 * c * c);
        if (!pup.bob && !pup.lean) tilt.scale.setScalar(cr.gs);
      }
      if (camPos && !opts.flat) {
        node.updateWorldMatrix(true, false); node.getWorldPosition(V); if (S.world && S.world.matrixWorld) S.world.worldToLocal(V); /* camPos is in world-group metres */ const a = Math.atan2(camPos.y - V.y, camPos.x - V.x), rel = wrap(cr.face - a);
        let mir = !!opts.mirror;
        if (def.dirs) { // 8 directions from 5 drawn + mirrors: rel 0 = facing the camera (S), +pi/2 = screen right (E)
          const d8 = DIR8[((Math.round(rel / (Math.PI / 4)) % 8) + 8) % 8], src = def.mirror[d8] || d8, sh = def.dirs[src] || def.dirs.S;
          mir = !!def.mirror[d8]; swap(src, sh); cr.dir = d8;
        } else if (Object.keys(def.views).length > 1 || def.want) { // front / 34 / back; 34 mirrored when facing screen-left
          const ad = Math.abs(rel), sd = !!(def.views.side || (def.lazy && def.lazy.side)); // with a side view (v38 class avatars): front / 34 / side / 34 / back bands
          let v = sd ? (ad <= 0.5 ? "front" : ad < 1.2 ? "34" : ad <= 1.95 ? "side" : ad < 2.6 ? "34" : "back") : ad <= 1.05 ? "front" : ad >= 2.1 ? "back" : "34";
          // r9: opts.viewBands [[view, upper |rel|], ...] replaces the default bands (raven v65: no rear 3/4 art, 115-150 deg uses side)
          const VBo = opts.viewBands ? bandsOf(opts.viewBands) : null; if (VBo) v = opts.viewBands.find(([, hi]) => ad < hi)[0];
          // r8b (ravens): opts.viewHyst keeps the current view until |rel| leaves its band by that many radians, so a bird
          // weaving along a heading on a band edge never flickers between views; opts.below picks a "below" view when the
          // camera is under the sprite (camPos.z given) by more than ~12 deg.
          if (opts.viewHyst && cr.view && cr.view !== v && def.views[cr.view]) { const e = opts.viewHyst, B = VBo || (sd ? VB_SIDE : VB), bb = B[cr.view]; if (bb && bb.some(([lo, hi]) => ad >= lo - e && ad <= hi + e)) v = cr.view; }
          if ((def.views.below || (def.lazy && def.lazy.below)) && camPos.z != null && !cr.noBelow) { const [on, off] = opts.belowEl || [0.21, 0.14], dz = V.z - camPos.z, dh = Math.hypot(camPos.x - V.x, camPos.y - V.y), el = Math.atan2(dz, dh), was = cr.view === "below"; if (el > (was ? off : on)) v = "below"; }
          const k = def.views[v] ? v : "front";
          if (k !== v && def.want) def.want(v); // lazy view: load it now, show the front until it lands
          swap(k, def.views[k] || def.sheet); if (k === "34" || k === "side") mir = mirrorFor(facesOf(cur), rel); cr.view = k;
          cr.dir = k === "front" ? (ad < 0.4 ? "S" : rel > 0 ? "SE" : "SW") : k === "back" ? (ad > 2.75 ? "N" : rel > 0 ? "NE" : "NW") : rel > 0 ? "E" : "W";
        } else if (opts.faceMirror) { const e = opts.viewHyst || 0, ad = Math.abs(rel); mir = e && (ad < e || ad > Math.PI - e) ? mirrored : e ? mirrorFor(facesOf(cur), rel) : rel < 0; }
        if (mir !== mirrored) { if (gh == null || !gh.m.parent) snap(); mirrored = mir; fit(cur); }
        node.rotation.z = a + Math.PI / 2 - (node.parent ? node.parent.rotation.z : 0);
      }
      if (opts.shared && cur.meta.clips && Object.values(cur.meta.clips).every((c) => c.count <= 1) && cr._static) return;
      const mm = cur.meta, idx = cr.index(), cols = mm.cols, rows = mm.rows, c = idx % cols, r = Math.floor(idx / cols);
      for (const k of ["map", "normalMap", "emissiveMap"]) if (T[k]) T[k].offset.set(c / cols, 1 - (r + 1) / rows);
      cr._static = true;
      if (!pup.bob && !pup.lean) return;
      const n = cr.curAnim, has = !!clipOf(n); let sz = 1 + Math.sin(cr.t * 4.8 + seed) * pup.bob, lean = 0;
      if (!has && n === "attack") lean = -Math.sin(Math.min(1, cr.t / 0.6) * Math.PI) * pup.lean * 3;
      if (!has && n === "hit") lean = Math.sin(Math.min(1, cr.t / 0.4) * Math.PI) * pup.lean * 2;
      if (!has && n === "death") lean = Math.min(1, cr.t / 0.8) * 1.45;
      if (n === "death") sz = 1;
      tilt.scale.set(cr.gs / Math.sqrt(sz), cr.gs, cr.gs * sz); tilt.rotation.x = lean;
    },
    hurt() { // under 50% HP: the injured clip if the atlas has one, else a blood tint
      if (cr.injured) return false; cr.injured = true;
      if (clipOf("injured")) { if (cr.curAnim === "idle") cr.play("injured"); } else if (mesh.material.color) mesh.material.color.setRGB(1, 0.62, 0.58);
      return true;
    },
    release() { // drop GPU clones; the def is disposed by the sweep once nothing uses it
      if (cr.released) return; cr.released = true; if (node.parent) node.parent.remove(node); if (shadow) SHADOWS.delete(shadow);
      if (!opts.shared) for (const s of sheetT.values()) { for (const t of Object.values(s.T)) if (t) t.dispose(); s.mat.dispose(); }
      if (gh) { const gm = gh.m.material; for (const k of ["map", "normalMap", "emissiveMap"]) if (gm[k]) gm[k].dispose(); gm.dispose(); gh = null; }
      if (rec) { rec.refs--; rec.last = performance.now(); }
    }
  };
  crRef = cr; cr.gs = 1; cr.gk = opts.flat || add || opts.grow === false || S.noGrow ? 1 : 0;
  cr.play(opts.clip || "idle");
  return cr;
}
