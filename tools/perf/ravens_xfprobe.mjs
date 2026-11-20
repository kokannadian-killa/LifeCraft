// Map Bot r9: view-switch / crossfade probe. Runs the real flock (ravens3d) with a fake billboard that reproduces
// sprites25d's view choice + candidate switch rules, and scores the double exposure of every crossfade with the real
// atlas silhouettes (64x64 masks, python3 tools/perf/ravens_masks.py first).
// ghost = sum over switches of (double-exposed area: 1 - IoU, or with BEHIND the old pixels outside the new pose) * integral of
// the ghost opacity (ms per bird-minute). XF0 = start opacity.
// Env: XF (s fade), TURNK (extra hysteresis rad per rad/s of |d rel/dt|), TURNMAX, GATE (min IoU to switch view),
// GATEMAX (rad past the band edge that forces the switch anyway), CAM x,y,z
import fs from "node:fs";
globalThis.window = globalThis; globalThis.document = { createElement: () => ({ getContext: () => null }) }; globalThis.matchMedia = () => ({ matches: false });
const RV = await import("/workspace/lifecraft/web-mapbot/ravens3d.js");
const dir = "/workspace/lifecraft/web-mapbot/assets/sprites/ravens/raven_v65/views/";
const views = Object.fromEntries(["side", "34", "front", "back", "below"].map((v) => [v, { meta: JSON.parse(fs.readFileSync(dir + v + "/frames.json")) }]));
const MI = JSON.parse(fs.readFileSync("/tmp/rmask.json")), MB = fs.readFileSync("/tmp/rmask.bin");
const mask = (v, i, mir) => { const o = (MI[v].off + i) * 512, a = new Uint8Array(4096); for (let p = 0; p < 4096; p++) { const x = p & 63, y = p >> 6, q = y * 64 + (mir ? 63 - x : x); a[p] = (MB[o + (q >> 3)] >> (7 - (q & 7))) & 1; } return a; };
const MC = new Map(); const M = (v, i, m) => { const k = v + i + m; let r = MC.get(k); if (!r) MC.set(k, (r = mask(v, i, m))); return r; };
const spill = (a, b) => { let o = 0, u = 0; for (let p = 0; p < 4096; p++) { o += a[p] & (1 - b[p]); u += a[p] | b[p]; } return u ? o / u : 0; }; // ghost pixels NOT covered by the new pose
const iou = (a, b) => { let i = 0, u = 0; for (let p = 0; p < 4096; p++) { i += a[p] & b[p]; u += a[p] | b[p]; } return u ? i / u : 1; };
const XF = +(process.env.XF ?? 0.12), XF0 = +(process.env.XF0 ?? 1), BEHIND = !!process.env.BEHIND, TURNK = +(process.env.TURNK || 0), TURNMAX = +(process.env.TURNMAX || 0.5), GATE = +(process.env.GATE || 0), GATEMAX = +(process.env.GATEMAX || 0.25), HY = RV.RCFG.hyst;
const BL = RV.BANDS, bandOf = (ad) => BL.find(([, hi]) => ad < hi)[0];
const rng = {}; { let lo = 0; for (const [v, hi] of BL) { (rng[v] = rng[v] || []).push([lo, hi]); lo = hi; } }
const dist = (v, ad) => Math.min(...rng[v].map(([lo, hi]) => (ad < lo ? lo - ad : ad > hi ? ad - hi : 0)));
const CT = {}; const ST = { vG: 0, vI: 0, sw: 0, rapid: 0, ghost: 0, ghostRaw: 0, iouS: 0, lag: 0, ticks: 0, clipSw: 0 };
const fakeBB = () => { const b = { t: 0, clip: null, view: "side", mir: false, rate: 1, curAnim: "", done: false, once: false, lastSw: -9, pad: null, T: 0,
  index() { const c = this.clip; let k = Math.floor(this.t * c.fps); if (this.once) { if (k >= c.count) { k = c.count - 1; this.done = true; } } else k %= c.count; return c.start + k; },
  node: { position: { set(x, y, z) { this.x = x; this.y = y; this.z = z; } } }, tilt: { rotation: {}, position: { set() {} } },
  def: { views, sheet: views.side, meta: views.side.meta }, figureHeight: 0.62, has: (n) => !!views.side.meta.clips[n], isMirrored() { return this.mir; },
  ghost(oldV, oldI, oldM, tag) { const a = M(oldV, oldI, oldM), bb = M(this.view, this.index(), this.mir), s = iou(a, bb); ST.iouS += s; const vis = XF0 * XF / 3 * 1000; /* integral of the ghost opacity, ms */ const c = BEHIND ? spill(a, bb) : 1 - s; ST.ghost += c * vis; ST.ghostRaw += vis; if (tag) { const q = CT[tag] || (CT[tag] = [0, 0]); q[0]++; q[1] += s; } else { ST.vG += c * vis; ST.vI += s; } },
  play(n, once) { const had = this.clip && this.curAnim !== n, oC = this.curAnim, oV = this.view, oI = had ? this.index() : 0, oM = this.mir;
    b.curAnim = n; b.done = false; b.clip = views[b.view].meta.clips[n]; b.t = 0; b.once = once != null ? !!once : b.clip.loop === false; if (had && XF) { ST.clipSw++; this.ghost(oV, oI, oM, oC + '>' + n); } },
  update(dt, cam) { b.t += dt * (b.rate || 1); b.T += dt; if (cam) { const rel = Math.atan2(Math.sin(b.face - Math.atan2(cam.y - b.node.position.y, cam.x - b.node.position.x)), Math.cos(b.face - Math.atan2(cam.y - b.node.position.y, cam.x - b.node.position.x))), ad = Math.abs(rel);
    const w = b.pad == null ? 0 : Math.abs(ad - b.pad) / dt; b.pad = ad; b.w = (b.w || 0) * 0.85 + w * 0.15;
    let v = bandOf(ad); const e = HY + Math.min(TURNMAX, TURNK * b.w);
    if (v !== b.view && dist(b.view, ad) <= e) v = b.view;
    const mir = (v === "side" || v === "34") ? rel > 0 : false;
    if (v !== b.view && GATE && dist(b.view, ad) < e + GATEMAX) { const nc = views[v].meta.clips[b.curAnim]; const ni = nc.start + (this.index() - this.clip.start); if (iou(M(b.view, this.index(), b.mir), M(v, ni, mir)) < GATE) v = b.view; }
    ST.ticks++; if (v !== bandOf(ad)) ST.lag++;
    if (v !== b.view || ((v === "side" || v === "34") && mir !== b.mir)) { const oV = b.view, oI = this.index(), oM = b.mir; b.view = v; b.mir = (v === "side" || v === "34") ? mir : false; b.clip = views[v].meta.clips[b.curAnim];
      ST.sw++; if (b.T - b.lastSw < 0.35) ST.rapid++; b.lastSw = b.T; if (XF) this.ghost(oV, oI, oM); } } this.index(); }, release() {} }; return b; };
