// LifeCraft Pages advanced-mode worker.
// /api/osm?bbox=s,w,n,e  -> OSM features for the z15 grid tile containing the bbox centre,
//                           compact JSON, cached 7 days in the Cache API with stale fallback.
// everything else        -> static assets (env.ASSETS).
const Z = 15, FRESH = 7 * 864e5, KEEP = 30 * 86400, MIRROR_TIMEOUT = 12000;
export const MIRRORS = [
  "https://overpass-api.de/api/interpreter",
  "https://overpass.kumi.systems/api/interpreter",
  "https://overpass.private.coffee/api/interpreter",
  "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
  "https://overpass.osm.jp/api/interpreter"
];
function project(lat, lng, zoom) {
  const scale = 256 * 2 ** zoom, x = (lng + 180) / 360 * scale;
  const sin = Math.min(0.9999, Math.max(-0.9999, Math.sin(lat * Math.PI / 180)));
  return { x, y: (0.5 - Math.log((1 + sin) / (1 - sin)) / (4 * Math.PI)) * scale };
}
function unproject(x, y, zoom) {
  const scale = 256 * 2 ** zoom, n = Math.PI - 2 * Math.PI * y / scale;
  return { lat: 180 / Math.PI * Math.atan(0.5 * (Math.exp(n) - Math.exp(-n))), lng: x / scale * 360 - 180 };
}
export function snapCell(s, w, n, e) {
  const P = project((s + n) / 2, (w + e) / 2, Z);
  return [Math.floor(P.x / 256), Math.floor(P.y / 256)];
}
export function realmCellBox(cx, cy) {
  const a = unproject(cx * 256, cy * 256, Z), b = unproject((cx + 1) * 256, (cy + 1) * 256, Z);
  return { s: b.lat, w: a.lng, n: a.lat, e: b.lng };
}
export function realmQuery(bb) {
  const B = `(${bb.s.toFixed(5)},${bb.w.toFixed(5)},${bb.n.toFixed(5)},${bb.e.toFixed(5)})`;
  return `[out:json][timeout:25];(way["building"]${B};way["highway"]${B};way["leisure"~"park|garden|playground|pitch|nature_reserve"]${B};way["landuse"~"grass|forest|meadow|recreation_ground|cemetery"]${B};way["natural"~"wood|water|scrub|wetland"]${B};way["waterway"~"river|stream|canal"]${B};node["amenity"~"place_of_worship|school|marketplace|cafe|restaurant|library|pub|community_centre"]${B};node["shop"]${B};);out geom qt;`;
}
export const R5 = (v) => Math.round(v * 1e5) / 1e5;
export function realmParse(json) {
  const out = [];
  for (const e of (json && json.elements) || []) {
    const t = e.tags || {};
    if (e.type === "node") {
      const k = t.amenity === "place_of_worship" ? "chapel" : (t.shop || /marketplace|cafe|restaurant|pub/.test(t.amenity || "")) ? "stall" : (t.amenity === "school" || t.amenity === "library") ? "hall" : "hall";
      out.push({ t: "p", k, n: t.name || "", c: [[R5(e.lat), R5(e.lon)]] });
      continue;
    }
    if (!e.geometry || e.geometry.length < 2) continue;
    const c = e.geometry.map((g) => [R5(g.lat), R5(g.lon)]);
    let f = null;
    if (t.building) f = { t: "b", k: t.amenity === "place_of_worship" || t.building === "church" ? "chapel" : t.building === "school" ? "hall" : "" };
    else if (t.highway) {
      const h = t.highway;
      const k = /motorway|trunk|primary|secondary|tertiary/.test(h) ? "major" : /residential|unclassified|living_street|service|road/.test(h) ? "minor" : /footway|path|cycleway|steps|pedestrian|track|bridleway/.test(h) ? "path" : "";
      if (!k) continue;
      f = { t: "r", k };
    } else if (t.natural === "water" || t.waterway || t.natural === "wetland") f = { t: "w", k: t.waterway ? "line" : "area" };
    else if (t.leisure || t.landuse || t.natural) f = { t: "g", k: (t.natural === "wood" || t.landuse === "forest") ? "wood" : t.landuse === "cemetery" ? "grave" : "park" };
    if (!f) continue;
    f.n = t.name || ""; f.c = c; out.push(f);
  }
  return out;
}

const json = (obj, status, extra) => new Response(JSON.stringify(obj), { status: status || 200, headers: { "Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*", ...(extra || {}) } });
async function fromMirrors(body, fetchImpl) {
  for (const url of MIRRORS) {
    const ctl = new AbortController(); const t = setTimeout(() => ctl.abort(), MIRROR_TIMEOUT);
    try {
      const res = await fetchImpl(url, { method: "POST", body, signal: ctl.signal, headers: { "Content-Type": "application/x-www-form-urlencoded", "User-Agent": "LifeCraft/1.0 (+https://lifecraft.world)" } });
      if (!res.ok) continue;
      const data = await res.json();
      if (data && Array.isArray(data.elements)) return { data, url };
    } catch (e) { /* timeout or network error: next mirror */ } finally { clearTimeout(t); }
  }
  return null;
}
export async function handleOsm(request, env, ctx, deps) {
  const fetchImpl = (deps && deps.fetch) || fetch;
  const cache = (deps && deps.cache) || caches.default;
  const now = (deps && deps.now) || Date.now;
  const url = new URL(request.url);
  const nums = (url.searchParams.get("bbox") || "").split(",").map(Number);
  if (nums.length !== 4 || nums.some((v) => !isFinite(v)) || Math.abs(nums[0]) > 85 || Math.abs(nums[2]) > 85) return json({ error: "bbox=s,w,n,e required" }, 400);
  const [cx, cy] = snapCell(...nums);
  const key = new Request(`https://osm-cache.lifecraft.world/v1/${Z}/${cx}/${cy}`);
  const hit = await cache.match(key);
  let stale = null;
  if (hit) {
    const at = Number(hit.headers.get("X-Fetched-At")) || 0;
    const body = await hit.text();
    if (now() - at < FRESH) return new Response(body, { headers: { "Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*", "X-Cache": "HIT", "Cache-Control": "public, max-age=3600" } });
    stale = body;
  }
  const got = await fromMirrors("data=" + encodeURIComponent(realmQuery(realmCellBox(cx, cy))), fetchImpl);
  if (got) {
    const body = JSON.stringify({ v: 1, cell: `${Z}/${cx}/${cy}`, at: now(), f: realmParse(got.data) });
    const store = new Response(body, { headers: { "Content-Type": "application/json", "Cache-Control": `public, max-age=${KEEP}`, "X-Fetched-At": String(now()) } });
    const put = cache.put(key, store);
    if (ctx && ctx.waitUntil) ctx.waitUntil(put); else await put;
    return new Response(body, { headers: { "Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*", "X-Cache": stale ? "REFRESH" : "MISS", "Cache-Control": "public, max-age=3600" } });
  }
  if (stale) return new Response(stale, { headers: { "Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*", "X-Cache": "STALE", "Cache-Control": "public, max-age=600" } });
  return json({ error: "all OSM mirrors failed", cell: `${Z}/${cx}/${cy}` }, 502, { "Cache-Control": "no-store" });
}
export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname === "/api/osm") {
      if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, OPTIONS" } });
      try { return await handleOsm(request, env, ctx); } catch (e) { return json({ error: "proxy error" }, 502, { "Cache-Control": "no-store" }); }
    }
    return env.ASSETS.fetch(request);
  }
};
