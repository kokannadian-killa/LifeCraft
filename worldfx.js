// LifeCraft world FX (three.js, imported by realm3d.js): 3D chests with lid-open reveals, half-buried loot caches,
// horde camps with GLB creatures, ravens that fly / land / feed / scout, and the 3D battle stage.
// RENDER ONLY: nothing here grants XP, gold or loot. Every interaction fires a window CustomEvent
// (lifecraft:chestopened, lifecraft:cacheopened, lifecraft:ravenfed, lifecraft:ravenscouted, lifecraft:stage,
// lifecraft:toofar, lifecraft:hordetapped); reward/spawn logic listens to those (see MAP-NOTES.md).
import * as BD from "./backdrop3d.js";
import * as THREE from "./vendor/three.module.min.js";
import { art, loadGLB, cloneModel } from "./art3d.js";
import * as JU from "./juice3d.js";
import { mergeGeometries } from "./vendor/BufferGeometryUtils.js";
import { manifest as spriteManifest, hordeCreature, makeBillboard, setDemo, sprites, peek, hordeNames, freeTree, packText, packTexture } from "./sprites25d.js";

export const CFG = {
  chestRange: 50, cacheRange: 50, cacheRevealedRange: 50, ravenFeedRange: 30, ravenScoutRange: 60, scoutRadius: 250,
  cacheSpotRange: 25,  // an unrevealed loot cache stays subtle; inside this range a rune pulse shows
  hordeNear: 110, hordeAnimated: 3, maxCreatures: 8, chestDraw: 155, ravenDraw: 230, // 107: packs of up to 8; 105: slightly wider 3D chest draw (loot range stays 50 m)
  rarity: { common: 0x9c9890, uncommon: 0x9c9890, rare: 0x2f6bff, epic: 0x9b4dff, legendary: 0xffb020 }, // r8 (Ko): grey, blue, purple, gold
  // 106: loot beams goldish and slightly taller than houses (walls ~5–9 m + roof); hordes purple/red ~22 m
  beamH: { common: 18, uncommon: 18, rare: 20, epic: 23, legendary: 26 }, beamW: { common: 1.15, uncommon: 1.15, rare: 1.35, epic: 1.55, legendary: 1.85 },
  cacheBeamH: 18, hordeBeamH: 22, lootGold: 0xf5c84c, lootGoldHi: 0xffda6a, cacheGold: 0xf2c44a, hordeBeam: 0xc93b7e,
  glintSpeed: { common: 0.28, uncommon: 0.28, rare: 0.4, epic: 0.52, legendary: 0.7 }
};
const FACE = Math.PI / 2; // Y-up glTF models face +Z, which is -y in our Z-up scene
const HORDE_ART = { ash: "ash_walkers", bone: "bone_file", iron: "iron_shades", moss: "moss_court", drowned: "drowned_tide", choir: "fallen_choir", fly: "fly_court", velvet: "velvet_masque" };
const CHEST_ART = { common: "chest_common", uncommon: "chest_common", rare: "chest_rare", epic: "chest_epic", legendary: "chest_epic" };
// One-shot FX sprites from ArtBot's fx/ atlases (additive except blood_splat); falls back to the Points burst.
const fxLive = [];
function fxSprite(name, x, y, z, h) {
  const def = peek("fx", name); if (!def || !F.R) return false;
  const b = makeBillboard(def, { height: h || 1.2, clip: name }); b.play(name, true); b.node.position.set(x, y, z || 0); F.R.world.add(b.node); fxLive.push(b); return true;
}
function tickFx(dt) { for (let i = fxLive.length - 1; i >= 0; i--) { const b = fxLive[i]; b.update(dt, camW()); if (b.done) { b.release(); fxLive.splice(i, 1); } } }
const F = { chests: new Map(), caches: new Map(), hordes: new Map(), ravens: new Map(), owned: new Set(), revealed: new Set(), opening: new Map(), stage: null, taps: null, R: null, s: null, t: 0, models: {}, menu: null };
window.__lcFx = F;
const emit = (type, detail) => { const e = new CustomEvent("lifecraft:" + type, { detail, cancelable: true }); window.dispatchEvent(e); return e; };
const sfx = (n) => { try { const S = window.LifeCraftSound; if (S && S.events && S.events.includes(n)) S.play(n); } catch {} }; // only names sound.js knows (footstep/creak join when added)
const say = (msg) => { try { if (typeof window.toast === "function") window.toast(msg); } catch {} };
const ease = (k) => k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;

// ---------- shared assets ----------
let SH = null;
function shared() {
  if (SH) return SH;
  const glowTex = (() => { const c = document.createElement("canvas"); c.width = c.height = 128; const g = c.getContext("2d"); const gr = g.createRadialGradient(64, 64, 2, 64, 64, 62); gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(0.25, "rgba(255,255,255,0.55)"); gr.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
  const pillarTex = (() => { const c = document.createElement("canvas"); c.width = 32; c.height = 256; const g = c.getContext("2d"); const gr = g.createLinearGradient(0, 256, 0, 0); gr.addColorStop(0, "rgba(255,255,255,0.9)"); gr.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = gr; g.fillRect(0, 0, 32, 256); const h = g.createLinearGradient(0, 0, 32, 0); h.addColorStop(0, "rgba(0,0,0,1)"); h.addColorStop(0.5, "rgba(0,0,0,0)"); h.addColorStop(1, "rgba(0,0,0,1)"); g.globalCompositeOperation = "destination-out"; g.fillStyle = h; g.fillRect(0, 0, 32, 256); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
  const add = (color, op) => new THREE.MeshBasicMaterial({ map: glowTex, color, transparent: true, opacity: op == null ? 0.8 : op, depthWrite: false, blending: THREE.AdditiveBlending, fog: true });
  SH = {
    glowTex, pillarTex, disc: new THREE.PlaneGeometry(1, 1), add,
    // r8: crossed quads (still one draw per beam) so the loot beam never goes edge-on as the camera orbits
    pillarGeo: mergeGeometries([new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0).rotateX(Math.PI / 2), new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0).rotateX(Math.PI / 2).rotateZ(Math.PI / 2)]),
    glow: {}, pillar: {},
    spark: new THREE.PointsMaterial({ size: 0.22, map: glowTex, color: 0xff6a20, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: true }),
    // procedural fallback chest: dark iron-banded box + domed lid (hinge on the back edge)
    box: new THREE.BoxGeometry(1, 0.6, 0.5).translate(0, 0, 0.25), lid: new THREE.CylinderGeometry(0.3, 0.3, 1, 10, 1, false, 0, Math.PI).rotateZ(Math.PI / 2).translate(0, -0.3, 0).rotateX(0).translate(0, 0.3, 0.5),
    wood: new THREE.MeshLambertMaterial({ color: 0x3a2618 }), iron: new THREE.MeshLambertMaterial({ color: 0x24201c, emissive: 0x100404 }),
    // raven (low poly, shared): glossy black with a faint blue sheen and ember eyes
    ravenMat: new THREE.MeshLambertMaterial({ color: 0x0b0b10, emissive: 0x05060c, side: THREE.DoubleSide }),
    eyeMat: new THREE.MeshBasicMaterial({ color: 0xff2a10, fog: true }),
    body: new THREE.SphereGeometry(0.16, 8, 6).scale(1, 2.0, 1).translate(0, 0, 0.22),
    head: new THREE.SphereGeometry(0.1, 8, 6).translate(0, 0.34, 0.33),
    beak: new THREE.ConeGeometry(0.035, 0.16, 5).rotateX(-Math.PI / 2).translate(0, 0.47, 0.32),
    eye: new THREE.SphereGeometry(0.018, 5, 4),
    tail: (() => { const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute([-0.09, -0.3, 0.22, 0.09, -0.3, 0.22, 0, -0.56, 0.2], 3)); g.computeVertexNormals(); return g; })(),
    wing: (() => { const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute([0, 0.18, 0, 0, -0.16, 0, 0.62, -0.1, 0, 0, 0.18, 0, 0.62, -0.1, 0, 0.42, 0.12, 0], 3)); g.computeVertexNormals(); return g; })(),
    legs: new THREE.CylinderGeometry(0.008, 0.008, 0.12, 3).rotateX(Math.PI / 2).translate(0, 0, 0.06)
  };
  return SH;
}
function glowMat(c) { const S = shared(); return S.glow[c] || (S.glow[c] = S.add(c, 0.75)); }
// Loot beam (r8): additive gradient pillar + a bright glint band that climbs it (speed per rarity), unfogged so a
// beam reads through the night fog from far off. One shared time uniform; one material per rarity colour.
const GLINT = { value: 0 };
// r8b: ArtBot v63 fx/loot_beam. beam.webp (greyscale additive, pivot bottom-centre) replaces the canvas gradient, its
// glint_band.webp is the band that climbs it, frames.json "tints" set the rarity colours and glint_strip.webp (8-frame
// twinkle) becomes the spark sprite. Until they decode (or if they 404) the procedural pillar/glint/sparks stay.
const BEAM = { tried: false, tex: null, strip: null };
const UART = { uArt: { value: 0 }, uGB: { value: null } };
function beamArt() {
  if (BEAM.tried) return; BEAM.tried = true;
  // v73: frames.json + the 3 textures come from one call-site pack ("loot_beam", tools/packs/build_packs.py), else the files
  const dir = "assets/sprites/fx/loot_beam/";
  const ld = (f) => new Promise((ok) => packTexture(dir + f, "loot_beam", (t) => { t.colorSpace = THREE.SRGBColorSpace; ok(t); }, () => ok(null)));
  packText(dir + "frames.json", "loot_beam").then((tx) => (tx ? JSON.parse(tx) : null)).then((fj) => {
    if (!fj) return null;
    return Promise.all([ld((fj.maps && fj.maps.albedo) || "beam.webp"), ld((typeof fj.glint_band === "string" && fj.glint_band) || "glint_band.webp"), ld((typeof fj.glint_strip === "string" && fj.glint_strip) || "glint_strip.webp")]).then(([b, g, st]) => {
      if (fj.tints) for (const k in fj.tints) { const v = parseInt(String(fj.tints[k]).replace("#", ""), 16); if (CFG.rarity[k] != null && v === v) CFG.rarity[k] = v; }
      if (st) { st.repeat.set(1 / 8, 1); BEAM.strip = st; } // sparks cycle its 8 twinkle frames at 16 fps (glint_strip.json)
      if (!b || !g) return; BEAM.tex = b; UART.uGB.value = g; UART.uArt.value = 1;
      for (const k in shared().pillar) { const m = shared().pillar[k]; m.map = b; m.needsUpdate = true; }
    });
  }).catch(() => {});
}
function pillarMat(c, sp = 0.3) {
  const S = shared(), key = c + ":" + sp; beamArt();
  if (!S.pillar[key]) {
    const m = S.add(c, 0.55); m.map = BEAM.tex || S.pillarTex; m.side = THREE.DoubleSide; m.fog = false; const U = { uGT: GLINT, uGS: { value: sp }, uArt: UART.uArt, uGB: UART.uGB };
    m.onBeforeCompile = (sh) => { Object.assign(sh.uniforms, U);
      sh.fragmentShader = "uniform float uGT, uGS, uArt;\nuniform sampler2D uGB;\n" + sh.fragmentShader.replace("#include <map_fragment>", `#include <map_fragment>
  #ifdef USE_MAP
  { float gy = fract(uGT * uGS); float gl;
    if (uArt > 0.5) { float by = (vMapUv.y - gy) / 0.24 + 0.5; gl = (by > 0.0 && by < 1.0) ? texture2D(uGB, vec2(vMapUv.x, by)).r * min(1.0, sampledDiffuseColor.r * 2.5) : 0.0; gl *= 1.0 - gy * 0.6; }
    else gl = smoothstep(0.075, 0.0, abs(vMapUv.y - gy)) * (1.0 - gy * 0.6);
    float a = sampledDiffuseColor.a; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1.0), gl * 0.7); diffuseColor.a = min(1.0, diffuseColor.a + gl * a * 0.9); }
  #endif`); };
    m.customProgramCacheKey = () => "lootGlint"; S.pillar[key] = m;
  }
  return S.pillar[key];
}

