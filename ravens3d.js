// LifeCraft map ravens (r9: ArtBot raven v65g). The flock that haunts the nearest rare+ chest. RENDER ONLY (no events, no loot logic).
// Flight: every bird flies its own closed centripetal Catmull-Rom loop (7 knots, varied radius + height) by arc length,
// at its own speed with a slow per-bird speed wobble, so a flock never syncs. Heading comes from the curve tangent;
// bank (roll) follows the turn rate (atan(v*omega/g), eased), pitch follows climb.
// v65 art (assets/sprites/ravens/raven_v65, spec docs/handoffs/artbot-2026-10-23-raven-v65.md):
//  - every clip is drawn at its own clips[c].cell_m (flight 1.24 m, perch_idle .58, hop .80, caw .66) with its own per-view
//    pivot_px (body centre in flight, the measured perch contact when perched): sprites25d opts.clipFit, so no size jumps;
//  - views front / 34 / side / back (+ below only when the camera is > 60 deg under a flying bird), with hysteresis;
//    115-150 deg uses side (there is no rear 3/4 art); side / 34 art faces left and is mirrored for the other side;
//  - bank_left / bank_right (32 deg rendered roll) when the bank is steep (hysteresis), phase-locked to glide (same 8@8),
//    and swapped when the view is mirrored (a mirrored left bank reads as a right bank). Screen roll tops the art up to the
//    simulated bank (bank - art roll), so roll is continuous across the glide <-> bank switch;
//  - flap <-> glide only on matching frames (wings level: flap 3 / 13 <-> the closest glide frame per view, measured offline);
//  - takeoff / land move the sprite along clips[c].root_offset_m (body centre relative to the perch contact, interpolated),
//    at clip speed (rate 1), so the art and the path never slide: land starts from the end of the approach path, ends on
//    perch_idle frame 0; takeoff starts on perch_idle frame 0 and chains into flap frame 0 on the climb-out path;
//  - on a perch: perch_idle loops; caw / hop / takeoff start only on the idle loop seam (frame 0); hop moves (and turns)
//    the bird only while its feet are off the perch (hop frames 3-7), so the feet never slide.
// Budget: one billboard draw per bird (no shadow), at most RCFG.max birds.
import { peek, makeBillboard, sprites } from "./sprites25d.js";

export const RCFG = {
  max: 3, speed: [3.3, 4.4], wobble: 0.12, rad: [2.4, 4.2], alt: [2.8, 5.0], knots: 7, hyst: 0.14,
  bankGain: 1.5, bankMax: 0.62, bankEase: 5, pitchGain: 0.55, pitchMax: 0.2, turnR: 2.6, maxYaw: 4.5, colorLift: 1.5, climbOn: 0.35, sinkOn: -0.3, flapEvery: [2.6, 5.5], flapFor: [0.9, 1.6],
  refFly: 4.0, refGlide: 4.0, perchR: 30, perchAfter: [7, 16], perchFor: [4, 8], landDecel: 2.2, landV: 1.1, touchV: 0.7,
  artRoll: 0.585, trueRoll: [0.3, 1.4], rim: 0.22, rimCol: [0.32, 0.38, 0.55], rimFlat: 0.08, perchDistM: 8, perchOffW: 3, perchTop: 2, artRollV: { front: { bank_left: 0.576, bank_right: -0.579 }, "34": { bank_left: 0.558, bank_right: -0.924 }, back: { bank_left: -0.594, bank_right: 0.594 } }, anchorCam: 0.3, bankArtMirrored: true, bankOn: 0.34, bankOff: 0.24, rollGain: 1, screenRollSign: 1, heightScale: 1.25,
  hopDist: [0.12, 0.3], hopTurn: 0.9, belowEl: [1.05, 0.92], actPlan: null, perchPick: null, camKeep: 6, camKeepR: 12, perchCamMin: 7, keepFade: 8, keepFloor: 1.2,
  occR: 45, occPad: 0.3, occTop: 6, occW: 2.5, climbBend: 0.6, climbBendW: 1.5, acrossD: 5, acrossW: 1.5, bendMax: 0.9, xfade: 0.12, defringe: 0.55, settleRel: [1.0, 2.2], offW: 0.5, scrX: 0.85, scrY: 0.8
};
// v65 view bands (|angle| between heading and camera): front <= 30, 34 30-70, side 70-150, back > 150 deg
export const BANDS = [["front", 0.52], ["34", 1.22], ["side", 2.62], ["back", 9]];
// flap <-> glide seams (offline alpha-IoU of tools/perf/ravens_seams.py): exit flap on frame 3 / 13 into the glide frame
// that matches best in that view; enter flap from glide frame g on F_IN[view][g].
const F_OUT = { side: { 3: 4, 4: 4, 13: 7, 14: 6 }, "34": { 3: 1, 13: 5 }, front: { 3: 1, 13: 5 }, back: { 3: 3, 4: 7, 13: 7 }, below: { 3: 5, 4: 5, 13: 5, 14: 5 } };
const F_IN = { side: [14, 14, 14, 14, 14, 14, 14, 14], "34": [3, 3, 3, 3, 3, 13, 13, 13], front: [13, 3, 3, 13, 13, 13, 13, 13], back: [13, 13, 13, 13, 13, 4, 4, 4], below: [3, 3, 3, 3, 3, 3, 3, 3] };
const HOP_AIR = [3, 8]; // hop frames whose feet leave the perch (measured: contact lifts on 3, peaks on 5, back down on 8)
const CLIP = { flap: ["flap", "fly"], glide: ["glide", "fly"], takeoff: ["takeoff", "take_off", "flap", "fly"], land: ["land", "glide"],
  perch: ["perch_idle", "idle"], hop: ["hop", "peck", "perch_idle"], caw: ["caw", "perch_idle"], bankL: ["bank_left"], bankR: ["bank_right"] };
const TAU = Math.PI * 2, wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a)), lerp = (a, b, k) => a + (b - a) * k, clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const rnd = (seed) => { let s = (seed * 2654435761) >>> 0 || 1; return () => { s ^= s << 13; s ^= s >>> 17; s ^= s << 5; return ((s >>> 0) % 100000) / 100000; }; };
const rng = (r, [a, b]) => a + (b - a) * r();
const smooth = (x) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };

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
// the billboard card a perch belongs to (for optional perch_px anchors): nearest building item to the footprint centre
function cardOf(g, items, x, y, r) { if (!g || !items) return null; let best = null, bd = r * r;
  for (const it of items) { const d = (it.x - x) ** 2 + (it.y - y) ** 2; if (d < bd) { bd = d; best = it; } } return best ? { g, it: best } : null; }
