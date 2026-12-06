// LifeCraft close-view 3D realm (three.js, WebGL). Real OSM footprints become decrepit houses at true size,
// roads become cobblestone, paths dirt, parks dark ground with dead trees, water a marsh, barriers fences
// and hedges. The camera reproduces the CSS 3D map camera exactly (same perspective, origin, pitch and
// bearing), so DOM sprites (NPCs, caches, hordes, the hero) stay glued to the same ground points.
import * as OVL from "./overlay3d.js";
import * as THREE from "./vendor/three.module.min.js";
import * as FX from "./worldfx.js";
import * as RURAL from "./rural3d.js";
import * as HAUNT from "./haunts.js";
import * as MS from "./mapsprites.js";
import * as AMB from "./ambient3d.js";
import { peek as peekSprite, flushShadows, setDetail, _sweepNow, sweepUnused, sprites as SPRS } from "./sprites25d.js";
import * as BB25 from "./buildings25d.js";
import * as TER from "./terrain3d.js";
import * as BD from "./backdrop3d.js";
import * as JU from "./juice3d.js";
window.__lcRuralMats = RURAL.ruralMats;

const RADIUS = 210;          // metres of world built around the player (fog hides everything past ~150 m)
const LOD_NEAR = 110;        // houses beyond this get flat roofs and no lit windows
const REBUILD_AT = 90;       // rebuild when the player is this far from the last build centre
const FOG_NEAR = 45, FOG_FAR = 150; // metres beyond the player
const FOG = 0x1b1714;
const MAX_TREES = 1400, MAX_HOUSES = 700;
const OCC_R = 140;
const PROP_R2 = 130 * 130;   // lamps / graves / stalls only near the player (fog hides the rest)           // houses within this radius are occluders for labels / tap targets

let R = null;

// ---------- tiny helpers ----------
function hash(n) { n = Math.sin(n * 12.9898) * 43758.5453; return n - Math.floor(n); }
function hashStr(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0) / 4294967296; }
function mercX(lng) { return (lng + 180) / 360; }
function mercY(lat) { const s = Math.sin(lat * Math.PI / 180); return 0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI); }

// ---------- procedural dark-fantasy textures ----------
function canvasTex(w, h, draw, repeat = true) {
  const c = document.createElement("canvas"); c.width = w; c.height = h;
  const g = c.getContext("2d"); draw(g, w, h);
  const t = new THREE.CanvasTexture(c);
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}
function noise(g, w, h, n, a, light) {
  for (let i = 0; i < n; i++) { const v = light ? 255 : 0; g.fillStyle = `rgba(${v},${v},${v},${Math.random() * a})`; g.fillRect(Math.random() * w, Math.random() * h, 1 + Math.random() * 2, 1 + Math.random() * 2); }
}
function cracks(g, w, h, n, col) { // branching hairline cracks (canvas, baked once)
  g.strokeStyle = col; g.lineCap = "round";
  for (let i = 0; i < n; i++) { let x = Math.random() * w, y = Math.random() * h, a = Math.random() * 6.28; g.lineWidth = 0.8 + Math.random() * 0.8; g.beginPath(); g.moveTo(x, y);
    for (let k = 0; k < 7; k++) { a += (Math.random() - 0.5) * 1.1; x += Math.cos(a) * (5 + Math.random() * 7); y += Math.sin(a) * (5 + Math.random() * 7); g.lineTo(x, y); if (Math.random() < 0.25) { g.moveTo(x, y); } } g.stroke(); }
}
function makeTextures() {
  const T = {};
  // Cobblestone: irregular rounded stones in dark grey-brown with moss in the joints.
  T.cobble = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = "#1c1a16"; g.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 20) for (let x = (y / 20) % 2 ? -12 : 0; x < w; x += 25) {
      const l = 50 + Math.random() * 35 | 0, r = l + 6, gg = l + 2, b = l - 6;
      g.fillStyle = `rgb(${r},${gg},${b})`; g.beginPath();
      g.ellipse(x + 12 + Math.random() * 3, y + 10 + Math.random() * 2, 10 + Math.random() * 2, 7.5 + Math.random() * 1.5, Math.random() * 0.4, 0, 7); g.fill();
      g.fillStyle = "rgba(255,240,210,0.07)"; g.beginPath(); g.ellipse(x + 10, y + 7, 6, 3, 0, 0, 7); g.fill();
    }
    noise(g, w, h, 2500, 0.25, false); noise(g, w, h, 900, 0.08, true);
    g.fillStyle = "rgba(40,60,30,0.25)"; for (let i = 0; i < 40; i++) g.fillRect(Math.random() * w, Math.random() * h, 6, 2);
    // wear: a few missing / sunken stones (dark mud pockets) and hairline cracks across stones
    for (let i = 0; i < 9; i++) { g.fillStyle = "rgba(12,10,8,0.85)"; g.beginPath(); g.ellipse(Math.random() * w, Math.random() * h, 8 + Math.random() * 5, 5 + Math.random() * 3, Math.random(), 0, 7); g.fill(); }
    cracks(g, w, h, 14, "rgba(8,7,6,0.7)");
  });
  // Dirt: packed earth with ruts and pebbles.
  T.dirt = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = "#3a2c1f"; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 70; i++) { g.fillStyle = `rgba(${20 + Math.random() * 40},${15 + Math.random() * 25},${8 + Math.random() * 15},0.35)`; g.beginPath(); g.ellipse(Math.random() * w, Math.random() * h, 8 + Math.random() * 24, 4 + Math.random() * 10, Math.random() * 3, 0, 7); g.fill(); }
    noise(g, w, h, 3000, 0.3, false); noise(g, w, h, 600, 0.12, true);
    cracks(g, w, h, 10, "rgba(10,7,4,0.6)"); // dried, cracked walkways
  });
  // Dead grass: dark olive-brown blades.
  T.grass = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = "#1d1f13"; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 2600; i++) { const x = Math.random() * w, y = Math.random() * h, l = 3 + Math.random() * 6; g.strokeStyle = `rgba(${50 + Math.random() * 50},${50 + Math.random() * 40},${20 + Math.random() * 20},0.5)`; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.random() * 3 - 1.5, y - l); g.stroke(); }
    noise(g, w, h, 1500, 0.3, false);
  });
  // Ashen ground for everything else (replaces the raster tiles).
  T.ground = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = "#211c17"; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 50; i++) { g.fillStyle = `rgba(${Math.random() < 0.5 ? "10,8,6" : "60,50,38"},0.25)`; g.beginPath(); g.ellipse(Math.random() * w, Math.random() * h, 10 + Math.random() * 30, 6 + Math.random() * 18, Math.random() * 3, 0, 7); g.fill(); }
    noise(g, w, h, 3500, 0.3, false); noise(g, w, h, 500, 0.08, true);
    g.strokeStyle = "rgba(0,0,0,0.35)"; for (let i = 0; i < 6; i++) { g.beginPath(); let x = Math.random() * w, y = Math.random() * h; g.moveTo(x, y); for (let k = 0; k < 6; k++) { x += Math.random() * 30 - 15; y += Math.random() * 30 - 15; g.lineTo(x, y); } g.stroke(); }
  });
  // Marsh: murky green-black water with scum and reeds.
  T.marsh = canvasTex(256, 256, (g, w, h) => {
    const gr = g.createLinearGradient(0, 0, w, h); gr.addColorStop(0, "#0f1a14"); gr.addColorStop(1, "#16221a"); g.fillStyle = gr; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 60; i++) { g.fillStyle = `rgba(${60 + Math.random() * 40},${80 + Math.random() * 40},${40},0.18)`; g.beginPath(); g.ellipse(Math.random() * w, Math.random() * h, 6 + Math.random() * 20, 3 + Math.random() * 8, Math.random() * 3, 0, 7); g.fill(); }
    g.strokeStyle = "rgba(120,140,90,0.35)"; for (let i = 0; i < 80; i++) { const x = Math.random() * w, y = Math.random() * h; g.beginPath(); g.moveTo(x, y); g.lineTo(x + 1, y - 6); g.stroke(); }
  });
  // House walls: weathered planks over stone footing, crooked shuttered windows; one floor = 3 m x 3 m bay.
  const wall = (g, w, h, lit) => {
    if (!lit) {
      g.fillStyle = "#3b2e24"; g.fillRect(0, 0, w, h);
      for (let x = 0; x < w; x += 12) { g.fillStyle = `rgb(${48 + Math.random() * 22},${36 + Math.random() * 16},${26 + Math.random() * 10})`; g.fillRect(x, 0, 11, h); g.fillStyle = "rgba(0,0,0,0.45)"; g.fillRect(x + 11, 0, 1, h); }
      noise(g, w, h, 2500, 0.35, false);
      g.fillStyle = "#2a2622"; g.fillRect(0, h - 18, w, 18); // stone footing
      for (let x = 0; x < w; x += 16) { g.fillStyle = `rgba(90,85,78,${0.3 + Math.random() * 0.3})`; g.fillRect(x + 1, h - 17, 14, 7); g.fillRect(x - 7, h - 9, 14, 7); }
      g.fillStyle = "rgba(20,30,15,0.4)"; for (let i = 0; i < 18; i++) g.fillRect(Math.random() * w, h - 26 - Math.random() * 30, 3, 10 + Math.random() * 20);
    } else { g.fillStyle = "#000"; g.fillRect(0, 0, w, h); }
    // window: slightly crooked, dark or candle-lit
    g.save(); g.translate(w / 2, h * 0.45); g.rotate((Math.random() - 0.5) * 0.12);
    if (!lit) { g.fillStyle = "#17110c"; g.fillRect(-22, -26, 44, 50); g.fillStyle = "#0a0806"; g.fillRect(-18, -22, 36, 42); g.strokeStyle = "#3d2f22"; g.lineWidth = 3; g.strokeRect(-18, -22, 36, 42); g.beginPath(); g.moveTo(0, -22); g.lineTo(0, 20); g.moveTo(-18, -1); g.lineTo(18, -1); g.stroke();
      g.fillStyle = "#2b2118"; g.fillRect(-34, -24, 12, 46); g.fillRect(22, -24, 12, 46); // shutters
      g.strokeStyle = "#4a3828"; g.lineWidth = 5; g.beginPath(); g.moveTo(-20, 12); g.lineTo(20, -6); g.stroke(); // boarded plank
    } else { const gr = g.createRadialGradient(0, 0, 2, 0, 0, 30); gr.addColorStop(0, "rgba(255,190,90,1)"); gr.addColorStop(1, "rgba(160,60,10,0.6)"); g.fillStyle = gr; g.fillRect(-18, -22, 36, 42); g.fillStyle = "#000"; g.fillRect(-1.5, -22, 3, 42); g.fillRect(-18, -2.5, 36, 3); }
    g.restore();
  };
  T.wall = canvasTex(128, 128, (g, w, h) => wall(g, w, h, false));
  T.wallLit = canvasTex(128, 128, (g, w, h) => wall(g, w, h, true));
  // Roof: ragged slate / rotten shingles with holes.
  T.roof = canvasTex(128, 128, (g, w, h) => {
    g.fillStyle = "#1a1514"; g.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 10) for (let x = (y / 10) % 2 ? -8 : 0; x < w; x += 16) { const l = 28 + Math.random() * 26 | 0; g.fillStyle = `rgb(${l + 8},${l},${l - 2})`; g.fillRect(x + 1, y + 1, 14, 9 + Math.random() * 2); }
    g.fillStyle = "rgba(0,0,0,0.85)"; for (let i = 0; i < 3; i++) g.fillRect(Math.random() * w, Math.random() * h, 10 + Math.random() * 10, 8);
    g.fillStyle = "rgba(50,70,30,0.35)"; for (let i = 0; i < 20; i++) g.fillRect(Math.random() * w, Math.random() * h, 6, 3);
    noise(g, w, h, 1200, 0.3, false);
  });
  T.fence = canvasTex(64, 64, (g, w, h) => {
    g.clearRect(0, 0, w, h);
    for (let x = 2; x < w; x += 10) { g.fillStyle = `rgb(${60 + Math.random() * 20},${45 + Math.random() * 15},${30})`; const top = Math.random() * 10; g.fillRect(x, top, 6, h - top); g.beginPath(); g.moveTo(x, top); g.lineTo(x + 3, top - 5); g.lineTo(x + 6, top); g.fill(); }
    g.fillStyle = "#3a2b1d"; g.fillRect(0, 18, w, 5); g.fillRect(0, 44, w, 5);
  });
  T.stone = canvasTex(128, 64, (g, w, h) => {
    g.fillStyle = "#262320"; g.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 12) for (let x = (y / 12) % 2 ? -10 : 0; x < w; x += 20) { const l = 50 + Math.random() * 30 | 0; g.fillStyle = `rgb(${l},${l - 3},${l - 8})`; g.fillRect(x + 1, y + 1, 18, 10); }
    noise(g, w, h, 900, 0.3, false);
  });
  T.hedge = canvasTex(64, 64, (g, w, h) => { g.fillStyle = "#121a0e"; g.fillRect(0, 0, w, h); for (let i = 0; i < 400; i++) { g.fillStyle = `rgba(${30 + Math.random() * 30},${45 + Math.random() * 35},${20},0.8)`; g.fillRect(Math.random() * w, Math.random() * h, 3, 2); } });
  T.bark = canvasTex(64, 128, (g, w, h) => { g.fillStyle = "#1e1813"; g.fillRect(0, 0, w, h); for (let x = 0; x < w; x += 4) { g.fillStyle = `rgba(${40 + Math.random() * 30},${32 + Math.random() * 20},${24},0.7)`; g.fillRect(x, 0, 2, h); } noise(g, w, h, 600, 0.4, false); });
  return T;
}