const CW = { x: 0, y: 0 };
const STAGE_CAM_W = new THREE.Vector3();
function camW() { const c = F.R && F.R.camW; if (c) { CW.x = c[0]; CW.y = c[1]; } return CW; }
function toWorld(lat, lng) { return F.s.toM(lat, lng); }
function distMe(o) { const me = F.R.me; return Math.hypot(o.x - me[0], o.y - me[1]); }
function manifest() { return art.manifest || {}; }

// ---------- chests and loot caches ----------
function chestModel() {
  if (F.models.chest !== undefined) return F.models.chest;
  F.models.chest = null;
  const e = (manifest().models || {}).cache_chest;
  if (art.ready && e) loadGLB(e.file, e.size_m && e.size_m.y_up).then((m) => { F.models.chest = m; for (const c of [...F.chests.values(), ...F.caches.values()]) patchChestView(c, c.kind === "cache"); });
  else if (!art.loading) delete F.models.chest; // try again once the manifest is in
  return null;
}
// Fade-swap chest art in place when GLB / sprite atlases finish (avoid destroy+rebuild of every chest).
// Scale the body only — glow/pillar/wood/iron materials are shared across chests.
function patchChestView(o, cache) {
  if (!F.R || !o || !o.v || o._patching) return;
  o._patching = true; o.rebuild = false;
  const old = o.v, next = buildChest(o, !!cache);
  next.root.position.copy(old.root.position);
  F.R.world.add(next.root); o.v = next;
  const opening = F.opening.get(o.id); if (opening && opening.v === old) { opening.v = next; opening.sp = 0; }
  const oldS = old.body && old.body.userData.s0 != null ? old.body.userData.s0 : (old.body ? old.body.scale.x : 1);
  const nextS = next.body && next.body.userData.s0 != null ? next.body.userData.s0 : (next.body ? next.body.scale.x : 1);
  if (next.body) next.body.scale.setScalar(0.01);
  if (next.glow) next.glow.visible = false; if (next.pillar) next.pillar.visible = false;
  const t0 = performance.now();
  const step = () => {
    const k = Math.min(1, (performance.now() - t0) / 280);
    if (next.body) next.body.scale.setScalar(Math.max(0.01, nextS * k));
    if (old.body) old.body.scale.setScalar(Math.max(0.01, oldS * (1 - k)));
    if (k < 1) { requestAnimationFrame(step); return; }
    if (old.root.parent) F.R.world.remove(old.root);
    if (old.sp) old.sp.release(); freeTree(old.root, shared());
    if (next.body) next.body.scale.setScalar(nextS);
    if (next.glow) next.glow.visible = true;
    o._patching = false;
  };
  requestAnimationFrame(step);
}
function buildChest(o, cache) {
  const S = shared(), g = new THREE.Group(); let lid = null, lidPivot = new THREE.Group(), sp = null;
  const m = F.models.chest, sdef = peek("chests", cache ? "loot_cache" : CHEST_ART[o.rarity] || "chest_common", () => { patchChestView(o, cache); });
  if (sdef) { // ArtBot 2.5D chest / loot cache (closed -> opening -> open + loot_burst; cache hidden -> found -> found_loop -> sealing)
    // 105: larger 3D chests/caches so they read in third person (visual only).
    const want = cache ? 1.35 : (o.rarity === "epic" || o.rarity === "legendary" ? 1.7 : 1.55);
    sp = makeBillboard(sdef, { i: o.seed * 10, heightScale: want / (sdef.height || 0.6), faceMirror: true, puppet: { bob: 0 } }); sp.face = o.seed * 6.28;
    sp.play(cache ? "hidden" : "closed"); g.add(sp.node);
  } else if (m) {
    const c = cloneModel(m), inner = c.children[0];
    // cache_chest.glb parts: 0 body, 1 domed lid, 2 iron band. Re-parent the lid onto a hinge at the back edge.
    const kids = inner ? [...inner.children] : [];
    lid = kids.find((k, i) => i === 1) || null;
    g.add(c);
    if (lid) { const yUp = c.userData.yUp; lidPivot.position.set(0, yUp ? 0 : 0.3, yUp ? 0.3 : 0.5); if (yUp) { lidPivot.position.set(0, 0.5, -0.3); } inner.add(lidPivot); lidPivot.attach(lid); }
  } else {
    g.add(new THREE.Mesh(S.box, S.wood)); lid = new THREE.Mesh(S.lid, S.iron); lidPivot.position.set(0, 0.3, 0.5); lid.position.set(0, -0.3, -0.5); lidPivot.add(lid); g.add(lidPivot);
  }
  if (!sp) g.scale.setScalar(cache ? 0.88 : 1.45); // 105: GLB / procedural fallback also larger in third person
  if (cache && !sp) {
    // loot caches: still half sunk in the earth and tilted, only a faint pulse when close
    g.position.z = -0.16; g.rotation.x = 0.18; g.rotation.y = (o.seed - 0.5) * 0.5;
    g.traverse((n) => { if (n.isMesh) { n.material = darkMat(n.material); } });
  }
  const col = cache ? 0x7a0c18 : (CFG.rarity[o.rarity] || CFG.rarity.common);
  const beamCol = cache ? CFG.cacheGold : ((o.rarity === "epic" || o.rarity === "legendary") ? CFG.lootGoldHi : CFG.lootGold); // 105/106: goldish rim + beam
  const glow = new THREE.Mesh(S.disc, glowMat(beamCol)); glow.scale.setScalar(cache ? 2.2 : 3.4); glow.position.z = 0.04; glow.renderOrder = 2;
  const pillar = new THREE.Mesh(S.pillarGeo, pillarMat(beamCol, cache ? 0.3 : CFG.glintSpeed[o.rarity] || 0.3)); pillar.scale.set(cache ? 0.95 : CFG.beamW[o.rarity] || 1.15, cache ? 0.95 : CFG.beamW[o.rarity] || 1.15, cache ? CFG.cacheBeamH : CFG.beamH[o.rarity] || 18); pillar.visible = !cache; pillar.renderOrder = 2;
  g.userData.s0 = g.scale.x;
  const root = new THREE.Group(); root.add(g, glow, pillar);
  root.rotation.z = o.seed * Math.PI * 2;
  if (sp) root.rotation.z = 0;
  return { root, body: g, lidPivot, glow, pillar, col, sp };
}
const darkCache = new Map();
function darkMat(m) { let d = darkCache.get(m); if (!d) { d = m.clone(); d.color = (d.color || new THREE.Color(1, 1, 1)).clone().multiplyScalar(0.45); darkCache.set(m, d); } return d; }
function syncBoxes(list, map, cache) {
  const seen = new Set(), R = F.R;
  chestModel();
  for (const p of list || []) {
    if (!p || !isFinite(p.lat)) continue;
    const id = String(p.id), [x, y] = toWorld(p.lat, p.lng), me = R.me;
    if (Math.hypot(x - me[0], y - me[1]) > CFG.chestDraw && !F.opening.has(id)) continue;
    seen.add(id);
    let o = map.get(id);
    if (!o) {
      o = { id, kind: cache ? "cache" : "chest", rarity: String(p.rarity || "common").toLowerCase(), seed: hashId(id), lat: p.lat, lng: p.lng, key: (p.key || (cache ? "loot-cache:" : "field-cache:") + id) };
      o.v = buildChest(o, cache); R.world.add(o.v.root); map.set(id, o);
    } else if (o.rebuild) {
      patchChestView(o, cache);
    }
    o.x = x; o.y = y; o.lat = p.lat; o.lng = p.lng; o.v.root.position.set(x, y, 0);
    F.owned.add(o.key);
    animateBox(o, cache);
  }
  // Keep a claimed chest in the scene until its opening / burst finishes.
  for (const [id, o] of map) {
    if (seen.has(id)) continue;
    if (F.opening.has(id)) { animateBox(o, cache); continue; }
    R.world.remove(o.v.root); if (o.v.sp) o.v.sp.release(); freeTree(o.v.root, shared()); map.delete(id);
  }
}
function hashId(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0) / 4294967296; }
function animateBox(o, cache) {
  const t = F.t, v = o.v, d = distMe(o), op = F.opening.get(o.id);
  if (op && op.last !== F.t) { op.last = F.t; op.el = (op.el || 0) + Math.min(F.dt || 0.016, 0.1) * 1000; } // r8: opening clock advances <=100 ms per frame, so a hitch frame cannot skip the whole lid / burst beat
  if (cache) {
    const rev = F.revealed.has(o.id);
    v.pillar.visible = rev; v.glow.visible = rev || d < CFG.cacheSpotRange;
    v.glow.material.opacity = rev ? 0.92 : d < CFG.cacheSpotRange ? 0.38 + 0.32 * Math.max(0, Math.sin(t * 3.4 + o.seed * 9)) ** 2 : 0; // rune pulse when close
    if (rev) v.pillar.scale.z = CFG.cacheBeamH + Math.sin(t * 3) * 0.8;
  } else {
    v.glow.material.opacity = 0.78 + 0.18 * Math.sin(t * 3 + o.seed * 7);
    v.body.position.z = 0.04 * Math.sin(t * 1.6 + o.seed * 5) + 0.04;
    if (!op) { // r8 beam pulse (heartbeat for epic / legendary) + a flare when the radar ping ring sweeps past
      const H = CFG.beamH[o.rarity] || 18, W = CFG.beamW[o.rarity] || 1.15, hb = o.rarity === "legendary" || o.rarity === "epic" ? Math.pow(Math.max(0, Math.sin(t * 2.4 + o.seed * 6)), 12) : 0;
      const pg = F.ping, fl = pg ? Math.max(0, 1 - Math.abs((performance.now() - pg.t0) / 1000 * pg.v - Math.hypot(o.x - pg.x, o.y - pg.y)) / 6) : 0;
      v.pillar.scale.set(W * (1 + 0.07 * Math.sin(t * 3.1 + o.seed * 4) + 0.35 * hb + 0.6 * fl), W * (1 + 0.07 * Math.sin(t * 3.1 + o.seed * 4) + 0.35 * hb + 0.6 * fl), H * (1 + 0.05 * Math.sin(t * 2.2 + o.seed * 6) + 0.25 * fl));
      v.glow.scale.setScalar(3.4 * (1 + 0.25 * hb + 0.5 * fl));
    }
  }
  if (v.sp) { // sprite chest: clip state machine; glow/pillar as before
    const sp = v.sp, want = op ? null : cache ? (F.revealed.has(o.id) ? (sp.curAnim === "found" && !sp.done ? "found" : sp.curAnim === "hidden" ? "found" : "found_loop") : "hidden") : "closed";
    if (want && sp.curAnim !== want) sp.play(want, want === "found");
    if (op && op.v !== v) { if (op.v) op.sp = 0; op.v = v; } // chest view rebuilt mid-open (streaming rebuild): replay the opening clip on the new sprite
    if (op && !op.sp) { const k0 = op.el / op.ms; sp.node.position.x = Math.sin(k0 * 90) * 0.04 * (k0 < 0.3 ? 1 : 0); const sq = Math.min(1, k0 / 0.3), b0 = v.body.userData.s0; v.body.scale.set(b0 * (1 + 0.1 * sq), b0 * (1 + 0.1 * sq), b0 * (1 - 0.14 * sq)); if (k0 >= 0.3) { op.sp = 1; sp.node.position.x = 0; sp.play(cache ? "sealing" : "opening", true); flash(o.x, o.y, op.col); } } // anticipation shake, then the lid
    if (op && op.sp === 1 && !cache && sp.done) { op.sp = 2; sp.play("loot_burst", true); }
    if (op && op.sp === 2 && sp.done) { op.sp = 3; sp.play("open"); }
    sp.update(F.dt, camW());
  }
  if (op) {
    const k = Math.min(1, op.el / op.ms);
    if (!v.sp) v.lidPivot.rotation.x = -ease(Math.min(1, k * 1.4)) * 1.9;  // lid swings back on the hinge
    if (cache) { v.body.position.z = -0.16 + 0.22 * ease(Math.min(1, k * 2)); v.body.rotation.x = 0.18 * (1 - k); }
    v.body.rotation.z = Math.sin(k * 40) * 0.05 * (1 - k);         // rattle
    v.pillar.visible = true; v.pillar.scale.z = (cache ? CFG.cacheBeamH : (CFG.beamH[o.rarity] || 18)) * (0.35 + 0.85 * ease(k)); v.glow.scale.setScalar((cache ? 2.2 : 3.4) * (1 + 1.5 * k));
    if (!op.burst && k > 0.35) { op.burst = burst(o.x, o.y, 0.7, op.col, 70); fxSprite("loot_sparkle", o.x, o.y, 0.2, 1.6); sparks(o.x, o.y, o.rarity === "legendary" ? 0xffe08a : 0xffc070, cache ? 24 : 40); try { JU.chestBurst(o, op.col); } catch (e) {} }
    if (op.burst) { const kb = Math.min(1, (k - 0.35) / 0.3), c1 = kb - 1, eb = 1 + 2.7 * c1 * c1 * c1 + 1.7 * c1 * c1, w = Math.sin(kb * Math.PI), b0 = v.body.userData.s0; v.body.scale.set(b0 * (1.1 - 0.1 * eb - 0.08 * w), b0 * (1.1 - 0.1 * eb - 0.08 * w), b0 * (0.86 + 0.14 * eb + 0.18 * w)); } // squash -> stretch pop
    if (k >= 1 && !op.done) { op.done = true; op.finish(); }
  }
}
// One shared point light for chest-opening bursts (moved to the chest, fades out).
let FL = null;
function flash(x, y, col) { if (!F.R) return; if (!FL) { FL = { l: new THREE.PointLight(0xffc070, 0, 14, 1.4), t0: 0 }; } if (!FL.l.parent) F.R.world.add(FL.l); FL.l.color.setHex(col || 0xffc070); FL.l.position.set(x, y, 1.2); FL.t0 = performance.now(); sfx("creak"); }
function tickFlash() { if (!FL || !FL.l.parent) return; const k = (performance.now() - FL.t0) / 900; FL.l.intensity = k < 1 ? 60 * Math.sin(Math.min(1, k * 3) * Math.PI / 2) * (1 - k) : 0; }
// Ember / gold burst particles (one Points object, short-lived).
const bursts = [];
function burst(x, y, z, col, n) {
  const S = shared(), pos = new Float32Array(n * 3), vel = [];
  for (let i = 0; i < n; i++) { pos[i * 3] = x; pos[i * 3 + 1] = y; pos[i * 3 + 2] = z; const a = Math.random() * 6.28, sp = 1 + Math.random() * 3; vel.push([Math.cos(a) * sp, Math.sin(a) * sp, 2 + Math.random() * 4]); }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  const m = S.spark.clone(); m.color = new THREE.Color(col || 0xff7a20);
  const p = new THREE.Points(g, m); F.R.world.add(p); const b = { p, vel, t0: performance.now(), life: 1400 }; bursts.push(b); return b;
}
// r8 sparks: fast, upward, bright embers on top of the gold burst (same Points path, shorter life)
function sparks(x, y, col, n) { const b = burst(x, y, 0.5, col, n); b.life = 900; b.vel.forEach((v) => { v[0] *= 0.6; v[1] *= 0.6; v[2] = 5 + Math.random() * 5; }); b.p.material.size = 0.14; if (BEAM.strip) { b.p.material.map = BEAM.strip; b.p.material.size = 0.3; } return b; }
function tickBursts(dt) {
  for (let i = bursts.length - 1; i >= 0; i--) {
    const b = bursts[i], k = (performance.now() - b.t0) / b.life, a = b.p.geometry.attributes.position;
    if (k >= 1) { F.R.world.remove(b.p); b.p.geometry.dispose(); b.p.material.dispose(); bursts.splice(i, 1); continue; }
    for (let j = 0; j < b.vel.length; j++) { const v = b.vel[j]; v[2] -= 6 * dt; a.array[j * 3] += v[0] * dt; a.array[j * 3 + 1] += v[1] * dt; a.array[j * 3 + 2] = Math.max(0.02, a.array[j * 3 + 2] + v[2] * dt); }
    a.needsUpdate = true; b.p.material.opacity = 1 - k;
  }
}
// ~3 m hysteresis on the reach check (enter at need, leave at need+3) so "Walk closer" does not flicker at the edge.
const REACH_SLACK = 3;
function withinReach(o, need) {
  const d = distMe(o);
  if (o._near) {
    if (d > need + REACH_SLACK) { o._near = false; return { ok: false, d, need }; }
    return { ok: true, d, need };
  }
  if (d <= need) { o._near = true; return { ok: true, d, need }; }
  return { ok: false, d, need };
}
function pickupBlocked() {
  if (F.stage) return true;
  if (F.opening.size) return true;
  try { if (typeof battle !== "undefined" && battle) return true; } catch {}
  const m = typeof document !== "undefined" && document.getElementById("modal");
  if (m && !m.hidden && m.childElementCount) return true;
  return false;
}
function autoPickupBoxes() {
  const now = performance.now();
  if (now - (F.autoPickAt || 0) < 500) return;
  if (pickupBlocked()) return;
  F.autoPickAt = now;
  const need = Math.max(CFG.chestRange, CFG.cacheRange, CFG.cacheRevealedRange);
  let best = null, bestD = need;
  const consider = (o) => {
    if (!o || F.opening.has(o.id)) return;
    const d = distMe(o);
    if (d <= need && d <= bestD) { best = o; bestD = d; }
  };
  for (const o of F.chests.values()) consider(o);
  for (const o of F.caches.values()) consider(o);
  if (best) openBox(best);
}
function openBox(o) {
  if (F.opening.has(o.id)) return;
  const need = o.kind === "cache" ? (F.revealed.has(o.id) ? CFG.cacheRevealedRange : CFG.cacheRange) : CFG.chestRange;
  const reach = withinReach(o, need), d = reach.d;
  if (!reach.ok) { emit("toofar", { id: o.id, kind: o.kind, meters: Math.round(d), need }); say(`Walk closer: ${Math.round(d - need)} m more to reach the ${o.kind === "cache" ? "cache" : "chest"}.`); return; }
  const col = o.kind === "cache" ? 0xb01020 : (CFG.rarity[o.rarity] || CFG.rarity.common);
  F.opening.set(o.id, { t0: performance.now(), ms: o.kind === "cache" ? 1300 : 1000, col, finish: () => {
    const detail = { id: o.id, kind: o.kind, rarity: o.rarity, lat: o.lat, lng: o.lng, meters: Math.round(d), revealed: F.revealed.has(o.id) };
    const e = emit(o.kind === "cache" ? "cacheopened" : "chestopened", detail);
    // Legacy bridge until reward listeners take over: an un-prevented chest event falls back to app.js openFieldCache.
    if (!e.defaultPrevented && typeof window.openFieldCache === "function") try { window.openFieldCache(o.id); } catch {}
    setTimeout(() => F.opening.delete(o.id), 2500);
  } });
  try { window.LifeCraftSound && window.LifeCraftSound.play && window.LifeCraftSound.play("loot"); } catch {}
}

