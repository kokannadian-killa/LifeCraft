// LifeCraft rural Alberta scenery for the 3D close view: dead fields, broken fences, shelterbelts, lone dead trees,
// gravel range roads, ruined barns / grain bins, oil-pumpjack ruins and grain elevators as gothic towers.
// Everything is instanced (one draw call per part) so sparse rural data stays cheap on phones.
import * as THREE from "./vendor/three.module.min.js";
import { mergeGeometries } from "./vendor/BufferGeometryUtils.js";

const h1 = (n) => { n = Math.sin(n * 12.9898) * 43758.5453; return n - Math.floor(n); };
let G = null;
function geos() {
  if (G) return G;
  const box = (w, d, hh, x = 0, y = 0, z = 0, rx = 0, ry = 0) => { const g = new THREE.BoxGeometry(w, d, hh); if (rx) g.rotateX(rx); if (ry) g.rotateY(ry); return g.translate(x, y, z); };
  const cyl = (r0, r1, hh, n, z) => new THREE.CylinderGeometry(r0, r1, hh, n).rotateX(Math.PI / 2).translate(0, 0, z);
  const strip = (g) => { for (const k of Object.keys(g.attributes)) if (k !== "position" && k !== "normal") g.deleteAttribute(k); return g; };
  const M = (list) => mergeGeometries(list.map((g) => strip(g.index ? g.toNonIndexed() : g)));
  // pumpjack ruin: skid, samson post, walking beam (tilted, frozen mid-stroke), horse head, crank
  const pump = M([box(5.5, 1.4, 0.4, 0, 0, 0.2), box(0.35, 0.9, 3.6, 0.6, 0, 2.0), box(6.2, 0.35, 0.45, 0.6, 0, 3.9, 0, 0.16), box(0.7, 0.5, 1.6, 3.6, 0, 3.1, 0, 0.16), box(0.18, 0.18, 2.8, 3.8, 0, 1.7), cyl(0.8, 0.8, 0.3, 8, 1.2).rotateX(0).translate(-2, 0, 0)]);
  // gothic grain elevator: tall timber tower, annex, steep spire, side leg
  const elevBody = M([box(7, 6, 22, 0, 0, 11), box(4, 5, 8, -5.4, 0, 4), box(1.4, 1.4, 6, 0, 0, 25), box(10, 1.2, 1.2, 1.5, -3.6, 18, 0, -0.35)]);
  const spire = new THREE.ConeGeometry(4.6, 9, 4).rotateX(Math.PI / 2).rotateZ(Math.PI / 4).translate(0, 0, 26.5);
  const winGeo = M([0, 1, 2].map((i) => box(0.9, 0.1, 1.6, -1.6 + i * 1.6, -3.05, 15 + (i % 2) * 2.5)).concat([box(0.8, 0.1, 1.2, 0, -3.05, 8)]));
  // grain bin: corrugated cylinder + cone (half the cones collapse)
  const bin = M([cyl(2.6, 2.6, 4.2, 14, 2.1)]), binRoof = new THREE.ConeGeometry(2.8, 1.6, 14).rotateX(Math.PI / 2).translate(0, 0, 5);
  const post = box(0.16, 0.16, 1.3, 0, 0, 0.65), rail = box(2.2, 0.06, 0.14, 0, 0, 1.0);
  // dead wheat tuft: two crossed blades
  const tuft = M([new THREE.PlaneGeometry(0.9, 0.7).rotateX(Math.PI / 2).translate(0, 0, 0.35), new THREE.PlaneGeometry(0.9, 0.7).rotateX(Math.PI / 2).rotateZ(Math.PI / 2).translate(0, 0, 0.35)]);
  G = { pump, elevBody, spire, winGeo, bin, binRoof, post, rail, tuft };
  return G;
}
let MATS = null;
function mats(cutMat) {
  if (MATS) return MATS;
  const L = (c, o = {}) => cutMat(new THREE.MeshLambertMaterial(Object.assign({ color: c }, o)));
  MATS = { iron: L(0x2a2420), timber: L(0x3a2a20), spire: L(0x1e1714), win: L(0x2a0606, { emissive: 0xc0281c, emissiveIntensity: 0.9 }), bin: L(0x5a5650), field: L(0x6b5a3a, { side: THREE.DoubleSide, alphaTest: 0.3 }), fence: L(0x3b3026) };
  return MATS;
}
export const ruralMats = () => MATS;
// Collect scatter from one feature (called from realm3d build()). L holds instance lists; ctx = {cx, cy, near2, far2, pointIn, area}.
export function scatter(f, pts, id, L, ctx) {
  const { cx, cy, near2, pointIn, area, hashStr } = ctx, seed = hashStr(id);
  if (f.t === "g" && (f.k === "field" || f.k === "yard" || f.k === "scrub")) {
    const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const A = Math.abs(area(pts));
    // dead wheat near the player only (fog hides the rest), ~1 tuft / 9 m2
    const nx0 = Math.max(x0, cx - 70), nx1 = Math.min(x1, cx + 70), ny0 = Math.max(y0, cy - 70), ny1 = Math.min(y1, cy + 70);
    if (f.k !== "yard" && nx1 > nx0 && ny1 > ny0) { const n = Math.min(900, Math.floor((nx1 - nx0) * (ny1 - ny0) / 9)); for (let i = 0; i < n && L.tuft.length < 2600; i++) { const x = nx0 + h1(seed * 7 + i * 1.31) * (nx1 - nx0), y = ny0 + h1(seed * 11 + i * 2.17) * (ny1 - ny0); if ((x - cx) ** 2 + (y - cy) ** 2 < 4900 && pointIn(pts, x, y)) L.tuft.push([x, y, h1(i + seed) * 6.28, 0.7 + h1(i * 3 + seed) * 0.8]); } }
    // broken fence along field edges (gaps + leaning posts), within 90 m
    if (f.k !== "scrub") for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i], b = pts[i + 1], dx = b[0] - a[0], dy = b[1] - a[1], Ls = Math.hypot(dx, dy), rot = Math.atan2(dy, dx);
      for (let d = 0; d < Ls; d += 2.3) { const x = a[0] + dx / Ls * d, y = a[1] + dy / Ls * d; if ((x - cx) ** 2 + (y - cy) ** 2 > 8100 || L.post.length > 900) continue; const r = h1(seed + i * 31 + d); if (r < 0.28) continue; L.post.push([x, y, rot, 1, (r - 0.5) * 0.5]); if (r > 0.5) L.rail.push([x + dx / Ls * 1.15, y + dy / Ls * 1.15, rot, 1, (r - 0.75) * 0.6]); }
    }
    // shelterbelt along the longest edge of big fields; lone dead trees in the open
    if (A > 15000 && f.k === "field") {
      let bi = 0, bl = 0; for (let i = 0; i < pts.length - 1; i++) { const l = Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]); if (l > bl) { bl = l; bi = i; } }
      const a = pts[bi], b = pts[bi + 1], dx = (b[0] - a[0]) / bl, dy = (b[1] - a[1]) / bl, s = area(pts) > 0 ? 1 : -1;
      for (let d = 3; d < bl; d += 6.5) { const x = a[0] + dx * d - dy * 5 * s, y = a[1] + dy * d + dx * 5 * s; if ((x - cx) ** 2 + (y - cy) ** 2 < ctx.far2 && h1(seed + d) > 0.15) L.trees.push([x, y, h1(seed * 5 + d)]); }
    }
    for (let i = 0, n = Math.min(12, Math.floor(A / 9000)); i < n; i++) { const x = x0 + h1(seed * 3 + i) * (x1 - x0), y = y0 + h1(seed * 5 + i) * (y1 - y0); if (pointIn(pts, x, y)) L.trees.push([x, y, h1(seed + i * 9)]); }
    return true;
  }
  if (f.t === "s") { // silos: big footprint (or tall) = grain elevator tower, else a grain bin
    const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), mx = xs.reduce((a, b) => a + b, 0) / xs.length, my = ys.reduce((a, b) => a + b, 0) / ys.length;
    const A = Math.abs(area(pts));
    if (A > 60 || f.h > 15) L.elev.push([mx, my, seed * 6.28, Math.max(0.7, Math.min(1.4, Math.sqrt(A) / 9))]);
    else L.bin.push([mx, my, seed * 6.28, Math.max(0.6, Math.min(1.5, Math.sqrt(A) / 4.6)), seed]);
    return true;
  }
  if (f.t === "p" && (f.k === "pumpjack" || f.k === "bin" || f.k === "elevator")) {
    const [x, y] = pts[0]; if ((x - cx) ** 2 + (y - cy) ** 2 > ctx.far2) return true;
    if (f.k === "pumpjack") L.pump.push([x, y, seed * 6.28, 1]); else if (f.k === "elevator") L.elev.push([x, y, seed * 6.28, 1]); else L.bin.push([x, y, seed * 6.28, 1, seed]);
    return true;
  }
  return false;
}
export function lists() { return { tuft: [], post: [], rail: [], trees: [], pump: [], elev: [], bin: [], binTop: [] }; }
// Build instanced meshes for the collected scatter into group. Returns {draws, counts}.
export function buildRural(group, L, cutMat, fenceParts) {
  const g = geos(), m = mats(cutMat), M4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), sc = new THREE.Vector3(), p = new THREE.Vector3();
  let draws = 0;
  const inst = (geo, mat, list, name, f) => {
    if (!list.length) return; const im = new THREE.InstancedMesh(geo, mat, list.length); im.name = name;
    list.forEach((t, i) => { const r = f ? f(t) : null; e.set(r ? r.rx : 0, r ? r.ry : 0, t[2]); q.setFromEuler(e); const k = t[3] || 1; sc.set(k, k, r && r.sz ? r.sz * k : k); p.set(t[0], t[1], r && r.z || 0); M4.compose(p, q, sc); im.setMatrixAt(i, M4); });
    im.computeBoundingSphere(); group.add(im); draws++;
  };
  inst(g.tuft, m.field, L.tuft, "rural-wheat");
  if (fenceParts && fenceParts.length) for (const part of fenceParts) inst(part.geo, cutMat(part.mat), L.rail, "rural-fence", (t) => ({ rx: t[4] || 0 }));
  else inst(g.rail, m.fence, L.rail, "rural-fence", (t) => ({ rx: t[4] || 0 }));
  inst(g.post, m.fence, L.post, "rural-posts", (t) => ({ ry: t[4] || 0 }));
  inst(g.pump, m.iron, L.pump, "rural-pumpjack");
  inst(g.elevBody, m.timber, L.elev, "rural-elevator"); inst(g.spire, m.spire, L.elev, "rural-elevator"); inst(g.winGeo, m.win, L.elev, "rural-elevator-win");
  inst(g.bin, m.bin, L.bin, "rural-bins");
  const tops = L.bin.map((t) => t); inst(g.binRoof, m.bin, tops, "rural-bins", (t) => (t[4] > 0.55 ? { rx: 0.5, z: -1.6 } : null)); // collapsed roofs
  return { draws, counts: { wheat: L.tuft.length, posts: L.post.length, pumpjacks: L.pump.length, elevators: L.elev.length, bins: L.bin.length } };
}
