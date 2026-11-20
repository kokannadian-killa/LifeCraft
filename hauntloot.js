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
  // Titles / lore / ArtBot portrait dirs. Portrait files: assets/sprites/<dir>/portrait.webp (ArtBot v48, 11 haunts).
  var HAUNT_ART = { face: "haunts/window_face", sprint: "haunts/shadow_runner", ravens: "ravens/raven_v65", hands: "haunts/ground_hands", eyes: "haunts/red_eyes",
    rider: "haunts/headless_rider", elevator: "haunts/elevator_scream", whisper: "haunts/whisper_vignette", lantern: "haunts/cursed_lantern",
    mimic: "chests/mimic", pumpjack: "haunts/pumpjack_lurch", wisp: "haunts/wisp_trail", wagon: "haunts/ghost_wagon" };
  var HAUNT_TYPES = {
    face: { icon: "👁", title: "Window Face", lore: "A pale face presses the glass from the wrong side of the room. It takes nothing. It only watches.", toast: "The face at the pane fades.", none: "The face at the pane fades.", sfx: "raven", art: "haunts/window_face" },
    sprint: { icon: "🏃", title: "Shadow Runner", lore: "Something runs the street ahead of you and never leaves footprints. When you look again, the road is empty.", toast: "The runner is gone.", none: "The runner is gone.", sfx: "raven", art: "haunts/shadow_runner" },
    hands: { icon: "✋", title: "Ground Hands", lore: "Pale hands break the dirt for a breath, then sink. The ground remembers the shape.", toast: "The hands withdraw.", none: "The hands withdraw.", sfx: "raven", art: "haunts/ground_hands" },
    eyes: { icon: "👀", title: "Red Eyes", lore: "A pair of red eyes open in the dark between buildings. They do not blink until you look away.", toast: "The eyes close.", none: "The eyes close.", sfx: "raven", art: "haunts/red_eyes" },
    rider: { icon: "🐎", title: "Headless Rider", lore: "Hooves on gravel, a coat with no head above it. The rider's toll is whatever falls when it passes.", toast: "The ghost rider thunders past and drops a trophy.", none: "Hoofbeats fade. The rider leaves nothing behind.", sfx: "loot", art: "haunts/headless_rider" },
    elevator: { icon: "🛗", title: "Elevator Scream", lore: "The rural elevator groans as if something heavy rode the belt the wrong way. Dust falls like snow.", toast: "The scream ends.", none: "The scream ends.", sfx: "raven", art: "haunts/elevator_scream" },
    whisper: { icon: "🗣", title: "Whisper Vignette", lore: "A soft voice names a street you know. When you turn, only wind remains.", toast: "The whisper fades.", none: "The whisper fades.", sfx: "raven", art: "haunts/whisper_vignette" },
    lantern: { icon: "🏮", title: "Cursed Lantern", lore: "A lantern burns with a light that does not warm. Extinguish it and something often glints in the ash.", toast: "The cursed lantern gutters out. Something glints in the ash.", none: "The lantern dies. Only cold smoke remains.", sfx: "loot", art: "haunts/cursed_lantern" },
    pumpjack: { icon: "⛽", title: "Pumpjack Lurch", lore: "The pumpjack nods once out of time. Oil-black metal ticks like a clock that forgot the hour.", toast: "The lurch settles.", none: "The lurch settles.", sfx: "raven", art: "haunts/pumpjack_lurch" },
    wisp: { icon: "✨", title: "Wisp Trail", lore: "Cold blue lights lead one street further than you meant to go. Sometimes they stop over a cache.", toast: "The wisps lead you to a hidden cache.", none: "The wisps scatter into the dusk.", sfx: "cache-reveal", art: "haunts/wisp_trail" },
    mimic: { icon: "🧰", title: "Mimic", lore: "A chest that breathes. Snap it shut and it may spit out its hoard before it slinks away.", toast: "The mimic snaps shut and spits out its hoard.", none: "The mimic slinks away, empty-jawed.", sfx: "cache-reveal", art: "chests/mimic" },
    ravens: { icon: "🐦‍⬛", title: "Raven Flock", lore: "Black birds lift as one. One feather, or a trinket, may fall where they were.", toast: "The flock lifts.", none: "The flock lifts.", sfx: "raven", art: "ravens/raven_v65" },
    mimic_chest: { icon: "🧰", title: "Mimic", lore: "A chest that breathes. Snap it shut and it may spit out its hoard before it slinks away.", toast: "The mimic snaps shut and spits out its hoard.", none: "The mimic slinks away, empty-jawed.", sfx: "cache-reveal", art: "chests/mimic" },
    cursed_lantern: { icon: "🏮", title: "Cursed Lantern", lore: "A lantern burns with a light that does not warm. Extinguish it and something often glints in the ash.", toast: "The cursed lantern gutters out. Something glints in the ash.", none: "The lantern dies. Only cold smoke remains.", sfx: "loot", art: "haunts/cursed_lantern" },
    wisp_trail: { icon: "✨", title: "Wisp Trail", lore: "Cold blue lights lead one street further than you meant to go. Sometimes they stop over a cache.", toast: "The wisps lead you to a hidden cache.", none: "The wisps scatter into the dusk.", sfx: "cache-reveal", art: "haunts/wisp_trail" },
    ghost_rider: { icon: "🐎", title: "Headless Rider", lore: "Hooves on gravel, a coat with no head above it. The rider's toll is whatever falls when it passes.", toast: "The ghost rider thunders past and drops a trophy.", none: "Hoofbeats fade. The rider leaves nothing behind.", sfx: "loot", art: "haunts/headless_rider" },
    _default: { icon: "👻", title: "Haunt", lore: "A brief wrongness on the map. It takes nothing unless it leaves a drop behind.", toast: "The haunt fades and leaves something behind.", none: "The haunt fades.", sfx: "loot", art: null }
  };
  var SCARE_LABELS = ["Off", "Low", "Medium", "High"], SCARE_KEY = "lifecraft.scares", SCARE_DEFAULT = 2;
  var seen = {}; // id -> haunt detail from 'lifecraft:haunt'
  var H = { types: HAUNT_TYPES, seen: seen, log: [] };

  function norm(t) { return String(t || "").toLowerCase().replace(/[\s-]+/g, "_"); }
  function typeInfo(t) {
    var k = norm(t);
    if (HAUNT_TYPES[k]) return HAUNT_TYPES[k];
    if (HAUNT_ART[k] && HAUNT_TYPES[k]) return HAUNT_TYPES[k];
    if (/mimic/.test(k)) return HAUNT_TYPES.mimic;
    if (/lantern/.test(k)) return HAUNT_TYPES.lantern;
    if (/wisp/.test(k)) return HAUNT_TYPES.wisp;
    if (/rider|ghost/.test(k)) return HAUNT_TYPES.rider;
    if (/face|window/.test(k)) return HAUNT_TYPES.face;
    if (/sprint|shadow|runner/.test(k)) return HAUNT_TYPES.sprint;
    if (/hand/.test(k)) return HAUNT_TYPES.hands;
    if (/eye/.test(k)) return HAUNT_TYPES.eyes;
    if (/elevat/.test(k)) return HAUNT_TYPES.elevator;
    if (/whisper/.test(k)) return HAUNT_TYPES.whisper;
    if (/pump/.test(k)) return HAUNT_TYPES.pumpjack;
    if (/raven/.test(k)) return HAUNT_TYPES.ravens;
    return HAUNT_TYPES._default;
  }
  function portraitUrl(info, type) {
    var art = (info && info.art) || HAUNT_ART[norm(type)] || null;
    return art ? ("assets/sprites/" + art + "/portrait.webp") : null;
  }
  function esc(t) { return String(t == null ? "" : t).replace(/[&<>"']/g, function (c) { return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]; }); }
  // Small parchment card (bestiary-style): lazy portrait + name + lore. Shown on claim or tap.
  function openHauntCard(detail, why) {
    detail = detail || {};
    var type = detail.type || (seen[detail.id] && seen[detail.id].type) || "";
    var info = typeInfo(type), src = portraitUrl(info, type);
    var modal = document.getElementById("modal"); if (!modal) return;
    var drop = detail.drop || (H.last && H.last.id === detail.id && H.last.drop) || null;
    var note = why === "tap" && detail.how !== "chase" && !detail.claimed && !drop
      ? "Closer, and it may leave something."
      : (drop ? ("Left behind: " + (drop.name || "a find") + (drop.buff ? " · " + drop.buff : "") + ".") : (info.none || "It fades."));
    modal.hidden = false;
    modal.innerHTML = '<div class="cutscene lc-haunt-card" data-haunt="' + esc(detail.id || "") + '">' +
      '<div class="eyebrow">HAUNT</div><h2>' + esc(info.title || "Haunt") + '</h2>' +
      '<div class="lc-haunt-pic"><i class="lc-haunt-sil" aria-hidden="true">' + esc(info.icon || "👻") + '</i>' +
      (src ? '<img loading="lazy" src="' + esc(src) + '" alt="" onerror="this.remove()">' : '') + "</div>" +
      '<p class="note lc-haunt-lore">' + esc(info.lore || "") + "</p>" +
      '<p class="note reward-note">' + esc(note) + "</p>" +
      '<div class="actions"><button class="primary" data-act="close" type="button">Continue</button></div></div>';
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
    H.log.push(rec); rec._t = Date.now(); H.last = rec;
    try { window.dispatchEvent(new CustomEvent("lifecraft:hauntloot", { detail: rec })); } catch (er) {}
    try { openHauntCard(Object.assign({}, rec, { claimed: true, how: d.how }), "claim"); } catch (er) {}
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
  function onTap(e) {
    var d = (e && e.detail) || {};
    if (d.id == null) return;
    seen[d.id] = { id: d.id, type: d.type, lootable: !!d.lootable, pos: d.pos || null };
    // Claim path opens the card from onClaim; a tap that is still too far (or a non-loot haunt mark) opens it here.
    setTimeout(function () {
      if (H.last && H.last.id === String(d.id) && Date.now() - (H.last._t || 0) < 800) return; // claim already showed it
      openHauntCard(d, "tap");
    }, 50);
  }
  window.addEventListener("lifecraft:haunt", onHaunt);
  window.addEventListener("lifecraft:hauntclaimed", onClaim);
  window.addEventListener("lifecraft:haunttap", onTap);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();

  H.claim = onClaim; H.scareLevel = scareLevel; H.setScare = setScare; H.loot = hauntLoot; H.SCARE_LABELS = SCARE_LABELS; H.openCard = openHauntCard; H.typeInfo = typeInfo;
  window.LCHaunts = H;
})();
