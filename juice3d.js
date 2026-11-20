// LifeCraft map "juice" (round 8): reward feedback on the 3D map, dark-gothic palette.
// RENDER ONLY: listens to the existing window events (lifecraft:haunt / hauntclaimed) and to worldfx / realm3d calls;
// it grants nothing and fires no events. Budget: each effect is 0-1 draw call and short-lived; steady state adds at most
// 1 (the avatar trail, only while walking) + 2 ravens circling the nearest rare+ chest. DOM toasts / banners cost 0 draws.
// Effects: ground shockwave rings, loot-pop orbs that fly into the avatar, floating toasts, camera nudge, avatar glow
// trail, level-up aura, haunt reveal flash (one slow fade, never a strobe), ravens circling loot, new-area vignette,
// radar ping (worldfx flares a beam when the ring passes it). prefers-reduced-motion: no camera nudge / vignette pulse.
import * as THREE from "./vendor/three.module.min.js";
import { peek, makeBillboard, packTexture } from "./sprites25d.js";
import * as RV from "./ravens3d.js";

const RM = () => typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
export const JCFG = {
  trailCol: 0x9db0ff, auraCol: 0xffc24a, hauntCol: 0x7a4dff, pingCol: 0xd8cbb0,
  pingEvery: 9000, pingRange: 110, pingMs: 2000, circleRange: 80, kickPx: 7, trailMs: 900, toastMs: 1600, drawBudget: 60
};
const J = { R: null, s: null, rings: [], pops: [], toasts: [], flashes: [], kick: null, trail: null, aura: null, level: null,
  areas: null, areaKey: "", seen: new Set(), areaAt: 0, bannerAt: 0, pingAt: 0, circ: null, layer: null, inited: false, glowT: 0, stats: { rings: 0, pops: 0, toasts: 0, pings: 0, areas: 0, auras: 0, flashes: 0 } };
if (typeof window !== "undefined") window.__lcJuice = J;
const now = () => performance.now();
const easeOut = (k) => 1 - Math.pow(1 - k, 3);

