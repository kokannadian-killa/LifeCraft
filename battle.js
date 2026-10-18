// battle.js — Horde gate battle engine + battle UI, and the Horde field (spawn/respawn).
// Classic script loaded before app.js; shares the global scope. Uses app.js globals at
// call time: state, FIELD, world, geo, FIELD_BASE, HERE, shift, meters, stand, esc, charArt,
// fanfare, revealRitual, keepDrop, save, paintWorld, toast, TREES, LifeCraftEngine.
// app.js hooks: checkHorde() (walk/geo tick), openBattle()/strike()/guardTurn()/specialTurn()
// from the click handler, and `battle = null` on leave/close.

// ---- Tunables. Everything about Hordes and combat balance lives here. ----
const HORDE_CONFIG = {
  count: 14,                 // hordes alive on the field at once
  minRadius: 90,             // metres from the player, spawn ring
  maxRadius: 700,
  minGap: 60,                // metres between hordes / from player
  triggerRange: 70,          // walk within this to open the gate
  levelOffsets: [-3, -2, -1, 0, 0, 1, 2, 3, 4], // picked uniformly, added to player level
  wanderMs: 6 * 60 * 1000,   // timer: one untouched horde (out of sight range) relocates
  wanderSafeRange: 150,      // never relocate a horde the player is standing near
  kinds: [
    { kind: "ash", name: "Ash Walkers", img: "assets/horde-ash.png" },
    { kind: "bone", name: "Bone File", img: "assets/horde-bone.png" },
    { kind: "iron", name: "Iron Shades", img: "assets/horde-iron.png" },
    { kind: "moss", name: "Moss Court", img: "assets/horde-moss.png" }
  ],
  figures: [3, 6],
  // combat
  foeHpBase: 24, foeHpPerLvl: 7,
  youHpBase: 22, youHpPerLvl: 5, youHpPerSkill: 2,
  strikeBase: 3, strikePerLvl: 1, strikeRand: 3, strikePerSkill: 0.06,
  foeDmgBase: 3, foeDmgPerLvl: 1.25, foeDmgRand: 3, foeDmgPerLvlDiff: 0.12,
  guardTaken: 0.25,          // fraction of a blow taken while guarding
  guardFocus: 1.7,           // next attack multiplier after a guard
  specialMult: 2.6, specialEvery: 3, // class move: ready every N turns
  idleMs: 4500,              // a passive player is struck every idleMs
  potionHeal: 0.45,          // healing potion restores this fraction of max HP
  furyMult: 1.5, furyTurns: 3, // attack potion: next N attacks multiplied
  potionPrice: { heal: 15, fury: 20 },
  potionDropChance: 0.6,     // extra potion on a win (on top of the engine's loot chest)
  retreatHp: 0.25,           // after a defeat you step back with this fraction of max HP (nothing else changes)
  restAfterMs: 60 * 1000,    // no movement for this long = resting
  restMoveMeters: 8,
  restRegenPerMin: 0.2,      // fraction of max HP regained per minute of rest
  animMs: 380,
  critChance: 0.12,               // snappy turn animations
  // rewards on a win (engine adds a random loot chest)
  xpBase: 24, xpPerLvl: 5, goldBase: 10, goldPerLvl: 2
};

let battle = null;
// Soundtrack/SFX hooks (sound.js); silent no-ops when it is absent.
// Keep combat music during a fight: app.js render() re-requests "hub"/"guild" on every repaint.
// Additive wrapper around sound.js's music(); a no-op when sound.js is absent.
function guardCombatMusic() {
  const LS = window.LifeCraftSound;
  if (!LS || LS._battleGuard) return;
  const music = LS.music;
  LS.music = function (track) { if (battle && track !== "combat" && track !== "combat-loop") return; return music.apply(this, arguments); };
  LS._battleGuard = true;
}
document.addEventListener("DOMContentLoaded", guardCombatMusic);
const lcSound = (fn, arg) => { try { if (window.LifeCraftSound && window.LifeCraftSound[fn]) window.LifeCraftSound[fn](arg); } catch {} };

