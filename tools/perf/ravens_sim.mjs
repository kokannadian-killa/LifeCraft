// Map Bot r9: headless flock sim against the real raven_v65 frames.json (node tools/perf/ravens_sim.mjs).
// Checks: modes / clips reached, NaN, max per-tick position jump, takeoff/land root-motion continuity, flap<->glide seams,
// hop feet sliding (horizontal motion while hop feet are on the perch), bank clip vs bank sign.
import fs from "node:fs";
globalThis.window = globalThis; globalThis.document = { createElement: () => ({ getContext: () => null }) }; globalThis.matchMedia = () => ({ matches: false });
const RV = await import("/workspace/lifecraft/web-mapbot/ravens3d.js");
const dir = "/workspace/lifecraft/web-mapbot/assets/sprites/ravens/raven_v65/views/";
const views = Object.fromEntries(["side", "34", "front", "back", "below"].map((v) => [v, { meta: JSON.parse(fs.readFileSync(dir + v + "/frames.json")) }]));
const fakeBB = () => { const b = { t: 0, clip: null, view: "side", mir: false, rate: 1, curAnim: "", done: false, once: false,
  index() { const c = this.clip; let k = Math.floor(this.t * c.fps); if (this.once) { if (k >= c.count) { k = c.count - 1; this.done = true; } } else k %= c.count; return c.start + k; },
  node: { position: { set(x, y, z) { this.x = x; this.y = y; this.z = z; } } }, tilt: { rotation: {}, position: { set() {} } },
  def: { views, sheet: views.side, meta: views.side.meta }, figureHeight: 0.62, has: (n) => !!views.side.meta.clips[n], isMirrored() { return this.mir; },
  play(n, once) { b.curAnim = n; b.done = false; b.clip = views[b.view].meta.clips[n]; b.t = 0; b.once = once != null ? !!once : b.clip.loop === false; },
  update(dt, cam) { b.t += dt * (b.rate || 1); if (cam) { const rel = Math.atan2(Math.sin(b.face - Math.atan2(cam.y - b.node.position.y, cam.x - b.node.position.x)), Math.cos(b.face - Math.atan2(cam.y - b.node.position.y, cam.x - b.node.position.x))), ad = Math.abs(rel);
    b.view = RV.BANDS.find(([, hi]) => ad < hi)[0]; b.mir = (b.view === "side" || b.view === "34") && rel > 0; } this.index(); }, release() {} }; return b; };