// anchor snap: the card's perch_px anchors for the view the camera sees now, pulled RCFG.anchorCam toward the camera so the
// bird sorts in front of its own card. ai (+ key): keep that anchor while the card shows the same view; else the anchor
// nearest (x, y, z). Returns null when the art has no perch_px (fallback contact), { none: true } when this view lists [].
export function anchorFor(P, cam, x, y, z, ai, key) {
  const c = P && P.card, f = c && c.g && c.g.userData && c.g.userData.anchorsOf; if (!f || !cam) return null;
  const A = f(c.it, cam.x, cam.y); if (!A) return null; const pts = A.pts; if (!pts.length) return { none: true, key: A.key };
  let i = ai != null && key === A.key && ai < pts.length ? ai : -1;
  if (i < 0) { let bd = Infinity; pts.forEach((q, k) => { const d = (q[0] - x) ** 2 + (q[1] - y) ** 2 + (q[2] - z) ** 2; if (d < bd) { bd = d; i = k; } }); if (i < 0) i = 0; } // NaN start point (no z): first anchor
  const q = pts[i], dx = cam.x - q[0], dy = cam.y - q[1], dz = (cam.z || 0) - q[2], L = Math.hypot(dx, dy, dz) || 1, k = RCFG.anchorCam / L; // along the camera ray: the feet stay exactly on the painted branch on screen
  return { x: q[0] + dx * k, y: q[1] + dy * k, z: q[2] + dz * k, ai: i, key: A.key };
}
// where a bird actually stands on perch P (shoot tools probe exactly this point)
export function perchContact(P, cam) { const T = landTarget({ pos: [P.x, P.y, P.z] }, P, cam); return [T.x, T.y, T.z]; }
export function perchesNear(R, x, y, r = RCFG.perchR) {
  const out = [], r2 = r * r, ok = (px, py) => (px - x) ** 2 + (py - y) ** 2 < r2 && (px - x) ** 2 + (py - y) ** 2 > 4;
  const HI = R && R.bbHouses && R.bbHouses.userData.items;
  for (const o of (R && R.occ) || []) { const px = o.tx != null ? o.tx : o.cx, py = o.ty != null ? o.ty : o.cy; if (o.top && o.top < 14 && ok(px, py)) out.push({ x: px, y: py, z: o.top, kind: "roof", hop: 0.6, cam: 0.45, card: cardOf(R.bbHouses, HI, o.cx, o.cy, Math.max(2, (o.rad || 0) * 0.6)) }); /* cam: sit just in front of the billboard card (it stands at the footprint centre), like trees */ }
  for (const pts of (R && R.fences) || []) for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], b = pts[i + 1], L = Math.hypot(b[0] - a[0], b[1] - a[1]);
    for (let s = 1.2; s < L - 0.6; s += 3.5) { const px = a[0] + (b[0] - a[0]) * s / L, py = a[1] + (b[1] - a[1]) * s / L; if (ok(px, py)) out.push({ x: px, y: py, z: 1.5, kind: "fence", dir: Math.atan2(b[1] - a[1], b[0] - a[0]), hop: 0.5 }); } }
  const T = R && R.bbTrees && R.bbTrees.userData.items;
  if (T) for (const it of T) { if (!/^dead_/.test(it.name) || !ok(it.x, it.y)) continue; const d = peek("trees", it.name); const h = d && (d.height || (d.meta && d.meta.height_m)); if (h) out.push({ x: it.x, y: it.y, z: h * (it.s || 1) * 0.78, kind: "tree", hop: 0, cam: 0.3, card: { g: R.bbTrees, it } }); }
  return out;
}

// ---- the flock ----
export function makeFlock(R, world, centre, n, def, seed = 1, mk = makeBillboard) { // mk: injectable for tools/perf/ravens_sim.mjs
  const F = { birds: [], centre, perches: perchesNear(R, centre.x, centre.y), occ: occList(R, centre), t: 0, used: new Set(), mk, R };
  for (let i = 0; i < n; i++) F.birds.push(makeBird(F, def, i, seed * 31 + i * 7.3, world));
  return F;
}
function loopPath(F, r, dir) {
  const k = [], n = RCFG.knots, a0 = r() * TAU, rr = () => rng(r, RCFG.rad), zz = () => rng(r, RCFG.alt);
  // r9: radius varies smoothly round the loop (a random radius per knot made sub-metre kinks -> yaw spikes / bank flicker)
  const [r0, r1] = RCFG.rad, rm = (r0 + r1) / 2, ra = (r1 - r0) / 2 * (0.5 + 0.5 * r()), ph = r() * TAU, [z0, z1] = RCFG.alt, zm = (z0 + z1) / 2, za = (z1 - z0) / 2, zph = r() * TAU;
  for (let i = 0; i < n; i++) { const u = i / n, a = a0 + dir * u * TAU + (r() - 0.5) * 0.12, rad = rm + ra * Math.sin(2 * u * TAU + ph); k.push([F.centre.x + Math.cos(a) * rad, F.centre.y + Math.sin(a) * rad, zm + za * Math.sin(u * TAU + zph)]); }
  return makePath(k, true);
}
// night readability: black feathers on a dark map read as a hole. A faint cool rim on the sprite's silhouette edges (where the
// camera-space normal map turns away from the viewer, a little more on top edges - sky light), added as emissive so it does not
// depend on the scene lights; without a normal map (lowGPU) a small flat lift. Strength RCFG.rim x darkness (fog luminance),
// one shared uniform, one shared program (customProgramCacheKey) - no extra draw calls or textures.
export const RIM = { value: 0 };
function rimHook(m) {
  if (!m.isMeshLambertMaterial) return;
  const c = RCFG.rimCol.map((v) => v.toFixed(3)).join(", ");
  m.onBeforeCompile = (sh) => { sh.uniforms.uRim = RIM;
    sh.fragmentShader = sh.fragmentShader.replace("void main() {", "uniform float uRim;\nvoid main() {").replace("#include <emissivemap_fragment>", `#include <emissivemap_fragment>
  float aIn = smoothstep(0.4, 0.95, diffuseColor.a); diffuseColor.rgb *= mix(${RCFG.defringe.toFixed(3)}, 1.0, aIn);
#ifdef USE_NORMALMAP
  { float e = 1.0 - abs(normal.z); totalEmissiveRadiance += vec3(${c}) * (e * e * e * (0.6 + 0.4 * max(normal.y, 0.0))) * uRim * aIn; }
#else
  totalEmissiveRadiance += vec3(${c}) * ${RCFG.rimFlat.toFixed(3)} * uRim;
#endif`); };
  m.customProgramCacheKey = () => "ravenRim";
}
function makeBird(F, def, i, seed, world) {
  const r = rnd(Math.floor(seed * 1000) + 17), dir = r() < 0.75 ? 1 : -1;
  const b = F.mk(def, { i: i + 3, heightScale: RCFG.heightScale, shadow: false, clip: "glide", faceMirror: true, viewHyst: RCFG.hyst, viewBands: BANDS,
    belowEl: RCFG.belowEl, clipFit: true, xfade: RCFG.xfade, colorLift: RCFG.colorLift, matHook: rimHook, noNormal: !!(sprites && sprites.lowGPU), puppet: { bob: 0, lean: 0 } });
  const B = { b, node: b.node, r, dir, loop: loopPath(F, r, dir), v0: rng(r, RCFG.speed), wob: r() * TAU, s: 0, mode: "loop", path: null, head: 0, yawR: 0, bank: 0, pitch: 0,
    flapT: rng(r, RCFG.flapEvery), flapLeft: 0, hold: 0, wing: "glide", bankSide: 0, clipName: "", perchAt: rng(r, RCFG.perchAfter) + i * 2.5, perch: null, perchLeft: 0,
    pos: [0, 0, 0], vz: 0, v: 0, i, cyc: 0, act: null };
  B.s = r() * B.loop.len; const p = B.loop.at(B.s).p; B.pos = p; b.node.position.set(p[0], p[1], p[2]); world.add(b.node);
  { const t0 = B.loop.at(0).t; B.head = Math.atan2(t0[1], t0[0]); } // start facing along the loop
  B.release = () => { if (B.perch) F.used.delete(B.perch); b.release(); };
  return B;
}
const clipOf = (b, k) => { for (const n of CLIP[k] || [k]) if (b.has(n)) return n; return null; };
const clipMeta = (B, n) => (n && B.b.clip && B.b.def && (cv(B).clips || {})[n]) || null;
const cv = (B) => { const d = B.b.def, v = B.b.view, s = (d.views && d.views[v]) || d.sheet; return s.meta; };
// play a clip; frame: start on that frame (keeps phase when switching between same-length loops)
function play(B, key, once, frame) {
  const n = clipOf(B.b, key); if (!n) return false;
  if (B.clipName !== n || frame != null) { B.b.play(n, once); B.clipName = n; const c = B.b.clip; if (frame != null && c) B.b.t = (frame + 0.001) / (c.fps || 8); }
  return true;
}
const frameOf = (B) => { const c = B.b.clip; return c ? B.b.index() - c.start : 0; };
const vkey = (B) => (B.b.view && F_IN[B.b.view] ? B.b.view : "side");
const refSpeed = (B, key, dflt) => { const n = clipOf(B.b, key), c = clipMeta(B, n); return (c && c.speed_mps) || dflt; };
// root_offset_m of takeoff / land at clip time t (Catmull-Rom between frames: smooth, still passes every rendered frame)
function rootAt(B, t) {
  const c = B.b.clip, ro = c && c.root_offset_m; if (!ro || !ro.length) return null;
  const f = Math.max(0, Math.min(ro.length - 1, t * (c.fps || 12))), i = Math.floor(f), u = f - i, P = (k) => ro[Math.max(0, Math.min(ro.length - 1, k))];
  const p0 = P(i - 1), p1 = P(i), p2 = P(i + 1), p3 = P(i + 2), o = [0, 0, 0];
  for (let k = 0; k < 3; k++) o[k] = 0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * u + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * u * u + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * u * u * u);
  return o;
}
const offsetAt = (P, head, o) => [P.x + Math.cos(head) * o[0] - Math.sin(head) * o[1], P.y + Math.sin(head) * o[0] + Math.cos(head) * o[1], P.z + o[2]];
// takeoff / land root motion never carries the bird deeper (away from the camera) than its perch contact, which sits
// anchorCam in front of its card: the part of the offset along the camera's line of sight is dropped (that part barely moves
// the bird on screen, only ~1-7 % in size), so the art never slides behind its own tree / roof card (r9 full2 takeoff 72-80 %).
function frontOf(p, T, cam) { if (!cam || !T) return p; const dx = T.x - cam.x, dy = T.y - cam.y, L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L, k = (p[0] - T.x) * ux + (p[1] - T.y) * uy;
  return k > 0 ? [p[0] - ux * k, p[1] - uy * k, p[2]] : p; }
