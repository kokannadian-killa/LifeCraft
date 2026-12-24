// tests-world-extras.mjs: campfire cooking, traveling merchant, territory marks (world-extras.js).
import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";

const src = fs.readFileSync(new URL("./world-extras.js", import.meta.url), "utf8");
let pass = 0;
const ok = (name, fn) => { fn(); pass++; console.log("ok", name); };

function boot(opts = {}) {
  const ls = new Map(Object.entries(opts.ls || {}));
  const listeners = {};
  const ctx = {
    console, Date, Math, JSON, isFinite, setTimeout, setInterval: () => 0,
    localStorage: { getItem: (k) => (ls.has(k) ? ls.get(k) : null), setItem: (k, v) => ls.set(k, String(v)), key: (i) => [...ls.keys()][i], get length() { return ls.size; } },
    state: opts.state || { coins: 100, xp: 0, karma: 0, potions: { heal: 2, fury: 1 }, battleStats: { wins: 0, byHorde: {} } },
    stand: () => ({ lat: 53.4585, lng: -113.432 }),
    meters: (a, b) => { const dy = (b.lat - a.lat) * 111320, dx = (b.lng - a.lng) * 111320 * Math.cos(a.lat * Math.PI / 180); return Math.hypot(dx, dy); },
    realm: { cells: new Map([["c", { status: "ok", feats: opts.feats || [] }]]) },
    FIELD: { hordes: [] },
    document: { getElementById: () => null, createElement: () => ({ style: {}, remove() {} }), head: { appendChild() {} }, body: { appendChild() {} }, querySelector: () => null, addEventListener: (n, f) => { (listeners[n] ||= []).push(f); } },
    addEventListener: (n, f) => { (listeners[n] ||= []).push(f); },
  };
  ctx.window = ctx;
  vm.createContext(ctx);
  vm.runInContext(src, ctx);
  return { X: ctx.LCWorldExtras, ctx, ls };
}
const sq = (lat, lng, d = 0.0004) => [[lat - d, lng - d], [lat - d, lng + d], [lat + d, lng + d], [lat + d, lng - d]];
const feats = [
  { t: "g", k: "park", id: 1, n: "Mill Woods Park", c: sq(53.4590, -113.4320) },
  { t: "g", k: "park", id: 2, n: "", c: sq(53.4620, -113.4360) },
  { t: "g", k: "park", id: 3, n: "Centre Park", c: sq(53.4550, -113.4280) },
  { t: "b", k: "home", id: 4, n: "Private House", c: sq(53.4586, -113.4321) },
  { t: "b", k: "hall", id: 5, n: "Mill Woods Library", c: sq(53.4570, -113.4300) },
];

ok("parks come from park features only", () => {
  const { X } = boot({ feats });
  const p = X.parks();
  assert.equal(p.length, 3);
  assert.ok(p.every((x) => x.id.startsWith("park-")));
});
ok("landmarks are public named places, never homes", () => {
  const { X } = boot({ feats });
  const l = X.landmarks().map((x) => x.name);
  assert.ok(l.includes("Mill Woods Library") && l.includes("Mill Woods Park"));
  assert.ok(!l.includes("Private House"));
});
ok("merchant side follows meter stages: Good+ / Wicked-", () => {
  const { X } = boot();
  assert.equal(X.merchantSide(0), null);
  assert.equal(X.merchantSide(34), null);
  assert.equal(X.merchantSide(35), "good");
  assert.equal(X.merchantSide(-34), null);
  assert.equal(X.merchantSide(-35), "evil");
  assert.equal(X.merchantSide(-90), "evil");
});
ok("merchant spot is deterministic per day and moves across days", () => {
  const { X } = boot({ feats });
  const ps = X.parks(), from = { lat: 53.4585, lng: -113.432 };
  const a = X.merchantSpot("2026-12-23", ps, from), b = X.merchantSpot("2026-12-23", ps.slice().reverse(), from);
  assert.equal(a.id, b.id);
  const ids = new Set();
  for (let d = 1; d <= 28; d++) ids.add(X.merchantSpot("2026-12-" + d, ps, from).id);
  assert.ok(ids.size >= 2, "merchant should change parks over a month");
});
ok("territory: landmark claimed only when a beaten horde is within 250 m, capped", () => {
  const { X } = boot({ feats });
  const lms = X.landmarks();
  assert.equal(X.claimedLandmarks(lms, []).length, 0);
  const c = X.claimedLandmarks(lms, [{ lat: 53.4570, lng: -113.4300 }]).map((x) => x.name);
  assert.equal(c.join(","), "Mill Woods Library");
  const many = Array.from({ length: 40 }, (_, i) => ({ id: "lm-" + i, lat: 53.457, lng: -113.43 }));
  assert.equal(X.claimedLandmarks(many, [{ lat: 53.457, lng: -113.43 }]).length, X.CAP_MARKS);
  assert.equal(X.territorySide(-5), "evil");
  assert.equal(X.territorySide(0), "good");
});
ok("cooking uses one potion only on call and sets a short XP buff", () => {
  const { X, ctx, ls } = boot({ feats });
  assert.equal(ctx.state.potions.heal, 2);
  assert.equal(X.cook("heal"), true);
  assert.equal(ctx.state.potions.heal, 1);
  const d = JSON.parse(ls.get(X.KEY));
  assert.equal(d.buff.kind, "xp");
  assert.ok(d.buff.until > Date.now());
  ctx.state.potions.heal = 0;
  assert.equal(X.cook("heal"), false);
});
ok("buff adds 10% of battle XP, never removes anything", () => {
  const { X, ctx } = boot({ feats });
  X.cook("fury");
  ctx.state.xp = 100;
  X.bonus(50, 20);
  assert.equal(ctx.state.xp, 105);
  assert.equal(ctx.state.coins, 100);
});
ok("buying needs gold and the matching karma side", () => {
  const { X, ctx } = boot({ feats, state: { coins: 30, karma: 50, potions: {} } });
  assert.equal(X.buy("sun-charm"), true);
  assert.equal(ctx.state.coins, 5);
  assert.equal(X.buy("dawn-lantern"), false);
  assert.equal(ctx.state.coins, 5);
  ctx.state.karma = 0; ctx.state.coins = 500;
  assert.equal(X.buy("sun-charm"), false);
  assert.equal(ctx.state.coins, 500);
});
ok("index.html loads world-extras lazily", () => {
  const h = fs.readFileSync(new URL("./index.html", import.meta.url), "utf8");
  assert.ok(h.includes("world-extras.js"));
  assert.ok(!/<script[^>]+src="world-extras\.js/.test(h));
});
ok("area controls have accessible names and 48 px targets", () => {
  const compact = src.replace(/\s+/g, "");
  assert.ok(src.includes('setAttribute("aria-label", "Your territory color")'));
  assert.ok(/\.lcx-area-btn\{[^}]*width:48px;height:48px/.test(compact));
  assert.ok(/\.lcx-swatchesbutton\{[^}]*width:48px;height:48px/.test(compact));
  assert.ok(src.includes('p.name + " territory color"'));
  assert.ok(src.includes('aria-label="\' + lab + \'"'));
  const { X } = boot();
  assert.equal(X.PALETTE.length, 6);
  assert.ok(X.PALETTE.every((p) => p.name && p.hex));
});
console.log("world-extras: " + pass + " passed");
