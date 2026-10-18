// LifeCraft SpriteBillboard: generic 2.5D sprite for the 3D map (enemies, ravens, chests/mimic, caches, haunts, avatar,
// NPCs, rural props, FX). Lit (Lambert), normal-mapped, camera-facing about the world up axis, animation clips.
// Reads ArtBot's atlas format (artbot branch, art/billboard_demo/enemy2d.js):
//   frames.json { cell:[w,h], cols, rows, atlas:[W,H], pivot_px:[x,y] (feet = bottom centre),
//                 clips:{ name:{start,count,fps,loop} }, maps:{albedo,normal,emissive}, additive?, views?:{front,back,34} }
//   frame idx = start+i; col = idx % cols, row = floor(idx / cols), left->right, top->bottom. Normals: tangent-space, OpenGL +Y.
//   info.json (optional) { height_m }.
// Paths: assets/art2d/sprites/<category>/<name>/ (final), with assets/art2d/hordes2d/<horde>/<creature>/ honoured too.
// assets/art2d/sprites/manifest.json (optional): { "<category>/<name>": { "dir": "...", "height_m": 1.8 } } or [{category,name,dir,height_m}].
// Until art lands, a procedural placeholder (assets/art3d/sprites/_demo, same schema) or the caller's 3D fallback is used.
import * as THREE from "./vendor/three.module.min.js";

const ROOT = "assets/art2d/";
const PHONE = typeof innerWidth === "number" && (innerWidth < 600 || (typeof matchMedia === "function" && matchMedia("(pointer: coarse)").matches));
const S = { defs: new Map(), manifest: undefined, man: null, demo: false };
export const sprites = S;
const texL = new THREE.TextureLoader();
function loadTex(url, srgb, meta) {
  if (!url) return null;
  const t = texL.load(url); if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.repeat.set(1 / meta.cols, 1 / meta.rows); t.anisotropy = 4; return t;
}
// Load one billboard definition from a directory (cached). Resolves to null if frames.json is missing.
export function loadBillboard(dir, opts = {}) {
  if (!dir.endsWith("/")) dir += "/";
  if (S.defs.has(dir)) return S.defs.get(dir);
  const p = fetch(dir + "frames.json").then((r) => (r.ok ? r.json() : null)).catch(() => null).then(async (meta) => {
    if (!meta || !meta.cell) return null;
    let info = null; try { const r = await fetch(dir + "info.json"); if (r.ok) info = await r.json(); } catch {}
    const views = {};
    // ArtBot frames.json v1 (assets/sprites/): views {front|34|back: {dir, cell}}, each view dir holds its own
    // frames.json + atlases, and <view>/phone/ the same at <=128 px cells (used on phones). (Lily, merge glue)
    const sub = async (vd) => {
      for (const d of (PHONE ? [vd + "phone/", vd] : [vd])) {
        try { const r = await fetch(d + "frames.json"); if (r.ok) { const m = await r.json(); if (m && m.cell) return { meta: m, maps: mapsOf(d, m) }; } } catch {}
      }
      return null;
    };
    for (const [k, v] of Object.entries(meta.views && typeof meta.views === "object" ? meta.views : {})) {
      if (v && v.dir) { const sv = await sub(dir + String(v.dir).replace(/\/?$/, "/")); if (sv) views[k] = sv; }
      else if (v && v.cell) views[k] = { meta: v, maps: mapsOf(dir, v) };
    }
    const front = views.front && meta.views && meta.views.front && meta.views.front.dir ? views.front : null;
    const top = front ? front.meta : meta;
    return { dir, meta: top, maps: front ? front.maps : mapsOf(dir, meta), views, phone: PHONE && !!front, height: opts.height_m || (info && info.height_m) || meta.height_m || 1.8 };
  });
  S.defs.set(dir, p);
  return p;
}
function mapsOf(dir, meta) {
  const m = meta.maps || {}, u = (f) => (f ? (/^(data:|blob:|\/|https?:)/.test(f) ? f : dir + f) : null);
  return { albedo: loadTex(u(m.albedo), true, meta), normal: loadTex(u(m.normal), false, meta), emissive: loadTex(u(m.emissive), true, meta) };
}
export async function manifest() {
  if (S.manifest !== undefined) return S.manifest;
  try { const r = await fetch(ROOT + "sprites/manifest.json"); S.manifest = r.ok ? await r.json() : null; } catch { S.manifest = null; }
  const M = {};
  if (Array.isArray(S.manifest)) for (const e of S.manifest) M[e.category + "/" + e.name] = e; else Object.assign(M, S.manifest || {});
  S.man = M; return S.manifest;
}
// Resolve a sprite by category/name: manifest entry, then the conventional folder. Returns a def promise or null.
export function spriteFor(category, name) {
  const key = category + "/" + name, e = S.man && S.man[key];
  if (S.demo) return loadBillboard("assets/art3d/sprites/_demo/", { height_m: 1.9 });
  if (e) return loadBillboard(e.dir ? (e.dir.startsWith("assets/") ? e.dir : ROOT + e.dir) : ROOT + "sprites/" + key, e);
  return loadBillboard(ROOT + "sprites/" + key);
}
export function hordeCreature(horde, creature) {
  if (S.demo) return loadBillboard("assets/art3d/sprites/_demo/", { height_m: 1.9 });
  return spriteFor("creatures", horde + "_" + creature).then((d) => d || loadBillboard(ROOT + "hordes2d/" + horde + "/" + creature + "/"));
}
export function setDemo(on) { S.demo = !!on; }