// ---- Sound manager. Map event -> file under assets/sfx/. Missing files fall back to the
// synth fanfare() voices from app.js, so it works before Ko's .wav files arrive. ----
const SFX = {
  files: { attack: null, hit: null, crit: null, miss: null, potion: null, victory: null, defeat: null, loot: null, levelup: null },
  fallback: { special: "hit", injured: null, buy: "win", attack: "hit", hit: "startle", crit: "level", miss: "croak", potion: "win", victory: "win", defeat: "croak", loot: "win", levelup: "level" },
  volume: Number(localStorage.getItem("lifecraft.sfx.vol") || 0.8),
  muted: localStorage.getItem("lifecraft.sfx.mute") === "1",
  cache: {}, unlocked: false,
  preload() { Object.entries(this.files).forEach(([k, f]) => { if (f && !this.cache[k]) { const a = new Audio(f); a.preload = "auto"; this.cache[k] = a; } }); },
  unlock() { if (this.unlocked) return; this.unlocked = true; this.preload(); Object.values(this.cache).forEach((a) => { a.muted = true; a.play().then(() => { a.pause(); a.currentTime = 0; a.muted = false; }).catch(() => { a.muted = false; }); }); },
  // Battle event -> Ko's sounds in sound.js (window.LifeCraftSound). Arrays play together.
  // Voice clips (~3 s) are kept to crits/specials so quick turns don't pile up.
  ko: {
    attack: ["strike"], special: ["strike", "@attack"], crit: ["strike", "@attack"],
    hit: ["horde-answer"], injured: ["@injured"], miss: [], potion: ["xp-gain"],
    victory: ["quest-complete"], defeat: ["@injured"], loot: ["loot"], levelup: ["xp-gain", "gold-gain"], buy: ["item-sold"]
  },
  koName(n) {
    const male = typeof state === "undefined" || (state.gender || "male") !== "female";
    if (n === "@attack") return male ? "male-attack" : null;
    if (n === "@injured") return male ? "male-injured" : "injured";
    return n;
  },
  play(ev) {
    if (this.muted || (typeof state !== "undefined" && state.sound === false)) return;
    const LS = window.LifeCraftSound;
    if (LS && this.ko[ev]) { // delegate; sound.js applies its own gate/unlock
      this.ko[ev].forEach((n) => { const k = this.koName(n); if (k && (LS.events || []).includes(k)) try { LS.play(k); } catch (e) {} });
      return;
    }
    const a = this.cache[ev];
    if (a) { const c = a.cloneNode(); c.volume = this.volume; c.play().catch(() => {}); return; }
    if (typeof fanfare === "function" && this.fallback[ev]) try { fanfare(this.fallback[ev]); } catch (e) {}
  },
  setVolume(v) { this.volume = Math.max(0, Math.min(1, v)); localStorage.setItem("lifecraft.sfx.vol", this.volume); },
  toggleMute() { this.muted = !this.muted; localStorage.setItem("lifecraft.sfx.mute", this.muted ? "1" : "0"); return this.muted; }
};
["pointerdown", "touchstart", "keydown"].forEach((t) => window.addEventListener(t, () => SFX.unlock(), { once: true, passive: true }));
let hordeSeq = 0;