// the two headings across the camera's line of sight at (x, y): a perched / landing / departing raven moving across the view
const across = (cam, x, y) => { const a = Math.atan2(y - cam.y, x - cam.x); return [wrap(a + Math.PI / 2), wrap(a - Math.PI / 2)]; };
// first / last root_offset of a clip (any view: they are identical in every view)
function rootEnd(B, key, last) { const n = clipOf(B.b, key), d = B.b.def, sh = (d.views && (d.views.side || d.views.front)) || d.sheet, c = n && sh.meta.clips[n], ro = c && c.root_offset_m; return ro && ro.length ? ro[last ? ro.length - 1 : 0] : null; }

function perchOk(P, cam, cards) { if (!cam) return true; // never land within camKeep of the player's camera; skip views whose art lists no perch
  const c = perchContact(P, cam); if (Math.hypot(c[0] - cam.x, c[1] - cam.y, c[2] - (cam.z || 0)) < RCFG.perchCamMin) return false;
  const A = anchorFor(P, cam, c[0], c[1], c[2]); if (A && A.none) return false;
  return !cards || !cards.some((C) => behindCard([c[0], c[1], c[2] + 0.25], cam, C, 0.1)); } // a perch hidden behind a tree / house card from here
function pickPerch(F, B) {
  const cards = cardsFor(F, B.cam), free = F.perches.filter((p) => !F.used.has(p) && perchOk(p, B.cam, cards)); if (!free.length) return null;
  if (RCFG.perchPick) { const p = RCFG.perchPick(free, B); if (p === false) return null; if (p) return p; } // test / shot hook (false = not now, keep circling)
  // nearest to the bird, and (with the camera's look point) near the view centre: a perch at the screen edge reads as a raven
  // sitting half off-screen / under the HUD (r9 full: perched ingame_off). Score = metres / perchDistM + perchOffW * ray angle
  // off the view centre (3D, camera -> perch vs camera -> look point); random among the best perchTop.
  const C = B.cam, M = C && C.me, ray = (x, y, z) => { const dx = x - C.x, dy = y - C.y, dz = z - C.z, l = Math.hypot(dx, dy, dz) || 1; return [dx / l, dy / l, dz / l]; };
  const v0 = M ? ray(M[0], M[1], M[2] || 0) : null, off = (p) => { if (!v0) return 0; const v = ray(p.x, p.y, p.z); return Math.acos(Math.max(-1, Math.min(1, v[0] * v0[0] + v[1] * v0[1] + v[2] * v0[2]))); };
  // with the real projection: |ndc| (the player is not at the screen centre - realm3d setViewOffset), ~0.6 rad per unit
  const offN = (p) => { const n = ndcOf(C, p.x, p.y, p.z); return n ? Math.hypot(n[0], n[1] * 0.8) * 0.6 : 2; };
  const sc = (p) => Math.hypot(p.x - B.pos[0], p.y - B.pos[1]) / RCFG.perchDistM + RCFG.perchOffW * (C && C.P ? offN(p) : off(p));
  free.sort((a, b) => sc(a) - sc(b));
  return free[Math.floor(B.r() * Math.min(v0 ? RCFG.perchTop : 3, free.length))];
}
// landing target: the perch contact (pushed toward the camera in front of a tree billboard, once) + the landing heading
function landTarget(B, P, cam) {
  let x = P.x, y = P.y, z = P.z; if (P.cam && cam) { const a = Math.atan2(cam.y - y, cam.x - x); x += Math.cos(a) * P.cam; y += Math.sin(a) * P.cam; }
  let A = anchorFor(P, cam, x, y, z); if (A && A.none) A = null; else if (A) { x = A.x; y = A.y; z = A.z; } // art anchor (perch_px) on the visible view wins
  let h = Math.atan2(y - B.pos[1], x - B.pos[0]); // fly straight in
  if (P.dir != null) { const d = P.dir, e = wrap(h - d) > Math.PI / 2 || wrap(h - d) < -Math.PI / 2 ? d + Math.PI : d; h = wrap(e); } // land along the fence line
  return { x, y, z, head: h, dir: P.dir, hop: A ? 0 : P.hop, kind: P.kind, ai: A ? A.ai : null, akey: A ? A.key : null };
}
// knots that turn from heading h toward (tx, ty) on arcs of radius R (<= 0.7 rad per knot): no hairpin / instant 180 when
// the goal is behind the bird. Returns the knots and the exit point / heading.
function arcTo(x, y, z, h, tx, ty, tz, R) {
  const k = [];
  for (let i = 0; i < 12; i++) { const d = wrap(Math.atan2(ty - y, tx - x) - h), D = Math.hypot(tx - x, ty - y); if (Math.abs(d) < 0.35) break;
    if (D < 2.2 * R) { if (i > 8) break; x += Math.cos(h) * R; y += Math.sin(h) * R; k.push([x, y, z]); continue; } // goal inside the turn circle: fly on first
    const st = Math.sign(d) * Math.min(Math.abs(d), 0.7), hm = h + st / 2, L = 2 * R * Math.sin(Math.abs(st) / 2);
    x += Math.cos(hm) * L; y += Math.sin(hm) * L; h = wrap(h + st); z += (tz - z) * 0.2; k.push([x, y, z]); }
  return { k, x, y, z, h };
}
// worst horizontal turn rate of a path (rad per metre, sampled every 0.25 m; the last `skip` metres ignored)
function pathBend(P, skip = 0) {
  let w = 0, ph = null; for (let d = 0; d <= P.len - skip; d += 0.25) { const t = P.at(d).t, l = Math.hypot(t[0], t[1]); if (l < 1e-4) continue; const h = Math.atan2(t[1], t[0]);
    if (ph != null) w = Math.max(w, Math.abs(wrap(h - ph)) / 0.25); ph = h; }
  return w;
}
// closest approach of a path to the player's camera (3D, sampled every 0.5 m); Infinity without a camera
function camGap(P, cam) { if (!cam) return Infinity; let g = Infinity; for (let d = 0; d <= P.len; d += 0.5) { const p = P.at(d).p; g = Math.min(g, Math.hypot(p[0] - cam.x, p[1] - cam.y, p[2] - (cam.z || 0))); } return g; }
// camera keep-out warp for free flight: drawn distance f(d) = d + w*c*(K - d)^2 inside K = camKeepR, c = camKeep / K^2, so
// f(0) = camKeep (nothing is ever drawn closer than camKeep at w = 1), f(K) = K with f'(K) = 1 (no seam), and f' >= 0 for
// K >= 2 camKeep (monotonic: the warped flight path never folds). Never pushed below keepFloor (m). The flight branch takes heading and
// speed from the WARPED path, so the drawn bird flies along what is drawn (no sideslip, constant drawn speed).
function camEase(p, cam, w) {
  if (!cam) return p; const dx = p[0] - cam.x, dy = p[1] - cam.y, dz = p[2] - (cam.z || 0), d = Math.hypot(dx, dy, dz) || 1e-3, K = Math.max(RCFG.camKeepR, 2 * RCFG.camKeep);
  if (d >= K) return p; const push = w * RCFG.camKeep / (K * K) * (K - d) * (K - d);
  return [p[0] + dx / d * push, p[1] + dy / d * push, Math.max(Math.min(p[2], RCFG.keepFloor), p[2] + dz / d * push)]; // never pushed into the ground
}
// keep-out weight along a flight path (loop 1; approach fades over its last keepFade m, climb-out over its first, smoothstep) and the drawn
// (warped) view of a path, for scoring candidate paths by what will actually be drawn
const keepW = (mode, len, d) => { const f = RCFG.keepFade, u = mode === "loop" ? 1 : mode === "toPerch" ? clamp((len - d) / f, 0, 1) : mode === "climb" ? clamp(d / f, 0, 1) : 0; return u * u * (3 - 2 * u); };
function drawnPath(P, cam, mode) { if (!cam || camGap(P, cam) > Math.max(RCFG.camKeepR, 2 * RCFG.camKeep)) return P; const at = (d) => { const a = camEase(P.at(d - 0.15).p, cam, keepW(mode, P.len, d - 0.15)), c = camEase(P.at(d + 0.15).p, cam, keepW(mode, P.len, d + 0.15));
  return { p: camEase(P.at(d).p, cam, keepW(mode, P.len, d)), t: [c[0] - a[0], c[1] - a[1], c[2] - a[2]] }; }; return { len: P.len, at }; }