let PLANE = null;
const V = new THREE.Vector3(), QW = new THREE.Quaternion(), QY = new THREE.Quaternion(), ZUP = new THREE.Vector3(0, 0, 1);
// Instantiate a billboard from a loaded def. Interface (shared with GLB creatures in worldfx.js):
// { node, sprite:true, play(name, once), update(dt, camPos), hurt(), curAnim, mat, mesh }
export function makeBillboard(def, opts = {}) {
  if (!PLANE) PLANE = new THREE.PlaneGeometry(1, 1).rotateX(Math.PI / 2); // upright in the Z-up world, facing -Y
  const meta = def.meta, add = !!meta.additive;
  const own = (t) => { if (!t) return null; const c = t.clone(); c.needsUpdate = true; return c; };
  const T = { map: own(def.maps.albedo), normalMap: own(def.maps.normal), emissiveMap: own(def.maps.emissive) };
  const mat = add
    ? new THREE.MeshBasicMaterial({ map: T.map, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })
    : new THREE.MeshLambertMaterial({ map: T.map, alphaTest: 0.4, side: THREE.DoubleSide, normalMap: T.normalMap || null, emissiveMap: T.emissiveMap || null, emissive: T.emissiveMap ? 0xffffff : 0x120202 });
  if (!add && T.normalMap) mat.normalScale = new THREE.Vector2(1.2, 1.2);
  const [cw, ch] = meta.cell, h = opts.height || def.height, w = h * cw / ch, piv = meta.pivot_px || [cw / 2, ch];
  const mesh = new THREE.Mesh(PLANE, mat); mesh.scale.set(w, 1, h);
  mesh.position.set((0.5 - piv[0] / cw) * w, 0, h / 2 - (ch - piv[1]) / ch * h);
  mesh.renderOrder = add ? 3 : 0;
  const tilt = new THREE.Group(); tilt.add(mesh);
  const node = new THREE.Group(); node.add(tilt); node.userData.billboard = true;
  const seed = (opts.i || 0) * 1.7, pup = Object.assign({ bob: 0.03, lean: 0.12 }, opts.puppet || {});
  const clipOf = (n) => (meta.clips || {})[n] || null;
  const cr = { node, sprite: true, mixer: null, mat, mesh, tilt, def, injured: false, curAnim: "idle", clip: clipOf("idle"), t: seed, once: false, done: false, face: 0, view: "front",
    play(name, once) {
      if (name === "idle" && cr.injured && clipOf("injured")) name = "injured";
      cr.curAnim = name; cr.clip = clipOf(name) || clipOf("idle"); cr.t = 0; cr.done = false;
      cr.once = once != null ? !!once : !(cr.clip && cr.clip.loop !== false);
      return cr.clip ? true : name === "idle";
    },
    index() { const c = cr.clip || { start: 0, count: 1, fps: 1 }; let k = Math.floor(cr.t * (c.fps || 8)); if (cr.once || c.loop === false) { if (k >= c.count) { k = c.count - 1; cr.done = true; } } else k %= c.count; return c.start + k; },
    update(dt, camPos) {
      cr.t += dt;
      // view: front / back / 34 from the camera angle vs the creature's facing (cr.face, radians, world)
      let mm = meta, maps = T;
      if (camPos) { node.updateWorldMatrix(true, false); node.getWorldPosition(V); const a = Math.atan2(camPos.y - V.y, camPos.x - V.x);
        if (def.views && Object.keys(def.views).length) { const d = Math.abs(((a - cr.face) + Math.PI * 3) % (Math.PI * 2) - Math.PI); const v = d < 0.8 ? "front" : d > 2.3 ? "back" : "34"; if (v !== cr.view && (def.views[v] || v === "front")) { cr.view = v; const src = v === "front" ? def.maps : def.views[v].maps; mat.map = own(src.albedo); if (mat.normalMap !== undefined && src.normal) mat.normalMap = own(src.normal); mat.needsUpdate = true; T.map = mat.map; if (src.normal) T.normalMap = mat.normalMap; } if (cr.view !== "front") mm = def.views[cr.view].meta; }
        QY.setFromAxisAngle(ZUP, a + Math.PI / 2); if (node.parent) { node.parent.getWorldQuaternion(QW); node.quaternion.copy(QW.invert().multiply(QY)); } else node.quaternion.copy(QY); } // world yaw toward the camera (fresh world matrix; nested stage groups)
      const idx = cr.index(), cols = mm.cols, rows = mm.rows, c = idx % cols, r = Math.floor(idx / cols);
      for (const k of ["map", "normalMap", "emissiveMap"]) if (maps[k]) maps[k].offset.set(c / cols, 1 - (r + 1) / rows);
      // light procedural puppet layer on top (breathing bob; lean for attack / hit when the atlas has no such clip)
      const n = cr.curAnim, has = !!clipOf(n); let sz = 1 + Math.sin(cr.t * 4.8 + seed) * pup.bob, lean = 0;
      if (!has && n === "attack") lean = -Math.sin(Math.min(1, cr.t / 0.6) * Math.PI) * pup.lean * 3;
      if (!has && n === "hit") lean = Math.sin(Math.min(1, cr.t / 0.4) * Math.PI) * pup.lean * 2;
      if (!has && n === "death") lean = Math.min(1, cr.t / 0.8) * 1.45;
      if (n === "death") sz = 1;
      tilt.scale.set(1 / Math.sqrt(sz), 1, sz); tilt.rotation.x = lean;
    },
    hurt() { // under 50% HP: the injured clip if the atlas has one, else a blood tint
      if (cr.injured) return false; cr.injured = true;
      if (clipOf("injured")) { if (cr.curAnim === "idle") cr.play("injured"); } else if (mat.color) mat.color.setRGB(1, 0.62, 0.58);
      return true;
    }
  };
  cr.play("idle");
  return cr;
}