const R = { occ: [{ top: 6, tx: 10, ty: 4, cx: 10, cy: 4 }], fences: [[[-10, -8], [10, -8]]], bbTrees: null };
const F = RV.makeFlock(R, { add() {} }, { x: 0, y: 0 }, 3, {}, 0.37, () => fakeBB());
// ANCHOR=1: every perch gets a fake card with two perch_px anchors on its camera-facing plane (moves as the card turns)
if (process.env.ANCHOR) for (const p of F.perches) { const it = { x: p.x, y: p.y }; p.card = { it, g: { userData: { anchorsOf: (q, cx, cy) => { const a = Math.atan2(cy - q.y, cx - q.x), ux = -Math.sin(a), uy = Math.cos(a); return { key: 'front', pts: [[q.x + ux * 0.6, q.y + uy * 0.6, p.z + 0.3], [q.x - ux * 0.4, q.y - uy * 0.4, p.z - 0.2]] }; } } } }; }
let ancN = 0, ancErr = 0;
// OCC=1: fake tree / house cards (4 x 7 m cell rects facing the camera) around the flock; counts drawn ticks hidden behind one
const OCC = process.env.OCC ? [[10, 4], [-6, 5], [4, -9], [-8, -6], [0, 10]].map(([x, y]) => ({ x, y })) : null;
const cardOf = (it, cx, cy) => { const a = Math.atan2(cy - it.y, cx - it.x); return { x: it.x, y: it.y, ax: -Math.sin(a), ay: Math.cos(a), l0: -2, l1: 2, z0: -0.5, z1: 7 }; };
if (OCC) { R.bbTrees = { userData: { items: OCC, cardOf } }; F.occ = OCC.map((it) => ({ it, g: R.bbTrees })); } // rescans keep them (occList)
const occN = {}, occT = {};
RV.RCFG.perchAfter = [2, 5]; RV.RCFG.perchFor = [4, 7];
const log = {}, SW = {}; const ART = 0.585; let rollStep = 0, rollAt = '', sideBank = 0; let slip = 0, slipN = 0, bad = 0, maxJump = 0, jumpAt = "", maxYaw = 0, yawAt = "", slide = 0, bankWrong = 0, seamBad = 0;
const prev = F.birds.map((B) => ({ c: B.b.curAnim, p: B.pos.slice(), f: 0, h: B.head }));
const dt = 1 / 60;
const CAM = process.env.CAM ? (([x, y, z]) => ({ x, y, z }))(process.env.CAM.split(',').map(Number)) : { x: -20, y: -20, z: 15 }; const camMin = {}; let rJump = 0, rJumpAt = '';
if (process.env.ME) CAM.me = process.env.ME.split(',').map(Number); // map camera look point (view centre) -> pickPerch prefers central perches
const LOOK = CAM.me || [0, 0, 0], offA = (p) => { const r = (x, y, z) => { const v = [x - CAM.x, y - CAM.y, z - CAM.z], l = Math.hypot(...v); return v.map((q) => q / l); }, a = r(p[0], p[1], p[2]), b = r(LOOK[0], LOOK[1], LOOK[2] || 0); return Math.acos(Math.min(1, a[0] * b[0] + a[1] * b[1] + a[2] * b[2])); }; let offS = 0, offN = 0, offM = 0;
// FRUST=1: an in-game-like phone camera (vfov SFOV deg, aspect 9:16, looking from CAM at LOOK, z up) -> counts drawn ticks
// off screen by mode; SCR=1 also hands its matrix to the game (cam.P) so the on-screen path terms / perch picks are live
let SP = null; const offT = {}, offK = {};
if (process.env.FRUST || process.env.SCR) { const T = await import("/workspace/lifecraft/web-mapbot/vendor/three.module.min.js"); const c = new T.PerspectiveCamera(+(process.env.SFOV || 50), 9 / 16, 0.5, 500);
  c.up.set(0, 0, 1); c.position.set(CAM.x, CAM.y, CAM.z); c.lookAt(LOOK[0], LOOK[1], LOOK[2] || 0); c.updateMatrixWorld(); c.updateProjectionMatrix();
  SP = new T.Matrix4().multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse).elements; if (process.env.SCR) CAM.P = SP; }