// ---------- geometry builders (metres; x east, y south, z up) ----------
const NO_HC = [0, 0, -1];
class Batch {
  constructor() { this.p = []; this.uv = []; this.c = []; this.i = []; this.h = []; this.hc = NO_HC; }
  // hc: centre x, y and radius of the house this vertex belongs to (radius -1 = not a house: cut per fragment)
  v(x, y, z, u, w, r = 1, g = 1, b = 1) { this.p.push(x, y, z); this.uv.push(u, w); this.c.push(r, g, b); this.h.push(this.hc[0], this.hc[1], this.hc[2]); return this.p.length / 3 - 1; }
  quad(a, b, c, d) { this.i.push(a, b, c, a, c, d); }
  tri(a, b, c) { this.i.push(a, b, c); }
  geom() {
    if (!this.i.length) return null;
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(this.p, 3));
    g.setAttribute("uv", new THREE.Float32BufferAttribute(this.uv, 2));
    g.setAttribute("color", new THREE.Float32BufferAttribute(this.c, 3));
    g.setAttribute("hc", new THREE.Float32BufferAttribute(this.h, 3));
    g.setIndex(this.p.length / 3 > 65535 ? new THREE.Uint32BufferAttribute(this.i, 1) : new THREE.Uint16BufferAttribute(this.i, 1));
    g.computeVertexNormals(); g.computeBoundingSphere();
    return g;
  }
}
function area(pts) { let a = 0; for (let i = 0, n = pts.length; i < n; i++) { const p = pts[i], q = pts[(i + 1) % n]; a += p[0] * q[1] - q[0] * p[1]; } return a / 2; }
function cleanRing(pts) { const out = []; for (const p of pts) { const l = out[out.length - 1]; if (!l || Math.hypot(l[0] - p[0], l[1] - p[1]) > 0.05) out.push(p); } if (out.length > 2 && Math.hypot(out[0][0] - out[out.length - 1][0], out[0][1] - out[out.length - 1][1]) < 0.05) out.pop(); return out; }
function flatPoly(batch, pts, z, scaleUV, tint) {
  pts = cleanRing(pts); if (pts.length < 3) return;
  const tris = THREE.ShapeUtils.triangulateShape(pts.map((p) => new THREE.Vector2(p[0], p[1])), []);
  const base = batch.p.length / 3;
  pts.forEach((p) => batch.v(p[0], p[1], z, p[0] / scaleUV, p[1] / scaleUV, ...(tint || [1, 1, 1])));
  tris.forEach((t) => batch.tri(base + t[0], base + t[1], base + t[2]));
}
function ribbon(batch, pts, width, z, uvScale, tint) {
  const hw = width / 2;
  let run = 0;
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1], dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy);
    if (L < 0.05) continue;
    const nx = -dy / L * hw, ny = dx / L * hw, u0 = run / uvScale, u1 = (run + L) / uvScale; run += L;
    const v0 = batch.v(a[0] + nx, a[1] + ny, z, 0, u0, ...tint), v1 = batch.v(a[0] - nx, a[1] - ny, z, width / uvScale, u0, ...tint);
    const v2 = batch.v(b[0] - nx, b[1] - ny, z, width / uvScale, u1, ...tint), v3 = batch.v(b[0] + nx, b[1] + ny, z, 0, u1, ...tint);
    batch.quad(v0, v1, v2, v3);
  }
  // round joints so corners have no gaps
  for (let i = 1; i < pts.length - 1; i++) {
    const c = pts[i], base = batch.v(c[0], c[1], z, c[0] / uvScale, c[1] / uvScale, ...tint);
    const N = 8; const ring = [];
    for (let k = 0; k <= N; k++) { const t = k / N * Math.PI * 2; ring.push(batch.v(c[0] + Math.cos(t) * hw, c[1] + Math.sin(t) * hw, z, (c[0] + Math.cos(t) * hw) / uvScale, (c[1] + Math.sin(t) * hw) / uvScale, ...tint)); }
    for (let k = 0; k < N; k++) batch.tri(base, ring[k], ring[k + 1]);
  }
}
function house(walls, lit, roofs, ring, h, seed, far) {
  ring = cleanRing(ring); if (ring.length < 3) return;
  if (area(ring) < 0) ring = ring.slice().reverse();
  const A = Math.abs(area(ring)); if (A < 6) return;
  const tint = 0.75 + hash(seed) * 0.35, tw = [tint, tint * 0.95, tint * 0.9];
  // walls, UV in metres/3 so one window per 3 m bay per floor
  let run = 0;
  const lean = (hash(seed + 3) - 0.5) * 0.06 * h; // crooked: walls lean a little
  const cx = ring.reduce((s, p) => s + p[0], 0) / ring.length, cy = ring.reduce((s, p) => s + p[1], 0) / ring.length;
  let rad = 0; for (const p of ring) rad = Math.max(rad, Math.hypot(p[0] - cx, p[1] - cy));
  walls.hc = lit.hc = roofs.hc = [cx, cy, rad];
  for (let i = 0; i < ring.length; i++) {
    const a = ring[i], b = ring[(i + 1) % ring.length], L = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const u0 = Math.round(run / 3 * 8) / 8, u1 = u0 + Math.max(1, Math.round(L / 3)); run += L;
    const lx = lean, ly = lean * 0.5;
    const q = [walls.v(a[0], a[1], 0, u0, 0, ...tw), walls.v(b[0], b[1], 0, u1, 0, ...tw), walls.v(b[0] + lx, b[1] + ly, h, u1, h / 3, ...tw), walls.v(a[0] + lx, a[1] + ly, h, u0, h / 3, ...tw)];
    walls.quad(q[0], q[1], q[2], q[3]);
    if (!far && hash(seed + i * 7.7) < 0.22) { // some windows glow (separate additive layer, same UVs)
      const r = [lit.v(a[0], a[1], 0, u0, 0), lit.v(b[0], b[1], 0, u1, 0), lit.v(b[0] + lx, b[1] + ly, h, u1, h / 3), lit.v(a[0] + lx, a[1] + ly, h, u0, h / 3)];
      lit.quad(r[0], r[1], r[2], r[3]);
    }
  }
  // hipped roof: ring raised to an inset ring around the centroid; ridge height from the footprint size
  const rh = far ? 0.6 : h > 12 || A > 900 ? 1.2 : Math.min(4.5, Math.max(1.6, Math.sqrt(A) * 0.42));
  const inset = far || h > 12 || A > 900 ? 0.85 : 0.18 + hash(seed + 9) * 0.12;
  const jx = (hash(seed + 5) - 0.5) * 0.8, jy = (hash(seed + 6) - 0.5) * 0.8; // sagging, off-centre ridge
  const rt = 0.8 + hash(seed + 1) * 0.3;
  const top = ring.map((p) => [cx + jx + (p[0] - cx) * inset + lean, cy + jy + (p[1] - cy) * inset + lean * 0.5]);
  for (let i = 0; i < ring.length; i++) {
    const a = ring[i], b = ring[(i + 1) % ring.length], ta = top[i], tb = top[(i + 1) % ring.length];
    const L = Math.hypot(b[0] - a[0], b[1] - a[1]), ov = 0.35; // eaves overhang
    const ex = (a[0] - cx) / Math.hypot(a[0] - cx, a[1] - cy || 1e-3) * ov, ey = (a[1] - cy) / Math.hypot(a[0] - cx, a[1] - cy || 1e-3) * ov;
    const fx = (b[0] - cx) / Math.hypot(b[0] - cx, b[1] - cy || 1e-3) * ov, fy = (b[1] - cy) / Math.hypot(b[0] - cx, b[1] - cy || 1e-3) * ov;
    const s = Math.hypot(rh, Math.hypot(ta[0] - a[0], ta[1] - a[1]));
    const q = [roofs.v(a[0] + lean + ex, a[1] + lean * 0.5 + ey, h - 0.2, 0, 0, rt, rt, rt), roofs.v(b[0] + lean + fx, b[1] + lean * 0.5 + fy, h - 0.2, L / 3, 0, rt, rt, rt), roofs.v(tb[0], tb[1], h + rh, L / 3 * inset, s / 3, rt, rt, rt), roofs.v(ta[0], ta[1], h + rh, 0, s / 3, rt, rt, rt)];
    roofs.quad(q[0], q[1], q[2], q[3]);
  }
  const tris = THREE.ShapeUtils.triangulateShape(top.map((p) => new THREE.Vector2(p[0], p[1])), []);
  const base = roofs.p.length / 3; top.forEach((p) => roofs.v(p[0], p[1], h + rh, p[0] / 3, p[1] / 3, rt, rt, rt));
  tris.forEach((t) => roofs.tri(base + t[0], base + t[1], base + t[2]));
  walls.hc = lit.hc = roofs.hc = NO_HC;
  return { ring, h: h + rh * 0.6, top: h + rh, tx: cx + jx + lean, ty: cy + jy + lean * 0.5, cx, cy, rad, x0: Math.min(...ring.map((p) => p[0])), x1: Math.max(...ring.map((p) => p[0])), y0: Math.min(...ring.map((p) => p[1])), y1: Math.max(...ring.map((p) => p[1])) };
}
function wallStrip(batch, pts, height, uvW, tint) {
  let run = 0;
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1], L = Math.hypot(b[0] - a[0], b[1] - a[1]); if (L < 0.05) continue;
    const u0 = run / uvW, u1 = (run + L) / uvW; run += L;
    batch.quad(batch.v(a[0], a[1], 0, u0, 0, ...tint), batch.v(b[0], b[1], 0, u1, 0, ...tint), batch.v(b[0], b[1], height, u1, 1, ...tint), batch.v(a[0], a[1], height, u0, 1, ...tint));
  }
}
function hedgeBox(batch, pts, w, hgt) {
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1], dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy); if (L < 0.05) continue;
    const nx = -dy / L * w / 2, ny = dx / L * w / 2, t = [1, 1, 1];
    const c = [[a[0] + nx, a[1] + ny], [b[0] + nx, b[1] + ny], [b[0] - nx, b[1] - ny], [a[0] - nx, a[1] - ny]];
    for (let k = 0; k < 4; k++) { const p = c[k], q = c[(k + 1) % 4]; const s = Math.hypot(q[0] - p[0], q[1] - p[1]); batch.quad(batch.v(p[0], p[1], 0, 0, 0, ...t), batch.v(q[0], q[1], 0, s, 0, ...t), batch.v(q[0], q[1], hgt, s, hgt, ...t), batch.v(p[0], p[1], hgt, 0, hgt, ...t)); }
    batch.quad(batch.v(c[0][0], c[0][1], hgt, 0, 0, ...t), batch.v(c[1][0], c[1][1], hgt, L, 0, ...t), batch.v(c[2][0], c[2][1], hgt, L, w, ...t), batch.v(c[3][0], c[3][1], hgt, 0, w, ...t));
  }
}
function deadTreeGeometry() {
  // Gnarled dead tree, ~1 m tall unit (scaled per instance): tapered trunk + crooked branches, merged.
  const parts = [];
  const limb = (x, y, z, len, r0, r1, yaw, tilt) => {
    const g = new THREE.CylinderGeometry(r1, r0, len, 5, 1, true); g.translate(0, len / 2, 0);
    g.rotateX(Math.PI / 2); // cylinder axis -> +z (up)
    g.rotateY(tilt); g.rotateZ(yaw); g.translate(x, y, z); parts.push(g);
    const dx = Math.sin(tilt) * Math.cos(yaw) * len, dy = Math.sin(tilt) * Math.sin(yaw) * len, dz = Math.cos(tilt) * len;
    return [x + dx, y + dy, z + dz];
  };
  const top = limb(0, 0, 0, 0.62, 0.06, 0.035, 0, 0.08);
  const forks = [[0.45, 0.4, 0.9], [0.55, 2.3, 0.8], [0.5, 4.2, 1.0], [0.62, 1.2, 0.5], [0.4, 3.3, 0.6]];
  forks.forEach(([h, yaw, tilt], i) => {
    const e = limb(0, 0, h * (i < 3 ? 1 : 1.15), 0.32, 0.028, 0.012, yaw, tilt);
    limb(e[0], e[1], e[2], 0.18, 0.012, 0.004, yaw + 0.6, tilt - 0.4);
    limb(e[0], e[1], e[2], 0.15, 0.012, 0.004, yaw - 0.7, tilt + 0.2);
  });
  limb(top[0], top[1], top[2], 0.2, 0.035, 0.008, 1, 0.4);
  let n = 0; parts.forEach((p) => { n += p.attributes.position.count; });
  const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), uv = new Float32Array(n * 2), idx = [];
  let o = 0;
  parts.forEach((p) => { pos.set(p.attributes.position.array, o * 3); nor.set(p.attributes.normal.array, o * 3); uv.set(p.attributes.uv.array, o * 2); for (const i of p.index.array) idx.push(i + o); o += p.attributes.position.count; });
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.setAttribute("normal", new THREE.BufferAttribute(nor, 3)); g.setAttribute("uv", new THREE.BufferAttribute(uv, 2)); g.setIndex(idx);
  return g;
}

