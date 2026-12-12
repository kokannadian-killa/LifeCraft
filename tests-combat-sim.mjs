// Unit tests for combat-sim.js (Node, no DOM / Three.js). First-attack-only + turn math.
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const CombatSim = require("./combat-sim.js");

let pass = 0, fail = 0;
const ok = (name, cond, info = "") => { cond ? pass++ : fail++; console.log((cond ? "PASS " : "FAIL ") + name + (info ? "  " + info : "")); };

ok("CombatSim exports battleStep", typeof CombatSim.battleStep === "function");
ok("proximity never auto-starts a battle", CombatSim.proximityAutoBattle() === false);
ok("idle strikes blocked before first attack", CombatSim.idleStrikesAllowed({ playerAttacked: false }) === false);
ok("idle strikes allowed after first attack", CombatSim.idleStrikesAllowed({ playerAttacked: true }) === true);

const rng0 = () => 0; // deterministic: no crit, floor rolls = 0
const b0 = CombatSim.makeTestBattle({ playerLevel: 5, foeLevel: 5 });
const you0 = b0.you, foe0 = b0.foe;
const idle = CombatSim.battleStep(b0, "idle", rng0);
ok("idle before attack deals no foe damage", idle.taken === 0 && b0.you === you0, "taken=" + idle.taken);
ok("idle before attack does not mark playerAttacked", b0.playerAttacked === false);
ok("enemyMayStrike false pre-attack", CombatSim.enemyMayStrike(b0) === false);

const guard = CombatSim.battleStep(b0, "guard", rng0);
ok("guard before attack draws no counter", guard.taken === 0 && b0.you === you0);
ok("still not engaged after guard-only", b0.playerAttacked === false);

const strike = CombatSim.battleStep(b0, "strike", rng0);
ok("first strike marks playerAttacked", b0.playerAttacked === true);
ok("first strike deals damage to foe", strike.dealt > 0 && b0.foe < foe0, "dealt=" + strike.dealt);
ok("first strike allows enemy counter (or win)", strike.over === "win" || strike.taken > 0, "taken=" + strike.taken + " over=" + strike.over);

const b1 = CombatSim.makeTestBattle({ playerLevel: 5, foeLevel: 5 });
CombatSim.battleStep(b1, "strike", rng0);
const you1 = b1.you;
const idle2 = CombatSim.battleStep(b1, "idle", rng0);
ok("idle after first attack lets the horde strike", idle2.taken > 0 && b1.you < you1, "taken=" + idle2.taken);

const stats = CombatSim.battleStats(1, 0, 1);
ok("battleStats: new player youMax is 80-scale", stats.youMax === 80 || stats.youMax === Math.round(60.7 + 13.8), "youMax=" + stats.youMax);
ok("atkCurve rises with level", CombatSim.atkCurve(100) > CombatSim.atkCurve(1));
ok("defCurve rises with level", CombatSim.defCurve(100) > CombatSim.defCurve(1));

const out = {};
const wr = CombatSim.simBattles(() => CombatSim.makeTestBattle({ playerLevel: 10, foeLevel: 8 }), CombatSim.POLICIES.strikeOnly, 40, out);
ok("strikeOnly sim yields a win rate in (0,1]", wr > 0 && wr <= 1, "wr=" + wr.toFixed(2));
ok("isPlayerAttack only strike/special", CombatSim.isPlayerAttack("strike") && CombatSim.isPlayerAttack("special") && !CombatSim.isPlayerAttack("guard") && !CombatSim.isPlayerAttack("idle"));

// No DOM / Three.js references in the module source
import fs from "node:fs";
const src = fs.readFileSync(new URL("./combat-sim.js", import.meta.url), "utf8");
ok("combat-sim has no document/window DOM use", !/\bdocument\./.test(src) && !/\bwindow\./.test(src));
ok("combat-sim has no Three.js import", !/from\s+['"].*three/i.test(src) && !/THREE\./.test(src));

console.log(pass + "/" + (pass + fail) + " passed");
if (fail) process.exit(1);