const camPen = (P, cam) => Math.max(0, RCFG.camKeep - camGap(P, cam)) * 4;
// ---- occlusion: tree / building billboard cards between the player's camera and a flight path (r9 full2: the climb-out
// went behind the perch tree's own card, 2-25 % of the bird visible for 4 frames). Cards are the trees / houses within
// occR of the flock centre; each is the cell rect the camera sees now (buildings25d cardRect: view, mirror, scale).
function occList(R, c) { const out = [], r2 = RCFG.occR * RCFG.occR;
  for (const g of [R && R.bbTrees, R && R.bbHouses]) { const items = g && g.userData && g.userData.items; if (!items || !g.userData.cardOf) continue;
    for (const it of items) if ((it.x - c.x) ** 2 + (it.y - c.y) ** 2 < r2) out.push({ g, it }); }
  return out; }
function cardsFor(F, cam) { const out = []; if (!cam || !F || !F.occ) return out; for (const o of F.occ) { const r = o.g.userData.cardOf(o.it, cam.x, cam.y); if (r) out.push(r); } return out; }
// p (world-group m) is behind card C as seen from cam: further than the card plane and inside its rect (+ pad for the bird's size)
export function behindCard(p, cam, C, pad = RCFG.occPad) {
  const dx = C.x - cam.x, dy = C.y - cam.y, dc = Math.hypot(dx, dy) || 1e-3, ux = dx / dc, uy = dy / dc, px = p[0] - cam.x, py = p[1] - cam.y, dp = px * ux + py * uy;
  if (dp <= dc + 0.02) return false; const s = dc / dp, L = (cam.x + px * s - C.x) * C.ax + (cam.y + py * s - C.y) * C.ay, cz = cam.z || 0, z = cz + (p[2] - cz) * s;
  return L > C.l0 - pad && L < C.l1 + pad && z > C.z0 - pad && z < C.z1 + pad;
}
// metres of a (drawn) path hidden behind any card (sampled every 0.5 m)
function occLen(P, cam, cards) { if (!cam || !cards.length) return 0; let n = 0;
  for (let d = 0; d <= P.len; d += 0.5) { const p = P.at(d).p; for (const C of cards) if (behindCard(p, cam, C)) { n++; break; } } return n * 0.5; }
// keep the smoothest candidate; the best few are re-scored with the occlusion penalty (cheap: only those get the card test)
// in-game screen position: cam.P = the map camera's projection x view x world-group matrix (16, column-major, juice3d) ->
// [ndc x, ndc y] or null behind the camera. No matrix -> null (callers skip the screen terms)
export function ndcOf(cam, x, y, z) { const P = cam && cam.P; if (!P) return null; const w = P[3] * x + P[7] * y + P[11] * z + P[15]; if (w <= 1e-6) return null;
  return [(P[0] * x + P[4] * y + P[8] * z + P[12]) / w, (P[1] * x + P[5] * y + P[9] * z + P[13]) / w]; }
