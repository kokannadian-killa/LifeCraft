// LifeCraft map ravens (r8b): the flock that haunts the nearest rare+ chest. RENDER ONLY (no events, no loot logic).
// Flight: every bird flies its own closed centripetal Catmull-Rom loop (7 knots, varied radius + height) by arc length,
// at its own speed with a slow per-bird speed wobble, so a flock never syncs. Heading comes from the curve tangent;
// bank (roll) follows the turn rate (atan(v*omega/g), eased), pitch follows climb. Clips: flap while climbing or slow,
// glide while descending (hysteresis on vertical speed, plus short flap bursts on the level), bank_left / bank_right
// when the art has them and the bank is steep. Clip playback rate is tied to real speed (clip.speed_mps when frames.json
// gives one), so wingbeats / hops never slide. The view (front / 34 / side / back / below) is picked from the
// camera-relative heading with hysteresis (sprites25d opts.viewHyst). Birds take off from and land on perches near the
// chest: roof ridges (realm3d R.occ top), fence lines (R.fences) and dead trees (R.bbTrees); on a perch they idle, hop
// and caw. Clip names are aliased so ArtBot's coming set (flap, glide, bank_left, bank_right, takeoff, land, perch_idle,
// hop, caw) and the current raven atlas (fly, glide, take_off, land, perch_idle, peck) both work.
// Budget: one billboard draw per bird (no shadow), at most RCFG.max birds.
import { peek, makeBillboard } from "./sprites25d.js";

export const RCFG = {
  max: 3, speed: [3.3, 4.4], wobble: 0.12, rad: [2.1, 3.9], alt: [2.6, 4.8], knots: 7, hyst: 0.16,
  bankGain: 1.5, bankMax: 0.62, bankEase: 5, pitchGain: 0.55, climbOn: 0.35, sinkOn: -0.3, flapEvery: [2.6, 5.5], flapFor: [0.7, 1.4],
  refFly: 4.0, refGlide: 4.0, refHop: 0.7, perchR: 30, perchAfter: [7, 16], perchFor: [3.5, 7.5], landDecel: 2.6, touchV: 0.7,
  screenRollSign: 1, heightScale: 1.7
};
const CLIP = { flap: ["flap", "fly"], glide: ["glide", "fly"], takeoff: ["takeoff", "take_off", "flap", "fly"], land: ["land", "glide"],
  perch: ["perch_idle", "idle"], hop: ["hop", "peck", "perch_idle"], caw: ["caw", "perch_idle"], bankL: ["bank_left"], bankR: ["bank_right"] };
const TAU = Math.PI * 2, wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a)), lerp = (a, b, k) => a + (b - a) * k;
const rnd = (seed) => { let s = (seed * 2654435761) >>> 0 || 1; return () => { s ^= s << 13; s ^= s >>> 17; s ^= s << 5; return ((s >>> 0) % 100000) / 100000; }; };
const rng = (r, [a, b]) => a + (b - a) * r();

