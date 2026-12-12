// J1: armoury sort caches each power delta once and repaints only the backpack grid.
// Node, no browser. LCBattle here is the same gearBonus / equippedRolls math battle.js uses,
// so effective() runs the real formula without loading battle.js (DOM, timers).
import fs from "node:fs";
import vm from "node:vm";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const CombatSim = require("./combat-sim.js");
const LifeCraftEngine = require("./engine.js");

let pass = 0, fail = 0;
const ok = (name, cond, info = "") => {
  cond ? pass++ : fail++;
  console.log((cond ? "PASS " : "FAIL ") + name + (info ? "  " + info : ""));
};

function atkCurve(L) { return CombatSim.atkCurve(L); }
function defCurve(L) { return CombatSim.defCurve(L); }
function battleStats(pl, sk, foe) { return CombatSim.battleStats(pl, sk, foe); }
const HORDE_CONFIG = {
  critChance: 0.12, youHpBase: 60.7, youHpPerLvl: 13.8,
  gear: { atkLow: 0.15, atkHigh: 1.15, atkPow: 1.3, defLow: 0.08, defHigh: 0.30, capOver: 1.05 },
  loot: { caps: { crit: 0.15, dodge: 0.10, hpFrac: 0.5 } }
};
function equippedRolls(user) {
  const out = { atk: 0, ward: 0, crit: 0, hp: 0, dodge: 0 };
  if (!user) return out;
  const eq = user.equipped || {}, add = (rs) => (rs || []).forEach((r) => { if (out[r.k] !== undefined) out[r.k] += r.v; });
  for (const [slot, id] of Object.entries(eq)) {
    const t = (user.trinkets || []).find((p) => p.slot === slot && (p.id || p.baseItemID) === id);
    const copy = user.gearEquip && user.gearItems && user.gearItems[user.gearEquip[slot]];
    if (t) add(t.rolls); else if (copy && copy.baseItemID === id) add(copy.rolls); else if (user.gearRolls && user.gearRolls[id]) add(user.gearRolls[id].rolls);
  }
  for (const id of user.runes || []) {
    const c = user.gearEquip && user.gearItems && user.gearItems[user.gearEquip["rune:" + id]];
    if (c) add(c.rolls); else if (user.gearRolls && user.gearRolls[id]) add(user.gearRolls[id].rolls);
  }
  return out;
}
function gearBonus(user) {
  const G = HORDE_CONFIG.gear, out = { atk: 0, def: 0, main: 0, ward: 0, crit: 0, hp: 0, dodge: 0 };
  if (!user) return out;
  const st = (LifeCraftEngine.totals(user) || {}).stats || {};
  const cls = (LifeCraftEngine.CLASSES || {})[user.className];
  const L = Math.max(1, user.level || 1);
  out.main = (cls && st[cls.stat]) || 0; out.ward = st.Ward || 0;
  const ar = out.main / (5.7 * (1 + L / 8)), wr = out.ward / (1 + L / 25);
  out.atk = Math.min(atkCurve(L) * G.capOver, Math.max(0, atkCurve(L) * ar));
  out.def = Math.min(defCurve(L) * G.capOver, Math.max(0, defCurve(L) * Math.min(1, wr)));
  const R = equippedRolls(user), K = HORDE_CONFIG.loot.caps;
  out.atk = Math.min(atkCurve(L) * G.capOver, out.atk + R.atk / 100);
  out.def = Math.min(defCurve(L) * G.capOver, out.def + defCurve(L) * R.ward / (1 + L / 25) / 4);
  out.crit = Math.min(K.crit, R.crit / 100); out.dodge = Math.min(K.dodge, R.dodge / 100);
  out.hp = Math.round(Math.min(R.hp, (HORDE_CONFIG.youHpBase + L * HORDE_CONFIG.youHpPerLvl) * K.hpFrac));
  return out;
}

const listeners = {};
const grid = { innerHTML: "", parentElement: { querySelector() { return null; }, insertAdjacentHTML() {} } };
const doll = { marker: "doll-stays" };
let renders = 0;
const document = {
  addEventListener(type, fn) { (listeners[type] = listeners[type] || []).push(fn); },
  removeEventListener() {},
  getElementById() { return null; },
  querySelector(sel) { return sel === "[data-gi-root] [data-gi-bag]" ? grid : null; },
  querySelectorAll() { return []; },
  createElement() {
    return { id: "", rel: "", href: "", style: {}, classList: { add() {}, remove() {}, toggle() {} }, setAttribute() {}, appendChild() {}, addEventListener() {} };
  },
  body: { appendChild() {}, classList: { add() {}, remove() {} } },
  head: { appendChild() {} },
  scripts: [],
  currentScript: null
};
const window = {
  document, LifeCraftEngine, CombatSim,
  LCBattle: { gearBonus, equippedRolls, battleStats, HORDE_CONFIG },
  addEventListener() {},
  matchMedia() { return { matches: false }; },
  performance: { now: () => performance.now() },
  innerWidth: 1280, innerHeight: 720,
  requestAnimationFrame() { return 1; },
  cancelAnimationFrame() {}
};
window.window = window;

