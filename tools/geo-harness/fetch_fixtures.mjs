// Fill missing z15 cells (3x3 around each spot) into fixtures/world/ as raw Overpass JSON (what /api/osm passes through).
// Retries across mirrors, 5 s between requests. Run from /workspace/lifecraft: node tools/geo-harness/fetch_fixtures.mjs
import fs from "fs";
import { realmQuery, realmCellBox, MIRRORS } from "../../web/_worker.js";
const SPOTS = JSON.parse(fs.readFileSync(new URL("./spots.json", import.meta.url)));
const DIRS = ["fixtures/world", "fixtures/cells", "web/assets/osm"];
const tile = (lat, lng) => { const n = 2 ** 15, s = Math.sin(lat * Math.PI / 180); return [Math.floor((lng + 180) / 360 * n), Math.floor((0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * n)]; };
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
let missing = 0;
for (const [name, s] of Object.entries(SPOTS)) {
  // cells overlapping the 650 m spawn box (LifeCraftMap.coverage on mapbot 14e8132)
  const R = 650, dLat = R / 111320, dLng = R / (111320 * Math.cos(s.lat * Math.PI / 180));
  const [x0, y0] = tile(s.lat + dLat, s.lng - dLng), [x1, y1] = tile(s.lat - dLat, s.lng + dLng);
  for (let cx0 = x0; cx0 <= x1; cx0++) for (let cy0 = y0; cy0 <= y1; cy0++) {
    const cx = cx0, cy = cy0, dx = 0, dy = 0;
    const f = `15_${cx}_${cy}.json`;
    if (DIRS.some(d => fs.existsSync(`${d}/${f}`))) continue;
    let ok = false;
    for (let t = 0; t < 8 && !ok; t++) {
      const u = MIRRORS[t % MIRRORS.length];
      try {
        const r = await fetch(u, { method: "POST", body: "data=" + encodeURIComponent(realmQuery(realmCellBox(cx + dx, cy + dy))), headers: { "Content-Type": "application/x-www-form-urlencoded", "User-Agent": "LifeCraft-dev-tests/1.0" }, signal: AbortSignal.timeout(120000) });
        const txt = await r.text();
        if (r.ok && txt.startsWith("{") && txt.includes('"elements"') && !/runtime error/.test(txt.slice(-600))) { fs.writeFileSync(`fixtures/world/${f}`, txt); console.log(name, f, txt.length); ok = true; }
        else console.log("fail", name, f, u, r.status);
      } catch (e) { console.log("err", name, f, u, e.name); }
      await sleep(ok ? 5000 : 5000 * (t + 1));
    }
    if (!ok) missing++;
  }
}
console.log("ALLDONE missing=" + missing);
