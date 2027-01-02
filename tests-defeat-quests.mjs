// tests-defeat-quests.mjs — Battle wins complete defeat side quests (g-s2 and e-s2); manual button still works
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

function loadFullStoryAndBattle(initialState) {
  const ctx = {
    console, Math, Date, JSON, Object, Array, String, Number, Boolean, Set, Map, RegExp, Error, parseInt, parseFloat, isFinite,
    setTimeout: () => 0, clearTimeout: () => {}, setInterval: () => 0, clearInterval: () => {},
    CustomEvent: function (t, o) { this.type = t; this.detail = o && o.detail; },
    localStorage: { getItem: () => null, setItem: () => {} },
    navigator: {}, location: { search: "" },
    document: {
      body: { dataset: {}, appendChild: () => {}, classList: { add() {}, remove() {} } },
      readyState: "complete",
      getElementById: () => null,
      querySelector: () => null,
      createElement: () => ({ id: "", type: "", dataset: {}, setAttribute() {}, remove() {}, innerHTML: "" }),
      addEventListener: () => {},
    },
    state: initialState,
    world: { gated: "" },
    save: () => {},
    paintWorld: () => {},
    fanfare: () => {},
    revealRitual: () => {},
    esc: (x) => String(x == null ? "" : x),
    LifeCraftEngine: { xpToNext: (L) => Math.floor(100 * Math.pow(Math.max(1, L), 1.15)) },
  };
  ctx.window = ctx;
  ctx.globalThis = ctx;
  ctx.addEventListener = () => {};
  ctx.dispatchEvent = () => {};
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(new URL("./story-act1.js", import.meta.url), "utf8"), ctx);
  vm.runInContext(fs.readFileSync(new URL("./story-engine.js", import.meta.url), "utf8"), ctx);
  vm.runInContext(fs.readFileSync(new URL("./combat-sim.js", import.meta.url), "utf8"), ctx);
  vm.runInContext(fs.readFileSync(new URL("./battle.js", import.meta.url), "utf8"), ctx);
  return ctx;
}

let pass = 0;
function test(name, fn) { fn(); pass++; console.log("ok -", name); }

test("two battle wins complete g-s2 automatically via recordFight", () => {
  const ctx = loadFullStoryAndBattle({ name: "Ko", level: 5, xp: 0, coins: 0, quests: [] });
  const SE = ctx.LifeCraftStoryEngine;
  const pack = ctx.LifeCraftAct1;
  SE.ensureAct(ctx.state);
  SE.applyKarma(ctx.state, 25);
  SE.startQuest(ctx.state, pack, "g-s2");
  assert.equal(ctx.state.act1.quests["g-s2"].status, "active");

  ctx.LCBattle.recordFight({ hordeId: "ash_pack", name: "Ash Pack", level: 5, turn: 2 }, "win", { xp: 20, gold: 5 });
  assert.equal(ctx.state.act1.quests["g-s2"].status, "active");

  ctx.LCBattle.recordFight({ hordeId: "ash_pack", name: "Ash Pack", level: 5, turn: 3 }, "win", { xp: 20, gold: 5 });
  assert.equal(ctx.state.act1.quests["g-s2"].status, "done");
});

test("two battle wins complete e-s2 automatically via recordFight", () => {
  const ctx = loadFullStoryAndBattle({ name: "Ko", level: 5, xp: 0, coins: 0, quests: [] });
  const SE = ctx.LifeCraftStoryEngine;
  const pack = ctx.LifeCraftAct1;
  SE.ensureAct(ctx.state);
  SE.applyKarma(ctx.state, -30);
  SE.startQuest(ctx.state, pack, "e-s2");
  assert.equal(ctx.state.act1.quests["e-s2"].status, "active");

  ctx.LCBattle.recordFight({ hordeId: "ash_pack", name: "Ash Pack", level: 5, turn: 2 }, "win", { xp: 20, gold: 5 });
  ctx.LCBattle.recordFight({ hordeId: "ash_pack", name: "Ash Pack", level: 5, turn: 2 }, "win", { xp: 20, gold: 5 });
  assert.equal(ctx.state.act1.quests["e-s2"].status, "done");
});

test("losses do not count as defeats, and manual record button still completes g-s2", () => {
  const ctx = loadFullStoryAndBattle({ name: "Ko", level: 5, xp: 0, coins: 0, quests: [] });
  const SE = ctx.LifeCraftStoryEngine;
  const pack = ctx.LifeCraftAct1;
  SE.ensureAct(ctx.state);
  SE.applyKarma(ctx.state, 25);
  SE.startQuest(ctx.state, pack, "g-s2");
  ctx.LCBattle.recordFight({ hordeId: "ash_pack", name: "Ash Pack", level: 5, turn: 2 }, "lose", {});
  assert.equal(ctx.state.act1.quests["g-s2"].status, "active");

  const res = SE.recordManual(ctx.state, pack, "act1-g-s2");
  assert.equal(res.ok, true);
  assert.equal(ctx.state.act1.quests["g-s2"].status, "done");
});

console.log(`PASS: ${pass} defeat quest tests`);