// ---------- cutaway ----------
const CUT_GLSL = `
  if (uCutOn > 0.5) {
    vec2 cp = vHc.z >= 0.0 ? vHc.xy : vCutW; float cr = vHc.z >= 0.0 ? vHc.z * 0.8 : uCutW;
    vec2 ab = uMe - uCam; float tt = dot(cp - uCam, ab) / max(1e-3, dot(ab, ab));
    if (tt > 0.0 && tt < 1.0 && distance(cp, uCam + ab * tt) < cr + 0.6) discard;
  }`;
export function cutMaterial(m, cutU, instRadius = 1.4) {
  m.userData.cut = true;
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, cutU);
    sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nattribute vec3 hc;\nvarying vec3 vHc;\nvarying vec2 vCutW;")
      .replace("#include <begin_vertex>", `#include <begin_vertex>
      #ifdef USE_INSTANCING
        vHc = vec3(instanceMatrix[3].xy, ${instRadius.toFixed(2)});
      #else
        vHc = hc;
      #endif
      vCutW = (modelMatrix * vec4(position, 1.0)).xy;`);
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nuniform vec2 uCam; uniform vec2 uMe; uniform float uCutOn; uniform float uCutW;\nvarying vec3 vHc;\nvarying vec2 vCutW;")
      .replace("#include <clipping_planes_fragment>", "#include <clipping_planes_fragment>" + CUT_GLSL);
  };
  m.customProgramCacheKey = () => "lc-cut" + instRadius;
  m.needsUpdate = true;
  return m;
}
// JS mirror of CUT_GLSL for one house (used by occlusion, so a cut house never hides anything).
// Footprint -> billboard placement: centre, width along the longest edge, depth across, front facing the nearest road.
function bbFoot(pts, f, A, seed, roadsP) {
  const ring = cleanRing(pts); let cx = 0, cy = 0; ring.forEach((p) => { cx += p[0]; cy += p[1]; }); cx /= ring.length; cy /= ring.length;
  let best = 0, ux = 1, uy = 0;
  for (let i = 0; i < ring.length; i++) { const a = ring[i], b = ring[(i + 1) % ring.length], L = Math.hypot(b[0] - a[0], b[1] - a[1]); if (L > best) { best = L; ux = (b[0] - a[0]) / L; uy = (b[1] - a[1]) / L; } }
  let w0 = 1e9, w1 = -1e9, d0 = 1e9, d1 = -1e9; for (const p of ring) { const u = (p[0] - cx) * ux + (p[1] - cy) * uy, v = -(p[0] - cx) * uy + (p[1] - cy) * ux; w0 = Math.min(w0, u); w1 = Math.max(w1, u); d0 = Math.min(d0, v); d1 = Math.max(d1, v); }
  let nx = -uy, ny = ux, bd = 1e12; // front = the long side facing the nearest road
  for (const r of roadsP) for (let i = 0; i < r.length - 1; i++) { const a = r[i], b = r[i + 1], dx = b[0] - a[0], dy = b[1] - a[1], L2 = dx * dx + dy * dy || 1e-9, t = Math.max(0, Math.min(1, ((cx - a[0]) * dx + (cy - a[1]) * dy) / L2)), px = a[0] + t * dx - cx, py = a[1] + t * dy - cy, d = px * px + py * py; if (d < bd) { bd = d; const side = px * -uy + py * ux; nx = side >= 0 ? -uy : uy; ny = side >= 0 ? ux : -ux; } }
  const garage = /garage|shed|carport/.test(f.k || "") || A < 45;
  return { x: cx, y: cy, w: w1 - w0, d: d1 - d0, face: Math.atan2(ny, nx), h: f.h || 0, garage, seed };
}
function houseCut(o, cam, me) {
  const abx = me[0] - cam[0], aby = me[1] - cam[1], L2 = Math.max(1e-3, abx * abx + aby * aby);
  const t = ((o.cx - cam[0]) * abx + (o.cy - cam[1]) * aby) / L2;
  return t > 0 && t < 1 && Math.hypot(o.cx - (cam[0] + abx * t), o.cy - (cam[1] + aby * t)) < o.rad * 0.8 + 0.6;
}
// First crossing of segment a->b (2D) with polygon ring, as a parameter t in [0,1], or -1.
function segRing(ax, ay, bx, by, ring) {
  let best = -1;
  for (let i = 0, n = ring.length; i < n; i++) {
    const p = ring[i], q = ring[(i + 1) % n], rx = bx - ax, ry = by - ay, sx = q[0] - p[0], sy = q[1] - p[1];
    const den = rx * sy - ry * sx; if (Math.abs(den) < 1e-9) continue;
    const t = ((p[0] - ax) * sy - (p[1] - ay) * sx) / den, u = ((p[0] - ax) * ry - (p[1] - ay) * rx) / den;
    if (t >= 0 && t <= 1 && u >= 0 && u <= 1 && (best < 0 || t < best)) best = t;
  }
  return best;
}
// Is the point (x, y, z metres) hidden from the camera by a (non-cut) house? Ray camera -> point vs house prisms.
export function occludedAt(x, y, z) {
  if (!R || !R.camW || !R.occ) return false;
  const C = R.camW, me = R.me;
  const x0 = Math.min(C[0], x), x1 = Math.max(C[0], x), y0 = Math.min(C[1], y), y1 = Math.max(C[1], y);
  for (const o of R.occ) {
    if (o.x1 < x0 || o.x0 > x1 || o.y1 < y0 || o.y0 > y1) continue;
    if (houseCut(o, C, me)) continue;
    if (pointIn(o.ring, x, y)) continue; // a thing standing inside a footprint is the footprint's own business
    const t = segRing(C[0], C[1], x, y, o.ring); if (t < 0 || t > 0.995) continue;
    const zz = C[2] + (z - C[2]) * t;
    if (zz < o.h) return true;
  }
  return false;
}
// Does the 2D segment a->b pass through a house footprint (ignoring houses that contain an endpoint)?
export function blocked(ax, ay, bx, by) {
  const x0 = Math.min(ax, bx), x1 = Math.max(ax, bx), y0 = Math.min(ay, by), y1 = Math.max(ay, by);
  for (const o of (R && R.occ) || []) {
    if (o.x1 < x0 || o.x0 > x1 || o.y1 < y0 || o.y0 > y1) continue;
    if (pointIn(o.ring, ax, ay) || pointIn(o.ring, bx, by)) return true;
    if (segRing(ax, ay, bx, by, o.ring) >= 0) return true;
  }
  return false;
}
// Distance (m) and height of the first house wall straight ahead of the player along heading (deg, 0 = north).
function wallAhead(me, headDeg, range) {
  const a = headDeg * Math.PI / 180, bx = me[0] + Math.sin(a) * range, by = me[1] - Math.cos(a) * range;
  let best = null;
  for (const o of R.occ || []) {
    if (Math.max(o.x0 - bx, bx - o.x1, o.x0 - me[0], me[0] - o.x1) > range || Math.max(o.y0 - by, by - o.y1, o.y0 - me[1], me[1] - o.y1) > range) { /* cheap reject is loose on purpose */ }
    if (pointIn(o.ring, me[0], me[1])) continue;
    const t = segRing(me[0], me[1], bx, by, o.ring);
    if (t >= 0 && (!best || t * range < best.d)) best = { d: +(t * range).toFixed(1), h: +o.h.toFixed(1) };
  }
  return best;
}