// ---- Field: spawn / respawn ----
function hordeCenter() { return (typeof geo !== "undefined" && geo.fieldCenter) || FIELD_BASE; }
function hordeLevel() {
  const o = HORDE_CONFIG.levelOffsets;
  return Math.max(1, (state.level || 1) + o[Math.floor(Math.random() * o.length)]);
}
function hordeSpot(skip) {
  const C = HORDE_CONFIG, c = hordeCenter(), me = stand();
  const others = FIELD.hordes.filter((h) => h !== skip);
  let best = null;
  for (let t = 0; t < 40; t++) {
    const ang = Math.random() * Math.PI * 2;
    const r = C.minRadius + Math.sqrt(Math.random()) * (C.maxRadius - C.minRadius);
    const p = shift(me.lat, me.lng, Math.cos(ang) * r, Math.sin(ang) * r);
    if (skip && meters(p, skip) < C.minGap * 2) continue; // respawn must move somewhere new
    best = p;
    if (others.every((h) => meters(p, h) >= C.minGap)) break;
  }
  const kx = Math.cos(c.lat * Math.PI / 180) * 111320;
  return { lat: best.lat, lng: best.lng, _e: (best.lng - c.lng) * kx, _n: (best.lat - c.lat) * 111320 };
}
function makeHorde(skip) {
  const C = HORDE_CONFIG, k = C.kinds[Math.floor(Math.random() * C.kinds.length)];
  const level = hordeLevel();
  const count = C.figures[0] + Math.floor(Math.random() * (C.figures[1] - C.figures[0] + 1));
  return { id: "h" + (++hordeSeq), kind: k.kind, base: k.name, name: k.name + " · Lvl " + level, level, count, img: k.img, ...hordeSpot(skip) };
}
function respawnHorde(id) {
  const i = FIELD.hordes.findIndex((h) => h.id === id);
  if (i < 0) return null;
  const fresh = makeHorde(FIELD.hordes[i]);
  FIELD.hordes.splice(i, 1, fresh);
  return fresh;
}
function initHordes() {
  if (initHordes.done || typeof FIELD === "undefined") return;
  initHordes.done = true;
  FIELD.hordes.length = 0;
  for (let i = 0; i < HORDE_CONFIG.count; i++) FIELD.hordes.push(makeHorde());
  setInterval(wanderHorde, HORDE_CONFIG.wanderMs);
  if (typeof paintWorld === "function") try { paintWorld(); } catch (e) {}
}
function wanderHorde() {
  if (battle) return;
  const far = FIELD.hordes.filter((h) => meters(stand(), h) > HORDE_CONFIG.wanderSafeRange);
  if (!far.length) return;
  respawnHorde(far[Math.floor(Math.random() * far.length)].id);
  if (typeof paintWorld === "function") try { paintWorld(); } catch (e) {}
}
document.addEventListener("DOMContentLoaded", initHordes);

function checkHorde() {
  initHordes();
  if (battle || !document.getElementById("modal").hidden) return;
  const near = FIELD.hordes.find((horde) => meters(stand(), horde) < HORDE_CONFIG.triggerRange);
  if (!near || world.gated === near.id) return;
  world.gated = near.id;
  openBattle(near.id);
}

// ---- Engine (pure; no DOM). rng defaults to Math.random. ----
function scale() {
  const name = state.level >= 70 ? "Deep" : state.level >= 30 ? "Rising" : "Calm";
  return { name };
}
function battleStats(playerLevel, skills, foeLevel) {
  const C = HORDE_CONFIG;
  return {
    foeMax: Math.round(C.foeHpBase + foeLevel * C.foeHpPerLvl),
    youMax: Math.round(C.youHpBase + playerLevel * C.youHpPerLvl + skills * C.youHpPerSkill)
  };
}
function newBattle(horde, playerLevel, skills) {
  const s = battleStats(playerLevel, skills, horde.level || playerLevel);
  return { id: horde.id, name: horde.name, count: horde.count, img: horde.img, level: horde.level || playerLevel,
    pl: playerLevel, skills, foe: s.foeMax, foeMax: s.foeMax, you: s.youMax, youMax: s.youMax, turn: 0, focus: false, cd: 0, fury: 0 };
}
// action: "strike" | "special" | "guard" | "idle". Returns { dealt, taken, over: "win"|"lose"|null }
function battleStep(b, action, rng) {
  rng = rng || Math.random;
  const C = HORDE_CONFIG;
  let crit = false;
  if (action === "special" && b.cd > 0) action = "strike";
  let dealt = 0, taken = 0;
  if (action === "strike" || action === "special") {
    let hit = (C.strikeBase + b.pl * C.strikePerLvl + Math.floor(rng() * C.strikeRand)) * (1 + b.skills * C.strikePerSkill);
    if (action === "special") { hit *= C.specialMult; b.cd = C.specialEvery; }
    if (b.focus) { hit *= C.guardFocus; b.focus = false; }
    if (b.fury > 0) { hit *= C.furyMult; b.fury--; }
    if (rng() < C.critChance) { hit *= 1.5; crit = true; }
    dealt = Math.round(hit);
    b.foe -= dealt;
  }
  let healed = 0;
  if (action === "heal") { healed = Math.min(b.youMax - b.you, Math.round(b.youMax * C.potionHeal)); b.you += healed; }
  if (action === "fury") b.fury = C.furyTurns;
  if (action !== "special" && b.cd > 0) b.cd--;
  b.turn++;
  if (b.foe <= 0) return { dealt, taken, healed, crit, over: "win", action };
  const diff = b.level - b.pl;
  let back = (C.foeDmgBase + b.level * C.foeDmgPerLvl + Math.floor(rng() * C.foeDmgRand)) * Math.max(0.4, 1 + diff * C.foeDmgPerLvlDiff);
  if (action === "guard") { back *= C.guardTaken; b.focus = true; }
  taken = Math.max(1, Math.round(back));
  b.you -= taken;
  return { dealt, taken, healed, crit, over: b.you <= 0 ? "lose" : null, action };
}
// Headless sim for tuning: policy(b) -> action. Returns win rate.
function simBattles(playerLevel, foeLevel, policy, n, out) {
  let wins = 0, turns = 0;
  for (let i = 0; i < (n || 500); i++) {
    const b = newBattle({ id: "sim", level: foeLevel }, playerLevel, 0);
    for (let t = 0; t < 200; t++) { const r = battleStep(b, policy(b)); if (r.over) { if (r.over === "win") { wins++; turns += b.turn; } break; } }
  }
  if (out) out.turns = wins ? turns / wins : 0;
  return wins / (n || 500);
}
const POLICIES = {
  idle: () => "idle",
  strikeOnly: () => "strike",
  smart: (b) => b.cd === 0 ? "special" : (b.focus ? "strike" : (b.turn % 2 ? "guard" : "strike"))
};