// ---------- hordes: camp + creatures ----------
// Enemies are 2.5D billboard sprites (sprites25d.js). Fallbacks: the 4 horde GLBs, then procedural shades.
const artName = (kind) => HORDE_ART[kind] || hordeNames().find((n) => n.startsWith(kind)) || kind;
function hordeModels(kind) {
  const key = "horde:" + kind;
  if (F.models[key] !== undefined) return F.models[key];
  F.models[key] = null;
  if (!art.ready) { delete F.models[key]; return null; }
  const M = manifest();
  const done = (arr) => { F.models[key] = arr.filter(Boolean); for (const h of F.hordes.values()) if (h.kind === kind) h.rebuild = true; if (F.stage && F.stage.kind === kind) F.stage.rebuild = true; };
  { const e = (M.hordes || {})["horde_" + (HORDE_ART[kind] || kind)]; if (e) loadGLB(e.file, e.size_m && e.size_m.y_up).then((m) => done([m && { m, entry: { name: kind, clips: (m.anims || []).map((a) => a.name) } }])); else done([]); }
  const camp = (M.models || {}).horde_camp; if (camp && !F.models.camp) loadGLB(camp.file, camp.size_m && camp.size_m.y_up).then((m) => { F.models.camp = m; for (const h of F.hordes.values()) h.rebuild = true; });
  return null;
}
function makeCreature(pick, i) {
  const node = cloneModel(pick.m); if (!node) return null;
  const mixer = new THREE.AnimationMixer(node), clips = {};
  for (const a of pick.m.anims || []) clips[a.name] = a;
  const play = (name, once) => { const c = clips[name] || (name === "idle" ? (pick.m.anims || [])[0] : null); if (!c) return null; const act = mixer.clipAction(c); act.reset(); act.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat, once ? 1 : Infinity); act.clampWhenFinished = !!once; act.fadeIn(0.15).play(); if (cr.cur && cr.cur !== act) cr.cur.fadeOut(0.15); cr.cur = act; return act; };
  const cr = { node, mixer, clips, play, entry: pick.entry, i, injured: false };
  play("idle"); mixer.update(Math.random() * 2);
  return cr;
}
// 2.5D billboards per horde (grunt, caster, skirmisher, elite) from ArtBot's atlases; [] = none, use the 3D fallback.
const CREATURES = ["grunt", "caster", "skirmisher", "elite"];
function hordeSprites(kind) {
  const key = "sprites:" + kind; if (key in F.models && !(F.models[key] || []).some((d) => d.disposed)) return F.models[key]; // re-load after the offscreen sweep
  delete F.models[key];
  F.models[key] = undefined;
  spriteManifest().then(() => Promise.all(CREATURES.map((c) => hordeCreature(artName(kind), c)))).then((defs) => {
    F.models[key] = defs.filter(Boolean);
    for (const h of F.hordes.values()) if (h.kind === kind) h.rebuild = true; if (F.stage && F.stage.kind === kind) F.stage.rebuild = true;
  });
  return undefined;
}
function creaturesFor(kind, n) {
  const se = hordeSprites(kind);
  if (se === undefined) return null; // still resolving: the DOM standee stays meanwhile
  if (se.length) { const out = []; for (let i = 0; i < n; i++) out.push(makeBillboard(se[i % se.length], { i })); return out; }
  const ms = hordeModels(kind); if (!ms || !ms.length) return null;
  const out = []; for (let i = 0; i < n; i++) { const c = makeCreature(ms[i % ms.length], i); if (c) out.push(c); }
  return out;
}
// 107: staggered multi-row pack around the horde centre (3 per rank, odd ranks offset).
function packSlot(i, n) {
  const cols = 3, row = Math.floor(i / cols), col = i % cols, rowN = Math.min(cols, n - row * cols);
  return [(col - (rowN - 1) / 2) * 1.35 + (row % 2) * 0.5, -row * 1.2];
}
function syncHordes(list) {
  const seen = new Set(), R = F.R, me = R.me;
  const near = (list || []).map((h) => { const [x, y] = toWorld(h.lat, h.lng); return { h, x, y, d: Math.hypot(x - me[0], y - me[1]) }; }).filter((q) => q.d < CFG.hordeNear).sort((a, b) => a.d - b.d).slice(0, 6);
  for (const { h, x, y, d } of near) {
    const id = String(h.id); if (F.stage && F.stage.hordeId === id) continue;
    seen.add(id);
    let o = F.hordes.get(id);
    if (!o || o.rebuild) {
      if (o) { R.world.remove(o.root); o.crs.forEach((c) => c.release && c.release()); freeTree(o.root, shared()); }
      const crs = creaturesFor(h.kind || "ash", Math.min(CFG.maxCreatures, h.count || 6));
      if (!crs) { if (o) F.hordes.delete(id); continue; } // models still loading: the billboard standee stays
      const root = new THREE.Group(), S = shared();
      if (F.models.camp) { const c = cloneModel(F.models.camp); c.position.set(-3.2, 2.4, 0); c.rotation.z = hashId(id) * 6.28; root.add(c); }
      const aura = new THREE.Mesh(S.disc, glowMat(0x9a0a10)); aura.scale.setScalar(7); aura.position.z = 0.05; root.add(aura);
      // 106: cheap 3rd-person horde beam (shared pillarGeo + pillarMat, additive, unfogged); lives on root so freeTree cleans it
      const beam = new THREE.Mesh(S.pillarGeo, pillarMat(CFG.hordeBeam, 0.32)); beam.scale.set(1.2, 1.2, CFG.hordeBeamH); beam.renderOrder = 2; root.add(beam);
      crs.forEach((c, i) => { const p = packSlot(i, crs.length); c.node.position.set(p[0], p[1], 0); root.add(c.node); });
      o = { id, kind: h.kind, root, crs, aura, beam, key: "horde:" + id };
      R.world.add(root); F.hordes.set(id, o);
    }
    o.x = x; o.y = y; o.d = d; o.root.position.set(x, y, 0);
    o.root.rotation.z = Math.atan2(me[1] - y, me[0] - x) + FACE; // the rank faces the player
    o.aura.material.opacity = 0.35 + 0.15 * Math.sin(F.t * 2 + hashId(id) * 6);
    if (o.beam) o.beam.scale.z = CFG.hordeBeamH * (1 + 0.04 * Math.sin(F.t * 2.1 + hashId(id) * 5));
    F.owned.add(o.key);
  }
  for (const [id, o] of F.hordes) if (!seen.has(id)) { R.world.remove(o.root); o.crs.forEach((c) => c.release && c.release()); freeTree(o.root, shared()); F.hordes.delete(id); }
  // animate only the nearest few (phones)
  for (const o of F.hordes.values()) o.crs.forEach((c, i) => { if (!c.sprite) return; // turn toward the player, idle shuffle in place
    const s0 = hashId(o.id) * 9 + i * 2.3; c.face = Math.atan2(me[1] - o.y, me[0] - o.x) + Math.sin(F.t * 0.4 + s0) * 0.35;
    if (!c.home0) c.home0 = [c.node.position.x, c.node.position.y];
    const sh = Math.sin(F.t * 0.55 + s0), step = Math.abs(sh) > 0.92; c.node.position.set(c.home0[0] + sh * 0.35, c.home0[1] + Math.cos(F.t * 0.37 + s0) * 0.25, 0);
    const want = step && c.has("walk") ? "walk" : "idle"; if (c.curAnim !== want && (c.curAnim === "idle" || c.curAnim === "walk" || c.curAnim === "injured")) c.play(want); });
  [...F.hordes.values()].sort((a, b) => a.d - b.d).forEach((o, k) => o.crs.forEach((c) => { if (c.sprite) c.update(k < CFG.hordeAnimated ? F.dt : 0, camW()); else if (k < CFG.hordeAnimated) c.mixer.update(F.dt); }));
}

