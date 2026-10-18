// battle.js — Horde gate battle engine + battle UI (moved verbatim from app.js).
// Loaded before app.js as a classic script; shares the global scope. Depends at call
// time on app.js globals: state, FIELD, world, stand, meters, esc, charArt, fanfare,
// revealRitual, keepDrop, save, paintWorld, TREES, LifeCraftEngine.
// app.js hooks: checkHorde() (walk/geo tick), openBattle() / strike() / guardTurn()
// and `battle = null` (click handler).
let battle = null;
function checkHorde() {
  if (battle || !document.getElementById("modal").hidden) return;
  const near = FIELD.hordes.find((horde) => !state.claims["horde-" + horde.id] && meters(stand(), horde) < 70);
  if (!near || world.gated === near.id) return;
  world.gated = near.id;
  openBattle(near.id);
}
function scale() {
  const tier = state.level >= 70 ? 1.8 : state.level >= 30 ? 1.35 : 1;
  const skills = (state.skills || []).length;
  const name = state.level >= 70 ? "Deep" : state.level >= 30 ? "Rising" : "Calm";
  return { tier, name, foe: 1 + state.level * 0.04, you: 1 + skills * 0.08, back: 1 + state.level * 0.02 };
}
function openBattle(id) {
  const horde = FIELD.hordes.find((item) => item.id === id);
  if (!horde || state.claims["horde-" + id]) return;
  const sc = scale();
  const hp = Math.round((10 + state.level * 2) * sc.foe);
  battle = { id, name: horde.name, count: horde.count, img: horde.img, foe: hp, you: hp, log: horde.name + " steps out. The field is " + scale().name + ". Strike, guard, or leave. Leaving costs nothing." };
  paintBattle();
  fanfare("gate");
}
const ATTACKS = {
  Necromancer: { name: "Grave bolt", tone: "necro", hue: "120, 255, 170" },
  Sorcerer: { name: "Arc lance", tone: "sorc", hue: "120, 180, 255" },
  Assassin: { name: "Silent cut", tone: "sin", hue: "220, 60, 120" },
  Barbarian: { name: "Earth cleave", tone: "barb", hue: "255, 140, 60" },
  "Holy Knight": { name: "Oath flare", tone: "knight", hue: "246, 220, 140" }
};
function specialMove() {
  const tree = (typeof TREES !== "undefined" && TREES[state.className]) || [];
  const held = tree.filter((sk) => sk.move && (state.skills || []).includes(sk.id));
  return held.length ? held[held.length - 1].move : null;
}
function attackFor(cls, level) {
  const base = ATTACKS[cls] || { name: "Strike", tone: "plain", hue: "201, 162, 74" };
  const move = specialMove();
  if (move) base.name = move;
  const tier = level >= 70 ? 3 : level >= 30 ? 2 : 1;
  const skills = (state.skills || []).length;
  return { ...base, tier, motes: 4 + tier * 4 + skills };
}
function paintBattle() {
  const modal = document.getElementById("modal");
  modal.hidden = false;
  const max = 10 + state.level * 2;
  const youPct = Math.max(0, battle.you) / max * 100;
  const foePct = Math.max(0, battle.foe) / max * 100;
  const frame = battle.struck ? "assets/battle-strike.jpg" : "assets/battle-gate.jpg";
  const dmg = battle.lastHit ? `<b class="dmg ${battle.phase === "answer" ? "foe" : ""}">-${battle.lastHit}</b>` : "";
  const atk = attackFor(state.className, state.level);
  const motes = (battle.phase === "strike") ? Array.from({length: atk.motes}, (_, i) => `<i class="mote m${atk.tone} t${atk.tier}" style="--i:${i}"></i>`).join("") : "";
  const sparks = battle.phase === "strike" || battle.phase === "answer" ? `<i class="spark s1"></i><i class="spark s2"></i><i class="spark s3"></i>${motes}` : "";
  const phase = battle.phase || "open";
  modal.innerHTML = `<div class="cutscene hit gate phase-${phase} ${battle.struck ? "shake" : ""}" data-cls="${esc(state.className)}" data-gender="${esc(state.gender || "male")}"><img class="backdrop" src="assets/battle-gate.jpg" alt=""><div class="flash"></div><div class="eyebrow">HORDE GATE</div><h2>${esc(battle.name)}</h2><div class="duel"><div class="duelist you"><img src="${charArt(state.className, state.level, state.gender)}" alt=""><b>You</b><i style="width:${youPct}%"></i></div><div class="pack-wrap">${dmg}${sparks}<img class="pack" src="${frame}" alt=""></div><div class="duelist foe"><b>${esc(battle.name)}</b><small>${battle.count} figures</small><i style="width:${foePct}%"></i></div></div><p class="note">${esc(battle.log)}</p><div class="actions"><button class="primary" data-act="strike">${atk.name}</button><button class="ghost" data-act="guard">Guard</button><button class="ghost" data-act="leave-battle">Leave</button></div></div>`;
}
function strike() {
  if (!battle || battle.busy) return;
  battle.busy = true;
  const hit = Math.round((2 + Math.floor(Math.random() * 3) + Math.min(3, state.level)) * scale().you);
  battle.foe -= hit;
  battle.struck = true;
  battle.phase = "strike";
  battle.lastHit = hit;
  battle.log = "You land a blow for " + hit + ".";
  fanfare("hit");
  paintBattle();
  if (battle.foe <= 0) { battle.busy = false; return setTimeout(winBattle, 680); }
  const back = 1 + Math.floor(Math.random() * 3);
  setTimeout(() => {
    if (!battle) return;
    battle.you -= Math.round(back * scale().back);
    battle.phase = "answer";
    battle.lastHit = back;
    battle.log = "You land a blow for " + hit + ". They answer for " + back + ".";
    fanfare("startle");
    paintBattle();
    battle.busy = false;
    if (battle.you <= 0) setTimeout(loseBattle, 620);
  }, 680);
}
function guardTurn() {
  if (!battle || battle.busy) return;
  battle.busy = true;
  battle.phase = "guard";
  battle.log = "You raise a guard.";
  paintBattle();
  setTimeout(() => {
    if (!battle) return;
    const back = 1;
    battle.you -= back;
    battle.phase = "answer";
    battle.lastHit = back;
    battle.log = "You raise a guard. The horde only nicks you for " + back + ".";
    paintBattle();
    battle.busy = false;
    if (battle.you <= 0) setTimeout(loseBattle, 620);
  }, 560);
}
function winBattle() {
  const id = battle.id;
  const horde = FIELD.hordes.find((item) => item.id === id);
  const quest = { id: "horde-" + battle.id, title: "Hold the " + horde.name, pillar: "Body", type: "Personal", xp: 28 + state.level * 4, coins: 12 + state.level, status: "active" };
  const result = LifeCraftEngine.completeQuest(state, quest, { seal: "horde" });
  if (result.success) {
    state = { ...state, ...result.updatedUser };
    keepDrop(result.chest);
    state.claims = { ...(state.claims || {}), ["horde-" + id]: true };
  }
  save();
  battle = null;
  const drop = result.success ? result.chest : null;
  revealRitual(drop ? drop.name : "You hold the ground", (drop && drop.img) || "assets/cache-open.jpg", `+${quest.xp} XP · +${quest.coins} gold. ${drop ? esc(drop.buff || "") : "The cache held a note."} A loss takes nothing. This win does not raise your worth.`, "THE HORDE BREAKS", quest.xp, drop && drop.rarity);
  paintWorld();
}
function loseBattle() {
  battle = null;
  document.getElementById("modal").innerHTML = `<div class="cutscene"><div class="eyebrow">YOU STEP BACK</div><h2>The horde still waits.</h2><p class="note">No XP, gold, level, or gear was taken. You can walk away or return later.</p><button class="primary" data-act="close">Leave the ground</button></div>`;
}
