// battle.js — Horde gate battle engine + battle UI, and the Horde field (spawn/respawn).
// Classic script loaded before app.js; shares the global scope. Uses app.js globals at
// call time: state, FIELD, world, geo, FIELD_BASE, HERE, shift, meters, stand, esc, charArt,
// fanfare, revealRitual, keepDrop, save, paintWorld, toast, TREES, LifeCraftEngine.
// Pure turn math lives in combat-sim.js (CombatSim); this file owns field/UI/DOM.
// app.js hooks: checkHorde() (walk/geo tick; no longer auto-opens), openBattle()/strike()/
// guardTurn()/specialTurn() from the click handler, and `battle = null` on leave/close.
// Battles start only on the player's first attack: no walk-in auto-battle, no pre-attack idle strikes.

// ---- Tunables. Everything about Hordes and combat balance lives here. ----
const HORDE_CONFIG = {
  count: 14,                 // hordes alive on the field at once
  spawnMin: 40,              // metres from the player (uniform by area between min and max)
  spawnMax: 400,
  minGap: 70,                // metres between hordes
  relaxGap: 0.6,             // fallback: gap multiplier after spawnTries misses
  spawnTries: 60, spawnRelaxTries: 40,
  respawnMove: 120,          // a respawn/relocation lands at least this far from the old spot
  retryMs: 15000,            // re-try missing spawns later (e.g. map data still loading)
  preferEdges: 0.6,          // share of candidates drawn from LifeCraftMap.edgePoints (roads/park edges); 0 = off
  edgeRadius: 400,           // radius passed to edgePoints
  revalidateSafeRange: 120,  // on map-data ready, don't relocate hordes this close to the player
  seed: null, seedKey: "lifecraft.hordeSeed", // optional saved seed reproduces layouts
  triggerRange: 10,          // unused for taps (any visible horde tap starts a fight); kept < spawnMin so walk-in never ambushes
  levelOffsets: [-3, -2, -1, 0, 0, 1, 2, 3, 4], // picked uniformly, added to player level
  wanderMs: 6 * 60 * 1000,   // timer: one untouched horde (out of sight range) relocates
  wanderSafeRange: 150,      // never relocate a horde the player is standing near
  // Demon level bands. No band/demon tables existed elsewhere (engine.js bands are gear tiers), so they
  // live here: a horde's level picks its band; each band has one home horde (see HORDE_ROSTER).
  bands: [
    { band: 1, min: 1, max: 4, horde: "ash_walkers" },
    { band: 2, min: 5, max: 9, horde: "bone_file" },
    { band: 3, min: 10, max: 14, horde: "iron_shades" },
    { band: 4, min: 15, max: 24, horde: "moss_court" },
    { band: 5, min: 25, max: 34, horde: "fallen_choir" },
    { band: 6, min: 35, max: 49, horde: "fly_court" },
    { band: 7, min: 50, max: 69, horde: "drowned_tide" },
    { band: 8, min: 70, max: Infinity, horde: "velvet_masque" }
  ],
  bandMix: 0.3,              // chance a spawn uses a neighbouring band's horde (still at its own level)
  bandScale: 0.01,           // per band above 1: +3% creature hp/atk on top of level scaling
  // One readable mechanic per horde (shown in the battle UI as icon + one-line tooltip).
  traits: {
    ash_walkers: { id: "burn", icon: "🔥", name: "Burn", tip: "Their blows set you alight: you burn for a little extra damage over the next 2 turns.", burnFrac: 0.025, burnTurns: 2 },
    bone_file: { id: "thorns", icon: "🦴", name: "Thorns", tip: "Bone spurs: each of your hits stings you for a share of the damage dealt.", thornsFrac: 0.1 },
    iron_shades: { id: "guardbreak", icon: "⛓️", name: "Guard Break", tip: "Iron cuts through your Guard: guarding blocks less than usual.", guardTaken: 0.5 },
    moss_court: { id: "regrow", icon: "🌿", name: "Regrow", tip: "The Court knits itself back together a little each turn.", healFrac: 0.02 },
    fallen_choir: { id: "crescendo", icon: "🎶", name: "Crescendo", tip: "When the Choir falls below 40% HP, its attacks swell in power.", below: 0.4, atkMult: 1.3 },
    fly_court: { id: "swarm", icon: "🪰", name: "Swarm", tip: "Many small bites: a chance to strike again for reduced damage.", chance: 0.3, mult: 0.45 },
    drowned_tide: { id: "undertow", icon: "🌊", name: "Undertow", tip: "The tide drains potions: healing is weaker and Fury fades faster.", healMult: 0.7, furyDrain: 1 },
    velvet_masque: { id: "veil", icon: "🎭", name: "Veil", tip: "Masked dancers: a chance to slip past your attacks (crits always land).", dodge: 0.05 }
  },
  // Gear (read-only from the save via LifeCraftEngine.totals): class main stat -> attack, Ward -> damage reduction.
  // A full on-level 6-slot set (~5.7 x (1 + level/8) main stat) gives ~+12% attack; Ward gives 2%/point.
  // Gear scales with level: a full level-appropriate set gives atkCurve(L) attack (about +15% at L1-10 rising
  // smoothly to about +115% at L100) and defCurve(L) damage reduction (8% -> 30%). The caps rise with level too.
  // Hordes compensate for *typical* gear (typical x curve) so geared fights stay ~5 turns; no-gear players
  // still win at their level, just less often.
  gear: { atkLow: 0.15, atkHigh: 1.15, atkPow: 1.3, defLow: 0.08, defHigh: 0.30, capOver: 1.05,
    typical: 0.8, hpComp: 0.45, dmgComp: 1.8, eliteEase: 0.27, overPress: 1.2 },
  // Per-horde creature multipliers (on top of CREATURE_BASE), used to even out trait/elite combos.
  creatureTune: {
    moss_court: { elite: { hp: 0.95, atk: 1.0 } },   // Regrow stretches long elite fights
    fly_court: { elite: { hp: 0.98, atk: 0.98 } },     // Swarm extra hits
    drowned_tide: { elite: { hp: 0.99, atk: 1.0 } },
    velvet_masque: { elite: { hp: 0.9, atk: 0.97 } } // Veil dodges + top-band scaling
  },
  creatureWeights: { grunt: 45, caster: 25, skirmisher: 22, elite: 8 },
  // 3D art manifest URL. Ko's art lives in /workspace/lifecraft/art (not under the site root yet), so this stays
  // null (no request, no 404) until it's served; then set "art/manifest.json". Falls back to 2D art either way.
  artManifest: "art/manifest.json", artRoot: "assets/sprites/hordes/", // site-root manifest (battle_ui art under assets/battle/)
  figures: [6, 12],           // 107: true hordes, 6–12 figures, band-scaled in makeHorde
  // combat
  foeHpBase: 28, foeHpPerLvl: 7,
  youHpBase: 60.7, youHpPerLvl: 13.8, youHpPerSkill: 5.5, // new player = 80 (was 22/5/2 = 29), x2.76
  hpVersion: 2, oldHp: { base: 22, perLvl: 5, perSkill: 2 }, // for save migration
  regenEveryMs: 3000, regenAmount: 1, // free-roam regen outside battle (rest bonus stacks on top)
  strikeBase: 3, strikePerLvl: 1, strikeRand: 3, strikePerSkill: 0.06,
  foeDmgBase: 8.3, foeDmgPerLvl: 3.45, foeDmgRand: 8, foeDmgPerLvlDiff: 0.12, // x2.76 with player HP
  guardTaken: 0.25,          // fraction of a blow taken while guarding
  guardFocus: 1.7,           // next attack multiplier after a guard
  specialMult: 2.6, specialEvery: 3, // class move: ready every N turns
  idleMs: 4500,              // a passive player is struck every idleMs
  potionHeal: 0.45,          // healing potion restores this fraction of max HP
  furyMult: 1.5, furyTurns: 3, // attack potion: next N attacks multiplied
  potionPrice: { heal: 15, fury: 20 },
  potionDropChance: 0.6,     // extra potion on a win (on top of the engine's loot chest)
  defeatHpRestore: 1.0,      // losing = not winning: HP restored to this fraction of max (1 = full); nothing else changes
  restAfterMs: 60 * 1000,    // no movement for this long = resting
  restMoveMeters: 8,
  restRegenPerMin: 0.2,      // fraction of max HP regained per minute of rest
  animMs: 380,
  battleFigures: 6,          // 107: max echo ranks drawn in the battle arena
  critChance: 0.12,               // snappy turn animations
  // Randomized battle gear drops. Item level = player level + randint(ilvlBelow..ilvlAbove), min 1.
  // Ko decided (2026-10-18): drops range player level -10..+10 (min 1). MASTER-CHECKLIST §6 still says "at or under
  // the character level" and needs Lily to update it. Rolls count by rarity; values scale with ilvl.
  loot: {
    ilvlBelow: -10, ilvlAbove: 10,
    rarities: [ // weight, roll count; "Common"/"Rare"/"Epic" match engine.js names
      { id: "Common", w: 50, rolls: 1 }, { id: "Uncommon", w: 26, rolls: 2 }, { id: "Rare", w: 14, rolls: 2 },
      { id: "Epic", w: 7, rolls: 3 }, { id: "Legendary", w: 2.5, rolls: 4 }, { id: "Mythic", w: 0.5, rolls: 5 }],
    rarityMult: { Common: 0.8, Uncommon: 0.9, Rare: 1, Epic: 1.1, Legendary: 1.25, Mythic: 1.4 },
    // per-roll ranges at item level L (pct values are %): atk ~ atkCurve(L)/6 per roll so a full set ~ the curve
    stats: { atk: { w: 30, unit: "%", label: "Attack" }, ward: { w: 22, unit: "", label: "Ward" },
      crit: { w: 16, unit: "%", label: "Crit" }, hp: { w: 20, unit: "", label: "Max HP" }, dodge: { w: 12, unit: "%", label: "Dodge" } },
    caps: { crit: 0.15, dodge: 0.10, hpFrac: 0.5 } // battle caps on summed rolls
  },
  // The four demon lords. Each rules two hordes and lends them a subtle aura (keeps fights ~5 turns).
  // As the weekly boss the lords rotate by ISO week number mod 4 (order below), each with a signature trait + attacks.
  lords: {
    lucifer: { name: "Lucifer", title: "the Fallen Light", sin: "Pride", sigil: "✶", color: "#f3d27a", hordes: ["velvet_masque", "fallen_choir"],
      lore: "Once the brightest of all, he fell rather than kneel. His legions dance and sing to his pride.",
      aura: { id: "pride", name: "Pride", tip: "Lucifer's pride: while above half health, his hordes take 3% less damage.", above: 0.5, dmgTaken: 0.97 },
      boss: { name: "Lucifer, the Morning Star", trait: { id: "morningstar", icon: "✶", name: "Morning Star", tip: "Every third blow is the Fall of Light: a radiant strike for heavy damage.", every: 3, mult: 1.6 },
        attacks: [{ id: "scorn", name: "Scornful gaze", mult: 1 }, { id: "wing", name: "Wing of embers", mult: 1.1, w: 0.6 }], fall: "Fall of Light" } },
    beelzebub: { name: "Beelzebub", title: "Lord of Flies", sin: "Gluttony", sigil: "🜏", color: "#9bc24a", hordes: ["fly_court", "bone_file"],
      lore: "The Lord of Flies feasts on rot. Where his court passes, nothing is left but bones and buzzing.",
      aura: { id: "gluttony", name: "Gluttony", tip: "Beelzebub's hunger: his hordes heal for a twentieth of the damage they deal.", steal: 0.05 },
      boss: { name: "Beelzebub, Lord of Flies", trait: { id: "plaguefeast", icon: "🪰", name: "Plague Feast", tip: "He devours: heals for a quarter of every blow he lands.", steal: 0.25 },
        attacks: [{ id: "swarm", name: "Devouring swarm", mult: 1 }, { id: "maw", name: "The thousand mouths", mult: 1.25, w: 0.4 }] } },
    belial: { name: "Belial", title: "the Lawless", sin: "Deceit", sigil: "⛧", color: "#ff6a2a", hordes: ["iron_shades", "ash_walkers"],
      lore: "Prince of lies and war, bound by no law. Iron and fire march under his broken banner.",
      aura: { id: "war", name: "War", tip: "Belial's war-drums: his hordes strike 3% harder.", atk: 1.03 },
      boss: { name: "Belial, the Lawless", trait: { id: "hellfire", icon: "🔥", name: "Hellfire Pact", tip: "His fire clings: every blow burns you for a while after.", burnFrac: 0.035, burnTurns: 3 },
        attacks: [{ id: "oath", name: "Broken oath", mult: 1 }, { id: "warbrand", name: "War brand", mult: 1.2, w: 0.5 }] } },
    leviathan: { name: "Leviathan", title: "Serpent of the Abyss", sin: "Envy", sigil: "🜄", color: "#3fb6d8", hordes: ["drowned_tide", "moss_court"],
      lore: "The coiled serpent of the deep envies all that lives in light, and drags it down.",
      aura: { id: "envy", name: "Envy", tip: "Leviathan's envy: after you land a critical hit, his horde's next blow hits 15% harder.", afterCrit: 1.15 },
      boss: { name: "Leviathan, Serpent of the Abyss", trait: { id: "coils", icon: "🌊", name: "Abyssal Coils", tip: "The coils crush: Guard blocks less and potions heal 30% less.", guardTaken: 0.45, healMult: 0.7 },
        attacks: [{ id: "coil", name: "Crushing coil", mult: 1 }, { id: "maelstrom", name: "Maelstrom", mult: 1.25, w: 0.4 }] } }
  },
  lordOrder: ["lucifer", "beelzebub", "belial", "leviathan"],
  // Shadow Self: a recurring rival mirroring your class, gear and level (slightly ahead). Reaching a gate level stops
  // XP past the gate (banked, not lost) until the Shadow is beaten; then the bank is released. L100 is the final boss.
  shadow: { enabled: true, gates: [10, 25, 40, 60, 80, 100], ahead: 1, hpMult: 1.8, atkMult: 0.51, atkLvlEase: 0.09, mirrorEvery: 3, mirrorMult: 1.7,
    gearMirror: 0.5, xpMult: 4, goldMult: 4, minRarity: "Epic", finalRarity: "Mythic", finalTitle: "Shadowbane",
    taunts: [
      ["You look tired. I don't get tired.", "Every step you take, I take first.", "Go on. Strike. I know how you'll do it."],
      ["Back again? I was getting bored waiting.", "You still swing the same way. I learned.", "Your gear fits me better."],
      ["How many times will you crawl back?", "I am what you hide. I am winning.", "Kneel and I'll make it quick."],
      ["You can't beat yourself. You never could.", "Every loss you've had, I kept.", "This is the last time you stand."]
    ],
    mirrorRewards: {
      10:  { title: "Glassbreaker",    aura: "prism-spark",   auraName: "Prism Spark" },
      25:  { title: "Mirrorwalker",    aura: "silver-halo",   auraName: "Silver Reflection" },
      40:  { title: "Twinbane",        aura: "twin-flame",    auraName: "Twin Flame" },
      60:  { title: "Glass Sovereign", aura: "radiant-shard", auraName: "Radiant Shard" },
      80:  { title: "Eclipse Mirror",  aura: "eclipse-crown", auraName: "Eclipse Crown" },
      100: { title: "Shadowbane",      aura: "unbound-prism", auraName: "Unbound Prism" }
    },
    mirrorTaunts: {
      haloed: [
        ["Step through the glass, villain. Let's see how long that swagger lasts.", "I am who you could have been. Show me your worst.", "A halo suits you better than ash. Prove me wrong."],
        ["Back at the mirror? Good. Redemption hits harder the second time.", "You still swing for the shadows. I know every tell.", "The plaza watches. Let us give them a clean duel."],
        ["Every shortcut you took made me brighter.", "Drop the grin and face your better half.", "This mirror does not crack for bluster."],
        ["Final reflection. Light against ember — let us settle who wears the crown.", "Everything you threw away is standing right here.", "One last duel in the glass. Give me everything you have."]
      ],
      horned: [
        ["Look at you, playing hero. Step into the glass and prove it.", "Every polite word you spoke fed my horns.", "Go on, saint. Strike first — I know your rhythm."],
        ["Back at the mirror? I was getting bored being the fun twin.", "Still fighting polite? That is why I am winning.", "Your gear looks sharper with horns."],
        ["All that virtue and you still came back to brawl.", "I am the part of you that never says sorry.", "Kneel to the glass, or break it."],
        ["Final reflection. Let us see if a saint can outlast their own menace.", "Every doubt you buried is standing right here.", "Last mirror, last laugh. Come and take it."]
      ]
    } },
  lordArtRoot: "assets/lords/", lordManifest: "assets/sprites/manifest.json", // ArtBot lords.<id> {dir, frames, sigil, banner, height_m}
  // Weekly boss: one per ISO week, horde picked deterministically from the week key (seeded), beatable once per week.
  boss: { enabled: true, hpMult: 1.15, hpPerLvl: 0.004, atkMult: 0.5, levelAdd: 0, xpMult: 3, goldMult: 3, minRarity: "Epic",
    spawnMin: 120, saveKey: "bossWins",
    names: {} }, // boss names now come from HORDE_CONFIG.lords[*].boss
  // ArtBot battle UI art (artbot branch). Looked up in manifest.battle_ui[key] first, then these default paths.
  // Missing files fall back to CSS. Keys: frame_<tier>, badge_<tier>, icon_<stat>, loot_<tier> (atlas dir), boss_overlay.
  battleUi: { root: "assets/battle/", bossOverlay: "assets/battle/boss_overlay/", altRoots: ["art/battle/", "art/hordes/_boss_overlay/"] },
  // rewards on a win (engine adds a random loot chest)
  xpBase: 24, xpPerLvl: 5, goldBase: 10, goldPerLvl: 2
};