// ---------- ravens ----------
function makeRaven(o) {
  const def = peek("ravens", "raven", () => { for (const r of F.ravens.values()) if (!r.m.sp) r.remake = true; });
  if (def) { const sp = makeBillboard(def, { height: 0.55, i: Math.random() * 9, puppet: { bob: 0 } }); const g = new THREE.Group(); g.add(sp.node); sp.play("perch_idle"); return { g, sp, body: g, wl: null, wr: null }; }
  void o; const S = shared(), g = new THREE.Group(), body = new THREE.Group();
  const add = (geo, mat) => { const m = new THREE.Mesh(geo, mat); body.add(m); return m; };
  add(S.body, S.ravenMat); add(S.head, S.ravenMat); add(S.beak, S.ravenMat); add(S.tail, S.ravenMat); add(S.legs, S.ravenMat);
  for (const sx of [-1, 1]) { const e = new THREE.Mesh(S.eye, S.eyeMat); e.position.set(sx * 0.06, 0.4, 0.37); body.add(e); }
  const wl = new THREE.Group(), wr = new THREE.Group();
  const ml = new THREE.Mesh(S.wing, S.ravenMat); ml.scale.x = -1; wl.add(ml); wr.add(new THREE.Mesh(S.wing, S.ravenMat));
  wl.position.set(-0.08, 0.05, 0.3); wr.position.set(0.08, 0.05, 0.3); body.add(wl, wr);
  g.add(body); g.scale.setScalar(1.25);
  return { g, body, wl, wr };
}
function syncRavens(list) {
  const seen = new Set(), R = F.R, me = R.me;
  for (const p of list || []) {
    const id = String(p.id), [px, py] = toWorld(p.lat, p.lng);
    if (Math.hypot(px - me[0], py - me[1]) > CFG.ravenDraw) continue;
    seen.add(id);
    let o = F.ravens.get(id);
    if (o && o.remake) { R.world.remove(o.m.g); o.m = makeRaven(); R.world.add(o.m.g); o.remake = false; }
    if (!o) { const m = makeRaven(); o = { id, key: "raven:" + id, m, px, py, x: px, y: py, z: 0, h: hashId(id) * 6.28, mode: "perch", until: F.t + 4 + hashId(id) * 10, seed: hashId(id), lat: p.lat, lng: p.lng }; R.world.add(m.g); F.ravens.set(id, o); }
    o.px = px; o.py = py; o.lat = p.lat; o.lng = p.lng;
    stepRaven(o);
  }
  for (const [id, o] of F.ravens) if (!seen.has(id) && o.mode !== "scout") { R.world.remove(o.m.g); if (o.m.sp) o.m.sp.release(); F.ravens.delete(id); }
}
function flyTo(o, x, y, z, then) { o.mode = "fly"; o.from = [o.x, o.y, o.z]; o.to = [x, y, z]; o.t0 = F.t; o.dur = Math.max(1.2, Math.hypot(x - o.x, y - o.y) / 9); o.then = then; }
function stepRaven(o) {
  const m = o.m, t = F.t;
  let flap = 0;
  if (o.mode === "perch") {
    m.body.rotation.x = Math.max(0, Math.sin(t * 1.3 + o.seed * 9)) * 0.25; // head bob / peck
    if (o.feed) m.body.rotation.x = Math.abs(Math.sin(t * 9)) * 0.7;
    if (t > o.until && !o.feed) { o.mode = "circle"; o.t0 = t; o.until = t + 6 + o.seed * 6; }
  } else if (o.mode === "circle") {
    const a = (t - o.t0) * 0.7 + o.seed * 6, r = 9 + o.seed * 6;
    const x = o.px + Math.cos(a) * r, y = o.py + Math.sin(a) * r, z = 7 + Math.sin(t * 0.8) * 1.5;
    o.h = Math.atan2(y - o.y, x - o.x) - Math.PI / 2; o.x = x; o.y = y; o.z += (z - o.z) * 0.08; flap = 1;
    if (t > o.until) flyTo(o, o.px, o.py, 0, () => { o.mode = "perch"; o.until = F.t + 8 + o.seed * 12; });
  } else if (o.mode === "fly" || o.mode === "scout") {
    if (o.to) {
      const k = Math.min(1, (t - o.t0) / o.dur), e = ease(k);
      const x = o.from[0] + (o.to[0] - o.from[0]) * e, y = o.from[1] + (o.to[1] - o.from[1]) * e;
      const z = o.from[2] + (o.to[2] - o.from[2]) * e + Math.sin(k * Math.PI) * 6;
      if (Math.hypot(x - o.x, y - o.y) > 0.01) o.h = Math.atan2(y - o.y, x - o.x) - Math.PI / 2;
      o.x = x; o.y = y; o.z = z; flap = k > 0.92 && o.to[2] < 0.5 ? 0.3 : 1;
      if (k >= 1) { o.to = null; const fn = o.then; o.then = null; if (fn) fn(); }
    } else if (o.hover) { const a = (t - o.hover.t0) * 1.6; o.x = o.hover.x + Math.cos(a) * 3; o.y = o.hover.y + Math.sin(a) * 3; o.z = 6; o.h = a + Math.PI; flap = 1; }
  }
  m.g.position.set(o.x, o.y, o.z);
  if (m.sp) { // sprite raven: perch_idle / peck (feeding) / take_off / fly / glide / land; facing = travel direction
    const sp = m.sp, z = o.z, want = o.mode === "perch" ? (o.feed ? "peck" : z > 0.3 ? "land" : "perch_idle") : flap === 0.3 ? "land" : o.mode === "circle" ? (Math.sin(t * 0.5 + o.seed * 7) > 0.3 ? "glide" : "fly") : (z < 1.2 && o.to && o.to[2] > 0.5 ? "take_off" : "fly");
    if (sp.curAnim !== want) sp.play(want);
    // perched: small bob + an occasional preen (tilt) so it reads alive; the contact shadow stays on the ground
    if (o.mode === "perch" && !o.feed) { sp.tilt.rotation.x = Math.max(0, Math.sin(t * 0.7 + o.seed * 11) - 0.85) * 2.2; sp.node.position.z = Math.abs(Math.sin(t * 2.1 + o.seed * 5)) * 0.03; } else { sp.tilt.rotation.x = 0; sp.node.position.z = 0; }
    if (sp.shadow) { sp.shadow.position.z = 0.025 - o.z; sp.shadow.visible = o.z < 9; sp.shadow.material.opacity = 1; }
    if (want === "take_off" && o.lastAnim !== "take_off") sfx("raven-flying"); o.lastAnim = want;
    sp.face = o.h + Math.PI / 2; sp.update(F.dt, camW()); return;
  }
  m.g.rotation.z = o.h;
  const w = flap ? Math.sin(t * 16 + o.seed * 9) * 0.9 * flap : 0.1;
  m.wl.rotation.y = -w - (flap ? 0 : 1.2); m.wr.rotation.y = w + (flap ? 0 : 1.2); // folded when perched
  m.body.rotation.y = flap ? Math.sin(t * 2) * 0.15 : 0;
}
function crumbQuest() {
  try { return window.LifeCraftMap && LifeCraftMap.crumbQuestId ? LifeCraftMap.crumbQuestId() : null; } catch { return null; }
}
export function feedRaven(id) {
  const o = F.ravens.get(String(id)); if (!o) return false;
  const d = distMe(o); if (d > CFG.ravenFeedRange) { emit("toofar", { id: o.id, kind: "raven", meters: Math.round(d), need: CFG.ravenFeedRange }); say(`The raven is ${Math.round(d)} m away. Come within ${CFG.ravenFeedRange} m to offer a crumb.`); return false; }
  const me = F.R.me, a = Math.atan2(o.py - me[1], o.px - me[0]);
  flyTo(o, me[0] + Math.cos(a) * 2.2, me[1] + Math.sin(a) * 2.2, 0, () => {
    o.mode = "perch"; o.feed = true; o.h = a + Math.PI / 2; burst(o.x, o.y, 0.2, 0x6a5040, 18);
    setTimeout(() => { o.feed = false; emit("ravenfed", { id: o.id, lat: o.lat, lng: o.lng, questId: crumbQuest() }); flyTo(o, o.px, o.py, 0, () => { o.mode = "perch"; o.until = F.t + 10; }); }, 1600);
  });
  return true;
}
export function scoutRaven(id) {
  const o = F.ravens.get(String(id)); if (!o) return false;
  const d = distMe(o); if (d > CFG.ravenScoutRange) { emit("toofar", { id: o.id, kind: "raven", meters: Math.round(d), need: CFG.ravenScoutRange }); say(`The raven is too far to hear you (${Math.round(d)} m).`); return false; }
  const me = F.R.me, all = (F.lastProps && F.lastProps.caches) || [];
  const targets = all.map((c) => { const [x, y] = toWorld(c.lat, c.lng); return { id: String(c.id), x, y, d: Math.hypot(x - me[0], y - me[1]) }; }).filter((c) => c.d <= CFG.scoutRadius && !F.revealed.has(c.id)).sort((a, b) => a.d - b.d).slice(0, 3);
  o.mode = "scout"; const found = [];
  const next = () => {
    const c = targets.shift();
    if (!c) { o.hover = null; emit("ravenscouted", { id: o.id, revealed: found.slice() }); if (!found.length) say("The raven circles and returns. No cache lies near."); else say(`The raven marks ${found.length} hidden cache${found.length > 1 ? "s" : ""} with a blood-red light.`); flyTo(o, o.px, o.py, 0, () => { o.mode = "perch"; o.until = F.t + 12; }); return; }
    flyTo(o, c.x, c.y, 6, () => { o.mode = "scout"; o.hover = { x: c.x, y: c.y, t0: F.t }; F.revealed.add(c.id); found.push(c.id); setTimeout(() => { o.hover = null; next(); }, 2200); });
  };
  next();
  return true;
}
export function revealCaches(ids) { (ids || []).forEach((i) => F.revealed.add(String(i))); }