const PV = {}; if (process.env.NOSETTLE) RV.RCFG.settleRel = [0, 9];
for (let i = 0; i < 60 * 240; i++) { RV.tickFlock(F, dt, CAM, false);
  F.birds.forEach((B, k) => { const np = B.b.node.position; if (B._rp) { const j = Math.hypot(np.x - B._rp[0], np.y - B._rp[1], np.z - B._rp[2]); if (j > rJump) { rJump = j; rJumpAt = (B._rm || '') + '>' + B.mode; } } B._rp = [np.x, np.y, np.z]; B._rm = B.mode;
    if (SP) { const n = RV.ndcOf({ P: SP }, np.x, np.y, np.z); offT[B.mode] = (offT[B.mode] || 0) + 1; if (!n || Math.abs(n[0]) > 1 || Math.abs(n[1]) > 1) offK[B.mode] = (offK[B.mode] || 0) + 1; }
    if (B.mode === 'perched') { const a = offA(B.pos); offS += a; offN++; offM = Math.max(offM, a);
      const ra = Math.abs(Math.atan2(Math.sin(B.head - Math.atan2(CAM.y - B.pos[1], CAM.x - B.pos[0])), Math.cos(B.head - Math.atan2(CAM.y - B.pos[1], CAM.x - B.pos[0])))), vb = RV.BANDS.find(([, hi]) => ra < hi)[0], kk = (B.b.curAnim === 'caw' ? 'caw:' : 'idle:') + vb; PV[kk] = (PV[kk] || 0) + 1; }
    if (B.mode !== 'perched') { const g = Math.hypot(np.x - CAM.x, np.y - CAM.y, np.z - CAM.z); camMin[B.mode] = Math.min(camMin[B.mode] ?? Infinity, g); }
    if (process.env.OCCDBG && B.mode === 'climb' && B._cm !== B.path) { B._cm = B.path; console.log('climb start occ', (B.occ || 0).toFixed(1), 'len', B.path.len.toFixed(1), 'tgt', B.tgt && [B.tgt.x, B.tgt.y, B.tgt.z].map((v) => v.toFixed(1)).join(','), 'head', B.head.toFixed(2)); }
    if (OCC) { occT[B.mode] = (occT[B.mode] || 0) + 1; if (OCC.some((it) => RV.behindCard([np.x, np.y, np.z], CAM, cardOf(it, CAM.x, CAM.y), 0))) occN[B.mode] = (occN[B.mode] || 0) + 1; }
    const b = B.b, P = prev[k], c = b.curAnim, f = b.index() - b.clip.start;
    if (process.env.ANCHOR && B.mode === 'perched' && B.tgt && B.tgt.ai != null) { const A = RV.anchorFor(B.perch, CAM, 0, 0, 0, B.tgt.ai, B.tgt.akey); ancN++; ancErr = Math.max(ancErr, Math.hypot(B.pos[0] - A.x, B.pos[1] - A.y, B.pos[2] - A.z)); }
    log[B.mode + ":" + c] = (log[B.mode + ":" + c] || 0) + 1; if (B.pos.some((v) => !isFinite(v))) bad++;
    const j = Math.hypot(B.pos[0] - P.p[0], B.pos[1] - P.p[1], B.pos[2] - P.p[2]); if (j > maxJump) { maxJump = j; jumpAt = P.c + ">" + c + " " + B.mode; }
    { const y = Math.abs(Math.atan2(Math.sin(B.head - P.h), Math.cos(B.head - P.h))) / dt; if (process.env.YAWDBG && i > 2 && B.mode !== "perched" && y > 4) console.log("yaw", y.toFixed(1), (P.m||"") + ">" + B.mode, c, (B.s||0).toFixed(2), B.path ? B.path.len.toFixed(2) : "-", B.pos.map((v) => v.toFixed(2)).join(","));
    if (i > 2 && B.mode !== "perched" && y > maxYaw) { maxYaw = y; yawAt = P.c + ">" + c + " " + B.mode; } }
    // sideslip of the DRAWN bird (node position, after the camera keep-out warp) against its heading
    if (/loop|toPerch|climb/.test(B.mode) && P.m === B.mode && P.dp) { const mx = np.x - P.dp[0], my = np.y - P.dp[1], mv = Math.hypot(mx, my); if (mv > 1e-3) { const e = Math.abs(Math.atan2(Math.sin(Math.atan2(my, mx) - B.head), Math.cos(Math.atan2(my, mx) - B.head))); if (e > 0.25) { slipN++; if (process.env.SLIPDBG) console.log("slip", e.toFixed(2), B.mode, (B.s||0).toFixed(2), (B.mode==="loop"?B.loop:B.path).len.toFixed(2)); } slip = Math.max(slip, e); } }
    P.dp = [np.x, np.y];
    if (c === "hop" && (f < 3 || f > 8) && Math.hypot(B.pos[0] - P.p[0], B.pos[1] - P.p[1]) > 1e-4 && P.c === "hop") slide++;
    // displayed roll model (measured from the v65 atlases + chase frames, + = CCW on screen, the billboard draws the art mirrored):
    // front bank_left shows +0.585 rad, back bank_left -0.585, 34 like its nearer pole (sign flipped when mirrored); side: no in-plane roll.
    // V = node roll + art roll must be continuous (rollStep) and the art must lean the same way as the physical bank (bankWrong).
    if (B.rel != null && B.mode !== "perched") { const cr = Math.cos(B.rel), sc = /^bank_/.test(c) ? (c === "bank_left" ? 1 : -1) : 0;
      const AV = RV.RCFG.artRollV[b.view], D = b.view === "side" || !sc || !AV ? 0 : (AV[c] || 0) * (b.mir ? -1 : 1), V = (B.roll || 0) + D; // measured per-view art roll (raven_artroll.py)
      if (sc && b.view !== "side" && Math.abs(B.bank) > 0.05 && Math.sign(D) !== Math.sign(-B.bank * cr)) bankWrong++;
      if (P.V != null && P.m === B.mode && P.view === b.view + b.mir) { const st = Math.abs(V - P.V); if (process.env.ROLLDBG && st > 0.15) console.log("rstep", st.toFixed(3), P.c, ">", c, b.view, b.mir, "roll", (B.roll||0).toFixed(3), "D", D.toFixed(3), "bank", B.bank.toFixed(3), "side", B.bankSide, "cr", cr.toFixed(2)); if (st > rollStep) { rollStep = st; rollAt = P.c + ">" + c + " " + b.view + (b.mir ? "m" : ""); } }
      P.V = V; P.view = b.view + b.mir; } else P.V = null;
    if (/bank/.test(c) && b.view === "side") { const left = (c === "bank_left") !== b.mir; if ((B.bank > 0) === left) sideBank++; }
    if (c !== P.c) { const kk = P.c + "(" + P.f + ")>" + c + "(" + f + ")"; SW[kk] = (SW[kk] || 0) + 1;
      if ((P.c === "flap" && c === "glide") && ![3, 4, 13, 14].includes(P.f)) seamBad++; }
    P.c = c; P.p = B.pos.slice(); P.f = f; P.h = B.head; P.m = B.mode; }); }
