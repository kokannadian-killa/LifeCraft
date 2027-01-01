// Act 1 story flow end to end + purpose (feature 104). Headless.
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const E = require("./story-engine.js");
const pack = require("./story-act1.js");
let pass = 0, fail = 0;
const ok = (name, cond, info = "") => { cond ? pass++ : fail++; console.log((cond ? "PASS " : "FAIL ") + name + (info ? "  " + info : "")); };
const here = { lat: 53.46739, lng: -113.44159 };
const fresh = (karma) => ({ begun: true, toured: true, xp: 40, coins: 12, level: 2, owned: ["a"], equipped: { chest: "a" }, quests: [], karma });

for (const [lane, karma] of [["good", 30], ["evil", -30]]) {
  const u = fresh(karma);
  E.startAct(u, pack, { here, pois: [], gpsOff: true });
  let pm = E.purposeModel(u, pack);
  ok(lane + ": purpose lane matches the start", pm.lane === lane, pm.lane);
  ok(lane + ": opening purpose text", /Your purpose/.test(pm.opening));
  ok(lane + ": goal is step 1 of 6", pm.goal && pm.goal.step === 1 && pm.goal.total === 6 && pm.goal.id === lane[0] + "-m1", JSON.stringify(pm.goal));
  const seq = [];
  for (let i = 0; i < 10; i++) {
    pm = E.purposeModel(u, pack);
    if (!pm.goal) break;
    const q = E.questById(pack, pm.goal.id);
    seq.push(q.id);
    // accept choice carries an integer karma and moves the meter the lane's way (or stays for 0)
    const acc = (q.choices || []).find((c) => c.next === "accept");
    ok(lane + " " + q.id + ": accept choice has integer karma", acc && Number.isInteger(acc.karma));
    const k0 = u.act1.karma;
    E.applyChoice(u, pack, q.id, acc.id);
    ok(lane + " " + q.id + ": choice applies its karma", u.act1.karma === Math.max(-100, Math.min(100, k0 + acc.karma)));
    const worth = E.snapshotWorth(u);
    if (q.objective.type === "talk") E.talkProgress(u, pack, q.objective.npc || q.npc);
    else E.recordManual(u, pack, "act1-" + q.id);
    ok(lane + " " + q.id + ": completed", E.questRow(u, q).status === "done");
    const pm2 = E.purposeModel(u, pack);
    ok(lane + " " + q.id + ": story beat recorded", pm2.beats.some((b) => b.id === q.id));
    if (q.next) ok(lane + " " + q.id + ": next goal is " + q.next, pm2.goal && pm2.goal.id === q.next, pm2.goal && pm2.goal.id);
    void worth;
  }
  pm = E.purposeModel(u, pack);
  ok(lane + ": all 6 main quests played in order", seq.join(",") === [1, 2, 3, 4, 5, 6].map((n) => lane[0] + "-m" + n).join(","), seq.join(","));
  ok(lane + ": Act 1 complete with ending", pm.complete && /Act 1 complete/.test(pm.ending) && pm.done === 6);
  ok(lane + ": about 50 km of story", u.act1.kmTravelled >= 40 && u.act1.kmTravelled <= 60, "km=" + u.act1.kmTravelled);
  ok(lane + ": XP/gold never removed", u.xp >= 40 && u.coins >= 12);
}
// Every choice in the pack, including declines, declares karma.
const allChoices = pack.quests.flatMap((q) => q.choices || []);
ok("every quest choice has an integer karma", allChoices.length > 0 && allChoices.every((c) => Number.isInteger(c.karma)), "choices=" + allChoices.length);
// Declining the goal keeps it as the goal, set aside, and takes nothing.
const d = fresh(30);
E.startAct(d, pack, { here, pois: [], gpsOff: true });
const w = E.snapshotWorth(d);
E.applyChoice(d, pack, "g-m1", "g-m1-skip");
const pd = E.purposeModel(d, pack);
ok("declined goal stays the goal, marked set aside", pd.goal && pd.goal.id === "g-m1" && pd.goal.status === "aside", JSON.stringify(pd.goal));
ok("decline takes nothing", E.sameWorth(w, E.snapshotWorth(d)));
// Old save without purpose fields still works.
const old = fresh(0); old.act1 = { v: 1, act: 1, karma: 0, started: true, quests: { "g-m1": { status: "done" }, "g-m2": { status: "active" } } };
const po = E.purposeModel(old, pack);
ok("old save: purpose derived from saved rows", po.lane === "good" && po.goal && po.goal.id === "g-m2" && po.beats.length === 1);

console.log(fail ? "FAIL " + fail + " / " + (pass + fail) : "ok " + pass);
process.exit(fail ? 1 : 0);
