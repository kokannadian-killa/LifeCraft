// node tools/test-typeof.mjs: buildings25d typeOf() picks the five buildings_v2 kinds (deterministically) for live
// Overpass-style features and for the bundled assets/osm tiles (no id / b / am / mm). Stubs three + sprites25d.
import fs from "fs"; import path from "path"; import os from "os";
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const src = fs.readFileSync(path.join(root, "buildings25d.js"), "utf8")
  .replace("./vendor/three.module.min.js", "file://" + path.join(root, "vendor/three.module.min.js"))
  .replace(/^import \{ peek, manifest, manifestJSON[^\n]*$/m, "const peek = () => null, manifest = () => Promise.resolve(), manifestJSON = () => null, SPR = { phone: true };");
globalThis.window = {}; globalThis.setInterval = () => 0;
const tmp = path.join(os.tmpdir(), "bb25-typeof-" + process.pid + ".mjs"); fs.writeFileSync(tmp, src);
const M = await import(tmp); fs.unlinkSync(tmp);
const man = JSON.parse(fs.readFileSync(path.join(root, "assets/sprites/manifest.json"), "utf8")).entries;
for (const k of Object.keys(man)) { const m = /^buildings\/(.+?)(_ruin)?_([nmw]|[a-z])$/.exec(k); if (!m) continue; const K = M.KINDS[m[1]] || (M.KINDS[m[1]] = { base: [], ruin: [] }); K[m[2] ? "ruin" : "base"].push(k.slice(10)); }
const V2 = ["collapsed_chapel", "burned_tavern", "sagging_watchtower", "rotted_mill", "plague_house"];
let fail = 0; const ok = (c, m) => { console.log((c ? "PASS " : "FAIL ") + m); if (!c) fail++; };
ok(V2.every(M.has), "manifest indexes all five v2 kinds: " + V2.filter(M.has).join(","));
const cnt = (fs_) => { const c = {}; for (const [f, A] of fs_) { const t = M.typeOf(f, A); c[t] = (c[t] || 0) + 1; } return c; };
const N = 400, mk = (o, i) => ({ t: "b", id: 1000 + i * 37, c: [[53.5 + i * 1e-4, -113.5]], ...o });
const live = cnt([
  ...Array.from({ length: N }, (_, i) => [mk({ b: "yes", mm: "windmill" }, i), 120]),
  ...Array.from({ length: N }, (_, i) => [mk({ b: "yes", am: "pub" }, i), 200]),
  ...Array.from({ length: N }, (_, i) => [mk({ b: "tower" }, i), 40]),
  ...Array.from({ length: N }, (_, i) => [mk({ b: "church", k: "chapel" }, i), 300]),
  ...Array.from({ length: N }, (_, i) => [mk({ b: "house", ab: 1 }, i), 150]),
  ...Array.from({ length: N * 4 }, (_, i) => [mk({ b: "house" }, i), 120]),
]);
console.log("live-style counts", live);
for (const k of V2) ok((live[k] || 0) > 0, "live features pick " + k + " (" + (live[k] || 0) + ")");
const LM = ["ruined_gatehouse", "collapsed_church", "tithe_barn", "gallows_square", "bell_tower", "burned_manor"];
const lm = cnt([
  ...Array.from({ length: N }, (_, i) => [mk({ b: "yes", n: i % 4 ? "Fort Edmonton Gate" : "" }, i), 300]),
  ...Array.from({ length: N }, (_, i) => [mk({ b: "church", k: "chapel" }, i), 600]),
  ...Array.from({ length: N }, (_, i) => [mk({ b: "barn", k: "barn" }, i), 400]),
  ...Array.from({ length: N }, (_, i) => [mk({ b: "civic", am: "townhall" }, i), 500]),
  ...Array.from({ length: N }, (_, i) => [mk({ b: "detached" }, i), 260]),
]);
console.log("landmark counts", lm);
ok(LM.every(M.has), "manifest indexes all six landmarks");
for (const k of LM) ok((lm[k] || 0) > 0, "suitable features reach landmark " + k + " (" + (lm[k] || 0) + ")");
ok((live.house || 0) > 0 && LM.every((k) => !live[k] || k === "bell_tower" || k === "collapsed_church" || k === "burned_manor"), "landmarks stay off ordinary small houses / pubs / mills");
const again = cnt([[mk({ b: "yes", am: "pub" }, 3), 200], [mk({ b: "yes", am: "pub" }, 3), 200]]);
ok(Object.values(again).length === 1, "deterministic per OSM id");
// bundled tiles
const dir = path.join(root, "assets/osm"), bund = [];
const area = (c) => { let a = 0; const k = 111320, kx = k * Math.cos(c[0][0] * Math.PI / 180); for (let i = 0, j = c.length - 1; i < c.length; j = i++) a += (c[j][1] * kx) * (c[i][0] * k) - (c[i][1] * kx) * (c[j][0] * k); return Math.abs(a / 2); };
for (const f of fs.readdirSync(dir)) if (/^\d+_\d+_\d+\.json$/.test(f)) for (const x of JSON.parse(fs.readFileSync(path.join(dir, f))).f || []) if (x.t === "b" && x.c && x.c.length > 2) bund.push([x, area(x.c)]);
const bc = cnt(bund); console.log("bundled tiles (" + bund.length + " buildings)", bc);
ok(Object.keys(bc).filter((k) => !V2.includes(k)).length > 3, "bundled tiles get varied types (seed from coordinates, not one constant)");
const lmB = LM.reduce((a, k) => a + (bc[k] || 0), 0); ok(lmB < bund.length * 0.01, "landmarks rare on the bundled tiles (" + lmB + " of " + bund.length + ")");
ok((bc.plague_house || 0) + (bc.collapsed_chapel || 0) > 0, "bundled tiles reach a v2 kind (plague_house " + (bc.plague_house || 0) + ", collapsed_chapel " + (bc.collapsed_chapel || 0) + ")");
console.log(fail ? fail + " FAIL" : "typeOf: all pass"); process.exit(fail ? 1 : 0);