let TX = null;
function tex() {
  if (TX) return TX;
  const mk = (draw, w = 128, h = 128) => { const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
  const glow = mk((g) => { const gr = g.createRadialGradient(64, 64, 1, 64, 64, 62); gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(0.3, "rgba(255,255,255,0.5)"); gr.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); });
  const ring = mk((g) => { const gr = g.createRadialGradient(64, 64, 0, 64, 64, 63); gr.addColorStop(0, "rgba(255,255,255,0)"); gr.addColorStop(0.7, "rgba(255,255,255,0)"); gr.addColorStop(0.86, "rgba(255,255,255,1)"); gr.addColorStop(0.93, "rgba(255,255,255,0.3)"); gr.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); });
  const column = mk((g, w, h) => { const v = g.createLinearGradient(0, h, 0, 0); v.addColorStop(0, "rgba(255,255,255,0.95)"); v.addColorStop(0.45, "rgba(255,255,255,0.35)"); v.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = v; g.fillRect(0, 0, w, h); }, 8, 128);
  TX = { glow, ring, column, disc: new THREE.PlaneGeometry(1, 1), cyl: new THREE.CylinderGeometry(1, 1, 1, 20, 1, true).rotateX(Math.PI / 2).translate(0, 0, 0.5) };
  return TX;
}
const addMat = (map, color, op = 1, side = THREE.DoubleSide) => new THREE.MeshBasicMaterial({ map, color, transparent: true, opacity: op, depthWrite: false, blending: THREE.AdditiveBlending, fog: true, side });
const ptsMat = (color, size) => new THREE.PointsMaterial({ size, map: tex().glow, color, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: true, vertexColors: false });
// r8b: ArtBot v63 FX art: loot_pop icons, ravens/raven_circle, fx/area_banner ornament. Each loads once; until it decodes
// (or if it 404s) the procedural version is used, so a missing asset never blanks an effect. Draw calls are unchanged.
const ART = { pop: null, raven: null, tried: false };
function art() {
  if (ART.tried) return ART; ART.tried = true;
  // v73: both atlases come from one call-site pack ("juice", tools/packs/build_packs.py), else the files (packs off / missing)
  const ld = (u, cb) => packTexture(u, "juice", (t) => { t.colorSpace = THREE.SRGBColorSpace; cb(t); }, () => {});
  ld("assets/sprites/fx/loot_pop/atlas_albedo.webp", (t) => { ART.pop = t; });
  ld("assets/sprites/ravens/raven_circle/atlas_albedo.webp", (t) => { t.repeat.set(1 / 8, 1); ART.raven = t; });
  // banner ornament: CSS image-set picks @2x on high DPR; preload the one it will pick so the first banner never shows a gap
  const im = new Image(); im.onload = () => { ART.orn = true; }; im.src = "assets/sprites/fx/area_banner/ornament" + ((window.devicePixelRatio || 1) > 1.5 ? "@2x" : "") + ".webp";
  return ART;
}
// loot_pop atlas: 4 x 32 px cells (coin, gem, rune, bone); per-point cell via attribute aF, one shared program.
const ICON = { coin: 0, gem: 1, rune: 2, bone: 3 };
function iconMat(size) {
  const m = new THREE.PointsMaterial({ size, map: ART.pop, transparent: true, depthWrite: false, alphaTest: 0.08, fog: true });
  m.onBeforeCompile = (sh) => {
    sh.vertexShader = "attribute float aF;\nvarying float vF;\n" + sh.vertexShader.replace("#include <begin_vertex>", "#include <begin_vertex>\n  vF = aF;");
    sh.fragmentShader = "varying float vF;\n" + sh.fragmentShader.replace("#include <map_particle_fragment>", "#ifdef USE_MAP\n  diffuseColor *= texture2D(map, vec2((gl_PointCoord.x + vF) * 0.25, 1.0 - gl_PointCoord.y));\n#endif");
  };
  m.customProgramCacheKey = () => "lcPopIcon"; return m;
}
// raven_circle: 8 x 128 px cells of one raven seen from below (faces up), cell k = bird at angle k*45deg on a 26 px orbit
// around the cell centre, flying counter-clockwise. One flat quad per bird: pick the cell for the bird's orbit angle, rotate
// by the remainder, and shift the quad back by the baked offset so the bird sits exactly on our world orbit.
const RC = { size: 3.2, off: 26 / 128 };
function circleBird(i) {
  const t = ART.raven.clone(); t.needsUpdate = true;
  const mat = new THREE.MeshBasicMaterial({ map: t, transparent: true, alphaTest: 0.05, depthWrite: false, side: THREE.DoubleSide, fog: true });
  const node = new THREE.Group(), q = new THREE.Mesh(tex().disc, mat); q.scale.setScalar(RC.size); q.renderOrder = 4; node.add(q);
  const b = { node, q, art: true, face: 0, i,
    update() { const a = b.face - Math.PI / 2, s = Math.PI / 4, f = Math.round(a / s), d = RC.size * RC.off;
      t.offset.x = (((f % 8) + 8) % 8) / 8; q.rotation.z = a - f * s; q.position.set(-Math.cos(a) * d, -Math.sin(a) * d, 0); },
    release() { if (node.parent) node.parent.remove(node); mat.dispose(); t.dispose(); } };
  return b;
}
function drop(o) { if (!o) return; if (o.parent) o.parent.remove(o); if (o.geometry && o.geometry !== TX.disc && o.geometry !== TX.cyl) o.geometry.dispose(); if (o.material) o.material.dispose(); }

// ---------- rings (ground shockwave / radar ping) ----------
export function ring(x, y, col, o = {}) {
  if (!J.R) return null; const T = tex();
  const m = new THREE.Mesh(T.disc, addMat(T.ring, col, o.op == null ? 0.9 : o.op)); m.position.set(x, y, o.z || 0.07); m.renderOrder = 3; J.R.world.add(m);
  const r = { m, t0: now() + (o.delay || 0), ms: o.ms || 700, r0: o.r0 || 0.3, r1: o.r1 || 4, op: m.material.opacity, follow: o.follow };
  m.visible = !o.delay; m.scale.setScalar(r.r0 * 2); J.rings.push(r); J.stats.rings++; return r;
}
function tickRings() {
  for (let i = J.rings.length - 1; i >= 0; i--) {
    const r = J.rings[i], k = (now() - r.t0) / r.ms;
    if (k < 0) continue; r.m.visible = true;
    if (k >= 1) { drop(r.m); J.rings.splice(i, 1); continue; }
    if (r.follow && J.R.me) r.m.position.set(J.R.me[0], J.R.me[1], r.m.position.z);
    r.m.scale.setScalar((r.r0 + (r.r1 - r.r0) * easeOut(k)) * 2); r.m.material.opacity = r.op * Math.pow(1 - k, 1.4);
  }
}

