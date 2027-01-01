// combat-sim.js — pure combat math (damage / turn resolution). No DOM, no Three.js.
// Loaded before battle.js in the browser (global CombatSim). Node tests require() / vm-load it.
(function (root) {
  "use strict";

  // Minimal combat defaults (mirror HORDE_CONFIG combat fields). battle.js passes the live config.
  const DEFAULTS = {
    foeHpBase: 28, foeHpPerLvl: 7,
    youHpBase: 60.7, youHpPerLvl: 13.8, youHpPerSkill: 5.5,
    strikeBase: 3, strikePerLvl: 1, strikeRand: 3, strikePerSkill: 0.06,
    foeDmgBase: 8.3, foeDmgPerLvl: 3.45, foeDmgRand: 8, foeDmgPerLvlDiff: 0.12,
    guardTaken: 0.25, guardFocus: 1.7,
    specialMult: 2.6, specialEvery: 3,
    potionHeal: 0.45, furyMult: 1.5, furyTurns: 3,
    critChance: 0.12,
    gear: { atkLow: 0.15, atkHigh: 1.15, atkPow: 1.3, defLow: 0.08, defHigh: 0.30, typical: 0.8, hpComp: 0.45, dmgComp: 1.8, eliteEase: 0.27, overPress: 1.2 }
  };

  function cfg(C) { return C || DEFAULTS; }

  function atkCurve(L, gear) {
    const G = gear || DEFAULTS.gear;
    const x = Math.max(0, Math.min(1, (L - 10) / 90));
    return G.atkLow + (G.atkHigh - G.atkLow) * Math.pow(x, G.atkPow);
  }
  function defCurve(L, gear) {
    const G = gear || DEFAULTS.gear;
    const x = Math.max(0, Math.min(1, (L - 1) / 99));
    return G.defLow + (G.defHigh - G.defLow) * x;
  }
  function typicalGear(L, gear) {
    const G = gear || DEFAULTS.gear;
    const t = G.typical;
    return { atk: atkCurve(L, G) * t, def: defCurve(L, G) * t };
  }
  function battleStats(playerLevel, skills, foeLevel, C) {
    C = cfg(C);
    const tg = typicalGear(foeLevel, C.gear);
    return {
      foeMax: Math.round((C.foeHpBase + foeLevel * C.foeHpPerLvl) * (1 + C.gear.hpComp * tg.atk)),
      dmgScale: 1 + C.gear.dmgComp * tg.def,
      youMax: Math.round(C.youHpBase + playerLevel * C.youHpPerLvl + skills * C.youHpPerSkill)
    };
  }

  function weighted(entries, rng) {
    const tot = entries.reduce((a, e) => a + e[1], 0);
    let r = (rng || Math.random)() * tot;
    for (const e of entries) { r -= e[1]; if (r < 0) return e[0]; }
    return entries[entries.length - 1][0];
  }

  // First-attack-only rule helpers (Ko / HELPER-TASKS): enemies never strike before the player's first attack.
  function isPlayerAttack(action) { return action === "strike" || action === "special"; }
  function enemyMayStrike(b) { return !!(b && b.playerAttacked); }
  // Walk-in proximity must not auto-open a fight; the player chooses via requestBattle / tap.
  function proximityAutoBattle() { return false; }
  // Idle auto-strikes only after the player has attacked once.
  function idleStrikesAllowed(b) { return enemyMayStrike(b); }

  // action: "strike" | "special" | "guard" | "idle" | "heal" | "fury"
  // Returns { dealt, taken, healed, crit, over, action, events, thorns, burn, regrow, atkName? }
  function battleStep(b, action, rng, C) {
    rng = rng || Math.random;
    C = cfg(C);
    let crit = false;
    const T = b.trait, ev = []; let thorns = 0, burnDmg = 0, regrow = 0;
    if (action === "special" && b.cd > 0) action = "strike";
    let dealt = 0, taken = 0;

    if (isPlayerAttack(action)) b.playerAttacked = true;

    if (action === "strike" || action === "special") {
      let hit = (C.strikeBase + b.pl * C.strikePerLvl + Math.floor(rng() * C.strikeRand)) * (1 + b.skills * C.strikePerSkill);
      if (action === "special") { hit *= (b.skillMult > 0 ? b.skillMult : C.specialMult); b.cd = (b.skillEvery > 0 ? b.skillEvery : C.specialEvery) + (T && T.id === "hush" ? T.cdAdd : 0); }
      if (b.focus) { hit *= C.guardFocus; b.focus = false; }
      if (b.fury > 0) { hit *= C.furyMult; b.fury--; }
      if (rng() < C.critChance + ((b.gear && b.gear.crit) || 0)) { hit *= 1.5; crit = true; }
      if (b.creature) hit *= 1 - b.creature.def;
      if (b.gear) hit *= 1 + b.gear.atk;
      const A0 = b.aura;
      if (A0 && A0.id === "pride" && b.foe > b.foeMax * A0.above) hit *= A0.dmgTaken;
      dealt = Math.round(hit);
      if (crit) b.critRiled = true;
      if (T && T.id === "veil" && !crit && rng() < T.dodge) { dealt = 0; ev.push("dodge"); }
      b.foe -= dealt;
      if (T && T.id === "thorns" && dealt > 0) { thorns = Math.max(1, Math.round(dealt * T.thornsFrac)); b.you -= thorns; ev.push("thorns"); }
    }
    let healed = 0;
    if (action === "heal") { healed = Math.min(b.youMax - b.you, Math.round(b.youMax * C.potionHeal * (T && (T.id === "undertow" || T.id === "coils") ? T.healMult : 1))); b.you += healed; if (T && T.id === "undertow") ev.push("undertow"); }
    if (action === "fury") b.fury = C.furyTurns;
    if (action !== "special" && b.cd > 0) b.cd--;
    b.turn++;
    const tx = () => ({ events: ev, thorns, burn: burnDmg, regrow });
    if (b.foe <= 0) return { dealt, taken, healed, crit, over: "win", action, ...tx() };
    if (b.you <= 0) return { dealt, taken, healed, crit, over: "lose", action, ...tx() }; // thorns can finish you

    // Enemies never counter until the player has attacked at least once (idle / guard / potion alone wait).
    if (!enemyMayStrike(b)) {
      return { dealt, taken: 0, healed, crit, over: null, action, ...tx() };
    }

    const diff = b.level - b.pl;
    let back = (C.foeDmgBase + b.level * C.foeDmgPerLvl + Math.floor(rng() * C.foeDmgRand)) * Math.max(0.4, 1 + diff * C.foeDmgPerLvlDiff);
    let atkName = null;
    back *= b.dmgScale || 1;
    b.strikeRun = action === "strike" ? (b.strikeRun || 0) + 1 : 0;
    if (b.strikeRun >= 2 && b.gear && b.gear.atk && b.level) {
      const over = Math.max(0, b.gear.atk - typicalGear(b.level, C.gear).atk) / Math.max(0.01, atkCurve(b.level, C.gear));
      back *= 1 + (C.gear.overPress || 0) * over * Math.min(3, b.strikeRun - 1);
    }
    if (b.creature) {
      const atk = weighted(b.creature.attacks.map((a) => [a, a.w == null ? 1 : a.w]), rng);
      back *= b.creature.atk * atk.mult; atkName = atk.name;
      if (rng() < Math.max(0, (b.creature.speed - 1) * 0.5)) back *= 1.5;
    }
    const A = b.aura; b.foeTurns = (b.foeTurns || 0) + 1;
    if (A && A.id === "war") back *= A.atk;
    if (A && A.id === "envy" && b.critRiled) { back *= A.afterCrit; ev.push("envy"); }
    b.critRiled = false;
    if (T && T.id === "mirror" && b.foeTurns % T.every === 0) { back *= T.mult; ev.push("mirror"); atkName = T.move; }
    if (T && T.id === "morningstar" && b.foeTurns % T.every === 0) { back *= T.mult; ev.push("morningstar"); }
    if (T && T.id === "ambush" && b.foeTurns === 1) { back *= T.mult; ev.push("ambush"); }
    if (T && T.id === "crescendo" && b.foe < b.foeMax * T.below) { back *= T.atkMult; ev.push("crescendo"); }
    if (T && T.id === "swarm" && rng() < T.chance) { back *= 1 + T.mult; ev.push("swarm"); }
    if (action === "guard") { back *= (T && (T.id === "guardbreak" || T.id === "coils")) ? T.guardTaken : C.guardTaken; b.focus = true; if (T && T.id === "guardbreak") ev.push("guardbreak"); }
    if (b.gear) back *= 1 - b.gear.def;
    if (b.gear && b.gear.dodge && back > 0 && rng() < b.gear.dodge) { back = 0; ev.push("dodge"); }
    taken = Math.max(1, Math.round(back));
    b.you -= taken;
    const steal = (A && A.id === "gluttony" ? A.steal : 0) + (T && (T.id === "plaguefeast" || T.id === "feast") ? T.steal : 0);
    if (steal && b.foe < b.foeMax) { const h = Math.min(b.foeMax - b.foe, Math.round(taken * steal)); b.foe += h; regrow += h; if (h) ev.push("feast"); }
    if (T && (T.id === "burn" || T.id === "hellfire")) {
      if (b.burn > 0) { burnDmg = Math.max(1, Math.round(b.youMax * T.burnFrac)); b.you -= burnDmg; b.burn--; ev.push("burn"); }
      b.burn = T.burnTurns;
    }
    if (T && T.id === "regrow" && b.foe < b.foeMax) { regrow = Math.min(b.foeMax - b.foe, Math.round(b.foeMax * T.healFrac)); b.foe += regrow; if (regrow) ev.push("regrow"); }
    if (T && T.id === "undertow" && b.fury > 0) { b.fury = Math.max(0, b.fury - T.furyDrain); ev.push("undertow"); }
    return { dealt, taken, healed, crit, atkName, over: b.you <= 0 ? "lose" : null, action, ...tx() };
  }

  // Headless sim: makeBattle() -> battle state; policy(b) -> action. Returns win rate.
  function simBattles(makeBattle, policy, n, out, C) {
    let wins = 0, turns = 0;
    const N = n || 500;
    for (let i = 0; i < N; i++) {
      const b = makeBattle(i);
      for (let t = 0; t < 200; t++) {
        const r = battleStep(b, policy(b), Math.random, C);
        if (r.over) { if (r.over === "win") { wins++; turns += b.turn; } break; }
      }
    }
    if (out) out.turns = wins ? turns / wins : 0;
    return wins / N;
  }

  const POLICIES = {
    idle: () => "idle",
    strikeOnly: () => "strike",
    smart: (b) => b.cd === 0 ? "special" : (b.focus ? "strike" : (b.turn % 2 ? "guard" : "strike"))
  };

  // Tiny fixture battle for unit tests / tuning without the full roster.
  function makeTestBattle(opts) {
    opts = opts || {};
    const C = cfg(opts.config);
    const pl = opts.playerLevel || 5, fl = opts.foeLevel || pl, skills = opts.skills || 0;
    const s = battleStats(pl, skills, fl, C);
    return {
      dmgScale: s.dmgScale, trait: opts.trait || null, aura: opts.aura || null, burn: 0, foeTurns: 0,
      level: fl, pl, skills, foe: s.foeMax, foeMax: s.foeMax, you: s.youMax, youMax: s.youMax,
      turn: 0, focus: false, cd: 0, fury: 0, playerAttacked: false, gear: opts.gear || null,
      creature: opts.creature || { hp: 1, atk: 1, def: 0, speed: 1, attacks: [{ name: "Hit", mult: 1 }] }
    };
  }

  const api = {
    DEFAULTS, atkCurve, defCurve, typicalGear, battleStats, weighted, battleStep, simBattles, POLICIES,
    makeTestBattle, isPlayerAttack, enemyMayStrike, proximityAutoBattle, idleStrikesAllowed
  };
  root.CombatSim = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
