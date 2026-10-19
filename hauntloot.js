/* LifeCraft haunt rewards, hauntloot.js (tasbot; was haunts.js, renamed on merge since Map Bot owns haunts.js). Listens for Map Bot's window events:
 *   'lifecraft:haunt'        {id, type, lootable, pos}
 *   'lifecraft:hauntclaimed' {id, type, lootable?}
 * A lootable haunt grants one loot drop at or below the player's level (Project Bible has no haunt rule;
 * MASTER-CHECKLIST §6 "loot stays at or under the character level" + Lily's instruction). Claimed ids are saved
 * in state.hauntsClaimed so a haunt can't be claimed twice. Adds a Scares setting (Off/Low/Medium/High) to the
 * Satchel, persisted in localStorage "lifecraft.scares", applied via LifeCraftMap.setScareLevel(0-3).
 * Uses existing globals (state, save, keepDrop, toast, LifeCraftEngine, LCBattle, LifeCraftSound), all guarded. */
(function () {
  "use strict";
  var HAUNT_TYPES = {
    mimic_chest: { icon: "🧰", toast: "The mimic snaps shut and spits out its hoard.", none: "The mimic slinks away, empty-jawed.", sfx: "cache-reveal" },
    cursed_lantern: { icon: "🏮", toast: "The cursed lantern gutters out. Something glints in the ash.", none: "The lantern dies. Only cold smoke remains.", sfx: "loot" },
    wisp_trail: { icon: "✨", toast: "The wisps lead you to a hidden cache.", none: "The wisps scatter into the dusk.", sfx: "cache-reveal" },
    ghost_rider: { icon: "🐎", toast: "The ghost rider thunders past and drops a trophy.", none: "Hoofbeats fade. The rider leaves nothing behind.", sfx: "loot" },
    _default: { icon: "👻", toast: "The haunt fades and leaves something behind.", none: "The haunt fades.", sfx: "loot" }
  };
  var SCARE_LABELS = ["Off", "Low", "Medium", "High"], SCARE_KEY = "lifecraft.scares", SCARE_DEFAULT = 2;
  var seen = {}; // id -> haunt detail from 'lifecraft:haunt'
  var H = { types: HAUNT_TYPES, seen: seen, log: [] };

  function norm(t) { return String(t || "").toLowerCase().replace(/[\s-]+/g, "_"); }
  function typeInfo(t) {
    var k = norm(t);
    if (HAUNT_TYPES[k]) return HAUNT_TYPES[k];
    if (/mimic/.test(k)) return HAUNT_TYPES.mimic_chest;
    if (/lantern/.test(k)) return HAUNT_TYPES.cursed_lantern;
    if (/wisp/.test(k)) return HAUNT_TYPES.wisp_trail;
    if (/rider|ghost/.test(k)) return HAUNT_TYPES.ghost_rider;
    return HAUNT_TYPES._default;
  }
  function S() { return typeof state !== "undefined" && state ? state : null; }
  function claimed() { var s = S(); if (!s) return {}; s.hauntsClaimed = s.hauntsClaimed || {}; return s.hauntsClaimed; }
  function sound(ev) {
    try {
      var s = S(); if (s && s.sound === false) return; // sound option off
      if (typeof window.LifeCraftSound !== "undefined" && window.LifeCraftSound && typeof window.LifeCraftSound.play === "function") window.LifeCraftSound.play(ev);
    } catch (e) {}
  }
  function say(msg) { try { if (typeof toast === "function") toast(msg); } catch (e) {} }

  // Loot at or below the player's level. Engine generateLoot already caps catalog gear at the player's level;
  // battle.js rollGear (if present) adds random rolls, re-rolled until ilvl <= player level.
  function hauntLoot(type) {
    var s = S(), E = typeof LifeCraftEngine !== "undefined" ? LifeCraftEngine : null;
    if (!s || !E || typeof E.generateLoot !== "function") return null;
    var L = Math.max(1, s.level || 1), drop = null;
    for (var i = 0; i < 6 && !drop; i++) {
      var d = E.generateLoot(s, { pillar: "Body", type: "Personal" });
      if (d && (d.kind === "quest" || d.kind === "quest-item") && i < 5) continue; // prefer real loot from a haunt
      drop = d;
    }
    if (!drop) return null;
    if (drop.level && drop.level > L) drop.level = L;
    var B = typeof LCBattle !== "undefined" ? LCBattle : null;
    if (B && typeof B.rollGear === "function" && (drop.type === "GEAR" || drop.type === "JEWEL")) {
      var g = null;
      for (var j = 0; j < 20; j++) { g = B.rollGear(L); if (g.ilvl <= L) break; }
      if (g) {
        g.ilvl = Math.min(g.ilvl, L);
        drop.ilvl = drop.itemLevel = g.ilvl; drop.rarity = g.rarity; drop.rolls = g.rolls; drop.lines = g.lines; drop.buff = g.lines.join(" · "); drop.randomized = 1;
        if (drop.type === "GEAR") { s.gearRolls = s.gearRolls || {}; s.gearRolls[drop.baseItemID] = { ilvl: g.ilvl, rarity: g.rarity, rolls: g.rolls }; }
      }
    } else { drop.ilvl = Math.min(drop.level || L, L); }
    drop.source = "haunt:" + norm(type);
    return drop;
  }

  function onHaunt(e) {
    var d = (e && e.detail) || {};
    if (d.id == null) return;
    seen[d.id] = { id: d.id, type: d.type, lootable: !!d.lootable, pos: d.pos || null };
  }
  function onClaim(e) {
    var d = (e && e.detail) || {};
    if (d.id == null) return null;
    var id = String(d.id), c = claimed(), s = S();
    if (!s) return null;
    if (c[id]) { H.log.push({ id: id, dup: true }); return null; } // already claimed (survives reload)
    var prior = seen[d.id] || seen[id] || {};
    var type = d.type || prior.type, info = typeInfo(type);
    var lootable = d.lootable != null ? !!d.lootable : !!prior.lootable;
    c[id] = { t: Date.now(), type: norm(type), loot: lootable };
    var drop = lootable ? hauntLoot(type) : null;
    if (drop) { try { if (typeof keepDrop === "function") keepDrop(drop); } catch (er) {} }
    try { if (typeof save === "function") save(); } catch (er) {}
    say(info.icon + " " + (drop ? info.toast + " " + drop.name + (drop.buff ? " (" + drop.buff + ")" : "") : info.none));
    sound(drop ? info.sfx : "raven");
    var rec = { id: id, type: norm(type), lootable: lootable, drop: drop };
    H.log.push(rec); H.last = rec;
    try { window.dispatchEvent(new CustomEvent("lifecraft:hauntloot", { detail: rec })); } catch (er) {}
    return rec;
  }

  // ---- Scares setting ----
  function scareLevel() { try { var v = localStorage.getItem(SCARE_KEY); var n = v == null ? SCARE_DEFAULT : parseInt(v, 10); return n >= 0 && n <= 3 ? n : SCARE_DEFAULT; } catch (e) { return SCARE_DEFAULT; } }
  function applyScare(n) {
    try { if (typeof window.LifeCraftMap !== "undefined" && window.LifeCraftMap && typeof window.LifeCraftMap.setScareLevel === "function") window.LifeCraftMap.setScareLevel(n); } catch (e) {}
  }
  function setScare(n) { n = Math.max(0, Math.min(3, n | 0)); try { localStorage.setItem(SCARE_KEY, String(n)); } catch (e) {} applyScare(n); return n; }
  function injectSatchel() {
    var box = document.querySelector("#modal .cutscene.satchel");
    if (!box || box.querySelector("[data-scares]")) return;
    var cur = scareLevel(), html = '<label class="toggle lc-scares" style="display:flex;gap:8px;align-items:center;justify-content:center;margin:8px 0">👻 Scares <select data-scares aria-label="Scares">' +
      SCARE_LABELS.map(function (l, i) { return '<option value="' + i + '"' + (i === cur ? " selected" : "") + ">" + l + "</option>"; }).join("") + "</select></label>";
    var act = box.querySelector(".actions");
    if (act) act.insertAdjacentHTML("beforebegin", html); else box.insertAdjacentHTML("beforeend", html);
  }
  document.addEventListener("change", function (e) { var t = e.target; if (t && t.matches && t.matches("[data-scares]")) setScare(parseInt(t.value, 10)); }, true);

  function boot() {
    applyScare(scareLevel());
    var m = document.getElementById("modal");
    if (m && typeof MutationObserver === "function") new MutationObserver(injectSatchel).observe(m, { childList: true, subtree: false });
    // LifeCraftMap may load after us (mapwalk.js): apply again once it's there.
    var tries = 0, t = setInterval(function () { tries++; if (window.LifeCraftMap && typeof window.LifeCraftMap.setScareLevel === "function") { applyScare(scareLevel()); clearInterval(t); } else if (tries > 40) clearInterval(t); }, 250);
  }
  window.addEventListener("lifecraft:haunt", onHaunt);
  window.addEventListener("lifecraft:hauntclaimed", onClaim);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();

  H.claim = onClaim; H.scareLevel = scareLevel; H.setScare = setScare; H.loot = hauntLoot; H.SCARE_LABELS = SCARE_LABELS;
  window.LCHaunts = H;
})();
