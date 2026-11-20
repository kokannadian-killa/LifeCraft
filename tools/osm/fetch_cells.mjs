// r12: fetch raw Overpass fixtures for realm cells with the client's own cell box + query (extracted from app.js), so
// rebuild_bundled.mjs can turn them into bundled assets/osm cells. Sequential, polite, skips cells already fetched.
// Usage: node tools/osm/fetch_cells.mjs OUTDIR lat,lng[,r] ...   (r = cell radius, default 1 -> 3x3 cells)
import fs from "node:fs"; import path from "node:path";
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), "../..");
const app = fs.readFileSync(path.join(root, "app.js"), "utf8");
const grab = (sig) => { const i = app.indexOf(sig); if (i < 0) throw new Error("missing " + sig); let d = 0, j = app.indexOf("{", i);
  for (let k = j; k < app.length; k++) { if (app[k] === "{") d++; else if (app[k] === "}" && --d === 0) return app.slice(i, k + 1); } };
const L = new Function("const REALM_Z = 15;\n" + ["function project(", "function unproject(", "function realmCellOf(", "function realmCellBox(", "function realmQuery("]
  .map(grab).join("\n") + "\nreturn { realmCellOf, realmCellBox, realmQuery };")();
const MIRRORS = ["https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"];
const [out, ...spots] = process.argv.slice(2); if (!out || !spots.length) { console.error("usage: fetch_cells.mjs OUTDIR lat,lng[,r] ..."); process.exit(2); }
fs.mkdirSync(out, { recursive: true });
const cells = new Set();
for (const s of spots) { const [lat, lng, r = 1] = s.split(",").map(Number); const [cx, cy] = L.realmCellOf(lat, lng);
  for (let dx = -r; dx <= r; dx++) for (let dy = -r; dy <= r; dy++) cells.add(`15/${cx + dx}/${cy + dy}`); }
for (const id of cells) {
  const [, cx, cy] = id.split("/").map(Number), file = path.join(out, id.replace(/\//g, "_") + ".json");
  if (fs.existsSync(file)) { console.log(id, "cached"); continue; }
  const body = "data=" + encodeURIComponent(L.realmQuery(L.realmCellBox(cx, cy))); let ok = false;
  for (const m of MIRRORS) { try {
    const r = await fetch(m, { method: "POST", body, headers: { "content-type": "application/x-www-form-urlencoded", "user-agent": "LifeCraft-MapBot/1.0 (bundled cell build)" }, signal: AbortSignal.timeout(120000) });
    const j = r.ok ? await r.json() : null; if (!j || !Array.isArray(j.elements) || j.remark && /runtime error|timed out/i.test(j.remark)) throw new Error("bad " + r.status);
    fs.writeFileSync(file, JSON.stringify(j)); console.log(id, j.elements.length, "elements via", new URL(m).host); ok = true; break;
  } catch (e) { console.log(id, new URL(m).host, String(e.message || e).slice(0, 80)); } }
  if (!ok) console.log(id, "FAILED"); await new Promise((r) => setTimeout(r, 1500));
}
