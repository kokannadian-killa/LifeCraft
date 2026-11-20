// r9: perch_px anchor math (buildings25d anchorsOf) vs an independent rebuild of place()'s card matrix + the plane geometry.
// Run: node tools/perf/anchor_check.mjs   (exit 1 on mismatch)
globalThis.window = globalThis.window || { addEventListener() {}, devicePixelRatio: 1, location: { search: "" } }; globalThis.document = globalThis.document || { createElement: () => ({ getContext: () => null, style: {} }), addEventListener() {} };
globalThis.navigator = globalThis.navigator || { userAgent: "node" }; globalThis.localStorage = globalThis.localStorage || { getItem: () => null, setItem() {} };
const THREE = await import("../../vendor/three.module.min.js"); const BB = await import("../../buildings25d.js");
import fs from "fs";
const RJ = (p) => JSON.parse(fs.readFileSync(new URL("../../assets/sprites/" + p, import.meta.url)));
const meta = RJ("trees/dead_spruce_1/views/front/frames.json"); // real v65h-era perch-anchors data (7 anchors, 6 sway frames)
let bad = 0, n = 0;
for (const mir of [false, true]) for (const cam of [[10, 3], [-4, 9], [0.5, -12]]) {
  for (const [tm, fr] of [[0, 0], [0.45, 2], [1.0, 5]]) {
  const it = { x: 2, y: -3, name: "t", s: 1.13, mir, phase: 0 }, grp = { userData: { kind: "trees", by: new Map([["t", { shs: [{ meta }], names: ["t"], im: { material: { userData: { treeU: { uTime: { value: tm } } } } } }]]) } };
  const got = BB.anchorsOf(grp, it, cam[0], cam[1]).pts, PX = meta.perch_px_frames[fr];
  // independent: place() matrix (T1 * RZ(a + pi/2) * T2(ox, 0, oz) * S(+-W, 1, H)) applied to the plane point of pixel (px, py)
  const [cw, ch] = meta.cell, mpp = meta.m_per_px, piv = meta.pivot_px, s = it.s, a = Math.atan2(cam[1] - it.y, cam[0] - it.x);
  const W = cw * mpp * s, H = ch * mpp * s, ox = (0.5 - piv[0] / cw) * W * (mir ? -1 : 1), oz = -(ch - piv[1]) / ch * H;
  const M = new THREE.Matrix4().makeTranslation(it.x, it.y, 0).multiply(new THREE.Matrix4().makeRotationZ(a + Math.PI / 2)).multiply(new THREE.Matrix4().makeTranslation(ox, 0, oz)).multiply(new THREE.Matrix4().makeScale(mir ? -W : W, 1, H));
  PX.forEach(([px, py], k) => { const u = px / cw - 0.5, v = 1 - py / ch; // PlaneGeometry(1,1).rotateX(pi/2).translate(0,0,0.5): uv (u+.5, v) -> (u, 0, v)
    const p = new THREE.Vector3(u, 0, v).applyMatrix4(M), e = Math.hypot(p.x - got[k][0], p.y - got[k][1], p.z - got[k][2]); n++; if (e > 1e-6) { bad++; console.log("MISMATCH", mir, cam, k, p, got[k]); } });
}}
// [] = no perch (pts empty), missing field = null (fallback)
const mk = (m) => ({ userData: { kind: "trees", by: new Map([["t", { shs: [{ meta: m }], names: ["t"], im: { material: { userData: {} } } }]]) } });
const e0 = BB.anchorsOf(mk(RJ("trees/bare_shrub_1/views/front/frames.json")), { x: 0, y: 0, name: "t" }, 5, 5); n++; if (!e0 || e0.pts.length) { bad++; console.log("EMPTY list not reported as []", e0); }
const e1 = BB.anchorsOf(mk(RJ("trees/spruce_live_1/views/front/frames.json")), { x: 0, y: 0, name: "t" }, 5, 5); n++; if (e1 !== null) { bad++; console.log("missing field not null", e1); }
console.log(`anchor_check ${n - bad} / ${n}`); process.exit(bad ? 1 : 0);
