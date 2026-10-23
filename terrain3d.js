// ArtBot terrain (assets/terrain/manifest.json): tiling albedo + normal (OpenGL +Y) per surface, tile_m metres per
// repeat, phone/ 512 px versions on mobile. realm3d keeps its procedural CanvasTextures until these load, then swaps
// them into the materials and rebuilds once (UVs are metres / tile_m). Snow dusting (RGBA) is mixed in Oct-Mar.
// Demon overlays (ArtBot2, art-drop/overlays/<demon>/ -> assets/overlays/<demon>/): setOverlay() hook, by level band.
import * as THREE from "./vendor/three.module.min.js";
import { season } from "./ambient3d.js";
import { schedule } from "./sprites25d.js";

// realm3d batch kind -> ArtBot texture (OSM tags decide the batch: see realm3d build())
export const KIND_TEX = { cobble: "cobblestone", gravel: "gravel_range_road", dirt: "cracked_asphalt_sidewalk", sidewalk: "cracked_asphalt_sidewalk",
  grass: "dead_grass", ground: "dead_grass", stubble: "dead_wheat_stubble", mud: "mud_path", path: "mud_path", marsh: "dark_water", parking: "parking_lot", forest: "forest_floor" };
const T = { man: null, tex: new Map(), ready: false, p: null, snow: null, snowOn: false, overlay: null, phone: false };
window.__lcTerrain = T;
const L = new THREE.TextureLoader();
function load(url, srgb) { return schedule(url, () => loadNow(url, srgb), 2); } // r8: sprites25d's queue, after the player / NPC atlases
function loadNow(url, srgb) { return new Promise((res) => { L.load(url, (t) => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; if (srgb) t.colorSpace = THREE.SRGBColorSpace; res(t); }, undefined, () => res(null)); }); }
// Load every texture the scene uses (all ten are small: ~1.4 MB hi / ~0.4 MB phone). Resolves true when usable.
export function init(phone) {
  if (T.p) return T.p; T.phone = !!phone;
  // Lily perf: normal maps at 512 px everywhere unless hi detail is pinned (?sprites=hi) - the 1024 px normals were ~6 MB of a cold load for a detail the tiled ground hides
  const pn = phone || !(window.__lcSprites && window.__lcSprites.force === "hi");
  T.p = (async () => {
    try { const r = await fetch("assets/terrain/manifest.json"); if (!r.ok) return false; T.man = await r.json(); } catch { return false; }
    const want = new Set(Object.values(KIND_TEX)); T.snowOn = season() === "snow";
    await Promise.all((T.man.textures || []).map(async (e) => {
      if (!want.has(e.name) && !(e.name === "snow_dusting" && T.snowOn)) return;
      const f = e.files, a = await load("assets/terrain/" + (phone && f.phone_albedo ? f.phone_albedo : f.albedo), true), n = e.alpha ? null : await load("assets/terrain/" + (pn && f.phone_normal ? f.phone_normal : f.normal), false);
      if (a) T.tex.set(e.name, { a, n, tile: e.tile_m || 4, alpha: !!e.alpha });
    }));
    try { // Artbot2 terrain-extra: dead hedge + dead bark (fence_weathered has no alpha; the fence strips keep their cut-out slats)
      const xm = await (await fetch("assets/terrain/extra/manifest.json")).json();
      await Promise.all(["hedge_dead", "bark_dead"].map(async (n) => { const e = xm.textures && xm.textures[n]; if (!e) return; const src = phone && e.phone ? e.phone : e;
        const a = await load("assets/terrain/extra/" + src.albedo, true), nn = await load("assets/terrain/extra/" + (pn && e.phone ? e.phone : src).normal, false); if (a) T.tex.set(n, { a, n: nn, tile: (e.tile_m || [2])[0], extra: true }); }));
    } catch (_) {}
    T.snow = T.snowOn ? T.tex.get("snow_dusting") || null : null;
    T.ready = [...want].every((n) => T.tex.has(n)) || T.tex.size >= 6; return T.ready;
  })();
  return T.p;
}
export function tile(kind, fallback) { const e = T.ready && T.tex.get(KIND_TEX[kind]); return e ? e.tile : fallback; }
export const isReady = () => T.ready;
// Swap the loaded textures into realm3d's materials (M[kind]); the procedural ones stay for anything missing.
export function apply(M) {
  if (!T.ready) return 0; let n = 0;
  for (const [kind, name] of Object.entries(KIND_TEX)) {
    const m = M[kind], e = T.tex.get(name); if (!m || !e || (window.__lcTerrSkip || []).includes(kind)) continue; // debug knob: __lcTerrSkip = [kinds]
    const own = kind === "ground"; // the ground plane sets its own repeat: clone so the shared tiles keep repeat 1
    m.map = own ? e.a.clone() : e.a; m.normalMap = e.n && kind !== "marsh" ? (own ? e.n.clone() : e.n) : null; // water: albedo only (big river polygons + normal + snow patch crashed SwiftShader downtown) if (own) { m.map.needsUpdate = true; if (m.normalMap) m.normalMap.needsUpdate = true; } if (m.normalMap) m.normalScale = new THREE.Vector2(0.9, 0.9);
    m.vertexColors = false; m.color.setRGB(1, 1, 1); m.userData.terrain = name; if (kind !== "marsh") snow(m, e.tile); m.needsUpdate = true; n++;
  }
  for (const [kind, name] of [["hedge", "hedge_dead"], ["tree", "bark_dead"]]) { const m = M[kind], e = T.tex.get(name); if (!m || !e || (window.__lcTerrSkip || []).includes(kind)) continue; m.map = e.a; m.normalMap = e.n; if (e.n) m.normalScale = new THREE.Vector2(0.8, 0.8); if (kind === "tree") m.color.setHex(0xb0a090); m.userData.terrain = name; m.needsUpdate = true; n++; }
  return n;
}
// Snow dusting: sample the RGBA overlay in metres (vMapUv * tile / snow tile) and mix by its alpha.
function snow(m, tileM) {
  if (!T.snow || m.userData.snowed) return; m.userData.snowed = true;
  const U = { uSnow: { value: T.snow.a }, uSnowK: { value: tileM / (T.snow.tile * 2.3) }, uSnowAmt: { value: 0.42 } }; m.userData.snowU = U;
  const prev = m.onBeforeCompile;
  m.onBeforeCompile = (sh, r) => { if (prev) prev(sh, r); Object.assign(sh.uniforms, U);
    sh.fragmentShader = "uniform sampler2D uSnow; uniform float uSnowK; uniform float uSnowAmt;\n" + sh.fragmentShader.replace("#include <map_fragment>", "#include <map_fragment>\n#ifdef USE_MAP\n vec4 lcSn = texture2D(uSnow, vMapUv * uSnowK); diffuseColor.rgb = mix(diffuseColor.rgb, lcSn.rgb, lcSn.a * uSnowAmt);\n#endif"); };
  m.customProgramCacheKey = () => "lc-snow";
}
// Demon overlay hook (ArtBot2): overlays[band] = { lut, decals } loaded from assets/overlays/<demon>/; level band picks one.
// Until that art lands this only records the request, so callers can wire it now.
export function bandOf(level) { return level >= 30 ? "hell" : level >= 20 ? "deep" : level >= 10 ? "touched" : "mortal"; }
export function setOverlay(demon, level) { const band = bandOf(level || 0); if (T.overlay && T.overlay.demon === demon && T.overlay.band === band) return T.overlay; T.overlay = { demon, band, at: Date.now(), dir: "assets/overlays/" + demon + "/" }; try { window.dispatchEvent(new CustomEvent("lifecraft:overlay", { detail: T.overlay })); } catch {} return T.overlay; }
export function stats() { return { ready: T.ready, textures: T.tex.size, phone: T.phone, snow: !!T.snow, overlay: T.overlay && T.overlay.band }; }