function cutMat(m) {
  if (m.userData && m.userData.cut) return m;
  let c = R.cutMats.get(m);
  if (!c) { c = cutMaterial(m.clone(), R.cutU); R.cutMats.set(m, c); }
  return c;
}
// ---------- clutter (a039105b props/clutter_*): what lies around a building, by its 2.5D type; deterministic per lot
const CLUTTER = ["clutter_beam_pile_a", "clutter_beam_pile_b", "clutter_bone_scatter_a", "clutter_bone_scatter_b", "clutter_cart_wheel", "clutter_chimney_stack", "clutter_dead_crows", "clutter_grave_marker_a", "clutter_grave_marker_b", "clutter_hay_bale", "clutter_plague_sacks", "clutter_rubble_a", "clutter_rubble_b", "clutter_rubble_c"];
function clutterFor(type, f, u) {
  const R3 = ["clutter_rubble_a", "clutter_rubble_b", "clutter_rubble_c"][Math.floor(u * 97) % 3], BM = u < 0.5 ? "clutter_beam_pile_a" : "clutter_beam_pile_b", BN = u < 0.5 ? "clutter_bone_scatter_a" : "clutter_bone_scatter_b", GM = u < 0.5 ? "clutter_grave_marker_a" : "clutter_grave_marker_b";
  switch (type) {
    case "burned_tavern": case "burned_manor": return [R3, BM, "clutter_chimney_stack"];
    case "collapsed_chapel": case "collapsed_church": return [R3, GM, BM, GM];
    case "ruined_gatehouse": case "sagging_watchtower": case "bell_tower": return [R3, BM];
    case "plague_house": return ["clutter_plague_sacks", "clutter_dead_crows", R3];
    case "gallows_square": return [BN, "clutter_dead_crows", BN];
    case "rotted_mill": case "tithe_barn": return ["clutter_hay_bale", "clutter_cart_wheel", BM];
    case "barn": case "farmhouse": return u < 0.5 ? ["clutter_hay_bale"] : u < 0.7 ? ["clutter_cart_wheel"] : [];
    case "chapel": return [GM];
    default: return f && (f.ab || f.dm) ? [R3, BM] : u > 0.94 ? [u > 0.97 ? R3 : "clutter_cart_wheel"] : []; // abandoned lots, and a sparse sprinkle elsewhere
  }
}
// ---------- GPU texture accounting ----------
// Wraps the WebGL context so __lcGLStats().texMB is the real uploaded texture memory (all levels, incl. mipmaps, render
// targets and textures from every module), not an estimate. Cheap: a Map update per upload / delete.
let GLT = { bytes: 0, rb: 0, peak: 0, map: new Map() };
function trackGL(gl) {
  const T = { bytes: 0, rb: 0, peak: 0, map: new Map(), rbs: new Map(), unit: gl.getParameter(gl.ACTIVE_TEXTURE), bound: {}, rbBound: null };
  const BPP = { [gl.RGBA]: 4, [gl.RGB]: 4, [gl.LUMINANCE]: 1, [gl.ALPHA]: 1, [gl.LUMINANCE_ALPHA]: 2 };
  if (gl.RGBA8) Object.assign(BPP, { [gl.RGBA8]: 4, [gl.SRGB8_ALPHA8]: 4, [gl.RGB8]: 4, [gl.SRGB8]: 4, [gl.R8]: 1, [gl.RG8]: 2, [gl.R16F]: 2, [gl.RG16F]: 4, [gl.RGBA16F]: 8, [gl.R32F]: 4, [gl.RGBA32F]: 16, [gl.DEPTH_COMPONENT24]: 4, [gl.DEPTH_COMPONENT32F]: 4, [gl.DEPTH24_STENCIL8]: 4, [gl.DEPTH32F_STENCIL8]: 8 });
  BPP[gl.DEPTH_COMPONENT16] = 2; BPP[gl.DEPTH_COMPONENT] = 4; BPP[gl.DEPTH_STENCIL] = 4; BPP[gl.RGBA4] = 2; BPP[gl.RGB565] = 2; BPP[gl.RGB5_A1] = 2;
  const bpp = (f) => BPP[f] || 4, cube = (t) => t >= gl.TEXTURE_CUBE_MAP_POSITIVE_X && t <= gl.TEXTURE_CUBE_MAP_NEGATIVE_Z;
  const cur = (t) => T.bound[T.unit + ":" + (cube(t) ? gl.TEXTURE_CUBE_MAP : t)];
  const put = (tex, key, b) => { if (!tex) return; let e = T.map.get(tex); if (!e) T.map.set(tex, (e = { lv: {}, n: 0 }));
    T.bytes -= e.n; if (b == null) delete e.lv[key]; else e.lv[key] = b; e.n = 0; for (const v of Object.values(e.lv)) e.n += v; T.bytes += e.n; if (T.bytes > T.peak) T.peak = T.bytes; };
  const wrap = (name, fn) => { const o = gl[name]; if (o) gl[name] = function () { fn.apply(null, arguments); return o.apply(gl, arguments); }; };
  wrap("activeTexture", (u) => { T.unit = u; });
  wrap("bindTexture", (t, x) => { T.bound[T.unit + ":" + t] = x; });
  wrap("texStorage2D", (t, lv, f, w, h) => { let b = 0; for (let l = 0; l < lv; l++) b += Math.max(1, w >> l) * Math.max(1, h >> l) * bpp(f); put(cur(t), "s", b * (t === gl.TEXTURE_CUBE_MAP ? 6 : 1)); });
  wrap("texStorage3D", (t, lv, f, w, h, d) => { let b = 0; for (let l = 0; l < lv; l++) b += Math.max(1, w >> l) * Math.max(1, h >> l) * (t === gl.TEXTURE_3D ? Math.max(1, d >> l) : d) * bpp(f); put(cur(t), "s3", b); });
  wrap("texImage2D", function (t, l, f) { let w = 0, h = 0; if (arguments.length >= 9) { w = arguments[3]; h = arguments[4]; } else { const src = arguments[5]; w = (src && (src.videoWidth || src.naturalWidth || src.width)) || 0; h = (src && (src.videoHeight || src.naturalHeight || src.height)) || 0; } put(cur(t), t + ":" + l, w * h * bpp(f)); });
  wrap("compressedTexImage2D", function (t, l, f, w, h, bd, data) { put(cur(t), t + ":" + l, (data && data.byteLength) || w * h); });
  wrap("generateMipmap", (t) => { const tex = cur(t), e = tex && T.map.get(tex); if (!e || e.lv.s) return; let b0 = 0; for (const [k, v] of Object.entries(e.lv)) if (/:0$/.test(k)) b0 += v; put(tex, "mip", Math.round(b0 / 3)); });
  wrap("deleteTexture", (x) => { const e = T.map.get(x); if (e) { T.bytes -= e.n; T.map.delete(x); } });
  wrap("bindRenderbuffer", (t, x) => { T.rbBound = x; });
  const rbPut = (b) => { const x = T.rbBound; if (!x) return; T.rb -= T.rbs.get(x) || 0; T.rbs.set(x, b); T.rb += b; };
  wrap("renderbufferStorage", (t, f, w, h) => rbPut(w * h * bpp(f)));
  wrap("renderbufferStorageMultisample", (t, smp, f, w, h) => rbPut(w * h * bpp(f) * Math.max(1, smp)));
  wrap("deleteRenderbuffer", (x) => { T.rb -= T.rbs.get(x) || 0; T.rbs.delete(x); });
  return T;
}
// Desktop texture detail: phone atlases at the normal chase zooms, full-resolution sprite / building atlases only when
// zoomed in close; hysteresis so a pinch at the threshold does not thrash.
const HI_PXM = 160; // measured CSS px per metre at the player (desktop 1280x800): z18 ~67, z19 133, z21 187 -> phone atlases at z18-19, full only zoomed in past ~z20
function texDetail(s) {
  const pxm = s.u * (R.dpr || 1), near = R.texNear ? pxm > HI_PXM * 0.875 : pxm > HI_PXM; R.texNear = near; R.pxm = pxm;
  if (setDetail(near)) { if (R.built) R.built.ver = "detail"; // rebuild: buildings pick up the new atlas set
    for (const ms of [10000, 25000]) setTimeout(() => { try { BB25.prune(5000); R.swept = (R.swept || 0) + sweepUnused(); } catch (e) {} }, ms); } // then free the other resolution's set once the new one draws
  const now = performance.now(); if (R.budgetAt && now - R.budgetAt < 5000) return; R.budgetAt = now;
  const capMB = SPRS.lowGPU ? 256 : 640; // over budget: free every atlas nothing draws right now (sprite defs with no billboards, stale building sets)
  if (GLT.bytes / 1048576 > capMB) { try { BB25.prune(5000); _sweepNow(0); } catch (e) {} R.budgetSweeps = (R.budgetSweeps || 0) + 1; }
}
// Tear down the built world: geometries + instance buffers, and any material / texture that is not one of the
// cross-build caches (R.M, rural MATS, buildings25d mats, sprite atlases: those are flagged or owned elsewhere).
function dropGroup() {
  const g = R.group; if (!g) return; R.world.remove(g); R.group = null;
  const keepM = new Set([...Object.values(R.M || {}), ...(R.lampMat || []), ...Object.values(RURAL.ruralMats ? RURAL.ruralMats() || {} : {})]);
  g.traverse((o) => {
    if (o.geometry && o.geometry !== R.treeGeo && !o.geometry.userData.keep) o.geometry.dispose();
    if (o.isInstancedMesh) o.dispose(); /* frees instanceMatrix/instanceColor GL buffers (leaked ~65 per rebuild) */
    for (const m of [].concat(o.material || [])) if (m && m.userData && m.userData.perBuild && !keepM.has(m)) { for (const k of ["map", "normalMap", "emissiveMap", "alphaMap"]) if (m[k] && !(m[k].userData && m[k].userData.shared)) m[k].dispose(); m.dispose(); }
  });
}
// Leaving 3D (app.js stops calling frame() below the 3D zoom): after 3 s without a frame, free what only the 3D view
// holds - the built world, map props, building / prop atlas sets, unused sprite atlases and render lists. frame()
// rebuilds on return (progressive first paint, as on boot).
function suspend() {
  if (!R || R.suspended) return; R.suspended = true; R.suspends = (R.suspends || 0) + 1;
  try { MS.clearProps && MS.clearProps(); } catch (e) {}
  dropGroup(); R.built = null; R.firstDone = false; R.bbHouses = R.bbTrees = R.bbProps = null;
  try { BB25.forget && BB25.forget(); BB25.prune(0); } catch (e) {}
  try { R.swept = (R.swept || 0) + sweepUnused(); } catch (e) {}
  try { R.renderer.renderLists.dispose(); } catch (e) {}
}
setInterval(() => { if (R && R.lastFrameAt && !R.suspended && !document.hidden && performance.now() - R.lastFrameAt > 3000) suspend(); }, 500); // the 3D view draws >= 2 fps even when idle
// ---------- scene ----------
function init(canvas) {
  // DPR cap: 1.25 on phones, 1.5 on bigger screens; lowered further at runtime if frames get slow.
  const dpr = Math.min(window.devicePixelRatio || 1, (canvas.clientWidth || innerWidth) < 700 ? 1.25 : 1.5);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: dpr < 1.4, alpha: false, powerPreference: "high-performance" });
  renderer.setPixelRatio(dpr); renderer.setClearColor(FOG, 1); renderer.localClippingEnabled = true;
  // perf/smooth-play: three.js checks every new program with getProgramParameter/getShaderInfoLog right after linking, a
  // synchronous GPU round trip that stalled the main thread 100-300 ms per new material in the phone trace (ANGLE/D3D on
  // Intel laptops compiles slowest). Our shaders are fixed; ?glcheck=1 turns the check back on for debugging.
  renderer.debug.checkShaderErrors = /[?&]glcheck=1(&|$)/.test(location.search);
  GLT = trackGL(renderer.getContext());
  const scene = new THREE.Scene(); scene.onBeforeRender = () => { try { flushShadows(scene); } catch (e) {} }; // all contact shadows: 1 draw
  scene.fog = new THREE.Fog(FOG, 1000, 2000);
  const camera = new THREE.PerspectiveCamera(60, 1, 5, 1e6);
  const world = new THREE.Group(); world.matrixAutoUpdate = false; scene.add(world);
  const T = makeTextures();
  const M = {
    ground: new THREE.MeshLambertMaterial({ map: T.ground }),
    grass: new THREE.MeshLambertMaterial({ map: T.grass, vertexColors: true, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 }),
    marsh: new THREE.MeshLambertMaterial({ map: T.marsh, vertexColors: true, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }),
    dirt: new THREE.MeshLambertMaterial({ map: T.dirt, vertexColors: true, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -6 }),
    cobble: new THREE.MeshLambertMaterial({ map: T.cobble, vertexColors: true, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8 }),
    path: new THREE.MeshLambertMaterial({ map: T.dirt, vertexColors: true, polygonOffset: true, polygonOffsetFactor: -5, polygonOffsetUnits: -10 }),
    // ArtBot terrain kinds (procedural stand-ins until assets/terrain loads; terrain3d.js swaps the maps in)
    stubble: new THREE.MeshLambertMaterial({ map: T.grass, vertexColors: true, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 }),
    forest: new THREE.MeshLambertMaterial({ map: T.grass, vertexColors: true, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 }),
    parking: new THREE.MeshLambertMaterial({ map: T.dirt, vertexColors: true, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -3 }),
    gravel: new THREE.MeshLambertMaterial({ map: T.dirt, vertexColors: true, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -7 }),
    sidewalk: new THREE.MeshLambertMaterial({ map: T.dirt, vertexColors: true, polygonOffset: true, polygonOffsetFactor: -5, polygonOffsetUnits: -10 }),
    mud: new THREE.MeshLambertMaterial({ map: T.dirt, vertexColors: true, polygonOffset: true, polygonOffsetFactor: -5, polygonOffsetUnits: -10 }),
    wall: new THREE.MeshLambertMaterial({ map: T.wall, vertexColors: true, side: THREE.DoubleSide }),
    lit: new THREE.MeshBasicMaterial({ map: T.wallLit, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2, fog: true }),
    roof: new THREE.MeshLambertMaterial({ map: T.roof, vertexColors: true, side: THREE.DoubleSide }),
    fence: new THREE.MeshLambertMaterial({ map: T.fence, alphaTest: 0.5, side: THREE.DoubleSide, vertexColors: true }),
    stone: new THREE.MeshLambertMaterial({ map: T.stone, side: THREE.DoubleSide, vertexColors: true }),
    hedge: new THREE.MeshLambertMaterial({ map: T.hedge, side: THREE.DoubleSide, vertexColors: true }),
    tree: new THREE.MeshLambertMaterial({ map: T.bark, color: 0x8a7a6a })
  };
  // Cutaway (per house, not a slicing plane): a house whose footprint sits on the camera -> player sightline,
  // nearer the camera than the player, is dropped whole in the fragment shader (no half-sliced walls). Trees use
  // their instance position; fences/hedges/walls are cut per fragment inside a narrow corridor.
  const cutU = { uCam: { value: new THREE.Vector2() }, uMe: { value: new THREE.Vector2() }, uCutOn: { value: 1 }, uCutW: { value: 1.6 } };
  for (const k of ["wall", "lit", "roof", "fence", "stone", "hedge", "tree"]) cutMaterial(M[k], cutU);
  const figs = new THREE.Group(); scene.add(figs);
  const hemi = new THREE.HemisphereLight(0xa8b0c8, 0x3a2a1c, 2.4); scene.add(hemi);
  const moon = new THREE.DirectionalLight(0xc8d0e8, 1.6); moon.position.set(-0.4, -0.6, 1); world.add(moon); world.add(moon.target);
  const torch = new THREE.PointLight(0xffa860, 2.2, 1, 0); world.add(torch);
  const groundGeo = new THREE.PlaneGeometry(1, 1);
  const ground = new THREE.Mesh(groundGeo, M.ground); world.add(ground);
  const shadowTex = canvasTex(64, 64, (g, w, h) => { const gr = g.createRadialGradient(32, 32, 2, 32, 32, 31); gr.addColorStop(0, "rgba(0,0,0,0.75)"); gr.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = gr; g.fillRect(0, 0, w, h); }, false);
  R = { renderer, scene, camera, world, T, M, ground, torch, moon, hemi, cutU, figs, shadowTex, figMeshes: new Map(), figMat: new Map(), cutMats: new Map(), mergedParts: null, art: null, texCache: new Map(), wanderers: [], dpr, dprMax: dpr, slow: 0, fast: 0, built: null, group: null, treeGeo: deadTreeGeometry(), stats: {} };
  // Debug / perf harness: read-only three.js renderer stats (draw calls, triangles, live textures/geometries, programs).
  window.__lcGLStats = () => { const i = renderer.info; return { calls: i.render.calls, triangles: i.render.triangles, points: i.render.points, lines: i.render.lines, frame: i.render.frame, textures: i.memory.textures, geometries: i.memory.geometries, programs: (i.programs || []).length, texMB: +(GLT.bytes / 1048576).toFixed(1), texN: GLT.map.size, rbMB: +(GLT.rb / 1048576).toFixed(1), texPeakMB: +(GLT.peak / 1048576).toFixed(1), texNear: !!R.texNear, pxm: R.pxm && +R.pxm.toFixed(1), suspends: R.suspends || 0, jumps: R.jumps || 0, swept: R.swept || 0, budgetSweeps: R.budgetSweeps || 0, dpr: R && R.dpr, sprites: window.__lcSprites ? { defs: __lcSprites.defs.size, tex: __lcSprites.tex.size, phone: __lcSprites.phone, disposed: __lcSprites.disposed, capped: __lcSprites.capped, cap: __lcSprites.cap, near: __lcSprites.near } : null }; };
  FX.setOccluder(occludedAt); FX.setBlocker && FX.setBlocker(blocked);
  // r8: art3d (GLB props + legacy textures, ~1.4 MB on a phone) loads once the avatar is up or after 12 s, not at init:
  // it competed with the player's atlases for the first seconds (tools/perf/LOAD-PROFILE.md)
  R.initAt = performance.now(); SPRS.renderer = renderer; // sprites25d spreads atlas uploads over frames with it
  R.loadArt3d = () => { if (R.artK === 1) return; R.artK = 1; import("./art3d.js").then((m) => { R.mergedParts = m.mergedParts; R.art = m.art; m.loadArt(R); }).catch(() => {}); };
  return R;
}