// ---------- battle stage ----------
// stageBattle({horde:{id,kind,lat,lng,count,level}, player:{lat,lng}, heroSrc}) -> hooks. The GL view switches to a
// side-on stage camera; the DOM map chrome is hidden by #world.staging (app.js).
export function stageBattle(opts) {
  endStage(true);
  const h = (opts && opts.horde) || {}, R = F.R; if (!R) return null;
  const me = R.me, [hx0, hy0] = h.lat != null ? toWorld(h.lat, h.lng) : [me[0], me[1] - 6];
  let dx = hx0 - me[0], dy = hy0 - me[1], L = Math.hypot(dx, dy) || 1; dx /= L; dy /= L;
  // Stage layout that keeps houses out of the shot: try the horde's bearing first, then 15 more bearings, and for
  // each a camera on either side at 9.5 / 7 / 5 m; pick the first where the horde line and the camera sightline are clear.
  const lay = stageLayout(me, Math.atan2(dy, dx));
  dx = Math.cos(lay.a); dy = Math.sin(lay.a);
  const st = { hordeId: String(h.id || ""), kind: h.kind || "ash", count: Math.min(CFG.maxCreatures, h.count || 6), level: h.level, p: [me[0], me[1]], dir: [dx, dy], hx: me[0] + dx * 6.5, hy: me[1] + dy * 6.5, camDist: lay.dist, camSide: lay.sgn, root: new THREE.Group(), t0: F.t, shake: 0, fx: [], hero: null, fallen: 0, victory: 0, red: 0, heroSrc: opts && opts.heroSrc };
  R.world.add(st.root);
  st.bd = new THREE.Group(); R.world.add(st.bd); st.backdropOff = BD.attach(st.bd, /* own group: the stage rebuild clears st.root */ (me[0] + st.hx) / 2, (me[1] + st.hy) / 2, (opts && opts.biome) || R.biome || "suburb", !!(window.__lcSprites && window.__lcSprites.lowGPU)); st.biome = (opts && opts.biome) || R.biome || "suburb"; // ArtBot backdrop by biome
  F.stage = st; st.rebuild = true;
  st.cam = new THREE.PerspectiveCamera(55, 1, 0.3, 400);
  if (R.camW) { const dx0 = R.camW[0] - me[0], dy0 = R.camW[1] - me[1], L0 = Math.hypot(dx0, dy0) || 1, k0 = Math.min(1, 14 / L0); st.camFrom = [me[0] + dx0 * k0, me[1] + dy0 * k0, 9]; } // map camera pose, pulled in
  emit("stage", { type: "start", hordeId: st.hordeId });
  return F.stageApi;
}
function stageLayout(me, a0) {
  for (let i = 0; i < 16; i++) {
    const a = a0 + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * Math.PI / 8, dx = Math.cos(a), dy = Math.sin(a);
    const hx = me[0] + dx * 6.5, hy = me[1] + dy * 6.5; if (blockFn(me[0], me[1], hx + dx * 1.5, hy + dy * 1.5)) continue;
    const mx = (me[0] + hx) / 2, my = (me[1] + hy) / 2;
    for (const dist of [9.5, 7, 5]) for (const sgn of [1, -1]) {
      const cx = me[0] - dx * dist * 0.75 - dy * sgn * 2, cy = me[1] - dy * dist * 0.75 + dx * sgn * 2;
      if (!blockFn(cx, cy, mx, my) && !blockFn(cx, cy, me[0], me[1]) && !blockFn(cx, cy, hx, hy)) return { a, dist, sgn };
    }
  }
  return { a: a0, dist: 5, sgn: 1 };
}
function stageBuild(st) {
  (st.crs || []).forEach((c) => c.release && c.release()); if (st.heroSp) { st.heroSp.release(); st.heroSp = null; }
  st.root.clear();
  const S = shared();
  void S;
  const ring = new THREE.Mesh(S.disc, glowMat(0x8a0a0c)); ring.scale.setScalar(16); ring.position.set((st.p[0] + st.hx) / 2, (st.p[1] + st.hy) / 2, 0.05); st.root.add(ring);
  st.crs = creaturesFor(st.kind, st.count) || [];
  const face = Math.atan2(-st.dir[1], -st.dir[0]) + FACE, side = [-st.dir[1], st.dir[0]];
  st.crs.forEach((c, i) => { const p = packSlot(i, st.crs.length); c.home = [st.hx + side[0] * p[0] - st.dir[0] * p[1], st.hy + side[1] * p[0] - st.dir[1] * p[1]]; c.node.position.set(c.home[0], c.home[1], 0); c.node.rotation.z = face; st.root.add(c.node); });
  if (!st.crs.length) { // procedural fallback: ember-eyed shades
    for (let i = 0; i < st.count; i++) { const g = new THREE.Mesh(new THREE.ConeGeometry(0.45, 1.9, 6).rotateX(Math.PI / 2).translate(0, 0, 0.95), new THREE.MeshLambertMaterial({ color: 0x1a0d0c, emissive: 0x2a0404 })); const p = packSlot(i, st.count); g.position.set(st.hx + side[0] * p[0] - st.dir[0] * p[1], st.hy + side[1] * p[0] - st.dir[1] * p[1], 0); st.root.add(g); st.crs.push({ node: g, mixer: null, play: () => null, home: [g.position.x, g.position.y], entry: {} }); }
  }
  // the hero as a camera-facing sprite (class art)
  const MSx = window.__lcMapSprites, cdef = MSx && MSx.avatarDef ? MSx.avatarDef() : null; // the player's class art (mapsprites), else the Wanderer
  const adef = cdef || peek("player", "avatar", () => { if (F.stage === st) st.rebuild = true; });
  if (adef) { // ArtBot avatar, back to the camera, facing the horde; attack / hurt / victory clips
    const hs = makeBillboard(adef, {}); hs.face = Math.atan2(st.dir[1], st.dir[0]); hs.node.position.set(st.p[0], st.p[1], 0); st.root.add(hs.node); st.heroSp = hs;
    if (hs.has && hs.has("attack")) hs.play("attack", true); // the hero swings as the stage opens (render only); back to idle when done
  }
  const tex = !adef && st.heroSrc ? new THREE.TextureLoader().load(st.heroSrc, (t) => { const a = t.image.width / t.image.height; hero.scale.set(1.9 * a, 1.9, 1); }) : null;
  if (tex) tex.colorSpace = THREE.SRGBColorSpace;
  const hero = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color: tex ? 0xffffff : 0x332a22, fog: true }));
  hero.center.set(0.5, 0); hero.scale.set(1.2, 1.9, 1); hero.position.set(st.p[0], st.p[1], 0); if (!adef) st.root.add(hero); st.hero = adef ? null : hero;
  const torch = new THREE.PointLight(0xff8a40, 30, 18, 1.6); torch.position.set(st.p[0], st.p[1], 2.2); st.root.add(torch); st.torch = torch;
  // blood-red rim light over the horde so it reads against the dark street
  const rim = new THREE.PointLight(0xff3020, 40, 16, 1.4); rim.position.set(st.hx - st.dir[0] * 1.5, st.hy - st.dir[1] * 1.5, 3.2); st.root.add(rim);
  st.rebuild = false;
}
function stageTick(st) {
  if (st.rebuild) stageBuild(st);
  const t = F.t, R = F.R;
  for (const c of st.crs) {
    if (c.mixer) c.mixer.update(F.dt); else if (c.sprite) c.update(F.dt, st.cam.getWorldPosition(STAGE_CAM_W));
    if (c.lunge) { const k = Math.min(1, (t - c.lunge.t0) / 0.7), f = Math.sin(k * Math.PI) * 2.6; c.node.position.set(c.home[0] - st.dir[0] * f, c.home[1] - st.dir[1] * f, 0); if (k >= 1) { c.lunge = null; c.play("idle"); } }
    if (c.recoil) { const k = Math.min(1, (t - c.recoil.t0) / 0.5), f = Math.sin(k * Math.PI) * 1.1; c.node.position.set(c.home[0] + st.dir[0] * f, c.home[1] + st.dir[1] * f, 0); if (k >= 1) { c.recoil = null; if (!c.dead) c.play("idle"); } }
  }
  if (st.heroSp) { const h = st.heroSp; if (h.done && h.curAnim !== "idle" && h.curAnim !== "victory") h.play(st.fallen > 0 ? "injured" : "idle"); h.mesh.material.color && h.mesh.material.color.setRGB(1, 1 - st.red * 0.6, 1 - st.red * 0.7); h.tilt.rotation.x = st.fallen * 1.45; h.update(F.dt, st.cam.position); }
  if (st.hero) { st.hero.material.rotation = -st.fallen * 1.45; st.hero.material.color.setRGB(1, 1 - st.red * 0.6, 1 - st.red * 0.7); }
  st.red = Math.max(0, st.red - F.dt * 1.5); st.shake = Math.max(0, st.shake - F.dt * 3);
  if (st.torch) st.torch.intensity = 26 + Math.sin(t * 13) * 4 + st.victory * 60;
  // camera: side-on, a little above, slowly drifting; dolly in on victory
  const mid = [(st.p[0] + st.hx) / 2, (st.p[1] + st.hy) / 2], side = [-st.dir[1] * (st.camSide || 1), st.dir[0] * (st.camSide || 1)];
  const orbit = Math.sin((t - st.t0) * 0.15) * 0.35, dist = (st.camDist || 9.5) * (1 - st.victory * 0.26);
  // Over-the-shoulder: behind the hero, a little to one side, so hero (foreground) and horde (beyond) share a
  // portrait frame; slow sway, dolly in on victory.
  const back = 0.75, off = 2 + orbit * 2;
  const vx = -st.dir[0] * back + side[0] * off / dist, vy = -st.dir[1] * back + side[1] * off / dist;
  const sh = st.shake * 0.25;
  st.cam.position.set(st.p[0] + vx * dist + (Math.random() - 0.5) * sh, st.p[1] + vy * dist + (Math.random() - 0.5) * sh, 4.2 - st.victory * 1.2);
  const ek = Math.min(1, (t - st.t0) / 0.9), e = ease(ek); // camera eases in from the map camera when the battle stages
  if (ek < 1 && st.camFrom) { st.cam.position.set(st.camFrom[0] + (st.cam.position.x - st.camFrom[0]) * e, st.camFrom[1] + (st.cam.position.y - st.camFrom[1]) * e, st.camFrom[2] + (st.cam.position.z - st.camFrom[2]) * e); }
  st.cam.up.set(0, 0, 1); st.cam.lookAt(mid[0], mid[1], 1.1);
  st.cam.aspect = F.s.W / F.s.H; st.cam.updateProjectionMatrix();
  R.world.matrix.identity(); R.world.matrixWorldNeedsUpdate = true;
  R.scene.fog.near = 14; R.scene.fog.far = 70;
  if (st.red > 0.01) R.scene.fog.color.setRGB(0.3 * st.red + 0.1, 0.03, 0.03);
  for (const c of st.crs) if (c.sprite) c.update(0, st.cam.getWorldPosition(STAGE_CAM_W)); // face the camera where it ended up this frame (it moves after the loop above)
}
function sparkAt(x, y, z, col, n) { return burst(x, y, z, col, n || 40); }
F.stageApi = {
  hit(o) { const st = F.stage; if (!st) return; o = o || {}; const onHorde = o.target !== "player"; st.shake = o.crit ? 1 : 0.5;
    if (onHorde) { const c = st.crs[Math.floor(Math.random() * st.crs.length)]; if (c) { const cx = c.node.position.x, cy = c.node.position.y; fxSprite("hit_spark", cx, cy, 0.6, 1.3) || sparkAt(cx, cy, 1.2, o.crit ? 0xffd040 : 0xff3a20, o.crit ? 90 : 45); if (o.crit) fxSprite("blood_splat", cx, cy, 0.05, 1); c.play("hit", true); c.recoil = { t0: F.t }; } if (st.heroSp) st.heroSp.play("attack", true); }
    else { st.red = 1; fxSprite("blood_splat", st.p[0], st.p[1], 0.3, 1.1) || sparkAt(st.p[0], st.p[1], 1.1, 0xc00010, 40); if (st.heroSp) st.heroSp.play("hurt", true); }
    emit("stage", { type: "hit", target: onHorde ? "horde" : "player", amount: o.amount || 0, crit: !!o.crit }); },
  lunge() { const st = F.stage; if (!st) return; st.crs.forEach((c, i) => setTimeout(() => { if (F.stage !== st) return; c.play("attack", true); c.lunge = { t0: F.t }; }, i * 120)); st.shake = 0.6; emit("stage", { type: "lunge" }); },
  recoil() { const st = F.stage; if (!st) return; st.crs.forEach((c) => { c.play("hit", true); c.recoil = { t0: F.t }; }); emit("stage", { type: "recoil" }); },
  injured(pct) { const st = F.stage; if (!st) return; if (pct < 0.5) st.crs.forEach((c) => injure(c)); emit("stage", { type: "injured", pct }); },
  victory() { const st = F.stage; if (!st) return; if (st.heroSp) st.heroSp.play("victory", true); st.crs.forEach((c, i) => { c.dead = true; c.play("death", true) || (c.node.rotation.x = -1.4); sparkAt(c.node.position.x, c.node.position.y, 0.8, 0xffb030, 60); fxSprite("ember", c.node.position.x, c.node.position.y, 0.2, 1.4); });
    const k0 = F.t; const tick = () => { if (F.stage !== st) return; st.victory = Math.min(1, (F.t - k0) / 1.2); if (st.victory < 1) requestAnimationFrame(tick); }; tick();
    setTimeout(() => emit("stage", { type: "victory-done", hordeId: st.hordeId }), 1800); emit("stage", { type: "victory", hordeId: st.hordeId }); },
  death() { const st = F.stage; if (!st) return; st.red = 1; const k0 = F.t; const tick = () => { if (F.stage !== st) return; st.fallen = Math.min(1, (F.t - k0) / 0.9); st.red = 0.8; if (st.fallen < 1) requestAnimationFrame(tick); }; tick(); emit("stage", { type: "death", hordeId: st.hordeId }); },
  get active() { return !!F.stage; }
};
function injure(c) {
  if (c.sprite) { c.hurt(); return; }
  if (c.injured || !c.entry || !c.entry.damaged_tex) return; c.injured = true;
  new THREE.TextureLoader().load("assets/art3d/" + c.entry.damaged_tex.albedo, (t) => { t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; c.node.traverse((n) => { if (n.isMesh) { n.material = n.material.clone(); n.material.map = t; n.material.needsUpdate = true; } }); });
}
export function endStage(quiet) {
  const st = F.stage; if (!st) return;
  F.R.world.remove(st.root); freeTree(st.root, shared()); if (st.backdropOff) st.backdropOff(); if (st.bd) F.R.world.remove(st.bd); (st.crs || []).forEach((c) => c.release && c.release()); if (st.heroSp) st.heroSp.release(); F.stage = null; if (F.R.scene && F.R.scene.fog) F.R.scene.fog.color.setHex(F.fogHex || 0x1b1714);
  if (!quiet) emit("stage", { type: "end", hordeId: st.hordeId });
}
export function staged() { return !!F.stage; }
export function camera() { return F.stage ? F.stage.cam : null; }