// ---- Player HP, potions, rest (persisted on state; a defeat never touches xp/coins/items) ----
function playerMaxHp() { return battleStats(state.level || 1, (state.skills || []).length, 1).youMax; }
function playerHp() { const m = playerMaxHp(); if (state.hp == null || state.hp > m) state.hp = m; return state.hp; }
function potions() { state.potions = state.potions || { heal: 1, fury: 0 }; return state.potions; }
function buyPotion(kind) {
  const price = HORDE_CONFIG.potionPrice[kind];
  if (!price) return false;
  if ((state.coins || 0) < price) { if (typeof toast === "function") toast("Not enough gold. Nothing is lost."); return false; }
  state.coins -= price; potions()[kind] = (potions()[kind] || 0) + 1; save(); SFX.play("buy");
  if (typeof toast === "function") toast((kind === "heal" ? "Healing" : "Fury") + " potion bought for " + price + " gold.");
  if (battle) paintBattle(); else if (openSatchel.open) openSatchel();
  return true;
}
const rest = { last: null, since: Date.now(), jolt: 0, tick: Date.now(), debug: /[?&]rest=1/.test(location.search) };
function isResting() { return rest.debug || (Date.now() - Math.max(rest.since, rest.jolt) >= HORDE_CONFIG.restAfterMs); }
function restTick() {
  // Read-only watch of the existing position (stand()) and motion sensor; never alters them.
  if (typeof state === "undefined" || typeof stand !== "function") return;
  const now = Date.now(), dt = now - rest.tick; rest.tick = now;
  const p = stand();
  if (!rest.last || meters(rest.last, p) > HORDE_CONFIG.restMoveMeters) { rest.last = { lat: p.lat, lng: p.lng }; rest.since = now; }
  if (battle || !isResting()) return;
  const m = playerMaxHp(), hp = playerHp();
  if (hp >= m) return;
  rest.acc = (rest.acc || 0) + m * HORDE_CONFIG.restRegenPerMin * dt / 60000;
  const gain = Math.floor(rest.acc);
  if (gain > 0) { rest.acc -= gain; state.hp = Math.min(m, hp + gain); save(); paintSatchelBtn(); }
}
window.addEventListener("devicemotion", (e) => { const a = e.accelerationIncludingGravity || e.acceleration; if (a && Math.hypot(a.x || 0, a.y || 0, a.z || 0) >= 13) rest.jolt = Date.now(); }, { passive: true });
setInterval(restTick, 2000);