const offScreen = (cam, p) => { const n = ndcOf(cam, p[0], p[1], p[2]); return !n || Math.abs(n[0]) > RCFG.scrX || Math.abs(n[1]) > RCFG.scrY; };
// metres of a (drawn) path outside the in-game view (inset scrX / scrY: the HUD and the edge), sampled every 0.5 m
function offLen(P, cam) { if (!cam || !cam.P) return 0; let n = 0; for (let d = 0; d <= P.len; d += 0.5) if (offScreen(cam, P.at(d).p)) n++; return n * 0.5; }
// keep the smoothest candidate: every one is re-scored by metres off the in-game screen (cheap), the best few of each start
// variant then also by metres hidden behind tree / house cards
function pickBest(cands, cam, F) { const scr = !!(cam && cam.P); if (scr) for (const c of cands) { c.off = offLen(c.D, cam); c.w1 = c.w + c.off * RCFG.offW; } else for (const c of cands) c.w1 = c.w;
  cands.sort((a, b) => a.w1 - b.w1); const cards = cardsFor(F, cam); if (!cards.length) return cands[0];
  const top = [], per = new Map(); for (const c of cands) { const k = c.g || 0, n = per.get(k) || 0; if (n < RCFG.occTop) { per.set(k, n + 1); top.push(c); } } // the best few of each start variant
  let best = null; for (const c of top) { c.occ = occLen(c.D, cam, cards); c.w2 = c.w1 + c.occ * RCFG.occW; if (!best || c.w2 < best.w2) best = c; } return best; }
// detour knot: the point of segment a->b nearest the camera, pushed out sideways to camKeep + 2 m (side picks the way round)
function viaPoint(a, b, cam, side) {
  const dx = b[0] - a[0], dy = b[1] - a[1], L2 = dx * dx + dy * dy || 1, t = Math.max(0, Math.min(1, ((cam.x - a[0]) * dx + (cam.y - a[1]) * dy) / L2));
  const px = a[0] + dx * t, py = a[1] + dy * t, pz = a[2] + (b[2] - a[2]) * t, L = Math.sqrt(L2), nx = -dy / L * side, ny = dx / L * side, r = RCFG.camKeep + 2;
  return [cam.x + nx * r, cam.y + ny * r, pz];
}
// arc-turn through optional detour knots, then on to the goal; returns knots and the exit state
function arcVia(x, y, z, h, vias, tx, ty, tz, R) {
  const k = []; for (const v of vias) { const A = arcTo(x, y, z, h, v[0], v[1], v[2], R); k.push(...A.k); const l = A.k.length ? A.k[A.k.length - 1] : [x, y, z]; h = Math.atan2(v[1] - l[1], v[0] - l[0]); k.push(v); [x, y, z] = v; }
  const A = arcTo(x, y, z, h, tx, ty, tz, R); k.push(...A.k); return { k, x: A.x, y: A.y, z: A.z, h: A.h };
}
function landKnots(B, T, R, lead, side, acr) {
  const [x, y, z] = B.pos, hx = Math.cos(B.head), hy = Math.sin(B.head), p1 = [x + hx * lead, y + hy * lead, z - 0.1];
  const vias = side && B.cam ? [viaPoint(p1, [T.x, T.y, T.z + 1.2], B.cam, side)] : [];
  if (acr != null && B.cam) { const h = across(B.cam, T.x, T.y)[acr], d = RCFG.acrossD; vias.push([T.x - Math.cos(h) * d, T.y - Math.sin(h) * d, T.z + 1.6]); } // final leg across the view
  const A = arcVia(p1[0], p1[1], p1[2], B.head, vias, T.x, T.y, T.z + 1.2, R), c = A.k.length ? A.k[A.k.length - 1] : p1;
  // fly straight in from the end of the turn (fences / ridges too: a raven lands across a rail; hops then run along it)
  const head = Math.atan2(T.y - c[1], T.x - c[0]), o0 = rootEnd(B, "land", false) || [-0.8, 0, 0.5], S = frontOf(offsetAt(T, head, o0), T, B.cam), fx = Math.cos(head), fy = Math.sin(head);
  const D = Math.hypot(S[0] - c[0], S[1] - c[1]), a1 = Math.min(5, D * 0.6), a2 = Math.min(1.8, D * 0.3);
  return { head, k: [[x, y, z], p1, ...A.k, [S[0] - fx * a1, S[1] - fy * a1, S[2] + 1.1 * a1 / 5], [S[0] - fx * a2, S[1] - fy * a2, S[2] + 0.35 * a2 / 1.8], S] };
}
// approach: a few turn radii / lead-ins (and, near the player's camera, detours either side); keep the smoothest path
// that stays camKeep clear of the camera (a raven never flies through the lens)
function landPath(B, T, F) {
  const cands = [];
  for (const side of [0, 1, -1]) { if (side && cands.length && cands.some((c) => c.gap >= RCFG.camKeep - 0.05)) break;
    for (const acr of [null, 0, 1]) for (const R of [RCFG.turnR, RCFG.turnR * 1.4, RCFG.turnR * 0.75]) for (const lead of [2, 3.5]) {
      const c = landKnots(B, T, R, lead, side, acr), P = makePath(c.k, false), D = drawnPath(P, B.cam, "toPerch");
      // + depth: landing (and so the takeoff, same heading) along the line of sight hides the root motion behind / in front of the card
      const dep = B.cam ? Math.abs(Math.cos(c.head - Math.atan2(T.y - B.cam.y, T.x - B.cam.x))) * RCFG.acrossW : 0;
      const bend = pathBend(D, 0.3), w = bend + Math.max(0, bend - RCFG.bendMax) * 6 + P.len * 0.01 + camPen(D, B.cam) + dep; /* a turn sharper than maxYaw at landing speed slips */ cands.push({ w, P, D, head: c.head, g: acr == null ? 2 : acr, gap: camGap(D, B.cam) }); } }
  const best = pickBest(cands, B.cam, F); B.occ = best.occ || 0; B.off = best.off || 0; T.head = best.head; return best.P;
}
function climbPath(B, E, head, F) {
  const fx = Math.cos(head), fy = Math.sin(head), e1 = [E[0] + fx * 1.4, E[1] + fy * 1.4, E[2] + 0.7];
  // climb-out start: if the take-off heading points at the player's camera (near), bend the first leg away from it
  let h0 = head; const cm = B.cam; if (cm) { const ca = Math.atan2(cm.y - E[1], cm.x - E[0]), off = wrap(head - ca), cd = Math.hypot(cm.x - E[0], cm.y - E[1]);
    if (cd < 16 && Math.abs(off) < 1.1) h0 = wrap(head + Math.sign(off || 1) * (1.1 - Math.abs(off))); }
  const cands = [];
  // second leg straight on, or bent RCFG.climbBend either way (a climb-out heading behind a card can turn out of it early)
  for (const hb of [0, RCFG.climbBend, -RCFG.climbBend]) { const h2 = wrap(h0 + hb);
  for (const side of [0, 1, -1]) { if (side && cands.some((c) => c.hb === hb && c.gap >= RCFG.camKeep - 0.05)) break;
  for (let i = 0; i < 24; i++) { // join the loop where the climb-out bends least (the loop runs one way only)
    const s = B.loop.len * i / 24, Q = B.loop.at(s), q = Q.p, tq = Math.hypot(Q.t[0], Q.t[1]) || 1, qb = [q[0] - Q.t[0] / tq * 2, q[1] - Q.t[1] / tq * 2, q[2]];
    const hm = wrap(h0 + hb / 2), p2 = [e1[0] + Math.cos(hm) * 1.8, e1[1] + Math.sin(hm) * 1.8, Math.max(E[2] + 1.6, q[2] - 0.5)], vias = side && B.cam ? [viaPoint(p2, qb, B.cam, side)] : [], A = arcVia(p2[0], p2[1], p2[2], h2, vias, qb[0], qb[1], qb[2], RCFG.turnR);
    const s2 = s + 1.5, q2 = B.loop.at(s2).p, P = makePath([E, e1, p2, ...A.k, qb, q, q2], false), D = drawnPath(P, B.cam, "climb"), bd = pathBend(D), w = bd + Math.max(0, bd - RCFG.bendMax) * 6 + P.len * 0.08 + camPen(D, B.cam) + (hb ? RCFG.climbBendW : 0); // short climb-outs win unless they hairpin; bent starts only to dodge a card
    cands.push({ w, P, D, s2, hb, g: hb, gap: camGap(D, B.cam) }); } } }
  const best = pickBest(cands, B.cam, F); B.occ = best.occ || 0; B.off = best.off || 0; B.joinS = best.s2 % B.loop.len; return best.P;
}
function startTakeoff(B) { B.tgt = Object.assign({}, B.tgt || {}, { x: B.pos[0], y: B.pos[1], z: B.pos[2], head: B.head }); B.mode = "takeoff"; B.tk = 0; B.b.noBelow = false; play(B, "takeoff", true, 0); B.b.rate = 1; }

