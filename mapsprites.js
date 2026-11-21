// LifeCraft map sprites (imported by realm3d.js): ArtBot 2.5D art for the player avatar (8 directions while walking),
// NPCs (Moss with perched raven, Brann the blacksmith; the warden art became the player avatar), rural props (grain elevator, ruined barn, grain bins, pumpjack, broken fence, shelterbelt,
// hay bales) and gravel road decals. Everything is optional: until a sprite loads (or if it is missing) the
// procedural / instanced 3D stays. Render only.
import * as THREE from "./vendor/three.module.min.js";
import { peek, makeBillboard, manifest, warmSprite } from "./sprites25d.js";

const M = { avatar: null, npcs: new Map(), props: [], decals: null, builtFor: null, stats: {} };
window.__lcMapSprites = M;
manifest();
const CFG = { propR: 140, maxProps: 28, decalR: 80, maxDecals: 160, hay: 10, fence: 10, belt: 12 };
const camP = (R) => (R.camW ? { x: R.camW[0], y: R.camW[1] } : null);
// compass heading (deg, 0 = north, clockwise) -> world angle (x east, y south in toM metres)
export const headingToWorld = (deg) => Math.atan2(-Math.cos(deg * Math.PI / 180), Math.sin(deg * Math.PI / 180));

// ---------- avatar ----------
// s.walking (bool), s.moveHeading (deg), s.speed (m/s, optional). Returns true when the 3D avatar is drawn
// (app.js then hides the DOM hero art).
// Player class (read only from app.js's save, "lifecraft.v1.sanctum": className + gender). Polled every 1.5 s, plus the
// cross-tab "storage" event and an optional "lifecraft:classchange" event, so a class change swaps the avatar live.
// Art lookup per class: manifest player/<slug>_f (female), player/<slug>, then the shared Wanderer (player/avatar).
export const CLASS_SLUG = { Necromancer: "necromancer", Sorcerer: "sorcerer", Assassin: "assassin", Barbarian: "barbarian", "Holy Knight": "holy_knight" };
const CLASS_FILL = { necromancer: 0xb8ffd0, sorcerer: 0xb8d0ff, assassin: 0xffd9b8, barbarian: 0xffc8a0, holy_knight: 0xfff0c0 }; // fill-light tint, a hint of the class even on shared art
const SAVE_KEY = "lifecraft.v1.sanctum";
function readClass() {
  try { const L = window.lcPlayerLook && window.lcPlayerLook(); if (L) return { cls: L.cls || "", gender: L.gender || "male" }; } catch {} // app.js live state (same source as the DOM hero)
  try { const j = JSON.parse(localStorage.getItem(SAVE_KEY) || "null"); return { cls: (j && j.className) || "", gender: (j && j.gender) || "male" }; } catch { return { cls: "", gender: "male" }; }
}
M.cls = readClass(); M.clsAt = 0;
const reClass = (d) => { const n = d && d.className != null ? { cls: d.className || "", gender: d.gender || M.cls.gender } : readClass(); if (n.cls !== M.cls.cls || n.gender !== M.cls.gender) { M.cls = n; M.clsKey = null; } };
try { window.addEventListener("storage", (e) => { if (e.key === SAVE_KEY) reClass(); }); window.addEventListener("lifecraft:classchange", (e) => reClass(e.detail)); } catch {}
// candidate sprite names, best first; peek() caches a miss, so missing art costs one manifest lookup
function avatarDef() {
  const now = performance.now(); if (window.lcPlayerLook || now - M.clsAt > 1500) { M.clsAt = now; reClass(); }
  const slug = CLASS_SLUG[M.cls.cls] || (M.cls.cls ? String(M.cls.cls).toLowerCase().replace(/\W+/g, "_") : "");
  const names = slug ? (M.cls.gender === "female" ? [slug + "_f", slug] : [slug]) : [];
  // Never stand in the shared Wanderer while the player's own class art is still loading: that showed the wrong
  // character in third person (app.js keeps the DOM hero, drawn from the same class art, up until this one is ready).
  M.miss = M.miss || {}; M.missCb = M.missCb || {}; let pending = false;
  for (const n of names) { const d = peek("player", n, M.missCb[n] || (M.missCb[n] = (x) => { if (!x) M.miss[n] = 1; })); if (d) { M.stats.avatarArt = n; return d; } if (!M.miss[n]) pending = true; }
  if (pending) { M.stats.avatarArt = "loading"; return null; }
  M.stats.avatarArt = "avatar"; return peek("player", "avatar", () => { M.avatarFail = false; });
}
M.avatarDef = avatarDef; // worldfx's battle stage uses the same class art
// r16 load pass: start the player's class art as this module evaluates (~3 s on a cold phone), not on the first realm
// frame (~4.8 s): its pack then lands before terrain / NPC packs share the link, and the def resolves before the
// dataReady spawn work blocks the main thread (playable waited ~1.5-3 s behind that). Only for a known class: a new
// player in character creation must not pull the shared Wanderer.
try {
  if (M.cls && M.cls.cls) {
    const slug = CLASS_SLUG[M.cls.cls] || String(M.cls.cls).toLowerCase().replace(/\W+/g, "_"), names = M.cls.gender === "female" ? [slug + "_f", slug] : [slug];
    warmSprite("player", names[0]).then((ok) => { if (!ok && names[1]) warmSprite("player", names[1]); }); // pack bytes start right after packs.json
    avatarDef(); // the def chain (manifest -> frames.json -> sheets) reads from that buffer
  }
} catch {}
// One-shot clips on the map (render only; no game logic): victory on a claimed haunt or an opened chest / cache.
// __lcMapSprites.cheer("victory"|"attack"|"hurt") plays one by hand.
M.cheer = (clip) => { M.oneShot = clip || "victory"; };
try { for (const ev of ["lifecraft:hauntclaimed", "lifecraft:chestopened", "lifecraft:cacheopened"]) window.addEventListener(ev, () => M.cheer("victory")); } catch {}
export function avatarClass() { return { ...M.cls, art: M.stats.avatarArt || null }; }
export function avatar(R, s, dt, me) {
  const def = avatarDef();
  if (!def || s.avatar3d === false) { if (M.avatar) M.avatar.node.visible = false; return false; }
  if (!M.avatar || M.avatar.def !== def) { if (M.avatar) M.avatar.release(); M.avatar = makeBillboard(def, { shadowScale: 0.8 }); /* manifest height_m sizes it */ R.world.add(M.avatar.node); }
  const a = M.avatar; a.node.visible = true;
  if (!a.node.parent) R.world.add(a.node);
  // ground speed from the player's own world position (GPS fixes are eased by app.js), smoothed; s.speed wins when given
  if (M.lastMe && dt > 0) { const v = Math.hypot(me[0] - M.lastMe[0], me[1] - M.lastMe[1]) / dt; if (v < 15) M.vel = (M.vel || 0) + (v - (M.vel || 0)) * Math.min(1, dt * 3); }
  M.lastMe = [me[0], me[1]];
  const spd = s.speed != null ? s.speed : (M.vel || 0);
  const walking = !!s.walking, run = walking && spd > 2.6, want = walking ? (run && a.has("run") ? "run" : "walk") : "idle";
  if (s.moveHeading != null) a.face = headingToWorld(s.moveHeading);
  // debug / screenshots: __lcMapSprites.force = { view: "front"|"back"|"side", clip: "walk" } poses the avatar
  const fo = M.force; let want2 = want;
  if (fo) { const cp0 = camP(R); if (fo.view && cp0) { const toCam = Math.atan2(cp0.y - me[1], cp0.x - me[0]); a.face = toCam + (fo.view === "back" ? Math.PI : fo.view === "side" ? Math.PI / 2 : fo.view === "34" ? 0.85 : 0); } if (fo.clip && a.has(fo.clip)) want2 = fo.clip; }
  if (M.oneShot) { const c = M.oneShot; M.oneShot = null; if (a.has(c)) { a.play(c, true); M.shot = c; } }
  if (M.shot && (a.curAnim !== M.shot || a.done || walking)) M.shot = null; // walking off cancels the pose
  if (M.shot) want2 = M.shot;
  if (a.curAnim !== want2) a.play(want2);
  // stride sync: walk clip paced for 1.4 m/s, run for 3.2 m/s; clamped so a GPS jump never strobes the legs
  a.rate = want2 === "walk" ? Math.max(0.6, Math.min(1.6, (spd || 1.4) / 1.4)) : want2 === "run" ? Math.max(0.8, Math.min(1.5, spd / 3.2)) : 1;
  if (a.shadow) { const sh = walking ? 0.9 : 1; a.shadow.scale.x = Math.abs(a.shadow.scale.x) / (a.shadowK || 1) * sh; a.shadow.scale.y = Math.abs(a.shadow.scale.y) / (a.shadowK || 1) * sh; a.shadowK = sh; } // contact shadow tightens mid-stride
  a.node.position.set(me[0], me[1], 0); a.update(dt, camP(R));
  // Player fill / rim: the back view faces away from the torch and read as a dark cut-out. A short-range warm fill
  // sits 1.6 m camera-side at chest height (stronger on the back view); the back sheet also gets a faint emissive lift.
  if (!M.fill) { M.fill = new THREE.PointLight(0xffd9b8, 1.4, 5.5, 1.6); M.fill.name = "player-fill"; }
  if (M.fill.parent !== R.world) R.world.add(M.fill);
  const cp = camP(R), back = a.view === "back"; let fx = 0, fy = -1;
  if (cp) { const dx = cp.x - me[0], dy = cp.y - me[1], L = Math.hypot(dx, dy) || 1; fx = dx / L; fy = dy / L; }
  M.fill.position.set(me[0] + fx * 1.6, me[1] + fy * 1.6, 1.5); M.fill.intensity = back ? 5 : 3;
  { const tint = CLASS_FILL[CLASS_SLUG[M.cls.cls]] || 0xffd9b8; if (M.fillTint !== tint) { M.fillTint = tint; M.fill.color.setHex(tint); } }
  // the warden turnaround is painted near-black (mean albedo ~40/255): lift the albedo, most on the back sheet
  if (a.mat && a.mat.color) { const k = M.stats.avatarArt !== "avatar" ? (back ? 1.25 : 1.0) : back ? 1.7 : a.view === "34" ? 1.35 : 1.25; /* class art (v38) is painted lighter: only a small back-view lift */ if (a.mat.color.r !== k) a.mat.color.setScalar(k); }
  if (walking) { M.stepT = (M.stepT || 0) + dt; if (M.stepT > (run ? 0.32 : 0.48)) { M.stepT = 0; try { const S = window.LifeCraftSound; if (S && S.events && S.events.includes("footstep")) S.play("footstep"); } catch {} } } // footstep hook
  M.stats.avatar = { dir: a.dir, clip: a.curAnim, cls: M.cls.cls, art: M.stats.avatarArt, rate: +(a.rate || 1).toFixed(2), speed: +spd.toFixed(2) };
  return true;
}