// Roster: 8 hordes x 4 creatures (stable ids grunt/caster/skirmisher/elite). Archetype stats are multipliers on
// the level formulas (hp, atk), def = fraction of player damage absorbed, speed > 1 = chance of a quick
// follow-up hit ((speed-1) * 0.5 at half damage). Attacks: mult on base damage, w = pick weight.
const CREATURE_BASE = {
  grunt: { hp: 1.0, atk: 1.0, def: 0.0, speed: 1.0 },
  caster: { hp: 0.85, atk: 1.08, def: 0.0, speed: 1.0 },
  skirmisher: { hp: 0.85, atk: 0.85, def: 0.05, speed: 1.4 },
  elite: { hp: 1.12, atk: 1.04, def: 0.04, speed: 1.1 }
};
const HORDE_ROSTER = {
  ash_walkers: { name: "Ash Walkers", img: "assets/horde-ash.png", creatures: {
    grunt: { name: "Cinder Husk", attacks: [{ id: "claw", name: "Ash claw", mult: 1 }] },
    caster: { name: "Ember Speaker", attacks: [{ id: "spit", name: "Coal spit", mult: 1 }, { id: "smoke", name: "Choking smoke", mult: 0.8, w: 0.5 }] },
    skirmisher: { name: "Soot Runner", attacks: [{ id: "slash", name: "Running slash", mult: 1 }] },
    elite: { name: "Pyre Warden of Belial", attacks: [{ id: "brand", name: "Brand", mult: 1 }, { id: "flare", name: "Pyre flare", mult: 1.3, w: 0.35 }] } } },
  bone_file: { name: "Bone File", img: "assets/horde-bone.png", creatures: {
    grunt: { name: "Rattle Guard", attacks: [{ id: "jab", name: "Femur jab", mult: 1 }] },
    caster: { name: "Marrow Cantor", attacks: [{ id: "hex", name: "Brittle hex", mult: 1 }] },
    skirmisher: { name: "Knuckle Pike", attacks: [{ id: "pike", name: "Pike thrust", mult: 1 }, { id: "trip", name: "Trip", mult: 0.7, w: 0.5 }] },
    elite: { name: "Rot-Feast Captain", attacks: [{ id: "cleave", name: "Rib cleave", mult: 1 }, { id: "volley", name: "Bone volley", mult: 1.3, w: 0.35 }] } } },
  iron_shades: { name: "Iron Shades", img: "assets/horde-iron.png", creatures: {
    grunt: { name: "Rust Shade", attacks: [{ id: "bash", name: "Gauntlet bash", mult: 1 }] },
    caster: { name: "Lie-Smith", attacks: [{ id: "slag", name: "Slag lash", mult: 1 }] },
    skirmisher: { name: "Chain Wraith", attacks: [{ id: "chain", name: "Chain whip", mult: 1 }] },
    elite: { name: "Warlord of Belial", attacks: [{ id: "hammer", name: "Hammerfall", mult: 1 }, { id: "quake", name: "Anvil quake", mult: 1.3, w: 0.35 }] } } },
  moss_court: { name: "Moss Court", img: "assets/horde-moss.png", creatures: {
    grunt: { name: "Kelp Courtier", attacks: [{ id: "grasp", name: "Root grasp", mult: 1 }] },
    caster: { name: "Spore Herald", attacks: [{ id: "spores", name: "Spore cloud", mult: 1 }, { id: "rot", name: "Rot curse", mult: 0.85, w: 0.5 }] },
    skirmisher: { name: "Thorn Page", attacks: [{ id: "thorn", name: "Thorn dart", mult: 1 }] },
    elite: { name: "Coveting Regent", attacks: [{ id: "crown", name: "Crown of thorns", mult: 1 }, { id: "bloom", name: "Grave bloom", mult: 1.3, w: 0.35 }] } } },
  fallen_choir: { name: "Fallen Choir", img: "assets/horde-bone.png", creatures: {
    grunt: { name: "Hollow Chorister", attacks: [{ id: "wail", name: "Wail", mult: 1 }] },
    caster: { name: "Dirge Cantor", attacks: [{ id: "dirge", name: "Dirge", mult: 1 }, { id: "hush", name: "Deadly hush", mult: 0.85, w: 0.5 }] },
    skirmisher: { name: "Bell Shade", attacks: [{ id: "toll", name: "Toll strike", mult: 1 }] },
    elite: { name: "Choirmaster of the Fall", attacks: [{ id: "requiem", name: "Requiem", mult: 1 }, { id: "crescendo", name: "Crescendo", mult: 1.3, w: 0.35 }] } } },
  fly_court: { name: "Fly Court", img: "assets/horde-moss.png", creatures: {
    grunt: { name: "Glutton Footman", attacks: [{ id: "bite", name: "Bite", mult: 1 }] },
    caster: { name: "Swarm Caller", attacks: [{ id: "swarm", name: "Swarm", mult: 1 }] },
    skirmisher: { name: "Gnat Lancer", attacks: [{ id: "lance", name: "Darting lance", mult: 1 }, { id: "buzz", name: "Buzzing feint", mult: 0.7, w: 0.5 }] },
    elite: { name: "Seneschal of Flies", attacks: [{ id: "plague", name: "Plague breath", mult: 1 }, { id: "court", name: "Court descends", mult: 1.3, w: 0.35 }] } } },
  drowned_tide: { name: "Drowned Tide", img: "assets/horde-iron.png", creatures: {
    grunt: { name: "Brine Thrall", attacks: [{ id: "drag", name: "Drag under", mult: 1 }] },
    caster: { name: "Undertow Seer", attacks: [{ id: "surge", name: "Surge", mult: 1 }] },
    skirmisher: { name: "Eel Cutter", attacks: [{ id: "cut", name: "Eel cut", mult: 1 }] },
    elite: { name: "Tide Admiral", attacks: [{ id: "anchor", name: "Anchor swing", mult: 1 }, { id: "flood", name: "Flood", mult: 1.3, w: 0.35 }] } } },
  velvet_masque: { name: "Velvet Masque", img: "assets/horde-ash.png", creatures: {
    grunt: { name: "Masked Reveller", attacks: [{ id: "stab", name: "Fan blade", mult: 1 }] },
    caster: { name: "Velvet Mesmer", attacks: [{ id: "glamour", name: "Glamour", mult: 1 }, { id: "waltz", name: "Death waltz", mult: 0.85, w: 0.5 }] },
    skirmisher: { name: "Harlequin Knife", attacks: [{ id: "knife", name: "Flicker knife", mult: 1 }] },
    elite: { name: "Herald of the Morning Star", attacks: [{ id: "unmask", name: "Unmasking", mult: 1 }, { id: "finale", name: "Grand finale", mult: 1.3, w: 0.35 }] } } }
};
const CREATURE_IDS = ["grunt", "caster", "skirmisher", "elite"];
function bandFor(level) { const B = HORDE_CONFIG.bands; return B.find((b) => level >= b.min && level <= b.max) || B[B.length - 1]; }
function weighted(entries, rng) { const tot = entries.reduce((a, e) => a + e[1], 0); let r = (rng || Math.random)() * tot; for (const e of entries) { r -= e[1]; if (r < 0) return e[0]; } return entries[entries.length - 1][0]; }
function pickCreature(rng) { return weighted(CREATURE_IDS.map((id) => [id, HORDE_CONFIG.creatureWeights[id] || 0]), rng); }
// Full creature stats for (horde, creature, band); exported for tests/sims.
function creatureStats(hordeId, creatureId, band) {
  const H = HORDE_ROSTER[hordeId] || HORDE_ROSTER.ash_walkers, c = H.creatures[creatureId] || H.creatures.grunt, a = CREATURE_BASE[creatureId] || CREATURE_BASE.grunt;
  const k = 1 + HORDE_CONFIG.bandScale * Math.max(0, (band || 1) - 1);
  const t = ((HORDE_CONFIG.creatureTune || {})[hordeId] || {})[creatureId] || {};
  return { hordeId, creatureId, name: typeof BESTIARY_LORE !== "undefined" ? finalCreatureName(hordeId, creatureId, c.name) : c.name, attacks: c.attacks, hp: a.hp * k * (t.hp || 1), atk: a.atk * k * (t.atk || 1), def: a.def, speed: a.speed };
}
// Optional 3D art manifest (Ko's art/manifest.json), read once at runtime, fully guarded.
const ART = { manifest: null, tried: false, frames: {} };
// ---- ArtBot battle UI hooks (guarded; CSS fallback when a file or manifest entry is missing) ----
const STAT_ICON = { atk: "attack", ward: "ward", crit: "crit", hp: "max_hp", dodge: "dodge" };
// Keys: frame_<tier>, badge_<tier>, icon_<stat>, loot_<tier> (sprite {dir,atlas,frames}), boss_overlay (sprite).
// Reads ArtBot's manifest.battle_ui (frames/badges/stat_icons/loot_reveal/boss_overlay, loot_<tier>_128 for phones);
// falls back to the artbot-branch default paths under HORDE_CONFIG.battleUi.root.
function smallScreen() { return typeof innerWidth === "number" && innerWidth < 600; }
function uiArt(key) {
  const U = HORDE_CONFIG.battleUi, m = ART.manifest && ART.manifest.battle_ui, fix = (f) => f ? (/^(assets|art)\//.test(f) ? f : "art/" + f) : null;
  const sprite = (e) => e && e.dir ? { dir: fix(e.dir).replace(/\/?$/, "/"), atlas: fix(e.atlas), frames: fix(e.frames) } : null;
  let mt;
  if (m) {
    if ((mt = /^frame_(\w+)$/.exec(key)) && m.frames && m.frames[mt[1]]) return fix(m.frames[mt[1]]);
    if ((mt = /^badge_(\w+)$/.exec(key)) && m.badges && m.badges[mt[1]]) return fix(m.badges[mt[1]]);
    if ((mt = /^icon_(\w+)$/.exec(key)) && m.stat_icons && m.stat_icons[mt[1]]) return fix(m.stat_icons[mt[1]]);
    if ((mt = /^loot_(\w+)$/.exec(key))) { const sm = smallScreen() && sprite(m["loot_" + mt[1] + "_128"]); const e = sm || sprite((m.loot_reveal || {})[mt[1]]); if (e) return e; }
    if (key === "boss_overlay" && sprite(m.boss_overlay)) return sprite(m.boss_overlay);
  }
  if (key === "boss_overlay") return { dir: U.bossOverlay, atlas: U.bossOverlay + "atlas.webp", frames: U.bossOverlay + "frames.json" };
  if ((mt = /^loot_(\w+)$/.exec(key))) { const d = U.root + key + "/", sm = smallScreen(); return { dir: d, atlas: d + (sm ? "atlas_128.webp" : "atlas.webp"), frames: d + (sm ? "frames_128.json" : "frames.json") }; }
  return U.root + key + ".webp";
}
// Sprite-sheet player: reveal clip once, then loop clip; additive via mix-blend-mode. Uses frames.json from the dir.
function spriteSheet(el, spec, clipOrder) {
  if (!el || !spec || typeof fetch !== "function") return;
  if (typeof spec === "string") spec = { dir: spec, frames: spec + "frames.json" };
  const use = (fj) => {
    if (!fj || !el.isConnected) return;
    const cols = fj.cols || 8, rows = fj.rows || 4;
    const atlas = spec.atlas || (spec.dir + ((fj.maps && fj.maps.albedo) || "atlas.webp"));
    el.style.backgroundImage = `url("${atlas}")`; el.style.backgroundSize = `${cols * 100}% ${rows * 100}%`;
    el.classList.add("on"); if (fj.additive !== false) el.classList.add("lc-additive");
    const reduce = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
    const clips = (clipOrder || ["reveal", "loop"]).map((k) => (fj.clips || {})[k]).filter(Boolean);
    if (!clips.length) clips.push({ start: 0, count: cols * rows, fps: 12, loop: true });
    let ci = 0, f = 0;
    const show = (n) => { el.style.backgroundPosition = `${(n % cols) / (cols - 1) * 100}% ${Math.floor(n / cols) / (rows - 1) * 100}%`; };
    const tick = () => {
      if (!el.isConnected) return;
      const c = clips[ci]; show(c.start + (reduce ? c.count - 1 : f));
      if (reduce) return;
      f++; if (f >= c.count) { if (ci < clips.length - 1) { ci++; f = 0; } else if (c.loop) f = 0; else return; }
      setTimeout(tick, 1000 / (clips[ci].fps || 12));
    };
    tick();
  };
  const key = spec.frames || spec.dir;
  if (ART.frames[key]) return use(ART.frames[key]);
  try { fetch(spec.frames || spec.dir + "frames.json").then((r) => r.ok ? r.json() : null).then((j) => { if (j) { ART.frames[key] = j; use(j); } }).catch(() => {}); } catch (e) {}
}
// ---- Weekly boss ----
function isoWeek(d) {
  d = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
  const day = d.getUTCDay() || 7; d.setUTCDate(d.getUTCDate() + 4 - day);
  const y0 = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
  return d.getUTCFullYear() + "-W" + String(Math.ceil(((d - y0) / 86400000 + 1) / 7)).padStart(2, "0");
}
function lordOf(hordeId) { const L = HORDE_CONFIG.lords; for (const id of Object.keys(L)) if (L[id].hordes.includes(hordeId)) return id; return null; }
// Lord art: ArtBot sprites manifest (assets/sprites/manifest.json) lords.<id>, paths relative to assets/ (dir) and dir (files).
// Guarded: before/without the manifest we still try assets/lords/<id>/sigil.png + banner.webp; <img> onerror falls back to the emoji sigil.
const LORD_ART = { m: null, tried: false };
function loadLordManifest() {
  if (LORD_ART.tried || typeof fetch !== "function" || !HORDE_CONFIG.lordManifest) return; LORD_ART.tried = true;
  try { fetch(HORDE_CONFIG.lordManifest, { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).then((j) => { if (j && j.lords) LORD_ART.m = j.lords; if (j && j.stalkers) LORD_ART.stalkers = j.stalkers; if (j && j.entries) LORD_ART.entries = j.entries; }).catch(() => {}); } catch (e) {}
}
function lordArt(lordId) {
  loadLordManifest();
  const m = LORD_ART.m || (ART.manifest && (ART.manifest.lords || (ART.manifest.battle_ui || {}).lords)), e = m && m[lordId];
  const root = (x) => /^(assets|art)\//.test(x) ? x : "assets/" + x;
  const dir = e && e.dir ? root(e.dir).replace(/\/?$/, "/") : HORDE_CONFIG.lordArtRoot + lordId + "/";
  const f = (x, d) => { x = x || d; return x ? (/^(assets|art)\//.test(x) ? x : dir + x) : null; };
  const sprite = e && e.frames ? { dir, frames: f(e.frames), atlas: e.atlas ? f(e.atlas) : null, clips: e.clips || null, views: e.views || null, height_m: e.height_m || null } : null;
  return { dir, title: e && e.title || null, sigil: f(e && e.sigil, "sigil.png"), banner: f(e && e.banner, "banner.webp"), sprite, overlay: sprite || uiArt("boss_overlay"), fromManifest: !!e };
}
// Lords rotate weekly: ISO week number mod 4 over HORDE_CONFIG.lordOrder.
function weeklyBoss(date) {
  const week = isoWeek(date || new Date()), n = parseInt(week.split("-W")[1], 10) || 0;
  const O = HORDE_CONFIG.lordOrder, lordId = O[n % O.length], lord = HORDE_CONFIG.lords[lordId];
  return { week, lordId, hordeId: lord.hordes[0], name: lord.boss.name };
}
// bossWins save: { "<ISO week>": timestamp | true (legacy) | {t, lordId} }. Migration keeps old weeks as beaten.
function bossWinsState() {
  if (typeof state === "undefined" || !state) return {};
  const k = HORDE_CONFIG.boss.saveKey, w = state[k] && typeof state[k] === "object" ? state[k] : {};
  for (const wk of Object.keys(w)) { const v = w[wk]; if (v === true || typeof v === "number") w[wk] = { t: typeof v === "number" ? v : 0, lordId: null }; else if (!v || typeof v !== "object") delete w[wk]; }
  state[k] = w; return w;
}
function bossBeaten(week) { return !!bossWinsState()[week || weeklyBoss().week]; }
function ensureBoss() {
  const B = HORDE_CONFIG.boss;
  if (!B.enabled || typeof FIELD === "undefined") return null;
  const wb = weeklyBoss();
  FIELD.hordes = FIELD.hordes; // keep reference
  for (let i = FIELD.hordes.length - 1; i >= 0; i--) if (FIELD.hordes[i].boss && FIELD.hordes[i].week !== wb.week) FIELD.hordes.splice(i, 1); // old week's boss leaves
  if (bossBeaten(wb.week) || FIELD.hordes.some((h) => h.boss)) return FIELD.hordes.find((h) => h.boss) || null;
  const spot = hordeSpot();
  if (!spot) return null;
  const R = HORDE_ROSTER[wb.hordeId], level = Math.max(1, (state.level || 1) + B.levelAdd);
  const h = { id: "boss-" + wb.week, boss: true, week: wb.week, lordId: wb.lordId, kind: wb.hordeId, hordeId: wb.hordeId, band: bandFor(level).band, base: wb.name,
    name: HORDE_CONFIG.lords[wb.lordId].sigil + " " + wb.name + " · Weekly Boss · Lvl " + level, level, count: 9, img: R.img, ...spot };
  FIELD.hordes.push(h);
  return h;
}
function loadArtManifest() {
  if (ART.tried || typeof fetch !== "function") return; ART.tried = true;
  if (!HORDE_CONFIG.artManifest) return;
  try { fetch(HORDE_CONFIG.artManifest, { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).then((m) => { if (m && typeof m === "object") ART.manifest = m; }).catch(() => {}); } catch (e) {}
}
function artFor(hordeId, creatureId) {
  const dir = HORDE_CONFIG.artRoot + hordeId + "/" + creatureId + "/";
  const m = ART.manifest && ART.manifest.hordes;
  const e = m && (m["horde_" + hordeId + "_" + creatureId] || m[hordeId + "/" + creatureId] || m["horde_" + hordeId]);
  return { dir, model: e && e.file ? "art/" + e.file : null, animated: !!(e && e.animated), fallback: (HORDE_ROSTER[hordeId] || {}).img || "assets/horde-ash.png" };
}
// ---- Haptics: navigator.vibrate on crits/defeat/victory. No vibration option existed, so battle.js owns one
// (localStorage "lifecraft.vibrate", default on; toggle in the Satchel). Silently skipped where unsupported.
const HAPTICS = {
  patterns: { crit: [35], defeat: [90, 60, 90, 60, 180], victory: [40, 40, 90], lordfall: [60, 40, 120, 40, 260] },
  get on() { try { return localStorage.getItem("lifecraft.vibrate") !== "0"; } catch (e) { return true; } },
  set(on) { try { localStorage.setItem("lifecraft.vibrate", on ? "1" : "0"); } catch (e) {} },
  log: [],
  buzz(kind) {
    const p = this.patterns[kind];
    if (!p || !this.on) return false;
    const nav = typeof navigator !== "undefined" ? navigator : null;
    if (!nav || typeof nav.vibrate !== "function") return false;
    try { nav.vibrate(p); this.log.push(kind); return true; } catch (e) { return false; }
  }
};
let battle = null;
const LCCurrent = { v: null }; // last encounter's creature (stays after the fight for UI/tests)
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
  fallback: { special: "hit", injured: null, buy: "win", attack: "hit", hit: "startle", crit: "level", miss: "croak", potion: "win", mythic: "level", victory: "win", defeat: "croak", loot: "win", levelup: "level" },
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
// Seeded PRNG for spawn placement. A saved seed (HORDE_CONFIG.seed or localStorage
// "lifecraft.hordeSeed") reproduces layouts; otherwise each load gets a fresh seed.
function mulberry32(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function hordeSeed() {
  let saved = HORDE_CONFIG.seed;
  try { if (saved == null) { const v = localStorage.getItem(HORDE_CONFIG.seedKey); if (v != null && v !== "") saved = Number(v); } } catch (e) {}
  return Number.isFinite(saved) ? saved >>> 0 : (Math.random() * 4294967296) >>> 0;
}
let hordeRng = Math.random;
function hordeLevel() {
  const o = HORDE_CONFIG.levelOffsets;
  return Math.max(1, (state.level || 1) + o[Math.floor(hordeRng() * o.length)]);
}
// Map hooks from mapwalk.js (Lily). All optional and guarded; shapes accepted: {lat,lng} or [lat,lng].
function mapPt(p) {
  if (!p) return null;
  const lat = Array.isArray(p) ? p[0] : p.lat, lng = Array.isArray(p) ? p[1] : (p.lng != null ? p.lng : p.lon);
  return Number.isFinite(+lat) && Number.isFinite(+lng) ? { lat: +lat, lng: +lng } : null;
}
function mapEdgePoints(center, radius) {
  const M = window.LifeCraftMap;
  if (!M || typeof M.edgePoints !== "function") return [];
  try { const r = M.edgePoints(center.lat, center.lng, radius); return Array.isArray(r) ? r.map(mapPt).filter(Boolean) : []; } catch (e) { return []; }
}
function mapRandomWalkable(center, minM, maxM) {
  const M = window.LifeCraftMap;
  if (!M || typeof M.randomWalkablePoint !== "function") return null;
  try { return mapPt(M.randomWalkablePoint({ lat: center.lat, lng: center.lng }, minM, maxM)); } catch (e) { return null; }
}
function walkable(p) {
  const M = window.LifeCraftMap;
  if (!M || typeof M.isWalkable !== "function") return true; // map hook missing: accept
  try { return M.isWalkable(p.lat, p.lng) !== false; } catch (e) { return true; }
}
// Rejection sampling (Poisson-disc style): uniform-by-area random bearing/distance in
// [spawnMin, spawnMax] around the player, kept only if walkable and >= minGap from every
// other horde (and, on respawn, >= respawnMove from the old spot). After spawnTries the gap is
// relaxed to minGap*relaxGap for spawnRelaxTries more; then null (caller falls back).
function hordeSpot(skip) {
  const C = HORDE_CONFIG, c = hordeCenter(), me = stand(), rng = hordeRng;
  const others = FIELD.hordes.filter((h) => h !== skip);
  const total = C.spawnTries + C.spawnRelaxTries;
  const ok = (p, gap) => {
    if (!p) return false;
    const d = meters(me, p);
    if (d < C.spawnMin || d > C.spawnMax) return false;
    if (skip && meters(p, skip) < C.respawnMove) return false;
    if (!others.every((h) => meters(p, h) >= gap)) return false;
    return walkable(p);
  };
  // Road/park-edge candidates (shuffled with the seeded rng), mixed with random sampling.
  const edges = C.preferEdges > 0 ? mapEdgePoints(me, C.edgeRadius) : [];
  for (let i = edges.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [edges[i], edges[j]] = [edges[j], edges[i]]; }
  let pick = null;
  for (let t = 0; t < total && !pick; t++) {
    const gap = t < C.spawnTries ? C.minGap : C.minGap * C.relaxGap;
    let p;
    if (edges.length && rng() < C.preferEdges) { p = edges.pop(); p.edge = true; }
    else {
      const ang = rng() * Math.PI * 2;
      const r = Math.sqrt(C.spawnMin * C.spawnMin + rng() * (C.spawnMax * C.spawnMax - C.spawnMin * C.spawnMin));
      p = shift(me.lat, me.lng, Math.sin(ang) * r, Math.cos(ang) * r);
    }
    if (ok(p, gap)) pick = p;
  }
  // Fallback before giving up: ask the map for any walkable point in range (a few tries).
  for (let t = 0; t < 5 && !pick; t++) { const p = mapRandomWalkable(me, C.spawnMin, C.spawnMax); if (ok(p, C.minGap * C.relaxGap)) { p.fallback = true; pick = p; } }
  hordeSpot.misses = (hordeSpot.misses || 0) + (pick ? 0 : 1);
  if (!pick) return null;
  const kx = Math.cos(c.lat * Math.PI / 180) * 111320;
  return { lat: pick.lat, lng: pick.lng, edge: !!pick.edge, fallback: !!pick.fallback, _e: (pick.lng - c.lng) * kx, _n: (pick.lat - c.lat) * 111320 };
}
function makeHorde(skip) {
  const C = HORDE_CONFIG;
  const level = hordeLevel();
  const bi = C.bands.indexOf(bandFor(level));
  const pickBand = hordeRng() < C.bandMix ? C.bands[Math.max(0, Math.min(C.bands.length - 1, bi + (hordeRng() < 0.5 ? -1 : 1)))] : C.bands[bi];
  const R = HORDE_ROSTER[pickBand.horde];
  const k = { kind: pickBand.horde, name: R.name, img: R.img };
  const band = bandFor(level).band, lo = Math.min(C.figures[1] - 2, C.figures[0] + Math.floor((band - 1) / 2)), hi = Math.min(C.figures[1], lo + 3);
  const count = lo + Math.floor(hordeRng() * (hi - lo + 1));
  const spot = hordeSpot(skip);
  if (!spot) return null;
  return { id: "h" + (++hordeSeq), kind: k.kind, hordeId: k.kind, band: bandFor(level).band, base: k.name, name: k.name + " · Lvl " + level, level, count, img: k.img, ...spot };
}
function respawnHorde(id) {
  const i = FIELD.hordes.findIndex((h) => h.id === id);
  if (i < 0) return null;
  const fresh = makeHorde(FIELD.hordes[i]);
  if (!fresh) { FIELD.hordes.splice(i, 1); setTimeout(topUpHordes, HORDE_CONFIG.retryMs); return null; } // no valid spot now: drop it, retry later
  FIELD.hordes.splice(i, 1, fresh);
  return fresh;
}
function initHordes() {
  if (initHordes.done || typeof FIELD === "undefined") return;
  initHordes.done = true;
  FIELD.hordes.length = 0;
  hordeSeed.value = hordeSeed();
  hordeRng = mulberry32(hordeSeed.value);
  topUpHordes(true);
  setInterval(wanderHorde, HORDE_CONFIG.wanderMs);
  if (typeof paintWorld === "function") try { paintWorld(); } catch (e) {}
}
function topUpHordes(quiet) {
  let guard = HORDE_CONFIG.count * 2;
  while (FIELD.hordes.filter((h) => !h.boss).length < HORDE_CONFIG.count && guard-- > 0) { const h = makeHorde(); if (h) FIELD.hordes.push(h); }
  try { ensureBoss(); } catch (e) {}
  if (FIELD.hordes.filter((h) => !h.boss).length < HORDE_CONFIG.count) setTimeout(topUpHordes, HORDE_CONFIG.retryMs); // e.g. map data still loading
  if (!quiet && typeof paintWorld === "function") try { paintWorld(); } catch (e) {}
}
// When map data arrives, re-check placed hordes (not in battle, not near the player); relocate unwalkable ones.
function revalidateHordes(sliced) {
  if (typeof FIELD === "undefined" || !initHordes.done) return 0;
  const list = FIELD.hordes.slice();
  const t0 = performance.now();
  const start = sliced ? (revalidateHordes.i || 0) : 0;
  let moved = 0, i = 0;
  for (; i < list.length; i++) {
    // A full walkable() pass was ~880 ms on a throttled phone. Cell bursts only spend 8 ms, then continue on idle.
    if (sliced && i > 0 && performance.now() - t0 > 8) break;
    const h = list[(start + i) % list.length];
    if (battle && battle.id === h.id) continue;
    if (meters(stand(), h) < HORDE_CONFIG.revalidateSafeRange) continue;
    if (walkable(h)) continue;
    respawnHorde(h.id); moved++;
  }
  if (sliced) {
    revalidateHordes.i = list.length ? (start + i) % list.length : 0;
    if (i < list.length) revalidateHordesSoon();
  }
  revalidateHordes.last = moved;
  if (moved && typeof paintWorld === "function") try { paintWorld(); } catch (e) {}
  return moved;
}
// Lily perf: OSM cells land in bursts (up to 3 in flight) and each walkable() pass over every horde cost ~880 ms on a
// throttled phone per event. Map-data events from realm fetches (detail.cell) coalesce into one pass when the main thread
// is idle (<= ~1.6 s later); any other mapdata event still revalidates at once. Same result on the latest data.
function lcCoalesce(fn) { let t = 0; return () => { if (t) return; t = setTimeout(() => { const run = () => { t = 0; fn(); }; window.requestIdleCallback ? requestIdleCallback(run, { timeout: 1200 }) : run(); }, 400); }; }
const revalidateHordesSoon = lcCoalesce(() => revalidateHordes(true));
window.addEventListener("lifecraft:mapdata", (e) => (e && e.detail && e.detail.cell ? revalidateHordesSoon() : revalidateHordes()));
(function watchReady() {
  // Also catch dataReady flipping without an event (poll briefly, cheap).
  let was = !!(window.LifeCraftMap && window.LifeCraftMap.dataReady);
  setInterval(() => { const now = !!(window.LifeCraftMap && window.LifeCraftMap.dataReady); if (now && !was) revalidateHordes(); was = now; }, 2000);
})();
function wanderHorde() {
  if (battle) return;
  const far = FIELD.hordes.filter((h) => meters(stand(), h) > HORDE_CONFIG.wanderSafeRange);
  if (!far.length) return;
  respawnHorde(far[Math.floor(Math.random() * far.length)].id);
  if (typeof paintWorld === "function") try { paintWorld(); } catch (e) {}
}
document.addEventListener("DOMContentLoaded", initHordes);

function checkHorde() {
  // Approach only: keep the field topped up. Never auto-open a fight (CombatSim.proximityAutoBattle).
  // The player chooses to engage via requestBattle (map tap / horde tag).
  initHordes();
}

// ---- Engine (pure math via CombatSim; no DOM). rng defaults to Math.random. ----
function scale() {
  const name = state.level >= 70 ? "Deep" : state.level >= 30 ? "Rising" : "Calm";
  return { name };
}
function atkCurve(L) { return CombatSim.atkCurve(L, HORDE_CONFIG.gear); }
function defCurve(L) { return CombatSim.defCurve(L, HORDE_CONFIG.gear); }
function typicalGear(L) { return CombatSim.typicalGear(L, HORDE_CONFIG.gear); }
function battleStats(playerLevel, skills, foeLevel) { return CombatSim.battleStats(playerLevel, skills, foeLevel, HORDE_CONFIG); }
function noviceFight(playerLevel, horde) {
  if (!horde || horde.boss) return false;
  const pl = Math.max(1, playerLevel || 1);
  if (pl > 2) return false;
  // Quest history is not a battle win. Protection lasts until the first recorded fight win.
  try { if (typeof state !== "undefined" && state && state.battleStats && state.battleStats.wins > 0) return false; } catch (e) { return false; }
  return true;
}
function newBattle(horde, playerLevel, skills, creatureId, rng) {
  let level = horde.level || playerLevel;
  const novice = noviceFight(playerLevel, horde);
  if (novice) level = Math.min(level, Math.max(1, playerLevel || 1));
  const s = battleStats(playerLevel, skills, level);
  const hordeId = horde.hordeId || horde.kind || "ash_walkers";
  const cid = horde.boss ? "elite" : (creatureId || pickCreature(rng));
  const cr = creatureStats(hordeId, cid, horde.band || bandFor(level).band);
  // High-level elites ease off a little so ungeared-but-engaged players keep a real chance (gear.eliteEase).
  const ease = cid === "elite" ? 1 - (HORDE_CONFIG.gear.eliteEase || 0) * Math.max(0, Math.min(1, (level - 30) / 70)) : 1;
  const BB = HORDE_CONFIG.boss;
  let foeMax = Math.round(s.foeMax * cr.hp * (horde.boss ? BB.hpMult * (1 + (BB.hpPerLvl || 0) * level) : ease));
  let dmgScale = s.dmgScale * (horde.boss ? BB.atkMult : 1);
  if (novice) {
    // First horde for a brand-new player. Strike-only still wins most equal fights;
    // guarding makes it safer. Later wins use the normal curve.
    foeMax = Math.max(8, Math.round(foeMax * 0.78));
    dmgScale *= 0.66;
  }
  const lordId = horde.lordId || lordOf(hordeId), lord = lordId ? HORDE_CONFIG.lords[lordId] : null;
  const trait = horde.boss && lord ? lord.boss.trait : (HORDE_CONFIG.traits[hordeId] || null);
  const aura = !horde.boss && lord ? lord.aura : null;
  let creature = cr;
  if (horde.boss && lord) creature = { ...cr, id: "boss", name: lord.boss.name, attacks: lord.boss.attacks };
  return { dmgScale, trait, aura, lordId, burn: 0, foeTurns: 0, busy: false, queued: null, id: horde.id, name: horde.name, count: horde.count, img: horde.img, level, hordeId, creatureId: horde.boss && lord ? "boss" : cid, creature,
    boss: !!horde.boss, week: horde.week || null, pl: playerLevel, skills, foe: foeMax, foeMax, you: s.youMax, youMax: s.youMax, turn: 0, focus: false, cd: 0, fury: 0, playerAttacked: false };
}
// action: "strike" | "special" | "guard" | "idle". Returns { dealt, taken, over: "win"|"lose"|null }
// Delegates to CombatSim; restores morning-star fall name from the lord table when needed.
function battleStep(b, action, rng) {
  const r = CombatSim.battleStep(b, action, rng, HORDE_CONFIG);
  if (r && r.events && r.events.indexOf("morningstar") >= 0 && b.lordId) {
    const L = HORDE_CONFIG.lords[b.lordId];
    if (L && L.boss && L.boss.fall) r.atkName = L.boss.fall;
  }
  return r;
}
// Headless sim for tuning: policy(b) -> action. Returns win rate.
function simBattles(playerLevel, foeLevel, policy, n, out, hordeId, creatureId) {
  return CombatSim.simBattles(() => newBattle({ id: "sim", level: foeLevel, hordeId: hordeId || "ash_walkers" }, playerLevel, 0, creatureId || "grunt"), policy, n, out, HORDE_CONFIG);
}
const POLICIES = CombatSim.POLICIES;

function gearBonus(user) {
  // Read-only: equipped gear stats via LifeCraftEngine.totals, scaled by level curves. Ratio 1 = a full
  // level-appropriate set (~5.7 x (1 + L/8) main stat; Ward ~ 1 + L/25 from boots/side stats).
  const G = HORDE_CONFIG.gear, out = { atk: 0, def: 0, main: 0, ward: 0, crit: 0, hp: 0, dodge: 0 };
  try {
    const E = typeof LifeCraftEngine !== "undefined" ? LifeCraftEngine : null;
    if (!E || typeof E.totals !== "function" || !user) return out;
    const st = (E.totals(user) || {}).stats || {};
    const cls = (E.CLASSES || {})[user.className];
    const L = Math.max(1, user.level || 1);
    out.main = (cls && st[cls.stat]) || 0; out.ward = st.Ward || 0;
    const ar = out.main / (5.7 * (1 + L / 8)), wr = out.ward / (1 + L / 25);
    out.atk = Math.min(atkCurve(L) * G.capOver, Math.max(0, atkCurve(L) * ar));
    out.def = Math.min(defCurve(L) * G.capOver, Math.max(0, defCurve(L) * Math.min(1, wr)));
  } catch (e) {}
  try { // random rolls on equipped drops: atk% and Ward add (still under the level caps); crit/dodge/hp capped
    if (!user) return out;
    const L = Math.max(1, user.level || 1), R = equippedRolls(user), K = HORDE_CONFIG.loot.caps;
    out.atk = Math.min(atkCurve(L) * G.capOver, out.atk + R.atk / 100);
    out.def = Math.min(defCurve(L) * G.capOver, out.def + defCurve(L) * R.ward / (1 + L / 25) / 4);
    out.crit = Math.min(K.crit, R.crit / 100); out.dodge = Math.min(K.dodge, R.dodge / 100);
    out.hp = Math.round(Math.min(R.hp, (HORDE_CONFIG.youHpBase + L * HORDE_CONFIG.youHpPerLvl) * K.hpFrac));
  } catch (e) {}
  return out;
}
// ---- Randomized gear drops (battle/boss loot; engine.js generateLoot is untouched, see GEAR-RANDOM-SPEC.md) ----
const RARITY_ORDER = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"];
function rarityClass(r) { const k = String(r || "Common").toLowerCase(); return "lc-rarity lc-rarity-" + (RARITY_ORDER.some((x) => x.toLowerCase() === k) ? k : "common"); }
function pickW(list, rng) { const t = list.reduce((a, x) => a + x.w, 0); let r = rng() * t; for (const x of list) { if ((r -= x.w) < 0) return x; } return list[list.length - 1]; }
function rollValue(k, L, mult, rng) {
  const u = 0.7 + rng() * 0.6;
  if (k === "atk") return Math.max(1, Math.round(atkCurve(L) * 100 / 6 * u * mult));
  if (k === "ward") return Math.max(1, Math.round((1 + L / 12) * u * mult));
  if (k === "crit") return Math.max(1, Math.round((1 + L / 40) * u * mult));
  if (k === "hp") return Math.max(1, Math.round((4 + L * 0.6) * u * mult));
  return Math.max(1, Math.round((1 + L / 60) * u * mult)); // dodge
}
function rollLine(r) { const S = HORDE_CONFIG.loot.stats[r.k]; return `+${r.v}${S.unit} ${S.label}`; }
function rollGear(playerLevel, rng, opts) {
  rng = rng || Math.random; opts = opts || {};
  const C = HORDE_CONFIG.loot, L0 = Math.max(1, playerLevel | 0);
  const ilvl = Math.max(1, L0 + C.ilvlBelow + Math.floor(rng() * (C.ilvlAbove - C.ilvlBelow + 1)) + (opts.ilvlBonus || 0));
  let tier = pickW(C.rarities, rng);
  if (opts.minRarity) { const mi = RARITY_ORDER.indexOf(opts.minRarity); if (RARITY_ORDER.indexOf(tier.id) < mi) tier = C.rarities[mi]; }
  if (opts.rarity) tier = C.rarities.find((x) => x.id === opts.rarity) || tier;
  const pool = Object.entries(C.stats).map(([k, v]) => ({ k, w: v.w })), rolls = [];
  for (let i = 0; i < tier.rolls && pool.length; i++) { const p = pickW(pool, rng); pool.splice(pool.indexOf(p), 1); rolls.push({ k: p.k, v: rollValue(p.k, ilvl, C.rarityMult[tier.id] || 1, rng) }); }
  return { ilvl, rarity: tier.id, rolls, lines: rolls.map(rollLine) };
}
function isGearDrop(d) { return d && (d.type === "GEAR" || d.type === "JEWEL") && d.kind !== "quest-item" && d.kind !== "quest"; }
// Decorate an engine chest with random rolls. Jewels keep rolls on the trinket object (saved in state.trinkets);
// catalog gear is stored by baseItemID, so its rolls go in state.gearRolls[baseItemID] (latest drop wins).
function randomizeDrop(drop, playerLevel, rng, opts) {
  if (!isGearDrop(drop)) return drop;
  const g = rollGear(playerLevel, rng, opts);
  Object.assign(drop, { ilvl: g.ilvl, itemLevel: g.ilvl, rarity: g.rarity, rolls: g.rolls, lines: g.lines, buff: g.lines.join(" · "), randomized: 1 });
  if (drop.type === "GEAR" && typeof state !== "undefined" && state) {
    state.gearRolls = state.gearRolls || {};
    state.gearRolls[drop.baseItemID] = { ilvl: g.ilvl, rarity: g.rarity, rolls: g.rolls };
  }
  return drop;
}
function equippedRolls(user) {
  const out = { atk: 0, ward: 0, crit: 0, hp: 0, dodge: 0 };
  if (!user) return out;
  const eq = user.equipped || {}, add = (rs) => (rs || []).forEach((r) => { if (out[r.k] !== undefined) out[r.k] += r.v; });
  for (const [slot, id] of Object.entries(eq)) {
    const t = (user.trinkets || []).find((p) => p.slot === slot && (p.id || p.baseItemID) === id);
    const copy = user.gearEquip && user.gearItems && user.gearItems[user.gearEquip[slot]]; // per-copy gear (app.js)
    if (t) add(t.rolls); else if (copy && copy.baseItemID === id) add(copy.rolls); else if (user.gearRolls && user.gearRolls[id]) add(user.gearRolls[id].rolls);
  }
  for (const id of user.runes || []) { const c = user.gearEquip && user.gearItems && user.gearItems[user.gearEquip["rune:" + id]]; if (c) add(c.rolls); else if (user.gearRolls && user.gearRolls[id]) add(user.gearRolls[id].rolls); }
  return out;
}
// ---- Player HP, potions, rest (persisted on state; a defeat never touches xp/coins/items) ----
// Max HP includes worn gear (+Max HP rolls) everywhere: the free-roam HP badge, rest and potions, and battle start
// (Lily, inventory pass: gear HP used to exist only inside a fight and was clipped off again afterwards).
function playerMaxHp() { return battleStats(state.level || 1, (state.skills || []).length, 1).youMax + ((gearBonus(state) || {}).hp || 0); }
// Save migration to the 80-HP scale. Idempotent via state.hpVer; keeps HP %, never lowers max.
function migrateHp() {
  const C = HORDE_CONFIG;
  if ((state.hpVer || 1) >= C.hpVersion) return false;
  const newMax = playerMaxHp();
  if (state.hp != null) {
    const L = Math.max(1, state.level || 1), sk = (state.skills || []).length, o = C.oldHp;
    const oldMax = Math.max(1, Math.round(o.base + L * o.perLvl + sk * o.perSkill));
    const pct = Math.max(0, Math.min(1, state.hp / oldMax));
    state.hp = Math.max(1, Math.round(pct * Math.max(newMax, oldMax)));
  }
  state.hpVer = C.hpVersion;
  if (typeof save === "function") try { save(); } catch (e) {}
  return true;
}
function playerHp() { migrateHp(); const m = playerMaxHp(); if (state.hp == null || state.hp > m) state.hp = m; return state.hp; }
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
  if (battle) { rest.regenAcc = 0; return; }
  const m = playerMaxHp();
  // Free-roam regen: +regenAmount every regenEveryMs outside battle.
  rest.regenAcc = (rest.regenAcc || 0) + dt;
  if (rest.regenAcc >= HORDE_CONFIG.regenEveryMs) {
    const n = Math.floor(rest.regenAcc / HORDE_CONFIG.regenEveryMs);
    rest.regenAcc -= n * HORDE_CONFIG.regenEveryMs;
    const hp0 = playerHp();
    if (hp0 < m) { state.hp = Math.min(m, hp0 + n * HORDE_CONFIG.regenAmount); save(); paintSatchelBtn(); }
  }
  if (!isResting()) return;
  const hp = playerHp();
  if (hp >= m) return;
  rest.acc = (rest.acc || 0) + m * HORDE_CONFIG.restRegenPerMin * dt / 60000;
  const gain = Math.floor(rest.acc);
  if (gain > 0) { rest.acc -= gain; state.hp = Math.min(m, hp + gain); save(); paintSatchelBtn(); }
}
window.addEventListener("devicemotion", (e) => { const a = e.accelerationIncludingGravity || e.acceleration; if (a && Math.hypot(a.x || 0, a.y || 0, a.z || 0) >= 13) rest.jolt = Date.now(); }, { passive: true });
setInterval(restTick, 1000);

function paintSatchelBtn() {
  let b = document.getElementById("lc-satchel");
  if (!b) { if (!document.body) return; b = document.createElement("button"); b.id = "lc-satchel"; b.type = "button"; b.addEventListener("click", openSatchel); document.body.appendChild(b); }
  b.setAttribute("aria-label", "Open satchel");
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
  modal.innerHTML = `<div class="cutscene satchel"><div class="eyebrow">SATCHEL</div><h2>Potions</h2><p class="note">HP ${playerHp()} / ${playerMaxHp()}. Gold ${state.coins || 0}. Rest (stand still) to recover HP.</p><div class="lc-hp"><i style="width:${playerHp() / playerMaxHp() * 100}%"></i></div><p>Healing potion ×${p.heal || 0} · Fury potion ×${p.fury || 0}</p><div class="actions"><button class="ghost" data-buy="heal">Buy healing (${P.heal}g)</button><button class="ghost" data-buy="fury">Buy fury (${P.fury}g)</button><label class="toggle lc-vibe"><input type="checkbox" data-vibrate ${HAPTICS.on ? "checked" : ""}> Vibration (crits, wins, defeats)</label>${activeGate() != null ? `<button class="primary lc-shadow-btn" data-shadow-open>🪞 Enter Mirror Portal (L${activeGate()})</button>` : ""}<button class="ghost" data-stats>Battle record</button><button class="ghost" data-bestiary>Bestiary</button><button class="ghost" data-tut>How battles work</button><button class="primary" data-satchel-close>Close</button></div></div>`;
}
document.addEventListener("click", (e) => {
  const vib = e.target.closest && e.target.closest("[data-vibrate]");
  if (vib) { e.stopPropagation(); HAPTICS.set(vib.checked); if (vib.checked) HAPTICS.buzz("crit"); return; }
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
  battle.gear = gearBonus(state);
  if (battle.gear.hp) { battle.youMax += battle.gear.hp; battle.you = Math.min(battle.youMax, battle.you); } // playerHp() already counts gear HP
  loadArtManifest();
  if (battle.boss) { battle.creatureId = "boss"; battle.creature = { ...battle.creature, id: "boss", name: horde.base || "Weekly Boss" }; }
  const cur = { lordId: battle.lordId, lordArt: battle.lordId ? lordArt(battle.lordId) : null, boss: battle.boss, spawnId: horde.id, hordeId: battle.hordeId, creatureId: battle.creatureId, creatureName: battle.creature.name, band: horde.band || bandFor(battle.level).band, level: battle.level, art: artFor(battle.hordeId, battle.creatureId) };
  try { markSeen(battle); save(); } catch (e) {}
  battle.current = cur; LCCurrent.v = cur;
  try { window.dispatchEvent(new CustomEvent("lifecraft:battlecreature", { detail: cur })); } catch (e) {}
  battle.log = battle.creature.name + " leads the " + horde.name + ". Strike first when you are ready. They will not swing until you attack. A loss takes nothing.";
  paintBattle();
  // Do not armIdle() here: enemies never strike before the player's first attack.
  fanfare("gate");
  if (!tutorialSeen()) openTutorial(0);
}
// Map taps, 3D horde tags, overhead/minimap markers come through here. Walk-in proximity
// never auto-opens (checkHorde is approach-only). A tap on a visible horde always starts the fight.
function requestBattle(id) {
  initHordes();
  const horde = (FIELD.hordes || []).find((item) => item.id === id);
  if (!horde) return false;
  openBattle(id);
  return true;
}
function armIdle() {
  const b = battle;
  if (!b) return;
  clearTimeout(b.idleTimer);
  // First-attack-only: no idle auto-strikes until the player has attacked (CombatSim.idleStrikesAllowed).
  if (!CombatSim.idleStrikesAllowed(b)) return;
  if (b.paused) return; // tutorial open: the horde waits; re-armed (full idleMs) when it closes
  b.idleTimer = setTimeout(() => {
    if (battle !== b) return;
    const m = document.getElementById("modal");
    if (m.hidden || !m.querySelector(".lc3d")) { battle = null; lcSound("music", "hub"); return; } // battle screen was closed elsewhere
    if (!b.busy && !b.paused && CombatSim.idleStrikesAllowed(b)) battleAct("idle");
  }, HORDE_CONFIG.idleMs);
}
function flushBattleQueue(b) {
  if (!b || battle !== b) return;
  const q = b.queued;
  const qm = b.queuedMove;
  b.queued = null;
  b.queuedMove = null;
  b.busy = false;
  if (q) { b.pendingMove = qm; battleAct(q); }
  else armIdle();
}
function classMoves() {
  const tree = (typeof TREES !== "undefined" && TREES[state.className]) || [];
  return tree.filter((sk) => sk.move && (state.skills || []).includes(sk.id));
}
function extraMoveButtons(b) {
  const held = classMoves();
  if (held.length < 2) return "";
  return held.slice(0, -1).map((sk) => {
    const left = (b.moveCds && b.moveCds[sk.id]) || 0;
    return `<button class="ghost lc-skill-atk" data-act="special" data-id="${sk.id}" ${left > 0 ? "disabled" : ""}>${esc(sk.move)}${left > 0 ? " (" + left + ")" : ""}</button>`;
  }).join("");
}
function battleAct(action) {
  const b = battle;
  if (!b) return;
  // Keep only the latest player tap while an animation is busy (idle never queues).
  if (b.busy) { if (action && action !== "idle") { b.queued = action; b.queuedMove = b.pendingMove || null; } return; }
  if (b.paused && action !== "idle") { const el = document.getElementById("lc-tut"); if (el && !el.hidden) closeTutorial(); } // acting ends the tutorial
  clearTimeout(b.idleTimer);
  if (action === "heal" || action === "fury") { const p = potions(); if (!(p[action] > 0)) return; p[action]--; }
  const usedMove = action === "special" ? (b.pendingMove || null) : null;
  b.pendingMove = null;
  let restoreCd = null;
  if (usedMove) {
    const sk = classMoves().find((item) => item.id === usedMove);
    if (!sk || ((b.moveCds && b.moveCds[usedMove]) || 0) > 0) return;
    restoreCd = b.cd;
    b.cd = 0;
    b.skillMult = sk.mult || 0;
    b.skillEvery = sk.every || 0;
    b.activeMove = sk.move;
    b.fxMove = sk.id;
  } else if (action === "special") {
    const held = classMoves();
    const last = held.length ? held[held.length - 1] : null;
    b.skillMult = (last && last.mult) || 0;
    b.skillEvery = (last && last.every) || 0;
    b.activeMove = last ? last.move : specialMove();
    b.fxMove = last ? last.id : "";
  } else {
    b.activeMove = null;
    b.fxMove = "";
  }
  b.busy = true;
  const youBefore = b.you;
  const r = battleStep(b, action);
  if (b.moveCds) for (const k of Object.keys(b.moveCds)) if (b.moveCds[k] > 0) b.moveCds[k]--;
  if (usedMove) {
    b.moveCds = b.moveCds || {};
    const sk = classMoves().find((item) => item.id === usedMove);
    b.moveCds[usedMove] = (sk && sk.every) || HORDE_CONFIG.specialEvery;
    b.cd = restoreCd;
    b.skillMult = 0;
    b.skillEvery = 0;
  }
  // Engine hook for tests/debug: HP right after the player's action, before the horde's counter.
  battleAct.last = { action: r.action, dealt: r.dealt, healed: r.healed || 0, taken: r.taken, youBefore, youAfterAct: youBefore + (r.healed || 0) - (r.thorns || 0), turn: b.turn };
  const atk = attackFor(state.className, state.level);
  const moveName = b.activeMove || atk.name;
  const verb = r.action === "special" ? moveName + " lands for " + r.dealt + "." : r.action === "strike" ? "You land a blow for " + r.dealt + "." : r.action === "guard" ? "You raise a guard." : r.action === "heal" ? "You drink a healing potion (+" + r.healed + " HP)." : r.action === "fury" ? "Fury burns: your next " + HORDE_CONFIG.furyTurns + " attacks hit harder." : "You hesitate.";
  b.crit = !!r.crit; b.healed = r.healed || 0;
  if (r.dealt) { b.struck = true; b.phase = "strike"; b.lastHit = r.dealt; b.log = (r.crit ? "CRITICAL! " : "") + verb; SFX.play(r.crit ? "crit" : r.action === "special" ? "special" : "attack"); if (r.crit) HAPTICS.buzz("crit"); }
  else if (r.action === "heal" || r.action === "fury") { b.phase = "potion"; b.potion = r.action; b.log = verb; SFX.play("potion"); }
  else { b.phase = r.action === "guard" ? "guard" : "open"; b.log = verb; if (r.action === "idle") SFX.play("miss"); }
  state.hp = Math.max(0, b.you);
  try { paintBattle(); } catch (e) { b.busy = false; b.queued = null; throw e; }
  if (r.over === "win") return setTimeout(() => { b.busy = false; if (battle === b) winBattle(); }, HORDE_CONFIG.animMs);
  // No enemy swing until the player has attacked (guard/potion/idle alone end without a counterbeat).
  if (!CombatSim.enemyMayStrike(b)) { const q = b.queued; const qm = b.queuedMove; b.queued = null; b.queuedMove = null; b.busy = false; if (q) { b.pendingMove = qm; battleAct(q); } return; }
  setTimeout(() => {
    if (battle !== b) return;
    b.phase = "answer"; b.lastHit = r.taken; state.hp = Math.max(0, b.you);
    const extra = (r.events || []).map((e) => ({ dodge: "Dodged!", thorns: "Thorns sting for " + r.thorns + ".", burn: "You burn for " + r.burn + ".", regrow: "They regrow " + r.regrow + ".", crescendo: "Crescendo!", swarm: "The swarm bites again.", guardbreak: "Your guard cracks.", undertow: "The undertow drains your potion." }[e])).filter(Boolean);
    b.log = extra.join(" ") + (extra.length ? " " : "") + verb + " " + (r.atkName ? b.creature.name + ": " + r.atkName + " for " + r.taken + "." : "They answer for " + r.taken + ".") + (b.focus ? " Your guard sets up the next blow." : "");
    b.crit = false;
    SFX.play("hit"); if (r.taken >= Math.max(1, b.youMax * 0.15) || r.over === "lose") setTimeout(() => SFX.play("injured"), 250);
    paintBattle();
    if (r.over === "lose") { b.busy = false; return setTimeout(() => { if (battle === b) loseBattle(); }, HORDE_CONFIG.animMs); }
    flushBattleQueue(b);
  }, HORDE_CONFIG.animMs);
}
function strike() { battleAct("strike"); }
function guardTurn() { battleAct("guard"); }
function specialTurn(id) { if (battle) battle.pendingMove = id || null; battleAct("special"); }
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
// Life-size horde: N cut-out figures on depth rows, each with its own ground shadow, sway phase and
// parallax depth. Phase classes on .cutscene drive lunge (answer), recoil (strike) and idle breathing.
function hordeFigures(b) {
  if (b.boss && b.lordId && HORDE_CONFIG.lords[b.lordId]) return lordFigure(b);
  if (b.stalker) return `<div class="lc-horde lc-stalker-fig"><span class="lc-fig" style="--x:0%;--z:0px;--s:1;--d:0s">${stalkerFigure(b.stalker)}</span></div>`;
  if (b.shadow) { const tw = b.twin || mirrorTwin(state, b.final); return `<div class="lc-horde lc-shadow-fig ${tw.cssClass}"><i class="lc-mirror-portal" aria-hidden="true"></i><span class="lc-fig" style="--x:0%;--z:0px;--s:1;--d:0s"><i class="lc-shadow"></i><i class="lc-shadow-aura"></i><i class="lc-mirror-badge" aria-hidden="true">${tw.icon}</i><img src="${typeof charArt === "function" ? charArt(state.className, state.level, state.gender) : ""}" alt=""></span><i class="lc-embers"></i></div>`; }
  const src = String(b.img || "assets/horde-ash.png").replace(/(-cut)?\.png$/, "-cut.png");
  const n = Math.max(1, Math.min(HORDE_CONFIG.battleFigures, Math.ceil((b.count || 6) / 2)));
  // Horde art is a 16:9 group cut-out: one life-size front rank plus darker echo ranks behind for depth.
  const slots = [[0, 0, 1], [-22, -70, 0.78], [24, -90, 0.72], [-40, -150, 0.6], [42, -170, 0.56], [-8, -200, 0.5], [18, -220, 0.46]];
  const figs = slots.slice(0, n).map(([x, z, s], i) => `<span class="lc-fig" style="--x:${x}%;--z:${z}px;--s:${s};--d:${(i * 0.37).toFixed(2)}s;z-index:${10 - i}"><i class="lc-shadow"></i><img src="${src}" alt=""></span>`).reverse().join("");
  return `<div class="lc-horde">${figs}<i class="lc-embers"></i></div>`;
}
function paintBattle() {
  const modal = document.getElementById("modal");
  if (!modal || !battle) return;
  modal.hidden = false;
  const youPct = Math.max(0, battle.you) / battle.youMax * 100;
  const foePct = Math.max(0, battle.foe) / battle.foeMax * 100;
  const dmg = battle.lastHit ? `<b class="dmg ${battle.phase === "answer" ? "foe" : ""}">-${battle.lastHit}</b>` : "";
  const atk = attackFor(state.className, state.level);
  const shown = (battle.phase === "strike" && battle.activeMove) ? { ...atk, name: battle.activeMove } : atk;
  const motes = (battle.phase === "strike") ? Array.from({length: shown.motes}, (_, i) => `<i class="mote m${shown.tone} t${shown.tier}" style="--i:${i}"></i>`).join("") : "";
  const sparks = battle.phase === "strike" || battle.phase === "answer" ? `<i class="spark s1"></i><i class="spark s2"></i><i class="spark s3"></i>${motes}` : "";
  const phase = battle.phase || "open";
  const sp = battle.cd > 0 ? `${esc(atk.name)} (${battle.cd})` : esc(atk.name);
  const fx = (battle.crit ? " crit" : "") + (battle.phase === "potion" ? " potion-" + battle.potion : "") + (battle.phase === "strike" && battle.fxMove ? " skill-hit" : "");
  const burst = battle.phase === "potion" ? `<div class="lc-burst">${Array.from({ length: 14 }, (_, i) => `<i style="--i:${i}"></i>`).join("")}</div>` : "";
  const skillFx = battle.phase === "strike" && battle.activeMove ? `<div class="lc-skillfx" data-fx="${esc(battle.fxMove || "")}"><b>${esc(battle.activeMove)}</b>${Array.from({ length: 10 }, (_, i) => `<i style="--i:${i}"></i>`).join("")}</div>` : "";
  const heal = battle.phase === "potion" && battle.healed ? `<b class="dmg heal">+${battle.healed}</b>` : "";
  modal.innerHTML = `<div class="cutscene hit gate lc3d${battle.boss ? " lc-boss" : ""}${fx} phase-${phase} ${battle.struck && battle.phase !== "potion" ? "shake" : ""}" data-cls="${esc(state.className)}" data-gender="${esc(state.gender || "male")}" data-move="${esc(battle.fxMove || "")}"><img class="backdrop" src="assets/battle-gate.jpg" alt=""><div class="flash"></div>${lordBanner(battle)}<h2>${esc(battle.name)}</h2><div class="lc-stage"><div class="lc-floor"></div><div class="lc-fog"></div>${burst}${skillFx}${heal}<div class="duel"><div class="duelist you"><img src="${charArt(state.className, state.level, state.gender)}" alt=""><b>You</b><small data-you-hp>${Math.max(0, battle.you)} / ${battle.youMax}</small><i style="width:${youPct}%"></i></div><div class="pack-wrap">${battle.boss ? `<div class="lc-boss-aura"></div><div class="lc-sprite lc-boss-overlay" aria-hidden="true"></div>` : ""}${dmg}${sparks}${hordeFigures(battle)}</div><div class="duelist foe"><b>${esc(battle.name)}</b>${battle.trait ? `<span class="lc-trait" data-trait="${battle.trait.id}" title="${esc(battle.trait.tip)}" aria-label="${esc(battle.trait.name + ": " + battle.trait.tip)}"><b class="lc-ticon">${battle.trait.icon}</b>${esc(battle.trait.name)}</span>` : ""}<small>${esc(battle.creature ? battle.creature.name : "")} · ${battle.count} figure${battle.count === 1 ? "" : "s"} · <span data-foe-hp>${Math.max(0, battle.foe)} / ${battle.foeMax}</span></small><i style="width:${foePct}%"></i></div></div></div><p class="note">${esc(battle.log)}</p><div class="actions"><button class="primary" data-act="special" ${battle.cd > 0 ? "disabled" : ""}>${sp}</button>${extraMoveButtons(battle)}<button class="ghost" data-act="strike">Strike</button><button class="ghost" data-act="guard">Guard</button><button class="ghost lc-chip lc-rarity lc-rarity-uncommon" data-act="potion" data-id="heal" ${potions().heal > 0 ? "" : "disabled"}>Heal ×${potions().heal || 0}</button><button class="ghost lc-chip lc-rarity lc-rarity-rare" data-act="potion" data-id="fury" ${potions().fury > 0 ? "" : "disabled"}>Fury ×${potions().fury || 0}</button><button class="ghost" data-act="leave-battle">Leave</button><button class="ghost lc-tut-btn" data-tut aria-label="How battles work">?</button></div><div class="lc-shop"><small>${battle.gear && (battle.gear.atk || battle.gear.def) ? `<span class="lc-gear" title="From equipped gear">Gear +${Math.round(battle.gear.atk * 100)}% atk · -${Math.round(battle.gear.def * 100)}% dmg</span> · ` : ""}Turn ${battle.turn + 1}${battle.fury ? " · fury " + battle.fury : ""}${battle.focus ? " · focused" : ""} · Gold ${state.coins || 0}</small><button class="ghost" data-buy="heal">Buy heal ${HORDE_CONFIG.potionPrice.heal}g</button><button class="ghost" data-buy="fury">Buy fury ${HORDE_CONFIG.potionPrice.fury}g</button></div></div>`;
  if (battle.boss) paintBossOverlay();
  if (battle.stalker) dressStalker();
  if (battle.boss && battle.lordId) dressLord();
}
function winBattle() {
  const b = battle;
  if (!b) return;
  if (b.shadow) return shadowWin(b);
  if (b.stalker) return stalkerWin(b);
  if (b.boss && b.lordId && !b.lordFallen) return lordDeath(b, () => { if (battle === b) winBattle(); });
  const C = HORDE_CONFIG;
  const horde = FIELD.hordes.find((item) => item.id === b.id) || { name: b.name };
  const BM = b.boss ? C.boss : null;
  const quest = { id: "horde-" + b.id, title: "Hold the " + horde.name, pillar: "Body", type: "Personal", xp: Math.round((C.xpBase + b.level * C.xpPerLvl) * (BM ? BM.xpMult : 1)), coins: Math.round((C.goldBase + b.level * C.goldPerLvl) * (BM ? BM.goldMult : 1)), status: "active" };
  const lvl0 = state.level;
  const result = LifeCraftEngine.completeQuest(state, quest, { seal: "horde" });
  if (result.success) {
    state = { ...state, ...result.updatedUser };
    shadowGateApply(state);
    if (BM && !isGearDrop(result.chest)) result.chest = bossJewel(); // boss loot is always gear
    randomizeDrop(result.chest, state.level, null, BM ? { minRarity: BM.minRarity } : null);
    if (BM && result.chest.kind !== "ring" && result.chest.kind !== "necklace") keepDrop(result.chest);
    else if (BM) { state.trinkets = state.trinkets || []; state.trinkets.unshift(result.chest); } // keep, don't auto-equip
    else keepDrop(result.chest);
  }
  state.hp = Math.max(1, b.you);
  try { recordFight(b, "win", { xp: quest.xp, gold: quest.coins, drop: result.success ? result.chest : null }); } catch (e) {}
  try { if (result.success && window.LCWorldExtras && LCWorldExtras.bonus) LCWorldExtras.bonus(quest.xp, quest.coins); } catch (e) {} // world-extras short buffs
  let potion = null;
  if (Math.random() < C.potionDropChance) { potion = Math.random() < 0.6 ? "heal" : "fury"; potions()[potion]++; }
  save();
  battle = null; lcSound("music", "hub");
  if (BM) { const bw = bossWinsState(); bw[b.week] = { t: Date.now(), lordId: b.lordId || null }; state[BM.saveKey] = bw; const bi = FIELD.hordes.findIndex((h) => h.id === b.id); if (bi >= 0) FIELD.hordes.splice(bi, 1); save(); }
  else respawnHorde(b.id);
  world.gated = "";
  const drop = result.success ? result.chest : null;
  revealRitual(drop ? drop.name : "You hold the ground", (drop && drop.img) || "assets/cache-open.jpg", `+${quest.xp} XP · +${quest.coins} gold. ${drop ? esc(drop.buff || "") : "The cache held a note."} ${potion ? "Found a " + (potion === "heal" ? "healing" : "fury") + " potion. " : ""}The horde scatters and gathers elsewhere.`, BM ? "THE WEEKLY BOSS FALLS" : "THE HORDE BREAKS", quest.xp, drop && drop.rarity);
  decorateReveal(drop);
  SFX.play("victory"); HAPTICS.buzz("victory"); setTimeout(() => SFX.play(state.level > lvl0 ? "levelup" : "loot"), 450);
  paintWorld();
}
// Post-process app.js revealRitual (not edited): rarity classes, stat lines, ilvl, mythic shake + sound,
// optional ArtBot frame/overlay from manifest (art.battle.rarity_<tier>_frame / _overlay), CSS fallback.
function rarityArt(r) {
  const k = String(r || "common").toLowerCase();
  return { frame: uiArt("frame_" + k), badge: uiArt("badge_" + k), loot: RARITY_ORDER.indexOf(r) >= 3 ? uiArt("loot_" + k) : null };
}
function lineHtml(drop, i, l) {
  const r = drop.rolls && drop.rolls[i], ic = r && STAT_ICON[r.k];
  // Attack uses ArtBot's painted stat-attack icon; on error it falls back to the battle_ui icon, then to text only.
  if (r && r.k === "atk") { const fb = esc(uiArt("icon_attack") || ""); return `<li><img class="lc-r-icon" src="assets/stat-attack.webp" alt="" data-fb="${fb}" onerror="if(this.dataset.fb){this.src=this.dataset.fb;this.dataset.fb=''}else this.remove()">${esc(l)}</li>`; }
  return `<li>${ic ? `<img class="lc-r-icon" src="${uiArt("icon_" + ic)}" alt="" onerror="this.remove()">` : ""}${esc(l)}</li>`;
}
function bossJewel() {
  const stamp = "item-boss-" + Date.now(), kind = Math.random() < 0.5 ? "ring" : "necklace";
  return { uniqueItemID: stamp, id: stamp, baseItemID: stamp, name: (weeklyBoss().name + (kind === "ring" ? "'s Signet" : "'s Torc")), class: state.className || "Any",
    slot: kind, kind, stats: {}, type: "JEWEL", level: Math.max(1, state.level || 1), img: kind === "ring" ? "assets/ring-rune.jpg" : "assets/torc-bone.jpg", text: "Taken from the weekly boss.", quantity: 1 };
}
function decorateReveal(drop) {
  try {
    const el = document.querySelector("#modal .cutscene.ritual");
    if (!el || !drop) return;
    const rar = drop.rarity || "Common", k = rar.toLowerCase();
    el.className += " " + rarityClass(rar) + " lc-reveal";
    el.dataset.rarity = k;
    const art = rarityArt(rar);
    const pop0 = el.querySelector(".loot-pop");
    // Scrolls already have rollers; a square rarity frame sits on top of the parchment and clips the words.
    if (pop0 && art.frame && !pop0.classList.contains("loot-scroll")) { const fr = new Image(); fr.onload = () => { if (pop0.isConnected) { const w = document.createElement("span"); w.className = "lc-r-wrap"; pop0.replaceWith(w); w.appendChild(pop0); w.insertAdjacentHTML("beforeend", `<img class="lc-r-frame" src="${art.frame}" alt="">`); el.classList.add("lc-has-frame"); } }; fr.src = art.frame; }
    if (art.loot) { el.insertAdjacentHTML("beforeend", `<div class="lc-sprite lc-r-sprite" aria-hidden="true"></div>`); spriteSheet(el.querySelector(".lc-r-sprite"), art.loot); }
    const h2 = el.querySelector("h2");
    if (h2) { h2.classList.add("lc-r-name"); h2.insertAdjacentHTML("afterend", `<div class="lc-r-badge"><img src="${art.badge}" alt="" onerror="this.remove()"><span>${esc(rar)}</span>${drop.ilvl ? `<small>Item level ${drop.ilvl}</small>` : ""}</div>${drop.lines ? `<ul class="lc-r-lines">${drop.lines.map((l, i) => lineHtml(drop, i, l)).join("")}</ul>` : ""}`); }
    const pop = el.querySelector(".loot-pop"); if (pop && !pop.classList.contains("loot-scroll")) pop.classList.add("lc-r-item");
    if (RARITY_ORDER.indexOf(rar) >= 4) el.insertAdjacentHTML("beforeend", `<div class="lc-r-edge">${Array.from({ length: 10 }, (_, i) => `<i style="--i:${i}"></i>`).join("")}</div>`);
    if (k === "mythic") { el.insertAdjacentHTML("beforeend", `<div class="lc-r-bolt"></div><div class="lc-r-bolt b2"></div>`); document.body.classList.add("lc-mythic-shake"); setTimeout(() => document.body.classList.remove("lc-mythic-shake"), 700); setTimeout(() => SFX.play("mythic"), 200); HAPTICS.buzz("defeat"); }
    else if (k === "legendary") setTimeout(() => SFX.play("crit"), 200);
  } catch (e) {}
}
function lordBanner(b) {
  if (b.shadow) { const tw = b.twin || mirrorTwin(state, b.final); return `<div class="lc-lord lc-shadow-tag ${tw.cssClass}" style="--lord:${tw.accent}"><b class="lc-lord-sigil">🪞</b><span>${b.final ? "FINAL MIRROR DUEL" : "MIRROR DUEL · LEVEL " + b.gate + " GATE"}</span><small class="lc-lord-aura" title="${esc(b.trait.tip)}">${tw.icon} ${esc(tw.label)}</small></div>`; }
  const L = b.lordId && HORDE_CONFIG.lords[b.lordId];
  if (!L) return `<div class="eyebrow">HORDE GATE</div>`;
  const art = lordArt(b.lordId), A = b.boss ? b.trait : b.aura;
  return `<div class="lc-lord${art.banner ? " lc-lord-bn" : ""}" data-lord="${b.lordId}" style="--lord:${L.color};${art.banner ? `--banner:url('${art.banner}')` : ""}" title="${esc(L.lore)}">${art.sigil ? `<img class="lc-lord-sigil" src="${art.sigil}" alt="" onerror="this.replaceWith(Object.assign(document.createElement('b'),{className:'lc-lord-sigil',textContent:'${L.sigil}'}))">` : `<b class="lc-lord-sigil">${L.sigil}</b>`}<span>${b.boss ? "THE LORD HIMSELF" : "LEGION OF " + esc(L.name.toUpperCase())}</span>${A ? `<small class="lc-lord-aura" title="${esc(A.tip)}">${esc(A.name)}</small>` : ""}</div>`;
}
function paintBossOverlay() { const el = document.querySelector("#modal .lc-boss-overlay"); if (el && !el.classList.contains("on")) spriteSheet(el, uiArt("boss_overlay"), ["loop"]); }
// ---- Battle stats/history (state.battleStats, versioned; migrate() fills missing fields, never drops data) ----
const STATS_VER = 1, STATS_RECENT = 10;
function battleStatsState() {
  if (typeof state === "undefined" || !state) return null;
  const o = state.battleStats && typeof state.battleStats === "object" ? state.battleStats : {};
  const d = { v: STATS_VER, wins: 0, losses: 0, streak: 0, best: 0, byHorde: {}, bosses: 0, rarest: null, xp: 0, gold: 0, recent: [] };
  for (const k of Object.keys(d)) if (o[k] === undefined || (typeof d[k] === "number" && typeof o[k] !== "number")) o[k] = d[k];
  if (!Array.isArray(o.recent)) o.recent = [];
  if (typeof o.byHorde !== "object" || !o.byHorde) o.byHorde = {};
  o.v = STATS_VER;
  state.battleStats = o;
  return o;
}
function recordFight(b, result, extra) {
  const st = battleStatsState(); if (!st || !b) return null;
  extra = extra || {};
  if (result === "win") { st.wins++; st.streak++; st.best = Math.max(st.best, st.streak); st.byHorde[b.hordeId] = (st.byHorde[b.hordeId] || 0) + 1; if (b.boss) st.bosses++; st.xp += extra.xp || 0; st.gold += extra.gold || 0; reportStoryDefeat(b); }
  else { st.losses++; st.streak = 0; }
  const drop = extra.drop;
  if (drop && drop.rarity) {
    const ri = RARITY_ORDER.indexOf(drop.rarity), cur = st.rarest ? RARITY_ORDER.indexOf(st.rarest.rarity) : -1;
    if (ri > cur || (ri === cur && (drop.ilvl || 0) > (st.rarest.ilvl || 0))) st.rarest = { name: drop.name, rarity: drop.rarity, ilvl: drop.ilvl || drop.level || null, lines: drop.lines || null, t: Date.now() };
  }
  st.recent.unshift({ t: Date.now(), result, hordeId: b.hordeId, name: (HORDE_ROSTER[b.hordeId] || {}).name || b.name, creature: b.creature ? b.creature.name : "", level: b.level, turns: b.turn, boss: !!b.boss,
    xp: extra.xp || 0, gold: extra.gold || 0, drop: drop ? { name: drop.name, rarity: drop.rarity || "Common" } : null });
  st.recent.length = Math.min(st.recent.length, STATS_RECENT);
  return st;
}
function openStats() {
  const st = battleStatsState(), modal = document.getElementById("modal");
  if (!st || battle) return;
  openSatchel.open = false;
  const total = st.wins + st.losses, pct = total ? Math.round(st.wins / total * 100) : 0;
  const bw = bossWinsState();
  const hordes = Object.keys(HORDE_CONFIG.lords).map((lid) => { const L = HORDE_CONFIG.lords[lid], n = L.hordes.reduce((a, h) => a + (st.byHorde[h] || 0), 0), bossN = Object.values(bw).filter((v) => v && v.lordId === lid).length;
    return `<li class="lc-st-lord" style="--lord:${L.color};--banner:url('${lordArt(lid).banner}')"><span><img class="lc-lord-sigil" src="${lordArt(lid).sigil}" alt="${L.sigil}" onerror="this.replaceWith(Object.assign(document.createElement('b'),{className:'lc-lord-sigil',textContent:'${L.sigil}'}))"> ${esc(L.name)} <small>${esc(L.sin)}</small></span><b>${n}${bossN ? ` <small>· 👑${bossN}</small>` : ""}</b></li>` + L.hordes.map((id) => `<li class="lc-st-sub"><span>${esc(HORDE_ROSTER[id].name)}</span><b>${st.byHorde[id] || 0}</b></li>`).join(""); }).join("");
  const r = st.rarest;
  const rare = r ? `<div class="lc-st-rare ${rarityClass(r.rarity)} lc-chip"><span class="lc-r-badge">${esc(r.rarity)}${r.ilvl ? ` <small>Item level ${r.ilvl}</small>` : ""}</span><b class="lc-st-rname">${esc(r.name)}</b>${r.lines ? `<ul class="lc-r-lines">${r.lines.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>` : ""}</div>` : `<p class="note">No drops yet. Win a fight!</p>`;
  const ago = (t) => { const m = Math.round((Date.now() - t) / 60000); return m < 1 ? "now" : m < 60 ? m + "m" : m < 1440 ? Math.round(m / 60) + "h" : Math.round(m / 1440) + "d"; };
  const recent = st.recent.length ? st.recent.map((f) => `<li class="${f.result}"><i>${f.result === "win" ? "✔" : "✖"}</i><span>${f.boss ? "👑 " : ""}${esc(f.name)}${f.creature ? ` · ${esc(f.creature)}` : ""} <small>Lvl ${f.level} · ${f.turns} turns · ${ago(f.t)}</small></span>${f.drop ? `<em class="${rarityClass(f.drop.rarity)} lc-chip">${esc(f.drop.name)}</em>` : f.result === "win" ? `<em>+${f.xp} XP</em>` : `<em>restored</em>`}</li>`).join("") : `<li class="none">No fights yet.</li>`;
  modal.hidden = false;
  modal.innerHTML = `<div class="cutscene lc-stats"><div class="eyebrow">BATTLE RECORD</div><h2>Your fights</h2>
    <div class="lc-st-grid"><div><b>${st.wins}</b><small>Wins</small></div><div><b>${st.losses}</b><small>Losses</small></div><div><b>${pct}%</b><small>Win rate</small></div>
    <div><b>${st.streak}</b><small>Streak</small></div><div><b>${st.best}</b><small>Best streak</small></div><div><b>${st.bosses}</b><small>Bosses</small></div>
    <div><b>${st.xp}</b><small>XP earned</small></div><div><b>${st.gold}</b><small>Gold earned</small></div></div>
    <h3>Rarest drop</h3>${rare}<h3>Wins per lord</h3><ul class="lc-st-hordes">${hordes}</ul>${stalkerCodexHtml()}<h3>Last fights</h3><ul class="lc-st-recent">${recent}</ul>
    <div class="actions"><button class="ghost" data-bestiary>Bestiary</button><button class="ghost" data-stats-back>Back to Satchel</button><button class="primary" data-satchel-close>Close</button></div></div>`;
}
document.addEventListener("click", (e) => {
  const t = e.target.closest ? e.target : null; if (!t) return;
  if (t.closest("[data-stats]")) { e.stopPropagation(); openStats(); return; }
  if (t.closest("[data-stats-back]")) { e.stopPropagation(); const m = document.getElementById("modal"); m.hidden = true; m.innerHTML = ""; openSatchel(); }
}, true);
// ---- Shadow Self: gates, XP bank, mirror battle ----
function shadowState() {
  if (typeof state === "undefined" || !state) return null;
  const o = state.shadowGates && typeof state.shadowGates === "object" ? state.shadowGates : {};
  if (typeof o.cleared !== "object" || !o.cleared) o.cleared = {};
  if (typeof o.tries !== "object" || !o.tries) o.tries = {};
  if (typeof o.bank !== "number" || !(o.bank >= 0)) o.bank = 0;
  o.final = !!o.final; o.v = 1;
  state.shadowGates = o; return o;
}
function xpCost(L) { const E = typeof LifeCraftEngine !== "undefined" ? LifeCraftEngine : null; return E && E.xpToNext ? E.xpToNext(L) : Math.floor(100 * Math.pow(Math.max(1, L), 1.15)); }
function activeGate(user) {
  const S = HORDE_CONFIG.shadow, u = user || state; if (!S.enabled || !u) return null;
  const sg = shadowState(); const L = u.level || 1;
  for (const g of S.gates) if (L >= g && !(sg && sg.cleared[g])) return g;
  return null;
}
// Enforce the gate on a user object: anything past the gate level (levels and XP) goes to the bank. Idempotent.
// Lily: call LCBattle.shadowGateApply(user) in engine completeQuest before level-ups (see SHADOW-SPEC.md).
function shadowGateApply(user) {
  const u = user || state, sg = shadowState(); if (!u || !sg) return 0;
  const g = activeGate(u); if (g == null) return 0;
  let banked = Math.max(0, u.xp || 0);
  while ((u.level || 1) > g) { u.level--; banked += xpCost(u.level); u.talents = Math.max(0, (u.talents || 0) - 1); }
  u.xp = 0; sg.bank += banked;
  return banked;
}
function shadowRelease() {
  const sg = shadowState(); if (!sg || !sg.bank) return 0;
  const n = sg.bank; sg.bank = 0; state.xp = (state.xp || 0) + n;
  while (state.xp >= xpCost(state.level)) { state.xp -= xpCost(state.level); state.level++; state.talents = (state.talents || 0) + 1; if (activeGate()) { shadowGateApply(); break; } }
  return n;
}
function reportStoryDefeat(b, user) {
  try {
    const u = user || (typeof state !== "undefined" ? state : null);
    const SE = typeof window !== "undefined" && window.LifeCraftStoryEngine;
    if (!u || !SE || typeof SE.bumpObjective !== "function") return 0;
    const kind = (b && (b.creatureId || b.hordeId)) || "any";
    const act1 = typeof window !== "undefined" && (window.LifeCraftAct1 || window.STORY_ACT1);
    const act2 = typeof window !== "undefined" && window.STORY_ACT2;
    let bumped = 0;
    if (act1) { SE.bumpObjective(u, act1, "defeat", 1, kind); bumped++; }
    if (act2 && typeof SE.bumpAct2Objective === "function") { SE.bumpAct2Objective(u, act2, "defeat", 1, kind); bumped++; }
    return bumped;
  } catch (e) { return 0; }
}
function mirrorTwin(user, isFinal) {
  const u = user || (typeof state !== "undefined" ? state : null) || {};
  const rawK = (u.act1 && typeof u.act1.karma === "number") ? u.act1.karma : (typeof u.karma === "number" ? u.karma : 0);
  const evilPlayer = rawK < 0;
  if (evilPlayer) {
    return {
      role: "haloed", label: "Haloed Hero", icon: "😇", accent: "#ffd86b", cssClass: "lc-mirror-haloed",
      voiceId: "mirror-haloed", karma: rawK,
      name: isFinal ? "Your Haloed Twin, Unbound" : "Haloed " + (u.name || "Hero")
    };
  }
  return {
    role: "horned", label: "Horned Menace", icon: "😈", accent: "#e84a7a", cssClass: "lc-mirror-horned",
    voiceId: "mirror-horned", karma: rawK,
    name: isFinal ? "Your Horned Twin, Unbound" : "Horned " + (u.name || "Menace")
  };
}
function mirrorPortalSpot() {
  try {
    const M = typeof window !== "undefined" && window.LifeCraftMap;
    const list = M && (M.pois || M.places || (M.data && M.data.pois));
    if (!Array.isArray(list) || !list.length) return null;
    const spot = list.find((p) => p && /fountain|plaza|square|monument|park/i.test(String(p.kind || p.type || p.name || "")));
    return spot && spot.name ? String(spot.name).slice(0, 32) : null;
  } catch (e) { return null; }
}
function applyMirrorAura(user) {
  try {
    if (typeof document === "undefined" || !document.body) return;
    const u = user || (typeof state !== "undefined" ? state : null);
    if (u && u.mirrorAura) document.body.dataset.mirrorAura = u.mirrorAura;
    else delete document.body.dataset.mirrorAura;
  } catch (e) {}
}
function shadowTaunt(gate, user) {
  const S = HORDE_CONFIG.shadow, sg = shadowState(); // escalates with the gate and with each retry
  const tw = mirrorTwin(user || (typeof state !== "undefined" ? state : null));
  const pool = (S.mirrorTaunts && S.mirrorTaunts[tw.role]) || S.taunts;
  const lines = pool[Math.max(0, Math.min(pool.length - 1, Math.max(S.gates.indexOf(gate) >> 1, (sg && sg.tries[gate]) || 0)))];
  return lines[Math.floor(Math.random() * lines.length)];
}
function newShadowBattle(gate, user, rng, gearOverride) {
  const S = HORDE_CONFIG.shadow, u = user || state, pl = u.level || 1, level = pl + S.ahead;
  const isFinal = gate === S.gates[S.gates.length - 1];
  const tw = mirrorTwin(u, isFinal);
  const b = newBattle({ id: "shadow-" + gate, level, hordeId: "velvet_masque", name: tw.name, count: 1 }, pl, (u.skills || []).length, "elite", rng);
  const atk = typeof attackFor === "function" && u.className ? attackFor(u.className, pl) : { name: "Mirror move" };
  b.shadow = true; b.mirror = true; b.twin = tw; b.gate = gate; b.final = isFinal; b.lordId = null; b.aura = null;
  b.trait = { id: "mirror", icon: "🪞", name: "Mirror", tip: tw.label + " copies you: every " + S.mirrorEvery + " turns they cast your own " + atk.name + " back at you.", every: S.mirrorEvery, mult: S.mirrorMult, move: atk.name };
  b.creature = { ...b.creature, id: "shadow", name: tw.label, def: 0.05, speed: 1, atk: 1, attacks: [{ id: "mirror", name: "Mirrored strike", mult: 1 }, { id: "sneer", name: tw.role === "haloed" ? "Radiant riposte" : "Horned lunge", mult: 1.15, w: 0.5 }] };
  b.creatureId = "shadow";
  const g = gearOverride || gearBonus(u);
  b.foeMax = b.foe = Math.round(b.foeMax / (b.creature.hp || 1) * S.hpMult * (1 + g.atk * S.gearMirror));
  b.dmgScale = (b.dmgScale || 1) * S.atkMult * (1 - (S.atkLvlEase || 0) * Math.min(1, level / 100)) * (1 + g.def * S.gearMirror);
  b.name = tw.name;
  return b;
}
function openShadow() {
  const gate = activeGate(); if (gate == null) return false;
  const m = document.getElementById("modal");
  if (battle && (m.hidden || !m.querySelector(".lc3d"))) battle = null;
  if (battle) return false;
  openSatchel.open = false; m.hidden = true; m.innerHTML = "";
  battle = newShadowBattle(gate, state);
  const tw = battle.twin || mirrorTwin(state, battle.final);
  guardCombatMusic(); lcSound("music", "combat");
  battle.you = playerHp(); battle.gear = gearBonus(state);
  if (battle.gear.hp) { battle.youMax += battle.gear.hp; battle.you = Math.min(battle.youMax, battle.you); } // playerHp() already counts gear HP
  const cur = { shadow: true, mirror: true, twin: tw.role, gate, final: battle.final, lordId: null, hordeId: "shadow", creatureId: "shadow", creatureName: battle.creature.name, level: battle.level, art: { dir: "art/shadow/", fallback: "css" } };
  battle.current = cur; LCCurrent.v = cur;
  try { window.dispatchEvent(new CustomEvent("lifecraft:battlecreature", { detail: cur })); } catch (e) {}
  const taunt = shadowTaunt(gate, state);
  battle.taunt = taunt;
  battle.log = "\u201c" + taunt + "\u201d Your " + tw.label + " steps from the Mirror Portal (level " + gate + " gate). A loss costs nothing.";
  try { if (window.LifeCraftNpcVoice && typeof window.LifeCraftNpcVoice.speak === "function") window.LifeCraftNpcVoice.speak(tw.voiceId, taunt, state); } catch (e) {}
  paintBattle(); armIdle(); fanfare("gate");
  return true;
}
function shadowWin(b) {
  const S = HORDE_CONFIG.shadow, sg = shadowState(), C = HORDE_CONFIG;
  sg.cleared[b.gate] = Date.now();
  const xp = Math.round((C.xpBase + b.level * C.xpPerLvl) * S.xpMult), gold = Math.round((C.goldBase + b.level * C.goldPerLvl) * S.goldMult);
  const released = shadowRelease();
  state.coins = (state.coins || 0) + gold; sg.bank += 0; state.xp = (state.xp || 0) + xp;
  while (state.xp >= xpCost(state.level)) { state.xp -= xpCost(state.level); state.level++; state.talents = (state.talents || 0) + 1; if (activeGate()) { shadowGateApply(); break; } }
  const drop = randomizeDrop(bossJewel(), state.level, null, { minRarity: b.final ? S.finalRarity : S.minRarity, rarity: b.final ? S.finalRarity : undefined });
  drop.name = b.final ? "Crown of the Unbound Self" : "Shard of Your Shadow"; drop.text = b.final ? "You beat the last of yourself." : "A piece of the Shadow, yours now.";
  state.trinkets = state.trinkets || []; state.trinkets.unshift(drop);
  const rew = (S.mirrorRewards && S.mirrorRewards[b.gate]) || { title: b.final ? S.finalTitle : "Mirrorwalker", aura: "prism-spark", auraName: "Prism Spark" };
  state.title = rew.title;
  state.mirrorTitles = Array.isArray(state.mirrorTitles) ? state.mirrorTitles : [];
  if (!state.mirrorTitles.includes(rew.title)) state.mirrorTitles.push(rew.title);
  state.mirrorAura = rew.aura;
  state.mirrorAuras = Array.isArray(state.mirrorAuras) ? state.mirrorAuras : [];
  if (!state.mirrorAuras.includes(rew.aura)) state.mirrorAuras.push(rew.aura);
  applyMirrorAura(state);
  if (b.final) { sg.final = Date.now(); state.title = S.finalTitle; }
  state.hp = Math.max(1, b.you);
  try { recordFight({ ...b, hordeId: "shadow" }, "win", { xp, gold, drop }); } catch (e) {}
  save();
  battle = null; lcSound("music", "hub");
  const tw = b.twin || mirrorTwin(state, b.final);
  const note = b.final
    ? `Your ${tw.label} salutes and fades into clear glass. You are whole. +${xp} XP · +${gold} gold · title “${state.title}” · aura ${rew.auraName}. ${released ? released + " banked XP released." : ""}`
    : `Your ${tw.label} shatters into bright glass. The way past level ${b.gate} is open. +${xp} XP · +${gold} gold · title “${rew.title}” · aura ${rew.auraName}. ${released ? released + " banked XP released." : ""}`;
  revealRitual(drop.name, drop.img, esc(note), b.final ? "FINAL MIRROR DUEL WON" : "MIRROR DUEL WON", xp, drop.rarity);
  decorateReveal(drop);
  SFX.play("victory"); HAPTICS.buzz("victory"); setTimeout(() => SFX.play("levelup"), 450);
  paintShadowBanner(); paintWorld && paintWorld();
}
function paintShadowBanner() {
  if (typeof document === "undefined" || !document.body || typeof state === "undefined") return;
  applyMirrorAura(state);
  let el = document.getElementById("lc-shadow-banner");
  const g = activeGate();
  if (g == null) { if (el) el.remove(); return; }
  if (!el) { el = document.createElement("button"); el.id = "lc-shadow-banner"; el.type = "button"; el.setAttribute("data-shadow-open", ""); document.body.appendChild(el); }
  const sg = shadowState(), tw = mirrorTwin(state, g === HORDE_CONFIG.shadow.gates[HORDE_CONFIG.shadow.gates.length - 1]), spot = mirrorPortalSpot();
  el.dataset.twin = tw.role;
  el.innerHTML = `<b>🪞 Mirror Portal ${spot ? "at " + esc(spot) : "awaits"}</b><small>Tap to duel your ${esc(tw.label)} · Lv ${g} gate${sg.bank ? ` · ${sg.bank} XP banked` : ""}${g === HORDE_CONFIG.shadow.gates[HORDE_CONFIG.shadow.gates.length - 1] ? " · FINAL" : ""}</small>`;
}
document.addEventListener("click", (e) => { const t = e.target.closest && e.target.closest("[data-shadow-open]"); if (t) { e.stopPropagation(); openShadow(); } }, true);
document.addEventListener("DOMContentLoaded", () => { setInterval(() => { try { if (!battle && activeGate() != null) shadowGateApply(); paintShadowBanner(); } catch (e) {} }, 3000); setTimeout(paintShadowBanner, 800); });
// ---- First-fight tutorial: 4 short steps, skippable, shown once (state.battleTutorial + localStorage fallback),
// replayable from the battle "?" button or the Satchel. The horde's idle auto-attack is paused while it's open.
const TUTORIAL = [
  { t: "Health bars", b: "The bar under you is your health. The bar under the horde is theirs. Empty theirs first to win." },
  { t: "Strike or Guard", b: "Strike hits the horde. Guard blocks most of the next blow and makes your next attack stronger. They wait for your first attack; after that, standing idle lets them hit back." },
  { t: "Your class move", b: "The gold button is your class move. It hits much harder and is ready every 3 turns." },
  { t: "Potions, and no risk", b: "Heal and Fury potions use a turn. Buy more with gold in the shop row or the Satchel. Losing costs nothing: you're healed and can try again." }
];
const TUT_KEY = "lifecraft.battleTutorial";
function tutorialSeen() { try { if (state && state.battleTutorial) return true; return localStorage.getItem(TUT_KEY) === "1"; } catch (e) { return !!(state && state.battleTutorial); } }
function markTutorialSeen() { try { state.battleTutorial = 1; save(); } catch (e) {} try { localStorage.setItem(TUT_KEY, "1"); } catch (e) {} }
function openTutorial(step) {
  step = step || 0;
  let el = document.getElementById("lc-tut");
  if (!el) { el = document.createElement("div"); el.id = "lc-tut"; el.setAttribute("role", "dialog"); el.setAttribute("aria-modal", "true"); document.body.appendChild(el); }
  if (battle) { battle.paused = true; clearTimeout(battle.idleTimer); }
  const s = TUTORIAL[step], last = step === TUTORIAL.length - 1;
  el.dataset.step = step;
  el.innerHTML = `<div class="lc-tut-card"><div class="lc-tut-dots">${TUTORIAL.map((_, i) => `<i class="${i === step ? "on" : ""}"></i>`).join("")}</div><small>HOW BATTLES WORK · ${step + 1}/${TUTORIAL.length}</small><h3>${esc(s.t)}</h3><p>${esc(s.b)}</p><div class="lc-tut-actions"><button class="ghost" data-tut-skip>Skip</button><button class="primary" data-tut-next>${last ? "Got it" : "Next"}</button></div></div>`;
  el.hidden = false;
}
// Close the tutorial if the battle screen goes away (other modals must never sit under it).
document.addEventListener("DOMContentLoaded", () => { const m = document.getElementById("modal"); if (m && typeof MutationObserver === "function") new MutationObserver(() => { const el = document.getElementById("lc-tut"); if (el && !el.hidden && (m.hidden || !m.querySelector(".lc3d"))) closeTutorial(); }).observe(m, { childList: true, attributes: true, attributeFilter: ["hidden"] }); });
function closeTutorial() {
  const el = document.getElementById("lc-tut"); if (el) { el.hidden = true; el.innerHTML = ""; }
  markTutorialSeen();
  if (battle) { battle.paused = false; armIdle(); }
}
document.addEventListener("click", (e) => {
  const c = e.target.closest ? e.target : null; if (!c) return;
  if (c.closest("[data-tut-next]")) { e.stopPropagation(); const n = +document.getElementById("lc-tut").dataset.step + 1; if (n >= TUTORIAL.length) closeTutorial(); else openTutorial(n); return; }
  if (c.closest("[data-tut-skip]")) { e.stopPropagation(); closeTutorial(); return; }
  if (c.closest("[data-tut]")) { e.stopPropagation(); openTutorial(0); }
}, true);
function loseBattle() {
  // Losing is just not winning: no game over. HP is restored (defeatHpRestore) and NOTHING else changes
  // (xp, gold, items, potions untouched). The horde stays on the field and can be re-fought right away.
  const b = battle;
  battle = null; lcSound("music", "hub");
  state.hp = Math.max(1, Math.round(playerMaxHp() * HORDE_CONFIG.defeatHpRestore));
  loseBattle.lastId = b ? b.id : null;
  if (b && b.stalker) stalkerEscape(b);
  if (b && b.shadow) { const sg = shadowState(); sg.tries[b.gate] = (sg.tries[b.gate] || 0) + 1; }
  try { recordFight(b, "lose"); } catch (e) {}
  save();
  SFX.play("defeat"); HAPTICS.buzz("defeat");
  const again = loseBattle.lastId && (String(loseBattle.lastId).startsWith("shadow-") || FIELD.hordes.some((h) => h.id === loseBattle.lastId)) ? `<button class="primary" data-battle-refight="${esc(loseBattle.lastId)}">Fight again</button>` : "";
  document.getElementById("modal").innerHTML = `<div class="cutscene lc-defeat"><div class="eyebrow">NOT THIS TIME</div><h2>The horde holds. You're restored, try again!</h2><p class="note">HP fully restored. No XP, gold, items, or potions were lost. Tip: guard to set up a big blow and use your class move when it's ready.</p><div class="actions">${again}<button class="ghost" data-act="close">Back to the map</button></div></div>`;
  paintSatchelBtn();
}
document.addEventListener("click", (e) => {
  const btn = e.target.closest && e.target.closest("[data-battle-refight]");
  if (!btn) return;
  e.stopPropagation();
  const m = document.getElementById("modal"); m.hidden = true; m.innerHTML = "";
  if (String(btn.dataset.battleRefight).startsWith("shadow-")) openShadow(); else openBattle(btn.dataset.battleRefight);
}, true);
// 30 original stalkers. place: any|park|alley|water|road|woods|home; hours: [from, to) local (wraps midnight) or null; weather is flavour only.
const STALKERS = {
  butcher_hollow: { name: "The Butcher of Hollow Lane", intro: "A wet chop echoes from a doorway that wasn't there a moment ago.", weapon: "cleaver", place: "alley", hours: [19, 5], rarity: "Rare", trait: { id: "burn", name: "Deep Cuts", tip: "His cleaver opens wounds that keep bleeding for 2 turns.", burnFrac: 0.03, burnTurns: 2 } },
  grinning_gus: { name: "Grinning Gus", intro: "A carnival tune drifts from nowhere. Gus is still smiling. Gus is always smiling.", weapon: "balloon wire", place: "park", hours: null, rarity: "Uncommon", trait: { id: "ambush", name: "Surprise!", tip: "His first blow lands twice as hard.", mult: 2 } },
  lantern_man: { name: "The Lantern Man", intro: "A swinging light on the path ahead. It doesn't get closer. Then it is right beside you.", weapon: "hooked lantern", place: "any", hours: [18, 21], rarity: "Rare", trait: { id: "veil", name: "False Light", tip: "You strike at the light, not the man: a chance to miss.", dodge: 0.15 } },
  the_gentleman: { name: "The Gentleman", intro: "A tall figure in a pressed suit tips a hat over a face that isn't there.", weapon: "walking cane", place: "road", hours: [20, 4], rarity: "Epic", trait: { id: "guardbreak", name: "Impeccable Manners", tip: "He waits politely for your guard to drop: guarding blocks less.", guardTaken: 0.55 } },
  sister_hush: { name: "Sister Hush", intro: "Someone behind you whispers 'shhh'. The birds stop singing.", weapon: "rosary garrote", place: "park", hours: null, rarity: "Uncommon", trait: { id: "hush", name: "Vow of Silence", tip: "Your class move takes an extra turn to recover.", cdAdd: 1 } },
  the_drowned_bride: { name: "The Drowned Bride", intro: "Wet footprints lead out of the water and stop at your feet.", weapon: "veil of weeds", place: "water", hours: null, rarity: "Rare", trait: { id: "undertow", name: "Cold Embrace", tip: "Her cold weakens potions.", healMult: 0.6, furyDrain: 1 } },
  mister_tally: { name: "Mister Tally", intro: "Scratch, scratch. Someone is counting your steps on the wall.", weapon: "chalk-blade", place: "alley", hours: null, rarity: "Common", trait: { id: "crescendo", name: "Final Count", tip: "When he's nearly beaten he strikes much harder.", below: 0.35, atkMult: 1.4 } },
  rain_coat: { name: "The Man in the Yellow Raincoat", intro: "It isn't raining. His coat is dripping anyway.", weapon: "rusted umbrella spike", place: "road", hours: null, rarity: "Common", weather: "rain", trait: { id: "burn", name: "Rust Wound", tip: "Rust lingers in every cut.", burnFrac: 0.025, burnTurns: 2 } },
  pale_jogger: { name: "The Pale Jogger", intro: "Footsteps match yours exactly. When you stop, they take one more step.", weapon: "bare hands", place: "park", hours: [5, 8], rarity: "Common", trait: { id: "swarm", name: "Relentless Pace", tip: "A chance to strike twice.", chance: 0.3, mult: 0.5 } },
  the_tollkeeper: { name: "The Tollkeeper", intro: "A barrier arm drops across an empty road. 'Payment is due.'", weapon: "coin-edged hook", place: "road", hours: [22, 5], rarity: "Rare", trait: { id: "feast", name: "Exact Change", tip: "He takes his fee: heals for part of every blow.", steal: 0.2 } },
  scarecrow_tom: { name: "Old Scarecrow Tom", intro: "The field had a scarecrow. The field is empty now.", weapon: "pitchfork", place: "woods", hours: [17, 23], rarity: "Uncommon", trait: { id: "regrow", name: "Straw Stuffing", tip: "He stuffs himself back together each turn.", healFrac: 0.03 } },
  the_babysitter: { name: "The Babysitter", intro: "A phone rings in your pocket. No caller ID. 'Have you checked behind you?'", weapon: "kitchen scissors", place: "home", hours: [21, 2], rarity: "Rare", trait: { id: "ambush", name: "Behind You", tip: "Her first strike comes from where you weren't looking.", mult: 1.8 } },
  fog_walker: { name: "The Fog Walker", intro: "The fog thickens into the shape of a man, then a smile.", weapon: "fog-hook", place: "water", hours: [4, 9], rarity: "Uncommon", weather: "fog", trait: { id: "veil", name: "Hidden in Mist", tip: "Hard to see, harder to hit.", dodge: 0.12 } },
  dollmaker: { name: "The Dollmaker", intro: "A small porcelain hand rests on your shoulder. It's warm.", weapon: "needle and thread", place: "home", hours: null, rarity: "Epic", trait: { id: "thorns", name: "Stitched Back", tip: "Every cut you make, the thread pulls back into you.", thornsFrac: 0.12 } },
  night_shift: { name: "Night Shift", intro: "A janitor's cart squeaks down a hall that leads nowhere. He's mopping something red.", weapon: "mop-handle shank", place: "alley", hours: [23, 5], rarity: "Common", trait: { id: "guardbreak", name: "Overtime", tip: "He works through your guard.", guardTaken: 0.5 } },
  the_hitchhiker: { name: "The Hitchhiker", intro: "Thumb out. Head tilted. He's been standing there since you were born.", weapon: "tire iron", place: "road", hours: [19, 3], rarity: "Uncommon", trait: { id: "crescendo", name: "Long Way Home", tip: "Gets meaner as the ride goes on.", below: 0.5, atkMult: 1.25 } },
  widow_web: { name: "The Widow of Weller Park", intro: "Black lace catches on the swings. They start to move.", weapon: "hatpin", place: "park", hours: [20, 4], rarity: "Rare", trait: { id: "burn", name: "Venom Pin", tip: "Her pin poisons you for a few turns.", burnFrac: 0.03, burnTurns: 3 } },
  the_crooner: { name: "The Crooner", intro: "An old love song plays from a car with no driver. The window rolls down.", weapon: "microphone cord", place: "road", hours: [21, 3], rarity: "Common", trait: { id: "hush", name: "Last Dance", tip: "His song slows your class move.", cdAdd: 1 } },
  stormcaller_sal: { name: "Stormcaller Sal", intro: "Thunder with no clouds. A grin lit by lightning.", weapon: "lightning rod", place: "any", hours: null, rarity: "Epic", weather: "storm", trait: { id: "ambush", name: "First Strike", tip: "His opening bolt hits brutally hard.", mult: 1.9 } },
  ice_cream_man: { name: "The Ice-Cream Man", intro: "The jingle plays too slow. The truck has no wheels.", weapon: "scoop hook", place: "park", hours: [12, 18], rarity: "Uncommon", trait: { id: "feast", name: "Sweet Tooth", tip: "He savours each bite: heals a little when he hits.", steal: 0.15 } },
  the_mourner: { name: "The Mourner", intro: "A black umbrella. A bouquet. Your name on the card.", weapon: "funeral spade", place: "woods", hours: null, rarity: "Rare", trait: { id: "regrow", name: "Grief Endures", tip: "Grief doesn't die easily: heals each turn.", healFrac: 0.035 } },
  chain_lady: { name: "Chain Lady", intro: "A chain drags across concrete, link by link, behind every corner you turn.", weapon: "anchor chain", place: "water", hours: null, rarity: "Common", trait: { id: "swarm", name: "Whipping Links", tip: "Links lash twice.", chance: 0.3, mult: 0.45 } },
  the_surveyor: { name: "The Surveyor", intro: "A tripod on the hill, aimed at you. Nobody behind it. Then somebody.", weapon: "measuring spike", place: "road", hours: [6, 18], rarity: "Common", trait: { id: "veil", name: "Measured Step", tip: "Always one step out of reach.", dodge: 0.1 } },
  hollow_hymn: { name: "Hollow Hymn", intro: "A choir of one, humming under the bridge. The echo hums back wrong.", weapon: "bell clapper", place: "water", hours: [18, 24], rarity: "Uncommon", trait: { id: "crescendo", name: "Rising Hymn", tip: "Louder and deadlier as it weakens.", below: 0.4, atkMult: 1.35 } },
  smiling_neighbor: { name: "The Smiling Neighbour", intro: "He waves from a window in a house that's been empty for years.", weapon: "garden shears", place: "home", hours: [16, 22], rarity: "Common", trait: { id: "thorns", name: "Hedge Thorns", tip: "Reaching for him draws your own blood.", thornsFrac: 0.1 } },
  the_conductor: { name: "The Conductor", intro: "A whistle. A ticket punched in your hand. 'Last stop.'", weapon: "ticket punch", place: "road", hours: [0, 5], rarity: "Rare", trait: { id: "guardbreak", name: "All Aboard", tip: "No dodging the schedule: guarding blocks less.", guardTaken: 0.55 } },
  moth_mother: { name: "Moth Mother", intro: "Every streetlight dims. Wings, thousands of them, and in the middle, her.", weapon: "dust-wings", place: "any", hours: [21, 4], rarity: "Epic", trait: { id: "undertow", name: "Dust Choke", tip: "Moth dust weakens potions and dulls fury.", healMult: 0.65, furyDrain: 1 } },
  the_quiet_kid: { name: "The Quiet Kid", intro: "A child on a swing, facing away. 'Will you play with me forever?'", weapon: "jump rope", place: "park", hours: [17, 21], rarity: "Rare", trait: { id: "hush", name: "Shh, Game Time", tip: "Your class move recovers slower.", cdAdd: 1 } },
  ferryman_ash: { name: "The Ash Ferryman", intro: "A rowboat glides out of the dark with no oars. He holds out his palm.", weapon: "oar blade", place: "water", hours: [22, 5], rarity: "Legendary", trait: { id: "feast", name: "The Fare", tip: "He collects: heals for a share of every blow.", steal: 0.18 } },
  the_long_man: { name: "The Long Man", intro: "Too tall for the doorway. Too tall for the street. Bending down to look at you.", weapon: "reaching hands", place: "any", hours: [0, 4], rarity: "Legendary", trait: { id: "ambush", name: "Out of Reach", tip: "He strikes first, from much too far away.", mult: 1.9 } }
};
// ---- Stalkers: 30 ORIGINAL ambush enemies (no real people, no film icons). Ambush while moving, scaled by
// localStorage "lifecraft.scares" (0 off, 1 low, 2 medium, 3 high). Losing costs nothing. See STALKERS-SPEC.md. ----
const STALKER_CFG = {
  checkMs: 15000,               // ambush roll cadence while moving
  moveM: 15,                    // must have moved this far since the last check
  chance: [0, 0.012, 0.03, 0.06], // per-check roll by scare level
  gapMin: [Infinity, 30, 25, 20], // minutes between ambushes by scare level (never closer)
  lurkChance: 0.6,              // share of rolls that first show a lurker (dread phase) instead of an instant ambush
  lurkMin: 70, lurkMax: 140, lurkTrigger: 22, lurkCreep: 5, lurkMs: 8 * 60 * 1000, uneaseR: 160,
  hpMult: 1.15, atkMult: 0.95, ahead: 0,
  xpMult: 2, goldMult: 2, minRarity: "Rare",
  rarityW: { Common: 10, Uncommon: 6, Rare: 3, Epic: 1.2, Legendary: 0.4 },
  placeBoost: 3, artRoot: "art/stalkers/"
};
const STALKER_CODEX_VER = 1;
function scareLevel() { try { const v = localStorage.getItem("lifecraft.scares"); const n = v == null ? 2 : +v; return n >= 0 && n <= 3 ? n : 2; } catch (e) { return 2; } }
function inHours(h, hr) { if (!h) return true; const [a, b] = h; return a <= b ? hr >= a && hr < b : hr >= a || hr < b; }
// Place kind near the player: LifeCraftMap.placeKind(lat,lng) if the map provides it (spec), else road/park via nearestRoad.
function stalkerPlace(p) {
  const M = window.LifeCraftMap; if (!M || !p) return null;
  try { if (typeof M.placeKind === "function") { const k = M.placeKind(p.lat, p.lng); if (k) return String(k); } } catch (e) {}
  try { if (typeof M.nearestRoad === "function") { const r = M.nearestRoad(p.lat, p.lng, 30); if (r) return r.kind === "path" ? "park" : "road"; } } catch (e) {}
  return null;
}
function eligibleStalkers(hour, place) {
  return Object.keys(STALKERS).filter((id) => inHours(STALKERS[id].hours, hour)).map((id) => { const s = STALKERS[id];
    return { id, w: (STALKER_CFG.rarityW[s.rarity] || 1) * (place && s.place === place ? STALKER_CFG.placeBoost : 1) }; });
}
function pickStalker(hour, place, rng) { const l = eligibleStalkers(hour, place); return l.length ? pickW(l, rng || Math.random).id : null; }
// Stalker art (ArtBot): manifest stalkers.<id> {dir, frames, portrait, height_m} from assets/sprites/manifest.json (shared with lords).
// Lazy: only the encountered stalker's frames.json + one atlas are fetched; codex portraits load on demand (loading=lazy, found only).
const STALKER_ART = { frames: {}, pending: {} };
function stalkerManifest() { loadLordManifest(); return LORD_ART.stalkers || (ART.manifest && (ART.manifest.stalkers || (ART.manifest.battle_ui || {}).stalkers)) || null; }
function stalkerArt(id) {
  const m = stalkerManifest(), e = m && m[id];
  const dir = e && e.dir ? (/^(assets|art)\//.test(e.dir) ? e.dir : "assets/" + e.dir).replace(/\/?$/, "/") : STALKER_CFG.artRoot + id + "/";
  const f = (x) => x ? (/^(assets|art)\//.test(x) ? x : dir + x) : null;
  // v48: height_m = cell/billboard; figure_height_m = visible feet-to-head (labels, hit areas, HP-bar anchors / --hm).
  const fig = (e && (+e.figure_height_m || +e.height_m)) || 1.8;
  return { dir, portrait: e ? f(e.portrait || "portrait.webp") : null, frames: e && e.frames !== false ? f(e.frames || "frames.json") : null, height_m: fig, cell_height_m: (e && +e.height_m) || fig, fromManifest: !!e };
}
function stalkerPhone() { return typeof matchMedia === "function" && matchMedia("(max-width: 600px)").matches; }
// Generic 2.5D sheet loader (stalkers + lords): <dir>views/34[/phone]/frames.json + albedo atlas, fetched once per key.
function loadSheet(dir, key, cb) {
  if (!dir || typeof fetch !== "function") return cb && cb(null);
  const phone = stalkerPhone(); key = key + (phone ? ":phone" : "");
  if (STALKER_ART.frames[key] !== undefined) return cb && cb(STALKER_ART.frames[key]);
  (STALKER_ART.pending[key] = STALKER_ART.pending[key] || []).push(cb);
  if (STALKER_ART.pending[key].length > 1) return;
  const vdir = dir + "views/34/" + (phone ? "phone/" : "");
  const done = (v) => { STALKER_ART.frames[key] = v; (STALKER_ART.pending[key] || []).forEach((f) => f && f(v)); delete STALKER_ART.pending[key]; };
  try {
    fetch(vdir + "frames.json").then((r) => r.ok ? r.json() : null).then((j) => {
      if (!j || !j.clips || !j.cell) return done(null);
      const alb = j.maps && j.maps.albedo ? (/^views\//.test(j.maps.albedo) ? dir + j.maps.albedo : vdir + j.maps.albedo) : vdir + "atlas_albedo.webp";
      const img = new Image(); img.onload = () => done({ ...j, src: alb, vdir }); img.onerror = () => done(null); img.src = alb;
    }).catch(() => done(null));
  } catch (e) { done(null); }
}
function loadStalkerFrames(id, cb) { const a = stalkerArt(id); if (!a.frames) return cb && cb(null); loadSheet(a.dir, "stalker:" + id, cb); }
// Billboard: CSS sprite inside host, playing `clip`; non-looping clips return to idle unless hold (death holds its last frame).
// onEnd fires when a non-looping clip finishes (or at once under reduced motion / missing art: onEnd(false)).
function playBillboard(host, dir, key, heightM, clip, onEnd) {
  if (!host) return onEnd && onEnd(false);
  loadSheet(dir, key, (F) => {
    if (!F || !host.isConnected) return onEnd && onEnd(false);
    const C = F.clips[clip] || F.clips.idle; if (!C) return onEnd && onEnd(false);
    let bb = host.querySelector(".lc-s-bb");
    if (!bb) { bb = document.createElement("i"); bb.className = "lc-s-bb"; host.appendChild(bb); }
    host.classList.add("lc-s-art"); host.style.setProperty("--hm", ((heightM || 1.8) / 1.8).toFixed(3)); host.dataset.clip = clip;
    const [cw, ch] = F.cell, [aw, ah] = F.atlas || [cw * F.cols, ch * F.rows];
    bb.style.cssText = `background-image:url('${F.src}');aspect-ratio:${cw}/${ch};`;
    const show = (i) => { const n = C.start + i, x = n % F.cols, y = Math.floor(n / F.cols); bb.style.backgroundSize = `${aw / cw * 100}% ${ah / ch * 100}%`; bb.style.backgroundPosition = `${F.cols > 1 ? x / (F.cols - 1) * 100 : 0}% ${F.rows > 1 ? y / (F.rows - 1) * 100 : 0}%`; host.dataset.frame = n; };
    clearInterval(host._t); let i = 0; show(0);
    if (reducedMotion()) { show(clip === "death" ? C.count - 1 : 0); if (!C.loop && onEnd) onEnd(true); return; }
    host._t = setInterval(() => { if (!host.isConnected) return clearInterval(host._t); i++; if (i >= C.count) { if (C.loop) i = 0; else { clearInterval(host._t); if (clip === "death") { show(C.count - 1); return onEnd && onEnd(true); } if (onEnd) onEnd(true); else playBillboard(host, dir, key, heightM, "idle"); return; } } show(i); }, 1000 / (C.fps || 8));
  });
}
function mountStalkerBillboard(host, id, clip) { const a = stalkerArt(id); if (!a.frames) return; playBillboard(host, a.dir, "stalker:" + id, a.height_m, clip); }
function stalkerStats() {
  const st = battleStatsState(); if (!st) return null;
  const o = st.stalkers && typeof st.stalkers === "object" ? st.stalkers : {};
  if (typeof o.met !== "number") o.met = 0; if (typeof o.survived !== "number") o.survived = 0; if (typeof o.defeated !== "number") o.defeated = 0;
  if (!o.codex || typeof o.codex !== "object") o.codex = {};
  o.v = STALKER_CODEX_VER; st.stalkers = o; return o;
}
function newStalkerBattle(id, user, rng) {
  const S = STALKERS[id], C = STALKER_CFG, u = user || state, pl = u.level || 1;
  const b = newBattle({ id: "stalker-" + id, level: pl + C.ahead, hordeId: "velvet_masque", name: S.name, count: 1 }, pl, (u.skills || []).length, "elite", rng);
  b.stalker = id; b.lordId = null; b.aura = null; b.noFleeTurns = 1;
  b.trait = { icon: "🔪", ...S.trait, tip: S.trait.tip };
  const crHp = (b.creature && b.creature.hp) || 1;
  b.creature = { ...b.creature, id: "stalker", name: S.weapon.replace(/^./, (c) => c.toUpperCase()), def: 0.05, speed: 1, atk: 1, attacks: [{ id: "slash", name: "Strikes with the " + S.weapon, mult: 1 }, { id: "lunge", name: "Lunges out of the dark", mult: 1.25, w: 0.4 }] };
  b.creatureId = "stalker";
  b.foeMax = b.foe = Math.round(b.foeMax / crHp * C.hpMult);
  b.dmgScale = (b.dmgScale || 1) * C.atkMult;
  return b;
}
const STALK = { last: Date.now(), // no ambush in the first gapMin minutes of a session
  pos: null, lurker: null, timer: null, uneaseT: null };
function reducedMotion() { return typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches; }
function stalkerGapOk(now) { const g = STALKER_CFG.gapMin[scareLevel()]; return isFinite(g) && now - Math.max(STALK.last || 0, stalkerLast()) >= g * 60000; }
function stalkerLast() { const o = stalkerStats(); return (o && o.last) || 0; }
function stalkerBusy() { const m = typeof document !== "undefined" && document.getElementById("modal"); return !!battle || (m && !m.hidden); }
// One tick: returns "ambush" | "lurk" | null. Exposed for tests with rng/now overrides.
function stalkerTick(opts) {
  opts = opts || {}; const now = opts.now || Date.now(), rng = opts.rng || Math.random, lvl = scareLevel();
  if (!lvl || typeof stand !== "function" || stalkerBusy()) return null;
  const p = stand();
  if (STALK.lurker) return lurkerStep(p, now, true);
  const moved = STALK.pos ? meters(p, STALK.pos) : 0; STALK.pos = { lat: p.lat, lng: p.lng };
  if (!opts.force && (moved < STALKER_CFG.moveM || !stalkerGapOk(now) || rng() >= STALKER_CFG.chance[lvl])) return null;
  const id = opts.id || pickStalker(new Date(now).getHours(), stalkerPlace(p), rng); if (!id) return null;
  if (!opts.instant && rng() < STALKER_CFG.lurkChance) { spawnLurker(id, p, rng, now); return "lurk"; }
  stalkerAmbush(id); return "ambush";
}
function spawnLurker(id, p, rng, now) {
  const C = STALKER_CFG; let at = mapRandomWalkable(p, C.lurkMin, C.lurkMax);
  if (at && meters(p, at) < C.lurkMin * 0.9) at = null; // Lily: the map's walkable picker can return a point inside lurkMin (seen at Lee Ridge); fall back to the ring
  if (!at) { const a = rng() * Math.PI * 2, d = C.lurkMin + rng() * (C.lurkMax - C.lurkMin); at = { lat: p.lat + Math.cos(a) * d / 111320, lng: p.lng + Math.sin(a) * d / (111320 * Math.cos(p.lat * Math.PI / 180)) }; }
  STALK.lurker = { id, lat: at.lat, lng: at.lng, t: now || Date.now() };
  try { const M = window.LifeCraftMap; if (M && typeof M.addMarker === "function") M.addMarker({ id: "stalker-lurk", kind: "stalker", lat: at.lat, lng: at.lng, className: "lc-stalker-marker" }); } catch (e) {}
  paintUnease();
}
function clearLurker() { STALK.lurker = null; try { const M = window.LifeCraftMap; if (M && typeof M.removeMarker === "function") M.removeMarker("stalker-lurk"); } catch (e) {} paintUnease(); }
function lurkerStep(p, now, creep) {
  const L = STALK.lurker, C = STALKER_CFG;
  if (now - L.t > C.lurkMs) { clearLurker(); return null; }
  const d = meters(p, L);
  if (d <= C.lurkTrigger) { const id = L.id; clearLurker(); stalkerAmbush(id); return "ambush"; }
  if (!creep) return null;
  const f = Math.min(1, C.lurkCreep / d); L.lat += (p.lat - L.lat) * f; L.lng += (p.lng - L.lng) * f; // it creeps closer
  try { const M = window.LifeCraftMap; if (M && typeof M.moveMarker === "function") M.moveMarker("stalker-lurk", L.lat, L.lng); } catch (e) {}
  paintUnease(); return null;
}
// Unease: full-screen vignette + distortion that grows as the lurker nears; heartbeat/whisper (guarded); rare glimpse.
function uneaseLevel() { if (!STALK.lurker || typeof stand !== "function") return 0; const d = meters(stand(), STALK.lurker); return Math.max(0, Math.min(1, 1 - (d - STALKER_CFG.lurkTrigger) / (STALKER_CFG.uneaseR - STALKER_CFG.lurkTrigger))); }
function paintUnease() {
  if (typeof document === "undefined" || !document.body) return;
  let el = document.getElementById("lc-unease"); const u = uneaseLevel(), lvl = scareLevel();
  if (!u || stalkerBusy()) { if (el) el.remove(); return; }
  if (!el) { el = document.createElement("div"); el.id = "lc-unease"; el.setAttribute("aria-hidden", "true"); el.innerHTML = `<i class="lc-u-vig"></i><i class="lc-u-grain"></i><i class="lc-u-glimpse"></i>`; document.body.appendChild(el); }
  el.style.setProperty("--u", (u * (lvl === 1 ? 0.55 : 1)).toFixed(2));
  el.className = "lc-scare-" + lvl + (reducedMotion() ? " lc-rm" : "");
  const now = Date.now();
  if (now - (STALK.beat || 0) > 6000 - u * 4000) { STALK.beat = now; stalkerSound(u > 0.6 ? "stalker-whisper" : "stalker-heartbeat"); if (u > 0.5) HAPTICS.buzz("hit"); }
  if (u > 0.55 && !reducedMotion() && Math.random() < 0.15) { el.classList.add("glimpse"); setTimeout(() => el.classList.remove("glimpse"), 420); }
}
function stalkerSound(ev) {
  try { const LS = window.LifeCraftSound; if (LS && typeof LS.play === "function" && (!Array.isArray(LS.events) || LS.events.includes(ev))) { LS.play(ev); return true; } } catch (e) {}
  return false;
}
// Jump scare entrance: flash (fade under reduced motion), screen shake, sting, haptic; then the fight.
function stalkerAmbush(id) {
  if (!STALKERS[id] || stalkerBusy()) return false;
  const S = STALKERS[id], o = stalkerStats(), now = Date.now(), rm = reducedMotion(), lvl = scareLevel();
  STALK.last = now; if (o) o.last = now;
  const j = document.createElement("div"); j.id = "lc-jump"; j.className = "lc-scare-" + lvl + (rm ? " lc-rm" : ""); j.setAttribute("role", "alert");
  const pa = stalkerArt(id).portrait; loadStalkerFrames(id); // warm this one stalker's atlas during the scare
  j.innerHTML = `<div class="lc-j-fig">${pa ? `<img class="lc-j-portrait" src="${pa}" alt="" onerror="this.remove()">` : ""}${stalkerFigure(id)}</div><div class="lc-j-text"><b>${esc(S.name)}</b><span>${esc(S.intro)}</span></div>`;
  document.body.appendChild(j);
  if (!rm) { document.body.classList.add("lc-jump-shake"); setTimeout(() => document.body.classList.remove("lc-jump-shake"), 600); }
  if (!stalkerSound("stalker-sting")) SFX.play("crit");
  HAPTICS.buzz("defeat");
  setTimeout(() => { j.remove(); openStalker(id); }, rm ? 1400 : 1100);
  return true;
}
function stalkerFigure(id) {
  const a = stalkerArt(id), S = STALKERS[id];
  return `<span class="lc-stalker-sil" data-stalker="${id}" data-place="${S.place}" style="--hm:${(a.height_m / 1.8).toFixed(3)}"><i class="lc-s-head"></i><i class="lc-s-body"></i><i class="lc-s-eyes"></i></span>`;
}
function openStalker(id) {
  const m = document.getElementById("modal");
  if (battle && (m.hidden || !m.querySelector(".lc3d"))) battle = null;
  if (battle || !STALKERS[id]) return false;
  openSatchel.open = false; m.hidden = true; m.innerHTML = "";
  loadArtManifest();
  const o = stalkerStats(), now = Date.now();
  if (o) { o.met++; const c = o.codex[id] || (o.codex[id] = { first: now, met: 0, defeated: 0 }); c.met++; }
  try { save(); } catch (e) {}
  battle = newStalkerBattle(id, state);
  guardCombatMusic(); lcSound("music", "combat");
  battle.you = playerHp(); battle.gear = gearBonus(state);
  if (battle.gear.hp) { battle.youMax += battle.gear.hp; battle.you = Math.min(battle.youMax, battle.you); } // playerHp() already counts gear HP
  const cur = { stalker: id, lordId: null, hordeId: "stalker", creatureId: "stalker", creatureName: STALKERS[id].name, level: battle.level, art: { dir: stalkerArt(id).dir, fallback: "css" } };
  battle.current = cur; LCCurrent.v = cur;
  try { window.dispatchEvent(new CustomEvent("lifecraft:battlecreature", { detail: cur })); } catch (e) {}
  battle.log = STALKERS[id].intro + " There's no running yet. A loss costs nothing.";
  paintBattle(); armIdle();
  return true;
}
function stalkerWin(b) {
  const C = HORDE_CONFIG, K = STALKER_CFG, S = STALKERS[b.stalker];
  const quest = { id: "stalker-" + b.stalker + "-" + Date.now(), title: "Survive " + S.name, pillar: "Body", type: "Personal", xp: Math.round((C.xpBase + b.level * C.xpPerLvl) * K.xpMult), coins: Math.round((C.goldBase + b.level * C.goldPerLvl) * K.goldMult), status: "active" };
  const lvl0 = state.level; let drop = null;
  const result = LifeCraftEngine.completeQuest(state, quest, { seal: "horde" });
  if (result.success) { state = { ...state, ...result.updatedUser }; shadowGateApply(state); drop = result.chest;
    if (!isGearDrop(drop)) { drop = bossJewel(); drop.name = S.name + "'s " + (drop.kind === "ring" ? "Ring" : "Charm"); if (drop.kind !== "ring") drop.img = "assets/charm-ward.webp"; drop.text = "Taken from " + S.name + "."; }
    randomizeDrop(drop, state.level, null, { minRarity: K.minRarity });
    if (drop.kind === "ring" || drop.kind === "necklace") { state.trinkets = state.trinkets || []; state.trinkets.unshift(drop); } else keepDrop(drop); }
  const o = stalkerStats();
  if (o) { o.defeated++; const c = o.codex[b.stalker] || (o.codex[b.stalker] = { first: Date.now(), met: 1, defeated: 0 }); c.defeated++; }
  state.hp = Math.max(1, b.you);
  try { recordFight({ ...b, hordeId: "stalker", name: S.name }, "win", { xp: quest.xp, gold: quest.coins, drop }); } catch (e) {}
  save(); battle = null; lcSound("music", "hub");
  revealRitual(drop ? drop.name : "You walk away", (drop && drop.img) || "assets/cache-open.jpg", esc(`${S.name} is gone, for now. +${quest.xp} XP · +${quest.coins} gold.`), "YOU SURVIVED", quest.xp, drop && drop.rarity);
  decorateReveal(drop);
  SFX.play("victory"); HAPTICS.buzz("victory"); setTimeout(() => SFX.play(state.level > lvl0 ? "levelup" : "loot"), 450);
  try { paintWorld(); } catch (e) {}
}
function stalkerCodexHtml() {
  const o = stalkerStats(); if (!o) return "";
  const ids = Object.keys(STALKERS), found = ids.filter((id) => o.codex[id]).length;
  return `<h3>Stalkers</h3><div class="lc-st-stalk"><div><b>${o.met}</b><small>Ambushes</small></div><div><b>${o.defeated}</b><small>Defeated</small></div><div><b>${o.survived}</b><small>Escaped</small></div><div><b>${found}/${ids.length}</b><small>Codex</small></div></div>
    <ul class="lc-st-codex">${ids.map((id) => { const c = o.codex[id], S = STALKERS[id]; const pa = c && stalkerArt(id).portrait;
    return c ? `<li class="found ${rarityClass(S.rarity)}" title="${esc(S.intro)}">${pa ? `<img class="lc-cx-portrait" loading="lazy" src="${pa}" alt="" onerror="this.remove()">` : ""}<b>${esc(S.name)}</b><small>${esc(S.trait.name)} · ${esc(S.weapon)} · ${c.defeated}/${c.met} beaten</small></li>` : `<li class="unknown"><b>? ? ?</b><small>Not yet met</small></li>`; }).join("")}</ul>`;
}
function stalkerEscape(b) { const o = stalkerStats(); if (o && b && b.stalker) o.survived++; }
// Battle-screen dressing: dark arena classes, no Leave on turn 1, low-HP blood vignette, scare intensity.
function dressStalker() {
  const b = battle, el = document.querySelector("#modal .lc3d"); if (!b || !el) return;
  el.classList.add("lc-stalker-fight", "lc-scare-" + (scareLevel() || 1)); if (reducedMotion()) el.classList.add("lc-rm");
  if (b.you <= b.youMax * 0.3) el.classList.add("lc-lowhp");
  el.dataset.stalker = b.stalker;
  try { const hi = el.querySelector(".duelist.you img"), hh = hi && hi.getBoundingClientRect().height; if (hh > 20) el.style.setProperty("--hero", Math.round(hh) + "px"); } catch (e) {}
  mountStalkerBillboard(el.querySelector(".lc-stalker-sil"), b.stalker, b.phase === "answer" ? "attack" : b.phase === "strike" ? "hit" : "idle");
  const leave = el.querySelector('[data-act="leave-battle"]');
  if (leave) {
    if (b.turn < (b.noFleeTurns || 0)) { leave.disabled = true; leave.title = "It's too close to run."; leave.textContent = "Can't run"; }
    else { leave.disabled = false; leave.title = ""; leave.textContent = "Leave"; }
  }
  const eb = el.querySelector(".eyebrow"); if (eb) eb.outerHTML = `<div class="lc-lord lc-stalker-tag" style="--lord:#c01818"><b class="lc-lord-sigil">🔪</b><span>STALKER · ${esc(STALKERS[b.stalker].rarity.toUpperCase())}</span></div>`;
  if (!el.querySelector(".lc-s-grain")) el.insertAdjacentHTML("beforeend", `<i class="lc-s-grain" aria-hidden="true"></i><i class="lc-s-flicker" aria-hidden="true"></i><i class="lc-s-blood" aria-hidden="true"></i>`);
  if (b.you > b.youMax * 0.3) el.classList.remove("lc-lowhp");
}
if (typeof window !== "undefined" && typeof document !== "undefined") {
  setInterval(() => { try { stalkerTick(); } catch (e) {} }, STALKER_CFG.checkMs);
  setInterval(() => { try { if (STALK.lurker && !stalkerBusy()) { const r = lurkerStep(stand(), Date.now(), false); if (!r) paintUnease(); } } catch (e) {} }, 3000);
  document.addEventListener("click", (e) => { const t = e.target.closest && e.target.closest('[data-act="leave-battle"]'); if (t && battle && battle.stalker) stalkerEscape(battle); }, true);
}
// Bestiary lore cards (from ArtBot art-drop/LORE.md v37; horde names = NAMES.md / horde_overrides.json). Data only.
const BESTIARY_LORE = {"lords":{"lucifer":{"name":"Lucifer","title":"The Morning Star, Archangel Ruined","lines":["Once the brightest light in heaven, he fell for wanting a throne of his own (Paradise Lost). Now he wears a cracked halo and calls it a crown.","His choir sings of pride: Cindercherubs, Morningstar Cantors, the Herald of the Fall. Asmoday's masque dances at his court.","Weakness: pride. He never guards against someone he thinks is beneath him. Keep showing up, one small win at a time, and his halo cracks further."],"sub":"Lord of the Fallen Choir and the Velvet Masque"},"beelzebub":{"name":"Beelzebub","title":"Lord of the Flies","lines":["The Dictionnaire Infernal paints him as a vast fly with skull-marked wings; Binsfeld named him the prince of gluttony.","His Glutton Thralls and Ravener packs eat until they burst, and the Bone File marches on what's left.","Weakness: he can never stop consuming. Starve him with discipline, like the meal you planned or the habit you kept, and his court grows weak and slow."],"sub":"Lord of the Fly Court and the Bone File"},"belial":{"name":"Belial","title":"The Lawless King","lines":["The Ars Goetia's sixty-eighth spirit is beautiful to look at and false at the core. He came in a chariot of fire and kept no law but his own.","His Iron Shades forge broken oaths into armour, and his Ash Walkers drag the chains of promises nobody kept.","Weakness: he can't stand a kept promise. Every streak you hold is a law he can't break, and his iron rusts with each one."],"sub":"Lord of the Iron Shades and the Ash Walkers"},"leviathan":{"name":"Leviathan","title":"Serpent of the Deep","lines":["Job says no one is bold enough to rouse him. Binsfeld made him the prince of envy, coiled beneath the waters of comparison.","The Brinebound, the Brine Augurs and the Tidelord of Envy drag down anyone who measures themselves against others. The Moss Court grows over the drowned.","Weakness: envy blinds him to his own scales. Measure yourself only against who you were yesterday and his tide can't reach you."],"sub":"Lord of the Drowned Tide and the Moss Court"}},"stalkers":{"butcher_hollow":{"name":"The Hollow Butcher","title":"Stalker #1","lines":["A heavyset shape in a grease-dark apron, hood low, cleaver hanging lazy at his side.","He waits behind the last door of the night, sure you'll come back for seconds.","Weakness: he swings heavy and late. Step aside once and the cleaver bites the floor."]},"grinning_gus":{"name":"The Jester Who Won't Stop Smiling","title":"Stalker #2","lines":["A gaunt vaudeville jester in faded harlequin, porcelain grin carved too wide.","He coils rusted wire around anyone who stops to watch the show.","Weakness: the grin is only a mask. Refuse to laugh, keep moving, and the act collapses."]},"lantern_man":{"name":"The Lantern on the Hook","title":"Stalker #3","lines":["A gaunt cloaked walker with a candle swinging from a hooked pole.","The warm light draws the lost off the path; the hook does the rest.","Weakness: the flame is his heart. Snuff it and he's only a shadow in a cloak."]},"the_gentleman":{"name":"The Gentleman Without a Face","title":"Stalker #4","lines":["A tall tweed-coated caller, bowler tipped, face bound in grey linen.","He knocks politely and waits, cane tapping, for you to let him in.","Weakness: he can't enter uninvited. Say no, close the door, and he walks on."]},"sister_hush":{"name":"Sister Hush","title":"Stalker #5","lines":["A veiled nun in ash-grey, finger raised to where her lips should be.","Her rosary tightens around anyone who speaks a goal out loud and then never chases it.","Weakness: silence is her only weapon. Say your aim and do it, and the beads snap."]},"the_drowned_bride":{"name":"The Drowned Bride","title":"Stalker #6","lines":["Pond water drips from her wedding dress, and weed tangles her veil.","She still waits at the edge of the water for a promise that never came.","Weakness: she's bound to the shore. Lead the fight onto dry ground and she falters."]},"mister_tally":{"name":"Mister Tally","title":"Stalker #7","lines":["A thin schoolmaster with chalk-white hands and marks scratched all over his coat.","He counts every day you skipped, and his chalk blade grows longer with each one.","Weakness: a new streak wipes his slate. Win today and the blade crumbles to dust."]},"rain_coat":{"name":"The Yellow Raincoat","title":"Stalker #8","lines":["A dripping yellow coat with the hood pulled tight around a dark hollow.","He comes with the storm and the excuse to stay inside.","Weakness: rain can't stop you. Go out anyway and his umbrella spike rusts through."]},"pale_jogger":{"name":"The Pale Jogger","title":"Stalker #9","lines":["A colourless runner frozen mid-stride, eyes blank and white.","He's the run you meant to take, still waiting on the road.","Weakness: he only lasts while you stand still. Lace up and outpace him."]},"the_tollkeeper":{"name":"The Tollkeeper","title":"Stalker #10","lines":["A hunched attendant in a peaked cap, coins lining the edge of his hook.","He charges a toll of hours from everyone who wastes their time.","Weakness: he can't take time you've already spent well. Pay him in progress, not excuses."]},"scarecrow_tom":{"name":"Scarecrow Tom","title":"Stalker #11","lines":["Stitched burlap and straw with faintly glowing stitched eyes, pitchfork in hand.","He guards fields nobody tends, and he's scared of the people who still do.","Weakness: straw burns. A lantern or any warm light sends him reeling."]},"the_babysitter":{"name":"The Babysitter","title":"Stalker #12","lines":["Hair over her face, grey cardigan, a phone glowing at her chin, scissors in her other hand.","She keeps you scrolling until the night is gone.","Weakness: put the phone down. Without its glow she can't see you."]},"fog_walker":{"name":"The Fog Walker","title":"Stalker #13","lines":["A man-shape of drifting mist with only a dim smile in the grey.","He fills the mornings you can't see past and wears away the will to start.","Weakness: mist fades in the light. Take the first step at sunrise and he thins to nothing."]},"dollmaker":{"name":"The Dollmaker","title":"Stalker #14","lines":["Hunched behind a cracked porcelain mask, porcelain doll-hands working a red-threaded needle.","He stitches people into perfect, still dolls that never try anything new.","Weakness: porcelain is brittle. One bold move and his hands crack."]},"night_shift":{"name":"The Night Shift","title":"Stalker #15","lines":["A janitor in a grey coverall, cap low, pushing a squeaking cart through empty halls.","He mops away the hours you meant for sleep and keeps the mop handle sharpened.","Weakness: he clocks out at bedtime. Sleep on time and his shift is over."]},"the_hitchhiker":{"name":"The Hitchhiker","title":"Stalker #16","lines":["Thumb out, head tilted too far, a rusted lug wrench behind his back.","He offers you a shortcut, and his kind of shortcut never arrives anywhere.","Weakness: he only rides with people who take the easy way. Walk the long road and he's left on the shoulder."]},"widow_web":{"name":"Widow Web","title":"Stalker #17","lines":["Mourning lace like cobwebs, a heavy veil, a long black hatpin.","She grieves every chance you let slip and pins you to the regret.","Weakness: her web tears when you move forward. Don't look back."]},"the_crooner":{"name":"The Crooner","title":"Stalker #18","lines":["A 1950s lounge singer in a dusty tux, face turned into shadow, a faint grin glowing.","His slow song asks you to rest a little longer, just one more verse.","Weakness: he can't sing over a beat. Change the tempo of your day and his mic cord snaps."]},"stormcaller_sal":{"name":"Stormcaller Sal","title":"Stalker #19","lines":["A lanky figure in an oilskin coat, eyes crackling blue-white, lightning rod in hand.","Sal drags the storm toward whatever you were about to start.","Weakness: lightning strikes the tallest thing. Stay low, keep going, and Sal's rod draws the bolt onto himself."]},"ice_cream_man":{"name":"The Ice Cream Man","title":"Stalker #20","lines":["A stained white uniform and paper cap, with arms far too long and a hooked scoop.","He rings his bell at the exact moment your willpower runs out.","Weakness: he only trades in treats. Bring your own good fuel and his bell falls silent."]},"the_mourner":{"name":"The Mourner","title":"Stalker #21","lines":["A black umbrella shades a face nobody has seen. A funeral spade, a wilted bouquet.","He digs graves for the plans you gave up on.","Weakness: he can only bury what you abandon. Pick one plan back up and his spade breaks."]},"chain_lady":{"name":"The Chain Lady","title":"Stalker #22","lines":["A dockworker with a scarf over her face, dragging a rusted anchor chain.","She hooks people to the past, link by heavy link.","Weakness: the chain is only as strong as its weakest link. Break one old habit and it all falls loose."]},"the_surveyor":{"name":"The Surveyor","title":"Stalker #23","lines":["A dirty hi-vis vest, a dark visor, a tripod, a long measuring spike.","He measures how far behind you are and drives a spike at every gap.","Weakness: he can't measure tomorrow. Set the next small goal and his numbers stop adding up."]},"hollow_hymn":{"name":"The Hollow Hymn","title":"Stalker #24","lines":["A chorister in greyed robes, mouth a dark silent hole, bell clapper in hand.","Its hymn is the voice that tells you not to bother.","Weakness: it can't out-sing a real voice. Say your goal out loud and the hymn falls hollow."]},"smiling_neighbor":{"name":"The Smiling Neighbour","title":"Stalker #25","lines":["A tidy cardigan, pressed khakis, a glossy porcelain smile, garden shears.","He trims anyone who grows faster than the hedge.","Weakness: he needs your approval. Stop needing his and the shears go dull."]},"the_conductor":{"name":"The Conductor","title":"Stalker #26","lines":["An old train conductor, cap low, glowing eyes, brass ticket punch clicking.","He punches your ticket for a train that already left: it's too late, you missed it.","Weakness: there's always another train. Board the next one and his punch jams."]},"moth_mother":{"name":"The Moth Mother","title":"Stalker #27","lines":["A woman wrapped in clinging grey moths, dusty wings folded, an old oil lamp in her hands.","She draws you toward easy, bright distractions and lets you circle until you're spent.","Weakness: her moths flee real light. Turn toward your true goal and the swarm scatters."]},"the_quiet_kid":{"name":"The Quiet Kid","title":"Stalker #28","lines":["A small figure standing still with its back to you, a faded jump rope hanging from one hand.","It's waiting for someone to come and play, the part of you that stopped trying new things.","Weakness: it isn't here to fight. Try something new today, just for fun, and it skips away."]},"ferryman_ash":{"name":"Ferryman Ash, Legendary","title":"Stalker #29","lines":["An ash-grey rower in a deep hood with ember eyes and robes crumbling at the hem.","He rows the burnt-out across the river of giving up and keeps their oars as fares.","Weakness: he only carries people who've stopped. Keep rowing your own boat and he has no fare to take. Beating him is a legendary feat."]},"the_long_man":{"name":"The Long Man, Legendary","title":"Stalker #30","lines":["Impossibly tall, bent double, hands long enough to reach into any room.","He reaches for anyone who thinks the goal is too far away.","Weakness: he's slow to straighten. Break the big goal into small steps and slip under his reach. Beating him is a legendary feat."]}},"hordes":{"bone_file/grunt":{"name":"Skeleton Footman","title":"Bone File, Grunt","lines":["A rust-and-bone soldier with red pinprick eyes, its scythe held low like a farm tool it forgot how to use.","It marches wherever it's told, because it has nothing left of its own.","Weakness: it only goes through the motions. Do the same thing on purpose, like a set rep or a planned walk, and you outlast it."],"sub":"Under Beelzebub"},"bone_file/caster":{"name":"Bone Archer","title":"Bone File, Caster","lines":["The tallest of the file, layered in spiked ribs, with a curved blade it pretends is a bow.","It strikes from far off, aiming at the things you keep putting off.","Weakness: it can't fight up close. Close the distance and start the task today, and its aim is worthless."],"sub":"Under Beelzebub"},"bone_file/skirmisher":{"name":"Marrow Crawler","title":"Bone File, Skirmisher","lines":["A low, bone-plated crawler with one ember eye, skittering on hooked claws.","It gnaws at sleep, slipping in during the late-night scroll.","Weakness: it hates the light. Put the phone down and go to bed on time, and it starves."],"sub":"Under Beelzebub"},"bone_file/elite":{"name":"Ossuary Knight","title":"Bone File, Elite","lines":["A hooded skeletal lord with a jagged crown and a reaping scythe, made from every excuse you ever buried.","The file reforms around him and won't break until he falls.","Weakness: his crown is borrowed. Admit one excuse out loud and fix it, and his armour falls apart."],"sub":"Under Beelzebub"},"ash_walkers/grunt":{"name":"Cinder Husk","title":"Ash Walkers, Grunt","lines":["A chain-draped skull wraith smouldering inside its hood, dragging promises nobody kept.","It shuffles after anyone who said \"tomorrow\".","Weakness: it burns out fast. Keep one promise today and the husk crumbles to cold ash."],"sub":"Under Belial"},"ash_walkers/caster":{"name":"Ember Speaker","title":"Ash Walkers, Caster","lines":["The tallest hood with the brightest eyes, whispering reasons to quit in a voice like a dying fire.","Its sparks catch on doubt.","Weakness: it needs your agreement. Talk back with one thing you finished and its embers gutter."],"sub":"Under Belial"},"ash_walkers/skirmisher":{"name":"Soot Runner","title":"Ash Walkers, Skirmisher","lines":["A narrow, fast wraith trailing soot and rattling chain.","It darts in when you're tired and steals the streak you almost had.","Weakness: it can't follow a routine. Do the same small habit at the same time every day and it loses your trail."],"sub":"Under Belial"},"ash_walkers/elite":{"name":"Pyre Warden","title":"Ash Walkers, Elite","lines":["The largest hood of the procession, eyes like coals, chains heavy with broken vows.","It guards the pyre where abandoned goals are burned.","Weakness: the pyre needs fuel. Pick one abandoned goal back up and the warden's fire dies."],"sub":"Under Belial"},"iron_shades/grunt":{"name":"Rust Shade","title":"Iron Shades, Grunt","lines":["A pointed Y-slit helm over cracked black plate, magenta fire leaking from the seams.","Forged from an oath someone broke.","Weakness: rust spreads where nothing moves. Keep moving every day and its joints seize."],"sub":"Under Belial"},"iron_shades/caster":{"name":"Forge Whisper","title":"Iron Shades, Caster","lines":["A slim armoured shade cupping violet forge-fire, murmuring \"you've always been this way\".","Its heat turns habits into iron.","Weakness: iron can be reforged. Change one small habit on purpose and its spell cools."],"sub":"Under Belial"},"iron_shades/skirmisher":{"name":"Chain Wraith","title":"Iron Shades, Skirmisher","lines":["A lean plated shade with a burning chain whip.","It lashes at the ankles of anyone trying to start something new.","Weakness: the chain only has so much reach. Take the first step and you're already past it."],"sub":"Under Belial"},"iron_shades/elite":{"name":"Anvil Knight","title":"Iron Shades, Elite","lines":["The biggest helm in the iron line, with a forge hammer and plate fused shut by its own fire.","It hammers every mistake into a reason to give up.","Weakness: it can't bend. Forgive one mistake and try again, and its blows miss."],"sub":"Under Belial"},"moss_court/grunt":{"name":"Bog Courtier","title":"Moss Court, Grunt","lines":["An antlered root-and-moss courtier with dim green eyes, rooted in the swamp of comfort.","It wraps around anyone who sits still too long.","Weakness: roots tear when you stand up. Get up and go outside, and it lets go."],"sub":"Under Leviathan"},"moss_court/caster":{"name":"Spore Herald","title":"Moss Court, Caster","lines":["A mossy herald with an antler staff, puffing glowing spores of \"just five more minutes\".","Breathing them in makes the couch feel like home.","Weakness: fresh air scatters spores. Open a window, take a walk, and the haze clears."],"sub":"Under Leviathan"},"moss_court/skirmisher":{"name":"Thorn Page","title":"Moss Court, Skirmisher","lines":["A small, quick antlered page bristling with thorns.","It pricks at every unfinished chore until they pile up.","Weakness: it's tiny alone. Clear one chore right now and it has nothing to hide behind."],"sub":"Under Leviathan"},"moss_court/elite":{"name":"Lichen Regent","title":"Moss Court, Elite","lines":["A huge antlered monarch grown over with lichen, slow as a season and just as patient.","It grows over anything you stop tending.","Weakness: lichen can't grow on anything that moves. Tend your goals daily and its court withers."],"sub":"Under Leviathan"},"fallen_choir/grunt":{"name":"Cindercherub","title":"Fallen Choir, Grunt","lines":["A squat ash-skinned cherub whose wings burnt off in the Fall.","It charges blindly, screaming the one note it remembers.","Weakness: it never looks before it leaps. Sidestep it (plan before you act) and it stumbles."],"sub":"Under Lucifer"},"fallen_choir/caster":{"name":"Morningstar Cantor","title":"Fallen Choir, Caster","lines":["A gaunt burnt seraph raising a hellfire star while it sings Lucifer's hymn of pride.","The song says you're too good to need help.","Weakness: interrupt the song. Ask someone for help and the star gutters out."],"sub":"Under Lucifer"},"fallen_choir/skirmisher":{"name":"Lament Shade","title":"Fallen Choir, Skirmisher","lines":["A smoke-robed hymn wraith that leaps on a scream.","It feeds on self-pity and old regrets.","Weakness: it's fast but frail. One clean, honest effort today breaks it."],"sub":"Under Lucifer"},"fallen_choir/elite":{"name":"Herald of the Fall","title":"Fallen Choir, Elite","lines":["Lucifer's tarnished-gold herald with a flaming spear, announcing that you've already lost.","Proud, slow to turn, never looks down.","Weakness: hit it from the flank. Small, humble steps it doesn't notice will bring it down."],"sub":"Under Lucifer"},"fly_court/grunt":{"name":"Glutton Thrall","title":"Fly Court, Grunt","lines":["A chained, bloated crimson brute with a cleaver and an endless appetite.","It drags you towards one more snack, one more episode.","Weakness: it's slow and always hungry. Walk away from the second helping and you outpace it."],"sub":"Under Beelzebub"},"fly_court/caster":{"name":"Pyre Gorger","title":"Fly Court, Caster","lines":["A robed hellfire glutton that vomits flame, swollen on everything it ever wanted.","Craving is its fuel.","Weakness: the flame needs a breath to swell. Pause ten seconds before you give in and strike in the gap."],"sub":"Under Beelzebub"},"fly_court/skirmisher":{"name":"Ravener","title":"Fly Court, Skirmisher","lines":["A rib-thin crimson demon with hooked sickles, starving and reckless.","It lunges at every impulse buy and every quick fix.","Weakness: it overcommits every lunge. Wait a day before buying and it trips over itself."],"sub":"Under Beelzebub"},"fly_court/elite":{"name":"Warden of the Flies","title":"Fly Court, Elite","lines":["Beelzebub's horned knight with a flaming greatsword and burning chains, wrapped in a cloud of flies.","It guards the feast hall of excess.","Weakness: his chains burn him too. Keep one discipline for a week and his own fire wears him down."],"sub":"Under Beelzebub"},"drowned_tide/grunt":{"name":"Brinebound Thrall","title":"Drowned Tide, Grunt","lines":["A drowned sailor-demon dragging a rusted anchor chain, staring at other ships.","It pulls you under with comparison.","Weakness: it's waterlogged and slow on land. Stop scrolling other people's lives and it can't follow you."],"sub":"Under Leviathan"},"drowned_tide/caster":{"name":"Brine Augur","title":"Drowned Tide, Caster","lines":["A kelp-robed sea warlock spinning a green hellfire whirlpool of \"they have it better\".","Its tide rises with envy.","Weakness: it can't see past its own hood. Write down three things you're grateful for and the whirlpool stops."],"sub":"Under Leviathan"},"drowned_tide/skirmisher":{"name":"Leviathan's Eel","title":"Drowned Tide, Skirmisher","lines":["A slick serpentine demon with a barbed trident, lunging from the shallows.","It strikes when someone else succeeds.","Weakness: land it and it flails. Congratulate them and mean it, and it's beached."],"sub":"Under Leviathan"},"drowned_tide/elite":{"name":"Tidelord of Envy","title":"Drowned Tide, Elite","lines":["Leviathan's barnacled champion with a giant anchor, crusted in everything it coveted.","It chases the brightest hero.","Weakness: it leaves its back open. Race only your past self and you strike from behind."],"sub":"Under Leviathan"},"velvet_masque/grunt":{"name":"Masked Reveler","title":"Velvet Masque, Grunt","lines":["A stout horned reveler behind a porcelain grin, swinging a spiked cudgel.","It dances you away from the things that matter.","Weakness: break the mask. Say no to one party you don't want and it flees the dance."],"sub":"Under Lucifer (Asmoday's court)"},"velvet_masque/caster":{"name":"Mirror Succubus","title":"Velvet Masque, Caster","lines":["A pale demoness weaving orbiting mirror shards that only show what you lack.","Every reflection is a lie about your worth.","Weakness: shatter one shard. Name one thing you like about yourself and her spell cracks."],"sub":"Under Lucifer (Asmoday's court)"},"velvet_masque/skirmisher":{"name":"Silk Stalker","title":"Velvet Masque, Skirmisher","lines":["A veiled incubus with twin stilettos and a serpent tail, striking from silk shadows.","It whispers temptations at 2 a.m.","Weakness: it's paper-thin when caught. Tell a friend what you're avoiding and it can't hide."],"sub":"Under Lucifer (Asmoday's court)"},"velvet_masque/elite":{"name":"Asmoday, the Masque King","title":"Velvet Masque, Elite","lines":["The three-headed master of the masque (bull, crowned man, ram), robed in red velvet.","Each head rules a different temptation: wrath, vanity, lust.","Weakness: each head must be humbled in turn. Beat one temptation at a time, not all at once."],"sub":"Under Lucifer"}}};
// ---- Bestiary / codex: 4 lords, 32 horde enemies, 30 stalkers. Met = portrait (lazy) + final name + lore; unmet = silhouette + "? ? ?". ----
// Seen-state: state.bestiary {v:1, hordes:{"<horde>/<role>":t}, lords:{id:t}}; stalkers reuse battleStats.stalkers.codex.
const BESTIARY_VER = 1, BEST_ROLES = ["grunt", "caster", "skirmisher", "elite"];
function bestiaryState() {
  if (typeof state === "undefined" || !state) return null;
  const o = state.bestiary && typeof state.bestiary === "object" ? state.bestiary : {};
  if (!o.hordes || typeof o.hordes !== "object") o.hordes = {};
  if (!o.lords || typeof o.lords !== "object") o.lords = {};
  if (!o.v) { // first run: lords whose legions you've already beaten count as met
    const st = state.battleStats && state.battleStats.byHorde || {};
    Object.keys(HORDE_CONFIG.lords).forEach((lid) => { if (HORDE_CONFIG.lords[lid].hordes.some((h) => st[h] > 0)) o.lords[lid] = o.lords[lid] || Date.now(); });
    Object.values(bossWinsStateSafe()).forEach((v) => { if (v && v.lordId) o.lords[v.lordId] = o.lords[v.lordId] || Date.now(); });
  }
  o.v = BESTIARY_VER; state.bestiary = o; return o;
}
function bossWinsStateSafe() { try { return bossWinsState() || {}; } catch (e) { return {}; } }
function markSeen(b) {
  const o = bestiaryState(); if (!o || !b) return;
  if (b.hordeId && HORDE_ROSTER[b.hordeId] && BEST_ROLES.includes(b.creatureId)) o.hordes[b.hordeId + "/" + b.creatureId] = o.hordes[b.hordeId + "/" + b.creatureId] || Date.now();
  if (b.lordId) o.lords[b.lordId] = o.lords[b.lordId] || Date.now();
}
// Final horde names: embedded NAMES.md/lore (final, Ko) > manifest entries["hordes/<h>/<role>"].name > roster.
// Older manifests carry placeholders like "Velvet Masque Elite", so the manifest only fills gaps.
function finalCreatureName(h, c, fallback) {
  const L = BESTIARY_LORE.hordes[h + "/" + c]; if (L && L.name) return L.name;
  try { const E = LORD_ART.entries, e = E && E["hordes/" + h + "/" + c]; if (e && e.name) return e.name; } catch (e) {}
  return fallback;
}
function hordePortrait(h, c) {
  const e = LORD_ART.entries && LORD_ART.entries["hordes/" + h + "/" + c];
  const dir = e && e.dir ? (/^(assets|art)\//.test(e.dir) ? e.dir : "assets/sprites/" + e.dir).replace(/\/?$/, "/") : HORDE_CONFIG.artRoot + h + "/" + c + "/";
  return dir + ((e && e.portrait) || "portrait.webp");
}
function lordPortrait(lid) { const m = LORD_ART.m && LORD_ART.m[lid], a = lordArt(lid); return a.dir + ((m && m.portrait) || "portrait.webp"); }
function stalkerPortrait(id) { const a = stalkerArt(id); return a.portrait || a.dir + "portrait.webp"; }
function bestiaryEntries() {
  const o = bestiaryState() || { hordes: {}, lords: {} }, sk = (stalkerStats() || { codex: {} }).codex, BL = BESTIARY_LORE;
  const lords = HORDE_CONFIG.lordOrder.map((id) => ({ group: "lords", id, met: !!o.lords[id], name: (BL.lords[id] || {}).name || HORDE_CONFIG.lords[id].name, lore: BL.lords[id] || null, img: lordPortrait(id), sigil: HORDE_CONFIG.lords[id].sigil }));
  const hordes = [];
  HORDE_CONFIG.lordOrder.forEach((lid) => HORDE_CONFIG.lords[lid].hordes.forEach((h) => BEST_ROLES.forEach((c) => { const k = h + "/" + c;
    hordes.push({ group: "hordes", id: k, horde: h, lordId: lid, met: !!o.hordes[k], name: finalCreatureName(h, c, HORDE_ROSTER[h].creatures[c].name), lore: BL.hordes[k] || null, img: hordePortrait(h, c) }); })));
  const stalkers = Object.keys(STALKERS).map((id) => ({ group: "stalkers", id, met: !!sk[id], name: (BL.stalkers[id] || {}).name || STALKERS[id].name, lore: BL.stalkers[id] || null, img: stalkerPortrait(id), rarity: STALKERS[id].rarity }));
  return { lords, hordes, stalkers };
}
function bestiaryCard(e) {
  if (!e.met) return `<li class="lc-bx-card unmet" data-bx="${esc(e.id)}"><span class="lc-bx-pic"><i class="lc-bx-sil"></i></span><b>? ? ?</b><small>Not yet met</small></li>`;
  const L = e.lore, fb = esc(e.sigil || (e.group === "stalkers" ? "🔪" : "👹"));
  return `<li class="lc-bx-card met${e.rarity ? " " + rarityClass(e.rarity) : ""}" data-bx="${esc(e.id)}" tabindex="0" role="button" aria-label="${esc(e.name)}"><span class="lc-bx-pic"><i class="lc-bx-sil"></i><img loading="lazy" src="${esc(e.img)}" alt="" onerror="this.replaceWith(Object.assign(document.createElement('b'),{className:'lc-bx-fb',textContent:'${fb}'}))"></span>
    <b class="lc-bx-name">${esc(e.name)}</b>${L ? `<small class="lc-bx-title">${esc(L.title)}${L.sub ? " · " + esc(L.sub) : ""}</small><ul class="lc-bx-lore">${L.lines.map((l) => `<li${/^Weakness:/.test(l) ? ' class="lc-bx-weak"' : ""}>${esc(l)}</li>`).join("")}</ul>` : ""}</li>`;
}
function openBestiary(tab) {
  const modal = document.getElementById("modal"); if (!modal || battle) return false;
  loadLordManifest(); openSatchel.open = false;
  tab = ["lords", "hordes", "stalkers"].includes(tab) ? tab : "lords";
  const E = bestiaryEntries(), cnt = (g) => `${E[g].filter((e) => e.met).length}/${E[g].length}`;
  const body = tab === "hordes"
    ? HORDE_CONFIG.lordOrder.map((lid) => HORDE_CONFIG.lords[lid].hordes.map((h) => `<h3 class="lc-bx-h" style="--lord:${HORDE_CONFIG.lords[lid].color}">${esc(HORDE_ROSTER[h].name)} <small>· ${esc(HORDE_CONFIG.lords[lid].name)}</small></h3><ul class="lc-bx-grid">${E.hordes.filter((e) => e.horde === h).map(bestiaryCard).join("")}</ul>`).join("")).join("")
    : `<ul class="lc-bx-grid">${E[tab].map(bestiaryCard).join("")}</ul>`;
  modal.hidden = false;
  modal.innerHTML = `<div class="cutscene lc-bestiary" data-tab="${tab}"><div class="eyebrow">BESTIARY</div><h2>Know your enemy</h2>
    <div class="lc-bx-tabs" role="tablist">${["lords", "hordes", "stalkers"].map((g) => `<button class="ghost${g === tab ? " on" : ""}" role="tab" aria-selected="${g === tab}" data-bx-tab="${g}">${g === "lords" ? "Demon Lords" : g === "hordes" ? "Hordes" : "Stalkers"} <small>${cnt(g)}</small></button>`).join("")}</div>
    <div class="lc-bx-body">${body}</div>
    <div class="actions"><button class="ghost" data-stats>Battle record</button><button class="primary" data-satchel-close>Close</button></div></div>`;
  return true;
}
document.addEventListener("click", (e) => {
  const t = e.target.closest ? e.target : null; if (!t) return;
  const tb = t.closest("[data-bx-tab]"); if (tb) { e.stopPropagation(); openBestiary(tb.dataset.bxTab); return; }
  if (t.closest("[data-bestiary]")) { e.stopPropagation(); const m = document.getElementById("modal"); m.hidden = true; m.innerHTML = ""; openBestiary(); return; }
  const c = t.closest(".lc-bx-card.met"); if (c) c.classList.toggle("open");
}, true);
document.addEventListener("keydown", (e) => {
  if (e.key !== "Enter" && e.key !== " ") return;
  const c = e.target && e.target.closest && e.target.closest(".lc-bx-card.met");
  if (!c) return;
  e.preventDefault();
  c.classList.toggle("open");
});
// ---- Lord boss billboard + death sequence (ArtBot v36/v37: death clip has the burst + sigil flare baked in). ----
// Art: lords.<id> -> assets/lords/<id>/views/34[/phone]/; the horde cut-out stays underneath as fallback.
function lordFigure(b) {
  const L = HORDE_CONFIG.lords[b.lordId], a = lordArt(b.lordId), src = String(b.img || "assets/horde-ash.png").replace(/(-cut)?\.png$/, "-cut.png");
  return `<div class="lc-horde lc-lord-stage" style="--lord:${L.color}"><span class="lc-lfig"><img class="lc-lord-cut" src="${src}" alt=""><span class="lc-lord-sil" data-lord="${b.lordId}"></span></span><i class="lc-embers"></i></div>`;
}
function lordHeight(lid) { const m = LORD_ART.m && LORD_ART.m[lid]; return (m && (+m.figure_height_m || +m.height_m)) || 3.3; }
function dressLord() {
  const b = battle, el = document.querySelector("#modal .lc3d"); if (!b || !el) return;
  const host = el.querySelector(".lc-lord-sil"); if (!host) return;
  try { const hi = el.querySelector(".duelist.you img"), hh = hi && hi.getBoundingClientRect().height; if (hh > 20) el.style.setProperty("--hero", Math.round(hh) + "px"); } catch (e) {}
  if (b.lordFallen) return; // death sequence owns the sprite
  const a = lordArt(b.lordId), clip = b.phase === "answer" ? "attack" : b.phase === "strike" ? "hit" : "idle";
  playBillboard(host, a.dir, "lord:" + b.lordId, lordHeight(b.lordId), clip);
  const on = () => host.classList.contains("lc-s-art") && (el.classList.add("lc-lord-art"), true);
  if (!on() && window.MutationObserver) { const mo = new MutationObserver(() => { if (on() || !host.isConnected) mo.disconnect(); }); mo.observe(host, { attributes: true, attributeFilter: ["class"] }); setTimeout(() => mo.disconnect(), 20000); }
}
// Boss victory: lord death clip (burst + sigil flare), screen shake, sound, haptic; CSS burst + sigil when art is missing.
// Reduced motion: no shake/animation, last death frame + static flare, shorter hold. Then the normal win flow runs.
function lordDeath(b, done) {
  b.lordFallen = true; b.busy = true; clearTimeout(b.idleTimer);
  const el = document.querySelector("#modal .lc3d"), L = HORDE_CONFIG.lords[b.lordId], a = lordArt(b.lordId), rm = reducedMotion();
  let finished = false; const finish = () => { if (finished) return; finished = true; document.body.classList.remove("lc-lordfall-shake"); done(); };
  if (!el) return finish();
  el.classList.add("lc-lord-dying"); if (rm) el.classList.add("lc-rm");
  b.log = (L.boss && L.boss.name ? L.boss.name : L.name) + " falls. The legion breaks."; const note = el.querySelector(".note"); if (note) note.textContent = b.log;
  const fx = document.createElement("div"); fx.className = "lc-lord-death"; fx.setAttribute("aria-hidden", "true"); fx.style.setProperty("--lord", L.color);
  fx.innerHTML = `<i class="lc-ld-ring"></i><i class="lc-ld-rays"></i>${a.sigil ? `<img class="lc-ld-sigil" src="${a.sigil}" alt="" onerror="this.replaceWith(Object.assign(document.createElement('b'),{className:'lc-ld-sigil',textContent:'${L.sigil}'}))">` : `<b class="lc-ld-sigil">${L.sigil}</b>`}`;
  (el.querySelector(".pack-wrap") || el).appendChild(fx);
  if (!rm) { document.body.classList.add("lc-lordfall-shake"); setTimeout(() => document.body.classList.remove("lc-lordfall-shake"), 700); }
  if (!stalkerSound("lord-death")) SFX.play("crit");
  HAPTICS.buzz("lordfall");
  const host = el.querySelector(".lc-lord-sil");
  // Art path: the baked clip carries burst + sigil, so the CSS layer only adds a soft glow. Missing art: full CSS burst.
  playBillboard(host, a.dir, "lord:" + b.lordId, lordHeight(b.lordId), "death", (ok) => { fx.classList.add(ok ? "art" : "css"); if (!ok) el.classList.add("lc-ld-noart"); setTimeout(finish, rm ? 700 : ok ? 500 : 1300); });
  setTimeout(finish, rm ? 2500 : 4500); // safety: never strand the player
  return true;
}
window.LCBattle = { lordDeath, playBillboard, loadSheet, BESTIARY_LORE, bestiaryState, bestiaryEntries, openBestiary, finalCreatureName, markSeen, loadStalkerFrames, _stalkerArt: STALKER_ART, _lordArt: LORD_ART, loadLordManifest, STALKERS, STALKER_CFG, stalkerStats, newStalkerBattle, stalkerTick, stalkerAmbush, openStalker, pickStalker, eligibleStalkers, inHours, scareLevel, uneaseLevel, stalkerArt, _stalk: STALK, shadowState, activeGate, shadowGateApply, shadowRelease, newShadowBattle, openShadow, shadowTaunt, mirrorTwin, mirrorPortalSpot, applyMirrorAura, reportStoryDefeat, lordOf, lordArt, bossWinsState, openStats, recordFight, battleStatsState, openTutorial, closeTutorial, tutorialSeen, TUTORIAL, weeklyBoss, isoWeek, ensureBoss, bossBeaten, uiArt, spriteSheet, rollGear, randomizeDrop, equippedRolls, rarityClass, decorateReveal, RARITY_ORDER, atkCurve, defCurve, typicalGear, battleStats, gearBonus, HAPTICS, get current() { return LCCurrent.v; }, HORDE_ROSTER, CREATURE_BASE, CREATURE_IDS, creatureStats, bandFor, pickCreature, artFor, ART, get lastTurn() { return battleAct.last || null; }, revalidateHordes, migrateHp, hordeSpot, mulberry32, topUpHordes, get seed() { return hordeSeed.value; }, SFX, rest, isResting, restTick, buyPotion, openSatchel, playerHp, playerMaxHp, HORDE_CONFIG, newBattle, battleStep, simBattles, POLICIES, respawnHorde, initHordes, requestBattle, openBattle, checkHorde };
