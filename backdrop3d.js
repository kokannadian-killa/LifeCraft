// ArtBot battle-stage backdrops (assets/backdrops/manifest.json): cylindrical 2048x1024 (phone 1024x512), wrapping L/R.
// biome() classifies the surroundings from OSM within the 210 m build radius: the Rockies bbox (Banff / Jasper / Canmore / Kananaskis)
// = mountains, then water share, forest share, building density and farmland. The stage wraps an inward-facing cylinder.
import * as THREE from "./vendor/three.module.min.js";
const MOUNTAINS = [[50.5, -116.1, 51.4, -114.85], [51.0, -116.6, 51.6, -115.3], [52.0, -119.0, 53.6, -116.9], [49.0, -114.7, 49.7, -113.7]]; // Kananaskis+Canmore, Banff+Lake Louise, Jasper, Waterton
export const BIOMES = ["city", "suburb", "prairie", "forest", "river_valley", "mountains"];
// feats: realm features already in metres via toM; counts = { bArea, b, field, wood, water, total } from realm3d build()
export function biome(lat, lng, c) {
  if (MOUNTAINS.some(([s, w, n, e]) => lat >= s && lat <= n && lng >= w && lng <= e)) return "mountains";
  if (!c) return "suburb";
  const A = Math.PI * 210 * 210, sh = (v) => Math.min(1, v / A);
  if (sh(c.water) > 0.12) return "river_valley";
  if (sh(c.wood) > 0.3) return "forest";
  if (sh(c.bArea) > 0.3 || (c.b >= 40 && c.bArea / c.b > 350)) return "city"; // dense cover or big blocks (downtown); Mill Woods homes avg ~156 m2 = suburb
  if (c.b >= 25) return "suburb";
  if (sh(c.field) > 0.15 || c.b < 25) return "prairie";
  return "suburb";
}
const B = { man: null, p: null, tex: new Map() };
function manifest() { if (!B.p) B.p = fetch("assets/backdrops/manifest.json").then((r) => (r.ok ? r.json() : null)).catch(() => null).then((m) => (B.man = m)); return B.p; }
// Adds the backdrop to group (centre x,y metres) once its texture is in; returns a disposer.
export function attach(group, x, y, name, phone) {
  let mesh = null, dead = false, tex = null;
  manifest().then((m) => {
    const e = m && (m.backdrops || []).find((b) => b.biome === name); if (!e || dead) return;
    new THREE.TextureLoader().load("assets/backdrops/" + (phone && e.files.phone ? e.files.phone : e.files.backdrop), (t) => {
      if (dead) { t.dispose(); return; }
      tex = t; t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping;
      const r = 70, H = (2 * Math.PI * r) * (e.size ? e.size[1] / e.size[0] : 0.5) * 0.5; // half the native height: the band around the horizon
      const g = new THREE.CylinderGeometry(r, r, H, 48, 1, true).rotateX(Math.PI / 2); // Z-up world
      const mat = new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide, fog: false, depthWrite: false, depthTest: true, color: 0xb0a8a0 });
      t.repeat.set(1, 0.5); t.offset.set(0, 0.32); // vertical crop: sky + skyline band
      mesh = new THREE.Mesh(g, mat); mesh.position.set(x, y, H / 2 - 6); mesh.renderOrder = 1; /* after opaque (the sky dome would paint over it), depth-tested so the stage stays in front */ mesh.name = "backdrop-" + name; group.add(mesh);
    });
  });
  return () => { dead = true; if (mesh) { mesh.parent && mesh.parent.remove(mesh); mesh.geometry.dispose(); mesh.material.dispose(); } if (tex) tex.dispose(); };
}