// ---------- NPCs ----------
const NPC_ART = [[/npc-moss/, "moss"], [/npc-brann|blacksmith/, "blacksmith"]];
function npcArt(key, src) { for (const [re, n] of NPC_ART) if (re.test(src || "")) return n; return null; } // villager_a/b retired: other wanderers keep their painted standees
export function npc(R, key, src, x, y, face, frameNo, dt) {
  const name = npcArt(key, src); if (!name) return false;
  const def = peek("npcs", name); if (!def) return false;
  let n = M.npcs.get(key);
  if (!n || n.b.def !== def) { if (n) n.b.release(); n = { b: makeBillboard(def, { i: M.npcs.size }) }; R.world.add(n.b.node); M.npcs.set(key, n); }
  if (M.pin && M.pin[name] && R.me) { x = R.me[0] + M.pin[name][0]; y = R.me[1] + M.pin[name][1]; face = -Math.PI / 2; } // debug / screenshots: pin a named NPC next to the player, facing the camera
  if (face != null) n.b.face = face; else if (n.x != null && Math.hypot(x - n.x, y - n.y) > 0.01) n.b.face = Math.atan2(y - n.y, x - n.x);
  n.x = x; n.y = y; n.seen = frameNo; n.b.node.position.set(x, y, 0); n.b.update(dt, camP(R));
  return true;
}
export function sweepNpcs(frameNo) { for (const [k, n] of M.npcs) if (n.seen !== frameNo) { n.b.release(); M.npcs.delete(k); } M.stats.npcs = M.npcs.size; }

