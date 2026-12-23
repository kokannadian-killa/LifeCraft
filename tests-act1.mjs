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

const wardenG = E.dialogueFor(E.npcById(pack, "alden"), "good").offer;
const wardenE = E.dialogueFor(E.npcById(pack, "alden"), "evil").offer;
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

ok("J20: evil mains visible at karma 0 (main quests show at any karma)", E.visibleQuest(E.questById(pack, "e-m2"), "both", 0) === true);
ok("gating shows good mains at +20", E.visibleQuest(E.questById(pack, "g-m2"), "good", 20) === true);
ok("shared quest visible at 0", E.visibleQuest(E.questById(pack, "g-s3"), "both", 0) === true);

const srcEngine = await import("node:fs").then((fs) => fs.readFileSync(new URL("./story-engine.js", import.meta.url), "utf8"));
const srcPack = await import("node:fs").then((fs) => fs.readFileSync(new URL("./story-act1.js", import.meta.url), "utf8"));
ok("no speechSynthesis / Audio() for NPCs", !/speechSynthesis/.test(srcEngine + srcPack) && !/\bnew Audio\b/.test(srcEngine + srcPack) && !/LifeCraftSound/.test(srcPack));

// ---- Wave 1 debug fixes (J15, J16, J17, J18, J20) ----
{
  const fs = await import("node:fs");
  const vm = await import("node:vm");
  const src = (f) => fs.readFileSync(new URL(f, import.meta.url), "utf8");
  // J20: main quests + main-lane NPCs visible at neutral karma; optional side content still gated at +/-20.
  for (const k of [-100, -20, -19, 0, 19, 20, 100]) {
    const lane = E.laneFromKarma(k);
    const mains = pack.quests.filter((q) => q.kind === "main");
    ok("J20 main quests visible at karma " + k, mains.every((q) => E.visibleQuest(q, lane, k)), "n=" + mains.length);
    ok("J20 all story NPCs visible at karma " + k, pack.npcs.every((n) => E.visibleNpc(n, k)));
  }
  const goodSide = pack.quests.filter((q) => q.kind !== "main" && q.lane === "good");
  const evilSide = pack.quests.filter((q) => q.kind !== "main" && q.lane === "evil");
  ok("J20 optional good side quests hidden below +20", goodSide.length > 0 && goodSide.every((q) => !E.visibleQuest(q, "both", 0) && !E.visibleQuest(q, "both", 19)));
  ok("J20 optional good side quests shown at +20", goodSide.every((q) => E.visibleQuest(q, "good", 20)));
  ok("J20 optional evil side quests hidden above -20", evilSide.length > 0 && evilSide.every((q) => !E.visibleQuest(q, "both", 0) && !E.visibleQuest(q, "both", -19)));
  ok("J20 optional evil side quests shown at -20", evilSide.every((q) => E.visibleQuest(q, "evil", -20)));
  const u0 = fresh(); E.startAct(u0, pack, { here, pois: [], gpsOff: true });
  const placed0 = E.placeNpcs(pack, here, 0).map((n) => n.id);
  ok("J20 karma 0 places both lanes' story NPCs", ["alden", "maren", "dorran", "tamsin", "malvane", "vexa", "ixara", "pennywhistle"].every((id) => placed0.includes(id)), placed0.join(","));
  const log0 = E.logModel(u0, pack);
  ok("J20 karma 0 story log lists main quests", log0.groups.story.length >= 1, "story=" + log0.groups.story.length);

  // J17: story NPCs are different people from the old villagers.
  const appSrc = src("./app.js");
  const ids = pack.npcs.map((n) => n.id), names = pack.npcs.map((n) => n.name);
  ok("J17 story ids alden/maren/dorran replace warden/sera/brann", ["alden", "maren", "dorran"].every((i) => ids.includes(i)) && !["warden", "sera", "brann"].some((i) => ids.includes(i)));
  ok("J17 story names differ from old villagers", !["Warden Ash", "Sera Voss", "Brann Hale"].some((n) => names.includes(n)) && ["warden", "sera", "brann"].every((i) => new RegExp('id: "' + i + '"').test(appSrc)));
  ok("J17 old villager ids are unknown to Act 1 (openTalk falls through)", ["warden", "sera", "brann"].every((i) => !E.npcById(pack, i)));
  ok("J17 no leftover old names in story text", !/Warden Ash|Sera\b|Brann\b/.test(src("./story-act1.js")));

  // J18: boot errors are logged, not swallowed.
  const a1 = src("./story-act1.js");
  ok("J18 boot catch logs the error", /try \{ boot\(\); \} catch \(x\) \{[^}]*console\.(error|warn)\(/.test(a1) && !/try \{ boot\(\); \} catch \(x\) \{\}/.test(a1));

  // J15: tour end fires lifecraft:tour-done and Act 1 listens for it.
  ok("J15 app.js signals tour end on skip and last step", (appSrc.match(/state\.toured = true; act1TourDone\(\);/g) || []).length === 2 && /lifecraft:tour-done/.test(appSrc));
  ok("J15 story-act1 listens for lifecraft:tour-done", /addEventListener\("lifecraft:tour-done"/.test(a1));

  // Runtime check in a tiny fake DOM: new player finishes the tour -> Act 1 starts without reload; tour-done again is idempotent.
  const listeners = {};
  const fakeDoc = { readyState: "complete", documentElement: { setAttribute() {}, removeAttribute() {} }, querySelector() { return null; }, querySelectorAll() { return []; }, addEventListener() {}, getElementById() { return null; } };
  const st = { begun: true, toured: false, quests: [], sensors: {} };
  const ctx = {
    console, setTimeout: (f) => f(), document: fakeDoc, state: st, save() {},
    addEventListener(t, f) { (listeners[t] = listeners[t] || []).push(f); },
    dispatchEvent(e) { (listeners[e.type] || []).forEach((f) => f(e)); return true; },
    Event: class { constructor(t) { this.type = t; } },
    stand() { return here; }
  };
  ctx.window = ctx; ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext("var state = globalThis.state;", ctx); // app.js declares state with let: a global lexical, not a window property
  vm.runInContext(src("./story-engine.js"), ctx);
  vm.runInContext(a1, ctx);
  const R = ctx.LifeCraftAct1Runtime;
  ok("J15 runtime boots in fake DOM", !!R && typeof R.ready === "function");
  ok("J15 Act 1 not started before the tour", !(st.act1 && st.act1.started));
  st.toured = true; ctx.dispatchEvent(new ctx.Event("lifecraft:tour-done"));
  ok("J15 Act 1 starts when the tour ends (no reload)", !!(st.act1 && st.act1.started));
  ok("J15 first Act 1 quest added to the board", (st.quests || []).some((q) => q.act1Id === "g-m1" || q.id === "act1-g-m1"), JSON.stringify((st.quests || []).map((q) => q.id)));
  const n0 = (st.quests || []).length; ctx.dispatchEvent(new ctx.Event("lifecraft:tour-done")); R.ready();
  ok("J15 repeat tour-done / ready is idempotent", (st.quests || []).length === n0);
  ok("J15 story NPCs placed after tour", Array.isArray(ctx.__act1Npcs) && ctx.__act1Npcs.length >= 10, "n=" + (ctx.__act1Npcs || []).length);
}

// ---- J16: battles start only on a direct horde tap ----
{
  const fs = await import("node:fs");
  const src = (f) => fs.readFileSync(new URL(f, import.meta.url), "utf8");
  const appSrc = src("./app.js"), fx = src("./worldfx.js"), qg = src("./questguide.js");
  const up = appSrc.slice(appSrc.indexOf("const end = (e) => {"), appSrc.indexOf('el.addEventListener("pointerup", end);'));
  ok("J16 ground pointerup no longer uses the 56 px near-tap fallback", up.length > 0 && !/nearestHordeTap\(/.test(up) && /tapMap\(e\);/.test(up));
  ok("J16 3D tap layer no longer uses the 56 px near-tap fallback", !/nearestHordeTapEl\(e, 56\)/.test(fx));
  ok("J16 direct horde button tap still starts a battle", /if \(act === "horde"\) \{ engageHorde\(id\); return; \}/.test(appSrc) && /kind === "horde"\) \{ startHordeTap\(id\); \}/.test(fx));
  ok("J16 red mini-map horde dot tap still starts a battle", /const hid = pickMiniHorde\(e\);/.test(qg));
  ok("J16 bigger horde tap buttons kept", /b\.style\.width = "112px"; b\.style\.height = "120px"/.test(fx));
}

// ---- Wave 2: J21 anchored NPC positions, J23 unused preloads, J24 build stamp ----
{
  const fs = await import("node:fs");
  const src = (f) => fs.readFileSync(new URL(f, import.meta.url), "utf8");
  const u = fresh();
  E.startAct(u, pack, { here, pois: [], gpsOff: true });
  const poi = u.act1.firstPoi;
  u.act1.npcAnchor = { lat: Number(poi.lat), lng: Number(poi.lng) };
  const a1 = E.placeNpcs(pack, u.act1.npcAnchor, 0).map((n) => [n.id, n.lat, n.lng]);
  const saved = JSON.parse(JSON.stringify(u));
  const re = { act1: E.sanitizeAct(saved.act1) };
  ok("J21 npcAnchor survives save sanitize (reload)", re.act1.npcAnchor && re.act1.npcAnchor.lat === u.act1.npcAnchor.lat && re.act1.npcAnchor.lng === u.act1.npcAnchor.lng);
  const a2 = E.placeNpcs(pack, re.act1.npcAnchor, 0).map((n) => [n.id, n.lat, n.lng]);
  ok("J21 NPC positions identical after reload", JSON.stringify(a1) === JSON.stringify(a2) && a1.length >= 10, "n=" + a1.length);
  const moved = E.placeNpcs(pack, { lat: here.lat + 0.01, lng: here.lng + 0.01 }, 0);
  ok("J21 (control) placing around a moved spot would move NPCs", moved[0].lat !== a1[0][1]);
  ok("J21 malformed anchor dropped by sanitize", E.sanitizeAct({ npcAnchor: { lat: "x", lng: 1 } }).npcAnchor === null);
  const a1src = src("./story-act1.js");
  ok("J21 placeMarks uses the saved anchor, not here()", /u\.act1\.npcAnchor/.test(a1src) && /E\.placeNpcs\(pack, anchor, u\.act1\.karma\)/.test(a1src) && !/E\.placeNpcs\(pack, here\(\)/.test(a1src));
  ok("J23 unused manifest/packs preloads removed", !/rel = "preload"[^\n]*assets\/sprites/.test(src("./app.js")) && !/j\.rel = "preload"/.test(src("./app.js")));
  // J24/J32: source keeps the ?v=BUILD placeholder that the build replaces; a built or deployed index.html must never ship it.
  // A missing staged folder is not a pass: fall through to the live dev3 index.html.
  const idx = src("./index.html");
  ok("J24 index.html versions code with ?v=", /\?v=/.test(idx));
  ok("J32 source index.html keeps ?v=BUILD placeholders", (idx.match(/\?v=BUILD/g) || []).length >= 16);
  const staged = new URL("/workspace/lifecraft-dev3-build/deploy-355f9452/index.html", "file://");
  let builtHtml = "", builtFrom = "";
  if (fs.existsSync(staged)) {
    builtHtml = fs.readFileSync(staged, "utf8");
    builtFrom = "staged";
  } else {
    try {
      const res = await fetch("https://dev3.lifecraft.world/");
      if (res.ok) { builtHtml = await res.text(); builtFrom = "deployed-dev3"; }
      else builtFrom = "deployed-dev3 HTTP " + res.status;
    } catch (e) { builtFrom = "deployed-dev3 fetch failed"; }
  }
  ok("J24 built/deployed index.html has no ?v=BUILD left", !!builtHtml && !/v=BUILD/.test(builtHtml) && /\?v=[0-9a-f]{7,}/.test(builtHtml), builtFrom);
  ok("J24 sw.js cache-first only for versioned URLs (stamp must change per build)", /searchParams\.has\("v"\)/.test(src("./sw.js")));
}

console.log(fail ? "FAIL " + fail + " / " + (pass + fail) : "ok " + pass);
process.exit(fail ? 1 : 0);
