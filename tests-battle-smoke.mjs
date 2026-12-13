// Headless smoke: load battle.js with a tiny DOM stub, start a fight, strike, assert HP/log.
import fs from "node:fs";
import vm from "node:vm";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const CombatSim = require(path.join(root, "combat-sim.js"));

let pass = 0, fail = 0;
const ok = (name, cond, info = "") => { cond ? pass++ : fail++; console.log((cond ? "PASS " : "FAIL ") + name + (info ? "  " + info : "")); };

const modal = {
  hidden: true,
  innerHTML: "",
  childElementCount: 0,
  querySelector(sel) {
    if (sel === ".lc3d" || sel === ".cutscene.gate.lc3d") {
      return this.innerHTML.includes("lc3d") ? { querySelector: () => ({ textContent: "" }) } : null;
    }
    return null;
  }
};
const listeners = [];
const documentStub = {
  hidden: false,
  body: { appendChild() {}, classList: { add() {}, remove() {}, contains() { return false; } } },
  documentElement: { classList: { add() {}, remove() {} } },
  getElementById(id) { return id === "modal" ? modal : id === "lc-tut" ? { hidden: true } : null; },
  querySelector() { return null; },
  querySelectorAll() { return []; },
  createElement() {
    return { style: {}, classList: { add() {}, remove() {}, contains() { return false; } }, setAttribute() {}, addEventListener() {}, removeEventListener() {}, innerHTML: "", appendChild() {}, querySelector() { return null; }, dataset: {}, id: "", type: "" };
  },
  addEventListener(type, fn) { listeners.push([type, fn]); }
};
const store = {};
const ctx = {
  console,
  CombatSim,
  HORDE_CONFIG: undefined,
  state: { className: "Barbarian", gender: "male", level: 5, skills: [], hp: 80, coins: 10, potions: { heal: 1, fury: 0 }, claims: {}, battleStats: { wins: 0 }, battleTutorial: 1 },
  FIELD: { hordes: [{ id: "h1", name: "Ash Walkers", count: 4, img: "assets/horde-ash.png", level: 5, kind: "ash_walkers", hordeId: "ash_walkers", lat: 53.46, lng: -113.45 }], caches: [] },
  world: { gated: "" },
  geo: {},
  TREES: {},
  battle: null,
  document: documentStub,
  window: null,
  addEventListener(type, fn) { listeners.push([type, fn]); },
  dispatchEvent() { return true; },
  removeEventListener() {},
  location: { search: "", hostname: "localhost", href: "http://localhost/" },
  localStorage: { getItem(k) { return store[k] ?? null; }, setItem(k, v) { store[k] = String(v); }, removeItem(k) { delete store[k]; } },
  performance: { now: () => Date.now() },
  setTimeout, clearTimeout, setInterval, clearInterval,
  requestAnimationFrame: (fn) => setTimeout(fn, 16),
  navigator: {},
  CustomEvent: class CustomEvent { constructor(type, init) { this.type = type; this.detail = init && init.detail; } },
  MutationObserver: class { constructor() {} observe() {} disconnect() {} },
  Image: class { constructor() { this.onload = null; } set src(v) { this._src = v; } },
  LifeCraftEngine: { completeQuest() { return { success: false }; }, totals() { return {}; } },
  LifeCraftSound: { play() {}, music() {} },
  esc: (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])),
  charArt: () => "assets/char.png",
  fanfare() {},
  revealRitual() {},
  keepDrop() {},
  save() {},
  paintWorld() {},
  toast() {},
  stand: () => ({ lat: 53.46, lng: -113.45 }),
  meters: () => 5,
  markSeen() {},
  loadArtManifest() {},
  tutorialSeen: () => true,
  openTutorial() {},
  lcSound() {},
  guardCombatMusic() {}
};
ctx.window = ctx;
ctx.globalThis = ctx;
ctx.self = ctx;
ctx.window.addEventListener = ctx.addEventListener;
ctx.window.dispatchEvent = ctx.dispatchEvent;
ctx.window.removeEventListener = ctx.removeEventListener;