if (OCC) console.log("occluded ticks by mode", JSON.stringify(Object.fromEntries(Object.keys(occT).map((k) => [k, (occN[k] || 0) + "/" + occT[k]]))));
if (SP) console.log("offscreen ticks by mode", JSON.stringify(offK), "of", JSON.stringify(offT));
console.log("perched ticks by view band (|heading - bearing to camera|)", JSON.stringify(PV));
console.log("perched off view centre rad mean", (offS / Math.max(1, offN)).toFixed(3), "max", offM.toFixed(3), "ticks", offN);
if (process.env.ANCHOR) console.log("anchor perched ticks", ancN, "max |pos-anchor| m", ancErr.toFixed(3));
console.log(JSON.stringify(log)); console.log("NaN", bad, "maxJump/tick m", maxJump.toFixed(3), jumpAt, "hopSlide", slide, "bankWrong", bankWrong, "flap>glide off-seam", seamBad, "maxYaw rad/s (flight)", maxYaw.toFixed(2), yawAt, "sideslip>0.25 ticks", slipN, "max", slip.toFixed(2), "rollStep rad/tick", rollStep.toFixed(3), rollAt, "drawnJump/tick m", rJump.toFixed(3), rJumpAt, "camMin m (drawn)", JSON.stringify(Object.fromEntries(Object.entries(camMin).map(([k, v]) => [k, +v.toFixed(2)]))));
const top = Object.entries(SW).sort((a, b) => b[1] - a[1]); console.log(top.slice(0, 40).map(([k, v]) => k + " x" + v).join("\n"));
process.exit(bad || slide || bankWrong || seamBad ? 1 : 0);
