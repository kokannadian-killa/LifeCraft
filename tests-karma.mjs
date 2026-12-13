// Headless Good/Evil meter (no DOM required).
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const E = require("./story-engine.js");
const pack = require("./story-act1.js");

let pass = 0, fail = 0;
const ok = (name, cond, info = "") => { cond ? pass++ : fail++; console.log((cond ? "PASS " : "FAIL ") + name + (info ? "  " + info : "")); };

const events = [];
class Target extends EventTarget {}
globalThis.window = new Target();
window.addEventListener("lifecraft:karma-stage", (e) => events.push(e.detail));

ok("default sanitize old save", E.sanitizeAct(null).karma === 0 && E.sanitizeAct(undefined).quests);
const old = E.ensureAct({});
ok("old save loads karma default 0", old.karma === 0 && old.act1.v === 1);

ok("clamp high", E.clampKarma(140) === 100);
ok("clamp low", E.clampKarma(-140) === -100);
ok("clamp NaN", E.clampKarma("nope") === 0);

const bounds = [
  [-100, "villainous"], [-68, "villainous"], [-67, "wicked"], [-35, "wicked"],
  [-34, "shady"], [-12, "shady"], [-11, "neutral"], [0, "neutral"], [11, "neutral"],
  [12, "kind"], [34, "kind"], [35, "good"], [67, "good"], [68, "saintly"], [100, "saintly"]
];
bounds.forEach(([k, id]) => ok("stage " + k + " -> " + id, E.stageOf(k).id === id, E.stageOf(k).id));

const lookN = E.appearanceForStage("neutral");
const lookS = E.appearanceForStage("saintly");
const lookV = E.appearanceForStage("villainous");
ok("neutral look unchanged", lookN.tint === "none" && lookN.aura === "none" && lookN.eyes === "none");
ok("saintly warm glow", lookS.tint.indexOf("warm") === 0 && lookS.aura.indexOf("gold") === 0);
ok("villainous dark + ember eyes", lookV.tint.indexOf("dark") === 0 && lookV.eyes === "ember" && lookV.outline.indexOf("shadow") === 0);
ok("wicked red eyes", E.appearanceForStage("wicked").eyes === "red");
ok("appearanceForStage accepts stage object", E.appearanceForStage(E.stageOf(80)).aura === "gold-strong");

const u = { xp: 10, coins: 3, level: 1, skills: [], equipped: {}, owned: [], quests: [] };
E.ensureAct(u);
events.length = 0;
const a = E.applyKarma(u, 12);
ok("delta applied", u.karma === 12 && a.next === 12);
ok("stage-cross event on leaving neutral", a.crossed && events.length === 1 && events[0].stage === "kind");
events.length = 0;
const b = E.applyKarma(u, 2);
ok("no event inside same stage", !b.crossed && events.length === 0 && u.karma === 14);
E.applyKarma(u, 200);
ok("clamped to 100", u.karma === 100);
E.applyKarma(u, -500);
ok("clamped to -100", u.karma === -100);

const u2 = { xp: 9, coins: 9, level: 3, skills: ["light"], equipped: { ring: "r" }, owned: ["r"], quests: [] };
E.ensureAct(u2);
const ch = pack.quests.find((q) => q.choices && q.choices[0]);
const choice = ch.choices[0];
const r = E.applyChoice(u2, pack, ch.id, choice.id);
ok("applyChoice applies choice karma", r.ok && u2.karma === E.clampKarma(choice.karma));
ok("applyChoice does not strip gear", u2.equipped.ring === "r" && u2.owned[0] === "r" && u2.xp === 9);

const intro = E.introLean({ become: "Kinder", goals: ["connect"] });
ok("intro lean good from kinder/connect", intro > 0);
const introE = E.introLean({ become: "Braver", goals: ["career"] });
ok("intro lean evil-ish from braver/career", introE < 0);

ok("lane +20 good", E.laneFromKarma(20) === "good");
ok("lane -20 evil", E.laneFromKarma(-20) === "evil");
ok("lane 0 both", E.laneFromKarma(0) === "both");

console.log(fail ? "FAIL " + fail + " / " + (pass + fail) : "ok " + pass);
process.exit(fail ? 1 : 0);
