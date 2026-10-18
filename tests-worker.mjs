// Unit tests for web/_worker.js (Node 20, no deps): routing, bbox snapping, mirror failover, cache + stale fallback.
import fs from "fs";
import worker, { handleOsm, snapCell, MIRRORS } from "./web/_worker.js";
const fixture = JSON.parse(fs.readFileSync("fixtures/overpass-leeridge.json", "utf8"));
let pass = 0, fail = 0;
const ok = (name, cond, info = "") => { cond ? pass++ : fail++; console.log((cond ? "PASS " : "FAIL ") + name + (info ? "  " + info : "")); };
class MemCache { constructor() { this.m = new Map(); } async match(req) { const r = this.m.get(req.url); return r ? r.clone() : undefined; } async put(req, res) { this.m.set(req.url, res.clone()); } }
const req = (path) => new Request("https://lifecraft.world" + path);
const BBOX = "/api/osm?bbox=53.46310,-113.44922,53.46829,-113.44043";
// 1. Non-API paths go to ASSETS
let assetHits = 0;
const env = { ASSETS: { fetch: async (r) => { assetHits++; return new Response("asset:" + new URL(r.url).pathname); } } };
const a = await worker.fetch(req("/index.html"), env, {});
ok("non-API path served by env.ASSETS", assetHits === 1 && (await a.text()) === "asset:/index.html");
await worker.fetch(req("/api/other"), env, {});
ok("other /api paths also go to ASSETS", assetHits === 2);
// 2. Bad bbox
const bad = await handleOsm(req("/api/osm?bbox=1,2"), env, {}, { cache: new MemCache(), fetch: async () => { throw 0; } });
ok("bad bbox -> 400", bad.status === 400);
// 3. Snapping: any bbox inside the same z15 tile -> same cell
const c1 = snapCell(53.4660, -113.4460, 53.4670, -113.4450), c2 = snapCell(53.4655, -113.4455, 53.4665, -113.4445);
ok("bbox snaps to one grid tile", c1.join() === c2.join(), c1.join());
// 4. Failover: first mirror 504, second times out (abort), third OK
const calls = [];
const flaky = async (url, opts) => {
  calls.push(url);
  if (url === MIRRORS[0]) return new Response("Gateway Timeout", { status: 504 });
  if (url === MIRRORS[1]) throw new DOMException("aborted", "AbortError");
  return new Response(JSON.stringify(fixture), { headers: { "Content-Type": "application/json" } });
};
const cache = new MemCache(); let t = 1_000_000;
const r1 = await handleOsm(req(BBOX), env, {}, { cache, fetch: flaky, now: () => t });
const j1 = await r1.json();
ok("mirror failover reaches a healthy mirror", r1.status === 200 && calls.length === 3 && calls[2] === MIRRORS[2], calls.length + " calls");
ok("compact JSON (features, not raw Overpass)", Array.isArray(j1.f) && j1.f.length > 100 && !("elements" in j1) && j1.f[0].c && j1.f[0].t, j1.f.length + " features");
ok("MISS header on first fetch", r1.headers.get("X-Cache") === "MISS");
ok("CORS header present", r1.headers.get("Access-Control-Allow-Origin") === "*");
// 5. Cache hit within 7 days: no mirror calls
calls.length = 0; t += 6 * 864e5;
const r2 = await handleOsm(req(BBOX), env, {}, { cache, fetch: flaky, now: () => t });
ok("cache HIT within 7 days, no upstream call", r2.headers.get("X-Cache") === "HIT" && calls.length === 0);
// 6. After 7 days with all mirrors down -> stale copy served
calls.length = 0; t += 2 * 864e5;
const down = async (url) => { calls.push(url); return new Response("bad", { status: 504 }); };
const r3 = await handleOsm(req(BBOX), env, {}, { cache, fetch: down, now: () => t });
ok("stale fallback when every mirror fails", r3.status === 200 && r3.headers.get("X-Cache") === "STALE" && calls.length === MIRRORS.length && (await r3.json()).f.length === j1.f.length);
// 7. After 7 days with a mirror up -> refreshed
const r4 = await handleOsm(req(BBOX), env, {}, { cache, fetch: flaky, now: () => t });
ok("stale entry refreshed when a mirror is back", r4.headers.get("X-Cache") === "REFRESH");
// 8. No cache, all down -> 502 no-store
const r5 = await handleOsm(req(BBOX), env, {}, { cache: new MemCache(), fetch: down, now: () => t });
ok("no data anywhere -> 502, not cached", r5.status === 502 && r5.headers.get("Cache-Control") === "no-store");
// 9. Upstream request shape
let seen = null;
await handleOsm(req("/api/osm?bbox=51.51,-0.13,51.512,-0.128"), env, {}, { cache: new MemCache(), fetch: async (u, o) => { seen = o; return new Response('{"elements":[]}'); }, now: () => t });
ok("POSTs an Overpass query for the snapped tile with a timeout signal", seen && seen.method === "POST" && seen.body.startsWith("data=") && seen.signal instanceof AbortSignal);
console.log(`\nWORKER SUMMARY ${pass} / ${pass + fail}`);
process.exit(fail ? 1 : 0);
