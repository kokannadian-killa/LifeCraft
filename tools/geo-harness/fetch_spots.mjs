// One Overpass request per spot: query the union bbox of all z15 cells the 650 m coverage needs, then split
// the answer into per-cell files (raw Overpass JSON, same format as fixtures/world/15_x_y.json). A way goes to
// every cell its geometry bbox overlaps (close to Overpass's own bbox semantics); nodes go to their cell.
// Only cells that are missing are written. Polite: one request at a time, 6 s gap, backoff on errors.
// Run from /workspace/lifecraft: node tools/geo-harness/fetch_spots.mjs [prefix]
import fs from "fs";
import { realmQuery, realmCellBox, MIRRORS } from "../../web/_worker.js";
const SPOTS = JSON.parse(fs.readFileSync(new URL("./spots.json", import.meta.url)));
const DIRS = ["fixtures/world", "fixtures/cells", "web/assets/osm"];
const tile = (lat, lng) => { const n = 2 ** 15, s = Math.sin(lat * Math.PI / 180); return [Math.floor((lng + 180) / 360 * n), Math.floor((0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * n)]; };
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const pref = process.argv[2] || "";
let failed = [];
for (const [name, s] of Object.entries(SPOTS)) {
  if (!name.startsWith(pref)) continue;
  if (process.env.ONLY && !process.env.ONLY.split(",").includes(name)) continue;
  const R = 650, dLat = R / 111320, dLng = R / (111320 * Math.cos(s.lat * Math.PI / 180));
  const [x0, y0] = tile(s.lat + dLat, s.lng - dLng), [x1, y1] = tile(s.lat - dLat, s.lng + dLng);
  const cells = []; for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) cells.push([x, y]);
  const miss = cells.filter(([x, y]) => !DIRS.some(d => fs.existsSync(`${d}/15_${x}_${y}.json`)));
  if (!miss.length) continue;
  const a = realmCellBox(x0, y0), b = realmCellBox(x1, y1), bb = { s: b.s, w: a.w, n: a.n, e: b.e };
  let ok = false;
  for (let t = 0; t < 4 && !ok; t++) {
    const ORDER = [2, 1, 0, 3, 4].map((i) => MIRRORS[i]); const u = ORDER[t % ORDER.length]; // kumi + mail.ru answer most often
    try {
      const r = await fetch(u, { method: "POST", body: "data=" + encodeURIComponent(realmQuery(bb).replace("[timeout:60]", "[timeout:120]")), headers: { "Content-Type": "application/x-www-form-urlencoded", "User-Agent": "LifeCraft-dev-tests/1.0" }, signal: AbortSignal.timeout(150000) });
      const txt = await r.text();
      if (!(r.ok && txt.startsWith("{") && txt.includes('"elements"') && !/runtime error/.test(txt.slice(-600)))) { console.log("fail", name, u, r.status); await sleep(6000 * (t + 1)); continue; }
      const j = JSON.parse(txt), { elements, ...head } = j;
      for (const [x, y] of miss) {
        const c = realmCellBox(x, y);
        const els = elements.filter(e => { const g = e.geometry || (e.lat != null ? [{ lat: e.lat, lon: e.lon }] : null); if (!g) return false;
          let s1 = 90, n1 = -90, w1 = 180, e1 = -180; for (const p of g) { if (!p) continue; s1 = Math.min(s1, p.lat); n1 = Math.max(n1, p.lat); w1 = Math.min(w1, p.lon); e1 = Math.max(e1, p.lon); }
          return n1 >= c.s && s1 <= c.n && e1 >= c.w && w1 <= c.e; });
        fs.writeFileSync(`fixtures/world/15_${x}_${y}.json`, JSON.stringify({ ...head, lifecraft_split: `${name} bbox ${x0}-${x1}/${y0}-${y1}`, elements: els }));
      }
      console.log(name, `cells=${cells.length} written=${miss.length} elements=${elements.length} bytes=${txt.length}`); ok = true;
    } catch (e) { console.log("err", name, u, e.name); await sleep(6000 * (t + 1)); }
  }
  if (!ok) failed.push(name);
  await sleep(6000);
}
console.log("ALLDONE failed=" + JSON.stringify(failed));