// ---------- loot-pop orbs: burst up from the chest, then home into the avatar ----------
export function pop(x, y, col, n = 3, icons) {
  if (!J.R) return; n = Math.max(1, Math.min(8, n));
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(n * 3), 3));
  const ic = ART.pop && icons && icons.length; if (ic) g.setAttribute("aF", new THREE.BufferAttribute(Float32Array.from({ length: n }, (_, i) => ICON[icons[i % icons.length]] || 0), 1));
  const p = new THREE.Points(g, ic ? iconMat(0.85) : ptsMat(col, 0.7)); p.frustumCulled = false; p.renderOrder = 4; J.R.world.add(p);
  const orbs = []; for (let i = 0; i < n; i++) { const a = (i / n) * 6.28 + Math.random() * 0.6; orbs.push({ d: i * 80, ax: x + Math.cos(a) * (0.8 + Math.random()), ay: y + Math.sin(a) * (0.8 + Math.random()), az: 2.4 + Math.random() * 1.1, hit: false }); }
  J.pops.push({ p, x, y, col, orbs, t0: now(), ms: 1150 }); J.stats.pops++;
}
function tickPops() {
  const me = J.R.me || [0, 0];
  for (let i = J.pops.length - 1; i >= 0; i--) {
    const P = J.pops[i], a = P.p.geometry.attributes.position; let live = 0;
    P.orbs.forEach((o, j) => {
      const k = Math.max(0, (now() - P.t0 - o.d) / P.ms);
      if (k >= 1) { a.array[j * 3 + 2] = -50; if (!o.hit) { o.hit = true; J.glowT = now(); J.glowCol = P.col; ring(me[0], me[1], P.col, { r0: 0.2, r1: 1.6, ms: 420, op: 0.7, follow: true }); } return; }
      live++;
      let px, py, pz;
      if (k < 0.42) { const e = easeOut(k / 0.42); px = P.x + (o.ax - P.x) * e; py = P.y + (o.ay - P.y) * e; pz = 0.6 + (o.az - 0.6) * e; }
      else { const e = Math.pow((k - 0.42) / 0.58, 2.2); px = o.ax + (me[0] - o.ax) * e; py = o.ay + (me[1] - o.ay) * e; pz = o.az + (1.1 - o.az) * e; }
      a.array[j * 3] = px; a.array[j * 3 + 1] = py; a.array[j * 3 + 2] = pz;
    });
    a.needsUpdate = true; P.p.material.size = 0.7 + 0.25 * Math.sin(now() / 60);
    if (!live) { drop(P.p); J.pops.splice(i, 1); }
  }
}