// ---------- rural props + gravel decals (rebuilt with the world) ----------
// R.ruralSpots { elev, pump, bin } entries [x, y, rot, scale]; R.ruralSprites { hay, fence, belt, barns, gravelLines }.
function hideInstance(R, name, i) { for (const m of (R.group && R.group.children) || []) if (m.isInstancedMesh && m.name === name && i < m.count) { const mt = new THREE.Matrix4(); m.getMatrixAt(i, mt); mt.scale(new THREE.Vector3(0, 0, 0)); m.setMatrixAt(i, mt); m.instanceMatrix.needsUpdate = true; } }
export function buildProps(R, cx, cy) {
  for (const p of M.props) p.b.release(); M.props = [];
  if (M.decals) { M.decals.parent && M.decals.parent.remove(M.decals); M.decals.dispose(); M.decals = null; }
  M.builtFor = R.group; M.pending = false;
  const sp = R.ruralSpots || {}, rs = R.ruralSprites || {}, near = (t, r) => (t[0] - cx) ** 2 + (t[1] - cy) ** 2 < r * r;
  const want = [["grain_elevator", sp.elev, "rural-elevator", 10.8], ["pumpjack", sp.pump, "rural-pumpjack", 4], ["grain_bins", sp.bin, "rural-bins", 4]];
  const retry = () => { M.pending = true; };
  for (const [name, list, inst, h] of want) {
    if (!list || !list.length) continue; const def = peek("props", name, retry); if (!def) continue;
    list.forEach((t, i) => { if (M.props.length >= CFG.maxProps || !near(t, CFG.propR)) return; hideInstance(R, inst, i); add(R, def, t[0], t[1], h * (t[3] || 1), { clip: name === "pumpjack" ? "pump" : null, i }); });
  }
  const extra = [["ruined_barn", rs.barns, 5.6, 99], ["hay_bale", rs.hay, 1.3, CFG.hay], ["broken_fence", rs.fence, 1.6, CFG.fence], ["shelterbelt_tree", rs.belt, 5, CFG.belt]];
  for (const [name, list, h, cap] of extra) {
    if (!list || !list.length) continue; const def = peek("props", name, retry); if (!def) continue;
    let n = 0; for (const t of list) { if (n >= cap || M.props.length >= CFG.maxProps + 20) break; if (!near(t, CFG.propR)) continue; add(R, def, t[0], t[1], h * (t[2] || 1), { i: n, shared: name !== "shelterbelt_tree" }); n++; }
  }
  decals(R, rs.gravelLines || [], cx, cy, retry);
  M.stats.props = M.props.length; M.stats.decals = M.decals ? M.decals.count : 0;
}
function add(R, def, x, y, h, o) {
  const b = makeBillboard(def, { height: h, i: o.i || 0, shared: !!o.shared, faceMirror: true, puppet: { bob: 0, lean: 0 } });
  b.face = ((x * 7.3 + y * 3.1) % 6.28); if (o.clip) b.play(o.clip);
  b.node.position.set(x, y, 0); R.group.add(b.node); M.props.push({ b, x, y });
}
// gravel road decals: one InstancedMesh per decal kind (straight / puddle / end), laid along the road every 4 m.
function decals(R, lines, cx, cy, retry) {
  const st = peek("props", "gravel_road_straight", retry), pu = peek("props", "gravel_road_puddle"), en = peek("props", "gravel_road_end");
  if (!st || !lines.length) return;
  const items = { st: [], pu: [], en: [] };
  for (const pts of lines) for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1], L = Math.hypot(b[0] - a[0], b[1] - a[1]), r = Math.atan2(b[1] - a[1], b[0] - a[0]);
    for (let d = 2; d < L; d += 4) { const x = a[0] + (b[0] - a[0]) * d / L, y = a[1] + (b[1] - a[1]) * d / L; if ((x - cx) ** 2 + (y - cy) ** 2 > CFG.decalR ** 2) continue; const hsh = Math.abs(Math.sin(x * 12.9 + y * 78.2)) * 1e4 % 1; (hsh < 0.08 && pu ? items.pu : items.st).push([x, y, r]); }
    if (en && i === pts.length - 2 && (b[0] - cx) ** 2 + (b[1] - cy) ** 2 < CFG.decalR ** 2) items.en.push([b[0], b[1], r]);
  }
  const g = new THREE.Group(), geo = new THREE.PlaneGeometry(1, 1), M4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler();
  let count = 0;
  for (const [k, def] of [["st", st], ["pu", pu], ["en", en]]) {
    const list = items[k].slice(0, CFG.maxDecals); if (!def || !list.length) continue;
    const mp = def.sheet.maps, mm = def.meta, fr = (m) => { if (!m) return null; const t = m.e.t.clone(); t.repeat.set(1 / mm.cols, 1 / mm.rows); t.offset.set(0, 1 - 1 / mm.rows); t.needsUpdate = true; return t; }; // frame 0, cols/rows from frames.json
    const mat = new THREE.MeshLambertMaterial({ map: fr(mp.albedo), normalMap: fr(mp.normal), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 });
    const im = new THREE.InstancedMesh(geo, mat, list.length); im.name = "gravel-decals-" + k; im.renderOrder = 1;
    list.forEach((t, i) => { e.set(0, 0, t[2] + Math.PI / 2); q.setFromEuler(e); M4.compose(new THREE.Vector3(t[0], t[1], 0.06), q, new THREE.Vector3(5.5, 4.2, 1)); im.setMatrixAt(i, M4); });
    g.add(im); count += list.length;
  }
  g.count = count; g.dispose = () => { geo.dispose(); g.children.forEach((m) => { m.material.dispose(); m.dispose(); }); }; // geometry + instance buffers too (props retry every 1.5 s while art loads: each rebuild leaked one)
  R.group.add(g); M.decals = g;
}
export function updateProps(R, dt) {
  if (R.group !== M.builtFor || (M.pending && !(M.retryAt > performance.now()))) { M.retryAt = performance.now() + 1500; if (R.built) buildProps(R, R.built.x, R.built.y); }
  const cp = camP(R); let k = 0;
  for (const p of M.props) { const d = R.me ? Math.hypot(p.x - R.me[0], p.y - R.me[1]) : 0; p.b.update(d < 80 && k++ < 12 ? dt : 0, cp); }
}
// realm3d suspend (3D view left): release the map props / decals so their atlases can be freed; rebuilt on return
export function clearProps() { for (const p of M.props) p.b.release(); M.props = []; if (M.decals) { M.decals.parent && M.decals.parent.remove(M.decals); M.decals.dispose(); M.decals = null; } M.builtFor = null; for (const n of M.npcs.values()) n.b.release(); M.npcs.clear(); }
export function stats() { return M.stats; }
// r10 load pass: start the player's sprite chain (frames.json -> 4 views -> 12 atlases, prio 0) as soon as this module
// evaluates, not from the first frame(): that call came after the first build + shader compile long task (~2 s on a
// throttled phone), and the textured avatar gates "playable".
try { manifest().then(() => { try { avatarDef(); } catch {} }); } catch {}