const R = { occ: [{ top: 6, tx: 10, ty: 4, cx: 10, cy: 4 }], fences: [[[-10, -8], [10, -8]]], bbTrees: null };
const F = RV.makeFlock(R, { add() {} }, { x: 0, y: 0 }, 3, {}, 0.37, () => fakeBB());
RV.RCFG.perchAfter = [2, 5]; RV.RCFG.perchFor = [4, 7];
const CAM = process.env.CAM ? (([x, y, z]) => ({ x, y, z }))(process.env.CAM.split(',').map(Number)) : { x: -20, y: -20, z: 15 };
const N = 60 * 240, dt = 1 / 60; for (let i = 0; i < N; i++) RV.tickFlock(F, dt, CAM, false);
const bm = (N / 60 / 60) * F.birds.length;
console.log(JSON.stringify({ XF, XF0, BEHIND, TURNK, GATE, GATEMAX, swPerMin: +(ST.sw / bm).toFixed(1), rapidPerMin: +(ST.rapid / bm).toFixed(2), clipSwPerMin: +(ST.clipSw / bm).toFixed(1), meanIoU: +(ST.iouS / Math.max(1, ST.sw + ST.clipSw)).toFixed(3), ghostMsPerMin: +(ST.ghost / bm).toFixed(0), lagPct: +(100 * ST.lag / ST.ticks).toFixed(1), viewIoU: +(ST.vI / Math.max(1, ST.sw)).toFixed(3), viewGhostMsPerMin: +(ST.vG / bm).toFixed(0) }));
if (process.env.CLIPS) console.log(Object.entries(CT).sort((a, b) => b[1][0] - a[1][0]).map(([k, [n, s]]) => k + ' n' + n + ' iou' + (s / n).toFixed(2)).join('\n'));
process.exit(0);
