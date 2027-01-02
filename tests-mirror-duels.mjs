// tests-mirror-duels.mjs — Mirror Duels replacing ALL Shadow Self gates (10/25/40/60/80/100)
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

function loadBattleEnv(initialState) {
  const spoken = [];
  const docEl = { hidden: true, innerHTML: "", dataset: {}, querySelector: () => null };
  const body = { dataset: {}, appendChild: () => {}, classList: { add() {}, remove() {} } };
  const elements = { modal: docEl };
  const ctx = {
    console, Math, Date, JSON, Object, Array, String, Number, Boolean, Set, Map, RegExp, Error, parseInt, parseFloat, isFinite,
    setTimeout: () => 0, clearTimeout: () => {}, setInterval: () => 0, clearInterval: () => {},
    CustomEvent: function (t, o) { this.type = t; this.detail = o && o.detail; },
    localStorage: { getItem: () => null, setItem: () => {} },
    navigator: {}, location: { search: "" },
    document: {
      body,
      readyState: "complete",
      getElementById: (id) => elements[id] || null,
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
    charArt: () => "assets/hero.png",
    attackFor: () => ({ name: "Sun Slash" }),
    LifeCraftEngine: { xpToNext: (L) => Math.floor(100 * Math.pow(Math.max(1, L), 1.15)) },
    LifeCraftNpcVoice: {
      speak: (id, text, user) => { spoken.push({ id, text, user }); return true; },
    },
    LifeCraftMap: {
      pois: [{ name: "Silver Fountain Plaza", kind: "plaza" }],
    },
  };
  ctx.window = ctx;
  ctx.globalThis = ctx;
  ctx.addEventListener = () => {};
  ctx.dispatchEvent = () => {};
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(new URL("./combat-sim.js", import.meta.url), "utf8"), ctx);
  vm.runInContext(fs.readFileSync(new URL("./battle.js", import.meta.url), "utf8"), ctx);
  return { ctx, spoken };
}

let pass = 0;
function test(name, fn) { fn(); pass++; console.log("ok -", name); }

test("all 6 Shadow Self gates (10/25/40/60/80/100) have unique Mirror Duel titles and auras", () => {
  const { ctx } = loadBattleEnv({ name: "Ko", level: 10, xp: 0, coins: 0, className: "Paladin", act1: { karma: 25 } });
  const S = ctx.LCBattle.HORDE_CONFIG.shadow;
  assert.deepEqual(Array.from(S.gates), [10, 25, 40, 60, 80, 100]);
  const titles = new Set();
  const auras = new Set();
  for (const g of S.gates) {
    assert.ok(S.mirrorRewards[g], "missing reward for gate " + g);
    titles.add(S.mirrorRewards[g].title);
    auras.add(S.mirrorRewards[g].aura);
  }
  assert.equal(titles.size, 6);
  assert.equal(auras.size, 6);
});

test("opposite-morality twin: Good player faces Horned Menace, Evil player faces Haloed Hero", () => {
  const { ctx: goodCtx } = loadBattleEnv({ name: "Ko", level: 25, xp: 0, coins: 0, className: "Paladin", act1: { karma: 30 } });
  const goodTwin = goodCtx.LCBattle.mirrorTwin(goodCtx.state, false);
  assert.equal(goodTwin.role, "horned");
  assert.equal(goodTwin.label, "Horned Menace");
  assert.equal(goodTwin.voiceId, "mirror-horned");
  const goodBattle = goodCtx.LCBattle.newShadowBattle(25, goodCtx.state);
  assert.equal(goodBattle.mirror, true);
  assert.equal(goodBattle.shadow, true);
  assert.equal(goodBattle.twin.role, "horned");

  const { ctx: evilCtx } = loadBattleEnv({ name: "Ko", level: 25, xp: 0, coins: 0, className: "Rogue", act1: { karma: -35 } });
  const evilTwin = evilCtx.LCBattle.mirrorTwin(evilCtx.state, false);
  assert.equal(evilTwin.role, "haloed");
  assert.equal(evilTwin.label, "Haloed Hero");
  assert.equal(evilTwin.voiceId, "mirror-haloed");
  const evilBattle = evilCtx.LCBattle.newShadowBattle(25, evilCtx.state);
  assert.equal(evilBattle.twin.role, "haloed");
});

test("XP banking holds XP past gate and releases it without losing XP", () => {
  const { ctx } = loadBattleEnv({ name: "Ko", level: 12, xp: 50, coins: 100, talents: 5, className: "Paladin", act1: { karma: 10 } });
  assert.equal(ctx.LCBattle.activeGate(), 10);
  const banked = ctx.LCBattle.shadowGateApply();
  assert.ok(banked > 50);
  assert.equal(ctx.state.level, 10);
  assert.equal(ctx.state.xp, 0);
  assert.equal(ctx.state.coins, 100);
  assert.equal(ctx.state.shadowGates.bank, banked);
});

test("openShadow starts only on explicit call and speaks taunt via LifeCraftNpcVoice", () => {
  const { ctx, spoken } = loadBattleEnv({ name: "Ko", level: 10, xp: 0, coins: 0, className: "Paladin", act1: { karma: -25 } });
  assert.equal(spoken.length, 0);
  const ok = ctx.LCBattle.openShadow();
  assert.equal(ok, true);
  assert.equal(spoken.length, 1);
  assert.equal(spoken[0].id, "mirror-haloed");
  assert.ok(spoken[0].text.length > 5);
  assert.equal(ctx.LCBattle.mirrorPortalSpot(), "Silver Fountain Plaza");
});

test("npc-voice.js has distinct profiles for mirror-haloed and mirror-horned", () => {
  const voiceSrc = fs.readFileSync(new URL("./npc-voice.js", import.meta.url), "utf8");
  const c = { console };
  vm.createContext(c);
  const mod = { exports: {} };
  c.module = mod; c.exports = mod.exports;
  vm.runInContext(voiceSrc, c);
  assert.ok(mod.exports.PROFILES["mirror-haloed"]);
  assert.ok(mod.exports.PROFILES["mirror-horned"]);
  assert.notEqual(mod.exports.PROFILES["mirror-haloed"].pitch, mod.exports.PROFILES["mirror-horned"].pitch);
});

console.log(`PASS: ${pass} mirror duel tests`);
