// LifeCraft haunts: random, weighted, cooldown-limited spooky events on the 3D map (city + rural), some lootable.
// RENDER + EVENTS ONLY. Fires window CustomEvents:
//   lifecraft:haunt        {id, type, big, lootable, pos:{lat,lng}, level}
//   lifecraft:hauntclaimed {id, type, pos:{lat,lng}, how:"tap"|"chase"|"reach"}   -> app.js / hauntloot.js grants any reward
//   lifecraft:haunttap     {id, type, lootable, pos}  on every tap of a haunt mark (before claim / toofar)
// Player respect: LifeCraftMap.setScareLevel(0..3) (0 = off; stored in localStorage "lifecraft.scares", shared with hauntloot.js; the old "lc.scareLevel" is migrated once), nothing while a
// battle is staged / a modal is open / the page is hidden, one BIG scare per ~3 min, no strobe (every light change is a
// single slow fade), haptics are one short pulse. Dev: LifeCraftMap.debugHaunt(type) triggers deterministically.
import * as THREE from "./vendor/three.module.min.js";
import { spriteFor, makeBillboard, manifest, entry, freeTree } from "./sprites25d.js";

export const HCFG = {
  baseRate: 1 / 70,              // expected events per second at scare level 2, player level 0
  levelMul: [0, 0.45, 1, 1.6],   // scare level 0..3
  bigCooldownMs: 180000, smallCooldownMs: 25000, typeCooldownMs: 120000,
  lootChance: { lantern: 1, wisp: 1, mimic: 1, ravens: 0.25, rider: 0.35, pumpjack: 0.2 }
};
const TYPES = {
  face:      { big: true,  w: 3, needs: "house" },
  sprint:    { big: true,  w: 4 },
  ravens:    { big: false, w: 5 },
  hands:     { big: true,  w: 3 },
  eyes:      { big: true,  w: 3 },
  rider:     { big: true,  w: 3, needs: "gravel" },
  elevator:  { big: true,  w: 3, needs: "elevator" },
  whisper:   { big: false, w: 5 },
  lantern:   { big: false, w: 3, loot: true },
  mimic:     { big: true,  w: 2, loot: true },
  pumpjack:  { big: false, w: 3, needs: "pumpjack" },
  wisp:      { big: false, w: 2, loot: true, needs: "cache" }
};
export const HAUNT_TYPES = Object.keys(TYPES);
const SCARE_KEY = "lifecraft.scares";
const H = { level: readLevel(), lastBig: -1e12, lastAny: -1e12, lastType: {}, live: [], seq: 0, R: null, s: null, cam: null, shake: 0, zoom: 0, vig: 0, log: [], tickAcc: 0, rnd: Math.random };
window.__lcHaunt = H;
export function migrateScareKey() { try { const o = localStorage.getItem("lc.scareLevel"); if (o != null) { if (localStorage.getItem(SCARE_KEY) == null) localStorage.setItem(SCARE_KEY, String(Math.max(0, Math.min(3, +o | 0)))); localStorage.removeItem("lc.scareLevel"); } } catch {} }
function readLevel() { migrateScareKey(); try { const v = localStorage.getItem(SCARE_KEY); return v == null ? 2 : Math.max(0, Math.min(3, +v | 0)); } catch { return 2; } }
export function setScareLevel(n) { H.level = Math.max(0, Math.min(3, Math.round(+n) || 0)); try { localStorage.setItem(SCARE_KEY, String(H.level)); } catch {} if (!H.level) clearAll(); return H.level; }
export function scareLevel() { return H.level; }
const emit = (type, detail) => { try { window.dispatchEvent(new CustomEvent("lifecraft:" + type, { detail })); } catch {} };
const sound = (n) => { try { const S = window.LifeCraftSound; if (S && typeof S.play === "function") S.play(n); } catch {} };
function blocked() {
  if (!H.level || document.hidden) return "off";
  try { if (window.__lcFxApi && __lcFxApi.staged()) return "battle"; } catch {}
  const m = document.getElementById("modal"); if (m && !m.hidden && m.childElementCount) return "modal";
  if (document.querySelector(".sheet.open, dialog[open]")) return "modal";
  return null;
}
// metres <-> lat/lng around the player (local linearisation of s.toM)
function posOf(x, y) {
  const s = H.s, me = (typeof stand === "function" && stand()) || null; if (!s || !me) return null;
  const a = s.toM(me.lat, me.lng), b = s.toM(me.lat + 0.001, me.lng + 0.001), ky = (b[1] - a[1]) / 0.001, kx = (b[0] - a[0]) / 0.001;
  return { lat: +(me.lat + (y - a[1]) / ky).toFixed(6), lng: +(me.lng + (x - a[0]) / kx).toFixed(6) };
}
function ctx() {
  const R = H.R, me = R.me, c = R.camW || [me[0], me[1] + 10];
  let fx = me[0] - c[0], fy = me[1] - c[1]; const L = Math.hypot(fx, fy) || 1; fx /= L; fy /= L; // forward (away from camera)
  return { me, f: [fx, fy], side: [-fy, fx], ahead: (d, o = 0) => [me[0] + fx * d - fy * o, me[1] + fy * d + fx * o] };
}
function available(type) {
  const R = H.R, n = TYPES[type].needs; if (!R) return false;
  if (!n) return true;
  const ru = R.rural || {};
  if (n === "house") return (R.occ || []).some((o) => Math.hypot((o.x0 + o.x1) / 2 - R.me[0], (o.y0 + o.y1) / 2 - R.me[1]) < 45);
  if (n === "elevator") return ru.elevators > 0;
  if (n === "pumpjack") return ru.pumpjacks > 0;
  if (n === "gravel") return (R.gravel || []).length > 0;
  if (n === "cache") return !!nearestCache();
  return true;
}
function nearestCache() {
  const F = window.__lcFx, me = H.R && H.R.me; if (!F || !me) return null; let best = null;
  for (const c of (F.lastProps && F.lastProps.caches) || []) { const p = H.s.toM(c.lat, c.lng), d = Math.hypot(p[0] - me[0], p[1] - me[1]); if (d < 260 && (!best || d < best.d)) best = { c, x: p[0], y: p[1], d }; }
  return best;
}
// ---------- scare effects (never blocking, no strobe) ----------
function vignette() {
  let v = document.getElementById("haunt-vignette");
  if (!v) { v = document.createElement("div"); v.id = "haunt-vignette"; v.setAttribute("aria-hidden", "true"); (document.getElementById("world") || document.body).appendChild(v); }
  return v;
}
function scare(k) {
  k = Math.min(1, k * (H.level / 2));
  H.shake = Math.max(H.shake, 0.5 * k); H.zoom = Math.max(H.zoom, 0.07 * k); H.vig = Math.max(H.vig, k);
  try { if (navigator.vibrate && H.level >= 2) navigator.vibrate(k > 0.6 ? 60 : 30); } catch {}
}
export function cameraFx(cam, dt) {
  if (H.shake > 0.001) { const a = H.shake * 6; cam.position.x += (Math.random() - 0.5) * a; cam.position.y += (Math.random() - 0.5) * a; H.shake = Math.max(0, H.shake - dt * 1.4); }
  const z = 1 + Math.sin(Math.min(1, H.zoom / 0.07) * Math.PI / 2) * H.zoom; if (cam.zoom !== z) { cam.zoom = z; cam.updateProjectionMatrix(); }
  H.zoom = Math.max(0, H.zoom - dt * 0.12);
  const v = H.vig > 0.01 || document.getElementById("haunt-vignette") ? vignette() : null;
  if (v) { v.style.opacity = H.vig.toFixed(3); H.vig = Math.max(0, H.vig - dt * 0.45); } // one slow fade, never flashing
}
// ---------- shared procedural bits ----------
let SH = null;
function sh() {
  if (SH) return SH;
  const cv = document.createElement("canvas"); cv.width = 64; cv.height = 128; const g = cv.getContext("2d");
  g.fillStyle = "#050303"; g.beginPath(); g.ellipse(32, 20, 11, 13, 0, 0, 7); g.fill(); g.beginPath(); g.moveTo(14, 36); g.lineTo(50, 36); g.lineTo(58, 128); g.lineTo(6, 128); g.fill();
  const sil = new THREE.CanvasTexture(cv); sil.colorSpace = THREE.SRGBColorSpace;
  SH = { sil, plane: new THREE.PlaneGeometry(1, 1).rotateX(Math.PI / 2), black: new THREE.MeshBasicMaterial({ map: sil, transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: true }),
    red: new THREE.MeshBasicMaterial({ color: 0xff2414, fog: false }), ember: new THREE.MeshBasicMaterial({ color: 0xffb040, fog: false }), dark: new THREE.MeshLambertMaterial({ color: 0x1a120e }),
    bone: new THREE.MeshLambertMaterial({ color: 0x8a7a66 }), wisp: new THREE.MeshBasicMaterial({ color: 0x9fd8ff, transparent: true, opacity: 0.8, blending: THREE.AdditiveBlending, depthWrite: false }),
    eye: new THREE.SphereGeometry(0.07, 6, 4), ball: new THREE.SphereGeometry(0.22, 8, 6), finger: new THREE.ConeGeometry(0.05, 0.5, 5).rotateX(Math.PI / 2).translate(0, 0, 0.25), palm: new THREE.BoxGeometry(0.22, 0.12, 0.5).translate(0, 0, 0.25),
    bird: new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute([0, 0.3, 0, -0.5, -0.1, 0, 0.5, -0.1, 0], 3)), birdMat: new THREE.MeshBasicMaterial({ color: 0x080606, side: THREE.DoubleSide }) };
  return SH;
}
function silhouette(h) { const m = new THREE.Mesh(sh().plane, sh().black); m.scale.set(h * 0.5, 1, h); m.position.z = h / 2; const g = new THREE.Group(); g.add(m); g.userData.bb = true; return g; }
// haunt type -> ArtBot sprite (assets/sprites/<category>/<name>, see manifest.json)
export const HAUNT_ART = { face: "haunts/window_face", sprint: "haunts/shadow_runner", ravens: "ravens/raven_flock", hands: "haunts/ground_hands", eyes: "haunts_ab2/red_eyes",
  rider: "haunts/headless_rider", wagon: "haunts/ghost_wagon", elevator: "haunts/elevator_scream", whisper: "haunts/whisper_vignette", lantern: "haunts/cursed_lantern",
  mimic: "chests/mimic", pumpjack: "haunts/pumpjack_lurch", wisp: "haunts/wisp_trail", dust: "haunts_ab2/dust_gust" }; // Artbot2 FX (haunts_ab2, height_m = full frame height); ArtBot haunts/ghost_wagon stays the wagon
