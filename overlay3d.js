// overlay3d.js - Artbot2 demon overlays (assets/overlays/<demon>/), picked by player level from overlays/index.json
// ("highest min_level <= level"). Cheap path on every device: the LUT's grade is baked into fog colour, sky tint and
// light tints (no post pass); decals are one tileable alpha layer per decal riding on the ground plane (1 draw each).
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
  const decals = (ov.decals || []).slice(0, 2).map((d, i) => { const t = L.load(dir + (phone && d.phone ? d.phone : d.albedo)); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.rotation = i * 0.785; t.center.set(0.5, 0.5); return { d, t }; });
  return { name, ov, fs: fs || {}, decals };
}
function apply(R, o) {
  const S = R.scene, hemi = R.hemi;
  if (!O.base) O.base = { fog: S.fog.color.clone(), bg: S.background && S.background.isColor ? S.background.clone() : null, hs: hemi && hemi.color.clone(), hi: hemi && hemi.intensity, mc: R.moon.color.clone(), mi: R.moon.intensity };
  for (const m of O.decals) { m.parent && m.parent.remove(m); m.material.map && m.material.map.dispose(); m.material.dispose(); } O.decals = [];
  const B = O.base, mix = (a, hex, k) => a.clone().lerp(new THREE.Color(hex), k);
  if (!o) { S.fog.color.copy(B.fog); if (B.bg) S.background.copy(B.bg); if (hemi) { hemi.color.copy(B.hs); hemi.intensity = B.hi; } R.moon.color.copy(B.mc); R.moon.intensity = B.mi; O.name = ""; return; }
  const f = o.fs;
  if (f.fog && f.fog.color) S.fog.color.copy(mix(B.fog, f.fog.color, 0.75));
  if (B.bg && f.sky_tint) S.background.copy(mix(B.bg, f.sky_tint, 0.7));
  if (hemi && f.ambient_light) { hemi.color.copy(mix(B.hs, f.ambient_light.color, 0.6)); hemi.intensity = B.hi * (0.75 + 0.5 * (f.ambient_light.intensity || 0.5)); }
  if (f.rim_light) { R.moon.color.copy(mix(B.mc, f.rim_light.color, 0.55)); R.moon.intensity = B.mi * (0.7 + 0.4 * (f.rim_light.intensity || 0.8)); }
  o.decals.forEach(({ d, t }, i) => {
    const m = new THREE.Mesh(R.ground.geometry, new THREE.MeshLambertMaterial({ map: t, transparent: true, opacity: Math.min(0.4, (d.density || 0.35) * 0.7), depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 - i }));
    m.position.z = 0.02 + i * 0.01; m.renderOrder = 1; m.userData.tile = (d.tile_m || 8) * (2.3 + i * 0.7); // off the 8 m ground period so tiles never line up m.name = "overlay-" + d.name; R.ground.add(m); O.decals.push(m);
  });
  O.name = o.name; S.userData.overlay = o.name;
  dispatchEvent(new CustomEvent("lifecraft:overlay", { detail: { name: o.name, level: level() } }));
}
// per frame (cheap): pick by level, lazy-load, keep decal tiling locked to world metres
export function tick(R, phone) {
  if (!O.idx) { if (!O.loading) { O.loading = "idx"; J(ROOT + "index.json").then((j) => { O.idx = j || { overlays: {} }; O.loading = ""; }); } return; }
  const want = O.force !== undefined && O.force !== null ? O.force : pick(level());
  if (want !== O.name && O.loading !== want) {
    if (!want) apply(R, null);
    else { O.loading = want; load(want, phone).then((o) => { if (O.loading === want) { O.loading = ""; apply(R, o); } }); }
  }
  const G = R.ground.scale.x; for (const m of O.decals) m.material.map.repeat.set(G / m.userData.tile, G / m.userData.tile);
}