vm.runInNewContext(fs.readFileSync(path.join(root, "battle.js"), "utf8") + "\n;this.__getBattle = function () { return battle; }; this.__setBattle = function (b) { battle = b; };", ctx, { filename: "battle.js" });

if (ctx.LCBattle && ctx.LCBattle.HORDE_CONFIG) ctx.LCBattle.HORDE_CONFIG.idleMs = 1e9;
ok("LCBattle exports HORDE_CONFIG", !!(ctx.LCBattle && ctx.LCBattle.HORDE_CONFIG));
ok("HORDE_CONFIG.triggerRange is 10 m", ctx.LCBattle.HORDE_CONFIG.triggerRange === 10);
ok("LCBattle exports requestBattle", typeof ctx.LCBattle.requestBattle === "function");
ok("newBattle inits busy/queued", ctx.LCBattle.newBattle(ctx.FIELD.hordes[0], 5, 0).busy === false);

let openErr = null;
try {
  const fight0 = ctx.LCBattle.newBattle(ctx.FIELD.hordes[0], ctx.state.level, 0);
  fight0.log = fight0.creature.name + " leads. Strike first.";
  ctx.__setBattle(fight0);
  ctx.paintBattle();
} catch (e) { openErr = e; }
ok("start + paintBattle does not throw", !openErr, openErr && (openErr.stack || String(openErr)));
const fight = ctx.__getBattle && ctx.__getBattle();
ok("battle object exists after start", !!(fight && fight.youMax), fight && typeof fight);
const you0 = fight && fight.you, foe0 = fight && fight.foe, log0 = fight && fight.log;
ok("paintBattle opens modal with strike control", modal.hidden === false && /data-act="strike"/.test(modal.innerHTML));
ok("paintBattle shows HP", !!(fight && modal.innerHTML.includes(String(you0)) && modal.innerHTML.includes("data-you-hp")));

let threw = null;
try { ctx.battleAct("strike"); } catch (e) { threw = e; }
ok("battleAct(strike) does not throw", !threw, threw && (threw.stack || String(threw)));
ok("first strike marks playerAttacked", !!(fight && fight.playerAttacked));
ok("foe HP dropped after strike", !!(fight && fight.foe < foe0), fight && ("foe " + fight.foe + " from " + foe0));
ok("log updated after strike", !!(fight && fight.log && fight.log !== log0), fight && fight.log);
ok("second paint after strike has damage/log", /You land a blow|CRITICAL/.test(modal.innerHTML) || /data-you-hp/.test(modal.innerHTML));

if (ctx.LCBattle && ctx.LCBattle.HORDE_CONFIG) ctx.LCBattle.HORDE_CONFIG.idleMs = 1e9;
if (typeof ctx.initHordes === "function") ctx.initHordes.done = true;
const toasts = [];
ctx.toast = (t) => toasts.push(String(t));
ctx.meters = () => 200;
ctx.__setBattle(null);
modal.hidden = true;
modal.innerHTML = "";
const farTap = ctx.LCBattle.requestBattle("h1");
const farFight = ctx.__getBattle && ctx.__getBattle();
ok("horde tap from 200 m starts a battle", farTap === true && !!(farFight && farFight.id === "h1"), farTap + " " + (farFight && farFight.id));
ok("far tap does not toast Walk closer", !toasts.some((t) => /Walk closer/.test(t)), toasts.join(" | "));
ok("far tap paints battle UI", modal.hidden === false && /data-act="strike"/.test(modal.innerHTML));
ok("first-attack-only after far tap", !!(farFight && farFight.playerAttacked === false));

ctx.__setBattle(null);
modal.hidden = true;
modal.innerHTML = "";
ctx.meters = () => 2;
ctx.LCBattle.checkHorde();
ok("proximity alone does not start a battle", ctx.__getBattle() == null && modal.hidden === true);

if (ctx.LCBattle && ctx.LCBattle.HORDE_CONFIG) ctx.LCBattle.HORDE_CONFIG.idleMs = 1e9;
console.log(pass + "/" + (pass + fail) + " passed");
if (fail) process.exit(1);
process.exit(0);