const live = new Set();
function billboardOr(type, h, fallback, opts = {}) { // ArtBot sprite when it exists, else the procedural fallback (kept in place until it lands)
  const g = new THREE.Group(); if (fallback) g.add(fallback());
  const [cat, name] = (HAUNT_ART[type] || "haunts/" + type).split("/");
  const fb = cat === "haunts_ab2" && name === "red_eyes" ? "haunts" : null; // older red_eyes until haunts_ab2 resolves
  spriteFor(cat, name).then((d) => d || (fb ? spriteFor(fb, name) : null)).then((def) => { if (!def || g.userData.dead) return;
    const ab2 = /haunts_ab2\//.test(def.dir || ""), clip = ab2 ? opts.clip || (def.meta.clips && Object.keys(def.meta.clips)[0]) : opts.clip;
    // haunts_ab2 height_m is the full cell height: keep it, scaled by how much bigger/smaller the caller wanted than the old art
    const b = makeBillboard(def, Object.assign({ height: h, heightScale: ab2 ? opts.ab2Scale || 1 : 1, puppet: { bob: 0 } }, opts)); if (clip) b.play(clip); g.clear(); g.add(b.node); g.userData.sprite = b; b.owner = g; live.add(b); g.userData.onSprite && g.userData.onSprite(b); });
  return g;
}
function tickSprites(dt) { const c = H.R && H.R.camW, cp = c ? { x: c[0], y: c[1] } : null; for (const b of live) { if (b.owner.userData.dead) { b.release(); live.delete(b); continue; } b.update(dt, cp); } }
function faceCam(o) { const c = H.R.camW; if (!c) return; const wp = o.position; o.rotation.z = Math.atan2(c[1] - wp.y, c[0] - wp.x) + Math.PI / 2; }
// whisper_vignette: full-screen overlay stepped through the atlas as a CSS background (no WebGL; no flashing: 6 fps, faded)
let WV;
function whisperOverlay() {
  if (WV === null) return null;
  if (!WV) { WV = null; spriteFor("haunts", "whisper_vignette").then((d) => { WV = d ? { meta: d.meta, url: d.sheet.maps.albedo && d.sheet.maps.albedo.url } : null; if (WV && !WV.url) WV = null; }); return null; }
  const { meta, url } = WV, el = document.createElement("div"); el.className = "haunt-vignette-art";
  el.style.backgroundImage = "url(" + url + ")"; el.style.backgroundSize = meta.cols * 100 + "% " + meta.rows * 100 + "%";
  const c = Object.values(meta.clips)[0];
  return { el, step(e) { const i = c.start + (Math.floor(e * c.fps) % c.count), col = i % meta.cols, row = Math.floor(i / meta.cols); el.style.backgroundPosition = (meta.cols > 1 ? col / (meta.cols - 1) * 100 : 0) + "% " + (meta.rows > 1 ? row / (meta.rows - 1) * 100 : 0) + "%"; } };
}
// ---------- events ----------
const RUN = {
  face() { // a pale face presses to a window of the nearest house wall facing you, then withdraws
    const R = H.R, me = R.me; let best = null;
    for (const o of R.occ || []) { const cx = (o.x0 + o.x1) / 2, cy = (o.y0 + o.y1) / 2, d = Math.hypot(cx - me[0], cy - me[1]); if (d < 45 && d > 6 && (!best || d < best.d)) best = { o, cx, cy, d }; }
    if (!best) return null;
    const { o, cx, cy } = best, dx = me[0] - cx, dy = me[1] - cy, L = Math.hypot(dx, dy), r = Math.min(o.x1 - o.x0, o.y1 - o.y0) / 2 + 0.15;
    const x = cx + dx / L * r, y = cy + dy / L * r, root = billboardOr("face", 0.9, () => { const g = new THREE.Group(); const f = new THREE.Mesh(new THREE.SphereGeometry(0.3, 10, 8), new THREE.MeshBasicMaterial({ color: 0xcfc6b8, fog: true })); f.scale.set(1, 0.6, 1.25); f.position.z = 0.3; const e1 = new THREE.Mesh(sh().eye, sh().red), e2 = e1.clone(); e1.position.set(-0.1, -0.2, 0.42); e2.position.set(0.1, -0.2, 0.42); g.add(f, e1, e2); return g; });
    root.position.set(x, y, Math.min(o.h - 0.8, 2.4)); root.rotation.z = Math.atan2(dy, dx) + Math.PI / 2;
    return { root, x, y, dur: 3.2, big: true, scareAt: 0.25, tick(e, k) { root.scale.setScalar(Math.min(1, k * 6) * (k > 0.8 ? (1 - k) * 5 : 1)); } };
  },
  sprint() { // a shadow figure sprints across the road ahead and vanishes
    const c = ctx(), [ax, ay] = c.ahead(16, -12), root = billboardOr("sprint", 2.1, () => silhouette(2.1));
    return { root, x: ax, y: ay, dur: 1.6, big: true, scareAt: 0.15, tick(e, k) { const p = c.ahead(16, -12 + k * 24); root.position.set(p[0], p[1], 0); faceCam(root); root.visible = k < 0.92; } };
  },
  ravens() { // a flock bursts from the nearest dead tree (or the verge) and scatters into the fog
    const c = ctx(), [x, y] = c.ahead(10, 4), S = sh(), n = 14, inst = new THREE.InstancedMesh(S.bird, S.birdMat, n), root = new THREE.Group(); root.add(inst);
    const v = Array.from({ length: n }, (_, i) => [Math.cos(i * 2.4) * (2 + (i % 3)), Math.sin(i * 2.4) * (2 + (i % 3)), 3 + (i % 4)]), M = new THREE.Matrix4();
    sound("raven");
    const fl = billboardOr("ravens", 3.2, null, { clip: "flock_burst" }); fl.position.set(x, y, 0.5); root.add(fl); fl.userData.onSprite = (b) => { b.play("flock_burst", true); inst.visible = false; };
    return { root, x, y, dur: 3.5, big: false, scareAt: 0.05, loot: H.rnd() < HCFG.lootChance.ravens, tick(e, k) { for (let i = 0; i < n; i++) { const t = k * 3.5; M.makeRotationZ(Math.atan2(v[i][1], v[i][0]) + Math.sin(t * 20 + i) * 0.4); M.setPosition(x + v[i][0] * t, y + v[i][1] * t, 2.5 + v[i][2] * t * 0.8); inst.setMatrixAt(i, M); } inst.instanceMatrix.needsUpdate = true; } };
  },
  hands() { // hands claw out of the ground near the player and sink back
    const c = ctx(), S = sh(), root = new THREE.Group(), hs = [];
    for (let i = 0; i < 5; i++) { const g = new THREE.Group(); g.add(new THREE.Mesh(S.palm, S.bone)); for (let f = 0; f < 4; f++) { const m = new THREE.Mesh(S.finger, S.bone); m.position.set(-0.08 + f * 0.055, 0, 0.5); m.rotation.y = (f - 1.5) * 0.15; g.add(m); } const a = i * 1.26 + 0.4, r = 2.2 + (i % 2) * 1.1; g.position.set(c.me[0] + Math.cos(a) * r, c.me[1] + Math.sin(a) * r, -0.9); g.rotation.z = a; root.add(g); hs.push(g); }
    for (let i = 0; i < 3; i++) { const a = i * 2.1 + 0.4, hb = billboardOr("hands", 1.1, null); hb.position.set(c.me[0] + Math.cos(a) * 2.4, c.me[1] + Math.sin(a) * 2.4, 0); root.add(hb); hb.userData.onSprite = (b) => { b.play("ground_hands", true); hs.forEach((g) => (g.visible = false)); }; }
    return { root, x: c.me[0], y: c.me[1], dur: 3.4, big: true, scareAt: 0.2, tick(e, k) { const up = k < 0.3 ? k / 0.3 : k > 0.75 ? (1 - k) / 0.25 : 1; hs.forEach((g, i) => { g.position.z = -0.95 + up * 0.95; g.rotation.x = Math.sin(e * 9 + i) * 0.25 * up; }); } };
  },
  eyes() { // the lights fade out (one slow fade) and red eyes open in the fog, then the lights return
    const c = ctx(), S = sh(), root = new THREE.Group(), pairs = [];
    for (let i = 0; i < 6; i++) { const [x, y] = c.ahead(18 + i * 3, (i - 2.5) * 5); const g = new THREE.Group(); const a = new THREE.Mesh(S.eye, S.red), b = a.clone(); a.position.x = -0.12; b.position.x = 0.12; g.add(a, b); g.position.set(x, y, 1.6 + (i % 3) * 0.3); g.scale.setScalar(0.001); root.add(g); pairs.push(g); if (i % 2 === 0) { const sb = billboardOr("eyes", 0.8, null, { ab2Scale: 0.5 }); sb.position.set(0, 0, -0.4); g.add(sb); sb.userData.onSprite = () => { a.visible = b.visible = false; }; } }
    const R = H.R, t0 = R.torch ? R.torch.intensity : 0;
    return { root, x: c.me[0], y: c.me[1], dur: 5, big: true, scareAt: 0.35,
      tick(e, k) { const dim = k < 0.25 ? k / 0.25 : k > 0.8 ? (1 - k) / 0.2 : 1; if (R.torch) R.torch.intensity = t0 * (1 - 0.85 * dim); pairs.forEach((g, i) => { faceCam(g); g.scale.setScalar(Math.max(0.001, dim * (k > 0.3 + i * 0.03 ? 1 : 0))); }); },
      end() { if (R.torch) R.torch.intensity = t0; } };
  },
  rider() { // a headless rider / ghost wagon crosses the nearest gravel range road
    const R = H.R, me = R.me; let seg = null, bd = 1e9;
    for (const sg of R.gravel || []) { const mx = (sg[0] + sg[2]) / 2, my = (sg[1] + sg[3]) / 2, d = Math.hypot(mx - me[0], my - me[1]); if (d < bd && d < 90) { bd = d; seg = sg; } }
    if (!seg) return null;
    const S = sh(), root = billboardOr(H.rnd() < 0.35 ? "wagon" : "rider", 2.6, () => { const g = new THREE.Group(); const horse = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.7, 0.9).translate(0, 0, 1.4), S.dark); const body = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.4, 0.9).translate(0, 0, 2.25), S.dark); const lamp = new THREE.Mesh(S.ball, S.ember); lamp.position.set(0.6, 0.35, 2.2); g.add(horse, body, lamp); for (const lx of [-0.8, 0.8]) g.add(new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.15, 1.1).translate(lx, 0, 0.55), S.dark)); return g; });
    const [x0, y0, x1, y1] = seg, ang = Math.atan2(y1 - y0, x1 - x0);
    const dust = billboardOr("dust", 2.2, null, { clip: "gust", ab2Scale: 0.6 }); dust.position.set(-2.8, 0, 0); root.add(dust); // Artbot2 dust gust trails the rider / wagon (additive)
    return { root, x: x0, y: y0, dur: 6, big: true, scareAt: 0.3, loot: H.rnd() < HCFG.lootChance.rider, tick(e, k) { root.position.set(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, Math.abs(Math.sin(e * 7)) * 0.15); root.rotation.z = ang; root.visible = k < 0.96; } };
  },
  elevator() { // the grain elevator screams; its windows bleed red light (single swell, no flicker)
    const RM = window.__lcRuralMats && __lcRuralMats(); const R = H.R, el = R.ruralSpots && R.ruralSpots.elev && R.ruralSpots.elev[0]; if (!el) return null;
    const light = new THREE.PointLight(0xff1a0a, 0, 40, 1.2); light.position.set(el[0], el[1], 16); const root = new THREE.Group(); root.add(light); sound("scream");
    const sc = billboardOr("elevator", 14, null); sc.position.set(el[0] + 0.5, el[1] + 0.5, 0); root.add(sc);
    const w = RM && RM.win, e0 = w ? w.emissiveIntensity : 0;
    return { root, x: el[0], y: el[1], dur: 6, big: true, scareAt: 0.2, tick(e, k) { const s = Math.sin(k * Math.PI); light.intensity = 120 * s; if (w) w.emissiveIntensity = e0 + 3 * s; }, end() { if (w) w.emissiveIntensity = e0; } };
  },
  whisper() { // a whisper at the phone's edge
    const side = H.rnd() < 0.5 ? "left" : "right", d = document.createElement("div"); d.className = "haunt-whisper " + side; d.setAttribute("aria-live", "polite");
    const lines = ["…turn around…", "…it sees your lantern…", "…we were here first…", "…don't walk the range road…", "…closer…"]; d.textContent = lines[Math.floor(H.rnd() * lines.length)];
    (document.getElementById("world") || document.body).appendChild(d); sound("whisper");
    const ov = whisperOverlay(); if (ov) d.appendChild(ov.el);
    return { root: null, dom: d, x: H.R.me[0], y: H.R.me[1], dur: 4, big: false, scareAt: 0, soft: 0.25, tick(e, k) { d.style.opacity = String(Math.sin(k * Math.PI)); if (ov) ov.step(e); } };
  },
  lantern() { // a cursed lantern drifts away at walking pace; chase it (within 6 m) or tap it close
    const c = ctx(), S = sh(), root = billboardOr("lantern", 0.6, () => { const g = new THREE.Group(); g.add(new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.28, 0.4), S.ember)); const l = new THREE.PointLight(0xffa040, 18, 12, 1.5); g.add(l); return g; });
    let [x, y] = c.ahead(14, 3); const dir = [c.f[0], c.f[1]];
    return { root, x, y, dur: 60, shift(dx, dy) { x += dx; y += dy; }, big: false, scareAt: -1, loot: true, chase: 6, tap: 50,
      tick(e, k, ev) { const d = Math.hypot(x - H.R.me[0], y - H.R.me[1]); const sp = d < 20 ? 1.1 : 0.2; x += dir[0] * sp * H.dt + Math.sin(e * 0.7) * 0.02; y += dir[1] * sp * H.dt + Math.cos(e * 0.6) * 0.02; ev.x = x; ev.y = y; root.position.set(x, y, 1.6 + Math.sin(e * 2) * 0.3); } };
  },
  mimic() { // a chest waits ahead; walk within 5 m and it snaps (then it can be looted)
    const c = ctx(), S = sh(), [x, y] = c.ahead(14, -2), root = new THREE.Group();
    const box = new THREE.Mesh(new THREE.BoxGeometry(1, 0.6, 0.6).translate(0, 0, 0.3), S.dark), lid = new THREE.Group(), lm = new THREE.Mesh(new THREE.BoxGeometry(1, 0.6, 0.18).translate(0, 0.3, 0.09), S.dark); lid.position.set(0, -0.3, 0.6); lid.add(lm);
    for (let i = 0; i < 7; i++) { const t = new THREE.Mesh(new THREE.ConeGeometry(0.05, 0.16, 4).rotateX(-Math.PI / 2), S.bone); t.position.set(-0.42 + i * 0.14, 0.58, 0); lid.add(t); }
    const eyes = new THREE.Group(); const e1 = new THREE.Mesh(S.eye, S.red), e2 = e1.clone(); e1.position.set(-0.2, -0.31, 0.45); e2.position.set(0.2, -0.31, 0.45); eyes.add(e1, e2); eyes.visible = false;
    root.add(box, lid, eyes);
    let msp = null; const mg = billboardOr("mimic", 1.1, null, { faceMirror: true }); root.add(mg); mg.userData.onSprite = (b) => { msp = b; box.visible = lid.visible = false; eyes.position.z = 9; };
    root.position.set(x, y, 0); root.rotation.z = Math.atan2(c.me[1] - y, c.me[0] - x) + Math.PI / 2;
    let snapped = -1;
    return { root, x, y, dur: 90, big: true, scareAt: -1, loot: true, tap: 6, needSnap: true,
      tick(e, k, ev) { const d = Math.hypot(ev.x - H.R.me[0], ev.y - H.R.me[1]);
        if (snapped < 0 && d < 5) { snapped = e; eyes.visible = true; if (msp) { msp.play("snap_open", true); setTimeout(() => msp.play("chomp"), 700); } scare(1); sound("mimic"); ev.snapped = true; H.lastBig = performance.now(); emit("haunt", Object.assign({}, ev.detail, { phase: "snap" })); }
        if (snapped >= 0) { const t = e - snapped; lid.rotation.x = -Math.abs(Math.sin(Math.min(1.2, t) * 9)) * 0.9 * Math.max(0, 1 - t / 1.2); root.position.z = Math.max(0, Math.sin(Math.min(1, t * 2) * Math.PI) * 0.4); } } };
  },
  pumpjack() { // a dead pumpjack lurches to life for a few strokes, groaning
    const R = H.R, pj = R.ruralSpots && R.ruralSpots.pump && R.ruralSpots.pump[0]; if (!pj) return null;
    const light = new THREE.PointLight(0xff4010, 0, 20, 1.4); light.position.set(pj[0], pj[1], 4); const root = new THREE.Group(); root.add(light); sound("creak");
    const beam = R.group && R.group.children.find((m) => m.name === "rural-pumpjack");
    const lj = billboardOr("pumpjack", 4.2, null); lj.position.set(pj[0] + 0.3, pj[1] + 0.3, 0); root.add(lj);
    return { root, x: pj[0], y: pj[1], dur: 4.5, big: false, scareAt: 0.1, soft: 0.35, loot: H.rnd() < HCFG.lootChance.pumpjack, tick(e, k) { light.intensity = 30 * Math.sin(k * Math.PI); if (beam) beam.rotation.y = Math.sin(e * 3) * 0.02 * Math.sin(k * Math.PI); }, end() { if (beam) beam.rotation.y = 0; } };
  },
  wisp() { // a will-o'-wisp trail leads to a hidden loot cache (reveals it)
    const nc = nearestCache(); if (!nc) return null;
    const S = sh(), root = new THREE.Group(), me = H.R.me, n = 7, balls = [];
    for (let i = 0; i < n; i++) { const m = new THREE.Mesh(S.ball, S.wisp); const k = (i + 1) / (n + 1); m.position.set(me[0] + (nc.x - me[0]) * k, me[1] + (nc.y - me[1]) * k, 1.2); root.add(m); balls.push(m); if (i % 2 === 0) { const wb = billboardOr("wisp", 1.4, null); wb.position.copy(m.position); wb.position.z = 0.2; root.add(wb); wb.userData.onSprite = () => { m.visible = false; }; } }
    try { window.__lcFxApi && __lcFxApi.revealCaches([nc.c.id]); } catch {}
    return { root, x: nc.x, y: nc.y, dur: 40, big: false, scareAt: -1, loot: true, chase: 8, cacheId: nc.c.id, tick(e) { balls.forEach((b, i) => { b.position.z = 1.1 + Math.sin(e * 2 + i) * 0.25; b.scale.setScalar(0.7 + 0.3 * Math.sin(e * 1.3 + i * 0.9)); }); } };
  }
};
// ---------- lifecycle ----------
function start(type, forced) {
  const T = TYPES[type]; if (!T || !H.R || !H.s) return null;
  const ev = RUN[type](); if (!ev) return null;
  const id = "haunt-" + type + "-" + (++H.seq), now = performance.now();
  ev.id = id; ev.type = type; ev.t0 = now; ev.lootable = !!(T.loot || ev.loot);
  ev.detail = { id, type, big: !!T.big, lootable: ev.lootable, pos: posOf(ev.x, ev.y), level: H.level, forced: !!forced };
  if (ev.cacheId) ev.detail.cacheId = ev.cacheId;
  if (ev.root) H.R.world.add(ev.root);
  H.live.push(ev); H.lastAny = now; H.lastType[type] = now; if (T.big && !ev.needSnap) H.lastBig = now;
  H.log.push(ev.detail); if (H.log.length > 40) H.log.shift();
  emit("haunt", ev.detail);
  if (ev.scareAt === 0) scare(ev.soft || 0.5);
  if (ev.lootable) tapFor(ev);
  return ev.detail;
}
function finish(ev) {
  if (ev.root && ev.root.parent) ev.root.parent.remove(ev.root);
  if (ev.root) { ev.root.traverse((n) => { n.userData.dead = true; }); try { freeTree(ev.root, SH); } catch (e) {} } // per-haunt fallback meshes (faces, riders, lanterns, mimic) were never disposed
  if (ev.dom) ev.dom.remove(); if (ev.btn) ev.btn.remove(); if (ev.end) try { ev.end(); } catch {}
  H.live = H.live.filter((x) => x !== ev);
}
export function claim(id, how) {
  const ev = H.live.find((x) => x.id === id); if (!ev || !ev.lootable || ev.claimed) return false;
  if (ev.needSnap && !ev.snapped) return false;
  ev.claimed = true; emit("hauntclaimed", { id: ev.id, type: ev.type, pos: posOf(ev.x, ev.y), how: how || "tap", cacheId: ev.cacheId });
  sound("loot"); setTimeout(() => finish(ev), 300); return true;
}
function tapFor(ev) {
  const layer = document.querySelector("#world .fx-taps") || document.getElementById("world"); if (!layer) return;
  const b = document.createElement("button"); b.className = "fx-tap haunt-tap"; b.type = "button"; b.textContent = { lantern: "Cursed lantern", wisp: "Wisp trail", mimic: "Mimic", ravens: "Dropped trinket", rider: "Rider's toll", pumpjack: "Oil-black relic" }[ev.type] || "Haunt";
  b.dataset.haunt = ev.id; b.addEventListener("click", (e) => { e.stopPropagation(); emit("haunttap", { id: ev.id, type: ev.type, lootable: !!ev.lootable, pos: posOf(ev.x, ev.y) }); const d = Math.hypot(ev.x - H.R.me[0], ev.y - H.R.me[1]); const need = ev.tap || 50; if (d <= need) claim(ev.id, "tap"); else emit("toofar", { id: ev.id, kind: "haunt", meters: Math.round(d), need }); });
  b.style.visibility = "hidden"; layer.appendChild(b); ev.btn = b;
}
const V = new THREE.Vector3();
function paintTap(ev) {
  const b = ev.btn; if (!b || !H.cam) return; H.R.world.updateMatrixWorld();
  V.set(ev.x, ev.y, 2).applyMatrix4(H.R.world.matrixWorld).project(H.cam);
  const on = V.z < 1 && Math.abs(V.x) < 1.1 && Math.abs(V.y) < 1.1 && (!ev.needSnap || ev.snapped);
  b.style.visibility = on ? "visible" : "hidden"; if (on) { b.style.left = ((V.x + 1) / 2 * H.s.W).toFixed(0) + "px"; b.style.top = ((1 - V.y) / 2 * H.s.H).toFixed(0) + "px"; }
}
function clearAll() { [...H.live].forEach(finish); }
function pick() {
  const now = performance.now(), canBig = now - H.lastBig > HCFG.bigCooldownMs;
  const list = HAUNT_TYPES.filter((t) => (canBig || !TYPES[t].big) && now - (H.lastType[t] || -1e12) > HCFG.typeCooldownMs && available(t));
  let sum = list.reduce((a, t) => a + TYPES[t].w, 0), r = H.rnd() * sum;
  for (const t of list) { r -= TYPES[t].w; if (r <= 0) return t; }
  return null;
}
// per frame from realm3d.js (after FX.update), before render
export function update(R, s, dt, cam) {
  H.R = R; H.s = s; H.dt = dt; H.cam = cam; tickSprites(dt); if (WV === undefined) whisperOverlay(); if (!H.pre && !H.preAt) H.preAt = performance.now() + 8000; /* haunt atlases (~13) wait until the first streets have drawn */ if (!H.pre && performance.now() > H.preAt) { H.pre = 1; manifest().then(() => { for (const v of Object.values(HAUNT_ART)) { const [c, n] = v.split("/"), e = entry(c, n); if (e) e.keep = true; spriteFor(c, n); } }); } // haunt atlases are small; preload so short scares show their art
  // the world origin re-anchors as the player walks: keep live haunts pinned to their spot on the ground
  if (s && s.toM) { if (!H.refLL && typeof stand === "function") { const p = stand(); if (p) H.refLL = { lat: p.lat, lng: p.lng }; } const ref = H.refLL ? s.toM(H.refLL.lat, H.refLL.lng) : [0, 0]; if (H.ref) { const dx = ref[0] - H.ref[0], dy = ref[1] - H.ref[1]; if (dx || dy) for (const ev of H.live) { ev.x += dx; ev.y += dy; if (ev.root) { ev.root.position.x += dx; ev.root.position.y += dy; } if (ev.shift) ev.shift(dx, dy); } } H.ref = ref; }
  const now = performance.now(), why = blocked();
  if (why && H.live.length && why !== "off") { /* pause: freeze events while battling / in a modal */ }
  else for (const ev of [...H.live]) {
    const e = (now - ev.t0) / 1000, k = Math.min(1, e / ev.dur);
    try { ev.tick && ev.tick(e, k, ev); } catch (err) { console.warn("haunt", ev.type, err); finish(ev); continue; }
    if (ev.scareAt > 0 && !ev.scared && k >= ev.scareAt) { ev.scared = true; scare(TYPES[ev.type].big ? 0.9 : (ev.soft || 0.4)); }
    if (ev.lootable && ev.chase && !ev.claimed && Math.hypot(ev.x - R.me[0], ev.y - R.me[1]) < ev.chase) claim(ev.id, "chase");
    if (ev.lootable && !ev.claimed && !ev.needSnap && now - (H.autoPickAt || 0) >= 500) {
      const d = Math.hypot(ev.x - R.me[0], ev.y - R.me[1]);
      if (d <= 50 && claim(ev.id, "reach")) H.autoPickAt = now;
    }
    paintTap(ev);
    if (k >= 1 && !ev.claimed) finish(ev);
  }
  if (why) return;
  H.tickAcc += dt; if (H.tickAcc < 1) return; const secs = H.tickAcc; H.tickAcc = 0;
  if (now - H.lastAny < HCFG.smallCooldownMs || H.live.some((e) => !e.lootable)) return;
  const lvl = (s && s.level) || 0, rate = HCFG.baseRate * HCFG.levelMul[H.level] * (1 + Math.min(1, lvl / 40));
  if (H.rnd() < rate * secs) { const t = pick(); if (t) start(t); }
}
// Dev / tests: trigger a type now (ignores random roll + cooldowns, still honours scare level 0 and battle/modal blocks).
export function debugHaunt(type) { const why = blocked(); if (why) return { blocked: why }; if (!RUN[type]) return { error: "unknown type" }; if (!available(type)) return { unavailable: type }; return start(type, true) || { unavailable: type }; }
export function state() { return { level: H.level, live: H.live.map((e) => ({ id: e.id, type: e.type, lootable: e.lootable, x: e.x, y: e.y, snapped: !!e.snapped, claimed: !!e.claimed })), lastBig: H.lastBig, lastAny: H.lastAny, log: H.log.slice(), blocked: blocked(), cfg: HCFG }; }
export function _setRng(fn) { H.rnd = fn || Math.random; }
window.__lcHauntApi = { setScareLevel, scareLevel, debugHaunt, claim, state, HAUNT_TYPES, HCFG, _setRng, available: (t) => !!(H.R && available(t)) };