// ---------- floating toasts (DOM over the canvas: 0 draw calls) ----------
const STYLE = `
.lc-juice{position:absolute;inset:0;pointer-events:none;overflow:hidden;z-index:6}
.lc-jt{position:absolute;left:0;top:0;transform:translate(-50%,-100%);white-space:nowrap;font:700 15px/1.1 Georgia,"Times New Roman",serif;letter-spacing:.06em;color:#e8dcc0;text-shadow:0 0 6px rgba(0,0,0,.95),0 0 14px var(--jc,#c9a24a);will-change:transform,opacity;animation:lcjt-in .28s cubic-bezier(.2,1.6,.4,1) both}
.lc-jt.big{font-size:24px;letter-spacing:.12em;text-transform:uppercase}
.lc-jt.r-rare{color:#cfe0ff}.lc-jt.r-epic{color:#ead6ff}.lc-jt.r-legendary{color:#ffe3a0;font-size:19px}
@keyframes lcjt-in{0%{opacity:0;scale:.4}100%{opacity:1;scale:1}}
.lc-jv{position:absolute;inset:0;opacity:0;background:radial-gradient(ellipse at 50% 46%,rgba(0,0,0,0) 38%,rgba(10,4,16,.78) 100%);transition:opacity .6s ease}
.lc-jv.on{opacity:1}
.lc-jv.haunt{background:radial-gradient(ellipse at 50% 50%,rgba(0,0,0,0) 45%,rgba(60,20,110,.55) 100%);transition:opacity .45s ease}
.lc-jb{position:absolute;left:50%;top:22%;transform:translate(-50%,0);text-align:center;color:#dccba4;opacity:0;transition:opacity .7s ease,letter-spacing 2.4s ease;letter-spacing:.08em;font:600 22px/1.2 Georgia,"Times New Roman",serif;text-shadow:0 0 8px #000,0 0 22px rgba(140,90,40,.6)}
.lc-jb small{display:block;font-size:11px;letter-spacing:.42em;text-transform:uppercase;color:#9d8f78;margin-bottom:6px}
.lc-jb i{display:block;font-style:normal;font-size:12px;color:#7d6a50;letter-spacing:.3em;margin-top:6px}
.lc-jb em{display:block;height:28px;margin:6px auto 2px;width:min(400px,84vw);background:url(assets/sprites/fx/area_banner/ornament.webp) center/contain no-repeat;background-image:-webkit-image-set(url(assets/sprites/fx/area_banner/ornament.webp) 1x,url(assets/sprites/fx/area_banner/ornament@2x.webp) 2x);background-image:image-set(url(assets/sprites/fx/area_banner/ornament.webp) 1x,url(assets/sprites/fx/area_banner/ornament@2x.webp) 2x);filter:drop-shadow(0 0 5px #000)}
.lc-jb.orn i{margin-top:0}
.lc-jb.on{opacity:1;letter-spacing:.16em}
`;
function layer() {
  const host = J.s && J.s.canvas && J.s.canvas.parentElement; if (!host) return null;
  if (J.layer && J.layer.isConnected) return J.layer;
  if (!document.getElementById("lc-juice-css")) { const st = document.createElement("style"); st.id = "lc-juice-css"; st.textContent = STYLE; document.head.appendChild(st); }
  const d = document.createElement("div"); d.className = "lc-juice"; d.setAttribute("aria-hidden", "true"); host.appendChild(d); J.layer = d; return d;
}
const V = new THREE.Vector3();
function screenOf(x, y, z) {
  const R = J.R; if (!R || !R.camera) return null; V.set(x, y, z).applyMatrix4(R.world.matrix).project(R.camera);
  if (V.z > 1 || V.z < -1) return null; return [(V.x + 1) / 2 * J.s.W, (1 - V.y) / 2 * J.s.H];
}
export function toast(x, y, z, text, cls = "", col = 0xc9a24a, ms = JCFG.toastMs) {
  const L = layer(); if (!L) return null;
  const el = document.createElement("div"); el.className = "lc-jt " + cls; el.textContent = text; el.style.setProperty("--jc", "#" + col.toString(16).padStart(6, "0")); L.appendChild(el);
  const t = { el, x, y, z, t0: now(), ms, follow: x == null }; J.toasts.push(t); J.stats.toasts++; placeToast(t, 0); return t;
}
function placeToast(t, k) {
  const me = J.R.me || [0, 0], x = t.follow ? me[0] : t.x, y = t.follow ? me[1] : t.y, sc = screenOf(x, y, t.z);
  if (!sc) { t.el.style.opacity = "0"; return; }
  t.el.style.left = sc[0].toFixed(1) + "px"; t.el.style.top = (sc[1] - 46 * easeOut(k)).toFixed(1) + "px"; t.el.style.opacity = String(k < 0.7 ? 1 : 1 - (k - 0.7) / 0.3);
}
function tickToasts() { for (let i = J.toasts.length - 1; i >= 0; i--) { const t = J.toasts[i], k = (now() - t.t0) / t.ms; if (k >= 1) { t.el.remove(); J.toasts.splice(i, 1); continue; } placeToast(t, k); } }

// ---------- camera nudge (screen-space px offset applied by realm3d before render) ----------
export function kick(px = JCFG.kickPx) { if (RM()) return; J.kick = { t0: now(), a: px }; }
export function camOffset() {
  const K = J.kick; if (!K) return null; const t = (now() - K.t0) / 1000;
  if (t > 0.7) { J.kick = null; return null; }
  const e = Math.exp(-6.5 * t); return [K.a * 0.35 * e * Math.sin(t * 41), K.a * e * Math.cos(t * 27)];
}

