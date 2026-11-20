// LifeCraft Pages advanced-mode worker.
// /api/osm?bbox=s,w,n,e  -> OSM features for the z15 grid tile containing the bbox centre,
//                           raw Overpass JSON, kept in the Cache API for a year ("permanent": a cell older than 30 days
//                           is still answered at once, then refreshed in the background).
// everything else        -> static assets (env.ASSETS).
const Z = 15, FRESH = 30 * 864e5, KEEP = 365 * 86400, MIRROR_TIMEOUT = 22000, STAGGER = 2500, BUDGET = 26000, RESPOND = 3000;
// Cache warming (nov19 fix): Pages keeps ctx.waitUntil work alive only ~30 s after the response, so the old 90 s budget /
// 40 s mirror timeout was cut off before it ever wrote the cache (cells stayed cold for good). Now the whole background
// job fits in 26 s, and the client gets an answer within RESPOND = 3 s: data, or `warming` + Retry-After, which tells
// the client to fetch the cell from Overpass directly right away and come back to the warm cache later.
// Mirror order: fast-failing main instance first, then the ones that answer big queries; requests are hedged
// (a new mirror starts every 2.5 s while earlier ones are still running) and the first good answer wins.
export const MIRRORS = [
  "https://overpass-api.de/api/interpreter",
  "https://overpass.kumi.systems/api/interpreter",
  "https://overpass.private.coffee/api/interpreter",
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
  return `[out:json][timeout:60];(way["building"]${B};way["highway"]${B};way["leisure"~"park|garden|playground|pitch|nature_reserve"]${B};way["landuse"~"grass|forest|meadow|recreation_ground|cemetery|farmland|farmyard|orchard"]${B};way["natural"~"wood|water|scrub|wetland|grassland|heath"]${B};node["man_made"~"silo|petroleum_well|storage_tank|water_tower"]${B};way["man_made"~"silo|petroleum_well|storage_tank"]${B};way["waterway"~"river|stream|canal"]${B};way["barrier"~"fence|hedge|wall"]${B};node["natural"="tree"]${B};node["amenity"~"place_of_worship|school|marketplace|cafe|restaurant|library|pub|community_centre"]${B};node["shop"]${B};);out geom qt;rel["name"~"elevator|wheat ?pool",i]${B};out body qt;`; // r14: elevator sites (type=site etc.) -> member ids only, names pass to their silos
}
const json = (obj, status, extra) => new Response(JSON.stringify(obj), { status: status || 200, headers: { "Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*", ...(extra || {}) } });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// The raw Overpass text is passed through untouched (the client parses it): no JSON.parse here, so the
// worker stays far inside the CPU limit even for 1 MB cells. Only a cheap sanity check is done.
const looksValid = (t) => t.length > 20 && t.charCodeAt(0) === 123 && t.includes('"elements"') && !/"remark"\s*:\s*"runtime error/.test(t.slice(-600));
export async function fromMirrors(body, fetchImpl, opts) {
  const stagger = (opts && opts.stagger != null) ? opts.stagger : STAGGER, budget = (opts && opts.budget) || BUDGET;
  const ctls = [], tried = [];
  let done = false;
  const one = async (url, i) => {
    await sleep(i * stagger);
    if (done) throw new Error("skip");
    const ctl = new AbortController(); ctls.push(ctl); tried.push(url);
    const t = setTimeout(() => ctl.abort(), MIRROR_TIMEOUT);
    try {
      const res = await fetchImpl(url, { method: "POST", body, signal: ctl.signal, headers: { "Content-Type": "application/x-www-form-urlencoded", "User-Agent": "LifeCraft/1.0 (+https://lifecraft.world)" } });
      if (!res.ok) throw new Error("status " + res.status);
      const text = await res.text();
      if (!looksValid(text)) throw new Error("bad body");
      return { text, url };
    } finally { clearTimeout(t); }
  };
  try {
    const got = await Promise.race([Promise.any(MIRRORS.map(one)), sleep(budget).then(() => { throw new Error("budget"); })]);
    return got;
  } catch { return null; } finally { done = true; ctls.forEach((c) => { try { c.abort(); } catch {} }); }
}
const out = (body, xc, maxAge) => new Response(body, { headers: { "Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*", "X-Cache": xc, "Cache-Control": maxAge ? `public, max-age=${maxAge}` + (maxAge >= 3600 ? ", stale-while-revalidate=604800" : "") : "no-store" } });
export async function handleOsm(request, env, ctx, deps) {
  const fetchImpl = (deps && deps.fetch) || fetch;
  const cache = (deps && deps.cache) || caches.default;
  const now = (deps && deps.now) || Date.now;
  const url = new URL(request.url);
  const nums = (url.searchParams.get("bbox") || "").split(",").map(Number);
  if (nums.length !== 4 || nums.some((v) => !isFinite(v)) || Math.abs(nums[0]) > 85 || Math.abs(nums[2]) > 85 || nums[0] > nums[2]) return json({ error: "bbox=s,w,n,e required" }, 400);
  // One z15 cell per request: the cell holding the bbox centre (the client always asks per cell).
  const [cx, cy] = snapCell(...nums);
  const key = new Request(`https://osm-cache.lifecraft.world/v2/${Z}/${cx}/${cy}`);
  let stale = null;
  try {
    const hit = await cache.match(key);
    if (hit) {
      const at = Number(hit.headers.get("X-Fetched-At")) || 0;
      const body = await hit.text();
      if (now() - at < FRESH) return out(body, "HIT", 86400); // r8: browsers / CDN keep a cell a day (+7 days stale-while-revalidate)
      stale = body;
    }
  } catch {}
  const job = fromMirrors("data=" + encodeURIComponent(realmQuery(realmCellBox(cx, cy))), fetchImpl, deps).then(async (got) => {
    if (!got) return null;
    try { await cache.put(key, new Response(got.text, { headers: { "Content-Type": "application/json", "Cache-Control": `public, max-age=${KEEP}`, "X-Fetched-At": String(now()) } })); } catch {}
    return got;
  });
  // Stale copy: answer now, refresh in the background.
  if (stale) { if (ctx && ctx.waitUntil) ctx.waitUntil(job); else await job; return out(stale, "STALE", 600); }
  if (ctx && ctx.waitUntil) ctx.waitUntil(job); // keeps filling the cache even if the client gives up
  const respond = (deps && deps.respond) || RESPOND;
  const got = await Promise.race([job, sleep(respond).then(() => "slow")]);
  if (got && got !== "slow") return out(got.text, "MISS", 86400);
  if (got === "slow") { const r = out(JSON.stringify({ v: 2, cell: `${Z}/${cx}/${cy}`, f: [], degraded: true, warming: true, direct: true, retry: 30 }), "WARMING", 0); r.headers.set("Retry-After", "30"); return r; }
  // Never a 502: an empty, uncached answer the client knows to treat as "try your fallbacks".
  return out(JSON.stringify({ v: 2, cell: `${Z}/${cx}/${cy}`, f: [], degraded: true }), "EMPTY", 0);
}
export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname === "/api/osm") {
      if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, OPTIONS" } });
      try { return await handleOsm(request, env, ctx); } catch (e) { return json({ f: [], degraded: true, error: "proxy error" }, 200, { "Cache-Control": "no-store", "X-Cache": "ERROR" }); }
    }
    return env.ASSETS.fetch(request);
  }
};
