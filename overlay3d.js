// overlay3d.js - Artbot2 demon overlays (assets/overlays/<demon>/), picked by player level from overlays/index.json
// ("highest min_level <= level"). Grade: fog colour, sky tint and light tints, plus a one-pass LUT colour grade
// (post(): scene -> render target -> fullscreen quad sampling the 32^3 strip LUT; ~1 extra draw, 1 texture fetch pair).
// Kill switch window.__lcLut = false; also auto-off while the frame is over budget (adaptive, re-tries after 10 s).
// Decals: scattered, not tiled: each 8 m world cell gets a decal with probability = overlay.json density, with random
// rotation and scale_jitter, hashed by cell so it is stable; one InstancedMesh per decal (1 draw each) around the player.
// Level: a "lifecraft:level" CustomEvent {detail:{level}}, else window.LifeCraft.level(), else app state (read-only).
// Debug: window.__lcOverlay.force = "leviathan" | null.
import * as THREE from "./vendor/three.module.min.js";
const ROOT = "assets/overlays/";
const O = { idx: null, cur: null, name: "", level: null, force: null, base: null, decals: [], loading: "" };
window.__lcOverlay = O;
addEventListener("lifecraft:level", (e) => { const l = +(e.detail && e.detail.level); if (isFinite(l)) O.level = l; });
export function level() {
  if (O.level != null) return O.level;
  try { if (window.LifeCraft && typeof LifeCraft.level === "function") return +LifeCraft.level() || 0; } catch (_) {}
  try { const s = (0, eval)("typeof state !== 'undefined' ? state : null"); if (s && isFinite(s.level)) return +s.level; } catch (_) {} // eslint-disable-line no-eval
  return 0;
}
const J = (u) => fetch(u).then((r) => (r.ok ? r.json() : null)).catch(() => null);
export function pick(lv) {
  if (!O.idx) return ""; let best = "", m = -1;
  for (const [n, o] of Object.entries(O.idx.overlays || {})) if (o.min_level <= Math.max(1, lv) && o.min_level > m) { m = o.min_level; best = n; }
  return best;
}
async function load(name, phone) {
  const dir = ROOT + ((O.idx.overlays[name] || {}).dir || name + "/"), ov = await J(dir + "overlay.json"); if (!ov) return null;
  const fs = await J(dir + (ov.fog_sky || "fog_sky.json")); const L = new THREE.TextureLoader();
  // r11 load pass: decal textures (330 KB on phones, ember_cracks alone 238 KB) wait until the avatar is drawn (or 12 s):
  // they were fetched ahead of the player's own sheets on a cold start. fog / sky / LUT (a few KB) still apply at once.
  const decals = [], mk = () => (ov.decals || []).slice(0, 2).map((d, i) => { const t = L.load(dir + (phone && d.phone ? d.phone : d.albedo)); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.rotation = i * 0.785; t.center.set(0.5, 0.5); return { d, t }; });
  let lut = null;
  if (ov.lut && ov.lut.file) { lut = L.load(dir + ov.lut.file); lut.minFilter = lut.magFilter = THREE.LinearFilter; lut.generateMipmaps = false; lut.colorSpace = THREE.NoColorSpace; lut.userData.size = ov.lut.size || 32; }
  return { name, ov, fs: fs || {}, decals, lut, mk };
}
function apply(R, o) {
  const S = R.scene, hemi = R.hemi;
  if (!O.base) O.base = { fog: S.fog.color.clone(), bg: S.background && S.background.isColor ? S.background.clone() : null, hs: hemi && hemi.color.clone(), hi: hemi && hemi.intensity, mc: R.moon.color.clone(), mi: R.moon.intensity };
  for (const m of O.decals) { m.parent && m.parent.remove(m); m.material.map && m.material.map.dispose(); m.material.dispose(); m.geometry.dispose(); } O.decals = [];
  if (O.lut) O.lut.dispose(); O.lut = o ? o.lut : null;
  const B = O.base, mix = (a, hex, k) => a.clone().lerp(new THREE.Color(hex), k);
  if (!o) { S.fog.color.copy(B.fog); if (B.bg) S.background.copy(B.bg); if (hemi) { hemi.color.copy(B.hs); hemi.intensity = B.hi; } R.moon.color.copy(B.mc); R.moon.intensity = B.mi; O.name = ""; return; }
  const f = o.fs;
  if (f.fog && f.fog.color) S.fog.color.copy(mix(B.fog, f.fog.color, 0.75));
  if (B.bg && f.sky_tint) S.background.copy(mix(B.bg, f.sky_tint, 0.7));
  if (hemi && f.ambient_light) { hemi.color.copy(mix(B.hs, f.ambient_light.color, 0.6)); hemi.intensity = B.hi * (0.75 + 0.5 * (f.ambient_light.intensity || 0.5)); }
  if (f.rim_light) { R.moon.color.copy(mix(B.mc, f.rim_light.color, 0.55)); R.moon.intensity = B.mi * (0.7 + 0.4 * (f.rim_light.intensity || 0.8)); }
  O.pend = o.mk ? o : null; addDecals(R, o.decals);
  O.name = o.name; S.userData.overlay = o.name;
  dispatchEvent(new CustomEvent("lifecraft:overlay", { detail: { name: o.name, level: level() } }));
}
function addDecals(R, list) {
  list.forEach(({ d, t }, i) => {
    t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.rotation = 0; t.repeat.set(1, 1);
    const g = new THREE.PlaneGeometry(1, 1);
    const m = new THREE.InstancedMesh(g, new THREE.MeshLambertMaterial({ map: t, transparent: true, opacity: 0.85, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 - i }), MAXD);
    m.count = 0; m.frustumCulled = false; m.renderOrder = 1; m.name = "overlay-" + d.name;
    m.userData = { d, i, cell: d.tile_m || 8, key: "" }; R.world.add(m); O.decals.push(m);
  });
}
// per frame (cheap): pick by level, lazy-load, keep decal tiling locked to world metres
export function tick(R, phone) {
  if (!O.idx) { if (!O.loading) { O.loading = "idx"; J(ROOT + "index.json").then((j) => { O.idx = j || { overlays: {} }; O.loading = ""; }); } return; }
  const want = O.force !== undefined && O.force !== null ? O.force : pick(level());
  if (want !== O.name && O.loading !== want) {
    if (!want) apply(R, null);
    else { O.loading = want; load(want, phone).then((o) => { if (O.loading === want) { O.loading = ""; apply(R, o); } }); }
  }
  if (O.pend && O.pend.name === O.name && !O.loading && ((R.stats && R.stats.avatar3d) || performance.now() - (R.initAt || 0) > 12000)) {
    const o = O.pend; O.pend = null; O.decalsAt = Math.round(performance.now()); addDecals(R, o.mk());
  }
  if (R.me) for (const m of O.decals) scatter(m, R.me, phone);
}