function paintSatchelBtn() {
  let b = document.getElementById("lc-satchel");
  if (!b) { if (!document.body) return; b = document.createElement("button"); b.id = "lc-satchel"; b.type = "button"; b.addEventListener("click", openSatchel); document.body.appendChild(b); }
  if (typeof state === "undefined") return;
  const p = potions();
  b.textContent = `♥ ${playerHp()}/${playerMaxHp()} · ⚗ ${p.heal || 0}/${p.fury || 0}` + (isResting() ? " · resting" : "");
}
function openSatchel() {
  const modal = document.getElementById("modal");
  if (battle || (!modal.hidden && !openSatchel.open)) return;
  openSatchel.open = true;
  const p = potions(), P = HORDE_CONFIG.potionPrice;
  modal.hidden = false;
  modal.innerHTML = `<div class="cutscene satchel"><div class="eyebrow">SATCHEL</div><h2>Potions</h2><p class="note">HP ${playerHp()} / ${playerMaxHp()}. Gold ${state.coins || 0}. Rest (stand still) to recover HP.</p><div class="lc-hp"><i style="width:${playerHp() / playerMaxHp() * 100}%"></i></div><p>Healing potion ×${p.heal || 0} · Fury potion ×${p.fury || 0}</p><div class="actions"><button class="ghost" data-buy="heal">Buy healing (${P.heal}g)</button><button class="ghost" data-buy="fury">Buy fury (${P.fury}g)</button><button class="primary" data-satchel-close>Close</button></div></div>`;
}
document.addEventListener("click", (e) => {
  const buy = e.target.closest && e.target.closest("[data-buy]");
  if (buy) { e.stopPropagation(); buyPotion(buy.dataset.buy); return; }
  if (e.target.closest && e.target.closest("[data-satchel-close]")) { openSatchel.open = false; const m = document.getElementById("modal"); m.hidden = true; m.innerHTML = ""; }
}, true);
document.addEventListener("DOMContentLoaded", () => { paintSatchelBtn(); setInterval(paintSatchelBtn, 3000); });