// ---- centripetal Catmull-Rom (alpha 0.5), closed or open, sampled into an arc-length table ----
function crPoint(p0, p1, p2, p3, t) {
  const d = (a, b) => Math.pow(Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]), 0.5) || 1e-4;
  const t1 = d(p0, p1), t2 = t1 + d(p1, p2), t3 = t2 + d(p2, p3), u = t1 + (t2 - t1) * t, o = [0, 0, 0];
  for (let i = 0; i < 3; i++) {
    const a1 = (t1 - u) / t1 * p0[i] + u / t1 * p1[i], a2 = (t2 - u) / (t2 - t1) * p1[i] + (u - t1) / (t2 - t1) * p2[i], a3 = (t3 - u) / (t3 - t2) * p2[i] + (u - t2) / (t3 - t2) * p3[i];
    const b1 = (t2 - u) / t2 * a1 + u / t2 * a2, b2 = (t3 - u) / (t3 - t1) * a2 + (u - t1) / (t3 - t1) * a3;
    o[i] = (t2 - u) / (t2 - t1) * b1 + (u - t1) / (t2 - t1) * b2;
  }
  return o;
}
export function makePath(knots, closed) {
  const n = knots.length, seg = closed ? n : n - 1, P = (i) => closed ? knots[((i % n) + n) % n] : knots[Math.max(0, Math.min(n - 1, i))];
  const ends = closed ? null : [[2 * knots[0][0] - knots[1][0], 2 * knots[0][1] - knots[1][1], 2 * knots[0][2] - knots[1][2]], [2 * knots[n - 1][0] - knots[n - 2][0], 2 * knots[n - 1][1] - knots[n - 2][1], 2 * knots[n - 1][2] - knots[n - 2][2]]];
  const K = (i) => !closed && i < 0 ? ends[0] : !closed && i > n - 1 ? ends[1] : P(i);
  const pts = [], per = 24;
  for (let s = 0; s < seg; s++) for (let j = 0; j < per; j++) pts.push(crPoint(K(s - 1), K(s), K(s + 1), K(s + 2), j / per));
  pts.push(closed ? pts[0].slice() : knots[n - 1].slice());
  const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1], pts[i][2] - pts[i - 1][2]));
  const len = L[L.length - 1];
  const at = (s) => { s = closed ? ((s % len) + len) % len : Math.max(0, Math.min(len, s)); let lo = 0, hi = L.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (L[m] <= s) lo = m; else hi = m; }
    const k = (s - L[lo]) / ((L[hi] - L[lo]) || 1), a = pts[lo], b = pts[hi];
    return { p: [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)], t: [b[0] - a[0], b[1] - a[1], b[2] - a[2]] }; };
  const nearest = (q) => { let bi = 0, bd = Infinity; for (let i = 0; i < pts.length; i++) { const d = Math.hypot(pts[i][0] - q[0], pts[i][1] - q[1]); if (d < bd) { bd = d; bi = i; } } return L[bi]; };
  return { len, at, nearest, closed };
}

// ---- perches near a point: roof ridges, fence lines, dead trees ----
export function perchesNear(R, x, y, r = RCFG.perchR) {
  const out = [], r2 = r * r, ok = (px, py) => (px - x) ** 2 + (py - y) ** 2 < r2 && (px - x) ** 2 + (py - y) ** 2 > 4;
  for (const o of (R && R.occ) || []) { const px = o.tx != null ? o.tx : o.cx, py = o.ty != null ? o.ty : o.cy; if (o.top && o.top < 14 && ok(px, py)) out.push({ x: px, y: py, z: o.top, kind: "roof", hop: 0.6 }); }
  for (const pts of (R && R.fences) || []) for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], b = pts[i + 1], L = Math.hypot(b[0] - a[0], b[1] - a[1]);
    for (let s = 1.2; s < L - 0.6; s += 3.5) { const px = a[0] + (b[0] - a[0]) * s / L, py = a[1] + (b[1] - a[1]) * s / L; if (ok(px, py)) out.push({ x: px, y: py, z: 1.5, kind: "fence", dir: Math.atan2(b[1] - a[1], b[0] - a[0]), hop: 0.5 }); } }
  const T = R && R.bbTrees && R.bbTrees.userData.items;
  if (T) for (const it of T) { if (!/^dead_/.test(it.name) || !ok(it.x, it.y)) continue; const d = peek("trees", it.name); const h = d && (d.height || (d.meta && d.meta.height_m)); if (h) out.push({ x: it.x, y: it.y, z: h * (it.s || 1) * 0.78, kind: "tree", hop: 0, cam: 0.3 }); }
  return out;
}