const state = {
  name: "Sort", level: 40, className: "Barbarian", skills: ["roots"], xp: 0, coins: 0,
  equipped: {}, gearEquip: {}, gearItems: {}, owned: ["rune-light"], trinkets: [
    { id: "ring-test", name: "Test Ring", slot: "ring", class: "Any", img: "assets/ring.jpg", rarity: "Rare", ilvl: 8, stats: { Might: 1 }, rolls: [{ k: "atk", v: 4 }] }
  ],
  runes: [], questItems: [], gearRolls: {}
};
const sandbox = {
  window, document, LifeCraftEngine, CombatSim, console, state,
  LCBattle: window.LCBattle,
  localStorage: { getItem() { return null; }, setItem() {} },
  setInterval() { return 0; }, setTimeout() { return 0; }, clearInterval() {}, clearTimeout() {},
  requestAnimationFrame() { return 1; }, cancelAnimationFrame() {},
  performance: { now: () => performance.now() },
  navigator: { vibrate() {} },
  getComputedStyle() { return { overflowY: "visible" }; },
  render() { renders++; },
  save() {}, toast() {},
  esc(s) { return String(s == null ? "" : s); },
  rarityCls(r) { return "lc-rarity-" + String(r || "common").toLowerCase(); },
  portrait() { return ""; }, deferSrc() { return ""; },
  viewArmory() { return "<div class=\"legacy-catalog\">legacy</div>"; }
};
sandbox.globalThis = sandbox;
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(new URL("./gearui.js", import.meta.url), "utf8"), sandbox, { filename: "gearui.js" });
const LC = window.LCGear;

const base = LifeCraftEngine.GEAR.filter((g) => g.class === "Barbarian" && g.slot);
for (let i = 0; i < 200; i++) {
  const g = base[i % base.length];
  const uid = "u" + i;
  state.gearItems[uid] = {
    uniqueItemID: uid, baseItemID: g.id, name: g.name + " " + i, slot: g.slot, kind: g.kind || "armor",
    img: g.img, rarity: ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"][i % 6],
    ilvl: g.level, rolls: [{ k: "atk", v: 1 + (i % 9) }, { k: "hp", v: i % 6 }], lines: [], at: i * 10
  };
}

function fireSort(mode) {
  const target = { value: mode, matches: (s) => s === "[data-gi-sort]" };
  for (const fn of listeners.change || []) fn({ target });
}
function cellKeys(html) { return [...html.matchAll(/data-gi="([^"]+)"/g)].map((m) => m[1]); }

const beforeEquip = JSON.stringify(state.equipped);
const beforeGE = JSON.stringify(state.gearEquip);
const beforeRunes = JSON.stringify(state.runes);
const gearItemsRef = state.gearItems;
const rendersBefore = renders;

const times = [];
for (const mode of ["power", "rarity", "slot", "new", "power"]) {
  const t0 = performance.now();
  fireSort(mode);
  times.push(performance.now() - t0);
}
ok("sorting 200 items stays under 50 ms", times.every((t) => t < 50), times.map((t) => t.toFixed(2)).join(" ms, ") + " ms");
ok("sort repaints the grid only", renders === rendersBefore, "render() calls " + renders);
ok("grid html is cells, not the whole armoury", grid.innerHTML.includes("gi-cell") && !grid.innerHTML.includes("gi-doll") && !grid.innerHTML.includes("legacy-catalog") && doll.marker === "doll-stays");

const bag = LC.items().filter((i) => !i.worn);
ok("backpack holds 200 copies plus jewel and rune", bag.length === 202, "bag " + bag.length);
let mismatch = 0;
for (const it of bag) if (LC.powerDelta(it.key) !== LC.compare(it).diff.power) mismatch++;
ok("cached power delta matches compare()", mismatch === 0, mismatch ? mismatch + " mismatches" : "");

const byKey = Object.fromEntries(bag.map((it) => [it.key, it]));
const shown = cellKeys(grid.innerHTML).map((k) => byKey[k]).filter(Boolean);
const powerCmp = (a, b) => (b.tooHigh - a.tooHigh) || (LC.powerDelta(b.key) - LC.powerDelta(a.key));
const expect = bag.slice().sort(powerCmp);
ok("power sort order matches cached deltas", shown.map((i) => i.key).join() === expect.map((i) => i.key).join(), "shown " + shown.length);
ok("power sort keeps the existing order (above-level, then best upgrade)", shown.findIndex((i) => i.tooHigh) === 0 && shown.findIndex((i) => !i.tooHigh) > 0);

const sample = bag.find((i) => i.kind === "armor" && !i.tooHigh);
const next = LC.wearOn(state, sample);
ok("wearOn copies equipped fields only", next.equipped !== state.equipped && next.gearEquip !== state.gearEquip && next.runes !== state.runes && next.gearItems === gearItemsRef);
ok("wearOn leaves the save untouched", JSON.stringify(state.equipped) === beforeEquip && JSON.stringify(state.gearEquip) === beforeGE && JSON.stringify(state.runes) === beforeRunes);
ok("wearOn equips the piece on the copy", next.equipped[sample.slot] === sample.id && next.gearEquip[sample.slot] === sample.uid);

const jewel = bag.find((i) => i.kind === "jewel");
const wornJewel = LC.wearOn(state, jewel);
ok("wearOn jewel writes only that slot", wornJewel.equipped.ring === jewel.id && state.equipped.ring == null);

const rune = bag.find((i) => i.kind === "rune");
const wornRune = LC.wearOn(state, rune);
ok("wearOn rune does not splice the save", wornRune.runes.includes(rune.id) && state.runes.length === 0 && wornRune.runes !== state.runes);

console.log(pass + "/" + (pass + fail) + " passed");
if (fail) process.exit(1);
