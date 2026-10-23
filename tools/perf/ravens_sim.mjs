// Map Bot r8b: headless flock sanity sim (node tools/perf/ravens_sim.mjs): modes, clip switches, NaN, roll and rate ranges.
globalThis.window = globalThis; globalThis.document = { createElement: () => ({ getContext: () => null }) }; globalThis.matchMedia = () => ({ matches: false });
const RV = await import("/workspace/lifecraft/web-mapbot/ravens3d.js");
const clips = { fly: { start: 0, count: 8, fps: 14 }, glide: { start: 8, count: 6, fps: 8 }, land: { start: 14, count: 8, fps: 12, loop: false }, perch_idle: { start: 22, count: 8, fps: 6 }, peck: { start: 30, count: 6, fps: 10 }, take_off: { start: 36, count: 8, fps: 14, loop: false } };
const fakeBB = () => { const b = { t: 0, clip: null, index() { return this.clip ? this.clip.start + Math.floor(this.t * this.clip.fps) % this.clip.count : 0; }, node: { position: { set(x, y, z) { this.x = x; this.y = y; this.z = z; } } }, tilt: { rotation: {}, position: { set() {} } }, def: { meta: { clips } }, figureHeight: 0.45, done: false, cur: "", has: (n) => !!clips[n], play(n) { b.cur = n; b.done = false; b.clip = clips[n]; b.t = 0; }, update(dt) { b.t += dt * (b.rate || 1); }, release() {} }; return b; };
// monkeypatch makeBillboard via a fake def path: makeFlock calls makeBillboard(def...) from sprites25d - so test internals by injecting
const R = { occ: [{ top: 6, tx: 10, ty: 4, cx: 10, cy: 4 }], fences: [[[ -10, -8], [10, -8]]], bbTrees: null };
const world = { add() {} };
// replace makeBillboard by stubbing module? use exported helpers
const P = RV.makePath([[0,0,3],[3,0,4],[3,3,3],[0,3,4.5]], true); console.log("len", P.len.toFixed(2), P.at(1).p.map(v=>v.toFixed(2)));
console.log("perches", RV.perchesNear(R, 0, 0).map(p => p.kind + "@" + p.x.toFixed(1) + "," + p.y.toFixed(1) + "," + p.z));
const F = RV.makeFlock(R, world, { x: 0, y: 0 }, 3, {}, 0.37, () => fakeBB());
const log = {}; let bad = 0, maxRoll = 0, maxRate = 0, minRate = 9, switches = 0, prev = F.birds.map(b => b.b.cur);
for (let i = 0; i < 60 * 90; i++) { RV.tickFlock(F, 1 / 60, { x: -20, y: -20, z: 15 }, false);
  F.birds.forEach((B, k) => { log[B.mode + ":" + B.b.cur] = (log[B.mode + ":" + B.b.cur] || 0) + 1; if (B.pos.some(v => !isFinite(v))) bad++; maxRoll = Math.max(maxRoll, Math.abs(B.roll || 0)); if (B.b.rate) { maxRate = Math.max(maxRate, B.b.rate); minRate = Math.min(minRate, B.b.rate); } if (B.b.cur !== prev[k]) { switches++; const kk = prev[k] + ">" + B.b.cur; (globalThis.SW ||= {})[kk] = (SW[kk] || 0) + 1; prev[k] = B.b.cur; } }); }
console.log(JSON.stringify(log), "bad", bad, "roll", maxRoll.toFixed(2), "rate", minRate.toFixed(2), maxRate.toFixed(2), "clipSwitches/90s", switches);
console.log(JSON.stringify(globalThis.SW)); process.exit(0);