// ---------- avatar glow trail (one Points object; ghost-light wisps that rise and fade behind the walker) ----------
const TN = 28;
function trail() {
  if (J.trail) return J.trail;
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(TN * 3), 3)); g.setAttribute("color", new THREE.BufferAttribute(new Float32Array(TN * 3), 3));
  const m = ptsMat(0xffffff, 0.42); m.vertexColors = true; const p = new THREE.Points(g, m); p.frustumCulled = false; p.renderOrder = 3; p.visible = false;
  const glow = new THREE.Mesh(tex().disc, addMat(tex().glow, JCFG.auraCol, 0)); glow.position.z = 0.05; glow.renderOrder = 2; glow.visible = false;
  J.trail = { p, glow, hist: [], col: new THREE.Color(JCFG.trailCol), c2: new THREE.Color() }; return J.trail;
}
function tickTrail(me) {
  const T = trail(), W = J.R.world; if (T.p.parent !== W) W.add(T.p, T.glow);
  const h = T.hist, last = h[h.length - 1], t = now();
  if (last && Math.hypot(me[0] - last.x, me[1] - last.y) > 8) h.length = 0; // teleport / jump: no streak across the map
  if (!last || Math.hypot(me[0] - last.x, me[1] - last.y) > 0.32) { h.push({ x: me[0] + (Math.random() - 0.5) * 0.25, y: me[1] + (Math.random() - 0.5) * 0.25, t }); if (h.length > TN) h.shift(); }
  while (h.length && t - h[0].t > JCFG.trailMs) h.shift();
  const a = T.p.geometry.attributes.position, c = T.p.geometry.attributes.color;
  const gk = J.glowT ? (t - J.glowT) / 700 : 1; if (gk < 1 && J.glowCol) T.c2.setHex(J.glowCol); 
  for (let i = 0; i < TN; i++) {
    const s = h[i];
    if (!s) { c.array[i * 3] = c.array[i * 3 + 1] = c.array[i * 3 + 2] = 0; a.array[i * 3 + 2] = -50; continue; }
    const k = (t - s.t) / JCFG.trailMs, f = Math.pow(1 - k, 1.6) * 0.85;
    a.array[i * 3] = s.x; a.array[i * 3 + 1] = s.y; a.array[i * 3 + 2] = 0.15 + 0.7 * k;
    const col = gk < 1 ? T.c2 : T.col; c.array[i * 3] = col.r * f; c.array[i * 3 + 1] = col.g * f; c.array[i * 3 + 2] = col.b * f;
  }
  a.needsUpdate = c.needsUpdate = true; T.p.visible = h.length > 1;
  // pickup glow under the feet: flares when loot orbs land / during the level-up aura
  const ak = J.aura ? 1 - Math.min(1, (t - J.aura.t0) / J.aura.ms) : 0, pg = Math.max(gk < 1 ? 1 - gk : 0, ak);
  T.glow.visible = pg > 0.01; if (T.glow.visible) { T.glow.material.color.setHex(J.aura && ak > 0 ? JCFG.auraCol : J.glowCol || JCFG.auraCol); T.glow.material.opacity = 0.8 * pg; T.glow.position.set(me[0], me[1], 0.05); T.glow.scale.setScalar(2.2 + 1.2 * pg); }
}

// ---------- level-up aura ----------
export function levelUp(lv) {
  if (!J.R || !J.R.me) return; const T = tex(), me = J.R.me;
  if (J.aura) { drop(J.aura.col); drop(J.aura.sp); }
  const col = new THREE.Mesh(T.cyl, addMat(T.column, JCFG.auraCol, 0.0)); col.renderOrder = 3; col.position.set(me[0], me[1], 0); J.R.world.add(col);
  const n = 40, g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(n * 3), 3));
  const sp = new THREE.Points(g, ptsMat(0xffd27a, 0.3)); sp.frustumCulled = false; J.R.world.add(sp);
  J.aura = { t0: now(), ms: 2600, col, sp, seeds: Array.from({ length: n }, () => [Math.random() * 6.28, Math.random(), 0.5 + Math.random() * 0.7]) };
  for (let i = 0; i < 3; i++) ring(me[0], me[1], JCFG.auraCol, { r0: 0.4, r1: 5 + i * 2, ms: 900, delay: i * 260, op: 0.85, follow: true });
  toast(null, null, 2.6, "Level " + lv, "big", JCFG.auraCol, 2400); kick(10); J.stats.auras++;
}
function tickAura(me) {
  const A = J.aura; if (!A) return; const k = (now() - A.t0) / A.ms;
  if (k >= 1) { drop(A.col); drop(A.sp); J.aura = null; return; }
  const up = easeOut(Math.min(1, k * 3)), fade = k < 0.6 ? 1 : 1 - (k - 0.6) / 0.4;
  A.col.position.set(me[0], me[1], 0); A.col.scale.set(0.75 + 0.15 * Math.sin(k * 30), 0.75 + 0.15 * Math.sin(k * 30), 6.5 * up); A.col.material.opacity = 0.7 * fade; A.col.rotation.z = k * 4;
  const a = A.sp.geometry.attributes.position;
  A.seeds.forEach(([ang, ph, sp], i) => { const kk = (k * sp * 1.6 + ph) % 1, r = 0.55 + 0.4 * kk; a.array[i * 3] = me[0] + Math.cos(ang + k * 7 * sp) * r; a.array[i * 3 + 1] = me[1] + Math.sin(ang + k * 7 * sp) * r; a.array[i * 3 + 2] = 0.1 + kk * 4.5; });
  a.needsUpdate = true; A.sp.material.opacity = fade;
}

