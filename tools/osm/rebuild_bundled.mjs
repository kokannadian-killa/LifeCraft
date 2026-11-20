// r11: rebuild the bundled default-area cells (assets/osm/<z>_<x>_<y>.json, listed in assets/osm/index.json) from raw
// Overpass fixtures with the client's own realmParse (extracted from app.js), so bundled cells carry the same tags as
// live proxy cells: id, b (building), am (amenity), mm (man_made), lv, h ... (buildings25d maps mills / pubs / towers from them).
// Usage: node tools/osm/rebuild_bundled.mjs OUTDIR [FIXTURE_DIR ...]   (default fixtures: ../fixtures/{r14,mapbot,world,cells}; r14 = refetched with the elevator-relation query, wins)
import fs from "node:fs"; import path from "node:path";
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), "../..");
const out = process.argv[2]; if (!out) { console.error("usage: rebuild_bundled.mjs OUTDIR [fixture dirs]"); process.exit(2); }
const fx = process.argv.length > 3 ? process.argv.slice(3) : ["r14", "mapbot", "world", "cells"].map((d) => path.join(root, "fixtures", d));
const app = fs.readFileSync(path.join(root, "app.js"), "utf8");
const a = app.indexOf("const R5 = "), b = app.indexOf("function realmLoadCell");
if (a < 0 || b < a) throw new Error("realmParse not found in app.js");
const realmParse = new Function(app.slice(a, b) + "\nreturn realmParse;")();
const idx = JSON.parse(fs.readFileSync(path.join(root, "assets/osm/index.json"), "utf8"));
fs.mkdirSync(out, { recursive: true });
let tot = 0, n = 0, miss = [];
for (const id of idx) {
  const name = id.replace(/\//g, "_") + ".json"; const src = fx.map((d) => path.join(d, name)).find((p) => fs.existsSync(p));
  if (!src) { miss.push(id); continue; }
  const raw = JSON.parse(fs.readFileSync(src, "utf8")); if (!Array.isArray(raw.elements)) { miss.push(id + " (not raw)"); continue; }
  const body = JSON.stringify({ v: 2, cell: id, f: realmParse(raw) });
  fs.writeFileSync(path.join(out, name), body); tot += body.length; n++;
}
console.log(JSON.stringify({ cells: n, bytes: tot, missing: miss }));
