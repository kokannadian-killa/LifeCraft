/* LifeCraft local core loop.
   Manifesto-safe: no streak loss, no drained vials, no Shadow Self,
   no biometric proof of worth. Sensors and a place fix can seal a cache.
   Declining them never locks the action or removes earned progress. */
const LifeCraftEngine = (() => {
  const CLASSES = {
    Necromancer: { pillar: "Mind", stat: "Sight" },
    Sorcerer: { pillar: "Mind", stat: "Sight" },
    Assassin: { pillar: "Skills", stat: "Craft" },
    Barbarian: { pillar: "Body", stat: "Might" },
    "Holy Knight": { pillar: "Connect", stat: "Bond" }
  };
  const SLOTS = ["head", "chest", "hands", "weapon", "feet", "relic"];
  const LADDERS = {
    Necromancer: { skill: "sight", stat: "Sight", side: "Craft", rune: "assets/rune-sight-sm.webp", imgs: { head: "assets/necro-shroud.jpg", chest: ["assets/necro-l10.jpg", "assets/necro-l50.jpg", "assets/necro-l100.jpg"], hands: "assets/necro-hands.jpg", weapon: "assets/necro-lantern.jpg", feet: "assets/necro-feet.jpg", relic: "assets/necro-relic.jpg" }, titles: ["Ash Thread", "Grave Shroud", "Mourning Veil", "Cold Phylactery", "Rune Ossuary", "Last Candle", "Magenta Reliquary", "Sanctum Ossuary", "Bone Choir", "Bone Unbroken"] },
    Sorcerer: { skill: "sight", stat: "Sight", side: "Craft", rune: "assets/rune-sight-sm.webp", imgs: { head: "assets/sorc-crown.jpg", chest: ["assets/sorc-l10.jpg", "assets/sorc-l50.jpg", "assets/sorc-l100.jpg"], hands: "assets/sorc-hands.jpg", weapon: "assets/sorc-staff.jpg", feet: "assets/sorc-feet.jpg", relic: "assets/sorc-relic.jpg" }, titles: ["Spark Band", "Storm Crown", "Storm Robe", "Tempest Clasp", "Azure Mantle", "Orb Cage", "Sovereign Circuit", "Eye of the Gale", "Storm Emperor", "Eye Unbroken"] },
    Assassin: { skill: "will", stat: "Craft", side: "Might", rune: "assets/rune-will-sm.webp", imgs: { head: "assets/sin-hood.jpg", chest: ["assets/sin-l10.jpg", "assets/sin-l50.jpg", "assets/sin-l100.jpg"], hands: "assets/sin-hands.jpg", weapon: "assets/sin-daggers.jpg", feet: "assets/sin-feet.jpg", relic: "assets/sin-relic.jpg" }, titles: ["Soft Step", "Shadow Hood", "Silent Wrap", "Night Latch", "Ink Mantle", "Second Fang", "Black Oath", "Unseen Crown", "Unseen Plate", "Final Stitch"] },
    Barbarian: { skill: "roots", stat: "Might", side: "Ward", rune: "assets/rune-roots-sm.webp", imgs: { head: "assets/barb-helm.jpg", chest: ["assets/barb-l10.jpg", "assets/barb-l50.jpg", "assets/barb-l100.jpg"], hands: "assets/barb-hands.jpg", weapon: "assets/barb-axe.jpg", feet: "assets/barb-feet.jpg", relic: "assets/barb-relic.jpg" }, titles: ["Hide Wrap", "Horned Rage Helm", "Fur Harness", "Iron Pauldron", "Rage Mantle", "Split Axe", "War Collar", "Last Horn", "War Horn", "Last Hide"] },
    "Holy Knight": { skill: "hand", stat: "Bond", side: "Ward", rune: "assets/rune-hand-sm.webp", imgs: { head: "assets/knight-helm.jpg", chest: ["assets/knight-l10.jpg", "assets/knight-l50.jpg", "assets/knight-l100.jpg"], hands: "assets/knight-hands.jpg", weapon: "assets/knight-mace.jpg", feet: "assets/knight-feet.jpg", relic: "assets/knight-relic.jpg" }, titles: ["Oath Cloth", "Sun Helm", "Sun Breastplate", "Dawn Gauntlet", "Choir Mail", "Gilded Sun", "Sanctum Plate", "High Oath", "Sun Emperor", "Final Oath"] }
  };
  const SLOT_NAME = { head: "Helm", chest: "Plate", hands: "Gauntlets", weapon: "Weapon", feet: "Boots", relic: "Relic" };
  const SLOT_BUFF = { head: 1, chest: 1.4, hands: 0.7, weapon: 1.2, feet: 0.6, relic: 0.8 };
  function piece(className, set, slot, level, title) {
    const primary = Math.max(1, Math.round((1 + level / 8) * SLOT_BUFF[slot]));
    const secondary = Math.floor(level / 25);
    const stats = { [set.stat]: primary };
    if (slot === "feet") stats.Ward = Math.max(1, secondary);
    else if (secondary) stats[set.side] = secondary;
    const skills = level >= 70 ? [set.skill, "light"] : level >= 30 ? [set.skill] : [];
    const era = level >= 80 ? 2 : level >= 40 ? 1 : 0;
    const img = slot === "chest" ? set.imgs.chest[era] : set.imgs[slot];
    const slug = className.toLowerCase().replace(" ", "-");
    return {
      id: slug + "-" + slot + "-" + level,
      name: title + " " + SLOT_NAME[slot],
      class: className,
      slot,
      kind: "armor",
      img,
      rarity: level >= 80 ? "Epic" : level >= 40 ? "Rare" : "Common",
      level,
      skill: skills[0] || null,
      skills,
      mark: slot + " · level " + level,
      buff: Object.entries(stats).map(([k, v]) => k + " " + v).join(" · "),
      stats
    };
  }
  const GEAR = Object.entries(LADDERS).flatMap(([className, set]) => {
    const rows = [];
    for (let band = 0; band < 10; band += 1) {
      const level = (band + 1) * 10;
      for (const slot of SLOTS) rows.push(piece(className, set, slot, level, set.titles[band]));
    }
    rows.push(piece(className, set, "chest", 5, set.titles[0]));
    return rows;
  });
  const legacy = {
    "barbarian-5-0": "barbarian-chest-5",
    "necromancer-10-1": "necromancer-weapon-10",
    "assassin-10-1": "assassin-weapon-10",
    "barbarian-10-1": "barbarian-weapon-10",
    "holy-knight-10-1": "holy-knight-weapon-10",
    "sorcerer-10-1": "sorcerer-weapon-10"
  };
  for (const [oldId, nextId] of Object.entries(legacy)) {
    const gear = GEAR.find((item) => item.id === nextId);
    if (gear) gear.id = oldId;
  }
  const RUNES = [
    { id: "rune-light", name: "First Light", class: "Any", slot: "rune", kind: "rune", img: "assets/rune-light-sm.webp", rarity: "Common", level: 1, skill: null, skills: [], mark: "Shared rune", buff: "Ward 1", stats: { Ward: 1 } },
    { id: "rune-sight", name: "Clear Sight", class: "Any", slot: "rune", kind: "rune", img: "assets/rune-sight-sm.webp", rarity: "Rare", level: 10, skill: "sight", skills: ["sight"], mark: "Mind rune", buff: "Sight 2", stats: { Sight: 2 } },
    { id: "rune-roots", name: "Deep Roots", class: "Any", slot: "rune", kind: "rune", img: "assets/rune-roots-sm.webp", rarity: "Rare", level: 10, skill: "roots", skills: ["roots"], mark: "Body rune", buff: "Might 2", stats: { Might: 2 } },
    { id: "rune-will", name: "Iron Will", class: "Any", slot: "rune", kind: "rune", img: "assets/rune-will-sm.webp", rarity: "Rare", level: 10, skill: "will", skills: ["will"], mark: "Skills rune", buff: "Craft 2", stats: { Craft: 2 } },
    { id: "rune-star", name: "North Star", class: "Any", slot: "rune", kind: "rune", img: "assets/rune-star-sm.webp", rarity: "Rare", level: 20, skill: "star", skills: ["star"], mark: "Way rune", buff: "Sight 1 · Craft 1", stats: { Sight: 1, Craft: 1 } },
    { id: "rune-hand", name: "Open Hand", class: "Any", slot: "rune", kind: "rune", img: "assets/rune-hand-sm.webp", rarity: "Rare", level: 10, skill: "hand", skills: ["hand"], mark: "Connect rune", buff: "Bond 2", stats: { Bond: 2 } },
    { id: "rune-grave", name: "Grave Rune", class: "Necromancer", slot: "rune", kind: "rune", img: "assets/necro-relic.jpg", rarity: "Epic", level: 50, skill: "sight", skills: ["sight"], mark: "Class rune", buff: "Sight 4", stats: { Sight: 4 } },
    { id: "rune-storm", name: "Storm Rune", class: "Sorcerer", slot: "rune", kind: "rune", img: "assets/sorc-relic.jpg", rarity: "Epic", level: 50, skill: "sight", skills: ["sight"], mark: "Class rune", buff: "Sight 3 · Craft 2", stats: { Sight: 3, Craft: 2 } },
    { id: "rune-fang", name: "Fang Rune", class: "Assassin", slot: "rune", kind: "rune", img: "assets/sin-relic.jpg", rarity: "Epic", level: 50, skill: "will", skills: ["will"], mark: "Class rune", buff: "Craft 4", stats: { Craft: 4 } },
    { id: "rune-horn", name: "Horn Rune", class: "Barbarian", slot: "rune", kind: "rune", img: "assets/barb-relic.jpg", rarity: "Epic", level: 50, skill: "roots", skills: ["roots"], mark: "Class rune", buff: "Might 4", stats: { Might: 4 } },
    { id: "rune-oath", name: "Oath Rune", class: "Holy Knight", slot: "rune", kind: "rune", img: "assets/knight-relic.jpg", rarity: "Epic", level: 50, skill: "hand", skills: ["hand"], mark: "Class rune", buff: "Bond 4", stats: { Bond: 4 } }
  ];
  GEAR.push(...RUNES);

  function xpToNext(level) {
    return Math.floor(100 * Math.pow(Math.max(1, level || 1), 1.15));
  }

  function clone(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function classFor(pillar) {
    return { Mind: "Necromancer", Body: "Barbarian", Skills: "Assassin", Connect: "Holy Knight" }[pillar] || "Barbarian";
  }

  function totals(user) {
    const stats = { Might: 0, Sight: 0, Craft: 0, Bond: 0, Ward: 0 };
    const counts = Object.fromEntries(Object.keys(CLASSES).map((name) => [name, 0]));
    function add(id, countClass) {
      const gear = GEAR.find((item) => item.id === id);
      if (!gear) return;
      if (countClass && gear.class && counts[gear.class] !== undefined) counts[gear.class] += 1;
      for (const [stat, value] of Object.entries(gear.stats)) stats[stat] += value;
    }
    for (const id of Object.values(user.equipped || {})) add(id, true);
    for (const id of user.runes || []) add(id, false);
    for (const piece of user.trinkets || []) {
      if ((user.equipped || {})[piece.slot] !== (piece.id || piece.baseItemID)) continue;
      for (const [stat, value] of Object.entries(piece.stats || {})) stats[stat] += value;
    }
    const ranked = Object.entries(counts).sort((a, b) => b[1] - a[1]);
    // Build: the class most of the worn gear belongs to; with no gear lead, the player's own class (was "Pathfinder",
    // which read wrong for a fresh Sorcerer). Attune ("class tint" +15%) follows the build's class pillar, so a stray
    // trinket stat (e.g. Might 1 on a Sorcerer) no longer re-labels the class; stat lead only when there is no class.
    const build = ranked[0][1] > 0 && (!ranked[1] || ranked[0][1] !== ranked[1][1]) ? ranked[0][0] : (CLASSES[user.className] ? user.className : "Pathfinder");
    const statRank = Object.entries(stats).filter(([name]) => name !== "Ward").sort((a, b) => b[1] - a[1]);
    const lead = statRank[0];
    const pillar = { Might: "Body", Sight: "Mind", Craft: "Skills", Bond: "Connect" }[lead[0]];
    const attune = CLASSES[build] ? CLASSES[build].pillar : lead[1] > 0 && lead[1] !== statRank[1][1] ? pillar : null;
    return { stats, counts, build, attune };
  }

  // Listeners run after a quest is recorded: fn(quest, nextUser, info). They may add quests to nextUser.quests.
  const hooks = [];
  function onComplete(fn) { if (typeof fn === "function") hooks.push(fn); }

  function completeQuest(user, quest, opts) {
    if (!user || !quest) return { success: false, error: "Invalid user or quest." };
    if (quest.status && quest.status !== "active") return { success: false, error: "Quest is not active." };
    const next = clone(user);
    const tx = { user: next };
    try {
      const baseXp = quest.xp || quest.rewards?.xp || 0;
      const sheet = totals(next);
      const attune = Boolean(opts && opts.attune && sheet.attune && sheet.attune === quest.pillar);
      const bonus = attune ? Math.round(baseXp * 0.15) : 0;
      next.xp += baseXp + bonus;
      next.coins = (next.coins || 0) + (quest.coins || quest.rewards?.gold || 0);
      const chest = generateLoot(next, quest);
      next.inventory = next.inventory || [];
      next.inventory.unshift(chest);
      next.owned = next.owned || [];
      if (chest.baseItemID && !next.owned.includes(chest.baseItemID)) next.owned.push(chest.baseItemID);
      next.history = next.history || [];
      next.history.unshift({ title: quest.title, pillar: quest.pillar, xp: baseXp + bonus, seal: (opts && opts.seal) || "record" });
      if (Array.isArray(next.quests)) {
        const found = next.quests.find((item) => item.id === quest.id);
        if (found) found.status = "done";
      }
      if (next.chosen === quest.id) next.chosen = null;
      let levelsGained = 0;
      // SHADOW-SPEC: level-ups stop at an uncleared Shadow Self gate; XP past it goes to the bank (battle.js).
      const SG = typeof LCBattle !== "undefined" && LCBattle && typeof LCBattle.activeGate === "function" ? LCBattle : null;
      const atGate = () => { try { return !!SG && SG.activeGate(next) === next.level; } catch (e) { return false; } };
      while (next.xp >= xpToNext(next.level) && !atGate()) {
        levelsGained += 1;
        triggerLevelUp(next);
      }
      let shadowBanked = 0, shadowGate = null;
      if (SG && typeof SG.shadowGateApply === "function") { try { shadowGate = SG.activeGate(next); shadowBanked = SG.shadowGateApply(next) || 0; } catch (e) {} }
      for (const fn of hooks) { try { fn(quest, next, { xp: baseXp + bonus, seal: (opts && opts.seal) || "record" }); } catch (hookError) { if (typeof console !== "undefined") console.warn("quest hook", hookError); } }
      return {
        success: true,
        updatedUser: next,
        rewardsGained: { xp: baseXp, bonus, gold: quest.coins || 0, item: chest.name },
        levelsGained,
        shadowBanked,
        shadowGate: shadowBanked ? shadowGate : null,
        chest,
        attune
      };
    } catch (error) {
      return { success: false, error: error.message || "Quest completion failed.", rollback: tx };
    }
  }

  // GEAR-RANDOM-SPEC §5.1: every gear/jewel drop gets a per-copy roll (ilvl -10..+10, 6 tiers, stat lines) from
  // battle.js LCBattle.rollGear when it is loaded; quest items / quests are unchanged. (Lily)
  function generateLoot(user, quest) {
    const drop = generateLootBase(user, quest);
    try {
      const B = typeof window !== "undefined" && window.LCBattle;
      if (B && typeof B.rollGear === "function" && drop && (drop.type === "GEAR" || drop.type === "JEWEL")) {
        const g = B.rollGear((user && user.level) || 1, null, quest && quest.boss ? { minRarity: "Epic" } : undefined);
        Object.assign(drop, { ilvl: g.ilvl, itemLevel: g.ilvl, rarity: g.rarity, rolls: g.rolls, lines: g.lines, buff: g.lines.join(" · "), randomized: 1 });
      }
    } catch (e) {}
    return drop;
  }
  function generateLootBase(user, quest) {
    const mates = Object.entries(CLASSES).filter(([, info]) => info.pillar === quest.pillar).map(([name]) => name);
    const wanted = mates[Math.floor(Math.random() * mates.length)] || classFor(quest.pillar);
    const difficulty = quest.type === "Main" ? 1.3 : quest.type === "Weekly" ? 1.15 : 1;
    const roll = Math.random();
    const kind = roll < 0.16 ? "rune" : roll < 0.34 ? "weapon" : roll < 0.52 ? "armor" : roll < 0.68 ? "necklace" : roll < 0.82 ? "ring" : roll < 0.92 ? "quest-item" : "quest";
    const epic = 0.05 * difficulty;
    const rare = 0.2 * difficulty;
    const rarityRoll = Math.random();
    const rarity = rarityRoll < epic ? "Epic" : rarityRoll < epic + rare ? "Rare" : "Common";
    const power = rarity === "Epic" ? 4 : rarity === "Rare" ? 2 : 1;
    const buffStat = ["Might", "Sight", "Craft", "Bond", "Ward"][Math.floor(Math.random() * 5)];
    const stamp = "item-" + Date.now() + "-" + Math.floor(Math.random() * 999);
    if (kind === "necklace" || kind === "ring") {
      const names = kind === "necklace"
        ? ["Ash Torc", "Storm Torc", "Bone Torc", "Sun Torc", "Night Torc"]
        : ["Iron Band", "Rune Band", "Oath Ring", "Gale Ring", "Grave Ring"];
      const name = names[Math.floor(Math.random() * names.length)];
      const ringArt = ["assets/ring-rune.jpg", "assets/ring-sun.jpg", "assets/torc-storm.jpg"]; // torc-storm.jpg is painted as a gemmed ring
      const torcArt = ["assets/torc-bone.jpg"];
      return {
        uniqueItemID: stamp,
        id: stamp,
        baseItemID: stamp,
        name,
        class: wanted,
        slot: kind,
        kind,
        stats: { [buffStat]: power },
        buff: buffStat + " " + power,
        type: "JEWEL",
        rarity,
        level: Math.max(1, user.level || 1),
        img: kind === "necklace" ? torcArt[Math.floor(Math.random() * torcArt.length)] : ringArt[Math.floor(Math.random() * ringArt.length)],
        text: "A random buff, not a change in worth.",
        quantity: 1
      };
    }
    if (kind === "quest-item") {
      const items = [
        { name: "Tallow wick", text: "A short light for the next page." },
        { name: "Way token", text: "Proof the crossing was chosen.", img: "assets/way-token.webp" },
        { name: "Sealed note", text: "A thanks that does not need a reply." },
        { name: "Iron nail", text: "A small proof the work was finished." }
      ];
      const item = items[Math.floor(Math.random() * items.length)];
      return { uniqueItemID: stamp, baseItemID: stamp, name: item.name, class: "Any", slot: "quest-item", kind, stats: {}, buff: "Quest item", type: "ITEM", rarity: "Common", img: item.img || "assets/scroll.jpg", text: item.text, quantity: 1 };
    }
    if (kind === "quest") {
      const title = ["Name the next skill", "Sit with the weather", "Send one specific thanks"][Math.floor(Math.random() * 3)];
      return {
        uniqueItemID: stamp,
        baseItemID: stamp,
        name: "Folded quest",
        class: wanted,
        slot: "quest",
        kind,
        stats: {},
        buff: "A new start",
        type: "QUEST",
        rarity: "Common",
        img: "assets/parchment.jpg",
        text: "The cache held another action. Leaving it unpinned is allowed.",
        quest: { id: "q" + Date.now(), pillar: quest.pillar || "Mind", type: "Personal", title, text: "Found in a cache. Small enough to begin later.", xp: 35, coins: 10, status: "active" },
        quantity: 1
      };
    }
    const slot = kind === "weapon" ? "weapon" : kind === "rune" ? "rune" : ["head", "chest", "hands", "feet"][Math.floor(Math.random() * 4)];
    const level = Math.max(1, user.level || 1);
    const worn = GEAR.find((item) => item.id === (user.equipped || {}).chest);
    const wantedClass = user.className || (worn && worn.class) || wanted;
    const eligible = GEAR.filter((item) => item.level <= level && item.slot === slot && (kind === "rune" ? item.kind === "rune" && (item.class === "Any" || item.class === wantedClass) : item.kind !== "rune" && item.class === wantedClass));
    const band = eligible.reduce((top, item) => Math.max(top, item.level || 1), 0);
    const pool = eligible.filter((item) => item.level === band);
    const item = pool[Math.floor(Math.random() * pool.length)];
    if (!item) {
      return { uniqueItemID: stamp, baseItemID: stamp, name: "Sealed note", class: wantedClass, slot: "quest-item", kind: "quest-item", stats: {}, buff: "Quest item", type: "ITEM", rarity: "Common", level, img: "assets/scroll.jpg", text: "No plate of this level was in the cache.", quantity: 1 };
    }
    return {
      uniqueItemID: stamp,
      baseItemID: item.id,
      name: item.name,
      class: item.class,
      slot: item.slot,
      kind: item.kind || kind,
      stats: item.stats,
      buff: item.buff,
      type: "GEAR",
      rarity: item.rarity || rarity,
      level: item.level,
      img: item.img,
      text: item.mark,
      quantity: 1
    };
  }

  function triggerLevelUp(user) {
    const cost = xpToNext(user.level);
    user.level += 1;
    user.xp -= cost;
    user.talents = (user.talents || 0) + 1;
  }

  function spendTalent(user, talent) {
    if (!talent) return { success: false, error: "Invalid talent." };
    if ((user.skills || []).includes(talent.id)) return { success: false, error: "Talent already unlocked." };
    if ((user.talents || 0) < talent.cost) return { success: false, error: "Not enough talent points." };
    for (const prereq of talent.prerequisites || []) {
      if (!user.skills.includes(prereq)) return { success: false, error: "Prerequisites not met." };
    }
    const next = clone(user);
    next.talents -= talent.cost;
    next.skills = [...(next.skills || []), talent.id];
    return { success: true, updatedUser: next, message: talent.name + " unlocked." };
  }

  // Diablo-style wear rule (Ko, 2026-10-22: "make sure it's easier to wear"): only the item level gates a piece.
  // The old extra gate (skill unlocks on every level-30+ piece) blocked most armour a player had already won,
  // even at the right level. A piece's skills are now what it grants, not what it needs.
  function canWear(user, gear) {
    if (!gear) return "Item cannot be equipped.";
    if ((user.level || 0) < (gear.level || 0)) return "Level " + gear.level + " required. The piece stays in your backpack.";
    if (user.owned && !user.owned.includes(gear.id)) return "That piece is not in the armory yet.";
    return "";
  }
  // Take a piece off: it goes back to the backpack (nothing is lost). Runes: lift from the socket.
  function unequip(user, slot) {
    const next = clone(user);
    if (String(slot).startsWith("rune:")) { const id = String(slot).slice(5); next.runes = (next.runes || []).filter((r) => r !== id); }
    else if (next.equipped) delete next.equipped[slot];
    if (next.gearEquip) delete next.gearEquip[slot];
    return { success: true, updatedUser: next };
  }

  function socketRune(user, gear) {
    const next = clone(user);
    next.runes = next.runes || [];
    if (next.runes.includes(gear.id)) {
      next.runes = next.runes.filter((id) => id !== gear.id);
      return { success: true, updatedUser: next };
    }
    const blocked = canWear(user, gear);
    if (blocked) return { success: false, error: blocked };
    if (next.runes.length >= 3) return { success: false, error: "Three runes are set. Lift one first. Nothing is lost." };
    next.runes.push(gear.id);
    return { success: true, updatedUser: next };
  }

  function equip(user, gear) {
    if (!gear) return { success: false, error: "Item cannot be equipped." };
    if (gear.kind === "rune") return socketRune(user, gear);
    const blocked = canWear(user, gear);
    if (blocked) return { success: false, error: blocked };
    const next = clone(user);
    next.equipped = { ...(next.equipped || {}), [gear.slot]: gear.id };
    return { success: true, updatedUser: next };
  }

  function openChest(user, chestId) {
    const next = clone(user);
    const chest = (next.inventory || []).find((item) => item.uniqueItemID === chestId);
    if (!chest) return { success: false, error: "Chest not found." };
    chest.opened = true;
    return { success: true, updatedUser: next, itemGained: chest };
  }

  function offerStarts(user, pool) {
    const next = clone(user);
    next.quests = next.quests || [];
    const activeTitles = new Set(next.quests.filter((q) => q.status === "active").map((q) => q.title));
    const added = [];
    for (const quest of pool) {
      if (added.length >= 2) break;
      if (activeTitles.has(quest.title)) continue;
      added.push({ ...quest, id: "q" + Date.now() + added.length, status: "active" });
    }
    next.quests = added.concat(next.quests);
    return { success: true, updatedUser: next, added };
  }

  function choose(user, questId) {
    const next = clone(user);
    if (!next.quests.some((q) => q.id === questId && q.status === "active")) {
      return { success: false, error: "That quest is not on the board." };
    }
    next.chosen = questId;
    return { success: true, updatedUser: next };
  }

  function setAside(user, questId) {
    const next = clone(user);
    const quest = next.quests.find((q) => q.id === questId);
    if (!quest) return { success: false, error: "Quest not found." };
    quest.status = "aside";
    if (next.chosen === questId) next.chosen = null;
    return { success: true, updatedUser: next };
  }

  function claimGear(user, gearId, opts) {
    const gear = GEAR.find((item) => item.id === gearId);
    if (!gear) return { success: false, error: "That cache has no gear." };
    const next = clone(user);
    next.owned = next.owned || [];
    if (!next.owned.includes(gear.id)) next.owned.push(gear.id);
    if (!(opts && opts.noEquip) && next.level >= gear.level) {
      if (gear.kind === "rune") {
        next.runes = next.runes || [];
        if (!next.runes.includes(gear.id) && next.runes.length < 3) next.runes.push(gear.id);
      } else next.equipped = { ...(next.equipped || {}), [gear.slot]: gear.id };
    }
    return { success: true, updatedUser: next, gear };
  }

  // Catalog titles can change (e.g. a rename); saves key gear by id, not by name.
  // Refresh stored display names from the catalog so an old title never hides or drops a piece.
  function refreshCatalogNames(user) {
    if (!user) return user;
    const rename = (item) => {
      if (!item) return;
      const id = item.baseItemID || item.id;
      const gear = id && GEAR.find((g) => g.id === id);
      if (gear && gear.name) item.name = gear.name;
    };
    Object.values(user.gearItems || {}).forEach(rename);
    (user.inventory || []).forEach(rename);
    return user;
  }

  return { xpToNext, completeQuest, onComplete, spendTalent, equip, unequip, canWear, openChest, generateLoot, offerStarts, choose, setAside, claimGear, refreshCatalogNames, totals, GEAR, CLASSES, RUNES };
})();
if (typeof module !== "undefined" && module.exports) module.exports = LifeCraftEngine;