// ---- the flock ----
export function makeFlock(R, world, centre, n, def, seed = 1, mk = makeBillboard) { // mk: injectable for tools/perf/ravens_sim.mjs
  const F = { birds: [], centre, perches: perchesNear(R, centre.x, centre.y), t: 0, used: new Set(), mk };
  for (let i = 0; i < n; i++) F.birds.push(makeBird(F, def, i, seed * 31 + i * 7.3, world));
  return F;
}
function loopPath(F, r, dir) {
  const k = [], n = RCFG.knots, a0 = r() * TAU, rr = () => rng(r, RCFG.rad), zz = () => rng(r, RCFG.alt);
  for (let i = 0; i < n; i++) { const a = a0 + dir * (i / n) * TAU + (r() - 0.5) * 0.45, rad = rr(); k.push([F.centre.x + Math.cos(a) * rad, F.centre.y + Math.sin(a) * rad, zz()]); }
  return makePath(k, true);
}
function makeBird(F, def, i, seed, world) {
  const r = rnd(Math.floor(seed * 1000) + 17), dir = r() < 0.75 ? 1 : -1;
  const b = F.mk(def, { i: i + 3, heightScale: RCFG.heightScale, shadow: false, clip: "glide", faceMirror: true, viewHyst: RCFG.hyst, puppet: { bob: 0, lean: 0 } });
  const B = { b, node: b.node, r, dir, loop: loopPath(F, r, dir), v0: rng(r, RCFG.speed), wob: r() * TAU, s: 0, mode: "loop", path: null, head: 0, yawR: 0, bank: 0, pitch: 0,
    flapT: rng(r, RCFG.flapEvery), flapLeft: 0, hold: 0, wing: "glide", clipName: "", perchAt: rng(r, RCFG.perchAfter) + i * 2.5, perch: null, perchLeft: 0, act: 0, pos: [0, 0, 0], vz: 0, v: 0, i };
  B.s = r() * B.loop.len; const p = B.loop.at(B.s).p; B.pos = p; b.node.position.set(p[0], p[1], p[2]); world.add(b.node);
  B.release = () => { if (B.perch) F.used.delete(B.perch); b.release(); };
  return B;
}
const clipOf = (b, k) => { for (const n of CLIP[k] || [k]) if (b.has(n)) return n; return null; };
function play(B, key, once) { const n = clipOf(B.b, key); if (!n) return false; if (B.clipName !== n) { B.b.play(n, once); B.clipName = n; } return true; }
const refSpeed = (B, key, dflt) => { const n = clipOf(B.b, key), c = n && B.b.def.meta.clips && B.b.def.meta.clips[n]; return (c && c.speed_mps) || dflt; };

function pickPerch(F, B) {
  const free = F.perches.filter((p) => !F.used.has(p)); if (!free.length) return null;
  free.sort((a, b) => Math.hypot(a.x - B.pos[0], a.y - B.pos[1]) - Math.hypot(b.x - B.pos[0], b.y - B.pos[1]));
  return free[Math.floor(B.r() * Math.min(3, free.length))];
}
function landPath(B, P, head) {
  const [x, y, z] = B.pos, fx = Math.cos(head), fy = Math.sin(head), ax = Math.atan2(y - P.y, x - P.x); // approach from the bird's side
  const k = [[x, y, z], [x + fx * 3, y + fy * 3, z - 0.2], [P.x + Math.cos(ax) * 3.2, P.y + Math.sin(ax) * 3.2, P.z + 1.4], [P.x + Math.cos(ax) * 0.9, P.y + Math.sin(ax) * 0.9, P.z + 0.35], [P.x, P.y, P.z]];
  return makePath(k, false);
}
function takeoffPath(B, P) {
  const away = B.head, s = B.loop.nearest([P.x + Math.cos(away) * 6, P.y + Math.sin(away) * 6]) + 3, q = B.loop.at(s).p;
  const k = [[P.x, P.y, P.z], [P.x + Math.cos(away) * 0.8, P.y + Math.sin(away) * 0.8, P.z + 0.7], [P.x + Math.cos(away) * 3, P.y + Math.sin(away) * 3, Math.max(P.z + 1.8, q[2] - 0.6)], q];
  B.joinS = s; return makePath(k, false);
}