function build(s, cx, cy, skip, rad) {
  // cx,cy: build centre in metres. Features from every loaded cell, culled to RADIUS.
  if (R.group) dropGroup();
  try { BB25.resetCounts && BB25.resetCounts(); } catch (e) {} // B.tc = this build's type counts
  // Batches per material and per quadrant around the build centre: still few draw calls, but the
  // quadrants behind the camera are frustum-culled.
  const KINDS = ["grass", "stubble", "forest", "parking", "marsh", "dirt", "gravel", "cobble", "path", "sidewalk", "mud", "wall", "lit", "roof", "fence", "stone", "hedge"];
  // Flat ground layers (roads, verges, paths, lots, fields) are one batch each, not one per quadrant: they are cheap
  // to draw and quadrant culling barely saved anything at street level, but it cost ~10 draw calls.
  const FLATK = new Set(["grass", "stubble", "parking", "marsh", "dirt", "gravel", "cobble", "path", "sidewalk", "mud"]), FB = Object.fromEntries([...FLATK].map((k) => [k, new Batch()]));
  const Q = [0, 1, 2, 3].map(() => Object.fromEntries(KINDS.map((k) => [k, FLATK.has(k) ? FB[k] : new Batch()])));
  const quad = (pts) => { let x = 0, y = 0; for (const p of pts) { x += p[0]; y += p[1]; } x /= pts.length; y /= pts.length; return (x > cx ? 1 : 0) + (y > cy ? 2 : 0); };
  let B = Q[0];
  const walkways = []; // sidewalk segments for ambient wanderers
  const toM = s.toM, R2 = (rad || RADIUS) * (rad || RADIUS);
  const trees = [], fences = [], spots = { lamp: [], grave: [], stall: [], barrel: [], cart: [], well: [] };
  let houses = 0, roads = 0, nearHouses = [];
  const near = (pts) => { // any vertex, or any segment (long 2-point roads: survey grid, placeholder village, motorways) within the radius
    for (const p of pts) if ((p[0] - cx) ** 2 + (p[1] - cy) ** 2 < R2) return true;
    for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], b = pts[i + 1], dx = b[0] - a[0], dy = b[1] - a[1], L2 = dx * dx + dy * dy || 1e-9, t = Math.max(0, Math.min(1, ((cx - a[0]) * dx + (cy - a[1]) * dy) / L2)); if ((a[0] + t * dx - cx) ** 2 + (a[1] + t * dy - cy) ** 2 < R2) return true; }
    return false;
  };
  const gravel = [], seen = new Set(), rsp = { barns: [], hay: [], fence: [], belt: [], gravelLines: [] }, RL = RURAL.lists(), rctx = { cx, cy, near2: PROP_R2, far2: R2, pointIn, area, hashStr };
  const prairie = RURAL.prairie(s.me, s.feats); R.prairie = prairie.length;
  // ArtBot 2.5D buildings / trees: once every atlas is in, houses become painted billboards (their 3D box stays depth-only)
  const bbCb = () => { clearTimeout(R.bbT); R.bbT = setTimeout(() => { if (R.built) R.built.ver = "art"; }, 600); }; // one rebuild once a batch has landed
  const BBD = s.bb25 === false ? {} : BB25.ready(bbCb), bbOn = s.bb25 !== false;
  const poleLines = [], ends = [], bio = { b: 0, bArea: 0, water: 0, wood: 0, field: 0 }, roadsP = [], bbList = [], DQ = { wall: new Batch(), lit: new Batch(), roof: new Batch() };
  for (const f of prairie.length ? s.feats.concat(prairie) : s.feats) {
    const id = f.t + f.c[0][0] + "," + f.c[0][1] + "," + f.c.length;
    if (seen.has(id)) continue; seen.add(id); // features straddling two cells come twice
    const pts = f.c.map((q) => toM(q[0], q[1]));
    if (!near(pts) && !(f.t === "g" && pts.length > 3 && pointIn(pts, cx, cy))) continue; // big fields: player inside
    B = Q[quad(pts)];
    if (pts.length > 2) { const a0 = Math.abs(area(pts)); if (f.t === "b") { bio.b++; bio.bArea += a0; } else if (f.t === "w") bio.water += a0; else if (f.t === "g") { if (f.k === "wood") bio.wood += a0; else if (f.k === "field" || f.farm) bio.field += a0; } } else if (f.t === "w") bio.water += 400; // biome counts (stage backdrop)
    if (f.t === "g" && (f.k === "field" || f.k === "yard" || f.k === "scrub")) { if (f.farm) flatPoly(B.stubble, pts, 0.01, TER.tile("stubble", 10), [0.95, 0.72, 0.42]); else flatPoly(B.grass, pts, 0.01, TER.tile("grass", 10), f.k === "field" ? [0.95, 0.72, 0.42] : f.k === "yard" ? [0.7, 0.6, 0.5] : [0.75, 0.7, 0.55]); }
    if (f.t === "g" && f.k === "parking") { flatPoly(B.parking, pts, 0.015, TER.tile("parking", 8)); continue; } // asphalt lot: no trees
    if (f.t === "s" && bbOn && pts.length >= 3 && near(pts)) { // silos: painted grain bins / elevator once that art is in
      const A1 = Math.abs(area(pts)), ty = BB25.typeOf(f, A1);
      if (BB25.defsFor(ty, bbCb)) { const o = house(DQ.wall, DQ.lit, DQ.roof, pts, Math.max(6, f.h || (ty === "elevator" ? 28 : 8)), hashStr(id) * 1000, true); if (o) bbList.push({ ...bbFoot(pts, f, A1, 0, roadsP), type: ty, f }); continue; }
    }
    if (RURAL.scatter(f, pts, id, RL, rctx)) continue;
    if (f.t === "b" && f.k === "barn" && rsp.barns.length < 6 && !(bbOn && BB25.defsFor(BB25.typeOf(f, Math.abs(area(pts))), bbCb)) && peekSprite("props", "ruined_barn")) { // v27 painted barn types win // ArtBot ruined barn billboard replaces the box near the player
      const mx = pts.reduce((a, p) => a + p[0], 0) / pts.length, my = pts.reduce((a, p) => a + p[1], 0) / pts.length;
      if ((mx - cx) ** 2 + (my - cy) ** 2 < 140 * 140) { rsp.barns.push([mx, my, Math.max(0.8, Math.min(1.6, Math.sqrt(Math.abs(area(pts))) / 12))]); continue; }
    }
    if (f.t === "b") nearHouses.push([f, pts, Math.min(...pts.map((p) => (p[0] - cx) ** 2 + (p[1] - cy) ** 2))]);
    else if (f.t === "r") {
      roads++; if (f.k !== "path") { roadsP.push(pts); if (f.k === "major" || f.gravel) poleLines.push([pts, f.k === "major" ? 11 : 7]); ends.push([pts[0], pts[1]], [pts[pts.length - 1], pts[pts.length - 2]]); }
      if (f.k === "path") { const sw = f.hw === "sidewalk" || f.hw === "footway"; ribbon(sw ? B.sidewalk : B.mud, pts, sw ? 2 : 2.4, 0.06, TER.tile(sw ? "sidewalk" : "mud", 4), [0.9, 0.85, 0.8]); }
      else if (f.gravel) { ribbon(B.gravel, pts, 7, 0.04, TER.tile("gravel", 6), [0.85, 0.8, 0.72]); if (rsp.gravelLines.length < 40 && pts.some((p) => (p[0] - cx) ** 2 + (p[1] - cy) ** 2 < 100 * 100)) rsp.gravelLines.push(pts); for (let i = 0; i < pts.length - 1 && gravel.length < 60; i++) if (Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) > 25) gravel.push([pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]]); continue; } // gravel range road: no lanterns, no verge trees
      else {
        const w = f.k === "major" ? 11 : 7.5; ribbon(B.dirt, pts, w + 3.6, 0.03, TER.tile("dirt", 6), [0.8, 0.75, 0.7]); ribbon(B.cobble, pts, w, 0.05, TER.tile("cobble", 3), [1, 1, 1]); // verge = cracked sidewalk, carriageway = cobblestone
        for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], b = pts[i + 1], L = Math.hypot(b[0] - a[0], b[1] - a[1]); if (L > 8 && Math.hypot((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy) < 70) { const o = w / 2 + 0.9; const nx = -(b[1] - a[1]) / L * o, ny = (b[0] - a[0]) / L * o; walkways.push([a[0] + nx, a[1] + ny, b[0] + nx, b[1] + ny], [a[0] - nx, a[1] - ny, b[0] - nx, b[1] - ny]); } }
      }
      if (f.k !== "path") { // lantern posts every ~38 m, alternating sides, near the player only
        let run2 = 0; const seed2 = hashStr(id + "L"), w2 = (f.k === "major" ? 11 : 7.5) / 2 + 1.3;
        for (let i = 0; i < pts.length - 1; i++) {
          const p0 = pts[i], p1 = pts[i + 1], dx = p1[0] - p0[0], dy = p1[1] - p0[1], L = Math.hypot(dx, dy); if (L < 1) continue;
          for (let d = (38 - run2 % 38); d < L; d += 38) {
            const n = Math.floor((run2 + d) / 38), side = (n + Math.floor(seed2 * 7)) % 2 ? 1 : -1;
            const x = p0[0] + dx / L * d - dy / L * w2 * side, y = p0[1] + dy / L * d + dx / L * w2 * side;
            if ((x - cx) ** 2 + (y - cy) ** 2 < PROP_R2 && spots.lamp.length < 160) spots.lamp.push([x, y, Math.atan2(dy, dx) + (side > 0 ? Math.PI / 2 : -Math.PI / 2)]);
          }
          run2 += L;
        }
      }
      // dead trees along the verges of residential streets (front yards), every ~22 m on alternating sides
      if (f.k === "minor") {
        let run = 0; const seed = hashStr(id);
        for (let i = 0; i < pts.length - 1; i++) {
          const p0 = pts[i], p1 = pts[i + 1], dx = p1[0] - p0[0], dy = p1[1] - p0[1], L = Math.hypot(dx, dy); if (L < 1) continue;
          for (let d = (22 - run % 22); d < L; d += 22) {
            const n = Math.floor((run + d) / 22), side = n % 2 ? 1 : -1, off = 6.2 + hash(seed + n) * 1.5;
            if (hash(seed * 3 + n) < 0.35 || trees.length >= MAX_TREES) continue;
            const x = p0[0] + dx / L * d - dy / L * off * side, y = p0[1] + dy / L * d + dx / L * off * side;
            if ((x - cx) ** 2 + (y - cy) ** 2 < R2) trees.push([x, y, hash(seed + n * 1.7)]);
          }
          run += L;
        }
      }
    } else if (f.t === "w") { if (f.k === "line") ribbon(B.marsh, pts, 4, 0.02, TER.tile("marsh", 6), [1, 1, 1]); else flatPoly(B.marsh, pts, 0.02, TER.tile("marsh", 12)); }
    else if (f.t === "g") {
      if (f.k === "wood") flatPoly(B.forest, pts, 0.012, TER.tile("forest", 10), [0.7, 0.75, 0.65]); else if (f.farm) flatPoly(B.stubble, pts, 0.01, TER.tile("stubble", 10)); else flatPoly(B.grass, pts, 0.01, TER.tile("grass", 10), [1, 1, 1]);
      // scatter dead trees inside parks/woods (deterministic per feature)
      const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
      const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
      const A = Math.abs(area(pts)), per = f.k === "wood" ? 60 : 180, n = Math.min(300, Math.floor(A / per));
      const seed = hashStr(id);
      if (f.k === "grave") for (let i = 0, ng = Math.min(80, Math.floor(A / 35)); i < ng && spots.grave.length < 240; i++) {
        const x = x0 + hash(seed * 13 + i * 3.1) * (x1 - x0), y = y0 + hash(seed * 17 + i * 1.9) * (y1 - y0);
        if ((x - cx) ** 2 + (y - cy) ** 2 < PROP_R2 && pointIn(pts, x, y)) spots.grave.push([x, y, (hash(seed + i) - 0.5) * 0.5]);
      }
      for (let i = 0; i < n && trees.length < MAX_TREES; i++) {
        const x = x0 + hash(seed * 97 + i * 1.37) * (x1 - x0), y = y0 + hash(seed * 31 + i * 2.11) * (y1 - y0);
        if ((x - cx) ** 2 + (y - cy) ** 2 > R2) continue;
        if (pointIn(pts, x, y)) trees.push([x, y, hash(seed + i)]);
      }
    } else if (f.t === "x") {
      if (f.k === "hedge") hedgeBox(B.hedge, pts, 0.9, 1.3);
      else if (f.k === "wall") wallStrip(B.stone, pts, 1.8, 3, [1, 1, 1]);
      else { wallStrip(B.fence, pts, 1.5, 2, [1, 1, 1]); if (fences.length < 400) fences.push(pts); } // r8b: raven perches
    } else if (f.t === "t") trees.push([pts[0][0], pts[0][1], hashStr(id)]);
    else if (f.t === "p" && (pts[0][0] - cx) ** 2 + (pts[0][1] - cy) ** 2 < PROP_R2) {
      const r = hashStr(id), q = [pts[0][0], pts[0][1], r * 6.28];
      if (f.k === "stall" && spots.stall.length < 40) { spots.stall.push(q); spots.barrel.push([q[0] + 1.8, q[1] + 0.6, r * 3], [q[0] - 1.6, q[1] + 0.9, r * 5]); if (r < 0.4) spots.cart.push([q[0] + 3, q[1] - 2, r * 9]); }
      else if (f.k !== "stall" && r < 0.5 && spots.well.length < 20) spots.well.push(q);
    }
  }
  RL.trees.forEach((t) => { if (trees.length < MAX_TREES) trees.push(t); }); // shelterbelts + lone field trees
  // Houses nearest first, capped for phones.
  nearHouses.sort((a, b) => a[2] - b[2]);
  let sumH = 0, sumA = 0;
  const nearList = [], occ = [];
  for (const [f, pts, d2] of nearHouses.slice(0, MAX_HOUSES)) {
    const seed = hashStr(f.c[0].join());
    if (skip && skip === f.c[0].join()) continue; // the player stands inside this footprint: leave it out
    if (d2 < 60 * 60) nearList.push({ id: f.c[0].join(), pts });
    B = Q[quad(pts)];
    const h = f.h || (f.k === "chapel" ? 9 : 5.2 + hash(seed) * 2.3);
    const A0 = Math.abs(area(pts)), bbType = bbOn && A0 < 6000 ? BB25.typeOf(f, A0) : null, bbOk = !!(bbType && BB25.defsFor(bbType, bbCb)); // per-type art, loaded on first use (3D until it lands)
    const o = bbOk ? house(DQ.wall, DQ.lit, DQ.roof, pts, h, seed * 1000, true) : house(B.wall, B.lit, B.roof, pts, h, seed * 1000, d2 > LOD_NEAR * LOD_NEAR); houses++;
    if (bbOk && o) bbList.push({ ...bbFoot(pts, f, A0, seed, roadsP), type: bbType, f }); sumH += h; sumA += Math.abs(area(pts));
    if (o && d2 < OCC_R * OCC_R) occ.push(o);
  }
  const group = new THREE.Group();
  const doneB = new Set(); Q.forEach((B, qi) => { for (const k in B) { if (doneB.has(B[k])) continue; doneB.add(B[k]); const g = B[k].geom(); if (g) { const m = new THREE.Mesh(g, R.M[k]); m.name = k; m.userData.q = qi; group.add(m); } } });
  if (bbList.length) { // depth-only footprint boxes (+ cutaway shader) after the billboards, then the billboards
    if (!R.M.depth) R.M.depth = cutMat(new THREE.MeshBasicMaterial({ colorWrite: false }));
    for (const k in DQ) { const g = DQ[k].geom(); if (g) { const m = new THREE.Mesh(g, R.M.depth); m.name = "depth-" + k; m.renderOrder = 2; group.add(m); } }
    const bg = BB25.buildHouses(R, bbList, cutMat); if (bg) group.add(bg); R.bbHouses = bg;
  } else R.bbHouses = null;
  R.biome = BD.biome(s.me.lat, s.me.lng, bio); R.bio = bio;
  R.nearList = nearList; R.occ = occ; R.fences = fences; R.walkways = walkways; R.wanderers = [];
  const A = R.art && R.art.ready ? R.art.models : null;
  let propCount = 0;
  const instance = (parts, list, scaleOf, name) => {
    if (!parts || !list.length) return 0;
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), sc = new THREE.Vector3(), p = new THREE.Vector3();
    for (const part of parts) {
      const inst = new THREE.InstancedMesh(part.geo, cutMat(part.mat), list.length); inst.name = name;
      list.forEach((t, i) => { const k = scaleOf(t), lean = name === "lamps" ? (hash(t[0] * 0.37 + t[1]) - 0.5) * 0.16 : 0; e.set(lean, lean * 0.6, t[2]); /* lamp posts lean a little */ q.setFromEuler(e); sc.set(k, k, k); p.set(t[0], t[1], 0); m.compose(p, q, sc); inst.setMatrixAt(i, m); });
      inst.computeBoundingSphere(); group.add(inst);
    }
    return list.length;
  };
  const treeParts = A && [A.tree1, A.tree2, A.tree3].map((x) => x && R.mergedParts(x)).filter(Boolean);
  R.bbTrees = null;
  if (trees.length && BBD.trees) { const tg = BB25.buildTrees(R, trees.map(([x, y, r]) => ({ x, y, r, s: 0.85 + hash(r * 5.3) * 0.5 })), cutMat); if (tg) { group.add(tg); R.bbTrees = tg; } }
  else if (trees.length && treeParts && treeParts.length) {
    const by = treeParts.map(() => []);
    trees.forEach(([x, y, r]) => by[Math.floor(hash(r * 3.7) * by.length) % by.length].push([x, y, r * 6.28, r]));
    by.forEach((list, i) => instance(treeParts[i], list, (t) => 0.85 + t[3] * 0.55, "trees"));
  } else if (trees.length) {
    const inst = new THREE.InstancedMesh(R.treeGeo, R.M.tree, trees.length); inst.name = "trees";
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), sc = new THREE.Vector3(), p = new THREE.Vector3();
    trees.forEach(([x, y, r], i) => { const h = 6 + r * 6; e.set((r - 0.5) * 0.12, (hash(r * 7) - 0.5) * 0.12, r * 6.28); q.setFromEuler(e); sc.set(h, h, h); p.set(x, y, 0); m.compose(p, q, sc); inst.setMatrixAt(i, m); });
    inst.computeBoundingSphere(); group.add(inst);
  }
  // ---- Artbot2 2.5D props (instanced billboards, lazy per prop; 3D models stay for any prop whose art is not in yet)
  const PN = ["lamp_post_gaslamp", "power_pole_wires", "mailbox_rusted", "stop_sign_gothic", "fence_picket_rot", "fence_rail_split", "fence_iron_cemetery", "hedge_dead", "hedge_overgrown", "well_stone", "cart_broken", "market_stall_tattered", "barrels_rotten", "gravestone_rounded", "gravestone_cross", "gravestone_broken", ...CLUTTER];
  const PD = bbOn ? BB25.propDefs(PN, bbCb) : {}, PL = [], inR = (x, y) => (x - cx) ** 2 + (y - cy) ** 2 < PROP_R2, cap = {}, put = (name, x, y, face, lim) => { if (!PD[name] || !inR(x, y) || (cap[name] = (cap[name] || 0) + 1) > (lim || 120)) return; PL.push({ name, x, y, face }); };
  const GRAVES = ["gravestone_rounded", "gravestone_cross", "gravestone_broken"];
  spots.lamp.forEach((t) => put("lamp_post_gaslamp", t[0], t[1], t[2] + Math.PI, 160));
  spots.grave.forEach((t, i) => put(GRAVES[Math.floor(hash(t[0] * 3.1 + t[1]) * 3) % 3], t[0], t[1], t[2] - Math.PI / 2, 240));
  spots.stall.forEach((t) => put("market_stall_tattered", t[0], t[1], t[2], 40)); spots.barrel.forEach((t) => put("barrels_rotten", t[0], t[1], t[2], 60));
  spots.cart.forEach((t) => put("cart_broken", t[0], t[1], t[2], 30)); spots.well.forEach((t) => put("well_stone", t[0], t[1], t[2], 20));
  for (const [pts, w] of poleLines) { let run = 0; for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], b = pts[i + 1], dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy); if (L < 1) continue; for (let d = 45 - run % 45; d < L; d += 45) { const o = w / 2 + 2.4; put("power_pole_wires", a[0] + dx / L * d + dy / L * o, a[1] + dy / L * d - dx / L * o, Math.atan2(dy, dx) - Math.PI / 2, 60); } run += L; } } // opposite verge to the lamps
  { const seenE = new Map(); for (const [p, q] of ends) { const k = Math.round(p[0]) + "," + Math.round(p[1]); seenE.set(k, (seenE.get(k) || []).concat([[p, q]])); }
    for (const list of seenE.values()) if (list.length >= 2) { const [p, q] = list[0], dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy) || 1; put("stop_sign_gothic", p[0] + dx / L * 5 + dy / L * 4.6, p[1] + dy / L * 5 - dx / L * 4.6, Math.atan2(-dy, -dx), 30); } } // intersections: shared road ends
  for (const hb of bbList) { const fx = Math.cos(hb.face), fy = Math.sin(hb.face), sx = -fy, sy = fx, u = hash(hb.x * 0.13 + hb.y * 0.71);
    { const cl = clutterFor(hb.type, hb.f, u); for (let i = 0; i < cl.length; i++) { const a2 = hb.face + 2.4 * i + u * 6.28, r = Math.max(hb.w, hb.d) / 2 + 1.5 + hash(u * 31 + i) * 3.5; put(cl[i], hb.x + Math.cos(a2) * r, hb.y + Math.sin(a2) * r, a2 + hash(u + i) * 2, 36); } } // a039105b clutter: rubble / beams / sacks / bones / crows round ruins, graves round churches, hay by barns
    if (/^(house|two_storey|farmhouse)$/.test(hb.type)) put("mailbox_rusted", hb.x + fx * (hb.d / 2 + 2.6) + sx * hb.w * 0.3, hb.y + fy * (hb.d / 2 + 2.6) + sy * hb.w * 0.3, hb.face, 80);
    if (/^(house|two_storey)$/.test(hb.type) && u < 0.55) { const nm = u < 0.15 ? "hedge_dead" : u < 0.22 ? "hedge_overgrown" : "fence_picket_rot", side = u < 0.35 ? 1 : -1; for (const dd of [-1.6, 1.4]) put(nm, hb.x + sx * side * (hb.w / 2 + 1.6) + fx * dd, hb.y + sy * side * (hb.w / 2 + 1.6) + fy * dd, hb.face + Math.PI / 2, 140); } // lot line, runs front to back
    if (hb.type === "chapel") for (let i = 0; i < 9; i++) { const a = hb.face + Math.PI * (0.55 + i * 0.1), r = Math.max(hb.w, hb.d) / 2 + 4 + (i % 3) * 2.2; put(GRAVES[i % 3], hb.x + Math.cos(a) * r, hb.y + Math.sin(a) * r, hb.face, 240); if (i % 3 === 0) put("fence_iron_cemetery", hb.x + Math.cos(a) * (r + 3), hb.y + Math.sin(a) * (r + 3), a, 60); }
    if (hb.type === "farmhouse" || hb.type === "barn") { put("well_stone", hb.x + fx * (hb.d / 2 + 7) - sx * 4, hb.y + fy * (hb.d / 2 + 7) - sy * 4, hb.face, 20); if (u < 0.6) put("cart_broken", hb.x + sx * (hb.w / 2 + 5), hb.y + sy * (hb.w / 2 + 5), hb.face + 0.6, 30); for (const k of [-1, 0, 1]) put("fence_rail_split", hb.x + fx * (hb.d / 2 + 11) + sx * k * 3, hb.y + fy * (hb.d / 2 + 11) + sy * k * 3, hb.face, 120); }
  }
  R.bbProps = PL.length ? BB25.buildProps(R, PL, cutMat) : null; if (R.bbProps) group.add(R.bbProps); propCount += PL.length;
  if (A) {
    if (!PD.lamp_post_gaslamp) propCount += instance(A.lamp && R.mergedParts(A.lamp), spots.lamp, () => 1, "lamps");
    if (!PD.gravestone_rounded) propCount += instance(A.grave && R.mergedParts(A.grave), spots.grave, (t) => 0.9 + Math.abs(t[2]) * 0.4, "graves");
    if (!PD.market_stall_tattered) propCount += instance(A.stall && R.mergedParts(A.stall), spots.stall, () => 1, "stalls");
    if (!PD.barrels_rotten) propCount += instance(A.barrel && R.mergedParts(A.barrel), spots.barrel, () => 1, "barrels");
    if (!PD.cart_broken) propCount += instance(A.cart && R.mergedParts(A.cart), spots.cart, () => 1, "carts");
    if (!PD.well_stone) propCount += instance(A.well && R.mergedParts(A.well), spots.well, () => 1, "wells");
  } else if (spots.lamp.length && !PD.lamp_post_gaslamp) { // procedural fallback: iron post + ember lantern
    if (!R.lampGeo) { const post = new THREE.BoxGeometry(0.14, 0.14, 3).translate(0, 0, 1.5), lan = new THREE.BoxGeometry(0.32, 0.32, 0.42).translate(0, 0.25, 2.8); R.lampGeo = [post, lan]; R.lampMat = [cutMat(new THREE.MeshLambertMaterial({ color: 0x1c1712 })), new THREE.MeshBasicMaterial({ color: 0xff9a40, fog: true })]; }
    propCount += instance([{ geo: R.lampGeo[0], mat: R.lampMat[0] }, { geo: R.lampGeo[1], mat: R.lampMat[1] }], spots.lamp, () => 1, "lamps");
  }
  const fenceParts = A && A.fence ? R.mergedParts(A.fence) : null;
  const rb = RURAL.buildRural(group, RL, cutMat, fenceParts);
  // sprite props near the player: hay bales in fields, broken fence panels, shelterbelt trees (sampled from the scatter)
  RL.tuft.forEach((t, i) => { if (i % 97 === 13 && rsp.hay.length < 14) rsp.hay.push([t[0], t[1], 0.9 + (i % 5) * 0.08]); });
  RL.post.forEach((t, i) => { if (i % 9 === 4 && rsp.fence.length < 14) rsp.fence.push([t[0], t[1], 1]); });
  RL.trees.forEach((t, i) => { if (i % 3 === 1 && rsp.belt.length < 16) rsp.belt.push([t[0] + 2.2, t[1] + 1.4, 0.9 + t[2] * 0.3]); });
  R.ruralSprites = rsp;
  R.rural = rb.counts; R.gravel = gravel; R.ruralSpots = { elev: RL.elev, pump: RL.pump, bin: RL.bin };
  R.spots = spots;
  R.world.add(group); R.group = group;
  R.stats = { rural: R.rural, prairie: R.prairie, houses, roads, trees: trees.length, props: propCount, draws: group.children.length + 1, avgH: houses ? +(sumH / houses).toFixed(1) : 0, avgFootprint: houses ? Math.round(sumA / houses) : 0, kinds: [...new Set(group.children.map((m) => m.name))], skipped: skip || "" };
}
function pointIn(poly, x, y) { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const a = poly[i], b = poly[j]; if ((a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]) c = !c; } return c; }

