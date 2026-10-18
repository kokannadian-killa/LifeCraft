// LifeCraft ambient 3D detail (imported by realm3d.js), render only:
//  - torch flicker (player torch point light), ember sparks rising, drifting ash + dead leaves, and an Alberta
//    first-snow touch Oct-Mar from the device date (flakes + a light dusting on ground / roofs / fields);
//  - low red-tinted ground fog (ArtBot fx/fog_wisp, additive) drifting around the player;
//  - puddles that catch the firelight under the nearest lantern posts; crows perched on lamp tops (ravens atlas).
// One Points draw for all particles; shared materials; rebuilt only with the world group.
import * as THREE from "./vendor/three.module.min.js";
import { peek, makeBillboard } from "./sprites25d.js";

const A = { pts: null, wisps: [], puddles: null, crows: [], builtFor: null, t: 0, season: null, dusted: false };
window.__lcAmbient = A;
export function season() {
  let m; try { const o = localStorage.getItem("lc.season"); if (o) return o; } catch {}
  m = new Date().getMonth(); return m >= 9 || m <= 2 ? "snow" : "fall"; // Oct-Mar: first snow; else ash + leaves
}
const N = 320, BOX = 46, H = 14;
function dot(rgb) { const c = document.createElement("canvas"); c.width = c.height = 32; const g = c.getContext("2d"); const gr = g.createRadialGradient(16, 16, 0, 16, 16, 15); gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = gr; g.fillRect(0, 0, 32, 32); const t = new THREE.CanvasTexture(c); return t; }
function initParticles(R) {
  const pos = new Float32Array(N * 3), col = new Float32Array(N * 3), kind = new Uint8Array(N), snow = A.season === "snow";
  for (let i = 0; i < N; i++) {
    const r = Math.random(); kind[i] = snow ? (r < 0.72 ? 0 : r < 0.9 ? 1 : 2) : (r < 0.45 ? 1 : r < 0.75 ? 3 : 2); // 0 snow, 1 ash, 2 ember, 3 leaf
    pos[i * 3] = (Math.random() - 0.5) * BOX; pos[i * 3 + 1] = (Math.random() - 0.5) * BOX; pos[i * 3 + 2] = Math.random() * H;
    const c = [[0.92, 0.95, 1], [0.45, 0.42, 0.4], [1, 0.45, 0.12], [0.42, 0.24, 0.1]][kind[i]]; col.set(c, i * 3);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.setAttribute("color", new THREE.BufferAttribute(col, 3));
  const m = new THREE.PointsMaterial({ size: 0.16, map: dot(), vertexColors: true, transparent: true, depthWrite: false, opacity: 0.85, fog: true });
  A.pts = new THREE.Points(g, m); A.pts.frustumCulled = false; A.kind = kind; A.org = [0, 0]; R.world.add(A.pts);
}
function dust(R) { // first-snow dusting: lift ground / fields / roofs toward a cold white (materials are shared, once)
  if (A.dusted || A.season !== "snow") return; A.dusted = true;
  const w = new THREE.Color(0xdfe6ef);
  for (const [k, a] of [["ground", 0.28], ["grass", 0.3], ["roof", 0.22], ["dirt", 0.16], ["hedge", 0.2]]) if (R.M[k]) R.M[k].color.lerp(w, a);
}
function rebuild(R) {
  A.builtFor = R.group;
  for (const c of A.crows) c.release(); A.crows = [];
  if (A.puddles) { A.puddles.parent && A.puddles.parent.remove(A.puddles); A.puddles = null; }
  const me = R.me || [0, 0], lamps = ((R.spots && R.spots.lamp) || []).map((l) => [l, Math.hypot(l[0] - me[0], l[1] - me[1])]).sort((a, b) => a[1] - b[1]).slice(0, 12);
  // puddles: dark wet disc + a firelight streak (additive, flickers with the lamps)
  if (lamps.length) {
    if (!A.pudMat) { A.pudMat = new THREE.MeshLambertMaterial({ color: 0x0c0a09, transparent: true, opacity: 0.75, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -6 }); A.glowMat = new THREE.MeshBasicMaterial({ map: dot(), color: 0xff8a3a, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0.55, fog: true }); A.disc = new THREE.CircleGeometry(1, 16); }
    const g = new THREE.Group(), n = Math.min(8, lamps.length), dm = new THREE.InstancedMesh(A.disc, A.pudMat, n), gm = new THREE.InstancedMesh(A.disc, A.glowMat, n), M4 = new THREE.Matrix4();
    lamps.slice(0, n).forEach(([l], i) => { const a = l[2] || 0, x = l[0] + Math.cos(a) * 1.6, y = l[1] + Math.sin(a) * 1.6, s = 0.9 + ((i * 0.37) % 0.6);
      M4.makeScale(s * 1.4, s, 1).setPosition(x, y, 0.07); dm.setMatrixAt(i, M4); M4.makeScale(s * 0.6, s * 0.35, 1).setPosition(x, y, 0.08); gm.setMatrixAt(i, M4); });
    dm.renderOrder = 1; gm.renderOrder = 2; g.add(dm, gm); R.group.add(g); A.puddles = g;
  }
  // crows on the nearest lamp tops (perch / peck); a few only
  const rd = peek("ravens", "raven", () => { A.builtFor = null; });
  if (rd) lamps.slice(0, 3).forEach(([l], i) => { if (i === 1 && lamps.length > 3) return; const b = makeBillboard(rd, { height: 0.5, i: i * 3, puppet: { bob: 0 } }); b.play(i % 2 ? "peck" : "perch_idle"); b.face = i * 2.1; b.node.position.set(l[0], l[1], 3.05); R.group.add(b.node); A.crows.push(b); });
  // red ground fog in a loose ring (lower in the dips: z ~0.2), ArtBot fog_wisp
  const fd = peek("fx", "fog_wisp", () => { A.builtFor = null; });
  for (const w of A.wisps) w.b.release(); A.wisps = [];
  if (fd) for (let i = 0; i < 6; i++) { const b = makeBillboard(fd, { height: 3.2, i, shared: true, puppet: { bob: 0, lean: 0 } }); b.play("fog_wisp"); const a = i * 1.05 + 0.4, r = 9 + (i % 3) * 5; b.mesh.material.color && b.mesh.material.color.setRGB(1, 0.42, 0.38); A.wisps.push({ b, a, r, sp: 0.03 + (i % 3) * 0.015 }); R.world.add(b.node); }
}
export function update(R, s, dt, me) {
  if (!A.season) { A.season = season(); initParticles(R); }
  dust(R);
  if (R.group && R.group !== A.builtFor) rebuild(R);
  A.t += dt; const t = A.t;
  // torch + lamp light flicker (two slow sines + a small fast one; no strobe)
  const fl = 1 + 0.07 * Math.sin(t * 7.3) + 0.05 * Math.sin(t * 13.1 + 1.3) + 0.03 * Math.sin(t * 29.7);
  if (R.torch) { R.torch.intensity = 2.2 * fl; }
  if (A.glowMat) A.glowMat.opacity = 0.45 * fl;
  // particles follow the player (wrap inside the box)
  const p = A.pts.geometry.attributes.position, a = p.array, k = A.kind, snow = A.season === "snow";
  for (let i = 0; i < N; i++) {
    const j = i * 3, kd = k[i];
    if (kd === 0) { a[j + 2] -= dt * 0.9; a[j] += Math.sin(t * 0.8 + i) * dt * 0.3; }
    else if (kd === 1) { a[j + 2] -= dt * 0.35; a[j] += dt * 0.4; a[j + 1] += Math.sin(t * 0.5 + i) * dt * 0.2; }
    else if (kd === 2) { a[j + 2] += dt * (0.8 + (i % 5) * 0.2); a[j] += Math.sin(t * 3 + i) * dt * 0.4; if (a[j + 2] > 6) a[j + 2] = 0.3; }
    else { a[j + 2] -= dt * 0.5; a[j] += Math.sin(t * 1.4 + i) * dt * 0.9; a[j + 1] += Math.cos(t * 1.1 + i) * dt * 0.7; }
    if (a[j + 2] < 0) a[j + 2] = H;
    let dx = a[j] - me[0], dy = a[j + 1] - me[1];
    if (dx > BOX / 2) a[j] -= BOX; else if (dx < -BOX / 2) a[j] += BOX;
    if (dy > BOX / 2) a[j + 1] -= BOX; else if (dy < -BOX / 2) a[j + 1] += BOX;
  }
  p.needsUpdate = true; A.pts.material.size = (snow ? 0.14 : 0.12) * (s.u || 1); // world group is scaled by u px/m
  const cp = R.camW ? { x: R.camW[0], y: R.camW[1] } : null;
  for (const w of A.wisps) { w.a += w.sp * dt; w.b.node.position.set(me[0] + Math.cos(w.a) * w.r, me[1] + Math.sin(w.a) * w.r, 0.15); w.b.update(dt, cp); }
  for (const c of A.crows) c.update(dt, cp);
  return { season: A.season, particles: N, wisps: A.wisps.length, crows: A.crows.length, puddles: A.puddles ? A.puddles.children[0].count : 0 };
}