// ---------- scattered decals ----------
const MAXD = 260, _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _z = new THREE.Vector3(0, 0, 1), _p = new THREE.Vector3(), _s = new THREE.Vector3();
const hash = (x, y, k) => { let h = Math.imul(x | 0, 374761393) ^ Math.imul(y | 0, 668265263) ^ Math.imul(k + 1, 2246822519); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
function scatter(m, me, phone) {
  const u = m.userData, c = u.cell, R0 = phone ? 64 : 96, n = Math.ceil(R0 / c), cx = Math.floor(me[0] / c), cy = Math.floor(me[1] / c), key = cx + "," + cy;
  if (u.key === key) return; u.key = key;
  const dens = Math.max(0, Math.min(1, u.d.density != null ? u.d.density : 0.35)), jit = u.d.scale_jitter || [1, 1]; let k = 0;
  for (let y = cy - n; y <= cy + n && k < MAXD; y++) for (let x = cx - n; x <= cx + n && k < MAXD; x++) {
    if ((x - cx) * (x - cx) + (y - cy) * (y - cy) > n * n) continue;
    if (hash(x, y, u.i * 7) >= dens) continue;
    const ox = hash(x, y, u.i * 7 + 1), oy = hash(x, y, u.i * 7 + 2), rot = u.d.random_rotate === false ? 0 : hash(x, y, u.i * 7 + 3) * Math.PI * 2;
    const sc = c * (jit[0] + (jit[1] - jit[0]) * hash(x, y, u.i * 7 + 4));
    _p.set((x + ox) * c, (y + oy) * c, 0.02 + u.i * 0.01); _q.setFromAxisAngle(_z, rot); _s.set(sc, sc, 1);
    m.setMatrixAt(k++, _m.compose(_p, _q, _s));
  }
  m.count = k; m.instanceMatrix.needsUpdate = true; O.decalCount = (O.decalCount || 0) - (u.n || 0) + k; u.n = k;
}

// ---------- LUT colour grade (post pass) ----------
const P = { rt: null, scene: null, cam: null, mat: null, off: 0 };
export function lutActive() { return !!(O.lut && O.lut.image && window.__lcLut !== false && performance.now() > P.off); }
// Call instead of renderer.render(scene, cam). Returns false (caller renders directly) when no LUT is in play.
export function post(renderer, scene, cam, frameMs) {
  if (!lutActive()) return false;
  if (frameMs > 45) { P.slow = (P.slow || 0) + 1; if (P.slow > 30) { P.trips = (P.trips || 0) + 1; P.off = P.trips >= 2 ? Infinity : performance.now() + 10000; P.slow = 0; return false; } } else P.slow = 0; // over budget for ~30 frames: grade off for 10 s; a second trip keeps it off for the session (perf/smooth-play: on a slow phone it popped on and off every ~10 s, a visible colour flicker)
  const sz = renderer.getDrawingBufferSize(new THREE.Vector2());
  if (!P.rt) {
    P.rt = new THREE.WebGLRenderTarget(sz.x, sz.y, { depthBuffer: true, stencilBuffer: false, samples: renderer.capabilities.isWebGL2 && renderer.getPixelRatio() < 1.4 ? 4 : 0 });
    P.mat = new THREE.ShaderMaterial({ uniforms: { tSrc: { value: null }, tLut: { value: null }, uN: { value: 32 }, uAmt: { value: 0.7 } }, depthTest: false, depthWrite: false,
      vertexShader: "varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }",
      fragmentShader: `precision mediump float; varying vec2 vUv; uniform sampler2D tSrc, tLut; uniform float uN, uAmt;
        vec3 toS(vec3 c){ return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
        vec3 lut(vec3 c){ float b = c.b * (uN - 1.0), b0 = floor(b), b1 = min(b0 + 1.0, uN - 1.0); float W = uN * uN;
          vec2 o = vec2((c.r * (uN - 1.0) + 0.5) / W, 1.0 - (c.g * (uN - 1.0) + 0.5) / uN) /* strip row 0 = g 0 at the image top; flipY puts the top at v = 1 */;
          return mix(texture2D(tLut, o + vec2(b0 * uN / W, 0.0)).rgb, texture2D(tLut, o + vec2(b1 * uN / W, 0.0)).rgb, b - b0); }
        void main(){ vec3 c = clamp(toS(texture2D(tSrc, vUv).rgb), 0.0, 1.0); gl_FragColor = vec4(mix(c, lut(c), uAmt), 1.0); }` });
    P.scene = new THREE.Scene(); const q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), P.mat); q.frustumCulled = false; P.scene.add(q); P.cam = new THREE.Camera();
  }
  if (P.rt.width !== sz.x || P.rt.height !== sz.y) P.rt.setSize(sz.x, sz.y);
  P.mat.uniforms.tSrc.value = P.rt.texture; P.mat.uniforms.tLut.value = O.lut; P.mat.uniforms.uN.value = O.lut.userData.size || 32;
  renderer.setRenderTarget(P.rt); renderer.render(scene, cam); renderer.setRenderTarget(null);
  const ar = renderer.info.autoReset, calls = renderer.info.render.calls, tris = renderer.info.render.triangles; renderer.info.autoReset = false;
  renderer.render(P.scene, P.cam); renderer.info.autoReset = ar; O.postCalls = renderer.info.render.calls - calls; renderer.info.render.calls = calls; renderer.info.render.triangles = tris;
  return true;
}
