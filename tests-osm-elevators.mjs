// r14 Map Bot: realmParse grain-elevator name rule (node tests-osm-elevators.mjs). Pure parser test, no browser.
import fs from "node:fs";
const app = fs.readFileSync(new URL("./app.js", import.meta.url), "utf8");
const a = app.indexOf("const R5 = "), b = app.indexOf("function realmLoadCell");
const realmParse = new Function(app.slice(a, b) + "\nreturn realmParse;")();
const q = app.slice(app.indexOf("function realmQuery("), app.indexOf("function realmParse("));
let pass = 0, fail = 0;
const ok = (name, cond, got) => { if (cond) { pass++; console.log("PASS " + name); } else { fail++; console.log("FAIL " + name + " " + JSON.stringify(got)); } };
const sq = [[53.5, -113.5], [53.5, -113.4999], [53.5001, -113.4999], [53.5001, -113.5], [53.5, -113.5]].map(([lat, lon]) => ({ lat, lon }));
const way = (id, tags) => ({ type: "way", id, tags, geometry: sq });
const one = (els) => realmParse({ elements: els });
const byId = (fs, id) => fs.find((f) => f.id === id);
const isElev = (f) => !!f && f.t === "s" && f.k === "elevator" && f.h > 15;
// positives
let f = one([way(1, { building: "industrial", historic: "building", name: "Bellis Home Grain Company Elevator" })]);
ok("Bellis Home Grain Company Elevator (building=industrial, Lamont) -> elevator", isElev(byId(f, 1)), f);
f = one([way(2, { building: "yes", name: "Alberta Wheat Pool" })]); ok("'Alberta Wheat Pool' building -> elevator", isElev(byId(f, 2)), f);
f = one([way(3, { building: "yes", name: "Grain Elevator" })]); ok("'Grain Elevator' building -> elevator", isElev(byId(f, 3)), f);
f = one([way(4, { building: "yes", name: "Paterson Grain Elevators" })]); ok("plural 'Elevators' building -> elevator", isElev(byId(f, 4)), f);
f = one([way(5, { building: "yes", man_made: "silo", name: "Andrew Grain Elevator" })]); ok("named silo 'Andrew Grain Elevator' -> elevator tower (h 30)", isElev(byId(f, 5)) && byId(f, 5).h === 30, f);
f = one([way(6, { building: "yes", name: "Wheat Pool", height: "41" })]); ok("explicit height kept (41 m)", isElev(byId(f, 6)) && byId(f, 6).h === 41, f);
f = one([way(7, { building: "yes", man_made: "silo" }), way(8, { building: "warehouse" }), way(9, { building: "yes", office: "yes" }),
  { type: "relation", id: 8066990, tags: { type: "site", historic: "protected_building", name: "Alberta Wheat Pool Grain Elevator Site Complex" }, members: [{ type: "way", ref: 7, role: "" }, { type: "way", ref: 8, role: "" }, { type: "way", ref: 9, role: "" }] }]);
ok("Leduc site relation names its unnamed silo member -> elevator", isElev(byId(f, 7)) && /Wheat Pool/.test(byId(f, 7).n), f);
ok("site relation does not turn its warehouse member into an elevator", byId(f, 8) && byId(f, 8).t === "b" && byId(f, 8).b === "warehouse", byId(f, 8));
ok("site relation does not turn its office member into an elevator", byId(f, 9) && byId(f, 9).t === "b", byId(f, 9));
// negatives
f = one([way(10, { building: "yes", shop: "trade", name: "Elevator Repair Ltd" })]); ok("shop=* 'Elevator Repair Ltd' stays a building", byId(f, 10) && byId(f, 10).t === "b", f);
f = one([way(11, { building: "commercial", office: "company", name: "Wheat Pool Head Office" })]); ok("office=* 'Wheat Pool Head Office' stays a building", byId(f, 11) && byId(f, 11).t === "b", f);
f = one([way(12, { highway: "residential", name: "Elevator Road" })]); ok("non-building 'Elevator Road' stays a road", f.length === 1 && f[0].t === "r", f);
f = one([way(13, { leisure: "park", name: "Wheat Pool Park" })]); ok("non-building 'Wheat Pool Park' stays green", f.length === 1 && f[0].t === "g", f);
f = one([way(14, { building: "yes", name: "Elevation Fitness" })]); ok("'Elevation Fitness' not caught (word match)", byId(f, 14) && byId(f, 14).t === "b", f);
f = one([way(15, { building: "yes", man_made: "silo" })]); ok("unnamed silo stays a silo", byId(f, 15) && byId(f, 15).k === "silo", f);
f = one([way(16, { man_made: "storage_tank", name: "Elevator water tank" })]); ok("storage tank keeps k=silo", byId(f, 16) && byId(f, 16).k === "silo", f);
f = one([{ type: "relation", id: 77, tags: { shop: "trade", name: "Elevator Repair Ltd" }, members: [{ type: "way", ref: 17 }] }, way(17, { building: "yes", man_made: "silo" })]);
ok("shop relation passes no name", byId(f, 17) && byId(f, 17).k === "silo" && !byId(f, 17).n, f);
// query: name-only relation statement, no geometry for it
ok("realmQuery asks for elevator relations as ids only (out body)", /rel\["name"~"elevator\|wheat \?pool",i\]\$\{B\};out body qt;/.test(q), q.slice(-200));
console.log(`\n${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
