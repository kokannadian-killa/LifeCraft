// Unit tests for web/_worker.js (Node 20, no deps).
import fs from "fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
// J19: resolve _worker.js next to this test (web/) or under ./web from the repo root, whatever the working directory.
const { existsSync } = fs;
const here = new URL(".", import.meta.url);
const workerUrl = process.env.WEB ? pathToFileURL(path.resolve(process.cwd(), process.env.WEB, "_worker.js"))
  : existsSync(new URL("./_worker.js", here)) ? new URL("./_worker.js", here) : new URL("./web/_worker.js", here);
const W = await import(workerUrl.href);
const { default: worker, handleOsm, snapCell, MIRRORS, realmQuery, realmCellBox } = W;
const fixtureCandidates = [
  process.env.LC_FIXTURES && path.join(process.env.LC_FIXTURES, "overpass-leeridge.json"),
  "fixtures/overpass-leeridge.json",
  new URL("./fixtures/overpass-leeridge.json", here),
  new URL("../fixtures/overpass-leeridge.json", here),
].filter(Boolean);
const fixturePath = fixtureCandidates.find((p) => existsSync(p));
// Large OSM captures are gitignored. The worker tests only need a pass-through body.
const raw = fixturePath ? fs.readFileSync(fixturePath, "utf8") : JSON.stringify({ version: 0.6, generator: "lifecraft-worker-test-stub", elements: [] });
let pass = 0, fail = 0;
const ok = (name, cond, info = "") => { cond ? pass++ : fail++; console.log((cond ? "PASS " : "FAIL ") + name + (info ? "  " + info : "")); };
class MemCache { constructor() { this.m = new Map(); } async match(req) { const r = this.m.get(req.url); return r ? r.clone() : undefined; } async put(req, res) { this.m.set(req.url, res.clone()); } }
const req = (path) => new Request("https://lifecraft.world" + path);
const BBOX = "/api/osm?bbox=53.46189,-113.45581,53.46843,-113.44482"; // the live app's failing bbox
const fast = { stagger: 0, budget: 3000 };
const env = { ASSETS: { fetch: async (r) => new Response("asset:" + new URL(r.url).pathname) } };
const ctxs = []; const ctx = { waitUntil: (p) => ctxs.push(p) };
ok("non-API path served by env.ASSETS", (await (await worker.fetch(req("/index.html"), env, ctx)).text()) === "asset:/index.html");
ok("bad bbox -> 400", (await handleOsm(req("/api/osm?bbox=1,2"), env, ctx, { cache: new MemCache(), ...fast })).status === 400);
ok("inverted bbox -> 400", (await handleOsm(req("/api/osm?bbox=53.47,-113.4,53.46,-113.5"), env, ctx, { cache: new MemCache(), ...fast })).status === 400);
const c1 = snapCell(53.46189, -113.45581, 53.46843, -113.44482), c2 = snapCell(53.4651, -113.4505, 53.4652, -113.4504);
ok("app bbox snaps to its own z15 cell", c1.join() === c2.join(), c1.join());
const q = realmQuery(realmCellBox(...c1));
ok("query asks for buildings, roads, barriers, trees; 60 s server timeout", /building/.test(q) && /barrier/.test(q) && /natural"="tree/.test(q) && q.includes("[timeout:60]"));
ok("query asks for elevator relations as ids only (out body) after out geom qt", /out geom qt;rel\["name"~"elevator\|wheat \?pool",i\]\([^)]+\);out body qt;/.test(q), q.slice(-220));
// Hedged failover: 504, network error, then good
const calls = [];
const flaky = async (url) => { calls.push(url); if (url === MIRRORS[0]) return new Response("Gateway Timeout", { status: 504 }); if (url === MIRRORS[1]) throw new TypeError("network"); return new Response(raw); };
const cache = new MemCache(); let t = 1e6;
const r1 = await handleOsm(req(BBOX), env, ctx, { cache, fetch: flaky, now: () => t, ...fast }); const b1 = await r1.text();
ok("failover reaches a healthy mirror", r1.status === 200 && r1.headers.get("X-Cache") === "MISS" && calls.includes(MIRRORS[2]), calls.length + " calls");
ok("raw Overpass body passed through (no CPU-heavy parse)", b1 === raw);
ok("CORS header", r1.headers.get("Access-Control-Allow-Origin") === "*");
await Promise.all(ctxs);
calls.length = 0; t += 29 * 864e5;
const r2 = await handleOsm(req(BBOX), env, ctx, { cache, fetch: flaky, now: () => t, ...fast });
ok("cache HIT within 30 days, no upstream call", r2.headers.get("X-Cache") === "HIT" && calls.length === 0 && (await r2.text()) === raw);
t += 2 * 864e5; calls.length = 0; ctxs.length = 0;
const down = async (url) => { calls.push(url); return new Response("bad", { status: 504 }); };
const r3 = await handleOsm(req(BBOX), env, ctx, { cache, fetch: down, now: () => t, ...fast });
ok("stale copy answered immediately, refresh runs in background", r3.status === 200 && r3.headers.get("X-Cache") === "STALE" && ctxs.length === 1 && (await r3.text()) === raw);
await Promise.all(ctxs);
const r5 = await handleOsm(req(BBOX), env, ctx, { cache: new MemCache(), fetch: down, now: () => t, ...fast });
const j5 = await r5.json();
ok("no data anywhere -> 200 empty+degraded, not cached (never 502)", r5.status === 200 && j5.degraded === true && Array.isArray(j5.f) && r5.headers.get("Cache-Control") === "no-store");
const remark = async () => new Response('{"version":0.6,"elements":[],"remark":"runtime error: Query timed out in \\"query\\" at line 1 after 26 seconds."}');
const r6 = await handleOsm(req(BBOX), env, ctx, { cache: new MemCache(), fetch: remark, now: () => t, ...fast });
ok("Overpass timeout remark treated as failure", (await r6.json()).degraded === true);
const hang = (url, o) => new Promise((_, rej) => o.signal.addEventListener("abort", () => rej(new Error("abort"))));
const t0 = Date.now();
const r7 = await handleOsm(req(BBOX), env, ctx, { cache: new MemCache(), fetch: hang, now: () => t, stagger: 0, budget: 400 });
ok("hanging mirrors bounded by the time budget", (await r7.json()).degraded === true && Date.now() - t0 < 2000, Date.now() - t0 + " ms");
const boom = await worker.fetch(req(BBOX), { ASSETS: env.ASSETS }, ctx).catch(() => null); // caches.default missing in Node -> caught
ok("unexpected exception still returns JSON 200", boom && boom.status === 200 && (await boom.json()).degraded === true);
// Cache warming: slow mirrors -> quick degraded+Retry-After, background job still fills the cache
{
  const cw = new MemCache(); const bg = []; const cx2 = { waitUntil: (p) => bg.push(p) };
  const slow = (url) => new Promise((r) => setTimeout(() => r(new Response(raw)), 300));
  const a = await handleOsm(req(BBOX), env, cx2, { cache: cw, fetch: slow, now: () => t, stagger: 0, budget: 3000, respond: 50 });
  const ja = await a.json();
  ok("slow mirrors: answers fast with degraded + Retry-After", ja.degraded && ja.warming && a.headers.get("Retry-After") === "30" && ja.direct === true);
  await Promise.all(bg);
  const b2 = await handleOsm(req(BBOX), env, cx2, { cache: cw, fetch: slow, now: () => t, stagger: 0, budget: 3000, respond: 50 });
  ok("background job warmed the cache: retry is a HIT", b2.headers.get("X-Cache") === "HIT");
}
// r14: /api/osm may now include elevator site relations with members only (out body qt, no geometry).
// The worker does not parse elements; it must still accept and pass that body through.
{
  const relBody = JSON.stringify({
    version: 0.6,
    generator: "Overpass API",
    elements: [
      { type: "way", id: 565896540, tags: { man_made: "silo" }, geometry: [{ lat: 53.2933, lon: -113.5397 }, { lat: 53.2934, lon: -113.5397 }] },
      { type: "relation", id: 8066990, members: [{ type: "way", ref: 565896540, role: "" }, { type: "way", ref: 565896542, role: "" }], tags: { name: "Alberta Wheat Pool Grain Elevator Site Complex", type: "site" } }
    ]
  });
  const rel = JSON.parse(relBody).elements.find((e) => e.type === "relation");
  if (rel.geometry) throw new Error("fixture must be members-only");
  const cacheR = new MemCache();
  const rr = await handleOsm(req(BBOX), env, ctx, { cache: cacheR, fetch: async () => new Response(relBody), now: () => t, ...fast });
  const bt = await rr.text();
  const got = JSON.parse(bt);
  const gRel = got.elements.find((e) => e.type === "relation");
  ok("members-only elevator relation (no geometry) is accepted and passed through unchanged",
    rr.status === 200 && rr.headers.get("X-Cache") === "MISS" && bt === relBody && gRel && gRel.members && gRel.members.length === 2 && gRel.geometry === undefined,
    rr.status + " " + (rr.headers.get("X-Cache") || "") + " relkeys=" + (gRel ? Object.keys(gRel).join(",") : "missing"));
}
console.log(`\nWORKER SUMMARY ${pass} / ${pass + fail}`);
process.exit(fail ? 1 : 0);