// ---------- haunt reveal flash: a single slow violet bloom (haunts.js's no-strobe rule) ----------
export function hauntFlash(x, y, big) {
  if (!J.R) return; const T = tex();
  const m = new THREE.Mesh(T.disc, addMat(T.glow, JCFG.hauntCol, 0)); m.position.set(x, y, 0.08); m.renderOrder = 3; J.R.world.add(m);
  J.flashes.push({ m, t0: now(), ms: 1500, s: big ? 11 : 7, op: RM() ? 0.45 : 0.9 }); J.stats.flashes++;
  ring(x, y, JCFG.hauntCol, { r0: 0.5, r1: big ? 9 : 6, ms: 1100, op: 0.6 });
  if (big && !RM()) vignette("haunt", 1300);
}
function tickFlashes() {
  for (let i = J.flashes.length - 1; i >= 0; i--) { const f = J.flashes[i], k = (now() - f.t0) / f.ms; if (k >= 1) { drop(f.m); J.flashes.splice(i, 1); continue; }
    const e = k < 0.18 ? k / 0.18 : 1 - (k - 0.18) / 0.82; f.m.material.opacity = f.op * Math.sin(e * Math.PI / 2); f.m.scale.setScalar(f.s * (0.6 + 0.4 * easeOut(Math.min(1, k * 2)))); }
}

// ---------- ravens circling the nearest rare+ chest ----------
const RARE = { rare: 1, epic: 2, legendary: 3 };
const RVW = { st: 0, t0: 0, cb: (d) => { RVW.st = d ? 1 : 2; } };
// the map camera's projection x view x the flock group's world matrix (one Float array, reused): ravens3d.ndcOf projects
// world-group metres straight to in-game ndc (the view is offset so the player sits low on screen: not the look point)
const CAMP = { m: null };
function camP(C) { const g = C && C.flock && C.flock.birds[0] && C.flock.birds[0].node.parent, cam = J.R.camera; if (!g || !cam) return null;
  if (!CAMP.m) CAMP.m = new THREE.Matrix4();
  cam.updateMatrixWorld(); return CAMP.m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse).multiply(g.matrixWorld).elements; }
function tickCircle(F, dt) {
  const me = J.R.me; let best = null, bd = JCFG.circleRange;
  if (F && !F.stage) for (const o of F.chests.values()) { if (!RARE[o.rarity] || F.opening.has(o.id)) continue; const d = Math.hypot(o.x - me[0], o.y - me[1]); if (d < bd) { bd = d; best = o; } }
  const C = J.circ, cw = J.R.camW ? { x: J.R.camW[0], y: J.R.camW[1], z: J.R.camW[2], me: J.R.me, P: camP(J.circ) } : null; // me: player (perch-pick fallback); P: projection for the on-screen terms
  if (C && (!best || best.id !== C.id)) { C.leave = C.leave || now(); }
  if (C && C.leave && (now() - C.leave) / 1200 >= 1) { if (C.flock) RV.releaseFlock(C.flock); else C.birds.forEach((b) => b.release()); J.circ = null; }
  // r8b: the raven flock (ravens3d.js: Catmull-Rom loops, banking, flap/glide, perches). v63 raven_circle is only the
  // fallback for when the raven sheet is missing (ArtBot is redrawing the ravens with full flight clips + views).
  // peek() answers null both while the sheet loads and when it is missing: the onReady callback tells them apart
  // (null = missing); a 4 s timeout covers a sheet someone else already resolved to null.
  const def = best ? peek("ravens", "raven_v65", RVW.cb) : null; // r9: ArtBot v65g raven (5 views, 9 clips) if (best && !RVW.t0) RVW.t0 = now();
  const ravenOk = def && !def.disposed, ravenMissing = !def && (RVW.st === 2 || now() - RVW.t0 > 4000);
  if (J.circ && J.circ.art && ravenOk && !J.circ.leave) { J.circ.birds.forEach((b) => b.release()); J.circ = null; } // sheet arrived: upgrade fallback to the flock
  if (!J.circ && best) {
    if (ravenOk) { const calls = (J.R.renderer && J.R.renderer.info.render.calls) || 0, room = Math.max(1, JCFG.drawBudget - 2 - calls); // one draw per bird; 2 held back for the walk trail + a burst
      const flock = RV.makeFlock(J.R, J.R.world, { x: best.x, y: best.y }, Math.min(RV.RCFG.max, RARE[best.rarity], room), def, hashS(best.id)); J.circ = { id: best.id, o: best, flock, birds: flock.birds, t: 0 }; }
    else if (ravenMissing && ART.raven) { const birds = [0, 1].slice(0, RARE[best.rarity] >= 2 ? 2 : 1).map((i) => { const b = circleBird(i); b.r = 2.6 + i * 0.5; J.R.world.add(b.node); return b; }); J.circ = { id: best.id, o: best, birds, t: Math.random() * 6, art: true }; } }
  const D = J.circ; if (!D) return;
  D.t += dt; govern(D);
  if (D.flock) { RV.tickFlock(D.flock, dt, cw, !!D.leave); return; }
  if (D.leave) D.birds.forEach((b) => { b.node.position.z += dt * 4; b.r += dt * 6; });
  D.birds.forEach((b, i) => { const a = D.t * (0.75 + i * 0.12) + i * Math.PI; if (!D.leave) b.node.position.set(D.o.x + Math.cos(a) * b.r, D.o.y + Math.sin(a) * b.r, 3.4 + 0.35 * Math.sin(D.t * 1.3 + i)); else { b.node.position.x = D.o.x + Math.cos(a) * b.r; b.node.position.y = D.o.y + Math.sin(a) * b.r; } b.face = a + Math.PI / 2; b.update(dt, cw); });
}
// live draw-budget governor: the scene keeps streaming in after the flock spawns, so shed / restore one bird at a time
// against last frame's draw count (each bird = 1 draw). Shed fast (0.35 s), restore slowly (1.5 s) with 2 draws of headroom.
function govern(D) {
  const calls = (J.R.renderer && J.R.renderer.info.render.calls) || 0, t = now(); if (!calls || t < (D.gov || 0)) return;
  const on = D.birds.filter((b) => b.node.visible), off = D.birds.filter((b) => !b.node.visible);
  if (calls > JCFG.drawBudget && on.length) { on[on.length - 1].node.visible = false; D.gov = t + 350; D.shed = (D.shed || 0) + 1; }
  else if (off.length && calls + 1 <= JCFG.drawBudget - 2) { off[0].node.visible = true; D.gov = t + 1500; }
}
const hashS = (s) => { let h = 7; for (const c of String(s)) h = (h * 31 + c.charCodeAt(0)) % 100003; return h / 100003 + 0.01; };

