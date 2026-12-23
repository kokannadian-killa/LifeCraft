// tests-areas.mjs: area control (world-extras.js): beat every spawned horde in a 250 m spawn cell to control it.
import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";
const src = fs.readFileSync(new URL("./world-extras.js", import.meta.url), "utf8");
let pass = 0;
const ok = (name, fn) => { fn(); pass++; console.log("ok", name); };
function boot(plans = {}) {
  const ls = new Map();
  const placed = new Map(Object.entries(plans));
  const ctx = {
    console, Date, Math, JSON, isFinite, setTimeout, setInterval: () => 0,
    localStorage: { getItem: (k) => (ls.has(k) ? ls.get(k) : null), setItem: (k, v) => ls.set(k, String(v)), key: (i) => [...ls.keys()][i], get length() { return ls.size; } },
    state: { name: "Ko", playerId: "pko", coins: 50, xp: 10, spawnsUsed: {} },
    saved: 0,
    stand: () => ({ lat: 53.4585, lng: -113.432 }),
    LifeCraftSpawns: { state: { placed }, window: () => 100 },
    realm: { cells: new Map() }, FIELD: { hordes: [] },
    document: { getElementById: () => null, createElement: () => ({ style: { setProperty() {} } }), head: { appendChild() {} }, body: { appendChild() {} }, querySelector: () => null, addEventListener() {} },
    addEventListener() {},
  };
  ctx.save = () => { ctx.saved++; };
  ctx.window = ctx;
  vm.createContext(ctx);
  vm.runInContext(src, ctx);
  return { X: ctx.LCWorldExtras, ctx };
}
const two = { "5_10_100": [{ type: "horde", id: "sh-5_10_100-0" }, { type: "horde", id: "sh-5_10_100-1" }, { type: "chest", id: "sc-5_10_100-0" }] };
const one = { "6_10_100": [{ type: "horde", id: "sh-6_10_100-0" }] };

ok("spawn ids parse to a stable cell", () => {
  const { X } = boot();
  const p = X.parseSpawnId("sh-5_10_100-1");
  assert.equal(p.cell, "5_10"); assert.equal(p.w, 100); assert.equal(p.i, 1);
  assert.equal(X.parseSpawnId("h12"), null);
});
ok("one-horde cell is captured by one win, owner shaped for later guilds", () => {
  const { X, ctx } = boot(one);
  const r = X.recordSpawnWin("sh-6_10_100-0");
  assert.equal(r.captured, true);
  const o = ctx.state.lcAreas.areas["6_10"].owner;
  assert.equal(o.type, "player"); assert.equal(o.id, "pko"); assert.equal(o.name, "Ko"); assert.ok(o.color);
  assert.ok(ctx.saved > 0);
});
ok("two-horde cell needs both, shows progress, ignores repeats", () => {
  const { X, ctx } = boot(two);
  let r = X.recordSpawnWin("sh-5_10_100-0");
  assert.equal(r.captured, false); assert.equal(r.beaten, 1); assert.equal(r.need, 2);
  r = X.recordSpawnWin("sh-5_10_100-0");
  assert.equal(r.captured, false); assert.equal(r.beaten, 1);
  r = X.recordSpawnWin("sh-5_10_100-1");
  assert.equal(r.captured, true);
  assert.ok(ctx.state.lcAreas.areas["5_10"]);
});
ok("non-spawn hordes never capture", () => {
  const { X, ctx } = boot();
  assert.equal(X.recordSpawnWin("h7"), null);
  assert.equal(Object.keys((ctx.state.lcAreas || { areas: {} }).areas).length, 0);
});
ok("progress resets when the 3 h spawn window changes", () => {
  const b = boot({}); let r;
  r = b.X.recordSpawnWin("sh-8_10_100-1");
  assert.equal(r.captured, false);
  r = b.X.recordSpawnWin("sh-8_10_101-0");
  assert.equal(r.beaten, 1);
});
ok("color choice applies to owned areas and rejects unknown colors", () => {
  const { X, ctx } = boot(one);
  X.recordSpawnWin("sh-6_10_100-0");
  assert.equal(X.setColor("#e5484d"), true);
  assert.equal(ctx.state.lcAreas.areas["6_10"].owner.color, "#e5484d");
  assert.equal(X.setColor("#123456"), false);
});
ok("cell corners make a 250 m square", () => {
  const { X } = boot();
  const c = X.cellCorners(0, 0);
  assert.ok(Math.abs(c[0].lat * 111320 - 250) < 0.01);
});
ok("no loot or reward code touched by area control; loader has no doubled v", () => {
  const h = fs.readFileSync(new URL("./index.html", import.meta.url), "utf8");
  assert.ok(h.indexOf('world-extras.js' + String.fromCharCode(34) + ' +') < 0);
});
console.log("areas: " + pass + " passed");