// s = { canvas, W, H, ps:{x,y}, pitch, bearing (deg), persp, u (px per metre), origin:{lat,lng}, me:{lat,lng}, feats, ver }
export function frame(s) {
  if (!R) init(s.canvas);
  R.lastFrameAt = performance.now(); if (R.suspended) R.suspended = false;
  const { renderer, camera, world } = R;
  const size = renderer.getSize(new THREE.Vector2());
  if (size.x !== s.W || size.y !== s.H) renderer.setSize(s.W, s.H, false);
  // metres from the fixed origin, Web Mercator so it matches the CSS plane exactly
  // The metre frame is anchored once and kept while walking: app.js's origin (HERE) moves with every GPS fix, and
  // keying the scene on it rebuilt everything once a second (the walk's long tasks). The camera translates by -me,
  // so the anchor never shows; re-anchor only 3 km out (float precision) or when the caller jumps (teleport).
  const o = s.origin, A0 = R.anchor;
  if (!A0 || Math.abs(o.lat - A0.lat) * 111320 > 3000 || Math.abs(o.lng - A0.lng) * 111320 * Math.cos(o.lat * Math.PI / 180) > 3000) R.anchor = { lat: o.lat, lng: o.lng };
  const k = 40075016.686 * Math.cos(R.anchor.lat * Math.PI / 180), ox = mercX(R.anchor.lng), oy = mercY(R.anchor.lat);
  s.toM = (lat, lng) => [(mercX(lng) - ox) * k, (mercY(lat) - oy) * k];
  const me = s.toM(s.me.lat, s.me.lng);
  const key = R.anchor.lat + "," + R.anchor.lng;
  // Standing inside a mapped footprint (GPS drift, malls, the default address)? Rebuild without that house.
  let inside = "";
  for (const h of R.nearList || []) if (pointIn(h.pts, me[0], me[1])) { inside = h.id; break; }
  if (R.built && R.built.skip && !inside && (R.nearSkip || []).some((h) => pointIn(h.pts, me[0], me[1]))) inside = R.built.skip;
  if (!R.built || R.built.partial || R.built.ver !== s.ver || R.built.key !== key || Math.hypot(me[0] - R.built.x, me[1] - R.built.y) > REBUILD_AT || inside !== R.built.skip) {
    const skipPts = inside && (R.nearList || []).find((h) => h.id === inside);
    const why = !R.built ? "first" : R.built.partial ? "full" : R.built.ver !== s.ver ? "ver" : R.built.key !== key ? "origin" : inside !== R.built.skip ? "skip" : "move";
    R.rebuilds = R.rebuilds || {}; R.rebuilds[why] = (R.rebuilds[why] || 0) + 1;
    // Progressive first paint: the very first build covers only the nearest 90 m (streets show at once); the full
    // 210 m build follows on the next frame, after that one has been drawn.
    const first = !R.built && !R.firstDone; R.firstDone = true;
    const bt0 = performance.now(); build(s, me[0], me[1], inside, first ? 90 : 0); (R.buildMs = R.buildMs || []).push(why + ":" + Math.round(performance.now() - bt0)); if (R.buildMs.length > 40) R.buildMs.shift(); // debug: last builds
    if (!R.terK && R.renderer.compileAsync && R.renderer.extensions.has("KHR_parallel_shader_compile")) { try { R.renderer.compileAsync(R.scene, R.camera).catch(() => {}); } catch (e) {} } // r8: link the remaining programs off the frame, only where KHR_parallel_shader_compile exists (without it compileAsync blocks, and crashed SwiftShader in tests)
    if (!R.terK) { R.terK = 1; TER.init(!!(window.__lcSprites && window.__lcSprites.lowGPU)).then((ok) => { if (ok && TER.apply(R.M) && R.built) R.built.ver = "terrain"; }); } // ArtBot terrain after the first build
    const jump = R.built && (why === "origin" || Math.hypot(me[0] - R.built.x, me[1] - R.built.y) > 1000);
    R.built = { ver: s.ver, key, x: me[0], y: me[1], skip: inside, partial: first };
    if (jump) { try { BB25.prune(0); R.swept = (R.swept || 0) + sweepUnused(); } catch (e) {} R.jumps = (R.jumps || 0) + 1; } // location jump: free the old area's atlases now, not after 30 s
    R.nearSkip = skipPts ? [skipPts] : (inside ? R.nearSkip : []);
  }
  texDetail(s);
  // CSS camera: perspective `persp` px at origin ps; plane rotateX(pitch) rotateZ(bearing); 1 m = u px.
  const fov = 2 * Math.atan(s.H / 2 / s.persp) * 180 / Math.PI;
  camera.fov = fov; camera.aspect = s.W / s.H; camera.position.set(0, 0, s.persp);
  camera.near = 5; camera.far = s.persp + (FOG_FAR + 30) * s.u;
  camera.setViewOffset(s.W, s.H, s.W / 2 - s.ps.x, s.H / 2 - s.ps.y, s.W, s.H);
  camera.updateProjectionMatrix();
  const p = s.pitch * Math.PI / 180, b = s.bearing * Math.PI / 180;
  const F = new THREE.Matrix4().makeScale(1, -1, 1), RX = new THREE.Matrix4().makeRotationX(p), RZ = new THREE.Matrix4().makeRotationZ(b);
  const S = new THREE.Matrix4().makeScale(s.u, s.u, s.u), Tm = new THREE.Matrix4().makeTranslation(-me[0], -me[1], 0);
  world.matrix.copy(F).multiply(RX).multiply(RZ).multiply(S).multiply(Tm); world.matrixWorldNeedsUpdate = true;
  R.scene.fog.near = s.persp + FOG_NEAR * s.u; R.scene.fog.far = s.persp + FOG_FAR * s.u;
  // themed ground follows the player, texture locked to world metres (snap to the 8 m texture period)
  const G = (FOG_FAR + 60) * 2, sx = Math.round(me[0] / 8) * 8, sy = Math.round(me[1] / 8) * 8;
  R.ground.position.set(sx, sy, 0); R.ground.scale.set(G, G, 1); OVL.tick(R, !!(window.__lcSprites && window.__lcSprites.lowGPU));
  { const gt = TER.tile("ground", R.groundTile || 8); R.M.ground.map.repeat.set(G / gt, G / gt); if (R.M.ground.normalMap && R.M.ground.normalMap !== R.M.ground.map) R.M.ground.normalMap.repeat.copy(R.M.ground.map.repeat); }
  R.torch.position.set(me[0], me[1], 2.6); R.torch.distance = 28 * s.u;
  if (R.camW) { const dx = R.camW[0] - me[0], dy = R.camW[1] - me[1], L = Math.hypot(dx, dy) || 1; R.torch.position.set(me[0] + dx / L * 1.4, me[1] + dy / L * 1.4, 2.4); } // held a step toward the camera so the avatar's back is lit
  // Camera position in world metres (for the cutaway corridor and occlusion rays).
  const inv = new THREE.Matrix4().copy(world.matrix).invert(), cw = new THREE.Vector3(0, 0, s.persp).applyMatrix4(inv);
  R.camW = [cw.x, cw.y, cw.z]; R.me = me;
  R.cutU.uCam.value.set(cw.x, cw.y); R.cutU.uMe.value.set(me[0], me[1]); R.cutU.uCutOn.value = s.cut === false ? 0 : 1;
  const t0 = performance.now();
  const nowMs = performance.now(), dtf = Math.min(0.25, (nowMs - (R.lastFx || nowMs)) / 1000); R.lastFx = nowMs;
  try { FX.update(R, s, dtf); } catch (e) { if (!R.fxErr) { R.fxErr = String(e); console.warn("worldfx", e); } }
  R.clock = (R.clock || 0) + dtf; try { BB25.update(R, R.bbHouses, R.clock); BB25.update(R, R.bbTrees, R.clock); BB25.update(R, R.bbProps, R.clock); R.stats.bb25 = BB25.stats(); } catch (e) { if (!R.bbErr) { R.bbErr = String(e); console.warn("bb25", e); } }
  try { HAUNT.update(R, s, dtf, FX.camera() || camera); } catch (e) { if (!R.hauntErr) { R.hauntErr = String(e); console.warn("haunts", e); } }
  window.__lcSprites.world = world;
  if (!R.artK && (R.stats.avatar3d || performance.now() - R.initAt > 12000)) { const go = () => R.loadArt3d(); if (window.requestIdleCallback) requestIdleCallback(go, { timeout: 2000 }); else setTimeout(go, 200); R.artK = 0.5; }
  try { R.stats.avatar3d = !FX.staged() && MS.avatar(R, s, dtf, me); if (FX.staged() && MS.avatar && window.__lcMapSprites.avatar) window.__lcMapSprites.avatar.node.visible = false; MS.updateProps(R, dtf); R.stats.sprites = MS.stats(); R.stats.ambient = AMB.update(R, FX.staged() ? { ...s, u: 1 } : s, dtf, me); /* stage renders with an identity world matrix */ } catch (e) { if (!R.msErr) { R.msErr = String(e); console.warn("mapsprites", e); } }
  try { JU.tick(R, s, dtf, me); R.stats.juice = JU.stats(); } catch (e) { if (!R.juErr) { R.juErr = String(e); console.warn("juice", e); } }
  if (FX.staged()) { R.cutU.uCutOn.value = 0; placeFigures({ ...s, figures: [] }, me, p, b, true); } else placeFigures(s, me, p, b);
  // Labels / tap targets: which standees are hidden behind a house (throttled; the DOM layer reads stats.occluded).
  if (!R.occAt || nowMs - R.occAt > 120) {
    R.occAt = nowMs; const hid = [];
    for (const g of s.figures || []) { const m = s.toM(g.lat, g.lng); if (occludedAt(m[0], m[1], (g.h || 1.6) * 0.75)) hid.push(g.key); }
    R.stats.occluded = hid;
    if (s.heading != null) R.stats.wallAhead = wallAhead(me, s.heading, 18);
  }
  if (!FX.staged()) HAUNT.cameraFx(camera, dtf); else if (camera.zoom !== 1) { camera.zoom = 1; camera.updateProjectionMatrix(); }
  const jk = !FX.staged() && JU.camOffset(); if (jk) { world.matrix.premultiply(new THREE.Matrix4().makeTranslation(jk[0], jk[1], 0)); world.matrixWorldNeedsUpdate = true; } // r8 chest / level-up camera nudge (px)
  if (!OVL.post(renderer, R.scene, FX.camera() || camera, R.lastFrameMs || 0)) renderer.render(R.scene, FX.camera() || camera);
  R.lastFrameMs = performance.now() - t0; R.stats.lut = OVL.lutActive(); R.stats.overlayDecals = window.__lcOverlay.decalCount || 0;
  adaptResolution(performance.now() - t0);
  R.stats.dpr = R.dpr; R.stats.figures = R.figMeshes.size; R.stats.wanderers = R.wanderers.length;
  R.stats.calls = renderer.info.render.calls; R.stats.tris = renderer.info.render.triangles;
  return R.stats;
}
// Dynamic resolution: if render calls average > 22 ms, drop the pixel ratio in steps (down to 0.6);
// raise it back toward the cap when frames are cheap again.
function adaptResolution(ms) {
  if (ms > 22) { R.slow++; R.fast = 0; } else if (ms < 8) { R.fast++; R.slow = 0; } else { R.slow = Math.max(0, R.slow - 1); R.fast = 0; }
  let d = R.dpr;
  if (R.slow >= 6) { d = Math.max(0.6, +(d - 0.15).toFixed(2)); R.slow = 0; }
  if (R.fast >= 40) { d = Math.min(R.dprMax, +(d + 0.1).toFixed(2)); R.fast = 0; }
  if (d !== R.dpr) { R.dpr = d; R.renderer.setPixelRatio(d); }
}
function texFor(src) {
  let t = R.texCache.get(src);
  if (!t) {
    t = new THREE.TextureLoader().load(src, (tx) => { tx.userData.aspect = tx.image.width / tx.image.height; R.dirty = true; });
    t.colorSpace = THREE.SRGBColorSpace; t.userData.aspect = 0.6; R.texCache.set(src, t);
  }
  return t;
}
const PLANE = new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0).rotateX(Math.PI / 2); // x across, z up, feet at origin
// Figures (NPCs, hordes, caches, cottages) as depth-tested, camera-facing standees in the 3D world, so
// houses in front hide them. The DOM sprites stay on top (invisible) for tapping and labels.
function figMat(src) {
  let m = R.figMat.get(src);
  if (!m) { m = new THREE.MeshBasicMaterial({ map: texFor(src), alphaTest: 0.4, side: THREE.DoubleSide, color: 0xd6cec4, fog: true }); R.figMat.set(src, m); }
  return m;
}
function figure(key, src, x, y, h, b, p) {
  let f = R.figMeshes.get(key);
  if (!f) {
    if (!R.shadowGeo) { R.shadowGeo = new THREE.PlaneGeometry(1, 1); R.shadowMat = new THREE.MeshBasicMaterial({ map: R.shadowTex, transparent: true, depthWrite: false, fog: true }); }
    const mesh = new THREE.Mesh(PLANE, figMat(src)), sh = new THREE.Mesh(R.shadowGeo, R.shadowMat);
    R.world.add(mesh); R.world.add(sh);
    f = { mesh, sh, src }; R.figMeshes.set(key, f);
  }
  if (f.src !== src) { f.mesh.material = figMat(src); f.src = src; }
  const asp = f.mesh.material.map.userData.aspect || 0.6;
  f.mesh.position.set(x, y, 0); f.mesh.rotation.set(0, 0, -b);
  f.mesh.scale.set(h * asp, 1, h / Math.max(0.5, Math.sin(p))); // counter the slight vertical foreshortening
  f.sh.position.set(x, y, 0.08); f.sh.scale.set(h * asp * 1.1, h * 0.35, 1); f.sh.rotation.set(0, 0, -b);
  f.seen = R.frameNo;
}
function placeFigures(s, me, p, b, quiet) {
  R.frameNo = (R.frameNo || 0) + 1;
  const dtn = Math.min(0.25, (performance.now() - (R.lastN || performance.now())) / 1000); R.lastN = performance.now();
  for (const g of s.figures || []) { if (FX.owns(g.key)) continue; const m = s.toM(g.lat, g.lng); if (MS.npc(R, g.key, g.src, m[0], m[1], null, R.frameNo, dtn)) continue; figure(g.key, g.src, m[0], m[1], g.h, b, p); }
  // ambient wanderers: villagers strolling on the sidewalks near the player (visual only)
  const now = performance.now(), dt = Math.min(0.25, ((now - (R.lastT || now)) / 1000)); R.lastT = now;
  if (!R.wanderers.length && R.walkways && R.walkways.length && (s.wanderArt || []).length) {
    const ways = R.walkways.slice().sort((a, c) => hash(a[0] + a[1]) - hash(c[0] + c[1]));
    const n = Math.min(s.wanderMax || 7, ways.length);
    for (let i = 0; i < n; i++) R.wanderers.push({ w: ways[i], t: hash(i + ways[i][0]), dir: hash(i * 3.3) < 0.5 ? 1 : -1, v: 1.0 + hash(i * 7.1) * 0.6, src: s.wanderArt[i % s.wanderArt.length], key: "wander" + i + ":" + (R.built && R.built.x) });
  }
  for (const w of quiet ? [] : R.wanderers) {
    const L = Math.hypot(w.w[2] - w.w[0], w.w[3] - w.w[1]) || 1;
    w.t += w.dir * w.v * dt / L; if (w.t > 1) { w.t = 1; w.dir = -1; } else if (w.t < 0) { w.t = 0; w.dir = 1; }
    const x = w.w[0] + (w.w[2] - w.w[0]) * w.t, y = w.w[1] + (w.w[3] - w.w[1]) * w.t;
    if (Math.hypot(x - me[0], y - me[1]) < 2.5) w.dir *= -1; // step aside from the player
    if (!MS.npc(R, w.key, w.src, x, y, null, R.frameNo, dt)) figure(w.key, w.src, x, y, 1.75, b, p);
  }
  MS.sweepNpcs(R.frameNo);
  for (const [k, f] of R.figMeshes) if (f.seen !== R.frameNo) { R.world.remove(f.mesh); R.world.remove(f.sh); R.figMeshes.delete(k); }
}
// Something is animating that must not be frame-starved (battle stage, chest opening, fx bursts, live haunt).
export function busy() { try { const h = window.__lcHauntApi; return FX.animating() || JU.busy() || BB25.growing() > 0 || !!(h && h.state().live.length); } catch { return false; } }
export function api() { return { THREE, R, FX, occludedAt }; }
export function stats() { return R ? { ...R.stats, calls: R.renderer.info.render.calls, tris: R.renderer.info.render.triangles } : null; }