// ---------- level theme (Project Bible 4.2: Lucifer / Beelzebub / Leviathan / Asmodeus) ----------
const THEMES = [[0, 0x1b1714, 0xa8b0c8, 0x3a2a1c], [25, 0x141a10, 0x98a888, 0x2a3018], [50, 0x0e1622, 0x8098c0, 0x18243a], [75, 0x220c12, 0xc890a8, 0x3a1020]];
function theme(level) {
  const th = THEMES.filter((x) => (level || 0) >= x[0]).pop(), R = F.R;
  if (!th || !R || !R.scene || !R.renderer) return;
  if (F.themeAt === th[0]) return; F.themeAt = th[0]; F.fogHex = th[1];
  if (R.scene.fog) R.scene.fog.color.setHex(th[1]);
  R.renderer.setClearColor(th[1], 1);
  const hemi = R.scene.children.find((o) => o.isHemisphereLight); if (hemi) { hemi.color.setHex(th[2]); hemi.groundColor.setHex(th[3]); }
}

function startHordeTap(id) {
  if (!id) return;
  emit("hordetapped", { id });
  const go = window.requestBattle || window.openBattle;
  if (typeof go === "function") try { go(id); } catch {}
}
function nearestHordeTapEl(e, radius) {
  const L = F.taps; if (!L || !e) return null;
  const x = e.clientX, y = e.clientY;
  let best = null, bestD = radius == null ? 56 : radius;
  for (const b of L.querySelectorAll(".fx-tap.fx-horde")) {
    if (b.hidden || b.classList.contains("occluded")) continue;
    const r = b.getBoundingClientRect();
    if (r.width < 2 && r.height < 2) continue;
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    const inside = x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
    const d = inside ? 0 : Math.hypot(x - cx, y - cy);
    if (d <= bestD) { bestD = d; best = b; }
  }
  return best;
}
// ---------- tap layer (DOM buttons over 3D things; hidden when occluded or out of view) ----------
function tapLayer() {
  const host = F.s.canvas && F.s.canvas.parentElement; if (!host) return null;
  if (F.taps && F.taps.isConnected) return F.taps;
  const d = document.createElement("div"); d.className = "fx-taps"; host.appendChild(d); F.taps = d;
  d.addEventListener("click", (e) => {
    // J16 (Ko, Dec 13): no near-tap fallback; only a direct tap on the horde's own tap button starts a battle.
    if (!e.target.closest("[data-fx]")) return;
    const b = e.target.closest("[data-fx]"); if (!b) return; e.stopPropagation(); e.preventDefault();
    const kind = b.dataset.fx, id = b.dataset.id;
    if (kind === "chest") { const o = F.chests.get(id); if (o) openBox(o); }
    else if (kind === "cache") { const o = F.caches.get(id); if (o) openBox(o); }
    else if (kind === "horde") { startHordeTap(id); }
    else if (kind === "raven") ravenMenu(id, b);
    else if (kind === "raven-feed") { closeMenu(); feedRaven(id); }
    else if (kind === "raven-scout") { closeMenu(); scoutRaven(id); }
    else if (kind === "raven-close") closeMenu();
  });
  return d;
}
function closeMenu() { if (F.menu) { F.menu.remove(); F.menu = null; } }
function ravenMenu(id, b) {
  closeMenu(); const o = F.ravens.get(id); if (!o) return;
  const m = document.createElement("div"); m.className = "fx-menu"; m.style.left = b.style.left; m.style.top = b.style.top;
  m.innerHTML = `<b>Raven</b><small>${Math.round(distMe(o))} m · ember-eyed, patient</small><button type="button" data-fx="raven-feed" data-id="${id}">Offer a crumb</button><button type="button" data-fx="raven-scout" data-id="${id}">Send it to scout</button><button type="button" class="x" data-fx="raven-close" data-id="${id}">Leave it be</button>`;
  F.taps.appendChild(m); F.menu = m;
}
const v3 = new THREE.Vector3();
function screenOf(x, y, z) {
  const R = F.R; v3.set(x, y, z).applyMatrix4(R.world.matrix).project(R.camera);
  if (v3.z > 1 || v3.z < -1) return null;
  return [(v3.x + 1) / 2 * F.s.W, (1 - v3.y) / 2 * F.s.H];
}
function paintTaps(occludedAt) {
  const L = tapLayer(); if (!L) return;
  const items = [];
  for (const o of F.chests.values()) items.push(["chest", o, 0.6, o.rarity]);
  for (const o of F.caches.values()) if (F.revealed.has(o.id) || distMe(o) < CFG.cacheSpotRange) items.push(["cache", o, 0.3, F.revealed.has(o.id) ? "revealed" : "hidden"]);
  for (const o of F.ravens.values()) items.push(["raven", o, o.z + 0.4, o.mode]);
  for (const o of F.hordes.values()) items.push(["horde", o, 1.3, ""]);
  const keep = new Set(), out = [];
  for (const [kind, o, z, tag] of items) {
    const k = kind + ":" + o.id; keep.add(k);
    let b = L.querySelector(`[data-k="${CSS.escape(k)}"]`);
    if (!b) { b = document.createElement("button"); b.type = "button"; b.dataset.k = k; b.dataset.fx = kind; b.dataset.id = o.id; b.className = "fx-tap fx-" + kind; /* fx- prefix: a global .cache panel style would paint parchment */ const lab = kind === "chest" ? (o.rarity[0].toUpperCase() + o.rarity.slice(1)) + " chest" : kind === "cache" ? "Loot cache" : kind === "raven" ? "Raven" : "Horde"; b.setAttribute("aria-label", lab); b.innerHTML = `<small>${lab}</small>`; L.appendChild(b); }
    if (kind === "horde") { b.style.width = "112px"; b.style.height = "120px"; b.style.margin = "-100px 0 0 -56px"; }
    const p = F.stage ? null : screenOf(o.x, o.y, z);
    const occ = !!(p && !(kind === "raven" && o.z > 2) && occludedAt(o.x, o.y, z + 0.3));
    b.hidden = !p; b.classList.toggle("occluded", occ); b.dataset.tag = tag;
    if (p) { b.style.left = p[0].toFixed(1) + "px"; b.style.top = p[1].toFixed(1) + "px"; }
    out.push({ key: k, kind, id: o.id, x: p && Math.round(p[0]), y: p && Math.round(p[1]), occluded: occ, meters: Math.round(distMe(o)), tag });
  }
  for (const b of [...L.querySelectorAll(".fx-tap")]) if (!keep.has(b.dataset.k)) b.remove();
  F.R.stats.fxTaps = out;
}

