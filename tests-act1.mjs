// Headless Act 1 story pack + engine (no browser, no audio).
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const E = require("./story-engine.js");
const pack = require("./story-act1.js");

let pass = 0, fail = 0;
const ok = (name, cond, info = "") => { cond ? pass++ : fail++; console.log((cond ? "PASS " : "FAIL ") + name + (info ? "  " + info : "")); };

ok("engine exports validateStoryPack", typeof E.validateStoryPack === "function");
ok("pack has 11 npcs", (pack.npcs || []).length === 11, "n=" + (pack.npcs || []).length);

const v = E.validateStoryPack(pack);
ok("pack validates", v.ok, (v.errors || []).join("; "));
ok("good main km 40-60", v.mainKm.good >= 40 && v.mainKm.good <= 60, "km=" + v.mainKm.good);
ok("evil main km 40-60", v.mainKm.evil >= 40 && v.mainKm.evil <= 60, "km=" + v.mainKm.evil);

const mutated = JSON.parse(JSON.stringify(pack));
delete mutated.quests[0].choices[0].karma;
const bad = E.validateStoryPack(mutated);
ok("validator fails when a choice karma is removed", !bad.ok && bad.errors.some((e) => /karma/.test(e)), bad.errors[0]);

const mutatedQ = JSON.parse(JSON.stringify(pack));
delete mutatedQ.quests[1].karma;
const badQ = E.validateStoryPack(mutatedQ);
ok("validator fails when a quest karma is removed", !badQ.ok && badQ.errors.some((e) => /g-m2|karma/.test(e)));

const mutatedChoiceQuest = JSON.parse(JSON.stringify(pack));
mutatedChoiceQuest.quests[0].choiceQuest = true;
mutatedChoiceQuest.quests[0].choices = [];
const badC = E.validateStoryPack(mutatedChoiceQuest);
ok("choice quest with no choices fails", !badC.ok);

pack.npcs.forEach((n) => {
  ok(n.id + " has name/role/lane", !!(n.name && n.role && n.lane));
  const g = E.dialogueFor(n, "good");
  const ev = E.dialogueFor(n, "evil");
  ok(n.id + " good+evil lines", !!(g.greeting && ev.greeting));
});
pack.quests.forEach((q) => {
  ok(q.id + " npc exists", !!E.npcById(pack, q.npc), q.npc);
  ok(q.id + " integer karma", Number.isInteger(q.karma));
  (q.choices || []).forEach((c) => ok(q.id + " " + c.id + " integer karma", Number.isInteger(c.karma)));
});

const wardenG = E.dialogueFor(E.npcById(pack, "warden"), "good").offer;
const wardenE = E.dialogueFor(E.npcById(pack, "warden"), "evil").offer;
ok("warden dialogue differs by lane", wardenG !== wardenE && /Walk a road/i.test(wardenG));

const vexaG = E.dialogueFor(E.npcById(pack, "vexa"), "good").greeting;
const vexaE = E.dialogueFor(E.npcById(pack, "vexa"), "evil").greeting;
ok("vexa dialogue differs by lane", vexaG !== vexaE);

const here = { lat: 53.46739, lng: -113.44159 };
const pois = [
  { name: "Lee Ridge Park", n: "Lee Ridge Park", kind: "park", lat: 53.4675, lng: -113.4418, t: "g", k: "park", c: [[53.4675, -113.4418]] },
  { name: "Far Library", n: "Far Library", kind: "library", lat: 54.2, lng: -114.8, t: "p", k: "hall", c: [[54.2, -114.8]] }
];
const near = E.pickNearestPoi(here, pois, {});
ok("nearest POI is the park", /Park|Grove/i.test(near.name) && near.fallback === false, JSON.stringify(near));
const none = E.pickNearestPoi(here, [], { gpsOff: true });
ok("fallback when none / GPS off", none.fallback === true && /Broken Village/i.test(none.label));

function fresh() {
  return { begun: true, toured: true, xp: 40, coins: 12, level: 2, skills: ["light"], equipped: { chest: "a" }, owned: ["a"], quests: [], karma: 0, history: [] };
}
const u = fresh();
const start = E.startAct(u, pack, { here, pois, gpsOff: false });
ok("startAct picks park POI", start.ok && start.poi && start.poi.fallback === false);
ok("first quest started", start.first === "g-m1" && E.questRow(u, E.questById(pack, "g-m1")).status === "active");
ok("board quest present", (u.quests || []).some((q) => q.act1Id === "g-m1"));

const worth = E.snapshotWorth(u);
const dec = E.declineQuest(u, pack, "g-m1");
ok("decline does not change xp/gold/level/gear", dec.unchanged && E.sameWorth(worth, E.snapshotWorth(u)));
const failed = E.failQuest(u, pack, "g-m1");
ok("fail does not change worth", failed.unchanged);
const ab = E.abandonQuest(u, pack, "g-m1");
ok("abandon does not change worth", ab.unchanged);

const u2 = fresh();
u2.karma = -30;
E.startAct(u2, pack, { here, pois, origin: { become: "Braver" } });
ok("evil lean starts Ember first quest", E.questRow(u2, E.questById(pack, "e-m1")).status === "active" || u2.act1.quests["e-m1"]);

E.startQuest(u2, pack, "e-m2");
const give = E.applyChoice(u2, pack, "e-m2", "e-m2-go");
ok("applyChoice is the resolver", give.ok && give.choice && Number.isInteger(give.choice.karma));
E.completeQuest(u2, pack, "e-m2");
const log = E.logModel(u2, pack);
ok("completed quest listed in done group", log.groups.done.some((x) => x.id === "e-m2" && x.done));
ok("km of story travelled increases", log.km >= 9);

const u3 = fresh();
E.startAct(u3, pack, { here, pois: [], gpsOff: true });
ok("start with no POI still labels a landmark", u3.act1.firstPoi && u3.act1.firstPoi.fallback);

ok("gating hides evil mains at karma 0", E.visibleQuest(E.questById(pack, "e-m2"), "both", 0) === false);
ok("gating shows good mains at +20", E.visibleQuest(E.questById(pack, "g-m2"), "good", 20) === true);
ok("shared quest visible at 0", E.visibleQuest(E.questById(pack, "g-s3"), "both", 0) === true);

const srcEngine = await import("node:fs").then((fs) => fs.readFileSync(new URL("./story-engine.js", import.meta.url), "utf8"));
const srcPack = await import("node:fs").then((fs) => fs.readFileSync(new URL("./story-act1.js", import.meta.url), "utf8"));
ok("no speechSynthesis / Audio() for NPCs", !/speechSynthesis/.test(srcEngine + srcPack) && !/\bnew Audio\b/.test(srcEngine + srcPack) && !/LifeCraftSound/.test(srcPack));

console.log(fail ? "FAIL " + fail + " / " + (pass + fail) : "ok " + pass);
process.exit(fail ? 1 : 0);