// ---------- new-area vignette (named parks / woods / graveyards / waters from the realm features) ----------
const KIND = { wood: "The Wood", grave: "Graveyard", field: "Fields", park: "Grounds", area: "Still Waters", garden: "Grounds" };
function pointIn(pts, x, y) { let c = false; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const [xi, yi] = pts[i], [xj, yj] = pts[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; }
function areasOf(s) {
  const R = J.R, key = (R.anchor ? R.anchor.lat + "," + R.anchor.lng : "") + "|" + s.ver;
  if (J.areas && J.areaKey === key) return J.areas; J.areaKey = key; J.areas = [];
  for (const f of s.feats || []) {
    if (!f || !f.n || !f.c || f.c.length < 3 || !((f.t === "g" && f.k !== "parking") || (f.t === "w" && f.k === "area"))) continue;
    const pts = f.c.map((p) => s.toM(p[0], p[1])); let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const [x, y] of pts) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    if ((x1 - x0) * (y1 - y0) < 400) continue; // ignore pocket lawns (< 20 x 20 m)
    J.areas.push({ n: f.n, k: f.k, pts, bb: [x0, y0, x1, y1] });
  }
  return J.areas;
}
function vignette(kind, ms) {
  const L = layer(); if (!L) return null; const v = document.createElement("div"); v.className = "lc-jv" + (kind ? " " + kind : ""); L.appendChild(v);
  requestAnimationFrame(() => v.classList.add("on")); setTimeout(() => v.classList.remove("on"), ms); setTimeout(() => v.remove(), ms + 900); return v;
}
export function areaBanner(name, kind) {
  const L = layer(); if (!L) return; J.bannerAt = now(); J.stats.areas++;
  vignette("", 2600);
  const b = document.createElement("div"); b.className = ART.orn ? "lc-jb orn" : "lc-jb";
  b.innerHTML = ART.orn ? `<small>You enter</small><span></span><em></em><i>${KIND[kind] || ""}</i>` : `<small>You enter</small><span></span><i>— ✦ ${KIND[kind] || ""} ✦ —</i>`; b.querySelector("span").textContent = name; L.appendChild(b);
  requestAnimationFrame(() => b.classList.add("on")); setTimeout(() => b.classList.remove("on"), 2700); setTimeout(() => b.remove(), 3600);
}
function tickArea(s, me) {
  if (now() - J.areaAt < 600) return; J.areaAt = now();
  if (J.R.initAt && now() - J.R.initAt < 2500) return;
  for (const a of areasOf(s)) {
    if (J.seen.has(a.n) || me[0] < a.bb[0] || me[0] > a.bb[2] || me[1] < a.bb[1] || me[1] > a.bb[3] || !pointIn(a.pts, me[0], me[1])) continue;
    J.seen.add(a.n); if (now() - J.bannerAt > 4000) areaBanner(a.n, a.k); break;
  }
}