// ---------- per frame (called by realm3d.frame before render) ----------
let occFn = null;
export function setOccluder(fn) { occFn = fn; }
let blockFn = () => false;
export function setBlocker(fn) { blockFn = fn || (() => false); }
export function update(R, s, dt) {
  F.R = R; F.s = s; F.dt = dt; F.t += dt;
  F.owned.clear();
  theme(s.level);
  const props = s.props || {}; F.lastProps = props;
  syncBoxes(props.chests, F.chests, false);
  syncBoxes(props.caches, F.caches, true);
  syncHordes(props.hordes);
  syncRavens(props.ravens);
  if (F.stage) stageTick(F.stage);
  GLINT.value = F.t; if (BEAM.strip) BEAM.strip.offset.x = (Math.floor(F.t * 16) % 8) / 8; tickBursts(dt); tickFx(dt); tickFlash();
  if (!F.tapAt || performance.now() - F.tapAt > 90) { F.tapAt = performance.now(); if (occFn) paintTaps(occFn); }
  autoPickupBoxes();
  R.stats.fx = { chests: F.chests.size, caches: F.caches.size, hordes: F.hordes.size, ravens: F.ravens.size, revealed: F.revealed.size, staged: !!F.stage, art: art.ready, failed: art.failed.length, sprites: { defs: sprites.defs.size, tex: sprites.tex.size, phone: sprites.phone, disposed: sprites.disposed, chests: [...F.chests.values(), ...F.caches.values()].filter((o) => o.v.sp).length, ravens: [...F.ravens.values()].filter((o) => o.m.sp).length, hordes: [...F.hordes.values()].filter((o) => o.crs.some((c) => c.sprite)).length, hero: !!(F.stage && F.stage.heroSp) } };
  R.stats.fxOwned = [...F.owned];
}
export function owns(key) { return F.stage ? true : F.owned.has(key); }
export function state() { return F; }

export function openById(id) { const o = F.chests.get(String(id)) || F.caches.get(String(id)); if (!o) return false; openBox(o); return true; }
// Procedural placeholder billboards for every horde (dev / tests; ArtBot atlases replace it as they land).
export function spriteDemo(on = true) {
  setDemo(on); for (const k of Object.keys(F.models)) if (k.startsWith("sprites:") || k.startsWith("horde:")) delete F.models[k];
  for (const h of F.hordes.values()) h.rebuild = true; if (F.stage) F.stage.rebuild = true; return Promise.resolve(!!on);
}
// Does the 3D layer need continuous frames? (stage, reveals, particles, flying ravens, visible hordes)
export function animating() { return !!(F.stage || F.opening.size || bursts.length || fxLive.length || F.hordes.size || F.ravens.size || (window.__lcHaunt && window.__lcHaunt.live.length)); }
window.__lcFxApi = { fxSprite, animating, spriteDemo, openById, stageBattle, endStage, feedRaven, scoutRaven, revealCaches, staged, CFG, state: () => F, stage: F.stageApi };
