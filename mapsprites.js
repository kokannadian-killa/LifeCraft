// LifeCraft map sprites (imported by realm3d.js): ArtBot 2.5D art for the player avatar (8 directions while walking),
// NPCs (Moss with perched raven, Brann the blacksmith; the warden art became the player avatar), rural props (grain elevator, ruined barn, grain bins, pumpjack, broken fence, shelterbelt,
// hay bales) and gravel road decals. Everything is optional: until a sprite loads (or if it is missing) the
// procedural / instanced 3D stays. Render only.
import * as THREE from "./vendor/three.module.min.js";
import { peek, makeBillboard, manifest } from "./sprites25d.js";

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
export function avatar(R, s, dt, me) {
  const def = peek("player", "avatar", () => { M.avatarFail = false; });
  if (!def || s.avatar3d === false) { if (M.avatar) M.avatar.node.visible = false; return false; }
  if (!M.avatar || M.avatar.def !== def) { if (M.avatar) M.avatar.release(); M.avatar = makeBillboard(def, { height: 1.8 }); R.world.add(M.avatar.node); }
  const a = M.avatar; a.node.visible = true;
  if (!a.node.parent) R.world.add(a.node);
  const walking = !!s.walking, run = walking && (s.speed || 0) > 2.6, want = walking ? (run && a.has("run") ? "run" : "walk") : "idle";
  if (s.moveHeading != null) a.face = headingToWorld(s.moveHeading);
  // debug / screenshots: __lcMapSprites.force = { view: "front"|"back"|"side", clip: "walk" } poses the avatar
  const fo = M.force; let want2 = want;
  if (fo) { const cp0 = camP(R); if (fo.view && cp0) { const toCam = Math.atan2(cp0.y - me[1], cp0.x - me[0]); a.face = toCam + (fo.view === "back" ? Math.PI : fo.view === "side" ? Math.PI / 2 : 0); } if (fo.clip && a.has(fo.clip)) want2 = fo.clip; }
  if (a.curAnim !== want2) a.play(want2);
  a.node.position.set(me[0], me[1], 0); a.update(dt, camP(R));
  // Player fill / rim: the back view faces away from the torch and read as a dark cut-out. A short-range warm fill
  // sits 1.6 m camera-side at chest height (stronger on the back view); the back sheet also gets a faint emissive lift.
  if (!M.fill) { M.fill = new THREE.PointLight(0xffd9b8, 1.4, 5.5, 1.6); M.fill.name = "player-fill"; }
  if (M.fill.parent !== R.world) R.world.add(M.fill);
  const cp = camP(R), back = a.view === "back"; let fx = 0, fy = -1;
  if (cp) { const dx = cp.x - me[0], dy = cp.y - me[1], L = Math.hypot(dx, dy) || 1; fx = dx / L; fy = dy / L; }
  M.fill.position.set(me[0] + fx * 1.6, me[1] + fy * 1.6, 1.5); M.fill.intensity = back ? 5 : 3;
  // the warden turnaround is painted near-black (mean albedo ~40/255): lift the albedo, most on the back sheet
  if (a.mat && a.mat.color) { const k = back ? 1.7 : a.view === "34" ? 1.35 : 1.25; if (a.mat.color.r !== k) a.mat.color.setScalar(k); }
  if (walking) { M.stepT = (M.stepT || 0) + dt; if (M.stepT > (run ? 0.32 : 0.48)) { M.stepT = 0; try { const S = window.LifeCraftSound; if (S && S.events && S.events.includes("footstep")) S.play("footstep"); } catch {} } } // footstep hook
  M.stats.avatar = { dir: a.dir, clip: a.curAnim };
  return true;
}

// ---------- NPCs ----------
const NPC_ART = [[/npc-moss/, "moss"], [/npc-brann|blacksmith/, "blacksmith"]];
function npcArt(key, src) { for (const [re, n] of NPC_ART) if (re.test(src || "")) return n; return null; } // villager_a/b retired: other wanderers keep their painted standees
export function npc(R, key, src, x, y, face, frameNo, dt) {
  const name = npcArt(key, src); if (!name) return false;
  const def = peek("npcs", name); if (!def) return false;
  let n = M.npcs.get(key);
  if (!n || n.b.def !== def) { if (n) n.b.release(); n = { b: makeBillboard(def, { height: 1.75, i: M.npcs.size }) }; R.world.add(n.b.node); M.npcs.set(key, n); }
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
  g.count = count; g.dispose = () => g.children.forEach((m) => m.material.dispose());
  R.group.add(g); M.decals = g;
}
export function updateProps(R, dt) {
  if (R.group !== M.builtFor || (M.pending && !(M.retryAt > performance.now()))) { M.retryAt = performance.now() + 1500; if (R.built) buildProps(R, R.built.x, R.built.y); }
  const cp = camP(R); let k = 0;
  for (const p of M.props) { const d = R.me ? Math.hypot(p.x - R.me[0], p.y - R.me[1]) : 0; p.b.update(d < 80 && k++ < 12 ? dt : 0, cp); }
}
export function stats() { return M.stats; }