// advance one bird. cam = {x, y, z} world metres
function tickBird(F, B, dt, cam, leaving) {
  const b = B.b; let pos, tan, v = B.v0 * (1 + RCFG.wobble * Math.sin(F.t * 0.37 + B.wob) + 0.05 * Math.sin(F.t * 1.3 + B.wob * 2));
  if (leaving && B.mode === "perched") { B.mode = "takeoff"; B.path = takeoffPath(B, B.perch); B.s = 0; play(B, "takeoff", true); }
  if (B.mode === "perched") {
    B.perchLeft -= dt; B.act -= dt; pos = B.pos;
    if (B.hopTo) { // hop along the ridge / fence: ground speed drives the hop clip rate
      const hx = B.hopTo[0] - pos[0], hy = B.hopTo[1] - pos[1], d = Math.hypot(hx, hy), hv = RCFG.refHop * 0.9;
      if (d < 0.02) { B.hopTo = null; play(B, "perch"); b.rate = 1; } else { const st = Math.min(d, hv * dt); pos[0] += hx / d * st; pos[1] += hy / d * st; B.head = Math.atan2(hy, hx); b.rate = hv / refSpeed(B, "hop", RCFG.refHop); pos[2] = B.perch.z + Math.sin(Math.min(1, 1 - d / (B.hopD || 1)) * Math.PI) * 0.08; }
    } else if (B.act <= 0) { const u = B.r(); B.act = 1.2 + B.r() * 2.2;
      if (u < 0.3 && B.perch.hop) { const a = (B.perch.dir != null ? B.perch.dir : B.r() * TAU) + (B.r() < 0.5 ? 0 : Math.PI), d = 0.2 + B.r() * B.perch.hop * 0.5; B.hopTo = [B.perch.x + Math.cos(a) * d, B.perch.y + Math.sin(a) * d]; B.hopD = Math.hypot(B.hopTo[0] - pos[0], B.hopTo[1] - pos[1]) || 1; play(B, "hop"); }
      else if (u < 0.55) { play(B, "caw", true); B.clipName = ""; b.rate = 1; }
      else { B.head += (B.r() - 0.5) * 1.6; play(B, "perch"); b.rate = 1; } }
    if (B.clipName === "" && b.done) play(B, "perch");
    if (B.perchLeft <= 0) { B.mode = "takeoff"; B.path = takeoffPath(B, B.perch); B.s = 0; play(B, "takeoff", true); b.rate = 1; }
    B.bank = lerp(B.bank, 0, Math.min(1, dt * 6)); B.pitch = 0; B.v = 0; B.vz = 0;
    finish(B, pos, cam, dt); return;
  }
  const path = B.mode === "loop" ? B.loop : B.path;
  if (B.mode === "land") { const rem = path.len - B.s; v = Math.max(RCFG.touchV, Math.min(v, Math.sqrt(2 * RCFG.landDecel * rem))); }
  if (B.mode === "takeoff") v *= Math.min(1, 0.45 + B.s / 3);
  B.s += v * dt; const A = path.at(B.s); pos = A.p; tan = A.t;
  const th = Math.hypot(tan[0], tan[1]) || 1e-6, head = Math.atan2(tan[1], tan[0]);
  const yr = wrap(head - B.head) / Math.max(dt, 1e-3); B.yawR = lerp(B.yawR, yr, Math.min(1, dt * 8)); B.head = head;
  const vz = v * tan[2] / Math.hypot(th, tan[2]); B.vz = lerp(B.vz, vz, Math.min(1, dt * 6)); B.v = v;
  const bankT = Math.max(-RCFG.bankMax, Math.min(RCFG.bankMax, Math.atan(v * B.yawR / 9.81) * RCFG.bankGain));
  B.bank = lerp(B.bank, bankT, Math.min(1, dt * RCFG.bankEase)); B.pitch = lerp(B.pitch, Math.atan2(B.vz, v) * RCFG.pitchGain, Math.min(1, dt * 4));
  // clip: flap climbing / slow, glide descending, bursts on the level; bank clips when steep (if drawn)
  if (B.mode === "loop" || B.mode === "toPerch") {
    B.flapT -= dt; if (B.flapT <= 0 && B.flapLeft <= 0) { B.flapLeft = rng(B.r, RCFG.flapFor); B.flapT = rng(B.r, RCFG.flapEvery); }
    B.flapLeft -= dt;
    // hysteresis: glide -> flap when climbing (vz > climbOn), slow or in a burst; flap -> glide only once level-or-sinking
    // (vz < 0.05), up to speed, the burst over, after a 0.6 s dwell and at the end of a wingbeat (no half-beat pop)
    B.hold -= dt; const wantFlap = B.vz > RCFG.climbOn || v < 2.4 || B.flapLeft > 0, canGlide = B.vz < 0.05 && v >= 2.6 && B.flapLeft <= 0;
    if (B.wing !== "flap" && wantFlap && B.hold <= 0) { B.wing = "flap"; B.hold = 0.6; }
    else if (B.wing === "flap" && canGlide && B.hold <= 0 && endOfBeat(b)) { B.wing = "glide"; B.hold = 0.6; }
    else if (B.wing !== "flap" && B.vz < RCFG.sinkOn) B.wing = "glide";
    const steep = Math.abs(B.bank) > 0.36 && B.wing === "glide" && clipOf(b, B.bank > 0 ? "bankL" : "bankR");
    if (steep) play(B, B.bank > 0 ? "bankL" : "bankR"); else play(B, B.wing);
    b.rate = B.wing === "flap" ? Math.max(0.6, Math.min(1.7, (0.55 + 0.45 * v / refSpeed(B, "flap", RCFG.refFly)) * (1 + Math.max(0, B.vz) * 0.25))) : Math.max(0.5, Math.min(1.5, v / refSpeed(B, "glide", RCFG.refGlide)));
  } else b.rate = Math.max(0.7, Math.min(1.5, v / refSpeed(B, B.mode === "land" ? "land" : "takeoff", RCFG.refFly)));
  // transitions
  if (B.mode === "loop" && !leaving) { B.perchAt -= dt; if (B.perchAt <= 0) { const P = pickPerch(F, B); B.perchAt = rng(B.r, RCFG.perchAfter); if (P) { F.used.add(P); B.perch = P; B.path = landPath(B, P, head); B.s = 0; B.mode = "toPerch"; } } }
  if (B.mode === "toPerch") { const rem = path.len - B.s, landT = clipDur(B, "land"); if (rem < Math.max(1.2, landT * Math.max(RCFG.touchV, v) * 0.75)) { B.mode = "land"; play(B, "land", true); } }
  if ((B.mode === "land" || B.mode === "toPerch") && B.s >= path.len - 1e-3) { B.mode = "perched"; B.pos = [B.perch.x, B.perch.y, B.perch.z]; B.perchLeft = rng(B.r, RCFG.perchFor); B.act = 0.6; B.clipName = ""; play(B, "perch"); b.rate = 1; finish(B, B.pos, cam, dt); return; }
  if (B.mode === "takeoff" && B.s >= path.len - 1e-3) { F.used.delete(B.perch); B.perch = null; B.mode = "loop"; B.s = B.joinS; }
  if (leaving) { pos = [pos[0], pos[1], pos[2] + (B.lift = (B.lift || 0) + dt * 3.5)]; }
  B.pos = pos; finish(B, pos, cam, dt);
}
const endOfBeat = (b) => { const c = b.clip; return !c || c.count < 2 || b.index() - c.start >= c.count - 1; };
const clipDur = (B, k) => { const n = clipOf(B.b, k), c = n && B.b.def.meta.clips[n]; return c ? c.count / (c.fps || 8) : 0.6; };
function finish(B, pos, cam, dt) {
  const b = B.b; let x = pos[0], y = pos[1];
  if (B.mode === "perched" && B.perch && B.perch.cam && cam) { const a = Math.atan2(cam.y - y, cam.x - x); x += Math.cos(a) * B.perch.cam; y += Math.sin(a) * B.perch.cam; } // in front of a tree billboard
  b.node.position.set(x, y, pos[2]); b.face = B.head; b.update(dt, cam);
  // screen roll: bank reads as a roll when seen from behind / ahead (cos rel), climb as a pitch when seen side-on (sin rel)
  if (cam) { const rel = wrap(B.head - Math.atan2(cam.y - y, cam.x - x)); const roll = RCFG.screenRollSign * (-B.bank * Math.cos(rel) * (clipOf(b, B.bank > 0 ? "bankL" : "bankR") ? 0.4 : 1) + B.pitch * Math.sin(rel));
    const hc = (b.figureHeight || 0.45) * RCFG.heightScale * 0.45; b.tilt.rotation.y = roll; b.tilt.position.set(-hc * Math.sin(roll), 0, hc - hc * Math.cos(roll)); B.roll = roll; B.rel = rel; }
}
export function tickFlock(F, dt, cam, leaving) { F.t += dt; for (const B of F.birds) tickBird(F, B, dt, cam, leaving); }
export function releaseFlock(F) { for (const B of F.birds) B.release(); F.birds.length = 0; }