// ---- UI ----
function openBattle(id) {
  initHordes();
  const horde = FIELD.hordes.find((item) => item.id === id);
  const m = document.getElementById("modal");
  if (battle && (m.hidden || !m.querySelector(".lc3d"))) battle = null; // stale battle from a closed screen
  if (!horde || battle) return;
  openSatchel.open = false;
  battle = newBattle(horde, state.level || 1, (state.skills || []).length);
  guardCombatMusic(); lcSound("music", "combat");
  battle.you = playerHp();
  battle.log = horde.name + " steps out. The field is " + scale().name + ". Strike, guard, or use your move. Standing idle invites a blow. A loss takes nothing.";
  paintBattle();
  armIdle();
  fanfare("gate");
}
function armIdle() {
  const b = battle;
  if (!b) return;
  clearTimeout(b.idleTimer);
  b.idleTimer = setTimeout(() => {
    if (battle !== b) return;
    const m = document.getElementById("modal");
    if (m.hidden || !m.querySelector(".lc3d")) { battle = null; lcSound("music", "hub"); return; } // battle screen was closed elsewhere
    if (!b.busy) battleAct("idle");
  }, HORDE_CONFIG.idleMs);
}
function battleAct(action) {
  const b = battle;
  if (!b || b.busy) return;
  clearTimeout(b.idleTimer);
  if (action === "heal" || action === "fury") { const p = potions(); if (!(p[action] > 0)) return; p[action]--; }
  b.busy = true;
  const r = battleStep(b, action);
  const atk = attackFor(state.className, state.level);
  const verb = r.action === "special" ? atk.name + " lands for " + r.dealt + "." : r.action === "strike" ? "You land a blow for " + r.dealt + "." : r.action === "guard" ? "You raise a guard." : r.action === "heal" ? "You drink a healing potion (+" + r.healed + " HP)." : r.action === "fury" ? "Fury burns: your next " + HORDE_CONFIG.furyTurns + " attacks hit harder." : "You hesitate.";
  b.crit = !!r.crit; b.healed = r.healed || 0;
  if (r.dealt) { b.struck = true; b.phase = "strike"; b.lastHit = r.dealt; b.log = (r.crit ? "CRITICAL! " : "") + verb; SFX.play(r.crit ? "crit" : r.action === "special" ? "special" : "attack"); }
  else if (r.action === "heal" || r.action === "fury") { b.phase = "potion"; b.potion = r.action; b.log = verb; SFX.play("potion"); }
  else { b.phase = r.action === "guard" ? "guard" : "open"; b.log = verb; if (r.action === "idle") SFX.play("miss"); }
  state.hp = Math.max(0, b.you);
  paintBattle();
  if (r.over === "win") return setTimeout(() => { if (battle === b) winBattle(); }, HORDE_CONFIG.animMs);
  setTimeout(() => {
    if (battle !== b) return;
    b.phase = "answer"; b.lastHit = r.taken; state.hp = Math.max(0, b.you);
    b.log = verb + " They answer for " + r.taken + "." + (b.focus ? " Your guard sets up the next blow." : "");
    b.crit = false;
    SFX.play("hit"); if (r.taken >= Math.max(1, b.youMax * 0.15) || r.over === "lose") setTimeout(() => SFX.play("injured"), 250);
    paintBattle();
    b.busy = false;
    if (r.over === "lose") return setTimeout(() => { if (battle === b) loseBattle(); }, HORDE_CONFIG.animMs);
    armIdle();
  }, HORDE_CONFIG.animMs);
}
function strike() { battleAct("strike"); }
function guardTurn() { battleAct("guard"); }
function specialTurn() { battleAct("special"); }
function potionTurn(kind) { battleAct(kind); }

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
  const base = { ...(ATTACKS[cls] || { name: "Strike", tone: "plain", hue: "201, 162, 74" }) }; // copy: never mutate ATTACKS
  const move = specialMove();
  if (move) base.name = move;
  const tier = level >= 70 ? 3 : level >= 30 ? 2 : 1;
  const skills = (state.skills || []).length;
  return { ...base, tier, motes: 4 + tier * 4 + skills };
}
function paintBattle() {
  const modal = document.getElementById("modal");
  modal.hidden = false;
  const youPct = Math.max(0, battle.you) / battle.youMax * 100;
  const foePct = Math.max(0, battle.foe) / battle.foeMax * 100;
  const frame = battle.struck ? "assets/battle-strike.jpg" : "assets/battle-gate.jpg";
  const dmg = battle.lastHit ? `<b class="dmg ${battle.phase === "answer" ? "foe" : ""}">-${battle.lastHit}</b>` : "";
  const atk = attackFor(state.className, state.level);
  const motes = (battle.phase === "strike") ? Array.from({length: atk.motes}, (_, i) => `<i class="mote m${atk.tone} t${atk.tier}" style="--i:${i}"></i>`).join("") : "";
  const sparks = battle.phase === "strike" || battle.phase === "answer" ? `<i class="spark s1"></i><i class="spark s2"></i><i class="spark s3"></i>${motes}` : "";
  const phase = battle.phase || "open";
  const sp = battle.cd > 0 ? `${esc(atk.name)} (${battle.cd})` : esc(atk.name);
  const fx = (battle.crit ? " crit" : "") + (battle.phase === "potion" ? " potion-" + battle.potion : "");
  const burst = battle.phase === "potion" ? `<div class="lc-burst">${Array.from({ length: 14 }, (_, i) => `<i style="--i:${i}"></i>`).join("")}</div>` : "";
  const heal = battle.phase === "potion" && battle.healed ? `<b class="dmg heal">+${battle.healed}</b>` : "";
  modal.innerHTML = `<div class="cutscene hit gate lc3d${fx} phase-${phase} ${battle.struck && battle.phase !== "potion" ? "shake" : ""}" data-cls="${esc(state.className)}" data-gender="${esc(state.gender || "male")}"><img class="backdrop" src="assets/battle-gate.jpg" alt=""><div class="flash"></div><div class="eyebrow">HORDE GATE</div><h2>${esc(battle.name)}</h2><div class="lc-stage"><div class="lc-floor"></div><div class="lc-fog"></div>${burst}${heal}<div class="duel"><div class="duelist you"><img src="${charArt(state.className, state.level, state.gender)}" alt=""><b>You</b><small data-you-hp>${Math.max(0, battle.you)} / ${battle.youMax}</small><i style="width:${youPct}%"></i></div><div class="pack-wrap">${dmg}${sparks}<img class="pack" src="${frame}" alt=""></div><div class="duelist foe"><b>${esc(battle.name)}</b><small>${battle.count} figures · <span data-foe-hp>${Math.max(0, battle.foe)} / ${battle.foeMax}</span></small><i style="width:${foePct}%"></i></div></div></div><p class="note">${esc(battle.log)}</p><div class="actions"><button class="primary" data-act="special" ${battle.cd > 0 ? "disabled" : ""}>${sp}</button><button class="ghost" data-act="strike">Strike</button><button class="ghost" data-act="guard">Guard</button><button class="ghost" data-act="potion" data-id="heal" ${potions().heal > 0 ? "" : "disabled"}>Heal ×${potions().heal || 0}</button><button class="ghost" data-act="potion" data-id="fury" ${potions().fury > 0 ? "" : "disabled"}>Fury ×${potions().fury || 0}</button><button class="ghost" data-act="leave-battle">Leave</button></div><div class="lc-shop"><small>Turn ${battle.turn + 1}${battle.fury ? " · fury " + battle.fury : ""}${battle.focus ? " · focused" : ""} · Gold ${state.coins || 0}</small><button class="ghost" data-buy="heal">Buy heal ${HORDE_CONFIG.potionPrice.heal}g</button><button class="ghost" data-buy="fury">Buy fury ${HORDE_CONFIG.potionPrice.fury}g</button></div></div>`;
}
function winBattle() {
  const b = battle;
  if (!b) return;
  const C = HORDE_CONFIG;
  const horde = FIELD.hordes.find((item) => item.id === b.id) || { name: b.name };
  const quest = { id: "horde-" + b.id, title: "Hold the " + horde.name, pillar: "Body", type: "Personal", xp: Math.round(C.xpBase + b.level * C.xpPerLvl), coins: Math.round(C.goldBase + b.level * C.goldPerLvl), status: "active" };
  const lvl0 = state.level;
  const result = LifeCraftEngine.completeQuest(state, quest, { seal: "horde" });
  if (result.success) {
    state = { ...state, ...result.updatedUser };
    keepDrop(result.chest);
  }
  state.hp = Math.max(1, b.you);
  let potion = null;
  if (Math.random() < C.potionDropChance) { potion = Math.random() < 0.6 ? "heal" : "fury"; potions()[potion]++; }
  save();
  battle = null; lcSound("music", "hub");
  respawnHorde(b.id);
  world.gated = "";
  const drop = result.success ? result.chest : null;
  revealRitual(drop ? drop.name : "You hold the ground", (drop && drop.img) || "assets/cache-open.jpg", `+${quest.xp} XP · +${quest.coins} gold. ${drop ? esc(drop.buff || "") : "The cache held a note."} ${potion ? "Found a " + (potion === "heal" ? "healing" : "fury") + " potion. " : ""}The horde scatters and gathers elsewhere.`, "THE HORDE BREAKS", quest.xp, drop && drop.rarity);
  SFX.play("victory"); setTimeout(() => SFX.play(state.level > lvl0 ? "levelup" : "loot"), 450);
  paintWorld();
}
function loseBattle() {
  // A defeat takes NOTHING: state is never touched here. The player simply steps back.
  battle = null; lcSound("music", "hub");
  state.hp = Math.max(1, Math.round(playerMaxHp() * HORDE_CONFIG.retreatHp)); // HP only; rest restores it
  save();
  SFX.play("defeat");
  document.getElementById("modal").innerHTML = `<div class="cutscene"><div class="eyebrow">YOU STEP BACK</div><h2>The horde still waits.</h2><p class="note">No XP, gold, level, or gear was taken. Guard to set up blows and use your class move. You can return later.</p><button class="primary" data-act="close">Leave the ground</button></div>`;
}
window.LCBattle = { SFX, rest, isResting, restTick, buyPotion, openSatchel, playerHp, playerMaxHp, HORDE_CONFIG, newBattle, battleStep, simBattles, POLICIES, respawnHorde, initHordes };