// advance one bird. cam = {x, y, z} world metres
function tickBird(F, B, dt, cam, leaving) {
  B.cam = cam;
  const b = B.b; let pos, tan, v = B.v0 * (1 + RCFG.wobble * Math.sin(F.t * 0.37 + B.wob) + 0.05 * Math.sin(F.t * 1.3 + B.wob * 2));
  if (leaving && B.mode === "perched") startTakeoff(B);
  if (B.mode === "perched") { tickPerched(F, B, dt);
    const T = B.tgt; if (T && T.ai != null) { // the card faces the camera and sways: the feet follow the anchor exactly (steps with the art)
      const A = anchorFor(B.perch, cam, B.pos[0], B.pos[1], B.pos[2], T.ai, T.akey); // view change -> nearest anchor of the new view
      if (A && !A.none) { B.pos = [A.x, A.y, A.z]; T.x = A.x; T.y = A.y; T.z = A.z; T.ai = A.ai; T.akey = A.key; } }
    finish(B, B.pos, cam); return; }
  if (B.mode === "land" || B.mode === "takeoff") { // clip-driven: the art's own root motion, at clip speed
    const T = B.tgt, t = b.t, o = rootAt(B, t);
    if (T.ai != null && B.perch && (B.mode === "land" || !leaving)) { const A = anchorFor(B.perch, cam, T.x, T.y, T.z, T.ai, T.akey); if (A && !A.none) { T.x = A.x; T.y = A.y; T.z = A.z; T.ai = A.ai; T.akey = A.key; } }
    const was = B.pos; pos = o ? frontOf(offsetAt(T, T.head, o), T, cam) : [T.x, T.y, T.z];
    const ddt = Math.max(dt, 1e-3); B.v = Math.hypot(pos[0] - was[0], pos[1] - was[1]) / ddt; B.vz = (pos[2] - was[2]) / ddt;
    B.head = T.head; B.yawR = lerp(B.yawR, 0, Math.min(1, dt * 8)); B.bank = lerp(B.bank, 0, Math.min(1, dt * 7)); B.pitch = lerp(B.pitch, 0, Math.min(1, dt * 6));
    if (b.done) {
      if (B.mode === "land") { B.mode = "perched"; B.pos = [T.x, T.y, T.z]; B.perchLeft = rng(B.r, RCFG.perchFor); B.cyc = 0; B.act = null; B.settle = true; b.noBelow = true; play(B, "perch", false, 0); b.rate = 1; finish(B, B.pos, cam); return; }
      // takeoff done: last frame chains into flap frame 0 on the climb-out path (starts where the clip left the bird)
      const E = pos; B.mode = "climb"; B.path = climbPath(B, E, T.head, F); B.s = 0; B.wing = "flap"; B.hold = 1.0; B.climbV = Math.max(0.9, B.v);
      play(B, "flap", false, 0); F.used.delete(B.perch); B.perch = null;
    }
    if (leaving) pos = [pos[0], pos[1], pos[2] + (B.lift = (B.lift || 0) + dt * 3.5)];
    B.pos = pos; finish(B, pos, cam); return;
  }
  const path = B.mode === "loop" ? B.loop : B.path;
  if (B.mode === "toPerch") { const rem = path.len - B.s; v = Math.max(RCFG.landV, Math.min(v, Math.sqrt(RCFG.landV * RCFG.landV + 2 * RCFG.landDecel * rem))); }
  if (B.mode === "climb") { B.climbV = Math.min(v, (B.climbV || v) + dt * 3.2); v = B.climbV; }
  const kwOf = (d = B.s) => keepW(B.mode, path.len, d);
  B.s += v * dt / (B.str || 1); const A = path.at(B.s); pos = A.p; tan = A.t;
  { B.str = 1; // inside the keep-out warp: tangent + arc-length stretch of the drawn (warped) path
    if (kwOf() > 0 && cam && Math.hypot(pos[0] - cam.x, pos[1] - cam.y, pos[2] - (cam.z || 0)) < Math.max(RCFG.camKeepR, 2 * RCFG.camKeep) + 1) {
      const a = path.at(B.s - 0.3).p, c = path.at(B.s + 0.3).p, wa = camEase(a, cam, kwOf(B.s - 0.3)), wc = camEase(c, cam, kwOf(B.s + 0.3)), l0 = Math.hypot(c[0] - a[0], c[1] - a[1], c[2] - a[2]);
      const t2 = [wc[0] - wa[0], wc[1] - wa[1], wc[2] - wa[2]], l1 = Math.hypot(...t2); if (l0 > 0.05 && l1 > 1e-4) { tan = t2; B.str = clamp(l1 / l0, 0.5, 3); } } }
  const th = Math.hypot(tan[0], tan[1]) || 1e-6, head = Math.atan2(tan[1], tan[0]);
  if (!B.headInit) { B.headInit = true; B.head = head; }
  const dh = clamp(wrap(head - B.head), -RCFG.maxYaw * dt, RCFG.maxYaw * dt); // safety net: no snap turns even on a kinked path
  const yr = dh / Math.max(dt, 1e-3); B.yawR = lerp(B.yawR, yr, Math.min(1, dt * 8)); B.head = wrap(B.head + dh);
  const vz = v * tan[2] / Math.hypot(th, tan[2]); B.vz = lerp(B.vz, vz, Math.min(1, dt * 6)); B.v = v;
  const bankT = Math.max(-RCFG.bankMax, Math.min(RCFG.bankMax, Math.atan(v * B.yawR / 9.81) * RCFG.bankGain));
  B.bank = lerp(B.bank, bankT, Math.min(1, dt * RCFG.bankEase)); B.pitch = lerp(B.pitch, clamp(Math.atan2(B.vz, Math.max(v, 2.5)) * RCFG.pitchGain, -RCFG.pitchMax, RCFG.pitchMax), Math.min(1, dt * 4));
  wings(B, dt, v);
  // transitions
  if (B.mode === "loop" && !leaving) { B.perchAt -= dt; if (B.perchAt <= 0) { B.pos = pos; const P = pickPerch(F, B); B.perchAt = rng(B.r, RCFG.perchAfter); if (P) { F.used.add(P); B.perch = P; B.tgt = landTarget(B, P, cam); B.path = landPath(B, B.tgt, F); B.s = 0; B.mode = "toPerch"; } } }
  if (B.mode === "toPerch" && B.s >= path.len - 1e-3) { B.mode = "land"; play(B, "land", true, 0); b.rate = 1; B.bankSide = 0; pos = path.at(path.len).p; }
  if (B.mode === "climb" && B.s >= path.len - 1e-3) { B.mode = "loop"; B.s = B.joinS; }
  if (leaving) { pos = [pos[0], pos[1], pos[2] + (B.lift = (B.lift || 0) + dt * 3.5)]; if (B.mode === "toPerch") { B.mode = "loop"; B.s = B.loop.nearest(pos); if (B.perch) F.used.delete(B.perch); B.perch = null; } }
  B.pos = pos;
  // soft camera keep-out for free flight (chest loop included): the drawn bird is eased away from the player's camera;
  // faded out (keepW) over the last / first keepFade m of an approach / climb-out so landing and takeoff stay pinned to the perch
  const kw = keepW(B.mode, (B.mode === "loop" ? B.loop : B.path || B.loop).len, B.s);
  finish(B, kw > 0 ? camEase(pos, cam, kw) : pos, cam);
}
// flap / glide / bank clip choice with hysteresis, switching only on matching frames
function wings(B, dt, v) {
  const b = B.b, vk = vkey(B);
  B.flapT -= dt; if (B.flapT <= 0 && B.flapLeft <= 0) { B.flapLeft = rng(B.r, RCFG.flapFor); B.flapT = rng(B.r, RCFG.flapEvery); }
  B.flapLeft -= dt; B.hold -= dt;
  const slow = B.mode === "toPerch" ? false : v < 2.4, wantFlap = B.vz > RCFG.climbOn || slow || B.flapLeft > 0 || B.mode === "climb";
  const canGlide = (B.vz < 0.05 || B.mode === "toPerch") && !slow && B.flapLeft <= 0 && B.mode !== "climb";
  const k = frameOf(B), gl = B.clipName && !/^flap|^fly/.test(B.clipName);
  if (B.wing === "flap") {
    const out = F_OUT[vk] && F_OUT[vk][k]; // leave the wingbeat only where the wings pass level
    if (canGlide && B.hold <= 0 && out != null && B.clipName === clipOf(b, "flap")) { B.wing = "glide"; B.hold = 0.6; B.bankSide = 0; play(B, "glide", false, out); }
  } else if (wantFlap && B.hold <= 0) { B.wing = "flap"; B.hold = 0.7; play(B, "flap", false, (F_IN[vk] || F_IN.side)[gl ? k % 8 : 0]); }
  if (B.wing === "glide") { // bank clips: phase-locked to glide (same 8 frames @ 8 fps); swapped when the side / 34 view is mirrored
    const a = Math.abs(B.bank), side = B.bankSide ? (a > RCFG.bankOff ? Math.sign(B.bank) : 0) : (a > RCFG.bankOn ? Math.sign(B.bank) : 0);
    const want = side === 0 ? "glide" : bankKey(b, side);
    B.bankSide = side; const n = clipOf(b, want) || clipOf(b, "glide");
    if (n !== B.clipName) play(B, want === "glide" || !clipOf(b, want) ? "glide" : want, false, frameOf(B) % 8);
    b.rate = Math.max(0.6, Math.min(1.4, v / refSpeed(B, "glide", RCFG.refGlide)));
  } else b.rate = Math.max(0.7, Math.min(1.6, (0.55 + 0.45 * v / refSpeed(B, "flap", RCFG.refFly)) * (1 + Math.max(0, B.vz) * 0.25)));
}
// on a perch: idle loop; actions only on the loop seam; hop moves / turns only while airborne
function tickPerched(F, B, dt) {
  const b = B.b, c = b.clip; B.perchLeft -= dt; B.bank = lerp(B.bank, 0, Math.min(1, dt * 6)); B.pitch = 0; B.v = 0; B.vz = 0;
  if (B.act === "hop" && c) {
    const f = b.t * (c.fps || 12), u = smooth((f - HOP_AIR[0]) / (HOP_AIR[1] - HOP_AIR[0]));
    B.pos = [lerp(B.hop0[0], B.hop1[0], u), lerp(B.hop0[1], B.hop1[1], u), B.pos[2]]; B.head = B.hopH0 + wrap(B.hopH1 - B.hopH0) * u;
  }
  if (B.act && b.done) { if (B.act === "hop") { B.pos = [B.hop1[0], B.hop1[1], B.pos[2]]; B.head = B.hopH1; } B.act = null; play(B, "perch", false, 0); B.cyc = 0; return; }
  if (B.act) return;
  const cyc = c ? Math.floor(b.t * (c.fps || 6) / (c.count || 1)) : 0; if (cyc === B.cyc) return; B.cyc = cyc; // the idle loop just wrapped to frame 0
  if (B.perchLeft <= 0) { startTakeoff(B); return; }
  // settle: a bird that landed facing into / out of the view (back or front art: feet hidden, the caw reads as a lump) first
  // turns on the spot to the nearer heading across the view, so its perch idle and caw show the side / 3-4 profile
  const ra = B.cam ? Math.abs(wrap(B.head - Math.atan2(B.cam.y - B.pos[1], B.cam.x - B.pos[0]))) : 1.57, settle = B.settle && (ra < RCFG.settleRel[0] || ra > RCFG.settleRel[1]); B.settle = false;
  const plan = !settle && RCFG.actPlan && RCFG.actPlan[B.i] && RCFG.actPlan[B.i].length ? RCFG.actPlan[B.i].shift() : null; // test / shot hook: per-bird act list
  const u = settle ? 0 : plan ? { hop: 0, caw: 0.4, idle: 0.9 }[plan] : B.r(), T = B.tgt;
  if (u < 0.34 && clipOf(b, "hop") === "hop") {
    const along = T.dir != null ? T.dir : B.head, back = Math.hypot(B.pos[0] - T.x, B.pos[1] - T.y) > 0.25, d = T.hop && !settle ? rng(B.r, RCFG.hopDist) * (T.hop > 0.55 ? 1.2 : 1) : 0;
    const sgn = back ? (Math.cos(along) * (T.x - B.pos[0]) + Math.sin(along) * (T.y - B.pos[1]) > 0 ? 1 : -1) : (B.r() < 0.5 ? 1 : -1);
    B.hop0 = [B.pos[0], B.pos[1]]; B.hop1 = [B.pos[0] + Math.cos(along) * d * sgn, B.pos[1] + Math.sin(along) * d * sgn];
    // turning hop on the spot: toward the nearer heading across the camera's view (+- a little), so the takeoff (same heading)
    // leaves sideways instead of into / out of the card; without a camera the old random turn
    const ac = B.cam ? across(B.cam, B.pos[0], B.pos[1]) : null, tgtH = ac ? (Math.abs(wrap(ac[0] - B.head)) < Math.abs(wrap(ac[1] - B.head)) ? ac[0] : ac[1]) : null;
    const turn = tgtH != null ? clamp(wrap(tgtH - B.head) + (B.r() - 0.5) * 0.5, -RCFG.hopTurn, RCFG.hopTurn) : (B.r() - 0.5) * 2 * RCFG.hopTurn;
    B.hopH0 = B.head; B.hopH1 = d > 0 ? wrap(along + (sgn < 0 ? Math.PI : 0) + (B.r() - 0.5) * 0.5) : wrap(B.head + turn);
    B.act = "hop"; play(B, "hop", true, 0); b.rate = 1;
  } else if (u < 0.58 && clipOf(b, "caw") === "caw") { B.act = "caw"; play(B, "caw", true, 0); b.rate = 1; }
}
// bank clip for a physical bank side (+ = turning toward +heading). The billboard draws the atlas mirrored (and mirrors side / 34
// again when the bird faces the other way), so the clip whose art leans the physical way is bank_right for a + bank unless
// mirrored. Measured r9: the old mapping (bank_left for +) showed the art leaning against the screen roll -> a ~1.1 rad roll
// flip at every glide/flap <-> bank switch in front / back / 34 views (ravens_sim rollStep / bankWrong).
function bankKey(b, side) { const mir = (b.view === "side" || b.view === "34") && b.isMirrored && b.isMirrored(); return ((side > 0) !== !!mir) !== RCFG.bankArtMirrored ? "bankL" : "bankR"; }
function finish(B, pos, cam) {
  const b = B.b; b.node.position.set(pos[0], pos[1], pos[2]); b.face = B.head; b.update(B._dt || 0, cam); B._dt = 0;
  // the view / mirror is only known after update: a bank clip picked against last frame's mirror is swapped (same phase) now
  if (B.bankSide && /^bank_/.test(B.clipName)) { const want = bankKey(b, B.bankSide);
    if (clipOf(b, want) !== B.clipName) { play(B, want, false, frameOf(B) % 8); b.update(0, cam); } }
  // screen roll: bank reads as a roll seen from behind / ahead (cos rel), climb as a pitch side-on (sin rel). A bank clip already
  // shows RCFG.artRoll of roll in the art, so only the remainder is added -> continuous across the glide <-> bank switch.
  if (cam) { const rel = wrap(B.head - Math.atan2(cam.y - pos[1], cam.x - pos[0]));
    // the front / back / 34 bank art leans the body RCFG.artRoll the physical way (measured 33-35 deg); the side bank art shows the
    // bank as a wing pose with the body level, so there the whole bank stays on the screen roll (no pop at the switch)
    // r9: the roll each bank clip shows on screen, MEASURED per view from the v65h atlases (tools/perf/raven_artroll.py: alpha-mask
    // principal axis of bank_* vs glide, same frame; roll units, + = the sim's display sign, negated when the view is mirrored).
    // front / back match the old artRoll*cos(rel) model; 34 does not (bank_right 0.92, bank_left 0.56 vs ~0.36 modelled ->
    // the ~0.42 rad pop at bank <-> flap in the 34 view, r9 full2 frames 13-14). The node adds only the remainder.
    const AV = /^bank_/.test(B.clipName) && B.bankSide && b.view !== "side" && RCFG.artRollV[b.view], art = AV ? (AV[B.clipName] || 0) * (b.isMirrored && b.isMirrored() ? -1 : 1) : 0;
    // displayed bank = screen roll of the wing line. A bank b seen rel off the nose rolls the silhouette atan(tan b / cos rel)
    // (wing axis foreshortened by cos rel) - matching the art (front 0.58 at the rendered 32 deg; 34 at ~50 deg 0.56 / 0.92,
    // mean 0.74 vs 0.77 predicted). The old b*cos(rel) halved it in 34, so 34 bank art popped against glide / flap (full2 f13-14).
    // Toward side the wing line goes edge-on and the side art shows bank as a wing pose with a level body, so between
    // trueRoll[0] and trueRoll[1] (17-80 deg) it eases back to b*cos(rel), continuous into side / back. The node adds only
    // (shown - measured art): continuous across bank clip switches AND view switches (sim: <=0.09 rad).
    const tr = -Math.atan2(Math.sin(B.bank), Math.cos(B.bank) * Math.cos(rel)), cm = -B.bank * Math.cos(rel), ar = Math.abs(rel);
    const st = ar <= RCFG.trueRoll[0] ? 1 : ar >= RCFG.trueRoll[1] ? 0 : smooth((RCFG.trueRoll[1] - ar) / (RCFG.trueRoll[1] - RCFG.trueRoll[0])), shown = cm + (tr - cm) * st;
    const roll = B.mode === "perched" ? 0 : RCFG.screenRollSign * (shown * RCFG.rollGain + B.pitch * Math.sin(rel)) - art;
    b.tilt.rotation.y = roll; b.tilt.position.set(0, 0, 0); B.roll = roll; B.rel = rel; }
}
export function tickFlock(F, dt, cam, leaving) { F.t += dt;
  // perches are listed at spawn, when dead-tree sprites (their height) or nearby building tiles may not be loaded yet: re-scan for
  // the first 30 s and add the late ones (existing perch objects keep their identity, so F.used / B.perch stay valid)
  if (F.R && F.t < 30 && (F.rescan = (F.rescan == null ? 2 : F.rescan) - dt) <= 0) { F.rescan = 2;
    for (const p of perchesNear(F.R, F.centre.x, F.centre.y)) if (!F.perches.some((q) => Math.abs(q.x - p.x) + Math.abs(q.y - p.y) < 0.3)) F.perches.push(p);
    F.occ = occList(F.R, F.centre); }
  { const fc = F.R && F.R.scene && F.R.scene.fog && F.R.scene.fog.color, L = fc ? 0.2126 * fc.r + 0.7152 * fc.g + 0.0722 * fc.b : 0; // linear
    RIM.value = RCFG.rim * smooth((0.05 - L) / 0.04); } // full on a night map (fog 0x1b1714 ~ 0.009 linear), off on a bright one
  for (const B of F.birds) { B._dt = dt; tickBird(F, B, dt, cam, leaving); } }
export function releaseFlock(F) { for (const B of F.birds) B.release(); F.birds.length = 0; }