// ---------- radar ping: a faint ring sweeps out from the walker when loot is near but out of reach ----------
export function ping(force) {
  const F = window.__lcFx, me = J.R && J.R.me; if (!me || !F || F.stage) return false;
  if (!force) { let any = false; for (const o of F.chests.values()) { const d = Math.hypot(o.x - me[0], o.y - me[1]); if (d > 20 && d < JCFG.pingRange && !F.opening.has(o.id)) { any = true; break; } } if (!any) for (const id of F.revealed) { const o = F.caches.get(id); if (o && Math.hypot(o.x - me[0], o.y - me[1]) > 15) { any = true; break; } } if (!any) return false; }
  ring(me[0], me[1], JCFG.pingCol, { r0: 0.6, r1: JCFG.pingRange, ms: JCFG.pingMs, op: 0.42, z: 0.09 });
  F.ping = { t0: now(), x: me[0], y: me[1], v: JCFG.pingRange / (JCFG.pingMs / 1000) }; J.pingAt = now(); J.stats.pings++; return true;
}

// ---------- events ----------
function init() {
  if (J.inited) return; J.inited = true; art();
  window.addEventListener("lifecraft:haunt", (e) => { try { const d = e.detail || {}; if (!d.pos || !J.s || !J.s.toM) return; const [x, y] = J.s.toM(d.pos.lat, d.pos.lng); hauntFlash(x, y, !!d.big); } catch {} });
  window.addEventListener("lifecraft:hauntclaimed", (e) => { try { const d = e.detail || {}; if (!d.pos || !J.s || !J.s.toM) return; const [x, y] = J.s.toM(d.pos.lat, d.pos.lng); ring(x, y, 0xcfc4ff, { r0: 0.3, r1: 5, ms: 800, op: 0.8 }); pop(x, y, 0xb59cff, 3, ["bone"]); toast(x, y, 1.8, "Banished", "", JCFG.hauntCol); } catch {} });
}
// Chest / cache opening (called by worldfx at the burst moment; render only)
const RWORD = { common: "Chest opened", uncommon: "Chest opened", rare: "Rare chest!", epic: "Epic chest!", legendary: "Legendary chest!" };
export function chestBurst(o, col) {
  const cache = o.kind === "cache", r = RARE[o.rarity] || 0;
  ring(o.x, o.y, col, { r0: 0.4, r1: cache ? 3.5 : 4 + r * 1.5, ms: 650, op: 0.95 });
  if (r >= 2) ring(o.x, o.y, 0xffffff, { r0: 0.3, r1: 2.5 + r, ms: 500, op: 0.5, delay: 90 });
  pop(o.x, o.y, col, cache ? 2 : 1 + r + (r >= 3 ? 2 : 0), cache ? ["rune", "coin"] : r >= 2 ? ["gem", "coin", "coin"] : ["coin"]);
  toast(o.x, o.y, 1.7, cache ? "Cache unearthed" : RWORD[o.rarity] || RWORD.common, cache ? "" : "r-" + o.rarity, col);
  kick(JCFG.kickPx * (cache ? 0.7 : 1 + r * 0.35));
}

export function tick(R, s, dt, me) {
  J.R = R; J.s = s; init(); if (!me) return;
  const F = window.__lcFx, staged = !!(F && F.stage);
  if (s.level != null) { if (J.level != null && s.level > J.level && !staged) levelUp(s.level); J.level = s.level; }
  tickRings(); tickPops(); tickToasts(); tickFlashes(); tickAura(me);
  if (!staged) { tickTrail(me); tickArea(s, me); } else if (J.trail) J.trail.p.visible = J.trail.glow.visible = false;
  tickCircle(F, dt);
  if (!staged && now() - J.pingAt > JCFG.pingEvery && (!J.R.initAt || now() - J.R.initAt > 3000)) { if (!ping()) J.pingAt = now() - JCFG.pingEvery + 2000; }
  if (F && F.ping && now() - F.ping.t0 > JCFG.pingMs + 300) F.ping = null;
}
export function busy() { return !!(J.rings.length || J.pops.length || J.toasts.length || J.flashes.length || J.aura || J.kick || (J.trail && J.trail.p.visible) || J.circ); }
export function stats() { return { ...J.stats, live: { rings: J.rings.length, pops: J.pops.length, toasts: J.toasts.length, circling: J.circ ? J.circ.birds.length : 0, trail: !!(J.trail && J.trail.p.visible) } }; }
