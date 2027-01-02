const KEY = "lifecraft.v1.sanctum";
const PILLARS = ["Mind", "Body", "Skills", "Connect"];
const SUGGESTED = [
  { pillar: "Mind", title: "Ten quiet minutes", text: "Sit, walk, or breathe without a feed. Stop when the time is done.", effort: "Short", reward: "XP", xp: 40, coins: 8, type: "Daily" },
  { pillar: "Mind", title: "Name the next skill", text: "Write the one craft this season is allowed to serve.", effort: "Deep", reward: "XP", xp: 80, coins: 16, type: "Main" },
  { pillar: "Mind", title: "Read six pages", text: "Any book. Stop at six. The rest can wait.", effort: "Short", reward: "Gold", xp: 20, coins: 30, type: "Daily" },
  { pillar: "Body", title: "A walk at your pace", text: "Any safe route. Weather and rest both count as a plan.", effort: "Short", reward: "XP", xp: 45, coins: 10, type: "Daily" },
  { pillar: "Body", title: "Sit with the weather", text: "Step outside, or open a window, and stay a few unhurried minutes.", effort: "Small", reward: "Gold", xp: 18, coins: 26, type: "Personal" },
  { pillar: "Body", title: "Drink water on waking", text: "One glass before the first screen.", effort: "Small", reward: "XP", xp: 25, coins: 8, type: "Daily" },
  { pillar: "Skills", title: "Close one small loop", text: "Ship a note, a sketch, a meal, or a message someone can use.", effort: "Deep", reward: "XP", xp: 70, coins: 18, type: "Weekly" },
  { pillar: "Skills", title: "Ten minutes of practice", text: "The craft you named. A timer is enough.", effort: "Short", reward: "Gold", xp: 22, coins: 28, type: "Daily" },
  { pillar: "Connect", title: "One specific thanks", text: "Name the act. No reply is required for it to count.", effort: "Small", reward: "XP", xp: 30, coins: 10, type: "Personal" },
  { pillar: "Connect", title: "Ask one real question", text: "To someone you know. Their answer is not required.", effort: "Small", reward: "Gold", xp: 16, coins: 24, type: "Personal" }
];
const GEAR = LifeCraftEngine.GEAR;
const SLOTS = ["head", "chest", "hands", "weapon", "feet", "relic"];
const TREES = {
  Necromancer: [
    { id: "n1", pillar: "Mind", name: "Cold Reading", text: "A minute of stillness.", cost: 1 },
    { id: "n2", pillar: "Mind", name: "Grave Sense", text: "Name what you avoid.", cost: 1, prerequisites: ["n1"] },
    { id: "n3", pillar: "Skills", name: "Bone Ledger", text: "Write the debt down.", cost: 2, prerequisites: ["n2"], move: "Wail" },
    { id: "n4", pillar: "Mind", name: "Last Rite", text: "Close one loop first.", cost: 2, prerequisites: ["n3"] },
    { id: "n5", pillar: "Skills", name: "Marrow", text: "Keep the hardest promise.", cost: 3, prerequisites: ["n4"], move: "Dirge" },
    { id: "n6", pillar: "Body", name: "Bone Spear", text: "Drive one clean point through the noise.", cost: 2, prerequisites: ["n2"], move: "Bone Spear", mult: 2.2, every: 2 },
    { id: "n7", pillar: "Mind", name: "Grave Chill", text: "Let the cold do the waiting for you.", cost: 2, prerequisites: ["n3"], move: "Grave Chill", mult: 2.4, every: 3 },
    { id: "n8", pillar: "Skills", name: "Soul Rend", text: "Tear the last thread and keep walking.", cost: 3, prerequisites: ["n5"], move: "Soul Rend", mult: 3.1, every: 4 }
  ],
  Sorcerer: [
    { id: "s1", pillar: "Mind", name: "Spark", text: "Begin before you are ready.", cost: 1 },
    { id: "s2", pillar: "Mind", name: "Channel", text: "Hold one thread.", cost: 1, prerequisites: ["s1"] },
    { id: "s3", pillar: "Skills", name: "Storm", text: "Finish the hard part.", cost: 2, prerequisites: ["s2"], move: "Fork" },
    { id: "s4", pillar: "Mind", name: "Still Eye", text: "Return after a break.", cost: 2, prerequisites: ["s3"] },
    { id: "s5", pillar: "Skills", name: "Crown", text: "Teach the thread to someone.", cost: 3, prerequisites: ["s4"], move: "Nova" },
    { id: "s6", pillar: "Mind", name: "Ember Dart", text: "A small heat, thrown true.", cost: 2, prerequisites: ["s2"], move: "Ember Dart", mult: 2.2, every: 2 },
    { id: "s7", pillar: "Skills", name: "Frost Bind", text: "Hold the storm still for one breath.", cost: 2, prerequisites: ["s3"], move: "Frost Bind", mult: 2.4, every: 3 },
    { id: "s8", pillar: "Mind", name: "Arc Storm", text: "Let the sky finish the sentence.", cost: 3, prerequisites: ["s5"], move: "Arc Storm", mult: 3.1, every: 4 }
  ],
  Assassin: [
    { id: "a1", pillar: "Body", name: "Quiet Step", text: "Remove one distraction.", cost: 1 },
    { id: "a2", pillar: "Skills", name: "Clean Cut", text: "The smallest whole version.", cost: 1, prerequisites: ["a1"] },
    { id: "a3", pillar: "Skills", name: "Vanish", text: "Leave it findable.", cost: 2, prerequisites: ["a2"], move: "Feint" },
    { id: "a4", pillar: "Body", name: "No Trace", text: "Clear the desk.", cost: 2, prerequisites: ["a3"] },
    { id: "a5", pillar: "Skills", name: "Shadow", text: "Do it without announcing it.", cost: 3, prerequisites: ["a4"], move: "Guillotine" },
    { id: "a6", pillar: "Skills", name: "Twin Fang", text: "Two small cuts, one decision.", cost: 2, prerequisites: ["a2"], move: "Twin Fang", mult: 2.2, every: 2 },
    { id: "a7", pillar: "Body", name: "Smoke Step", text: "Leave the room before the echo.", cost: 2, prerequisites: ["a3"], move: "Smoke Step", mult: 2.4, every: 3 },
    { id: "a8", pillar: "Skills", name: "Heartseeker", text: "The quietest blow is the last one.", cost: 3, prerequisites: ["a5"], move: "Heartseeker", mult: 3.1, every: 4 }
  ],
  Barbarian: [
    { id: "b1", pillar: "Body", name: "First Swing", text: "Move before you plan.", cost: 1 },
    { id: "b2", pillar: "Body", name: "Second Wind", text: "Rest, then return.", cost: 1, prerequisites: ["b1"] },
    { id: "b3", pillar: "Skills", name: "Cleave", text: "Finish the ugly version.", cost: 2, prerequisites: ["b2"], move: "Roar" },
    { id: "b4", pillar: "Body", name: "Hold Ground", text: "One minute longer.", cost: 2, prerequisites: ["b3"] },
    { id: "b5", pillar: "Skills", name: "Warbrand", text: "Bring someone with you.", cost: 3, prerequisites: ["b4"], move: "Quake" },
    { id: "b6", pillar: "Body", name: "Skullcrush", text: "Put the weight where it counts.", cost: 2, prerequisites: ["b2"], move: "Skullcrush", mult: 2.2, every: 2 },
    { id: "b7", pillar: "Body", name: "Blood Howl", text: "Shout once, then keep swinging.", cost: 2, prerequisites: ["b3"], move: "Blood Howl", mult: 2.4, every: 3 },
    { id: "b8", pillar: "Skills", name: "Rampage", text: "The ugly version, finished in a rush.", cost: 3, prerequisites: ["b5"], move: "Rampage", mult: 3.1, every: 4 }
  ],
  "Holy Knight": [
    { id: "k1", pillar: "Connect", name: "Oath", text: "Name who this is for.", cost: 1 },
    { id: "k2", pillar: "Connect", name: "Shield", text: "Protect one hour.", cost: 1, prerequisites: ["k1"] },
    { id: "k3", pillar: "Mind", name: "Dawn", text: "Start with the promise kept.", cost: 2, prerequisites: ["k2"], move: "Smite" },
    { id: "k4", pillar: "Connect", name: "Vigil", text: "Check on the person.", cost: 2, prerequisites: ["k3"] },
    { id: "k5", pillar: "Connect", name: "Bastion", text: "Keep the hour for them again.", cost: 3, prerequisites: ["k4"], move: "Judgment" },
    { id: "k6", pillar: "Connect", name: "Radiant Blow", text: "A bright strike for the hour you kept.", cost: 2, prerequisites: ["k2"], move: "Radiant Blow", mult: 2.2, every: 2 },
    { id: "k7", pillar: "Mind", name: "Aegis Slam", text: "The shield becomes the answer.", cost: 2, prerequisites: ["k3"], move: "Aegis Slam", mult: 2.4, every: 3 },
    { id: "k8", pillar: "Connect", name: "Consecrate", text: "Hold the ground for someone else.", cost: 3, prerequisites: ["k5"], move: "Consecrate", mult: 3.1, every: 4 }
  ]
};
const SKILLS = Object.values(TREES).flat();
const SHARED = [
  { id: "light", pillar: "Mind", name: "First Light", text: "Start the day before the world starts pulling.", cost: 1 },
  { id: "sight", pillar: "Mind", name: "Clear Sight", text: "Recover focus when the path gets loud.", cost: 1 },
  { id: "roots", pillar: "Body", name: "Deep Roots", text: "Build rituals sturdy enough to survive a bad day.", cost: 1 },
  { id: "will", pillar: "Skills", name: "Iron Will", text: "Turn intention into an action you can repeat.", cost: 2 },
  { id: "star", pillar: "Skills", name: "North Star", text: "Choose the direction, then make the next honest move.", cost: 3, prerequisites: ["will"] },
  { id: "hand", pillar: "Connect", name: "Open Hand", text: "Invest in the people who make the quest worth it.", cost: 1 }
];

// Dev mode: ?dev=1 turns it on (kept in localStorage), ?dev=0 turns it off.
// While on, sensor/location/camera checks auto-pass and any quest can be recorded instantly.
// Live (non-LC_DEV3) never honors the URL or leftover localStorage flags. Only a dev3 build
// (window.LC_DEV3) or localhost (tests / local work) can open the console, badge, or cheats.
const DEV_KEY = "lifecraft.dev";
const DEV_UNLOCK = "lifecraft.devUnlocked"; // dev UI exists only after ?dev=1, and only when allowed
function devConsoleAllowed() {
  if (window.LC_DEV3 === true) return true;
  try { return /^(localhost|127\.0\.0\.1)$/i.test(location.hostname); } catch (e) { return false; }
}
function devUnlocked() {
  if (!devConsoleAllowed()) return false;
  try { return localStorage.getItem(DEV_UNLOCK) === "1"; } catch { return false; }
}
let DEV = (() => {
  if (!devConsoleAllowed()) return false;
  try {
    const q = new URLSearchParams(location.search).get("dev");
    if (q === "1") { localStorage.setItem(DEV_KEY, "1"); localStorage.setItem(DEV_UNLOCK, "1"); }
    if (q === "0") { localStorage.removeItem(DEV_KEY); localStorage.removeItem(DEV_UNLOCK); }
    if (localStorage.getItem(DEV_UNLOCK) !== "1") { localStorage.removeItem(DEV_KEY); return false; }
    return localStorage.getItem(DEV_KEY) === "1";
  } catch { return false; }
})();
let state = load();
let ui = { view: "sanctum", pillar: "All", type: "All", status: "Active", undo: null };

// Old Alex Mercer demo. Nothing loads this. A save without `begun` starts clean (see load()).
function defaultState() {
  return {
    name: "Alex Mercer",
    title: "Pathfinder",
    level: 5,
    xp: 240,
    coins: 419,
    talents: 2,
    skills: ["light", "sight", "roots", "hand"],
    history: [
      { title: "Make room at the table", pillar: "Connect", xp: 65 },
      { title: "Sit with the weather", pillar: "Body", xp: 35 },
      { title: "Close three loops", pillar: "Skills", xp: 80 }
    ],
    quests: [
      { id: "q1", pillar: "Mind", type: "Daily", title: "Ten quiet minutes", text: "A short start. The rest of the day can stay ordinary.", xp: 40, coins: 12, status: "active" },
      { id: "q2", pillar: "Body", type: "Daily", title: "Walk the long way home", text: "Add ten minutes only if the route is safe and welcome.", xp: 45, coins: 14, status: "active" },
      { id: "q3", pillar: "Connect", type: "Personal", title: "Send one specific thanks", text: "Name the act. No reply is required for it to count.", xp: 30, coins: 10, status: "active" }
    ],
    sound: true,
    motion: true,
    reminder: false,
    inventory: [],
    owned: ["assassin-chest-5", "assassin-head-10", "assassin-hands-10", "assassin-10-1", "assassin-feet-10", "assassin-relic-10", "necromancer-chest-5", "sorcerer-chest-5", "barbarian-chest-5", "holy-knight-chest-5", "rune-light", "rune-sight", "rune-roots", "rune-hand"],
    equipped: { chest: "assassin-chest-5", ring: "ring-start", necklace: "torc-start" },
    runes: ["rune-light"],
    trinkets: [
      { id: "ring-start", baseItemID: "ring-start", name: "Rune Band", slot: "ring", kind: "ring", stats: { Craft: 1 }, buff: "Craft 1", img: "assets/ring-rune.jpg", rarity: "Common" },
      { id: "torc-start", baseItemID: "torc-start", name: "Bone Torc", slot: "necklace", kind: "necklace", stats: { Sight: 1 }, buff: "Sight 1", img: "assets/torc-bone.jpg", rarity: "Common" }
    ],
    questItems: [{ id: "wick-start", name: "Tallow wick", text: "A short light for the next page.", img: "assets/scroll.jpg" }],
    claims: {}
  };
}
function freshState(name, cls) {
  return {
    name: name || "Traveler",
    title: "Unproven",
    className: cls || "Assassin",
    gender: "male",
    level: 1,
    xp: 0,
    xpToNext: 100,
    coins: 0,
    talents: 0,
    skills: ["light"],
    history: [],
    quests: [
      { id: "q1", pillar: "Mind", type: "Daily", title: "Ten quiet minutes", text: "Sit, walk, or breathe without a feed. Stop when the time is done.", effort: "Short", xp: 40, coins: 12, status: "active" },
      { id: "q2", pillar: "Body", type: "Daily", title: "A walk at your pace", text: "Any safe route. Weather and rest both count as a plan.", effort: "Short", xp: 45, coins: 14, status: "active" },
      { id: "q3", pillar: "Connect", type: "Personal", title: "One specific thanks", text: "Name the act. No reply is required for it to count.", effort: "Small", xp: 30, coins: 10, status: "active" }
    ],
    sound: true,
    motion: true,
    reminder: false,
    inventory: [],
    owned: ["rune-light"],
    equipped: {},
    runes: [],
    trinkets: [],
    questItems: [],
    claims: {},
    friends: [],
    guildId: "",
    begun: true,
    toured: false,
    sensors: { place: null, motion: null, camera: null },
    talks: {},
    karma: 0,
    act1: { v: 1, act: 1, karma: 0, kmTravelled: 0, started: false, firstPoi: null, quests: {}, counters: { chests: 0, defeats: 0, byKind: {} }, localOnly: true }
  };
}
function blankState() {
  return { ...freshState("Traveler", ""), className: "", begun: false, toured: false, quests: [], owned: [], sensors: { place: null, motion: null, camera: null }, talks: {}, playerId: "p" + Math.random().toString(36).slice(2, 8) };
}
function load() {
  try {
    const raw = localStorage.getItem(KEY);
    // First visit: a clean, empty start behind the create sheet (no demo character).
    if (!raw) return blankState();
    const saved = JSON.parse(raw);
    // The base is a clean sheet so the Alex Mercer demo wardrobe is never filled in.
    // Saved fields always win: a file from before `begun` existed keeps its name, level, and gold.
    if (!saved || typeof saved !== "object" || Array.isArray(saved)) return blankState();
    const hadBegun = Object.prototype.hasOwnProperty.call(saved, "begun");
    const base = blankState();
    const next = { ...base, ...saved };
    next.equipped = { ...base.equipped, ...(next.equipped || {}) };
    next.owned = Array.isArray(next.owned) ? next.owned : [];
    if (!hadBegun) next.begun = !!(saved.name && saved.className);
    if (!(Number(next.level) >= 1)) next.level = 1;
    next.runes = next.runes || [];
    next.claims = next.claims || {};
    next.spawnsUsed = next.spawnsUsed || {};
    next.sensors = next.sensors || { place: null, motion: null, camera: null };
    next.trinkets = next.trinkets || [];
    next.questItems = next.questItems || [];
    (next.inventory || []).forEach((it) => { if (it && it.kind === "quest-item" && it.name === "Way token" && /scroll\.jpg$/.test(it.img || "")) it.img = "assets/way-token.webp"; });
    // Necklace art: torc-storm.jpg is painted as a ring, so torcs/charms saved with it showed ring art.
    [next.trinkets, next.inventory || []].forEach((list) => list.forEach((it) => { if (it && (it.kind === "necklace" || it.slot === "necklace") && it.img === "assets/torc-storm.jpg") it.img = /Charm$/.test(it.name || "") ? "assets/charm-ward.webp" : "assets/torc-bone.jpg"; }));
    // Painted icons (ArtBot v44) replace the svgs; saves that stored the svg move to the webp (svg stays as the load-error fallback).
    [next.trinkets, next.inventory || [], next.questItems || []].forEach((list) => list.forEach((it) => { if (it && typeof it.img === "string") { const m = /^assets\/(charm-ward|way-token)\.svg$/.exec(it.img); if (m) it.img = "assets/" + m[1] + ".webp"; } }));
    next.talks = next.talks || {};
    if (next.karma == null || !isFinite(Number(next.karma))) next.karma = 0;
    else next.karma = Math.max(-100, Math.min(100, Math.round(Number(next.karma))));
    if (!next.act1 || typeof next.act1 !== "object" || Array.isArray(next.act1)) {
      next.act1 = { v: 1, act: 1, karma: next.karma, kmTravelled: 0, started: false, firstPoi: null, quests: {}, counters: { chests: 0, defeats: 0, byKind: {} }, localOnly: true };
    } else {
      const ak = Number(next.act1.karma);
      next.act1.karma = next.karma;
      if (isFinite(ak) && next.karma === 0 && ak !== 0) { next.karma = Math.max(-100, Math.min(100, Math.round(ak))); next.act1.karma = next.karma; }
      next.act1.kmTravelled = Math.max(0, Number(next.act1.kmTravelled) || 0);
      if (!next.act1.quests || typeof next.act1.quests !== "object") next.act1.quests = {};
      next.act1.counters = next.act1.counters && typeof next.act1.counters === "object" ? next.act1.counters : { chests: 0, defeats: 0, byKind: {} };
      next.act1.localOnly = true;
    }
    if (window.LifeCraftStoryEngine) LifeCraftStoryEngine.ensureAct(next);
    next.friends = next.friends || [];
    next.guildId = next.guildId || "";
    next.playerId = next.playerId || ("p" + Math.random().toString(36).slice(2, 8));
    if (LifeCraftEngine.refreshCatalogNames) LifeCraftEngine.refreshCatalogNames(next);
    return next;
  } catch { return blankState(); }
}
function save() {
  shadowHold();
  try { localStorage.setItem(KEY, JSON.stringify(state)); markSaved(); }
  catch (error) { toast("Could not save on this browser."); }
}
// SHADOW-SPEC: every XP grant ends in save(); hold levels/XP past an uncleared Shadow gate in the bank before persisting.
function shadowHold() {
  try { const B = window.LCBattle; if (!B || typeof B.shadowGateApply !== "function" || !B.activeGate(state)) return 0; const n = B.shadowGateApply(state) || 0; if (n > 0 && !shadowHold.quiet) shadowPrompt(B.activeGate(state)); return n; } catch (e) { return 0; }
}
function markSaved() {
  const el = document.getElementById("saved");
  if (!el) return;
  el.textContent = "Saved";
  el.classList.add("on");
  clearTimeout(markSaved.t);
  markSaved.t = setTimeout(() => el.classList.remove("on"), 1200);
}
function need(level) { return LifeCraftEngine.xpToNext(level); }
function wins() { return (state.history || []).length; }
function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => {
    if (c === "&") return "&" + "amp;";
    if (c === "<") return "&" + "lt;";
    if (c === ">") return "&" + "gt;";
    if (c === '"') return "&" + "quot;";
    return "&" + "#39;";
  });
}
function initials(name) { return name.split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase(); }
function glow() { const n = wins(); return n >= 16 ? "glow-3" : n >= 8 ? "glow-2" : "glow-1"; }

// Map-first shell: the map fills the screen; views open in a bottom sheet (phones)
// or a right-hand panel (desktop). The dock / side nav opens them; "Map" closes.
function isPhone() { return window.matchMedia("(max-width: 980px)").matches; }
function buildShell() {
  document.body.classList.toggle("dev", DEV);
  if (document.getElementById("pane")) return;
  const view = document.getElementById("view");
  const pane = document.createElement("section");
  pane.id = "pane";
  pane.setAttribute("aria-label", "Panel");
  pane.innerHTML = `<div class="pane-bar"><span class="grip" aria-hidden="true"></span><b data-pane-title>Sanctum</b><button type="button" class="pane-close" data-act="dock" data-id="map" aria-label="Close panel and show the map">✕ Map</button></div>`;
  view.parentNode.insertBefore(pane, view);
  pane.appendChild(view);
  const dock = document.createElement("nav");
  dock.id = "dock";
  dock.setAttribute("aria-label", "Main");
  dock.innerHTML = [["map", "◉", "Map"], ["sanctum", "◎", "Quests"], ["lens", "⌖", "Lens"], ["armory", "▣", "Armory"], ["menu", "☰", "More"]].map(([id, ico, label]) => `<button type="button" data-act="dock" data-id="${id}" aria-label="${label}"><span aria-hidden="true">${ico}</span><small>${label}</small></button>`).join("");
  document.body.appendChild(dock);
  const scrim = document.createElement("div");
  scrim.id = "drawer-scrim"; scrim.dataset.act = "dock"; scrim.dataset.id = "map";
  document.body.appendChild(scrim);
  const hash = location.hash.replace("#", "");
  sheetOpen(!isPhone() || ["sanctum", "skills", "profile", "options", "lens", "armory", "guilds", "market"].concat(window.LifeCraftStory ? LifeCraftStory.ids : []).includes(hash));
}
function sheetOpen(open) {
  ui.sheet = !!open;
  document.body.classList.toggle("sheet-open", ui.sheet);
  document.body.classList.remove("drawer-open");
  if (ui.sheet) enableUiArt();
  if (!ui.sheet && isPhone() && location.hash) history.replaceState(null, "", location.pathname + location.search);
  const top = document.getElementById("top");
  if (top) top.innerHTML = mast();
  document.querySelectorAll("#dock button").forEach((b) => b.classList.toggle("on", ui.sheet ? b.dataset.id === ui.view : b.dataset.id === "map"));
  window.LifeCraftSound && LifeCraftSound.music(ui.sheet && ui.view === "guilds" ? "guild" : "hub");
}
function render() {
  document.body.classList.toggle("reduce", !state.motion);
  const hash = location.hash.replace("#", "");
  if (["sanctum", "skills", "profile", "options", "lens", "armory", "guilds", "market"].concat(window.LifeCraftStory ? LifeCraftStory.ids : []).includes(hash)) ui.view = hash;
  document.getElementById("side").innerHTML = side();
  document.getElementById("top").innerHTML = mast();
  window.LifeCraftSound && (LifeCraftSound.setGate(() => !!state.sound), LifeCraftSound.music(ui.sheet && ui.view === "guilds" ? "guild" : "hub"));
  const views = { sanctum: viewSanctum, skills: viewSkills, profile: viewProfile, options: viewOptions, lens: viewLens, armory: viewArmory, guilds: viewGuilds, market: viewMarket, ...(window.LifeCraftStory ? LifeCraftStory.views : {}) }; // story hook
  try {
    const view = document.getElementById("view");
    view.innerHTML = views[ui.view]();
    if (render.lastView !== ui.view) { view.scrollTop = 0; render.lastView = ui.view; } // a new view opens at its top, not at the old view's scroll offset
    if (state.motion) { view.classList.remove("enter"); void view.offsetWidth; view.classList.add("enter"); dust(view); }
  } catch (error) {
    document.getElementById("view").innerHTML = `<section class="panel"><h2>The scroll snagged.</h2><p>${esc(error.message)}</p></section>`;
  }
  const names = viewNames();
  const title = document.querySelector("[data-pane-title]");
  if (title) title.textContent = names[ui.view] || "";
  document.querySelectorAll("#dock button").forEach((b) => b.classList.toggle("on", ui.sheet ? b.dataset.id === ui.view : b.dataset.id === "map"));
  paintWorld();
  if (window.LifeCraftStoryEngine) LifeCraftStoryEngine.applyLook(state);
}
function side() {
  const items = [
    ["sanctum", "Sanctum", "Your quests and next step"],
    ["lens", "Field", "Where you are"],
    ["armory", "Armory", "Gear you own"],
    ["guilds", "Guilds", "Join a hall"],
    ["market", "Market", "Gold buys, cash is listed"],
    ["skills", "Skill tree", "Spend talent points"],
    ["profile", "Profile", "Name, class, and record"],
    ["options", "Options", "Sound, motion, and reset"],
    ...(window.LifeCraftStory ? LifeCraftStory.navItems : []) // story hook
  ];
  const icons = { sanctum: "◎", lens: "⌖", armory: "▣", guilds: "⚑", market: "◈", skills: "✧", profile: "☺", options: "⚙", ...(window.LifeCraftStory ? LifeCraftStory.icons : {}) };
  return `
    <div class="brand"><div class="logo">✦</div><div><strong>LifeCraft</strong><small>REAL LIFE · RPG</small></div></div>
    <div>
      <div class="nav-label">NAVIGATE</div>
      <nav class="nav">${items.map(([id, name, sub]) => `<button class="${ui.view === id ? "on" : ""}" data-act="view" data-id="${id}"><span class="ico">${icons[id]}</span><span>${name}<small>${sub}</small></span></button>`).join("")}</nav>
    </div>
    ${state.begun ? `<button class="player" data-act="view" data-id="profile"><span class="avatar-sm">${state.className ? `<img class="char-portrait" data-cls="${esc(state.className)}" ${deferSrc(portrait())} alt="">` : initials(state.name)}</span><span>${esc(state.name)}<small>Level ${state.level} ${esc(state.title)}</small><i class="lvl" style="width:${xpProgress().pct}%"></i></span></button>` : ""}`;
}
function viewNames() {
  const names = { sanctum: "Sanctum", lens: "Field", armory: "Armory", guilds: "Guilds", market: "Market", skills: "Skill tree", profile: "Profile", options: "Options" };
  Object.assign(names, window.LifeCraftStory ? LifeCraftStory.names : {});
  return names;
}
function xpProgress() {
  const nxt = Math.max(1, need(state.level));
  const into = ((state.xp || 0) % nxt + nxt) % nxt;
  return { nxt, into, pct: Math.min(100, Math.round(into / nxt * 100)) };
}
function mast() {
  const names = viewNames();
  const bar = xpProgress();
  const crumb = ui.sheet ? `Sanctum > <b>${names[ui.view] || "Sanctum"}</b>` : `<b>Map</b>`;
  return `<div class="crumb">${crumb}</div><div class="hud">${window.LifeCraftStoryEngine ? LifeCraftStoryEngine.meterHtml(state) : `<span id="karma-slot"></span>`}<span class="levelbar" title="${bar.into} / ${bar.nxt} XP"><b>Lv ${state.level}</b><span class="track"><i style="width:${bar.pct}%"></i></span><small>${bar.into}/${bar.nxt}</small></span><span>✦ ${wins()} wins recorded</span><span>◎ ${state.coins}</span><span id="saved">Saved</span></div>`;
}
const HERE = { lat: 53.46739, lng: -113.44159, label: "Mill Woods", accuracy: null }; // Lee Ridge Road NW, Mill Woods, Edmonton
const world = { zoom: 16, panX: 0, panY: 0, follow: true, key: "", stand: null, gated: "" };
function shift(lat, lng, east, north) {
  return { lat: lat + north / 111320, lng: lng + east / (111320 * Math.cos(lat * Math.PI / 180)) };
}
function meters(a, b) {
  const R = 6371000;
  const dLat = (b.lat - a.lat) * Math.PI / 180;
  const dLng = (b.lng - a.lng) * Math.PI / 180;
  const s = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * Math.PI / 180) * Math.cos(b.lat * Math.PI / 180) * Math.sin(dLng / 2) ** 2;
  return Math.round(2 * R * Math.asin(Math.sqrt(s)));
}
function stride() {
  if (!state.sensors || state.sensors.motion !== "granted") return;
  if (stride.on) return;
  stride.on = true;
  window.addEventListener("devicemotion", (e) => {
    const a = e.accelerationIncludingGravity || e.acceleration;
    if (!a || Math.hypot(a.x || 0, a.y || 0, a.z || 0) < 13) return;
    if (geoMode() !== "free") return; // live GPS or the dev simulator drive the figure
    const here = stand();
    geo.pos = shift(here.lat, here.lng, (Math.random() - 0.5) * 8, (Math.random() - 0.5) * 8);
    applyCamera();
    const pin = document.querySelector(".you-pin");
    if (pin) { pin.classList.add("strode"); setTimeout(() => pin.classList.remove("strode"), 300); }
    checkHordeGraced();
  });
}
const FIELD = {
  houses: Array.from({ length: 16 }, (_, i) => {
    const ang = (i / 16) * Math.PI * 2;
    const dist = 70 + (i % 4) * 55;
    return { id: "house-" + i, ...shift(HERE.lat, HERE.lng, Math.cos(ang) * dist, Math.sin(ang) * dist) };
  }),
  caches: ["Sealed coffer", "Ash chest", "Iron cache", "Rune box", "Night coffer", "Way chest"].map((name, i) => {
    const ang = (i / 6) * Math.PI * 2 + 0.5;
    return { id: "cache-" + i, name, ...shift(HERE.lat, HERE.lng, Math.cos(ang) * (120 + i * 28), Math.sin(ang) * (120 + i * 28)) };
  }),
  hordes: [
    { id: "ash", name: "Ash Walkers", count: 4, img: "assets/horde-ash.png" },
    { id: "bone", name: "Bone File", count: 3, img: "assets/horde-bone.png" },
    { id: "iron", name: "Iron Shades", count: 4, img: "assets/horde-iron.png" },
    { id: "moss", name: "Moss Court", count: 3, img: "assets/horde-moss.png" }
  ].map((horde, i) => {
    const ang = (i / 4) * Math.PI * 2 + 0.3;
    return { ...horde, ...shift(HERE.lat, HERE.lng, Math.cos(ang) * (95 + i * 45), Math.sin(ang) * (95 + i * 45)) };
  }),
  life: [
    { id: "wisp", name: "Will light", img: "assets/wisp.png", kind: "wisp", note: "It follows a little, then waits. Touching it pays a small warmth. Leaving it costs nothing." },
    { id: "gate", name: "Ash gate", img: "assets/gate.jpg", kind: "gate", note: "The gate eases open. You may pass. Nothing is taken if you do not." },
    { id: "bell", name: "Crooked bell", img: "assets/bell.png", kind: "bell", note: "One ring. The hall hears it. No answer is required." },
    { id: "moths", name: "Moth lamp", img: "assets/moths.png", kind: "moths", note: "They scatter and return. A touch is enough." }
  ].map((mark, i) => {
    const ang = (i / 4) * Math.PI * 2 + 1.1;
    return { ...mark, ...shift(HERE.lat, HERE.lng, Math.cos(ang) * (150 + i * 30), Math.sin(ang) * (150 + i * 30)) };
  })
};
const STANDING = {
  sera: { asked: "heard what the hall expects", kindness: "offered a kindness", sat: "sat with no task", walked: "kept walking", stepped: "stepped back" },
  brann: { gates: "asked why a piece waits", shape: "took one rough thing", held: "left the piece in the armory", away: "left the anvil", stepped: "stepped back" },
  ilya: { pages: "took six pages", quiet: "chose quiet", line: "kept one stopped line", night: "left it for another night", stepped: "stepped back" },
  warden: { rules: "asked where to walk", walk: "set a walk", lights: "asked for lights, not a fight", known: "already knows the road", stepped: "stepped back" },
  moss: { asked: "asked what the raven wants", crumb: "offered a crumb", stay: "asked the raven to stay", flew: "let the raven fly", stepped: "stepped back" }
};
function talkMem(id) { return (state.talks && state.talks[id]) || {}; }
function questStanding(title) {
  const rows = (state.quests || []).filter((quest) => quest.title === title);
  if (!rows.length) return "";
  if (rows.some((quest) => quest.status === "active" || !quest.status)) return "active";
  if (rows.some((quest) => quest.status === "aside")) return "aside";
  if (rows.some((quest) => quest.status === "done")) return "done";
  return "";
}
function choiceByMark(npc, mark) {
  let found = null;
  Object.values(npc.nodes || {}).forEach((node) => {
    (node.choices || []).forEach((choice) => { if (choice.mark === mark) found = choice; });
  });
  return found;
}
function findChoice(npc, choiceId) {
  if (!choiceId) return null;
  let found = null;
  Object.values(npc.nodes || {}).forEach((node) => {
    const hit = (node.choices || []).find((choice) => choice.id === choiceId);
    if (hit) found = hit;
  });
  return found;
}
function focusTitle(id) {
  const mem = talkMem(id);
  if (mem.lastQuest && questStanding(mem.lastQuest) === "active") return mem.lastQuest;
  return mem.lastQuest || "That action";
}
function standingBook(npc) { return STANDING[npc.id] || npc.standing || {}; }
function standingPhrase(npc) {
  const mem = talkMem(npc.id);
  if (!mem.last) return "";
  const word = standingBook(npc)[mem.last] || "spoken";
  const choice = choiceByMark(npc, mem.last);
  const standing = choice && choice.quest ? questStanding(choice.quest.title) : "";
  const tail = standing === "done" ? " · sealed, still yours" : standing === "aside" ? " · set aside" : standing === "active" ? " · on the board" : "";
  return word + tail;
}
function greetNode(npc) {
  const mem = talkMem(npc.id);
  if ((mem.times || 0) <= 1 && !mem.last) return "hello";
  const lastChoice = mem.last ? choiceByMark(npc, mem.last) : null;
  const standing = lastChoice && lastChoice.quest ? questStanding(lastChoice.quest.title) : "";
  if (standing === "done" && npc.nodes.kept) return "kept";
  if (standing === "aside" && npc.nodes.aside) return "aside";
  if (standing === "active" && npc.nodes.waiting) return "waiting";
  const back = mem.last ? "back-" + mem.last : "";
  if (back && npc.nodes[back]) return back;
  return npc.nodes.again ? "again" : "hello";
}
function buildNpc(spec) {
  const choices = spec.offers;
  const backs = {};
  Object.entries(spec.backs || {}).forEach(([key, text]) => { backs[key] = { text, choices }; });
  const scenes = {};
  Object.entries(spec.scenes || {}).forEach(([key, scene]) => { scenes[key] = { text: scene.text, choices: scene.choices }; });
  return Object.assign({
    hello: { text: spec.hello, choices },
    again: { text: spec.again, choices },
    waiting: { text: () => focusTitle(spec.id) + " is still on your board. If you did it, mark it done. If today is not the day, set it aside. No rush.", choices },
    aside: { text: () => "You set " + (talkMem(spec.id).lastQuest || "that one") + " aside. That's fine. You can pick it up again anytime, and you keep everything you earned.", choices },
    kept: { text: () => "You finished " + (talkMem(spec.id).lastQuest || "that one") + ". Well done. I saw it. I won't give you another unless you ask.", choices },
    leave: { close: true }
  }, backs, scenes);
}
function npcById(id) { return NPCS.find((npc) => npc.id === id); }
function openTalk(id) {
  if (window.LifeCraftAct1Runtime && typeof LifeCraftAct1Runtime.openTalk === "function" && LifeCraftAct1Runtime.openTalk(id)) return;
  const npc = speakerById(id);
  if (!npc) return;
  state.talks = state.talks || {};
  const known = state.talks[npc.id];
  state.talks[npc.id] = known || { times: 0, marks: {} };
  const mem = state.talks[npc.id];
  mem.marks = mem.marks || {};
  mem.times = (mem.times || 0) + 1;
  if (!known) {
    state.questItems = state.questItems || [];
    if (!state.questItems.some((item) => item.id === "word-" + npc.id)) {
      state.questItems.unshift({ id: "word-" + npc.id, name: npc.token, text: npc.tokenText, img: npc.img });
    }
    toast("You got a " + npc.token + ". A small keepsake.");
  }
  save();
  showTalk(npc, greetNode(npc));
}
function memoryLine(npc, nodeId) {
  if (nodeId === "hello") return "";
  const word = standingBook(npc)[talkMem(npc.id).last];
  if (!word) return "";
  return `<p class="memory"><b>REMEMBERED</b>You ${esc(word)}. Anything already earned stays.</p>`;
}
function showTalk(npc, nodeId) {
  const node = (npc.nodes && npc.nodes[nodeId]) || npc.nodes.hello;
  const modal = document.getElementById("modal");
  const mem = talkMem(npc.id);
  const pending = mem.pending || "";
  if (pending && state.talks && state.talks[npc.id]) state.talks[npc.id].pending = "";
  if (!node || node.close) {
    modal.hidden = true;
    modal.innerHTML = "";
    toast(pending || ("You said bye to " + npc.name + ". You lose nothing."));
    save();
    render();
    return;
  }
  const text = typeof node.text === "function" ? node.text(mem) : node.text;
  const choices = (node.choices || []).map((choice, i) => `<button type="button" class="${i === 0 ? "primary" : "ghost"}" data-act="talk-choice" data-id="${esc(npc.id)}" data-next="${esc(choice.next)}" data-choice="${esc(choice.id)}"><b>${esc(choice.label)}</b><small>What happens · ${esc(choice.stake || "You lose nothing.")}</small></button>`).join("");
  enableUiArt();
  modal.hidden = false;
  modal.innerHTML = `<div class="cache dialogue" data-npc="${esc(npc.id)}"><img class="npc-face npc-figure" src="${figureOf(npc)}" alt=""><div class="eyebrow">${esc(npc.role)}</div><h2>${esc(npc.name)}</h2><p class="note">${esc(text)}</p>${pending ? `<p class="stake"><b>WHAT CHANGED</b>${esc(pending)}</p>` : ""}${memoryLine(npc, nodeId)}${window.LifeCraftStory ? LifeCraftStory.npcAside(npc) : ""}<div class="actions talk-choices">${choices}<button type="button" class="ghost" data-act="talk-choice" data-id="${esc(npc.id)}" data-next="leave" data-choice=""><b>Bye for now</b><small>What happens · You leave the chat. You lose nothing.</small></button></div></div>`;
  if (pending) save();
}
function applyTalkChoice(npc, choice) {
  state.talks = state.talks || {};
  const mem = state.talks[npc.id] = state.talks[npc.id] || { times: 1, marks: {} };
  mem.marks = mem.marks || {};
  if (!choice) {
    mem.marks.stepped = mem.marks.stepped || { at: Date.now(), label: "Stepped back" };
    if (!mem.last) mem.last = "stepped";
    mem.pending = "You said bye for now. You lose nothing.";
    save();
    return;
  }
  if (choice.mark) {
    mem.marks[choice.mark] = { at: Date.now(), label: choice.label };
    mem.last = choice.mark;
  }
  if (choice.keepsake) {
    state.questItems = state.questItems || [];
    const gift = choice.keepsake;
    if (!state.questItems.some((item) => item.id === gift.id)) {
      state.questItems.unshift({ id: gift.id, name: gift.name, text: gift.text, img: gift.img || npc.img });
      toast("You got " + gift.name + ". A keepsake, no XP.");
    }
  }
  if (choice.quest) {
    mem.lastQuest = choice.quest.title;
    state.quests = state.quests || [];
    const live = state.quests.some((item) => item.title === choice.quest.title && item.status === "active");
    if (!live) {
      state.quests.unshift({ ...choice.quest, id: "npc-" + npc.id + "-" + Date.now(), status: "active", from: npc.name });
      mem.pending = choice.stake || (choice.quest.title + " is on the board. Leaving it unpinned costs nothing.");
      toast(choice.quest.title + " is on the board. Leaving it unpinned costs nothing.");
    } else {
      mem.pending = choice.quest.title + " is already on the board. A second copy was not added.";
      toast(mem.pending);
    }
  } else mem.pending = choice.stake || "Nothing was added, and nothing was taken.";
  save();
}
function onTalkChoice(npcId, next, choiceId) {
  const npc = speakerById(npcId);
  if (!npc) return;
  const choice = findChoice(npc, choiceId);
  applyTalkChoice(npc, choice);
  showTalk(npc, choice ? choice.next : (next || "leave"));
}
const seraOffers = [
  { id: "sera-ask", label: "What do you expect from me?", next: "expect", mark: "asked", stake: "She just explains. Nothing changes." },
  { id: "sera-kind", label: "I can share something kind I saw.", next: "thanks", mark: "kindness", stake: "Adds a Connect quest. You can do it later. You keep your XP.", quest: { pillar: "Connect", type: "Personal", title: "Name one kindness you saw", text: "Say it once, out loud or on a page. No reply is required for it to count.", xp: 30, coins: 10, effort: "Small" } },
  { id: "sera-sit", label: "I'll just sit for a bit.", next: "sit", mark: "sat", stake: "No quest. She'll remember you sat with her." },
  { id: "sera-walk", label: "I'll keep going.", next: "leave", mark: "walked", stake: "No quest. You lose nothing." }
];
const brannOffers = [
  { id: "brann-gates", label: "Why can't I wear some gear?", next: "gates", mark: "gates", stake: "He just explains. Your gear stays yours." },
  { id: "brann-shape", label: "Give me a small project.", next: "loop", mark: "shape", stake: "Adds a Skills quest. Rough work still counts.", quest: { pillar: "Skills", type: "Weekly", title: "Shape one rough thing", text: "Ship a note, a sketch, a meal, or a mend. Ugly and finished both count.", xp: 70, coins: 18, effort: "Deep" } },
  { id: "brann-held", label: "Keep my gear in the armory for now.", next: "held", mark: "held", stake: "No quest. Your gear stays safe." },
  { id: "brann-away", label: "Not today, thanks.", next: "leave", mark: "away", stake: "No quest. Taking a day off costs nothing." }
];
const ilyaPages = { id: "ilya-pages", label: "I'll read six pages.", next: "pages", mark: "pages", stake: "Adds a Mind quest. Whatever you read still counts.", quest: { pillar: "Mind", type: "Daily", title: "Read six honest pages", text: "Any book. Stop at six. The rest can wait until you want it.", xp: 20, coins: 30, effort: "Short" } };
const ilyaQuiet = { id: "ilya-quiet", label: "I'd rather have some quiet time.", next: "quiet", mark: "quiet", stake: "Adds a Mind quest: ten quiet minutes. No reading needed.", quest: { pillar: "Mind", type: "Daily", title: "Ten quiet minutes with Ilya", text: "Sit, walk, or breathe without a feed. Stop when the time is done.", xp: 40, coins: 8, effort: "Short" } };
const ilyaLine = { id: "ilya-line", label: "Just give me one line.", next: "line", mark: "line", stake: "No quest. You get a keepsake line. No XP.", keepsake: { id: "ilya-line", name: "One stopped line", text: "\"Stop while you still enjoy it.\" A gift from Ilya.", img: "assets/scroll.jpg" } };
const ilyaOffers = [
  ilyaPages,
  ilyaQuiet,
  ilyaLine,
  { id: "ilya-night", label: "Maybe another night.", next: "leave", mark: "night", stake: "No quest. That's totally fine." }
];
const wardenOffers = [
  { id: "warden-rules", label: "Where should I go?", next: "way", mark: "rules", stake: "She just explains the map. Nothing changes." },
  { id: "warden-walk", label: "Give me a walk to do.", next: "walk", mark: "walk", stake: "Adds a Body quest. Bad weather? Do it later.", quest: { pillar: "Body", type: "Daily", title: "Walk the road you already know", text: "Any safe route, at your pace. Weather and rest both count as a plan.", xp: 45, coins: 10, effort: "Short" } },
  { id: "warden-lights", label: "I'd rather find lights than fight.", next: "lights", mark: "lights", stake: "No quest. She'll tell you about the lights. Monsters stay on the map." },
  { id: "warden-known", label: "I know my way, thanks.", next: "leave", mark: "known", stake: "No quest. She won't repeat herself unless you ask." }
];
const mossCrumb = { id: "moss-crumb", label: "I'll leave a crumb for the raven.", next: "board", mark: "crumb", stake: "Adds a Connect quest. It counts even if the bird doesn't come.", quest: { pillar: "Connect", type: "Personal", title: "Leave a crumb for the raven", text: "Set out water, a seed, or a minute at a window. The bird does not have to come.", xp: 18, coins: 8, effort: "Small" } };
const mossFly = { id: "moss-fly", label: "Let it fly away.", next: "leave", mark: "flew", stake: "No quest. You lose nothing." };
const mossOffers = [
  { id: "moss-ask", label: "What does the raven need?", next: "crumb", mark: "asked", stake: "She just answers. Nothing changes." },
  mossCrumb,
  { id: "moss-stay", label: "Can it stay?", next: "stay", mark: "stay", stake: "No quest. No reward, and that's okay." },
  mossFly
];
const NPCS = [
  {
    id: "sera",
    villager: "assets/npc-sera.webp",
    figure: "assets/char-knight-f-30.png",
    name: "Sera Voss",
    role: "Hearth keeper",
    img: "assets/guild-hearth.jpg",
    token: "Hearth ember",
    tokenText: "A warm coal from Sera's fire. Just a keepsake.",
    nodes: buildNpc({
      id: "sera",
      hello: "Hi, come warm up. The fire's going. Stay as long as you like. Nobody's keeping track here.",
      again: "You're back! Good to see you. Your seat is still here whenever you want it.",
      offers: seraOffers,
      backs: {
        "back-asked": "Like I said: do one real thing when you can. Resting is okay too. You don't owe anyone.",
        "back-sat": "Last time you just sat with me. That was nice. Your quests are still on your board.",
        "back-walked": "You walked on last time. That's fine. The seat is still here for you."
      },
      scenes: {
        expect: { text: "Just one real thing, when you can. Rest days are okay. A quest can wait on your board. Nobody's upset.", choices: [{ id: "sera-enough", label: "Got it, thanks.", next: "leave", stake: "Nothing changes." }] },
        thanks: { text: "Lovely. Think of one kind thing you saw someone do, and say it. If not today, that's fine. The reward will wait.", choices: [{ id: "sera-carry", label: "I'll keep it in mind.", next: "leave", stake: "The quest stays on your board. No deadline." }] },
        sit: { text: "Sit down, then. No task, no list. Just a rest by the fire.", choices: [{ id: "sera-stood", label: "That's just what I needed.", next: "leave", stake: "You rested. No quest added." }] }
      }
    })
  },
  {
    id: "brann",
    villager: "assets/npc-brann.webp",
    figure: "assets/char-barb-40.png",
    name: "Brann Hale",
    role: "Quiet smith",
    img: "assets/guild-forge.jpg",
    token: "Warm rivet",
    tokenText: "A rivet from Brann's forge. A small thank-you.",
    nodes: buildNpc({
      id: "brann",
      hello: "Hey there. The forge is hot. If some gear is too high level for you, don't worry. It stays safe in your armory until you're ready.",
      again: "Welcome back. The fire's still going. I kept it warm for you.",
      offers: brannOffers,
      backs: {
        "back-gates": "About that gear you can't wear yet: it's still yours, safe in the armory.",
        "back-held": "Your gear is still in the armory, just where you left it.",
        "back-away": "You took a day off. Good. You didn't lose anything."
      },
      scenes: {
        gates: { text: "Some gear needs a higher level or a certain skill. Until then, it stays yours in the armory. You lose nothing by waiting.", choices: [{ id: "brann-mine", label: "Good, it's still mine.", next: "leave", stake: "Your gear stays yours. Waiting costs nothing." }] },
        loop: { text: "Make one small thing. It doesn't have to be pretty. Mark it done when it's finished. If today's not the day, set it aside.", choices: [{ id: "brann-see", label: "I'll give it a try.", next: "leave", stake: "The quest stays on your board. You can set it aside anytime." }] },
        held: { text: "Sure. It'll wait in your armory. Wear it whenever you like.", choices: [{ id: "brann-wait", label: "It can wait.", next: "leave", stake: "Your gear stays in the armory. No quest added." }] }
      }
    })
  },
  {
    id: "ilya",
    villager: "assets/npc-ilya.webp",
    figure: "assets/char-sorc-f-30.png",
    name: "Ilya Page",
    role: "Night reader",
    img: "assets/scroll.jpg",
    token: "Uncut page",
    tokenText: "A page from Ilya. Six pages is plenty.",
    nodes: buildNpc({
      id: "ilya",
      hello: "Hi. Come in, it's quiet here. Reading just six pages is a real win. You don't have to finish the book.",
      again: "Hello again. It's still nice and quiet in here.",
      offers: ilyaOffers,
      backs: {
        "back-line": "You still have that line in your pack. No page count needed.",
        "back-night": "You said another night. That's fine. Stopping isn't quitting."
      },
      scenes: {
        pages: { text: "Read six pages of any book, then mark it done. If you only read two, those two still count.", choices: [{ id: "ilya-six", label: "Six pages it is.", next: "leave", stake: "The quest stays on your board. Stopping early is okay." }] },
        quiet: { text: "Take ten quiet minutes. A walk is good. Looking out a window is good. Just no phone feed. Stopping early is okay.", choices: [{ id: "ilya-then", label: "Quiet time it is.", next: "leave", stake: "The quest stays on your board. Stopping early is okay." }] },
        line: { text: "Here's the line: \"Stop while you still enjoy it.\" That's all. Keep it with you.", choices: [{ id: "ilya-hold", label: "I'll remember that.", next: "leave", stake: "The line is in your pack. No XP." }] }
      }
    })
  },
  {
    id: "warden",
    villager: "assets/npc-warden.webp",
    figure: "assets/char-assassin-40.png",
    name: "Warden Ash",
    role: "Road warden",
    img: "assets/guild-road.jpg",
    token: "Road chalk",
    tokenText: "A chalk mark from the warden. Good luck out there.",
    nodes: buildNpc({
      id: "warden",
      hello: "Hey, traveler. Out here you'll find chests, monster groups, and little lights. Tap whatever you like. Losing a fight costs you nothing.",
      again: "Welcome back. Everything is right where you left it.",
      offers: wardenOffers,
      backs: {
        "back-rules": "Last time you asked where to go. The chests, monsters, and lights are all still around.",
        "back-lights": "You wanted the lights, not fights. Tap one for a small reward the first time. The monsters are still there if you change your mind.",
        "back-known": "You know your way. I'll leave you to it. Ask me anytime."
      },
      scenes: {
        way: { text: "Gold chests give a reward when you open them. The pink groups are monsters: you can fight, defend, or walk away. The little lights give a small reward the first time you tap them.", choices: [{ id: "warden-pace", label: "I'll go at my own pace.", next: "leave", stake: "Nothing changes." }] },
        walk: { text: "Take a walk on a route you know. If the weather turns, save it for another day.", choices: [{ id: "warden-wait", label: "The walk can wait.", next: "leave", stake: "The walk stays on your board. Skipping a day is fine." }] },
        lights: { text: "Look for the little lights: the wisp, the gate, the bell, and the moths. Tap one for a small reward. The monsters stay around if you want them later.", choices: [{ id: "warden-look", label: "I'll look for them.", next: "leave", stake: "No quest. Monsters are still around if you want them." }] }
      }
    })
  },
  {
    id: "moss",
    villager: "assets/npc-moss.webp",
    figure: "assets/char-necro-f-30.png",
    name: "Moss",
    role: "Raven keeper",
    img: "assets/figure.jpg",
    token: "Black feather",
    tokenText: "A black feather from Moss. A free gift.",
    nodes: buildNpc({
      id: "moss",
      hello: "Hi! This is my raven. It comes and goes as it likes. It doesn't mind if you've been away.",
      again: "Look, the raven's still here. It waited for you.",
      offers: mossOffers,
      backs: {
        "back-asked": "The raven doesn't need anything. You can still leave a crumb if you'd like.",
        "back-stay": "You asked the raven to stay. It does its own thing, and that's okay.",
        "back-flew": "You let it fly away. That's fine. It'll be back."
      },
      scenes: {
        crumb: { text: "Nothing at all. A crumb is just a kind gesture. Even if the bird doesn't come, it was still nice.", choices: [{ id: "moss-relief", label: "Oh, that's nice.", next: "leave", stake: "Nothing changes." }] },
        board: { text: "I put it on your board. Mark it done when you do it. If you skip it, you keep the feather anyway.", choices: [{ id: "moss-choose", label: "The bird can decide.", next: "leave", stake: "The quest stays on your board. It counts even if the bird doesn't come." }] },
        stay: { text: "It won't stay just because we ask. But you can spend a minute at the window. That counts as a crumb.", choices: [mossCrumb, mossFly] }
      }
    })
  }
].map((npc, i) => {
  const ang = (i / 5) * Math.PI * 2 + 0.15;
  const dist = 48 + (i % 3) * 22;
  return { ...npc, ...shift(HERE.lat, HERE.lng, Math.cos(ang) * dist, Math.sin(ang) * dist) };
});
const FOLK = [
  {
    id: "mara",
    villager: "assets/npc-mara.webp",
    figure: "assets/char-barb-f-30.png",
    name: "Mara Voss",
    role: "Circle walker",
    img: "assets/guild-hearth.jpg",
    token: "Circle thread",
    tokenText: "A thread from Mara's walking group. Just a keepsake.",
    standing: { circle: "asked what the circle walks", pace: "offered one walk beside Mara", harness: "asked about the harness", edge: "stayed at the edge", stepped: "stepped back" },
    nodes: buildNpc({
      id: "mara",
      hello: "Hey! We're out walking. Join us, or just watch. Either is fine.",
      again: "You're back! There's still a spot for you in the group.",
      offers: [
        { id: "mara-circle", label: "What is your group doing?", next: "circle", mark: "circle", stake: "She just explains. Nothing changes." },
        { id: "mara-pace", label: "I'll walk with you.", next: "pace", mark: "pace", stake: "Adds a Body quest. Missing a walk is fine.", quest: { pillar: "Body", type: "Personal", title: "One walk beside Mara", text: "Any safe route, at the slower pace. If you walk it alone, it still counts.", xp: 35, coins: 10, effort: "Short" } },
        { id: "mara-harness", label: "Tell me about the harness you're selling.", next: "harness", mark: "harness", stake: "No quest. No purchase. Nothing is spent." },
        { id: "mara-edge", label: "I'll just watch for now.", next: "leave", mark: "edge", stake: "No quest. You're still welcome anytime." }
      ],
      backs: {
        "back-circle": "Our group goal is eight real walks, at any pace. Late is fine.",
        "back-harness": "The harness is still for sale. No pressure to buy it.",
        "back-edge": "You watched from the side last time. That's okay. You're still welcome."
      },
      scenes: {
        circle: { text: "Real walks, at any safe pace. The group needs eight in total. If you don't add one, that's okay.", choices: [{ id: "mara-heard", label: "Got it.", next: "leave", stake: "Nothing changes." }] },
        pace: { text: "One walk, with me or on your own. If the day gets away from you, just set it aside.", choices: [{ id: "mara-hold", label: "The walk can wait.", next: "leave", stake: "The quest stays on your board. Missing a walk costs nothing." }] },
        harness: { text: "The ash harness is in the market if you like the look. You can pay half in gold. No pressure.", choices: [{ id: "mara-leave-list", label: "Not right now.", next: "leave", stake: "No purchase. Nothing is spent." }] }
      }
    })
  },
  {
    id: "jon",
    villager: "assets/npc-jon.webp",
    figure: "assets/char-knight-30.png",
    name: "Jon Hale",
    role: "Forge hand",
    img: "assets/guild-forge.jpg",
    token: "Forge thread",
    tokenText: "A thread from Jon's bench. A small thank-you.",
    standing: { ask: "asked what he is sealing", seal: "took one seal of their own", wrap: "asked about the wrap", quiet: "left the forge quiet", stepped: "stepped back" },
    nodes: buildNpc({
      id: "jon",
      hello: "Hi! I'm finishing small projects. Want one of your own? No pressure.",
      again: "Welcome back. Your spot at the bench is still here.",
      offers: [
        { id: "jon-ask", label: "What are you working on?", next: "seal", mark: "ask", stake: "He just explains. Nothing changes." },
        { id: "jon-seal", label: "Give me a project too.", next: "own", mark: "seal", stake: "Adds a Skills quest. Rough work still counts.", quest: { pillar: "Skills", type: "Daily", title: "Seal one small cache with Jon", text: "A note, a mend, or a meal. Ugly and finished both count. Jon does not have to watch.", xp: 40, coins: 12, effort: "Short" } },
        { id: "jon-wrap", label: "Tell me about the wrap you're selling.", next: "wrap", mark: "wrap", stake: "No quest. No purchase. Nothing is spent." },
        { id: "jon-quiet", label: "Maybe another time.", next: "leave", mark: "quiet", stake: "No quest. You lose nothing." }
      ],
      backs: {
        "back-ask": "The group is finishing six small projects. Yours is separate. Late is fine.",
        "back-wrap": "The storm wrap is still for sale. No need to buy it.",
        "back-quiet": "You took a break last time. You didn't lose anything."
      },
      scenes: {
        seal: { text: "Small things, like a note, a repair, or a meal. The group is aiming for six. You can add one, or none.", choices: [{ id: "jon-heard", label: "Got it.", next: "leave", stake: "Nothing changes." }] },
        own: { text: "Pick one small thing and finish it. Rough is fine. If it's not the day, set it aside.", choices: [{ id: "jon-see", label: "I'll give it a try.", next: "leave", stake: "The quest stays. Setting it aside takes nothing." }] },
        wrap: { text: "The storm wrap is just a look. You can pay half in gold. Wear it or don't. It doesn't change anything.", choices: [{ id: "jon-leave-list", label: "Not right now.", next: "leave", stake: "No purchase. Nothing is spent." }] }
      }
    })
  }
];
function personSlug(name) {
  return String(name || "traveler").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 24) || "traveler";
}
function friendSpeaker(name) {
  const safe = String(name || "Traveler").trim().slice(0, 24) || "Traveler";
  const id = "friend-" + personSlug(safe);
  return {
    id,
    name: safe,
    role: "Someone you know",
    img: "assets/figure.jpg",
    figure: "assets/npc-friend.webp",
    token: safe.split(" ")[0] + "'s knot",
    tokenText: "A knot from " + safe + ". A keepsake, not a score.",
    standing: { ask: "asked how they are", walk: "offered a walk together", later: "said you would write later", apart: "let them be", stepped: "stepped back" },
    nodes: buildNpc({
      id,
      hello: safe + " is here. Say hi if you like. No pressure to chat.",
      again: safe + " is still here, happy to see you.",
      offers: [
        { id: id + "-ask", label: "How are you, really?", next: "how", mark: "ask", stake: "They answer. Nothing changes." },
        { id: id + "-walk", label: "Want to go for a walk sometime?", next: "walk", mark: "walk", stake: "Adds a Body quest. It counts even if they can't come.", quest: { pillar: "Body", type: "Personal", title: "Walk with " + safe, text: "Any safe route, together or apart. If they cannot come, the walk still counts.", xp: 30, coins: 8, effort: "Short" } },
        { id: id + "-later", label: "I'll message you later.", next: "note", mark: "later", stake: "No quest. No pressure to follow up." },
        { id: id + "-apart", label: "I'll let you rest.", next: "leave", mark: "apart", stake: "No quest. You lose nothing." }
      ],
      backs: {
        "back-ask": "You asked how " + safe + " was. The answer did not become a score.",
        "back-later": "You said you would write " + safe + ". You do not owe the letter.",
        "back-apart": "You let " + safe + " be. That was not a snub they are keeping."
      },
      scenes: {
        how: { text: "Honestly? A bit tired, but okay. Thanks for asking. That means a lot.", choices: [{ id: id + "-enough", label: "Glad to hear it.", next: "leave", stake: "Nothing changes." }] },
        walk: { text: "I'd like that. I put it on your board. If I can't make it, go anyway or save it for later.", choices: [{ id: id + "-hold", label: "The walk can wait.", next: "leave", stake: "The quest stays on your board. Going alone still counts." }] },
        note: { text: "Write whenever you want. No rush at all.", choices: [{ id: id + "-loose", label: "Sounds good.", next: "leave", stake: "No pressure to write." }] }
      }
    })
  };
}
function speakerById(id) {
  if (!id) return null;
  const known = npcById(id) || FOLK.find((npc) => npc.id === id);
  if (known) return known;
  const act1 = (window.__act1Npcs || []).find((n) => n.id === id) || (window.LifeCraftAct1 && (LifeCraftAct1.npcs || []).find((n) => n.id === id));
  if (act1) return act1;
  if (String(id).indexOf("friend-") === 0) {
    const named = (state.friends || []).find((name) => "friend-" + personSlug(name) === id);
    if (named) return friendSpeaker(named);
  }
  const board = hall();
  const player = Object.values(board.players || {}).find((person) => person.id === id);
  if (player && player.name && player.id !== state.playerId) return friendSpeaker(player.name);
  return null;
}
// Ko: the Sanctum hall shows the painted ArtBot villagers (assets/sprites/npcs/<id>/thumb.webp, front view),
// then the villager cut-outs (assets/npc-<id>.png), and only then the old portrait photo.
const HALL_ART = { warden: "assets/sprites/npcs/warden/thumb.webp", moss: "assets/sprites/npcs/moss/thumb.webp", brann: "assets/sprites/npcs/blacksmith/thumb.webp" };
function hallArt(npc) { return (npc && HALL_ART[npc.id]) || (npc && npc.villager && VILLAGER_READY.has(npc.id) ? npc.villager : (npc && (npc.figure || npc.img)) || "assets/figure.jpg"); }
function roster() {
  const extra = (window.__act1Npcs || []).filter((n) => !NPCS.some((x) => x.id === n.id) && !FOLK.some((x) => x.id === n.id));
  return NPCS.concat(FOLK, extra, (state.friends || []).map(friendSpeaker));
}
const HALL = "lifecraft.commons";
function hall() {
  const seed = {
    players: {
      mara: { id: "mara", name: "Mara Voss", lat: 53.4471, lng: -113.4042, guild: "hearth", seen: Date.now(), sample: true },
      jon: { id: "jon", name: "Jon Hale", lat: 53.4452, lng: -113.3988, guild: "forge", seen: Date.now(), sample: true }
    },
    guilds: [
      { id: "hearth", name: "Hearth Circle", open: true, members: ["mara"], quest: { title: "Walk 8 real actions", need: 8, progress: 3, xp: 40 } },
      { id: "forge", name: "Quiet Forge", open: true, members: ["jon"], quest: { title: "Seal 6 caches", need: 6, progress: 1, xp: 45 } },
      { id: "road", name: "Long Road", open: true, members: [], quest: { title: "Name 5 next skills", need: 5, progress: 0, xp: 35 } }
    ],
    listings: [
      { id: "list-1", seller: "Mara Voss", gearId: "barbarian-chest-5", name: "Ash Harness", img: "assets/barb-harness.jpg", cash: 6 },
      { id: "list-2", seller: "Jon Hale", gearId: "sorcerer-10-1", name: "Storm Wrap", img: "assets/sorc-l10.jpg", cash: 8 }
    ],
    grants: {}
  };
  try {
    const saved = JSON.parse(localStorage.getItem(HALL) || "null");
    if (!saved) return seed;
    saved.players = { ...seed.players, ...(saved.players || {}) };
    saved.guilds = saved.guilds && saved.guilds.length ? saved.guilds : seed.guilds;
    saved.listings = saved.listings || seed.listings;
    saved.grants = saved.grants || {};
    return saved;
  } catch { return seed; }
}
function saveHall(next) { localStorage.setItem(HALL, JSON.stringify(next)); }
function pulse() {
  if (!state.playerId) state.playerId = "p" + Math.random().toString(36).slice(2, 8);
  const board = hall();
  const you = stand();
  board.players[state.playerId] = { id: state.playerId, name: state.name, lat: you.lat, lng: you.lng, guild: state.guildId || "", seen: Date.now(), level: state.level };
  saveHall(board);
  collectGrant();
}
function others() {
  const board = hall();
  const now = Date.now();
  return Object.values(board.players).filter((p) => p.id !== state.playerId && (p.sample || now - p.seen < 20000));
}
function collectGrant() {
  const board = hall();
  const due = (board.grants[state.playerId] || []).filter((g) => !g.taken);
  if (!due.length) return;
  due.forEach((g) => { state.xp += g.xp; g.taken = true; });
  save();
  saveHall(board);
  toast("Guild quest paid " + due.reduce((n, g) => n + g.xp, 0) + " XP. Absence did not cost it.");
}
const GUILD_QUESTS = [
  { id: "walks", title: "Eight walks", text: "The hall records eight real walks. Any safe pace.", need: 8, xp: 40, pillar: "Body" },
  { id: "pages", title: "Six true pages", text: "Six members read one real page, or one member reads six.", need: 6, xp: 35, pillar: "Mind" },
  { id: "table", title: "Five thanks", text: "Five specific thanks sent. No reply is required.", need: 5, xp: 40, pillar: "Connect" },
  { id: "loops", title: "Six closed loops", text: "Six small crafts shipped: a note, a meal, a sketch.", need: 6, xp: 45, pillar: "Skills" },
  { id: "stones", title: "Four first stones", text: "Four contributions to the hall. A late member is not marked.", need: 4, xp: 30, pillar: "Connect" },
  { id: "weather", title: "Five open windows", text: "Five unhurried minutes with the weather, inside or out.", need: 5, xp: 35, pillar: "Body" }
];
function viewGuilds() {
  const board = hall();
  const mine = board.guilds.find((g) => g.id === state.guildId);
  const seals = { hearth: "assets/guild-hearth.jpg", forge: "assets/guild-forge.jpg", road: "assets/guild-road.jpg" };
  const open = board.guilds.map((g) => `<button class="quest hall-card" data-act="join-guild" data-id="${g.id}"><img class="seal" src="${seals[g.id] || "assets/guild-road.jpg"}" alt=""><div><b>${esc(g.name)}</b><small>${g.members.length} in the hall · ${g.open ? "Open join" : "Closed"} · ${esc(g.quest.title)}</small></div><em>${g.id === state.guildId ? "Yours" : "Join"}</em></button>`).join("");
  const quest = mine ? `<div class="hall-banner"><img src="${seals[mine.id] || "assets/guild-road.jpg"}" alt=""><div><span>${esc(mine.quest.title)}</span><b>${mine.quest.progress} / ${mine.quest.need} · ${mine.quest.xp} XP to every member</b><i class="molten" style="width:${Math.min(100, Math.round(mine.quest.progress / mine.quest.need * 100))}%"></i></div></div><button class="primary" data-act="guild-act">Add one real action</button>` : `<p class="note">Join an open hall. One click. Leaving later costs nothing.</p>`;
  const showSamples = !!(mine || DEV);
  const examples = showSamples ? GUILD_QUESTS.map((q) => `<button class="quest hall-card" data-act="pick-guild-quest" data-id="${q.id}"><div><b>${esc(q.title)}</b><small>${esc(q.pillar)} · ${q.need} acts · ${q.xp} XP</small></div><em>${mine ? "Set" : "Dev"}</em></button>`).join("") : "";
  const friends = (state.friends || []).map((name) => `<button class="voice" data-act="talk" data-id="friend-${personSlug(name)}"><img src="assets/figure.jpg" alt=""><span><b>${esc(name)}</b><small>Someone you know</small></span></button>`).join("") || `<p class="note">No friends marked yet. A name you add can be talked to. Stepping back takes nothing.</p>`;
  const sampleBlock = showSamples ? `<div class="eyebrow">${mine ? "GROUP QUESTS" : "DEV SAMPLES"}</div><h2>${mine ? "Quests this hall can run" : "Sample quests"}</h2><div class="board">${examples}</div>` : `<p class="note">Join a hall to share a quest. A member who sits one out is not penalized.</p>`;
  return `<section class="hero"><div class="panel"><div class="eyebrow">OPEN HALLS</div><h2>Join before you found.</h2><p>Open guilds are one click. A shared quest pays every member. A member who does not add an action is not penalized. There is no ladder.</p>${quest}<div class="board">${open}</div><div class="actions"><button class="ghost" data-act="make-guild">Found a hall</button>${mine ? `<button class="ghost" data-act="leave-guild">Leave</button>` : ""}</div></div><aside class="panel">${sampleBlock}<div class="eyebrow">FRIENDS</div><h2>People you know</h2>${friends}<div class="actions"><button class="primary" data-act="add-friend">Add a friend</button></div></aside></section>`;
}
function viewMarket() {
  const board = hall();
  const stalls = board.listings.map((item) => {
    const gold = Math.round(item.cash * 50);
    return `<div class="market-card"><img src="${item.img}" alt=""><div><strong>${esc(item.name)}</strong><small>${esc(item.seller)}</small><em>Real cash listed: $${item.cash.toFixed(2)}<br>In-game gold: ${gold}</em></div><button class="primary" data-act="buy-gold" data-id="${item.id}">Buy with gold (${gold})</button></div>`;
  }).join("") || `<p class="note">The stall is empty. List a piece from your pack.</p>`;
  const mine = (state.owned || []).slice(0, 6).map((id) => {
    const gear = GEAR.find((item) => item.id === id);
    return gear ? `<div class="market-card mine"><img src="${gear.img}" alt=""><div><strong>${esc(gear.name)}</strong><small>From your pack</small></div><button class="ghost" data-act="list-gear" data-id="${gear.id}">List it</button></div>` : "";
  }).join("");
  return `<section class="market-wrap"><div class="panel"><div class="eyebrow">PLAYER STALL</div><h2>Gear between players</h2><p>Two prices, and they are not the same thing. <b>Real cash</b> is the dollar amount a player listed. This screen never charges a card. <b>In-game gold</b> is the only price the button spends. Buying never changes your worth.</p><div class="market-grid">${stalls}</div></div><aside class="panel"><div class="eyebrow">YOUR PACK</div><h2>List a piece</h2><p class="note">Set a real-cash price for other players. Buyers in this stall still pay in-game gold only. No card is charged.</p><div class="market-grid">${mine || `<p class="note">Own a piece first.</p>`}</div></aside></section>`;
}
const LENS = [
  { id: "grove", kind: "Glade", skin: "Daly Grove", quest: "Walk the tainted glade", cache: "Soul Lantern", gear: "necromancer-10-1", xp: 45, coins: 14, lat: 53.44888, lng: -113.39963, lore: "Daly Grove has lost its lawn. The grass is sickly moss, and the paths are packed mud under a leaden sky. A pale light filters through unnatural cloud. Somewhere past the trees a beast howls, too far to be a demand." },
  { id: "plains", kind: "Shrine", skin: "Crawford Plains", quest: "Stand by the idol", cache: "Twin Fangs", gear: "assassin-10-1", xp: 45, coins: 14, lat: 53.44121, lng: -113.40682, lore: "Crawford Plains is open ground of hewn bedrock and cracked flagstone. The lamp posts are iron sconces with no flame. Silence here is heavy. The idol's blessing is a classed piece, not a change in worth." },
  { id: "meadow", kind: "Waypoint", skin: "Pollard Meadows", quest: "Cross the caravan route", cache: "Horned Rage Helm", gear: "barbarian-10-1", xp: 40, coins: 12, lat: 53.44747, lng: -113.41167, lore: "Pollard Meadows is a waygate of rutted earth. The road beyond it groans like a distant siege engine. Wet stone and woodsmoke hang in the air. The mark answers only if the crossing is chosen." },
  { id: "archive", kind: "Archive", skin: "Mill Woods Archive", quest: "Read one true page", cache: "Sun Breastplate", gear: "holy-knight-10-1", xp: 50, coins: 16, lat: 53.4568, lng: -113.42748, lore: "The library's glass is leaded and grimy. Screens have become scrying mirrors of clouded crystal, whispering nothing useful. One tallow candle fights the damp. A single page is the quest. The rest can wait." },
  { id: "town", kind: "Outpost", skin: "Town Centre outpost", quest: "Read the bounty board", cache: "Hide Wrap", gear: "barbarian-5-0", xp: 40, coins: 12, lat: 53.45568, lng: -113.43045, lore: "The town centre wears blackened iron and crumbling stone. Carts stand where wagons should, banded and still. The bounty board weeps ink. Nothing on it is posted to anyone else." },
  { id: "grounds", kind: "Grounds", skin: "Recreation grounds", quest: "Circle the yard once", cache: "Storm Staff", gear: "sorcerer-10-1", xp: 55, coins: 18, lat: 53.45671, lng: -113.44443, lore: "The recreation hall is a yard of packed mud and rotting timber. Bright paint has faded to old crimson stains. No one waits in the circle. One loop is a finished story." }
];
function project(lat, lng, zoom) {
  const scale = 256 * 2 ** zoom;
  const x = (lng + 180) / 360 * scale;
  const sin = Math.min(0.9999, Math.max(-0.9999, Math.sin(lat * Math.PI / 180)));
  const y = (0.5 - Math.log((1 + sin) / (1 - sin)) / (4 * Math.PI)) * scale;
  return { x, y };
}
function unproject(x, y, zoom) {
  const scale = 256 * 2 ** zoom;
  const lng = x / scale * 360 - 180;
  const n = Math.PI - 2 * Math.PI * y / scale;
  const lat = 180 / Math.PI * Math.atan(Math.sinh(n));
  return { lat, lng };
}
function lifeTick() {
  const el = document.getElementById("world");
  if (!el) return;
  const now = Date.now();
  if (!lifeTick.born) lifeTick.born = now;
  const age = now - lifeTick.born;
  if (age > 20000 && !lifeTick.first) { lifeTick.first = true; flyRaven("short"); }
  if (Math.floor(age / 300000) > (lifeTick.n5 || 0)) { lifeTick.n5 = Math.floor(age / 300000); flyRaven("short"); }
  if (Math.floor(age / 900000) > (lifeTick.n15 || 0)) { lifeTick.n15 = Math.floor(age / 900000); flyRaven("long"); }
  checkStartle();
}
function flyRaven(span) {
  const el = document.getElementById("world");
  if (!el) return;
  if (gl3d.full) { fanfare("croak"); return; } // 3D view: ravens are ArtBot sprites in the scene; the flat jpg flyover (no alpha) would sit on top as a black box
  const bird = document.createElement("img");
  bird.className = "raven " + span;
  bird.src = "assets/raven.jpg";
  bird.alt = "";
  el.appendChild(bird);
  fanfare("croak");
  setTimeout(() => bird.remove(), span === "long" ? 14000 : 8000);
}
function checkStartle() {
  if (battle || !document.getElementById("modal").hidden) return;
  const near = FIELD.houses.find((house) => meters(stand(), house) < 40);
  if (!near || world.startled === near.id) return;
  world.startled = near.id;
  const el = document.getElementById("world");
  if (!el) return;
  const flash = document.createElement("div");
  flash.className = "startle";
  flash.innerHTML = `<img src="assets/watcher.jpg" alt=""><p>A face at the pane. It takes nothing.</p>`;
  el.appendChild(flash);
  fanfare("startle"); window.LifeCraftSound && LifeCraftSound.play("pane-face");
  setTimeout(() => flash.remove(), 1600);
}
function toneVoice(ctx, type, freq, at, dur, gain, slide) {
  const o = ctx.createOscillator();
  const g = ctx.createGain();
  o.type = type;
  o.frequency.setValueAtTime(freq, at);
  if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(40, freq * slide), at + dur);
  g.gain.setValueAtTime(gain, at);
  g.gain.exponentialRampToValueAtTime(0.001, at + dur);
  o.connect(g); g.connect(ctx.destination);
  o.start(at); o.stop(at + dur + 0.02);
}
function fanfare(kind) {
  if (!state.sound) return;
  const ctx = tone.ctx || (tone.ctx = new (window.AudioContext || window.webkitAudioContext)());
  if (ctx.state === "suspended") ctx.resume();
  const now = ctx.currentTime;
  if (kind === "hit") {
    toneVoice(ctx, "square", 140, now, 0.08, 0.07, 0.4);
    toneVoice(ctx, "sawtooth", 420, now, 0.12, 0.04, 0.5);
    const cls = state.className;
    if (cls === "Necromancer") toneVoice(ctx, "sine", 220, now + 0.04, 0.18, 0.04, 0.3);
    if (cls === "Sorcerer") toneVoice(ctx, "sine", 660, now + 0.02, 0.16, 0.05, 0.35);
    if (cls === "Assassin") toneVoice(ctx, "square", 880, now + 0.01, 0.08, 0.03, 0.25);
    if (cls === "Barbarian") toneVoice(ctx, "sawtooth", 90, now + 0.03, 0.2, 0.06, 0.4);
    if (cls === "Holy Knight") toneVoice(ctx, "triangle", 523, now + 0.05, 0.2, 0.05, 0.3);
    return;
  }
  if (kind === "gate") {
    [98, 130, 164].forEach((f, i) => toneVoice(ctx, "sawtooth", f, now + i * 0.09, 0.22, 0.035));
    return;
  }
  if (kind === "croak") {
    toneVoice(ctx, "sawtooth", 180, now, 0.16, 0.05, 0.6);
    toneVoice(ctx, "square", 240, now + 0.12, 0.1, 0.03, 0.7);
    return;
  }
  if (kind === "startle") {
    toneVoice(ctx, "sawtooth", 90, now, 0.2, 0.06, 1.6);
    toneVoice(ctx, "square", 520, now + 0.04, 0.08, 0.04, 0.4);
    return;
  }
  if (kind === "level") {
    [262, 330, 392, 523, 659, 784].forEach((f, i) => toneVoice(ctx, "triangle", f, now + i * 0.07, 0.34, 0.05));
    toneVoice(ctx, "sine", 130, now, 0.5, 0.06);
    return;
  }
  // win / cache — a low hit, then a rising gold stack, then a shimmer
  toneVoice(ctx, "sine", 90, now, 0.18, 0.08);
  [262, 330, 392, 523, 659].forEach((f, i) => toneVoice(ctx, "triangle", f, now + 0.06 + i * 0.07, 0.32, 0.045));
  [784, 988, 1175].forEach((f, i) => toneVoice(ctx, "sine", f, now + 0.38 + i * 0.05, 0.22, 0.025));
}
// Painted icons fall back to the original svg if the webp can't load (any <img>, any screen).
document.addEventListener("error", (e) => { const t = e.target; if (!t || t.tagName !== "IMG") return; const m = /assets\/(charm-ward|way-token)\.webp(\?.*)?$/.exec(t.getAttribute("src") || ""); if (m) t.src = "assets/" + m[1] + ".svg"; }, true);
// Existing jewel / scroll files, used only when a reveal image is missing or fails to load.
function lootFallbackArt(title) {
  const t = String(title || "");
  if (/ring|band/i.test(t)) return "assets/ring-rune.jpg";
  if (/torc|necklace/i.test(t)) return "assets/torc-bone.jpg";
  if (/note|scroll|parchment|token|wick|nail|quest/i.test(t)) return "assets/scroll.jpg";
  return "assets/cache-open.jpg";
}
function lootRevealArt(title, img) {
  const src = String(img == null ? "" : img).trim();
  if (src && src !== "undefined" && src !== "null") return src;
  return lootFallbackArt(title);
}
function bindLootArtFallback(modal, title) {
  const fallback = lootFallbackArt(title);
  modal.querySelectorAll("img.loot-pop, .loot-scroll > img").forEach((pic) => {
    const recover = () => {
      if (pic.dataset.lootFb) return;
      const cur = pic.getAttribute("src") || "";
      if (cur === fallback) return;
      pic.dataset.lootFb = "1";
      pic.classList.remove("art-missing");
      pic.src = fallback;
    };
    pic.addEventListener("error", recover);
    if (pic.classList.contains("art-missing") || (pic.complete && pic.naturalWidth === 0)) recover();
    setTimeout(() => { if (pic.classList.contains("art-missing")) recover(); }, 0);
  });
}
function revealRitual(title, img, note, eyebrow, xp, rarity, words) {
  // Scroll drops carry their own words (the item's flavour), not a second copy of the reward line printed below.
  const art = lootRevealArt(title, img);
  const scrollWords = words ? esc(words) : String(note || "").replace(/^\s*\+\d+ XP(?: · class tint \+\d+)? · \+\d+ gold\.\s*/, "");
  const modal = document.getElementById("modal");
  modal.hidden = false;
  const rank = rarity || "Common";
  const backdrop = eyebrow && String(eyebrow).indexOf("HORDE") >= 0 ? "assets/battle-break.jpg" : "assets/cache-burst.jpg";
  const count = rank === "Epic" ? 22 : rank === "Rare" ? 16 : 10;
  const motes = Array.from({ length: count }, (_, i) => `<i class="mote" style="--d:${i}"></i>`).join("");
  modal.innerHTML = `<div class="cutscene ritual rush rarity-${rank.toLowerCase()}"><img class="backdrop" src="${backdrop}" alt=""><img class="surge" src="assets/gold-metal.jpg" alt=""><div class="flash"></div><div class="flash late"></div>${motes}<b class="xp-count" data-xp>+0 XP</b><b class="gold-count" data-gold></b><div class="eyebrow">${esc(eyebrow || "REWARD")}</div><h2>${esc(title)}</h2>${/scroll|parchment/.test(String(art)) ? `<div class="loot-scroll loot-pop"><img src="${art}" alt=""><div class="scroll-text"><b>${esc(title)}</b>${scrollWords ? `<span>${scrollWords}</span>` : ""}</div></div>` : `<img class="loot-pop" src="${art}" alt="">`}<p class="note reward-note">${note}</p><button class="primary" data-act="close">Keep the reward</button></div>`;
  bindLootArtFallback(modal, title);
  fanfare(rank === "Epic" || (eyebrow && String(eyebrow).indexOf("HORDE") >= 0) || (window.__lcLevels > 0) ? "level" : "win");
  tickXp(xp || 0);
  tickGold(window.__lcGold || 0);
}
function tickGold(n) {
  const el = document.querySelector("[data-gold]");
  if (!el || !n) return;
  let i = 0;
  const step = Math.max(1, Math.ceil(n / 12));
  const timer = setInterval(() => {
    i = Math.min(n, i + step);
    el.textContent = "+" + i + " gold";
    if (i >= n) clearInterval(timer);
  }, 50);
}
function tickXp(n) {
  const el = document.querySelector("[data-xp]");
  if (!el) return;
  let i = 0;
  const step = Math.max(1, Math.ceil((n || 1) / 16));
  const timer = setInterval(() => {
    i = Math.min(n, i + step);
    el.textContent = "+" + i + " XP";
    el.classList.remove("tick");
    void el.offsetWidth;
    el.classList.add("tick");
    if (i >= n) clearInterval(timer);
  }, 42);
}
function openFieldCache(id) {
  const cache = FIELD.caches.find((item) => item.id === id);
  if (!cache || state.claims["field-" + id] || spawnUsed(id) || cache.tour) return;
  const loot = !!cache.loot;
  const quest = { id: "field-" + id, title: cache.name, pillar: "Body", type: "Personal", xp: loot ? 45 + state.level * 4 : 20 + state.level * 2, coins: loot ? 30 : 8, status: "active" };
  const result = LifeCraftEngine.completeQuest(state, quest, { seal: "cache" });
  if (result.success) {
    state = { ...state, ...result.updatedUser };
    keepDrop(result.chest);
    if (cache.spawn) markSpawnUsed(id); // consumed for its spawn window (pruned after)
    else state.claims = { ...(state.claims || {}), ["field-" + id]: true };
  }
  if (cache.spawn) { const i = FIELD.caches.indexOf(cache); if (i >= 0) FIELD.caches.splice(i, 1); }
  if (loot && state.sound !== false && window.LifeCraftSound) try { LifeCraftSound.play("loot"); } catch {}
  // Defer the disk write so the loot burst stays smooth; still guarantee a save.
  const persist = () => { try { save(); } catch (e) {} };
  if (typeof requestIdleCallback === "function") requestIdleCallback(persist, { timeout: 1000 });
  else setTimeout(persist, 750);
  const drop = result.success ? result.chest : null;
  revealRitual(drop ? drop.name : cache.name, (drop && (drop.img || lootFallbackArt(drop.name))) || "assets/cache-burst.jpg", `+${quest.xp} XP · +${quest.coins} gold. ${drop ? esc(drop.name) + " · " + esc(drop.buff || "") : "A note."} The drop stays at or under your level.`, loot ? "LOOT CACHE" : "FIELD CACHE", quest.xp, drop && drop.rarity, drop && drop.text);
  decorateDrop(drop);
  // Drop only this claimed marker; avoid a full paintWorld() hitch.
  try {
    const btn = document.querySelector(`#world .marks .field-cache[data-id="${CSS.escape(String(id))}"]`);
    if (btn) btn.remove();
  } catch (e) {}
}
window.openFieldCache = openFieldCache;
function autoPickupFieldCaches() {
  const now = (typeof performance !== "undefined" && performance.now) ? performance.now() : Date.now();
  if (now - (autoPickupFieldCaches.at || 0) < 500) return;
  if (typeof battle !== "undefined" && battle) return;
  try { if (window.__lcFx && __lcFx.opening && __lcFx.opening.size) return; } catch (e) {}
  try { if (window.__lcFxApi && __lcFxApi.staged && __lcFxApi.staged()) return; } catch (e) {}
  const m = document.getElementById("modal");
  if (m && !m.hidden && m.childElementCount) return;
  if (state && state.toured === false) return;
  autoPickupFieldCaches.at = now;
  const me = typeof stand === "function" ? stand() : null;
  if (!me) return;
  let best = null, bestD = 50;
  for (const c of (FIELD.caches || [])) {
    if (!c || c.tour || (state.claims && state.claims["field-" + c.id]) || (typeof spawnUsed === "function" && spawnUsed(c.id))) continue;
    const d = meters(me, c);
    if (d <= 50 && d < bestD) { best = c; bestD = d; }
  }
  if (best) openFieldCache(best.id);
}
const abyssCache = new Map();
function abyssTone(r, g, b, x, y) {
  const n = ((x * 13 + y * 7) % 17) - 8;
  const clamp = (v) => Math.max(0, Math.min(255, v));
  if (b > r + 12 && b > 100 && b > g) return [22, 36, 54];
  if (g > r + 8 && g > b && g > 90) return [clamp(44 + n), clamp(64 + n / 2), 30];
  const l = (r + g + b) / 3;
  // Land stays clearly lighter than the road casing (about 3:1). The floor is dark, not a black hole.
  if (l > 214) return [clamp(148 + n), 108, 72];
  if (l > 188) return [clamp(52 + n), 32, 22];
  if (l > 160) return [clamp(86 + n / 2), 62, 42];
  if (l > 110) return [clamp(58 + n / 3), 42, 30];
  return [clamp(34 + n / 3), 26, 20];
}
// Tile staining runs in a Worker (ImageBitmap -> OffscreenCanvas, separable 5x5 box blur = the same clamped 25-tap
// average, JPEG blob) so map tiles no longer cost ~100 ms of main thread each; the inline path below is the fallback.
const abyssWork = { w: null, seq: 0, wait: new Map(), off: false };
function abyssWorker() {
  if (abyssWork.w || abyssWork.off) return abyssWork.w;
  if (typeof Worker === "undefined" || typeof OffscreenCanvas === "undefined" || typeof createImageBitmap !== "function") { abyssWork.off = true; return null; }
  const src = `const tone=${abyssTone.toString()};
onmessage=async(e)=>{const {id,bm}=e.data;try{const c=new OffscreenCanvas(256,256),x=c.getContext("2d",{willReadFrequently:true});x.drawImage(bm,0,0,256,256);bm.close&&bm.close();
const f=x.getImageData(0,0,256,256),d=f.data,W=256,h=new Float32Array(W*W*3),v=new Float32Array(W*W*3),cl=(q)=>q<0?0:q>255?255:q;
for(let y=0;y<W;y++)for(let X=0;X<W;X++){let r=0,g=0,b=0;for(let k=-2;k<=2;k++){const i=(y*W+cl(X+k))*4;r+=d[i];g+=d[i+1];b+=d[i+2];}const o=(y*W+X)*3;h[o]=r;h[o+1]=g;h[o+2]=b;}
for(let y=0;y<W;y++)for(let X=0;X<W;X++){let r=0,g=0,b=0;for(let k=-2;k<=2;k++){const o=(cl(y+k)*W+X)*3;r+=h[o];g+=h[o+1];b+=h[o+2];}const o=(y*W+X)*4,t=tone((r/25)|0,(g/25)|0,(b/25)|0,X,y);d[o]=t[0];d[o+1]=t[1];d[o+2]=t[2];}
x.putImageData(f,0,0);const blob=await c.convertToBlob({type:"image/jpeg",quality:0.72});postMessage({id,blob});}catch(err){postMessage({id,err:String(err)});}};`;
  try {
    abyssWork.w = new Worker(URL.createObjectURL(new Blob([src], { type: "text/javascript" })));
    abyssWork.w.onmessage = (e) => { const cb = abyssWork.wait.get(e.data.id); abyssWork.wait.delete(e.data.id); if (cb) cb(e.data); };
    abyssWork.w.onerror = () => { abyssWork.off = true; abyssWork.w = null; abyssWork.wait.forEach((cb) => cb({ err: "worker" })); abyssWork.wait.clear(); };
  } catch { abyssWork.off = true; abyssWork.w = null; }
  return abyssWork.w;
}
const abyssPending = new Map(); // raw url -> [img, ...] waiting on the worker
function stainAbyss(img) {
  if (!img || img.dataset.stained === "1") return;
  const raw = img.dataset.raw || img.src;
  if (abyssCache.has(raw)) {
    img.dataset.stained = "1";
    img.src = abyssCache.get(raw);
    return;
  }
  const wk = abyssWorker();
  if (wk && !img.dataset.inlineStain) {
    if (abyssPending.has(raw)) { abyssPending.get(raw).push(img); return; }
    abyssPending.set(raw, [img]); img.dataset.stained = "1"; // claimed: the load listener will not restart it
    createImageBitmap(img).then((bm) => new Promise((res) => { const id = ++abyssWork.seq; abyssWork.wait.set(id, res); wk.postMessage({ id, bm }, [bm]); })).catch((e) => ({ err: String(e) })).then((r) => {
      const imgs = abyssPending.get(raw) || []; abyssPending.delete(raw);
      if (r.blob) { const url = URL.createObjectURL(r.blob); abyssCache.set(raw, url); imgs.forEach((im) => { if ((im.dataset.raw || im.src) === raw) { /* tile element not reused meanwhile */ im.dataset.stained = "1"; im.src = url; } }); }
      else imgs.forEach((im) => { im.dataset.stained = ""; if (/worker/.test(r.err || "")) { im.dataset.inlineStain = "1"; stainAbyss(im); } else im.classList.add("unstained"); });
    });
    return;
  }
  const canvas = document.createElement("canvas");
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  try {
    ctx.drawImage(img, 0, 0, 256, 256);
    const frame = ctx.getImageData(0, 0, 256, 256);
    const d = frame.data;
    const blur = new Uint8ClampedArray(d.length);
    const rad = 2;
    const w = 256;
    for (let y = 0; y < 256; y += 1) {
      for (let x = 0; x < 256; x += 1) {
        let r = 0, g = 0, b = 0, n = 0;
        for (let dy = -rad; dy <= rad; dy += 1) {
          const yy = Math.min(255, Math.max(0, y + dy));
          for (let dx = -rad; dx <= rad; dx += 1) {
            const xx = Math.min(255, Math.max(0, x + dx));
            const i = (yy * w + xx) * 4;
            r += d[i]; g += d[i + 1]; b += d[i + 2]; n += 1;
          }
        }
        const o = (y * w + x) * 4;
        blur[o] = r / n; blur[o + 1] = g / n; blur[o + 2] = b / n;
      }
    }
    for (let y = 0; y < 256; y += 1) {
      for (let x = 0; x < 256; x += 1) {
        const o = (y * w + x) * 4;
        const tone = abyssTone(blur[o], blur[o + 1], blur[o + 2], x, y);
        d[o] = tone[0]; d[o + 1] = tone[1]; d[o + 2] = tone[2];
      }
    }
    ctx.putImageData(frame, 0, 0);
    const url = canvas.toDataURL("image/jpeg", 0.72);
    abyssCache.set(raw, url);
    img.dataset.stained = "1";
    img.src = url;
  } catch (error) {
    img.classList.add("unstained");
  }
}
function burst(el, tone) {
  if (!state.motion || !el) return;
  const box = el.getBoundingClientRect();
  const cx = box.left + box.width / 2;
  const cy = box.top + box.height / 2;
  const ring = document.createElement("i");
  ring.className = "ring " + (tone || "gold");
  ring.style.left = cx + "px";
  ring.style.top = cy + "px";
  document.body.appendChild(ring);
  setTimeout(() => ring.remove(), 600);
  for (let i = 0; i < 20; i += 1) {
    const mote = document.createElement("i");
    mote.className = "burst " + (tone || "gold") + (i % 4 === 0 ? " heavy" : "");
    const ang = (i / 20) * Math.PI * 2 + Math.random() * 0.3;
    const dist = 24 + Math.random() * 36;
    mote.style.left = cx + "px";
    mote.style.top = cy + "px";
    mote.style.setProperty("--dx", Math.cos(ang) * dist + "px");
    mote.style.setProperty("--dy", (Math.sin(ang) * dist + 12) + "px");
    mote.style.animationDelay = (i % 5) * 0.02 + "s";
    document.body.appendChild(mote);
    setTimeout(() => mote.remove(), 800);
  }
}
function dust(host) {
  if (!state.motion) return;
  const box = host.getBoundingClientRect();
  for (let i = 0; i < 12; i += 1) {
    const mote = document.createElement("i");
    mote.className = "dust";
    mote.style.left = (box.left + Math.random() * box.width) + "px";
    mote.style.top = (box.top + 40 + Math.random() * 80) + "px";
    mote.style.setProperty("--dx", (Math.random() * 40 - 20) + "px");
    document.body.appendChild(mote);
    setTimeout(() => mote.remove(), 1100);
  }
}


// Map tiles bundled in assets/tiles (regenerate if tiles are added).
const LOCAL_TILES = new Set(["16/12120_21209", "16/12120_21210", "16/12120_21211", "16/12120_21212", "16/12120_21213", "16/12120_21214", "16/12120_21215", "16/12121_21209", "16/12121_21210", "16/12121_21211", "16/12121_21212", "16/12121_21213", "16/12121_21214", "16/12121_21215", "16/12122_21209", "16/12122_21210", "16/12122_21211", "16/12122_21212", "16/12122_21213", "16/12122_21214", "16/12122_21215", "16/12123_21209", "16/12123_21210", "16/12123_21211", "16/12123_21212", "16/12123_21213", "16/12123_21214", "16/12123_21215", "16/12124_21209", "16/12124_21210", "16/12124_21211", "16/12124_21212", "16/12124_21213", "16/12124_21214", "16/12124_21215", "16/12125_21209", "16/12125_21210", "16/12125_21211", "16/12125_21212", "16/12125_21213", "16/12125_21214", "16/12125_21215", "16/12126_21209", "16/12126_21210", "16/12126_21211", "16/12126_21212", "16/12126_21213", "16/12126_21214", "16/12126_21215"]);
const CLASS_ALIAS = { necro: "Necromancer", necromancer: "Necromancer", sorc: "Sorcerer", sorcerer: "Sorcerer", assassin: "Assassin", sin: "Assassin", barb: "Barbarian", barbarian: "Barbarian", knight: "Holy Knight", "holy knight": "Holy Knight", "holy-knight": "Holy Knight" };
// The player's figure everywhere: a selfie blend if they made one, otherwise their own class/gender/level art.
function portrait() { return state.portrait || charArt(state.className, state.level, state.gender); }
// Third-person figure = Map Bot's class avatar (mapsprites.js): ArtBot v38+ player/<class>[_f] art, picked from the
// same className/gender. The DOM hero (shown until the 3D avatar is drawn, or when WebGL is off / in the deep view) uses
// that sprite's own views: back walking away, front walking toward, side when crossing. (It used the old pre-v38
// assets/back-*.png, a different-looking character, and the 3D avatar fell back to the shared Wanderer while loading.)
const AVATAR_SLUG = { Necromancer: "necromancer", Sorcerer: "sorcerer", Assassin: "assassin", Barbarian: "barbarian", "Holy Knight": "holy_knight" };
function playerLook() { return { cls: state.className || "", gender: state.gender === "female" ? "female" : "male" }; }
window.lcPlayerLook = playerLook; // live source of truth for mapsprites.js (the save in localStorage can lag or fail to write)
function classAvatarArt(cls, gender, view) {
  const slug = AVATAR_SLUG[cls];
  const name = !slug ? "avatar" : gender === "female" && !classAvatarArt.noF[slug] ? slug + "_f" : slug;
  // r8b: ArtBot v63 WebP (sprite.png ~430 KB -> sprite.webp ~50 KB, phone/sprite.webp ~10 KB); PNG when the WebP 404s / won't decode
  const dir = `assets/sprites/player/${name}/views/${view || "back"}/`, webp = dir + (classAvatarArt.phone() ? "phone/" : "") + "sprite.webp";
  // integrate-v63: full-path template for the PNG fallback (a bare "sprite.png" literal makes deploy_refcheck demand sprite.png in every loaded dir: lords/hordes)
  return classAvatarArt.noWebp[webp] ? `assets/sprites/player/${name}/views/${view || "back"}/sprite.png` : webp;
}
classAvatarArt.noF = {}; classAvatarArt.noWebp = {};
classAvatarArt.phone = () => { if (classAvatarArt.ph == null) { try { classAvatarArt.ph = matchMedia("(pointer: coarse)").matches && Math.min(screen.width, screen.height) <= 820; } catch { classAvatarArt.ph = false; } } return classAvatarArt.ph; };
function charArt(cls, level, gender) {
  // Pick the highest art tier the level has reached; every key in the map is a real file (10..80, 100 = top art).
  const pick = Math.max(10, Number(level) || 0);
  const female = gender === "female";
  const map = female ? {
    Necromancer: { 10: "assets/char-necro-f-10.png", 20: "assets/char-necro-f-20.png", 30: "assets/char-necro-f-30.png", 40: "assets/char-necro-f-40.png", 50: "assets/char-necro-f-50.png", 60: "assets/char-necro-f-60.png", 70: "assets/char-necro-f-70.png", 80: "assets/char-necro-f-80.png", 100: "assets/char-necro-f.png" },
    Sorcerer: { 10: "assets/char-sorc-f-10.png", 30: "assets/char-sorc-f-30.png", 40: "assets/char-sorc-f-40.png", 50: "assets/char-sorc-f-50.png", 60: "assets/char-sorc-f-60.png", 100: "assets/char-sorc-f.png" },
    Assassin: { 10: "assets/char-assassin-f-10.png", 30: "assets/char-assassin-f-30.png", 40: "assets/char-assassin-f-40.png", 50: "assets/char-assassin-f-50.png", 100: "assets/char-assassin-f.png" },
    Barbarian: { 10: "assets/char-barb-f-10.png", 30: "assets/char-barb-f-30.png", 40: "assets/char-barb-f-40.png", 50: "assets/char-barb-f-50.png", 100: "assets/char-barb-f.png" },
    "Holy Knight": { 10: "assets/char-knight-f-10.png", 30: "assets/char-knight-f-30.png", 40: "assets/char-knight-f-40.png", 50: "assets/char-knight-f-50.png", 100: "assets/char-knight-f.png" }
  } : {
    Necromancer: { 10: "assets/char-necro-10.png", 20: "assets/char-necro-20.png", 40: "assets/char-necro-40.png", 50: "assets/char-necro-50.png", 60: "assets/char-necro-60.png", 70: "assets/char-necro-70.png", 80: "assets/char-necro-80.png", 100: "assets/char-necro.png" },
    Sorcerer: { 10: "assets/char-sorc-10.png", 30: "assets/char-sorc-30.png", 40: "assets/char-sorc-40.png", 50: "assets/char-sorc-50.png", 60: "assets/char-sorc-60.png", 100: "assets/char-sorc.png" },
    Assassin: { 10: "assets/char-assassin-10.png", 30: "assets/char-assassin-30.png", 40: "assets/char-assassin-40.png", 50: "assets/char-assassin-50.png", 100: "assets/char-assassin.png" },
    Barbarian: { 10: "assets/char-barb-10.png", 30: "assets/char-barb-30.png", 40: "assets/char-barb-40.png", 50: "assets/char-barb-50.png", 100: "assets/char-barb.png" },
    "Holy Knight": { 10: "assets/char-knight-10.png", 30: "assets/char-knight-30.png", 40: "assets/char-knight-40.png", 50: "assets/char-knight-50.png", 100: "assets/char-knight.png" }
  };
  const set = map[cls] || map[CLASS_ALIAS[String(cls || "").toLowerCase()]] || map.Necromancer;
  const keys = Object.keys(set).map(Number).sort((a, b) => a - b);
  const best = keys.filter((k) => k <= pick).pop() || keys[0];
  return set[best];
}

function spread(items, minPx) {
  // Spring-electric: every icon repels every other; a soft spring holds each near its true place.
  const k = minPx;
  const steps = 12;
  const out = items.map((item) => Object.assign({}, item, { ox: item.x, oy: item.y }));
  for (let step = 0; step < steps; step++) {
    const force = out.map(() => ({ x: 0, y: 0 }));
    for (let i = 0; i < out.length; i++) {
      for (let j = i + 1; j < out.length; j++) {
        const dx = out[i].x - out[j].x;
        const dy = out[i].y - out[j].y;
        const d = Math.hypot(dx, dy) || 1;
        // Electric repulsion (falls with distance)
        if (d < k * 2.2) {
          const rep = (k * k) / d * 0.08;
          force[i].x += (dx / d) * rep;
          force[i].y += (dy / d) * rep;
          force[j].x -= (dx / d) * rep;
          force[j].y -= (dy / d) * rep;
        }
      }
      // Soft spring back to true place so icons do not drift far
      const sx = out[i].ox - out[i].x;
      const sy = out[i].oy - out[i].y;
      force[i].x += sx * 0.12;
      force[i].y += sy * 0.12;
    }
    for (let i = 0; i < out.length; i++) {
      out[i].x += force[i].x;
      out[i].y += force[i].y;
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// Map engine: Pokémon GO-style live map.
// - One "plane" holds tiles, the geo-anchored overlay and every map mark, in world
//   pixels relative to an anchor. Panning/following only changes a transform.
// - The player position (geo.pos) is driven by GPS (watchPosition), by taps in free
//   mode (no GPS) or by the dev simulator. The camera follows geo.pos.
// - Zoom >= Z3D tilts the plane (CSS 3D perspective) into a third-person view
//   behind the character, rotated to the heading (compass or walking direction).
// ---------------------------------------------------------------------------
// Chase camera: from Z3D up the camera drops lower behind the player (pitch rises toward the horizon) and
// the world scale (--u) grows per step; tiles stop at z19 and are upscaled beyond it.
const ZMIN = 13, ZMAX = 21, Z3D = 18, TILEZ = 19, PITCH3D = 64, PERSP = 600, LASTFIX = "lifecraft.lastFix";
const geo = {
  gps: null, pos: null, walk: null, target: null, watch: null, denied: false, waiting: false,
  heading: 0, compass: null, bearing: 0, manualBearing: null, pitch: 0,
  anchor: null, tileKey: "", raf: 0, keys: {}, lastCheck: 0, seeded: false, note: ""
};
function geoMode() { return DEV ? "sim" : geo.gps ? "gps" : "free"; }
function stand() { return geo.pos || HERE; }
function loadLastFix() { try { const f = JSON.parse(localStorage.getItem(LASTFIX) || "null"); return f && isFinite(f.lat) && isFinite(f.lng) ? f : null; } catch { return null; } }
function bearingTo(a, b) {
  const y = Math.sin((b.lng - a.lng) * Math.PI / 180) * Math.cos(b.lat * Math.PI / 180);
  const x = Math.cos(a.lat * Math.PI / 180) * Math.sin(b.lat * Math.PI / 180) - Math.sin(a.lat * Math.PI / 180) * Math.cos(b.lat * Math.PI / 180) * Math.cos((b.lng - a.lng) * Math.PI / 180);
  return (Math.atan2(y, x) * 180 / Math.PI + 360) % 360;
}
// Field content (cottages, caches, hordes, life, NPCs) is laid out as offsets around
// a centre. When the player's real area is far away, re-centre it on them.
const FIELD_BASE = { lat: HERE.lat, lng: HERE.lng };
function reseedField(center) {
  const move = (item) => {
    if (item._e == null) { item._e = (item.lng - FIELD_BASE.lng) * 111320 * Math.cos(FIELD_BASE.lat * Math.PI / 180); item._n = (item.lat - FIELD_BASE.lat) * 111320; }
    const p = shift(center.lat, center.lng, item._e, item._n);
    item.lat = p.lat; item.lng = p.lng;
  };
  [...FIELD.houses, ...FIELD.caches, ...FIELD.hordes, ...(FIELD.life || []), ...NPCS].filter((item) => !item.spawn).forEach(move); // world spawns are absolute
  geo.seeded = true;
}
function maybeReseed(fix) {
  const c = geo.fieldCenter || FIELD_BASE;
  if (meters(c, fix) > 1500) { reseedField(fix); geo.fieldCenter = { lat: fix.lat, lng: fix.lng }; }
}
// ---------------------------------------------------------------------------
// World spawns (Lily): hordes, treasure chests and rare loot caches anywhere the player goes.
// Deterministic per ~250 m grid cell + a 3-hour window, so they stay put while you walk and refresh
// over time. Placement only on walkable ground via LifeCraftMap (mapwalk.js); a cell whose point
// can't be found yet (null) is retried on the next sync. The map modules only render FIELD.
// ---------------------------------------------------------------------------
const SPAWN = {
  on: true,
  cellM: 250,                 // grid cell size (metres)
  windowMs: 3 * 3600 * 1000,  // spawns refresh every 3 h
  ring: 2,                    // cells around the player's cell kept live (5x5 ≈ ±625 m)
  dropM: 900,                 // forget spawns this far away
  hordes: [1, 0.6],           // per cell: 1 + 60% chance of a second (~6-8 within 300 m)
  chests: [1, 0.5],           // per cell: 1 + 50% chance of a second
  cacheChance: 0.22,          // loot cache: about 1 per 4-5 cells
  revealM: 40,                // loot caches only show within this distance
  placeR: 125,                // sample radius around the cell centre
  minGap: 35,                 // metres between spawns in a cell
  safeAddM: 45,               // never pop a horde in closer than this (no ambush on load)
  noDataMs: 6000,             // with no real map data after this, place anyway
  cellWaitMs: 60000,          // a point's own z15 OSM cell must be loaded before it is used (QA nov19: dev3 put 6/79 spawns inside houses while their cells loaded); after this, place anyway
  syncMs: 2000
};
const spawnState = { placed: new Map(), revealed: new Set(), boot: Date.now(), timer: 0, base: null, cfgCount: null };
function spawnWindow(t) { return Math.floor((t || Date.now()) / SPAWN.windowMs); }
function spawnHash(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
function spawnRng(key) { let a = spawnHash(key); return function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function spawnCellOf(p) {
  const M = SPAWN.cellM, cy = Math.floor(p.lat * 111320 / M), rowLat = (cy + 0.5) * M / 111320;
  const kx = 111320 * Math.cos(rowLat * Math.PI / 180), cx = Math.floor(p.lng * kx / M);
  return { cx, cy, kx, center: { lat: rowLat, lng: (cx + 0.5) * M / kx } };
}
function spawnCellsAround(p) {
  const out = [], c = spawnCellOf(p);
  for (let dy = -SPAWN.ring; dy <= SPAWN.ring; dy++) {
    const cy = c.cy + dy, rowLat = (cy + 0.5) * SPAWN.cellM / 111320, kx = 111320 * Math.cos(rowLat * Math.PI / 180);
    const cx0 = Math.floor(p.lng * kx / SPAWN.cellM);
    for (let dx = -SPAWN.ring; dx <= SPAWN.ring; dx++) { const cx = cx0 + dx; out.push({ cx, cy, center: { lat: rowLat, lng: (cx + 0.5) * SPAWN.cellM / kx } }); }
  }
  return out;
}
function spawnUsed(id) { return !!(state.spawnsUsed && state.spawnsUsed[id] != null); }
function markSpawnUsed(id) {
  const w = spawnWindow();
  state.spawnsUsed = state.spawnsUsed || {};
  Object.keys(state.spawnsUsed).forEach((k) => { if (state.spawnsUsed[k] < w - 1) delete state.spawnsUsed[k]; }); // prune old windows
  state.spawnsUsed[id] = w;
}
function spawnMapReady() {
  const M = window.LifeCraftMap;
  if (!M || typeof M.randomWalkablePoint !== "function") return false;
  return !!M.dataReady || Date.now() - spawnState.boot > SPAWN.noDataMs;
}
// QA nov19: isWalkable() is true wherever OSM hasn't loaded yet, so a point in a cell that is still loading could land in a
// house (re-planned later by revalidateSpawns, but visible for a while). Only use points whose own cell has data (real or the
// synthetic placeholder after a failed fetch); null -> planCell retries on the next sync with the same seed, so results are unchanged.
function spawnCellReady(p) {
  try {
    if (typeof realm === "undefined" || typeof realmCellOf !== "function" || Date.now() - spawnState.boot > SPAWN.cellWaitMs) return true;
    const k = realmCellOf(+p.lat, +p.lng).join("/"), c = realm.cells.get(k) || (typeof realmLoadCell === "function" ? realmLoadCell(k) : null);
    return !!(c && c.status === "ok");
  } catch { return true; }
}
function spawnWalk(p) { const M = window.LifeCraftMap; try { return !M || typeof M.isWalkable !== "function" || M.isWalkable(p.lat, p.lng) !== false; } catch { return true; } }
// One cell's spawns for a window. Returns null if any point couldn't be placed (retry later).
function planCell(cell, w) {
  const M = window.LifeCraftMap, key = cell.cx + "_" + cell.cy + "_" + w, rnd = spawnRng("lc:" + key);
  const out = [], pts = [];
  const far = (p) => pts.every((q) => meters(p, q) >= SPAWN.minGap);
  const point = () => {
    for (let t = 0; t < 6; t++) {
      let p = null; try { p = M.randomWalkablePoint(cell.center, 0, SPAWN.placeR, rnd); } catch {}
      if (p && isFinite(p.lat) && !spawnCellReady(p)) return null; // its OSM cell is still loading: retry this cell later
      if (p && isFinite(p.lat) && far(p)) { pts.push(p); return { lat: +p.lat, lng: +p.lng }; }
    }
    return null;
  };
  const C = typeof HORDE_CONFIG !== "undefined" ? HORDE_CONFIG : null;
  const kinds = (C && C.kinds) || [{ kind: "ash", name: "Ash Walkers", img: "assets/horde-ash.png" }];
  const nH = SPAWN.hordes[0] + (rnd() < SPAWN.hordes[1] ? 1 : 0);
  for (let i = 0; i < nH; i++) {
    const k = kinds[Math.floor(rnd() * kinds.length)], off = C ? C.levelOffsets[Math.floor(rnd() * C.levelOffsets.length)] : 0;
    const fig = C ? C.figures[0] + Math.floor(rnd() * (C.figures[1] - C.figures[0] + 1)) : 4;
    const p = point(); if (!p) return null;
    const mix = rnd(), dir = rnd() < 0.5 ? -1 : 1; // band roll (8-band roster in battle.js), applied at the player's level
    out.push({ type: "horde", id: "sh-" + key + "-" + i, kind: k.kind, base: k.name, off, count: fig, img: k.img, mix, dir, ...p });
  }
  const names = ["Sealed coffer", "Ash chest", "Iron cache", "Rune box", "Night coffer", "Way chest", "Moss trunk", "Bone casket"];
  const nC = SPAWN.chests[0] + (rnd() < SPAWN.chests[1] ? 1 : 0);
  for (let i = 0; i < nC; i++) { const name = names[Math.floor(rnd() * names.length)]; const p = point(); if (!p) return null; out.push({ type: "chest", id: "sc-" + key + "-" + i, name, ...p }); }
  if (rnd() < SPAWN.cacheChance) {
    // Tucked away: prefer park edges and footpaths, then sidewalks, then any walkable point.
    let edges = []; try { edges = (M.edgePoints && M.edgePoints(cell.center.lat, cell.center.lng, SPAWN.placeR, 12)) || []; } catch {}
    const tucked = edges.filter((e) => e.kind === "park" || e.kind === "path"), pool = tucked.length ? tucked : edges;
    const pick = rnd();
    let p = pool.length ? pool[Math.floor(pick * pool.length)] : null;
    if (p && !far(p)) p = pool[Math.floor(((pick + 0.5) % 1) * pool.length)];
    if (p && !spawnCellReady(p)) return null;
    p = p && far(p) ? { lat: +p.lat, lng: +p.lng } : point();
    if (!p) return null;
    out.push({ type: "cache", id: "sl-" + key, name: "Hidden loot cache", tucked: !!tucked.length, ...p });
  }
  return out;
}
// New-player ramp (levels 1-5): hordes near where the session started roll player-1..player+1; only farther out
// (>= rampNearM) can they reach +2, and the full spread (up to +4) only past rampFarM. The raw roll is re-mapped,
// not re-drawn, so each spawn stays deterministic per cell/window and the mix stays random.
const SPAWN_RAMP = { maxLevel: 5, nearM: 250, farM: 450 };
function rampOffset(off, d, L) {
  if (L > SPAWN_RAMP.maxLevel || d >= SPAWN_RAMP.farM) return off;
  if (d >= SPAWN_RAMP.nearM) return off > 2 ? off - 2 : off;          // middle ring: -3..+2
  return off < -1 ? -1 : off > 1 ? [1, -1, 0][(off - 2) % 3] : off; // near: -1..+1 (2->+1, 3->-1, 4->0)
}
function spawnHordeObj(s) {
  const L = state.level || 1;
  if (!spawnState.anchor) { const p = stand(); spawnState.anchor = { lat: p.lat, lng: p.lng }; }
  const level = Math.max(1, L + rampOffset(s.off || 0, meters(spawnState.anchor, s), L));
  let kind = s.kind, base = s.base, img = s.img, band;
  try {
    const C = HORDE_CONFIG;
    if (C.bands && typeof bandFor === "function" && typeof HORDE_ROSTER !== "undefined") {
      const b = bandFor(level), bi = C.bands.indexOf(b);
      const pick = s.mix < (C.bandMix || 0) ? C.bands[Math.max(0, Math.min(C.bands.length - 1, bi + s.dir))] : b;
      const R = HORDE_ROSTER[pick.horde];
      if (R) { kind = pick.horde; base = R.name; img = R.img; band = b.band; }
    }
  } catch {}
  return { id: s.id, spawn: true, kind, hordeId: kind, band, base, name: base + " · Lvl " + level, level, count: s.count, img, lat: s.lat, lng: s.lng };
}
function syncSpawns(force) {
  if (!SPAWN.on || typeof FIELD === "undefined" || !spawnMapReady()) return false;
  const me = stand(), w = spawnWindow();
  const want = [];
  let plannedNew = 0, morePlans = false;
  spawnCellsAround(me).forEach((cell) => {
    const key = cell.cx + "_" + cell.cy + "_" + w;
    let plan = spawnState.placed.get(key);
    if (!plan) {
      // Planning a cell walks the street graph. One new cell per idle pass, unless the caller asked for the lot (tests).
      if (!force && plannedNew >= 1) { morePlans = true; return; }
      plan = planCell(cell, w); if (!plan) return; spawnState.placed.set(key, plan); plannedNew++;
    }
    plan.forEach((s) => { if (!spawnUsed(s.id) && meters(me, s) <= SPAWN.dropM) want.push(s); });
  });
  if (morePlans && !spawnState.more) {
    spawnState.more = true;
    const again = () => { spawnState.more = false; if (!document.hidden) syncSpawns(); };
    if (window.requestIdleCallback) requestIdleCallback(again, { timeout: 700 }); else setTimeout(again, 40);
  }
  // forget plans of old windows / far cells
  spawnState.placed.forEach((plan, key) => { if (+key.split("_")[2] !== w || (plan[0] && meters(me, plan[0]) > SPAWN.dropM * 2)) spawnState.placed.delete(key); });
  let changed = false;
  const wantIds = new Set(want.map((s) => s.id));
  const inBattle = typeof battle !== "undefined" && battle ? battle.id : "";
  for (let i = FIELD.hordes.length - 1; i >= 0; i--) { const h = FIELD.hordes[i]; if (h.spawn && !wantIds.has(h.id) && h.id !== inBattle) { FIELD.hordes.splice(i, 1); changed = true; } }
  for (let i = FIELD.caches.length - 1; i >= 0; i--) { const c = FIELD.caches[i]; if (c.spawn && !c.tour && !wantIds.has(c.id)) { FIELD.caches.splice(i, 1); changed = true; } }
  // Tour: "press the glowing coffer" needs one close by; a practice chest ~25 m off until the tour ends.
  const tourAt = FIELD.caches.findIndex((c) => c.tour);
  if (!state.toured) {
    const tc = FIELD.caches[tourAt];
    if (!tc || meters(me, tc) > 60) {
      let p = null; try { p = window.LifeCraftMap.randomWalkablePoint(me, 15, 35); } catch {}
      if (p) { if (tc) FIELD.caches.splice(tourAt, 1); FIELD.caches.unshift({ id: "tour-chest", spawn: true, tour: true, name: "Practice coffer", lat: +p.lat, lng: +p.lng }); changed = true; }
    }
  } else if (tourAt >= 0) { FIELD.caches.splice(tourAt, 1); changed = true; }
  const have = new Map([...FIELD.hordes, ...FIELD.caches].map((x) => [x.id, x]));
  want.forEach((s) => {
    const cur = have.get(s.id);
    if (cur) { if (cur.id !== inBattle && (cur.lat !== s.lat || cur.lng !== s.lng)) {
        if (s.type === "horde" && meters(me, s) < SPAWN.safeAddM) { const i = FIELD.hordes.indexOf(cur); if (i >= 0) FIELD.hordes.splice(i, 1); } // never jump a horde next to the player
        else if (s.type === "horde" && FIELD.hordes.some((h) => h !== cur && meters(h, s) < ((typeof HORDE_CONFIG !== "undefined" && HORDE_CONFIG.minGap) || 70))) { const i = FIELD.hordes.indexOf(cur); if (i >= 0) FIELD.hordes.splice(i, 1); } // keep the 70 m gap
        else { cur.lat = s.lat; cur.lng = s.lng; }
        changed = true; } return; } // re-planned cell
    if (s.type === "horde") {
      if (meters(me, s) < SPAWN.safeAddM) return;
      // HORDE_CONFIG.minGap (70 m) between hordes, across cells too: two 30 m gates must never overlap.
      const gap = (typeof HORDE_CONFIG !== "undefined" && HORDE_CONFIG.minGap) || 70;
      if (FIELD.hordes.some((h) => meters(h, s) < gap)) return;
      FIELD.hordes.push(spawnHordeObj(s));
    }
    else FIELD.caches.push({ id: s.id, spawn: true, loot: s.type === "cache", hidden: s.type === "cache", tucked: s.tucked, name: s.name, lat: s.lat, lng: s.lng });
    changed = true;
  });
  // Loot caches reveal within ~40 m (sound gated by the sound option in sound.js).
  FIELD.caches.forEach((c) => {
    if (!c.loot || spawnState.revealed.has(c.id) || meters(me, c) > SPAWN.revealM) return;
    spawnState.revealed.add(c.id); changed = true;
    if (state.sound !== false && window.LifeCraftSound) try { LifeCraftSound.play("cache-reveal"); } catch {}
    if (typeof toast === "function") toast("A hidden loot cache glints nearby.");
  });
  if ((changed || force) && typeof paintWorld === "function" && document.getElementById("world")) try { paintWorld(); } catch {}
  return changed;
}
function spawnVisible(c) { return !c.loot || spawnState.revealed.has(c.id) || meters(stand(), c) <= SPAWN.revealM; }
// When map data changes, re-plan cells whose placed points turned out unwalkable (not the horde in battle).
function revalidateSpawns() {
  if (!SPAWN.on) return 0;
  let n = 0; const inBattle = typeof battle !== "undefined" && battle ? battle.id : "";
  spawnState.placed.forEach((plan, key) => { if (plan.some((s) => s.id !== inBattle && !spawnWalk(s))) { spawnState.placed.delete(key); n++; } });
  syncSpawns(n > 0);
  return n;
}
function startSpawns() {
  try { if (sessionStorage.getItem("lifecraft.spawnsOff") === "1") SPAWN.on = false; } catch {} // set by off() (engine tests)
  if (!SPAWN.on || spawnState.timer || typeof FIELD === "undefined") return;
  if (!spawnState.base) spawnState.base = FIELD.caches.slice();
  FIELD.caches.length = 0; // the fixed demo caches give way to world spawns
  if (typeof HORDE_CONFIG !== "undefined") { if (spawnState.cfgCount == null) spawnState.cfgCount = HORDE_CONFIG.count; HORDE_CONFIG.count = 0; FIELD.hordes.splice(0, FIELD.hordes.length, ...FIELD.hordes.filter((h) => h.spawn)); }
  spawnState.timer = setInterval(() => { if (!document.hidden) syncSpawns(); }, SPAWN.syncMs);
  syncSpawns();
}
function stopSpawns() {
  SPAWN.on = false; try { sessionStorage.setItem("lifecraft.spawnsOff", "1"); } catch {} clearInterval(spawnState.timer); spawnState.timer = 0;
  if (typeof FIELD !== "undefined") {
    FIELD.hordes.splice(0, FIELD.hordes.length, ...FIELD.hordes.filter((h) => !h.spawn));
    FIELD.caches.splice(0, FIELD.caches.length, ...FIELD.caches.filter((c) => !c.spawn), ...(spawnState.base || []));
  }
  if (typeof HORDE_CONFIG !== "undefined" && spawnState.cfgCount != null) HORDE_CONFIG.count = spawnState.cfgCount;
  if (typeof topUpHordes === "function" && typeof initHordes === "function" && initHordes.done) try { topUpHordes(true); } catch {} // battle.js refills its own field
}
// Lily perf: realm-fetch mapdata events (detail.cell) coalesce into one idle-time pass (see battle.js lcCoalesce); others run at once.
const revalidateSpawnsSoon = (() => { let t = 0; return () => { if (t) return; t = setTimeout(() => { const run = () => { t = 0; revalidateSpawns(); }; window.requestIdleCallback ? requestIdleCallback(run, { timeout: 1200 }) : run(); }, 400); }; })();
window.addEventListener("lifecraft:mapdata", (e) => (e && e.detail && e.detail.cell ? revalidateSpawnsSoon() : revalidateSpawns()));
// battle.js hooks: a won spawned horde stays gone for its window; spawned hordes never wander or get
// randomly re-placed (their spot is the cell's); everything else falls through to battle.js unchanged.
if (typeof respawnHorde === "function") {
  const baseRespawn = respawnHorde;
  respawnHorde = function (id) {
    const h = FIELD.hordes.find((x) => x.id === id);
    if (h && h.spawn) { if (!spawnWalk(h)) { revalidateSpawns(); } return h; }
    return baseRespawn(id);
  };
}
if (typeof winBattle === "function") {
  const baseWin = winBattle;
  winBattle = function () {
    const id = typeof battle !== "undefined" && battle ? battle.id : "";
    const h = FIELD.hordes.find((x) => x.id === id);
    if (h && h.spawn) { markSpawnUsed(id); }
    const r = baseWin.apply(this, arguments);
    if (h && h.spawn) { const i = FIELD.hordes.indexOf(h); if (i >= 0) FIELD.hordes.splice(i, 1); save(); if (typeof paintWorld === "function") try { paintWorld(); } catch {} }
    return r;
  };
}
window.LifeCraftSpawns = { SPAWN, state: spawnState, cellReady: spawnCellReady, sync: syncSpawns, start: startSpawns, off: stopSpawns, planCell, cellOf: spawnCellOf, cellsAround: spawnCellsAround, window: spawnWindow, used: spawnUsed, revalidate: revalidateSpawns, visible: spawnVisible };
document.addEventListener("DOMContentLoaded", () => setTimeout(startSpawns, 0));
function geoInit() {
  const last = loadLastFix();
  const start = last || { lat: HERE.lat, lng: HERE.lng };
  if (last) { maybeReseed(last); HERE.lat = last.lat; HERE.lng = last.lng; HERE.label = "Last known spot"; }
  geo.pos = { lat: start.lat, lng: start.lng };
  geo.note = last ? "Last known spot. Allow location to follow you live." : "Mill Woods. Allow location to follow you live, or tap the map to walk.";
  // Resume live following without a prompt when it was granted before.
  const granted = state.sensors && state.sensors.place === "granted";
  if (granted) startGps();
  else if (navigator.permissions && navigator.permissions.query) {
    navigator.permissions.query({ name: "geolocation" }).then((p) => { if (p.state === "granted" || (p.state === "prompt" && state.toured && !DEV)) startGps(); }).catch(() => {});
  }
  window.addEventListener("keydown", (e) => {
    if (e.target.closest("input, textarea, select")) return; // arrow/WASD walking is for every player (was ?dev=1 only)
    const k = { ArrowUp: "n", ArrowDown: "s", ArrowLeft: "w", ArrowRight: "e", w: "n", s: "s", a: "w", d: "e", W: "n", S: "s", A: "w", D: "e" }[e.key];
    if (!k || !document.getElementById("modal").hidden) return;
    e.preventDefault(); geo.keys[k] = true; geoKick();
  });
  window.addEventListener("keyup", (e) => {
    const k = { ArrowUp: "n", ArrowDown: "s", ArrowLeft: "w", ArrowRight: "e", w: "n", s: "s", a: "w", d: "e", W: "n", S: "s", A: "w", D: "e" }[e.key];
    if (k) delete geo.keys[k];
  });
  window.addEventListener("resize", () => { geo.tileKey = ""; applyCamera(); });
}
function startGps() {
  if (!navigator.geolocation) { geo.note = "This browser has no location. Tap the map to walk."; paintNote(); return; }
  if (geo.watch != null) return;
  geo.waiting = true; geo.note = "Finding you…"; paintNote();
  geo.watch = navigator.geolocation.watchPosition(onFix, onFixError, { enableHighAccuracy: true, maximumAge: 2000, timeout: 20000 });
}
function onFix(pos) {
  const fix = { lat: pos.coords.latitude, lng: pos.coords.longitude, acc: Math.round(pos.coords.accuracy || 0) };
  const first = !geo.gps;
  geo.gps = fix; geo.denied = false; geo.waiting = false;
  try { localStorage.setItem(LASTFIX, JSON.stringify({ lat: fix.lat, lng: fix.lng, t: Date.now() })); } catch {}
  if (state.sensors && state.sensors.place !== "granted") { state.sensors.place = "granted"; save(); }
  HERE.lat = fix.lat; HERE.lng = fix.lng; HERE.label = "Your location"; HERE.accuracy = fix.acc;
  const before = geo.fieldCenter;
  maybeReseed(fix);
  if (pos.coords.heading != null && isFinite(pos.coords.heading) && (pos.coords.speed || 0) > 0.6) geo.heading = pos.coords.heading;
  const now = performance.now(), gap = geo.lastFixAt ? now - geo.lastFixAt : 1000; geo.lastFixAt = now;
  // GPS jitter: a fix that moved less than max(2.5 m, 35% of its accuracy) while no walk is under way is noise.
  // Measured against the last fix that moved the figure (not the figure itself), so a pad / tap / key walk is not
  // snapped back by a fix from the spot you are still standing on; walking for real still moves you.
  const ref = geo.realFix || stand();
  const jitter = !first && !(geo.walk && geo.walk.gps) && meters(ref, fix) < Math.max(2.5, (fix.acc || 0) * 0.35);
  if (!jitter) geo.realFix = { lat: fix.lat, lng: fix.lng };
  if (!jitter && (geoMode() === "gps" || (first && geoMode() === "sim"))) {
    const far = meters(stand(), fix) > 400;
    // Smooth walking: glide to each fix over the time the next one usually takes (no stop-start between fixes).
    walkTo(fix, { dur: far || first ? 0 : Math.max(350, Math.min(2500, gap * 1.05)), fromGps: true });
    if (first) world.follow = true;
  }
  if (geo.target && meters(stand(), geo.target) < 15) geo.target = null;
  geo.note = "Live GPS · within " + fix.acc + " m";
  if (geo.fieldCenter !== before) paintWorld(); else paintNote();
  const note = document.querySelector("[data-fix]");
  if (note) note.textContent = "Fix within " + fix.acc + " m. The map is the ground under the scrolls.";
}
function onFixError(err) {
  geo.waiting = false;
  if (err && err.code === 1) {
    geo.denied = true; geo.gps = null;
    if (geo.watch != null && navigator.geolocation) navigator.geolocation.clearWatch(geo.watch);
    geo.watch = null;
    geo.note = (loadLastFix() ? "Location is off. You stand at your last known spot." : "Location is off. You stand in Mill Woods.") + " Tap the map to walk. Nothing is lost.";
  } else if (!geo.gps) {
    geo.note = "No GPS fix yet. Showing " + (loadLastFix() ? "your last known spot" : "Mill Woods") + ". Tap the map to walk.";
  }
  paintNote();
}
function walkTo(dest, opts) {
  opts = opts || {};
  const from = stand();
  const d = meters(from, dest);
  // GPS fixes wander by several metres while standing still: only a real move (> 6 m or half the accuracy) turns the camera.
  if (d > (opts.fromGps ? Math.max(6, ((geo.gps && geo.gps.acc) || 0) * 0.5) : 2)) geo.moveHeading = bearingTo(from, dest);
  const dur = opts.dur != null ? opts.dur : Math.min(4000, Math.max(260, d / 32 * 1000));
  if (!dur) { geo.pos = { lat: dest.lat, lng: dest.lng }; geo.walk = null; }
  else geo.walk = { from: { ...from }, to: { lat: dest.lat, lng: dest.lng }, t0: performance.now(), dur, gps: !!opts.fromGps };
  geoKick();
}
function stepSim(dt) {
  const k = geo.keys; const v = 22 * dt / 1000; // ~22 m/s while a key is held
  let e = (k.e ? 1 : 0) - (k.w ? 1 : 0), n = (k.n ? 1 : 0) - (k.s ? 1 : 0);
  if (!e && !n) return false;
  // In the tilted view the keys move relative to the view direction.
  const b = (geo.third ? -geo.bearing : 0) * Math.PI / 180;
  const ee = e * Math.cos(b) + n * Math.sin(b), nn = -e * Math.sin(b) + n * Math.cos(b);
  const p = stand();
  geo.pos = shift(p.lat, p.lng, ee * v, nn * v);
  geo.walk = null;
  geo.moveHeading = (Math.atan2(ee, nn) * 180 / Math.PI + 360) % 360;
  return true;
}
// Projection zoom. Flat view: the integer map zoom. Close 3D view: a fractional zoom chosen so the plane
// is life size (1 m on the ground = --u px at the player), so real footprints, NPCs and the hero share one scale.
function shareFor(z) { return z >= Z3D ? 0.24 + 0.06 * (z - Z3D) : 0.24 * 2 ** (z - Z3D); }
// r10 load pass (Map Bot): #world's size is cached (ResizeObserver + window resize) instead of reading clientWidth/Height
// on every zp() / camera() call. Those reads ran after DOM writes (sprites, labels, quest beacons) and forced a
// synchronous layout each time: ~350 ms of main thread on a 4x-throttled phone before the map was playable.
const WSZ = { el: null, W: 0, H: 0, ro: null };
function worldSize() {
  const el = document.getElementById("world");
  if (!el) return WSZ;
  if (el === WSZ.el && WSZ.ro && !(WSZ.W && WSZ.H)) { WSZ.W = el.clientWidth; WSZ.H = el.clientHeight; } // hidden until now: read it, as before
  else if (el !== WSZ.el || !WSZ.ro) {
    WSZ.el = el; WSZ.W = el.clientWidth; WSZ.H = el.clientHeight;
    if (window.ResizeObserver) {
      if (WSZ.ro) WSZ.ro.disconnect();
      WSZ.ro = new ResizeObserver(() => {
        if (!WSZ.el) return; const w = WSZ.el.clientWidth, h = WSZ.el.clientHeight; if (w === WSZ.W && h === WSZ.H) return;
        WSZ.W = w; WSZ.H = h; requestAnimationFrame(() => { try { if (document.getElementById("world")) applyCamera(); } catch (e) {} }); // repaint at the new size
      });
      WSZ.ro.observe(el);
    } else WSZ.el = null; // no ResizeObserver: read every time (old behaviour)
  }
  return WSZ;
}
window.addEventListener("resize", () => { WSZ.el = null; });
function zp() {
  if (!geo.third) return world.zoom;
  const H = worldSize().H || 800;
  const u = shareFor(world.zoom) * H / 1.8;
  return Math.round(Math.log2(u * 156543.03392 * Math.cos(HERE.lat * Math.PI / 180)) * 1000) / 1000;
}
function pitchFor(z) { return Math.min(73, PITCH3D + 3 * (z - Z3D)); }
function chaseHeading() { return geo.manualBearing != null ? geo.manualBearing : (geo.compass != null ? geo.compass : (geo.heading != null ? geo.heading : (geo.moveHeading || 0))); }
// Ambient 3D life (hordes idling, ravens, battle stage, chest reveals) keeps drawing while the camera rests, capped at
// ~30 fps for phones. Separate from geo.raf so "camera settled" (!geo.raf) still means what it did.
function fxAmbient() {
  if (geo.amb || geo.raf) return;
  if (!(gl3d.full && window.__lcFxApi && __lcFxApi.animating && __lcFxApi.animating()) || document.hidden) return;
  geo.amb = setTimeout(() => requestAnimationFrame(() => { geo.amb = 0; if (geo.raf) return; try { applyCamera(); } catch {} fxAmbient(); }), 30);
}
// Haunt scheduler heartbeat: one frame a second while the 3D view rests (cheap), so haunts can start.
setInterval(() => { try { if (gl3d.full && !geo.raf && !geo.amb && !document.hidden) { applyCamera(); fxAmbient(); } } catch {} }, 1000);
// Battle grace: after a battle screen closes (leave, defeat, win), no new horde gate opens until ~20 s have passed
// or the player has moved 40 m from where it closed, whichever comes first.
const BATTLE_GRACE = { ms: 20000, m: 40, pending: false, t: 0, pos: null };
function battleGrace() {
  const G = BATTLE_GRACE, m = document.getElementById("modal"), open = !!(m && !m.hidden);
  if (typeof battle !== "undefined" && battle) { G.pending = true; return true; }
  if (G.pending) { if (open) return true; G.pending = false; G.t = performance.now(); const p = stand(); G.pos = { lat: p.lat, lng: p.lng }; }
  if (!G.t) return false;
  if (performance.now() - G.t >= G.ms || meters(stand(), G.pos) >= G.m) { G.t = 0; return false; }
  return true;
}
setInterval(() => { try { battleGrace(); } catch {} }, 500); // start the clock when the screen closes, even while idle
function checkHordeGraced() { if (battleGrace()) return; checkHorde(); if (typeof battle !== "undefined" && battle) BATTLE_GRACE.pending = true; }
function geoKick() { if (!geo.raf) { geo.last = performance.now(); geo.raf = requestAnimationFrame(geoFrame); } }
function geoFrame(t) {
  geo.raf = 0;
  const dt = Math.min(100, t - (geo.last || t)); geo.last = t;
  let busy = false;
  if (geo.walk) {
    const k = Math.min(1, (t - geo.walk.t0) / geo.walk.dur);
    const e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
    geo.pos = { lat: geo.walk.from.lat + (geo.walk.to.lat - geo.walk.from.lat) * e, lng: geo.walk.from.lng + (geo.walk.to.lng - geo.walk.from.lng) * e }; geo.movedAt = t;
    if (k >= 1) geo.walk = null; else busy = true;
  }
  if (stepSim(dt)) { busy = true; geo.movedAt = t; } // held keys / pad walk for every player, not only ?dev=1
  // Pitch eases toward the 2D/3D target; bearing eases toward the heading.
  const wa = geo.third && gl3d.full && gl3d.stats && gl3d.stats.wallAhead;
  const wallBoost = wa && wa.h > 5 && wa.d < 16 ? Math.min(14, (16 - wa.d) / 16 * 18) : 0; // look down over a near wall
  geo.wallBoost = wallBoost;
  const wantPitch = geo.third ? Math.max(20, Math.min(78, pitchFor(world.zoom) - wallBoost)) : 0; // tip DOWN (smaller pitch) over a near wall
  if (Math.abs(geo.pitch - wantPitch) > 0.2) { geo.pitch += (wantPitch - geo.pitch) * Math.min(1, dt / 140); busy = true; } else geo.pitch = wantPitch;
  const head = chaseHeading();
  const wantBearing = geo.third ? -head : 0;
  let diff = ((wantBearing - geo.bearing + 540) % 360) - 180;
  if (Math.abs(diff) > 0.3) { geo.bearing += diff * Math.min(1, dt / 220); busy = true; } else geo.bearing = wantBearing;
  applyCamera();
  if (t - geo.lastCheck > 350) { geo.lastCheck = t; checkHordeGraced(); checkStartle(); try { autoPickupFieldCaches(); } catch (e) {} }
  if (busy) geo.raf = requestAnimationFrame(geoFrame);
  // Ambient 3D life (hordes idling, ravens, battle stage, chest reveals): keep drawing, capped at ~30 fps for phones.
  else fxAmbient();
}
function setZoom(z) {
  z = Math.min(ZMAX, Math.max(ZMIN, z));
  if (z === world.zoom) return;
  world.zoom = z;
  const third = z >= Z3D;
  if (third !== geo.third) { geo.third = third; if (third) { world.follow = true; world.panX = 0; world.panY = 0; startHeading(); } else geo.manualBearing = null; }
  geo.anchor = null;
  paintWorld();
  geoKick();
}
// perf/smooth-play: one heading filter for both compass listeners. Phones fire orientation ~60 times a second with
// +-1-3 deg of sensor noise; the raw value kept the chase camera chasing noise (a constant wobble) and the render loop
// never rested. Low-pass it (circular) and only report a change once the smoothed heading moved more than a degree.
function feedCompass(h) {
  const prev = geo.compassRaw == null ? h : geo.compassRaw, d = ((h - prev + 540) % 360) - 180;
  geo.compassRaw = (prev + d * 0.2 + 360) % 360;
  if (geo.compass != null && Math.abs(((geo.compassRaw - geo.compass + 540) % 360) - 180) < 1) return false;
  geo.compass = geo.compassRaw; return true;
}
// webkitCompassHeading is iOS. Android Chrome's deviceorientationabsolute event can arrive with
// absolute=false; a plain deviceorientation alpha is a relative zero and must be ignored.
function compassHeading(e) {
  if (!e) return null;
  if (typeof e.webkitCompassHeading === "number") return e.webkitCompassHeading;
  if (typeof e.alpha !== "number" || !(e.absolute || e.type === "deviceorientationabsolute")) return null;
  return (360 - e.alpha + 360) % 360;
}
// iOS is the only browser that must open the system dialog from the compass button.
// Chrome also has requestPermission now; treating that as iOS meant Android never auto-started.
function iosCompassAsk() {
  try { return /iPad|iPhone|iPod/.test(navigator.userAgent || "") && typeof DeviceOrientationEvent.requestPermission === "function"; }
  catch (e) { return false; }
}
function startHeading() {
  if (startHeading.bound || !window.DeviceOrientationEvent || iosCompassAsk()) return;
  const arm = () => {
    if (startHeading.listening) return;
    startHeading.listening = true;
    const apply = (e) => {
      const h = compassHeading(e);
      if (h == null) return;
      if (feedCompass(h) && geo.third) geoKick();
    };
    window.addEventListener("deviceorientationabsolute", apply, true);
    window.addEventListener("deviceorientation", apply, true);
  };
  startHeading.bound = true;
  // Chrome on Android withholds orientation until a user gesture. A saved camera can enter
  // the 3D view with no activation, so the listen waits for the first tap in that case.
  if (navigator.userActivation && !navigator.userActivation.hasBeenActive) {
    window.addEventListener("pointerdown", arm, { once: true, capture: true });
    return;
  }
  arm();
}
function camera() {
  const el = document.getElementById("world"), ws = worldSize();
  const W = ws.W || 800, H = ws.H || 600;
  const p = geo.pitch * Math.PI / 180, b = geo.bearing * Math.PI / 180;
  // Player screen point: centre in 2D (plus pan), low-centre in the tilted view.
  const lift = Math.min(1, geo.pitch / PITCH3D);
  const ps = { x: W / 2 + (world.follow ? 0 : world.panX) * (1 - lift), y: H / 2 + (H * 0.28) * lift + (world.follow ? 0 : world.panY) * (1 - lift) };
  return { el, W, H, p, b, ps };
}
// Screen point (relative to #world) -> offset from the player in plane pixels.
function screenToPlane(sx, sy, cam) {
  const dx = sx - cam.ps.x, dy = sy - cam.ps.y, c = Math.cos(cam.p), s = Math.sin(cam.p);
  let den = c * PERSP + dy * s;
  const far = -(gl3d.full ? 14 : geo.pitch > 60 ? 2.2 : 3.4) * cam.H;
  let v1 = den > 1 ? dy * PERSP / den : far;
  if (v1 < far) v1 = far;
  const u1 = dx * (PERSP - v1 * s) / PERSP;
  const cb = Math.cos(cam.b), sb = Math.sin(cam.b);
  return { x: u1 * cb + v1 * sb, y: -u1 * sb + v1 * cb };
}
function planePoint(lat, lng) { const z = zp(), P = project(lat, lng, z); return { x: P.x - geo.anchor.x, y: P.y - geo.anchor.y }; }
function ensureAnchor() {
  const z = zp(), P = project(stand().lat, stand().lng, z);
  if (!geo.anchor || geo.anchor.z !== z || Math.abs(P.x - geo.anchor.x) > 30000 || Math.abs(P.y - geo.anchor.y) > 30000) {
    geo.anchor = { x: Math.round(P.x), y: Math.round(P.y), z };
    geo.tileKey = "";
    return true;
  }
  return false;
}
// Close view: icons are screen-space sprites placed by projecting their ground point, so they stay upright,
// unsquashed, scale with distance (k), and depth-sort by screen depth. Plane marks stay as the flat-view source.
function buildSprites(el) {
  const layer = el.querySelector(".sprites");
  if (!layer) return;
  const src = [...el.querySelectorAll(".marks .bb:not([data-pin])")];
  layer.innerHTML = "";
  src.forEach((m) => { const c = m.cloneNode(true); c.classList.remove("bb"); c.classList.add("sprite"); c.style.left = "0px"; c.style.top = "0px"; if (c.classList.contains("horde")) { c.style.minWidth = "72px"; c.style.minHeight = "96px"; c.style.padding = "16px"; } c._gx = parseFloat(m.style.left) || 0; c._gy = parseFloat(m.style.top) || 0; spotFor(c); layer.appendChild(c); });
  buildSprites.ver = realm.ver;
}
// Villagers never stand inside a house or a pond in the close view: move them to the street edge.
function spotFor(c) {
  if (!c.classList.contains("npc") || !geo.anchor || !window.LifeCraftMap || !LifeCraftMap.believableSpot) return;
  const z = zp(), ll = unproject(geo.anchor.x + c._gx, geo.anchor.y + c._gy, z), q = LifeCraftMap.believableSpot(ll.lat, ll.lng);
  if (!q) return;
  const P = project(q.lat, q.lng, z); c._gx = P.x - geo.anchor.x; c._gy = P.y - geo.anchor.y;
}
// Sprite height in metres (matches the --u CSS sizes), used by the WebGL standees.
function spriteMeters(n) {
  const c = n.classList;
  // Hit-area / label / occlusion height ≈ figure_height_m (v48); falls back to these when the DOM sprite has no manifest.
  return c.contains("npc") ? 1.75 : c.contains("horde") ? 1.85 : c.contains("field-cache") ? 0.95 : c.contains("gate") ? 3.2 : c.contains("bell") ? 2.2 : c.contains("life") ? 1.2 : c.contains("cottage") ? 5.5 : 1.75;
}
function glFigures() {
  const out = [], z = zp();
  document.querySelectorAll("#world .sprites .sprite").forEach((n, i) => {
    if (n.classList.contains("realm-house") || n.style.display === "none") return;
    const img = n.tagName === "IMG" ? n : n.querySelector("img"); if (!img || !img.getAttribute("src")) return;
    const ll = unproject(geo.anchor.x + n._gx, geo.anchor.y + n._gy, z);
    out.push({ key: (n.dataset.act || "") + ":" + (n.dataset.id || i), src: img.getAttribute("src"), lat: ll.lat, lng: ll.lng, h: spriteMeters(n) });
  });
  return out;
}
const WANDER_ART = ["assets/npc-friend.webp", "assets/npc-mara.webp", "assets/npc-jon.webp", "assets/npc-brann.webp", "assets/npc-moss.webp"];
function placeSprites(el, cam, me) {
  const layer = el.querySelector(".sprites");
  if (!layer) return;
  const on = geo.pitch > PITCH3D * 0.35;
  layer.hidden = !on;
  if (!on) return;
  const c = Math.cos(cam.p), s = Math.sin(cam.p), cb = Math.cos(cam.b), sb = Math.sin(cam.b);
  for (const n of layer.children) {
    const x = n._gx - me.x, y = n._gy - me.y;
    const u1 = x * cb - y * sb, v1 = x * sb + y * cb;
    const den = PERSP - v1 * s;
    const k = den > 40 ? PERSP / den : 0;
    const sx = cam.ps.x + u1 * k, sy = cam.ps.y + v1 * c * k;
    if (!k || k < 0.12 || sx < -300 || sx > cam.W + 300 || sy < -100 || sy > cam.H + 600) { n.style.display = "none"; continue; }
    n.style.display = "";
    n.style.left = sx.toFixed(1) + "px"; n.style.top = sy.toFixed(1) + "px";
    n.style.setProperty("--k", k.toFixed(3));
    n.style.zIndex = String(1000 + Math.round(sy));
    // Buildings near the camera fade so they never hide the player or the people around them.
    if (n.classList.contains("realm-house")) { const o = k > 0.93 ? 0 : Math.min(1, (0.93 - k) / 0.12); n.style.opacity = o.toFixed(2); n.style.visibility = o < 0.03 ? "hidden" : ""; }
    else if (n.classList.contains("cottage")) n.style.opacity = Math.max(0.2, Math.min(1, (0.8 - k) / 0.25)).toFixed(2);
  }
}
// ---------------------------------------------------------------------------
// Realm layer: real OpenStreetMap features (Overpass API) redrawn as a
// dark-fantasy version of the same place. Cached per z15 cell (memory +
// localStorage), throttled to one request at a time, culled to the view.
// ---------------------------------------------------------------------------
const REALM_Z = 15, REALM_TTL = 7 * 864e5, REALM_KEY = "lifecraft.realm2.";
// Repeat visits: localStorage fills up and drops cells. IndexedDB keeps the same 7-day copies.
function realmOsmDb() {
  if (realmOsmDb.p) return realmOsmDb.p;
  realmOsmDb.p = new Promise((res) => {
    try {
      const r = indexedDB.open("lifecraft-osm", 1);
      r.onupgradeneeded = () => { const db = r.result; if (!db.objectStoreNames.contains("cells")) db.createObjectStore("cells"); };
      r.onsuccess = () => res(r.result);
      r.onerror = () => res(null);
    } catch (e) { res(null); }
  });
  return realmOsmDb.p;
}
function realmOsmGet(key) {
  return realmOsmDb().then((db) => new Promise((res) => {
    if (!db) return res(null);
    try {
      const q = db.transaction("cells").objectStore("cells").get(key);
      q.onsuccess = () => res(q.result || null);
      q.onerror = () => res(null);
    } catch (e) { res(null); }
  }));
}
function realmOsmPut(key, rec) {
  return realmOsmDb().then((db) => new Promise((res) => {
    if (!db) return res(false);
    try {
      const q = db.transaction("cells", "readwrite").objectStore("cells").put(rec, key);
      q.onsuccess = () => res(true);
      q.onerror = () => res(false);
    } catch (e) { res(false); }
  }));
}
// Fallback mirrors for Canadian players: reliable public instances first; maps.mail.ru dropped (RU-hosted).
const REALM_ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://overpass.kumi.systems/api/interpreter"];
const realm = { cells: new Map(), busy: false, last: 0, failUntil: 0, ver: 0, drawKey: "", failed: false, names: true };
try { realm.names = localStorage.getItem("lifecraft.streetNames") !== "0"; } catch {}
function realmCellOf(lat, lng) { const P = project(lat, lng, REALM_Z); return [Math.floor(P.x / 256), Math.floor(P.y / 256)]; }
function realmCellBox(cx, cy) {
  const a = unproject(cx * 256, cy * 256, REALM_Z), b = unproject((cx + 1) * 256, (cy + 1) * 256, REALM_Z);
  return { s: b.lat, w: a.lng, n: a.lat, e: b.lng };
}
function realmQuery(bb) {
  const B = `(${bb.s.toFixed(5)},${bb.w.toFixed(5)},${bb.n.toFixed(5)},${bb.e.toFixed(5)})`;
  return `[out:json][timeout:60];(way["building"]${B};way["highway"]${B};way["leisure"~"park|garden|playground|pitch|nature_reserve"]${B};way["landuse"~"grass|forest|meadow|recreation_ground|cemetery|farmland|farmyard|orchard"]${B};way["natural"~"wood|water|scrub|wetland|grassland|heath"]${B};way["amenity"="parking"]${B};node["man_made"~"silo|petroleum_well|storage_tank|water_tower"]${B};way["man_made"~"silo|petroleum_well|storage_tank"]${B};way["waterway"~"river|stream|canal"]${B};way["barrier"~"fence|hedge|wall"]${B};node["natural"="tree"]${B};node["amenity"~"place_of_worship|school|marketplace|cafe|restaurant|library|pub|community_centre"]${B};node["shop"]${B};);out geom qt;rel["name"~"elevator|wheat ?pool",i]${B};out body qt;`; // r14: elevator sites (type=site etc.) -> member ids only, names pass to their silos
}
const R5 = (v) => Math.round(v * 1e5) / 1e5;
const ELEV_NAME = /\belevators?\b|wheat\s*pool/i; // r14: grain elevator names (realmParse)
function realmParse(json) {
  const out = [], els = (json && json.elements) || [];
  // r14: grain elevators by name. Buildings named "... elevator" / "wheat pool" (not shops or offices: "Elevator Repair Ltd")
  // become elevator towers; an elevator site relation (Leduc's Wheat Pool complex) passes its name to unnamed silo members.
  const relName = new Map();
  for (const e of els) if (e.type === "relation" && e.tags && ELEV_NAME.test(e.tags.name || "") && !e.tags.shop && !e.tags.office) for (const m of e.members || []) if (m.type === "way" && !relName.has(m.ref)) relName.set(m.ref, e.tags.name);
  for (const e of els) {
    const t = e.tags || {};
    if (e.type === "node") {
      if (t.natural === "tree") { out.push({ t: "t", c: [[R5(e.lat), R5(e.lon)]] }); continue; }
      if (t.man_made) { // rural Alberta: pumpjacks, grain bins / elevators, tanks
        const k = t.man_made === "petroleum_well" ? "pumpjack" : t.man_made === "water_tower" ? "elevator" : "bin";
        out.push({ t: "p", k, n: t.name || "", c: [[R5(e.lat), R5(e.lon)]] }); continue;
      }
      const k = t.amenity === "place_of_worship" ? "chapel" : (t.shop || /marketplace|cafe|restaurant|pub/.test(t.amenity || "")) ? "stall" : (t.amenity === "school" || t.amenity === "library") ? "hall" : "hall";
      out.push({ t: "p", k, n: t.name || "", c: [[R5(e.lat), R5(e.lon)]] });
      continue;
    }
    if (!e.geometry || e.geometry.length < 2) continue;
    const c = e.geometry.map((g) => [R5(g.lat), R5(g.lon)]);
    let f = null;
    if (t.man_made === "petroleum_well") { f = { t: "p", k: "pumpjack" }; f.n = ""; f.c = [c[0]]; out.push(f); continue; }
    if (t.man_made === "silo" || t.man_made === "storage_tank" || /grain_silo|silo/.test(t.building || "")) { f = { t: "s", k: "silo", h: parseFloat(t.height) || 0 }; f.n = t.name || (e.id && relName.get(e.id)) || ""; if (e.id) f.id = e.id; f.mm = t.man_made || t.building || ""; if (t.man_made !== "storage_tank" && ELEV_NAME.test(f.n)) { f.k = "elevator"; if (!(f.h > 15)) f.h = 30; } f.c = c; out.push(f); continue; }
    if (t.building && !t.shop && !t.office && ELEV_NAME.test(t.name || "")) { f = { t: "s", k: "elevator", h: Math.min(80, parseFloat(t.height) || 30) }; f.n = t.name; if (e.id) f.id = e.id; f.mm = t.building; f.c = c; out.push(f); continue; }
    if (t.building) {
      f = { t: "b", k: t.amenity === "place_of_worship" || t.building === "church" ? "chapel" : t.building === "school" ? "hall" : /barn|farm_auxiliary|cowshed|stable|shed|greenhouse/.test(t.building) ? "barn" : /^(farm|house|detached|yes)$/.test(t.building) ? "home" : "" };
      // Height in metres: explicit height, else levels x 3 m, else a typical value for the building type.
      const hh = parseFloat(t.height), lv = parseFloat(t["building:levels"]);
      f.b = t.building; if (t.amenity) f.am = t.amenity; if (t.shop) f.b = f.b === "yes" ? "retail" : f.b; if (isFinite(lv) && lv > 0) f.lv = lv; if (e.id) f.id = e.id; if (t.man_made) f.mm = t.man_made; if (t.abandoned === "yes" || t.disused === "yes" || t.ruins === "yes" || t.building === "ruins" || t["abandoned:building"] || t["disused:building"]) f.ab = 1; if (t["demolished:building"] || t.demolished === "yes") f.dm = 1; // ruin hints; raw OSM type / levels / id for the 2.5D building styles
      f.h = isFinite(hh) && hh > 1 ? Math.min(80, hh) : isFinite(lv) && lv > 0 ? Math.min(80, lv * 3 + 1) : /garage|shed|carport|roof/.test(t.building) ? 3 : /apartments|commercial|retail|school|church|industrial|office/.test(t.building) ? 9 : 0;
    }
    else if (t.barrier) f = { t: "x", k: t.barrier === "hedge" ? "hedge" : t.barrier === "wall" ? "wall" : "fence" };
    else if (t.highway) {
      const h = t.highway;
      const k = /motorway|trunk|primary|secondary|tertiary/.test(h) ? "major" : /residential|unclassified|living_street|service|road/.test(h) ? "minor" : /footway|path|cycleway|steps|pedestrian|track|bridleway/.test(h) ? "path" : "";
      if (!k) continue;
      f = { t: "r", k }; if (/^(motorway|motorway_link)$/.test(h) || (h === "trunk" && t.motorroad === "yes")) f.mw = 1; /* no walkers on the lanes */ if (k === "path") f.hw = /footway|pedestrian|steps|cycleway/.test(h) ? (t.footway === "sidewalk" ? "sidewalk" : "footway") : "trail"; // terrain: sidewalk vs mud path
      if (h === "track" || /gravel|unpaved|dirt|compacted|ground|fine_gravel/.test(t.surface || "") || (h === "unclassified" && !t.surface)) { f.gravel = 1; if (h === "track") f.k = "minor"; }
    } else if (t.natural === "water" || t.waterway || t.natural === "wetland") f = { t: "w", k: t.waterway ? "line" : "area" };
    else if (t.amenity === "parking") f = { t: "g", k: "parking" };
    else if (t.leisure || t.landuse || t.natural) f = { t: "g", k: (t.natural === "wood" || t.landuse === "forest") ? "wood" : t.landuse === "cemetery" ? "grave" : /farmland|meadow|orchard/.test(t.landuse || "") || t.natural === "grassland" ? "field" : t.landuse === "farmyard" ? "yard" : /scrub|heath/.test(t.natural || "") ? "scrub" : "park" };
    if (f && f.t === "g" && t.landuse === "farmland") f.farm = 1; // stubble terrain (meadow / grassland stay dead grass)
    if (!f) continue;
    f.n = t.name || ""; f.c = c; out.push(f);
  }
  return out;
}
function realmLoadCell(key) {
  if (realm.cells.has(key)) return realm.cells.get(key);
  try {
    const raw = localStorage.getItem(REALM_KEY + key);
    if (raw) { const v = JSON.parse(raw); if (Date.now() - v.at < REALM_TTL) { realm.cells.set(key, { status: "ok", feats: v.f }); return realm.cells.get(key); } }
  } catch {}
  return null;
}
function realmStore(key, feats) {
  realm.cells.set(key, { status: "ok", feats });
  const rec = { at: Date.now(), f: feats };
  try { realmOsmPut(key, rec); } catch (e) {}
  const body = JSON.stringify(rec);
  for (let tries = 0; tries < 6; tries++) {
    try { localStorage.setItem(REALM_KEY + key, body); return; } catch {
      // Storage full: drop the oldest cached cell and retry.
      const keys = Object.keys(localStorage).filter((k) => k.startsWith(REALM_KEY));
      if (!keys.length) return;
      let oldest = keys[0], at = Infinity;
      keys.forEach((k) => { try { const a = JSON.parse(localStorage.getItem(k)).at; if (a < at) { at = a; oldest = k; } } catch { oldest = k; at = -1; } });
      localStorage.removeItem(oldest);
    }
  }
}
async function realmFetch(key, cx, cy) {
  realm.inflight = (realm.inflight || 0) + 1; realm.busy = true; realm.last = Date.now();
  const prev = realm.cells.get(key);
  if (!(prev && prev.synthetic)) realm.cells.set(key, { status: "loading", feats: [] }); // a placeholder stays visible while retrying
  const bb = realmCellBox(cx, cy);
  const body = "data=" + encodeURIComponent(realmQuery(bb));
  // The abort timer also covers reading the body (res.json()): a stalled body used to hang the cell on "loading" forever.
  const timed = async (url, opts, ms) => { const ctl = new AbortController(); setTimeout(() => ctl.abort(), ms); return fetch(url, { ...opts, signal: ctl.signal }); };
  // Watchdog: whatever happens below (parse error, a promise that never settles), the cell resolves as a synthetic
  // placeholder after 60 s so coverage / dataReady still settle; it is retried later with backoff.
  const dog = setTimeout(() => {
    const c = realm.cells.get(key); if (!c || c.status !== "loading") return;
    const feats = window.LifeCraftMap && LifeCraftMap.syntheticCell ? LifeCraftMap.syntheticCell(cx, cy) : [];
    realm.cells.set(key, { status: "ok", feats, synthetic: true, tries: 0, retryAt: Date.now() + 30000, stalled: true }); realm.stalled = (realm.stalled || 0) + 1;
    realm.inflight = Math.max(0, (realm.inflight || 1) - 1); realm.busy = realm.inflight > 0; realm.ver++; try { window.dispatchEvent(new CustomEvent("lifecraft:mapdata", { detail: { cell: key, real: false, stalled: true, ver: realm.ver } })); } catch {} geoKick();
  }, 60000);
  let ok = false, warm = 0; // warm: the proxy answered "warming" (its retry hint, s)
  try {
  // 0) Bundled cells for the default area (Lee Ridge / Mill Woods) first: a static same-origin file answers in ms,
  //    where a cold proxy cell can take ~25 s (Lily perf). Real OSM data either way.
  try {
    if (!realm.bundled) realm.bundled = await (await timed("assets/osm/index.json", {}, 8000)).json();
    const id0 = REALM_Z + "/" + key;
    if (realm.bundled.includes(id0)) { const j = await (await timed(`assets/osm/${id0.replace(/\//g, "_")}.json`, {}, 15000)).json(); if (j && Array.isArray(j.f)) { realm.cells.set(key, { status: "ok", feats: j.f }); ok = true; realm.source = "bundled"; } }
  } catch {}
  // IndexedDB copy from an earlier visit, when localStorage has already dropped the cell.
  if (!ok) {
    try {
      const cached = await realmOsmGet(key);
      if (cached && Date.now() - cached.at < REALM_TTL && Array.isArray(cached.f)) { realm.cells.set(key, { status: "ok", feats: cached.f }); ok = true; realm.source = "idb"; }
    } catch (e) {}
  }
  // 1) Same-origin proxy (Cloudflare Pages _worker.js): cached, mirror failover, no CORS.
  if (!ok && (!realm.noProxy || Date.now() > (realm.noProxyUntil || 0))) {
    try {
      // The worker answers within ~3 s (data or "warming"); 12 s covers a slow phone link reading a big cached cell.
      const res = await timed(`/api/osm?bbox=${bb.s.toFixed(5)},${bb.w.toFixed(5)},${bb.n.toFixed(5)},${bb.e.toFixed(5)}`, {}, 12000);
      const type = res.headers.get("Content-Type") || "";
      if (res.ok && type.includes("json")) {
        const j = await res.json();
        // Worker passes raw Overpass JSON through ({elements}); {f, degraded} means "upstream down, use fallbacks".
        if (Array.isArray(j.elements)) { let parsed = null; try { parsed = realmParse(j); } catch (e) { realm.parseErr = String(e); console.warn("realmParse", key, e); } if (parsed) { realmStore(key, parsed); ok = true; realm.source = "proxy"; } }
        else if (Array.isArray(j.f) && !j.degraded) { realmStore(key, j.f); ok = true; realm.source = "proxy"; }
        else { realm.proxyDegraded = true; if (j.warming) { realm.warming = true; warm = Math.max(5, Math.min(60, +j.retry || 20)); } }
      }
      else if (res.status === 404 || !type.includes("json")) { // static host without the worker: back off, retry later
        realm.noProxy = true; realm.proxyMiss = (realm.proxyMiss || 0) + 1;
        realm.noProxyUntil = Date.now() + Math.min(10 * 60000, 30000 * 2 ** Math.min(5, realm.proxyMiss - 1));
      } else if (res.ok) { realm.noProxy = false; realm.proxyMiss = 0; }
    } catch {}
  }
  // 2) Bundled cells for the default area (Lee Ridge / Mill Woods), so the start spot always has the overlay.
  if (!ok) {
    try {
      if (!realm.bundled) realm.bundled = await (await fetch("assets/osm/index.json")).json();
      const id = REALM_Z + "/" + key;
      if (realm.bundled.includes(id)) { const j = await (await timed(`assets/osm/${id.replace(/\//g, "_")}.json`, {}, 15000)).json(); realm.cells.set(key, { status: "ok", feats: j.f }); ok = true; realm.source = "bundled"; }
    } catch {}
  }
  // 3) Public Overpass mirrors directly, also while the proxy warms its cache (nov19: waiting for the warm cache cost ~2 min).
  //    Hedged: a new mirror starts every 1.5 s while earlier ones run; the first good answer wins, the rest are aborted.
  if (!ok) {
    const ctls = [];
    const one = async (url, i) => {
      await new Promise((r) => setTimeout(r, i * 1500)); if (ok) throw new Error("skip");
      const ctl = new AbortController(); ctls.push(ctl); const t = setTimeout(() => ctl.abort(), 20000);
      try {
        const res = await fetch(url, { method: "POST", body, headers: { "Content-Type": "application/x-www-form-urlencoded" }, signal: ctl.signal });
        if (!res.ok) throw new Error("status " + res.status);
        const j = await res.json(); return realmParse(j);
      } finally { clearTimeout(t); }
    };
    try { const parsed = await Promise.any(REALM_ENDPOINTS.map(one)); realmStore(key, parsed); ok = true; realm.source = "mirror"; }
    catch (e) { const er = e && e.errors ? e.errors.find((x) => x && x.message !== "skip" && x.name !== "AbortError") : null; if (er && /realm|parse|JSON/i.test(String(er))) { realm.parseErr = String(er); } }
    finally { ctls.forEach((c) => { try { c.abort(); } catch {} }); }
  }
  } catch (e) { console.warn("realmFetch", key, e); realm.fetchErr = String(e); }
  clearTimeout(dog);
  if (realm.cells.get(key) && realm.cells.get(key).stalled) return; // (the watchdog also freed the slot) // the watchdog already resolved this cell
  if (!ok) {
    // Never an empty world: a generated placeholder village fills the cell, and the cell is retried with
    // backoff (20 s, 40 s, 80 s, then every 160 s) so a warmed proxy cache replaces it.
    const n = prev && prev.synthetic ? prev.tries + 1 : 0;
    const feats = window.LifeCraftMap && LifeCraftMap.syntheticCell ? LifeCraftMap.syntheticCell(cx, cy) : [];
    const w = warm ? ((prev && prev.warms) || 0) + 1 : 0; // warming cells come back on the worker's retry hint, no backoff, for 4 polls
    realm.cells.set(key, { status: "ok", feats, synthetic: true, tries: warm && w <= 4 ? 0 : n, warms: w, retryAt: Date.now() + (warm && w <= 4 ? warm * 1000 : 20000 * 2 ** Math.min(3, n)) });
    realm.failed = true; realm.source = realm.source || "synthetic";
  } else { realm.failed = false; realm.warming = false; realm.proxyDegraded = false; }
  realm.inflight = Math.max(0, (realm.inflight || 1) - 1); realm.busy = realm.inflight > 0; realm.ver++;
  // Other modules (battle spawns) listen for this: fired whenever OSM data loads or changes; LifeCraftMap.dataReady
  // is true once every cell covering the 650 m spawn radius has resolved (LifeCraftMap.coverage()).
  try { window.dispatchEvent(new CustomEvent("lifecraft:mapdata", { detail: { cell: key, real: !!ok, ver: realm.ver, ready: !!(window.LifeCraftMap && LifeCraftMap.dataReady) } })); } catch {}
  if (typeof paintNote === "function") paintNote();
  realm.drawKey = ""; try { applyCamera(); } catch {} // paint the streets now, not on the next camera move
  geoKick();
  // Keep filling the neighbouring cells, one request at a time.
  const cov = window.LifeCraftMap && LifeCraftMap.coverage ? LifeCraftMap.coverage() : null; // spawn radius not covered yet: fetch faster
  clearTimeout(realm.next); realm.next = setTimeout(() => { realm.drawKey = ""; geoKick(); }, cov && cov.loading ? 250 : 1600);
}
// Ask for the cells around the player (3x3, plus any the spawn coverage needs). Up to 3 requests in flight while the spawn
// radius loads (r8), else one at a time 1.5 s apart; back off after a failure. Bundled cells are tried before the proxy (Lily).
function realmWant() {
  const p = stand();
  const holdForFix = geo.waiting && !geo.gps; const [cx, cy] = realmCellOf(p.lat, p.lng);
  const P = project(p.lat, p.lng, REALM_Z), fx = P.x / 256 - cx, fy = P.y / 256 - cy;
  const order = [[0, 0], [fx < 0.5 ? -1 : 1, 0], [0, fy < 0.5 ? -1 : 1], [fx < 0.5 ? -1 : 1, fy < 0.5 ? -1 : 1], [-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, -1], [-1, 1], [1, 1]];
  // Then every other cell the spawn-radius coverage needs: north of ~55 deg a z15 tile is narrower than the 650 m
  // radius, so coverage spans 4 columns and the 3x3 ring alone left cells never requested (Whitehorse: 3 of 12 stuck).
  const cov0 = window.LifeCraftMap && LifeCraftMap.coverage ? LifeCraftMap.coverage(p.lat, p.lng) : null;
  if (cov0) for (const ck of cov0.cells) { const [x, y] = ck.split("/").map(Number); order.push([x - cx, y - cy]); }
  const keys = [];
  for (const [dx, dy] of order) {
    const k = (cx + dx) + "/" + (cy + dy);
    if (keys.includes(k)) continue;
    keys.push(k);
    const have = realmLoadCell(k);
    if (have && !(have.synthetic && Date.now() > have.retryAt)) continue;
    // r8 (tools/perf/LOAD-PROFILE.md): while the spawn radius is still loading and the proxy is answering, up to 3 cells
    // in flight with no gap (the 9 start cells took ~19 s one by one on a phone); otherwise one at a time, 1.5 s apart
    // r11: warming / degraded / placeholder cells no longer serialise (9-12 cells x a 25 s proxy hold was minutes); public
    // mirrors get at most 2 at a time
    const fast = (!realm.source || /^(proxy|bundled|synthetic|mirror)$/.test(realm.source)) && !realm.noProxy && cov0 && cov0.loading > 0;
    if (!holdForFix && (realm.inflight || 0) < (fast ? (realm.source === "mirror" ? 2 : 3) : 1) && Date.now() > realm.failUntil && (fast || Date.now() - realm.last > 1500)) realmFetch(k, cx + dx, cy + dy);
    else if (!realm.busy) { const cov = window.LifeCraftMap && LifeCraftMap.coverage ? LifeCraftMap.coverage() : null; // spawn radius not covered yet: fetch faster
  clearTimeout(realm.next); realm.next = setTimeout(() => { realm.drawKey = ""; geoKick(); }, cov && cov.loading ? 250 : 1600); }
  }
  return keys.slice(0, 9);
}
// Close-view WebGL realm (realm3d.js, three.js bundled in vendor/). Loaded on first use; any failure
// (no WebGL, import error) leaves the CSS tiles + SVG realm in place.
const gl3d = { mod: null, loading: false, failed: false, full: false, stats: null };
// r8 (tools/perf/LOAD-PROFILE.md): the 3D module graph was a request waterfall (realm3d.js, then its 13 imports, then
// theirs: ~3 s on a phone before three.js even started). Preload the whole graph plus the sprite index once the flat
// map is up and the main thread is idle, so the import resolves from memory when the camera tilts.
// Lily: URLs match the build's stamping (root modules ?v=<HEAD> like app.js itself, vendor/ unstamped), else the
// stamped import() would miss the preloaded entries and fetch everything twice.
(function preload3d() {
  const cs = document.currentScript, q = cs && cs.src ? new URL(cs.src).search : "", v = /^\?v=[0-9a-f]{7,}$/i.test(q) ? q : "";
  let did = false; const go = () => { if (did) return; did = true; try {
    const mods = ["realm3d.js", "vendor/three.module.min.js", "overlay3d.js", "worldfx.js", "rural3d.js", "haunts.js", "mapsprites.js", "ambient3d.js", "sprites25d.js", "buildings25d.js", "terrain3d.js", "backdrop3d.js", "art3d.js", "juice3d.js", "ravens3d.js", "vendor/BufferGeometryUtils.js"]
      .map((m) => (m.startsWith("vendor/") ? m : m + v));
    for (const m of mods) { const l = document.createElement("link"); l.rel = "modulepreload"; l.href = m; document.head.appendChild(l); }
    // J23: dropped the manifest.json / packs.json preloads. sprites25d.js reads them through packGet/fetch later, and the
    // preload (as=fetch, crossorigin) went unused and was warned about on every load, costing phone bandwidth.
  } catch {} };
  gl3d.preload = go; // r16: glFrame calls it the moment the 3D import starts (a returning player tilts in ~1.2 s, before idle)
  if (window.requestIdleCallback) requestIdleCallback(go, { timeout: 1200 }); else setTimeout(go, 600);
})();
function glFrame(el, cam) {
  const cv = el.querySelector(".gl3d");
  if (!cv || gl3d.failed || geo.pitch <= 1 || el.dataset.gl === "off") {
    if (gl3d.full || el.classList.contains("gl-on")) { el.classList.remove("gl-on", "gl-full"); if (cv) cv.style.opacity = 0; }
    if (gl3d.full) { gl3d.full = false; artHydrate(); } return false;
  }
  if (!gl3d.mod) {
    if (!gl3d.loading) { gl3d.loading = true; if (gl3d.preload) gl3d.preload(); import("./realm3d.js").then((m) => { gl3d.mod = m; geo.tileKey = ""; applyCamera(); }).catch(() => { gl3d.failed = true; artSettle(); enableUiArt(); }); }
    return false;
  }
  try {
    const u = 2 ** zp() / (156543.03392 * Math.cos(HERE.lat * Math.PI / 180));
    if (buildSprites.ver !== realm.ver) { buildSprites(el); placeSprites(el, cam, planePoint(stand().lat, stand().lng)); }
    gl3d.stats = gl3d.mod.frame({ canvas: cv, W: cam.W, H: cam.H, ps: cam.ps, pitch: geo.pitch, bearing: geo.bearing, persp: PERSP, u, origin: { lat: HERE.lat, lng: HERE.lng }, me: stand(), feats: realmFeatures(), ver: realm.ver + ":" + realm.cells.size, figures: glFigures(), wanderArt: (document.body.classList.contains("reduce") || !uiArtReady()) ? [] : WANDER_ART,
      props: window.LifeCraftMap && LifeCraftMap.mapProps ? LifeCraftMap.mapProps() : null, heading: -geo.bearing, level: state.level || 0,
      walking: !!(geo.walk || Object.keys(geo.keys).length || (geo.movedAt && performance.now() - geo.movedAt < 700)), moveHeading: geo.moveHeading || 0, speed: geo.speed || 0 });
    markSprites(el, gl3d.stats);
    // Ambient life (wanderers, late textures) redraws at ~12 fps on its own timer, never through geo.raf.
    // Idle frames: ~12 fps while anything moves (player, camera, stage, chest, haunt); after 2 s of stillness the
    // ambient redraw drops to ~5 fps (idle sprite loops, flicker, snow still breathe), 2 fps with reduced motion.
    if (!gl3d.tick) gl3d.tick = setInterval(() => {
      const w = document.getElementById("world"); if (!gl3d.full || !w || document.hidden || geo.raf) return;
      const now = performance.now(), p = stand(), key = p.lat.toFixed(6) + "," + p.lng.toFixed(6) + "," + geo.bearing.toFixed(1) + "," + geo.pitch.toFixed(1) + "," + world.zoom + "," + (geo.walk ? 1 : 0) + Object.keys(geo.keys).length;
      if (key !== gl3d.idleKey || (gl3d.mod.busy && gl3d.mod.busy())) { gl3d.idleKey = key; gl3d.lastMove = now; }
      const still = now - (gl3d.lastMove || 0) > 2000, gap = !still ? 0 : document.body.classList.contains("reduce") ? 500 : 200;
      gl3d.idle = still; if (gap && now - (gl3d.lastDraw || 0) < gap) return;
      gl3d.lastDraw = now; applyCamera();
    }, 85);
  } catch (e) { gl3d.failed = true; artSettle(); enableUiArt(); console.warn("3D realm off:", e); el.classList.remove("gl-on", "gl-full"); return false; }
  if (!artGate.settled && gl3d.stats && gl3d.stats.roads > 0) setTimeout(artSettle, 1500); // first 3D streets drawn
  const a = Math.min(1, geo.pitch / 30);
  cv.style.opacity = a.toFixed(2);
  const wasFull = gl3d.full; gl3d.full = a >= 1; if (wasFull && !gl3d.full) artHydrate(); // back to the 2D map: load its deferred art
  el.classList.add("gl-on"); el.classList.toggle("gl-full", gl3d.full); el.classList.toggle("gl-figs", gl3d.full);
  return gl3d.full;
}
// Labels / tap targets follow the GL depth: a sprite hidden behind a house gets .occluded (no label, no tap);
// things worldfx draws as real 3D objects (chests, caches, hordes) hide their DOM standee (.fx-owned).
function markSprites(el, st) {
  if (!st) return;
  const occ = new Set(st.occluded || []), own = new Set(st.fxOwned || []);
  el.querySelectorAll(".sprites .sprite").forEach((n, i) => { const k = (n.dataset.act || "") + ":" + (n.dataset.id || i); n.classList.toggle("occluded", occ.has(k)); n.classList.toggle("fx-owned", own.has(k)); });
  el.classList.toggle("staging", !!(st.fx && st.fx.staged));
}
function realmFeatures() {
  const keys = realmWant(); const all = [];
  keys.forEach((k) => { const c = realm.cells.get(k); if (c && c.status === "ok") all.push(...c.feats); });
  return all;
}
function realmHash(s) { let h = 0; for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0; return Math.abs(h); }
function realmMpp() { return 156543.03392 * Math.cos(stand().lat * Math.PI / 180) / (2 ** zp()); }
// Draw the realm SVG for the current view rectangle (plane px). Rebuilt only when zoom, anchor, data or the view area changes.
function drawRealm(el, view) {
  const svg = el.querySelector(".realm");
  if (!svg) return;
  const z = zp(), A = geo.anchor;
  const pad = Math.max(view.maxX - view.minX, view.maxY - view.minY) * 0.35;
  const q = 400 * 2 ** (z - 16);
  const key = [z, A.x, A.y, realm.ver, realm.names, Math.round(view.minX / q), Math.round(view.minY / q), Math.round(view.maxX / q), Math.round(view.maxY / q)].join(",");
  if (key === realm.drawKey) return;
  realm.drawKey = key;
  const feats = realmFeatures().filter((f) => !f.syn);
  el.classList.toggle("realm-on", feats.length > 0);
  if (!feats.length) { svg.innerHTML = ""; realm.shown = { b: 0, r: 0, g: 0, w: 0, p: 0 }; realm.houses = []; return; }
  const x0 = view.minX - pad, x1 = view.maxX + pad, y0 = view.minY - pad, y1 = view.maxY + pad;
  const mpp = realmMpp();
  const pt = (c) => { const P = project(c[0], c[1], z); return [P.x - A.x, P.y - A.y]; };
  const shown = { b: 0, r: 0, g: 0, w: 0, p: 0 };
  const caps = { b: 900, r: 600, g: 120, w: 60, p: 60 };
  const layers = { g: [], w: [], wl: [], r: { major: [], minor: [], path: [] }, b: [], bs: [], p: [], lab: [] };
  const seenName = new Set(); const houses = [];
  for (const f of feats) {
    if (f.syn || !caps[f.t] || shown[f.t] >= caps[f.t]) continue; // placeholder village is 3D-only
    const pts = f.c.map(pt);
    let bx0 = Infinity, by0 = Infinity, bx1 = -Infinity, by1 = -Infinity;
    for (const [x, y] of pts) { if (x < bx0) bx0 = x; if (x > bx1) bx1 = x; if (y < by0) by0 = y; if (y > by1) by1 = y; }
    if (bx1 < x0 || bx0 > x1 || by1 < y0 || by0 > y1) continue;
    shown[f.t]++;
    const d = "M" + pts.map((p) => p[0].toFixed(1) + " " + p[1].toFixed(1)).join("L");
    if (f.t === "b") {
      layers.bs.push(d + "Z"); layers.b.push(`<path class="rb${f.k ? " " + f.k : ""}" d="${d}Z"/>`);
      const area = Math.abs(pts.reduce((s, p, i) => { const n = pts[(i + 1) % pts.length]; return s + p[0] * n[1] - n[0] * p[1]; }, 0) / 2) * mpp * mpp;
      houses.push({ x: (bx0 + bx1) / 2, y: (by0 + by1) / 2, area, k: f.k, h: realmHash(d) });
    } else if (f.t === "r") {
      layers.r[f.k].push(d);
      if (f.n && f.k !== "path" && !seenName.has(f.n) && pts.length > 1) {
        const len = pts.reduce((s, p, i) => i ? s + Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) : 0, 0);
        if (len > 120) { seenName.add(f.n); const rev = pts[pts.length - 1][0] < pts[0][0]; const dd = rev ? "M" + pts.slice().reverse().map((p) => p[0].toFixed(1) + " " + p[1].toFixed(1)).join("L") : d; layers.lab.push({ d: dd, n: f.n }); }
      }
    } else if (f.t === "g") layers.g.push(`<path class="rg ${f.k}" d="${d}Z"/>`);
    else if (f.t === "w") (f.k === "line" ? layers.wl : layers.w).push(d + (f.k === "line" ? "" : "Z"));
    else if (f.t === "p") layers.p.push({ x: pts[0][0], y: pts[0][1], k: f.k, n: f.n });
  }
  realm.shown = shown; realm.houses = houses;
  const W = (m, min) => Math.max(min, m / mpp).toFixed(1);
  const road = (arr, cls, w) => arr.length ? `<path class="${cls}-edge" stroke-width="${(w * 1.0 + 3).toFixed(1)}" d="${arr.join("")}"/><path class="${cls}" stroke-width="${w}" d="${arr.join("")}"/><path class="${cls}-stones" stroke-width="${(w * 0.62).toFixed(1)}" d="${arr.join("")}"/>` : "";
  const fs = Math.max(10, Math.min(15, 11 * 2 ** ((z - 16) * 0.35)));
  const labels = realm.names && z >= 15 ? layers.lab.slice(0, 40).map((l, i) => `<path id="rl${i}" d="${l.d}" fill="none" stroke="none"/><text class="rl" font-size="${fs.toFixed(1)}"><textPath href="#rl${i}" startOffset="50%" text-anchor="middle">${esc(l.n)}</textPath></text>`).join("") : "";
  const poi = layers.p.map((p) => `<g class="rp ${p.k}" transform="translate(${p.x.toFixed(1)} ${p.y.toFixed(1)})"><use href="#rp-${p.k}"/>${p.n && z >= 16 ? `<text class="rpl" y="16" font-size="${(fs - 1).toFixed(1)}">${esc(p.n.slice(0, 22))}</text>` : ""}</g>`).join("");
  svg.innerHTML = `<defs>
    <pattern id="rp-roof" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><rect width="6" height="6" fill="#33251f"/><path d="M0 3H6" stroke="#4a372b" stroke-width="2"/><path d="M0 0.5H6" stroke="#1d1411" stroke-width="1"/></pattern>
    <pattern id="rp-wood" width="26" height="26" patternUnits="userSpaceOnUse"><rect width="26" height="26" fill="#23261a"/><path d="M8 20 L8 12 M8 15 L4 11 M8 14 L12 9 M20 9 L20 2 M20 5 L17 1 M20 4 L23 0" stroke="#5d5a46" stroke-width="1.3" fill="none"/></pattern>
    <pattern id="rp-park" width="34" height="34" patternUnits="userSpaceOnUse"><rect width="34" height="34" fill="#2a2c1f"/><path d="M10 26 L10 18 M10 21 L6 16 M10 20 L14 15" stroke="#6a6650" stroke-width="1.2" fill="none"/><circle cx="26" cy="9" r="1.2" fill="#4c4a38"/></pattern>
    <pattern id="rp-grave" width="22" height="22" patternUnits="userSpaceOnUse"><rect width="22" height="22" fill="#26261f"/><path d="M6 16 v-6 a3 3 0 0 1 6 0 v6z" fill="#5a574c"/></pattern>
    <pattern id="rp-marsh" width="24" height="12" patternUnits="userSpaceOnUse"><rect width="24" height="12" fill="#18231f"/><path d="M0 6 q6 -4 12 0 t12 0" stroke="#2f4038" stroke-width="1.2" fill="none"/></pattern>
    <symbol id="rp-chapel" overflow="visible"><path d="M-8 6 V-6 L0 -14 L8 -6 V6Z" fill="#3a3330" stroke="#c9a24a" stroke-width="1.5"/><path d="M0 -24 V-14 M-4 -20 H4" stroke="#e9dcc0" stroke-width="2"/></symbol>
    <symbol id="rp-stall" overflow="visible"><path d="M-10 -6 L10 -6 L8 -12 L-8 -12Z" fill="#8a2f2f" stroke="#e9dcc0" stroke-width="1"/><rect x="-8" y="-6" width="16" height="10" fill="#4a3424" stroke="#c9a24a" stroke-width="1.2"/></symbol>
    <symbol id="rp-hall" overflow="visible"><path d="M-10 6 V-4 L0 -12 L10 -4 V6Z" fill="#3b3028" stroke="#c9a24a" stroke-width="1.4"/><rect x="-3" y="-1" width="6" height="7" fill="#f0b45a" opacity="0.8"/></symbol>
  </defs>
  <g class="rgs">${layers.g.join("")}</g>
  <g class="rws">${layers.w.length ? `<path class="rw" d="${layers.w.join("")}"/>` : ""}${layers.wl.length ? `<path class="rwl" stroke-width="${W(6, 3)}" d="${layers.wl.join("")}"/>` : ""}</g>
  <g class="rrs">${road(layers.r.path, "rr-path", W(2.2, 1.6))}${road(layers.r.minor, "rr-minor", W(7, 3))}${road(layers.r.major, "rr-major", W(11, 4.5))}</g>
  <g class="rbs">${layers.bs.length ? `<path class="rb-shadow" d="${layers.bs.join("")}"/>` : ""}${layers.b.join("")}</g>
  <g class="rls">${labels}</g><g class="rps">${poi}</g>`;
}
// Close view: the nearest real buildings stand up as decrepit houses (5-8 m, scaled to footprint).
function realmHouseSprites(me) {
  const list = (realm.houses || []).map((h) => ({ ...h, d: Math.hypot(h.x - me.x, h.y - me.y) }))
    .filter((h) => { const m = h.d * realmMpp(); return m > 28 && m < 260; }).sort((a, b) => a.d - b.d)
    .reduce((keep, h) => { const gap = 26 / realmMpp(); if (keep.length < 14 && keep.every((o) => Math.hypot(o.x - h.x, o.y - h.y) > gap)) keep.push(h); return keep; }, []);
  return list.map((h) => {
    const side = Math.sqrt(Math.max(20, h.area));
    const m = Math.max(5, Math.min(8, 3.6 + side * 0.22));
    const art = h.k === "chapel" ? "assets/bell-cut.png" : (h.h % 2 ? "assets/realm-house-a.png" : "assets/realm-house-b.png");
    const img = document.createElement("img");
    img.className = "sprite cottage realm-house" + (h.h % 3 === 0 ? " flip" : "");
    if (artDeferred()) { img.src = ART_BLANK; img.dataset.art = art; } else img.src = art; img.alt = "";
    img.style.setProperty("--m", m.toFixed(2));
    img._gx = h.x; img._gy = h.y;
    return img;
  });
}
function toggleStreetNames() {
  realm.names = !realm.names;
  try { localStorage.setItem("lifecraft.streetNames", realm.names ? "1" : "0"); } catch {}
  realm.drawKey = ""; toast(realm.names ? "Street names on." : "Street names off."); geoKick();
}

// Villager art (assets/npc-<id>.png) replaces the class art as soon as the file is present.
const VILLAGER_OK = {};
function figureOf(n) { return n && (uiArtReady() && (VILLAGER_OK[n.id] || VILLAGER_READY.has(n.id)) && n.villager ? n.villager : (n.figure || n.img)); }
// Ids whose villager art has been added to assets/. Listed explicitly so missing files never cause 404s.
const VILLAGER_READY = new Set(["sera", "brann", "warden", "moss", "ilya", "mara", "jon"]);
function loadVillagers() {
  [...NPCS, ...FOLK].forEach((n) => { if (!n.villager || !VILLAGER_READY.has(n.id)) return; const im = new Image(); im.onload = () => { VILLAGER_OK[n.id] = true; if (document.querySelector("#world .marks")) paintMarks(); }; im.src = n.villager; });
}
// Lily: defer ~1.37 MB of HUD / ground / wanderer images until the 3D avatar is drawn, or until a
// screen that needs them opens (sheet, talk, nav drawer). ?earlyUi=1 restores the old eager fetch.
function uiArtReady() { return document.documentElement.classList.contains("lc-ui-art"); }
function earlyUiArt() { try { return /(?:^|[?&])earlyUi=1(?:&|$)/.test(location.search); } catch { return false; } }
function deferSrc(src) { const s = String(src || ""); return (uiArtReady() ? "src=\"" : "data-lc-defer=\"") + s + "\""; }
function enableUiArt() {
  if (uiArtReady()) return;
  document.documentElement.classList.add("lc-ui-art");
  if (typeof paintMarks === "function" && document.querySelector("#world .marks")) paintMarks();
  document.querySelectorAll("img[data-lc-defer]").forEach((img) => { const s = img.getAttribute("data-lc-defer"); if (s && !img.getAttribute("src")) img.src = s; });
  loadVillagers();
  try { geoKick(); } catch {}
}
function cut(src) { return String(src || "").replace(/\.(png|jpg)$/, "-cut.png"); }
function applyCamera() {
  const el = document.getElementById("world");
  if (!el || !el.dataset.built) return;
  if (ensureAnchor()) { paintMarks(); }
  const cam = camera();
  const me = planePoint(stand().lat, stand().lng);
  const tilt = el.querySelector(".tilt"), plane = el.querySelector(".plane");
  el.classList.toggle("third", geo.pitch > 1);
  el.dataset.mode = geoMode();
  const stage = el.querySelector(".stage");
  stage.style.perspectiveOrigin = cam.ps.x + "px " + cam.ps.y + "px";
  tilt.style.transformOrigin = cam.ps.x + "px " + cam.ps.y + "px";
  tilt.style.transform = "rotateX(" + geo.pitch.toFixed(2) + "deg) rotateZ(" + geo.bearing.toFixed(2) + "deg)";
  plane.style.transform = "translate3d(" + (cam.ps.x - me.x).toFixed(1) + "px," + (cam.ps.y - me.y).toFixed(1) + "px,0)";
  // Billboard: marks stand upright facing the camera (cancels the plane rotation).
  const hz = -geo.bearing * Math.PI / 360, ax = -geo.pitch * Math.PI / 360;
  const w = Math.cos(hz) * Math.cos(ax), x = Math.cos(hz) * Math.sin(ax), y = Math.sin(hz) * Math.sin(ax), zq = Math.sin(hz) * Math.cos(ax);
  const ang = 2 * Math.acos(Math.max(-1, Math.min(1, w))), sn = Math.sqrt(Math.max(1e-9, 1 - w * w));
  el.style.setProperty("--bb", ang < 1e-4 ? "none" : (x / sn).toFixed(4) + " " + (y / sn).toFixed(4) + " " + (zq / sn).toFixed(4) + " " + ang.toFixed(4) + "rad");
  // Player pin and walk range follow the live position.
  const pin = el.querySelector("[data-pin]"), range = el.querySelector("[data-range]");
  if (pin) { pin.style.left = me.x + "px"; pin.style.top = me.y + "px"; pin.dataset.face = ((geo.moveHeading || 0) + 360) % 360 > 180 ? "left" : "right"; pin.classList.toggle("moving", !!(geo.walk || Object.keys(geo.keys).length)); }
  // Screen-space hero for the close view (no perspective squash), plus the torch light around the player.
  const hero = el.querySelector(".hero3d"), torch = el.querySelector(".torch");
  const lift = Math.max(0, Math.min(1, geo.pitch / PITCH3D));
  if (torch) { torch.style.left = cam.ps.x + "px"; torch.style.top = cam.ps.y + "px"; }
  if (hero) {
    const img = hero.querySelector("img");
    const moving = !!(geo.walk || Object.keys(geo.keys).length || (geo.movedAt && performance.now() - geo.movedAt < 700));
    hero.classList.toggle("moving", moving);
    // Travel direction relative to the camera: back view when walking away, front toward, side (mirrored when walking left).
    const rel = (((geo.moveHeading || 0) + geo.bearing) % 360 + 540) % 360 - 180;
    const face = !moving || Math.abs(rel) < 35 ? "away" : Math.abs(rel) > 145 ? "toward" : rel < 0 ? "left" : "right";
    const view = face === "away" ? "back" : face === "toward" ? "front" : "side", look = playerLook();
    const src = classAvatarArt(look.cls, look.gender, view);
    if (!img.onerror) img.onerror = () => { const w = img.dataset.want || ""; if (/\.webp$/.test(w)) { classAvatarArt.noWebp[w] = true; img.dataset.want = ""; return; } const m = /player\/(\w+)_f\//.exec(w); if (m) { classAvatarArt.noF[m[1]] = true; img.dataset.want = ""; } };
    if (img.dataset.want !== src) { img.dataset.want = src; img.setAttribute("src", src); }
    hero.dataset.view = view;
    hero.dataset.face = face;
    hero.dataset.cls = state.className || "";
    hero.querySelector("small").textContent = state.name || "";
    hero.style.left = cam.ps.x + "px"; hero.style.top = cam.ps.y + "px";
    hero.style.opacity = lift < 0.35 || (gl3d.stats && gl3d.stats.avatar3d && gl3d.full) ? 0 : ((lift - 0.35) / 0.65).toFixed(2); // the 3D ArtBot avatar replaces the DOM hero art
    hero.style.setProperty("--hs", (0.8 + 0.2 * lift).toFixed(3));
  }
  if (pin) pin.style.opacity = lift > 0.35 ? 0 : 1;
  el.classList.toggle("avatar3d", !!(gl3d.full && gl3d.stats && gl3d.stats.avatar3d)); // 3D torch light replaces the DOM torch glow (it washed out the avatar)
  if (gl3d.full && gl3d.stats && gl3d.stats.avatar3d) enableUiArt();
  placeSprites(el, cam, me);
  // World scale for the close view: px per metre, so a 1.8 m figure is ~22% of the screen at zoom 18.
  // Close view: the player is ~24% of the screen at z18 and grows ~6% per zoom step (chase camera).
  const share = shareFor(world.zoom);
  el.style.setProperty("--u", (share * cam.H / 1.8).toFixed(2) + "px");
  if (range) {
    const mpp = 156543.03392 * Math.cos(stand().lat * Math.PI / 180) / (2 ** zp());
    const size = (180 / mpp) * 2;
    range.style.left = me.x + "px"; range.style.top = me.y + "px"; range.style.width = size + "px"; range.style.height = size + "px";
  }
  paintTarget(me);
  // Close view: the WebGL realm replaces tiles, ground texture and the SVG realm entirely.
  const glOn = glFrame(el, cam);
  // At life-size close zoom the raster tiles and the SVG realm would be thousands of px per tile, far too
  // heavy to paint: they are skipped and the WebGL world (or, without WebGL, a themed ground) replaces them.
  // Only fall back to the flat themed ground when the WebGL realm can't take over (no GL / disabled); while the
  // close camera is still pitching in, keep the streets drawn so startup never shows an empty dark field.
  const deep = geo.third && zp() > 20.5 && (gl3d.failed || el.dataset.gl === "off" || !el.querySelector(".gl3d") || zp() > 22.5);
  el.classList.toggle("deep", deep);
  if (glOn || deep) {
    el.querySelectorAll(".sprites .realm-house").forEach((n) => n.remove()); realm.houseKey = "gl";
    return;
  }
  // Tiles + geo overlay cover everything the camera can see.
  const pts = [[0, 0], [cam.W, 0], [0, cam.H], [cam.W, cam.H]].map(([sx, sy]) => screenToPlane(sx, sy, cam));
  const minX = Math.min(...pts.map((q) => q.x)) + me.x, maxX = Math.max(...pts.map((q) => q.x)) + me.x;
  const minY = Math.min(...pts.map((q) => q.y)) + me.y, maxY = Math.max(...pts.map((q) => q.y)) + me.y;
  buildTiles(minX + geo.anchor.x, maxX + geo.anchor.x, minY + geo.anchor.y, maxY + geo.anchor.y);
  drawRealm(el, { minX, maxX, minY, maxY });
  const layer = el.querySelector(".sprites");
  if (layer && realm.houseKey !== realm.drawKey) {
    realm.houseKey = realm.drawKey;
    layer.querySelectorAll(".realm-house").forEach((n) => n.remove());
    realmHouseSprites(me).forEach((n) => layer.appendChild(n));
    placeSprites(el, cam, me);
  }
}
// Loading pass (Dec 23): on the first load only, off-screen tiles wait until the first real map data (or 4 s),
// so the visible tiles and the assets/osm cells get the slow connection first. Tiles built after release load normally.
const lcHeldTiles = new Set();
const lcTileHold = { released: false };
function lcTilesHolding() { return !lcTileHold.released; }
function lcTileVisible(left, top, tile, wx0, wx1, wy0, wy1) {
  // buildTiles pads the visible range by one tile on each side; the inner box is what the camera can see.
  return left + tile > wx0 + tile && left < wx1 - tile && top + tile > wy0 + tile && top < wy1 - tile;
}
function lcReleaseTile(img) { const src = img.dataset.hold; delete img.dataset.hold; lcHeldTiles.delete(img); if (src && img.isConnected) img.src = src; }
function lcReleaseTiles() {
  if (lcTileHold.released) return;
  lcTileHold.released = true;
  lcHeldTiles.forEach((img) => { const src = img.dataset.hold; delete img.dataset.hold; if (src && img.isConnected) img.src = src; });
  lcHeldTiles.clear();
}
window.addEventListener("lifecraft:mapdata", function lcOnMapData(e) { if (e.detail && e.detail.real) { lcReleaseTiles(); window.removeEventListener("lifecraft:mapdata", lcOnMapData); } });
setTimeout(lcReleaseTiles, 4000);
function buildTiles(wx0, wx1, wy0, wy1) {
  const el = document.getElementById("world"), zz = zp(), z = Math.min(Math.floor(zz), TILEZ), tile = 256 * 2 ** (zz - z), n = 2 ** z;
  let x0 = Math.floor(wx0 / tile) - 1, x1 = Math.floor(wx1 / tile) + 1, y0 = Math.floor(wy0 / tile) - 1, y1 = Math.floor(wy1 / tile) + 1;
  // Hard cap for phones: never more than ~140 tiles.
  while ((x1 - x0 + 1) * (y1 - y0 + 1) > 140) { if (x1 - x0 > y1 - y0) { x0++; x1--; } else { y0++; } }
  const key = [z, x0, x1, y0, y1, geo.anchor.x, geo.anchor.y].join(":");
  if (key === geo.tileKey) return;
  geo.tileKey = key;
  const ground = el.querySelector(".ground");
  const have = new Map([...ground.children].map((img) => [img.dataset.k, img]));
  const frag = document.createDocumentFragment();
  for (let x = x0; x <= x1; x += 1) {
    for (let y = y0; y <= y1; y += 1) {
      if (y < 0 || y >= n) continue;
      const wx = ((x % n) + n) % n, k = z + "/" + x + "/" + y;
      if (have.has(k)) { const kept = have.get(k); have.delete(k); if (kept.dataset.hold && lcTileVisible(x * tile, y * tile, tile, wx0, wx1, wy0, wy1)) lcReleaseTile(kept); continue; }
      const remote = `https://tile.openstreetmap.org/${z}/${wx}/${y}.png`;
      const local = LOCAL_TILES.has(`${z}/${wx}_${y}`) ? `assets/tiles/${z}/${wx}_${y}.png` : remote;
      const img = document.createElement("img");
      img.className = "tile"; img.alt = ""; img.width = tile; img.height = tile; img.decoding = "async";
      if (tile !== 256) { img.style.width = tile + "px"; img.style.height = tile + "px"; }
      img.dataset.k = k; img.dataset.raw = local; img.dataset.remote = local === remote ? "" : remote;
      img.dataset.stained = abyssCache.has(local) ? "1" : "";
      img.onerror = function () { if (this.dataset.remote) { this.dataset.raw = this.dataset.remote; this.src = this.dataset.remote; this.dataset.remote = ""; } };
      img.style.left = (x * tile - geo.anchor.x) + "px"; img.style.top = (y * tile - geo.anchor.y) + "px";
      const tileSrc = abyssCache.get(local) || local;
      const tileVis = lcTileVisible(x * tile, y * tile, tile, wx0, wx1, wy0, wy1);
      if (lcTilesHolding() && !tileVis) { img.dataset.hold = tileSrc; lcHeldTiles.add(img); } // first load: off-screen ring waits for map data
      else { img.src = tileSrc; if (lcTilesHolding() && tileVis) img.fetchPriority = "high"; }
      frag.appendChild(img);
    }
  }
  have.forEach((img) => img.remove());
  ground.appendChild(frag);
  // Geo-anchored Sanctuary overlay: same footprint as the tiles, texture pinned to world pixels.
  const geoLayer = el.querySelector(".geo-overlay");
  const left = x0 * tile - geo.anchor.x, top = y0 * tile - geo.anchor.y, w = (x1 - x0 + 1) * tile, h = (y1 - y0 + 1) * tile;
  const s = 2 ** (zp() - 16), crack = 680 * s, mask = 520 * s, veins = 900 * s;
  const off = (v, size) => (-(((v % size) + size) % size)).toFixed(1) + "px";
  const wx = x0 * tile, wy = y0 * tile;
  geoLayer.style.cssText = `left:${left}px;top:${top}px;width:${w}px;height:${h}px;` +
    `background-size:${crack}px ${crack}px, ${mask}px ${mask}px, ${veins}px ${veins}px;` +
    `background-position:${off(wx, crack)} ${off(wy, crack)}, ${off(wx, mask)} ${off(wy, mask)}, ${off(wx, veins)} ${off(wy, veins)};`;
  geoLayer.dataset.anchor = (wx / s).toFixed(0) + "," + (wy / s).toFixed(0);
}
function paintTarget(me) {
  const el = document.getElementById("world"), t = el.querySelector(".walk-target"), line = el.querySelector(".walk-line");
  if (!t || !line) return;
  if (!geo.target) { t.hidden = true; line.hidden = true; return; }
  const q = planePoint(geo.target.lat, geo.target.lng);
  t.hidden = false; t.style.left = q.x + "px"; t.style.top = q.y + "px";
  const dx = q.x - me.x, dy = q.y - me.y, len = Math.hypot(dx, dy);
  line.hidden = len < 4;
  line.style.left = me.x + "px"; line.style.top = me.y + "px"; line.style.width = len + "px";
  line.style.transform = "rotate(" + Math.atan2(dy, dx) + "rad)";
}
function paintNote() {
  const n = document.querySelector("#world [data-geo-note]");
  if (!n) return;
  const mode = geoMode();
  const realmNote = realm.failed && !document.querySelector("#world.realm-on") ? " Map details couldn't load, so you see the basic map. Retrying soon." + (geo.third ? " The close view shows a placeholder village meanwhile." : "") : "";
  n.textContent = (mode === "sim" ? "DEV · simulated walking: arrows / WASD / pad, or tap to walk. " + (geo.gps ? "GPS seen." : "") : geo.note) + realmNote;
  n.dataset.mode = mode;
  const f = document.querySelector("#world [data-act=geo-follow]");
  if (f) f.hidden = !!geo.gps || geo.waiting;
}
// 2D map deep art (cottage / cache / horde / realm-house cut-outs, ~6 MB) is deferred: at boot it held the load event
// for tens of seconds on Fast 3G and is never visible while the 3D view owns the screen. Until boot settles (first 3D
// streets, 3D unavailable, or 25 s after load) and whenever gl3d.full, images get a blank src + data-art; artHydrate() swaps them in.
var ART_BLANK = "data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==";
var artGate = { settled: false };
function artDeferred() { return !artGate.settled || (typeof gl3d !== "undefined" && gl3d.full); }
// Lily perf: NPC portraits ship as WebP (~35 KB vs ~200 KB PNG); the PNG twins stay as the fallback for an <img> whose WebP fails.
document.addEventListener("error", (e) => { const t = e.target; if (t && t.tagName === "IMG" && /assets\/npc-[a-z]+\.webp$/.test(t.src || "")) t.src = t.src.replace(/\.webp$/, ".png"); }, true);
function asrc(url) { return artDeferred() ? `src="${ART_BLANK}" data-art="${url}"` : `src="${url}"`; }
function artHydrate() { if (artDeferred()) return; document.querySelectorAll("img[data-art]").forEach((im) => { im.src = im.dataset.art; im.removeAttribute("data-art"); }); }
function artSettle() { if (artGate.settled) return; artGate.settled = true; artHydrate(); }
window.addEventListener("load", () => setTimeout(artSettle, 25000)); // 2D-only / no-WebGL safety net
function paintWorld() {
  const el = document.getElementById("world");
  if (!el) return;
  if (!el.dataset.built) {
    el.dataset.built = "1";
    el.innerHTML = `<div class="stage"><div class="tilt"><div class="plane"><div class="ground"></div><div class="geo-overlay" aria-hidden="true"></div><svg class="realm" aria-hidden="true" width="1" height="1" overflow="visible"></svg><div class="marks"></div><i class="walk-line" hidden></i><i class="walk-target" hidden></i></div></div><i class="horizon" aria-hidden="true"></i></div><canvas class="gl3d" aria-hidden="true"></canvas><div class="sprites"></div><i class="torch" aria-hidden="true"></i><div class="hero3d" aria-hidden="true"><i class="hero-shadow"></i><img class="hero-fig" alt=""><small></small></div><div class="abyss" aria-hidden="true"><i class="abyss-ink"></i><i class="abyss-ash"></i><i class="abyss-fog"></i><i class="abyss-embers"></i></div><button class="nordic-compass" type="button" data-act="compass" aria-label="Nordic compass, magnetic north"><span class="rose"></span><span class="needle"></span><small data-head>N</small></button><div class="world-chrome"><button type="button" data-act="zoom" data-id="in" aria-label="Zoom in">+</button><button type="button" data-act="zoom" data-id="out" aria-label="Zoom out">−</button><button type="button" data-act="recenter" aria-label="Center on you" title="Center on you">◎</button><button type="button" data-act="geo-follow" aria-label="Follow my real location" title="Follow my real location">📍</button><button type="button" data-act="street-names" aria-label="Show or hide street names" title="Street names">Aa</button></div><div class="dev-pad" aria-label="Dev movement"><button type="button" data-act="sim-step" data-id="n" aria-label="North">▲</button><button type="button" data-act="sim-step" data-id="w" aria-label="West">◀</button><button type="button" data-act="sim-step" data-id="e" aria-label="East">▶</button><button type="button" data-act="sim-step" data-id="s" aria-label="South">▼</button></div><p class="geo-note" data-geo-note></p><p class="map-credit"></p>`;
    bindWorld(el);
  }
  el.dataset.zoom = String(world.zoom);
  ensureAnchor();
  paintMarks();
  const credit = el.querySelector(".map-credit");
  if (credit) credit.textContent = "© OpenStreetMap contributors · " + HERE.label;
  paintNote();
  applyCamera();
  geoKick();
  lifeTick();
}
function paintMarks() {
  const el = document.getElementById("world");
  if (!el || !geo.anchor) return;
  const z = zp(), A = geo.anchor;
  const ox = -A.x, oy = -A.y;
  const sc = Math.min(1.6, Math.max(0.2, (z - 15) * 0.45));
  const minDist = 70 * sc;
  const icons = [];
  FIELD.houses.forEach((house, i) => { const pt = project(house.lat, house.lng, z); icons.push({ kind: "house", i, x: pt.x, y: pt.y, data: house }); });
  FIELD.caches.filter((c) => !state.claims["field-" + c.id] && !spawnUsed(c.id) && spawnVisible(c)).forEach((cache) => { const pt = project(cache.lat, cache.lng, z); icons.push({ kind: "cache", x: pt.x, y: pt.y, data: cache }); });
  FIELD.hordes.filter((h) => !state.claims["horde-" + h.id]).forEach((horde) => { const pt = project(horde.lat, horde.lng, z); icons.push({ kind: "horde", x: pt.x, y: pt.y, data: horde }); });
  (FIELD.life || []).forEach((mark) => { const pt = project(mark.lat, mark.lng, z); icons.push({ kind: "life", x: pt.x, y: pt.y, data: mark }); });
  NPCS.concat((window.__act1Npcs || []).filter((n) => !NPCS.some((x) => x.id === n.id))).forEach((npc) => { const pt = project(npc.lat, npc.lng, z); icons.push({ kind: "npc", x: pt.x, y: pt.y, data: npc }); });
  const spaced = spread(icons, minDist);
  const houses = spaced.filter((i) => i.kind === "house").map((i) => `<img class="cottage deep bb" alt="" ${asrc(i.i % 2 ? "assets/cottage-iron-cut.png" : "assets/cottage-ash-cut.png")} style="left:${i.x + ox}px;top:${i.y + oy}px;--s:${sc}">`).join("");
  const caches = spaced.filter((i) => i.kind === "cache").map((i) => `<button class="field-cache deep bb${i.data.loot ? " loot" : ""}${i.data.tour ? " tour" : ""}" data-act="field-cache" data-id="${i.data.id}" aria-label="${esc(i.data.name)}" style="left:${i.x + ox}px;top:${i.y + oy}px;--s:${sc}"><i class="glow"></i><img ${asrc("assets/cache-deep-cut.png")} alt=""><small>${esc(i.data.name)}</small></button>`).join("");
  const hordes = spaced.filter((i) => i.kind === "horde").map((i) => `<button class="horde deep bb" data-act="horde" data-id="${i.data.id}" aria-label="${esc(i.data.name)} · ${i.data.count}" style="left:${i.x + ox}px;top:${i.y + oy}px;--s:${sc}"><i class="aura"></i><img ${asrc(cut(i.data.img))} alt=""><small>${esc(i.data.name)} · ${i.data.count}</small></button>`).join("");
  const life = spaced.filter((i) => i.kind === "life").map((i) => `<button class="life bb ${i.data.kind}" data-act="life" data-id="${i.data.id}" aria-label="${esc(i.data.name)}" style="left:${i.x + ox}px;top:${i.y + oy}px;--s:${sc}"><img ${asrc(cut(i.data.img))} alt=""><small>${esc(i.data.name)}</small></button>`).join("");
  const npcs = spaced.filter((i) => i.kind === "npc").map((i) => {
    const met = state.talks && state.talks[i.data.id];
    const phrase = standingPhrase(i.data);
    return `<button class="npc bb ${met ? "met" : ""}" data-act="talk" data-id="${i.data.id}" data-mark="${esc((met && met.last) || "")}" title="${esc(phrase || i.data.role)}" aria-label="${esc(i.data.name)}" style="left:${i.x + ox}px;top:${i.y + oy}px;--s:${sc}"><img ${deferSrc(figureOf(i.data))} alt="" decoding="async"><small>${esc(i.data.name)}</small></button>`;
  }).join("");
  const marks = LENS.map((p) => { const pt = project(p.lat, p.lng, z); return `<button class="node bb" data-act="lens-poi" data-id="${p.id}" aria-label="${esc(p.skin)}" style="left:${pt.x + ox}px;top:${pt.y + oy}px"><em></em><small>${esc(p.skin)}</small></button>`; }).join("");
  const people = others().map((p) => { const pt = project(p.lat, p.lng, z); const who = speakerById(p.id); const fig = figureOf(who) || "assets/npc-friend.webp"; return `<button class="npc folk bb" data-act="talk" data-id="${esc(p.id)}" aria-label="${esc(p.name)}" style="left:${pt.x + ox}px;top:${pt.y + oy}px;--s:${sc}"><img ${deferSrc(fig)} alt="" decoding="async"><small>${esc(p.name)}</small></button>`; }).join("");
  const extra = [...EXTRA_MARKS.values()].map((m) => { const pt = project(m.lat, m.lng, z); return `<span class="extra-mark bb ${esc(m.className || "")}" data-kind="${esc(m.kind || "")}" data-mark-id="${esc(m.id)}" aria-hidden="true" style="left:${pt.x + ox}px;top:${pt.y + oy}px;--s:${sc}">${m.html ? esc(m.html) : "<i></i>"}</span>`; }).join("");
  const me = planePoint(stand().lat, stand().lng);
  el.querySelector(".marks").innerHTML = `${houses}${caches}${hordes}${life}${npcs}${people}${extra}<i class="range" data-range style="left:${me.x}px;top:${me.y}px"></i><span class="player-pin char bb" data-pin data-cls="${esc(state.className || "Pathfinder")}" style="left:${me.x}px;top:${me.y}px"><img class="fig" ${deferSrc(charArt(state.className, state.level, state.gender))} alt=""><small>${esc(state.name)}</small></span>${marks}`;
  buildSprites(el);
}
// Lily: minimal generic map markers (STALKERS-SPEC hook 2). Used only when Map Bot's LifeCraftMap has no addMarker of its own.
const EXTRA_MARKS = new Map();
const lcMarkerApi = {
  addMarker(m) { if (!m || !m.id || !isFinite(m.lat) || !isFinite(m.lng)) return false; EXTRA_MARKS.set(String(m.id), { ...m, id: String(m.id) }); try { if (document.querySelector("#world .marks")) paintMarks(); } catch {} return true; },
  moveMarker(id, lat, lng) { const m = EXTRA_MARKS.get(String(id)); if (!m) return false; m.lat = lat; m.lng = lng; try { if (document.querySelector("#world .marks")) paintMarks(); } catch {} return true; },
  removeMarker(id) { const ok = EXTRA_MARKS.delete(String(id)); try { if (ok && document.querySelector("#world .marks")) paintMarks(); } catch {} return ok; },
  markers() { return [...EXTRA_MARKS.values()]; }
};
function installMarkerApi() { const M = window.LifeCraftMap; if (!M) return false; for (const k of Object.keys(lcMarkerApi)) if (typeof M[k] !== "function") M[k] = lcMarkerApi[k]; return true; }
document.addEventListener("DOMContentLoaded", () => { if (!installMarkerApi()) { let n = 0; const t = setInterval(() => { if (installMarkerApi() || ++n > 120) clearInterval(t); }, 500); } });
function bindWorld(el) {
  el.addEventListener("load", (e) => { if (e.target.classList && e.target.classList.contains("tile")) stainAbyss(e.target); }, true);
  const pts = new Map();
  let drag = null, dragged = false, pinch = null;
  el.addEventListener("pointerdown", (e) => {
    if (e.target.closest("button, a, input")) return;
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), z: world.zoom }; drag = null; dragged = true; return; }
    dragged = false;
    drag = { x: e.clientX, y: e.clientY, panX: world.panX, panY: world.panY, bearing: geo.manualBearing != null ? geo.manualBearing : -geo.bearing };
    try { el.setPointerCapture(e.pointerId); } catch {}
  });
  el.addEventListener("pointermove", (e) => {
    if (pts.has(e.pointerId)) pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pinch && pts.size === 2) {
      const [a, b] = [...pts.values()]; const r = Math.hypot(a.x - b.x, a.y - b.y) / pinch.d;
      const want = pinch.z + (r > 1.35 ? 1 : r < 0.74 ? -1 : 0);
      if (want !== world.zoom) { setZoom(want); pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), z: world.zoom }; }
      return;
    }
    if (!drag) return;
    if (Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 8) return;
    dragged = true;
    if (geo.third) { geo.manualBearing = (drag.bearing - (e.clientX - drag.x) * 0.35 + 360) % 360; geoKick(); return; }
    world.follow = false;
    world.panX = drag.panX + e.clientX - drag.x;
    world.panY = drag.panY + e.clientY - drag.y;
    applyCamera();
  });
  const end = (e) => {
    pts.delete(e.pointerId);
    if (pts.size < 2) pinch = null;
    if (drag && !dragged && !e.target.closest("button, a, input")) {
      // J16 (Ko, Dec 13): only a direct tap on a horde sprite/button or its red mini-map dot starts a battle.
      // Horde sprites/buttons handle their own taps; a ground tap here always walks.
      tapMap(e);
    }
    drag = null;
  };
  el.addEventListener("pointerup", end);
  el.addEventListener("pointercancel", (e) => { pts.delete(e.pointerId); pinch = null; drag = null; });
  el.addEventListener("wheel", (e) => { e.preventDefault(); setZoom(world.zoom + (e.deltaY < 0 ? 1 : -1)); }, { passive: false });
}
// Tap anywhere on the map. Free/dev mode: walk there. Live GPS: mark a destination
// and draw the path; the real position still drives the character.
function engageHorde(id) {
  if (!id) return false;
  if (typeof requestBattle === "function") return requestBattle(id);
  if (typeof openBattle === "function") { openBattle(id); return true; }
  return false;
}
const HORDE_TAP_PX = 56;
function nearestHordeTap(e, radius) {
  if (!e) return null;
  radius = radius == null ? HORDE_TAP_PX : radius;
  const x = e.clientX, y = e.clientY;
  let best = null, bestD = radius;
  const consider = (el, id) => {
    if (!el || !id || el.hidden || el.classList.contains("occluded") || el.classList.contains("fx-owned")) return;
    if (el.style && el.style.display === "none") return;
    const r = el.getBoundingClientRect();
    if (r.width < 2 && r.height < 2) return;
    const vis = typeof getComputedStyle === "function" ? getComputedStyle(el) : null;
    if (vis && (vis.visibility === "hidden" || vis.pointerEvents === "none")) return;
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    const inside = x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
    const d = inside ? 0 : Math.hypot(x - cx, y - cy);
    if (d <= bestD) { bestD = d; best = id; }
  };
  document.querySelectorAll("#world .fx-tap.fx-horde, #world .sprites .sprite.horde, #world .marks .horde").forEach((el) => consider(el, el.dataset && el.dataset.id));
  return best;
}
function tapMap(e) {
  const el = document.getElementById("world");
  const rect = el.getBoundingClientRect();
  const cam = camera();
  const q = screenToPlane(e.clientX - rect.left, e.clientY - rect.top, cam);
  const z = zp(), P = project(stand().lat, stand().lng, z);
  const dest = unproject(P.x + q.x, P.y + q.y, z);
  world.gated = "";
  // Tap-to-move works for every player, GPS or not (it was ?dev=1 / no-GPS only); a real GPS move still relocates the figure.
  geo.target = null;
  world.follow = true; world.panX = 0; world.panY = 0;
  walkTo(dest);
}
function simStep(dir) {
  const p = stand(), m = 12;
  const d = { n: [0, m], s: [0, -m], e: [m, 0], w: [-m, 0] }[dir];
  if (!d) return;
  const b = (geo.third ? -geo.bearing : 0) * Math.PI / 180;
  const ee = d[0] * Math.cos(b) + d[1] * Math.sin(b), nn = -d[0] * Math.sin(b) + d[1] * Math.cos(b);
  walkTo(shift(p.lat, p.lng, ee, nn), { dur: 180 });
}
function askCompass() {
  const start = () => {
    if (askCompass.bound) return;
    askCompass.bound = true;
    const apply = (e) => {
      // perf/smooth-play: only real compass headings. Android Chrome also fires plain "deviceorientation" with a RELATIVE
      // alpha (absolute=false, arbitrary zero); taking it too made geo.compass flip between two headings every event,
      // so the chase camera swung back and forth once the compass was turned on.
      const heading = compassHeading(e);
      if (heading == null) return;
      if (!feedCompass(heading)) return; if (geo.third) geoKick();
      const shown = geo.compass;
      const needle = document.querySelector(".nordic-compass .needle");
      const label = document.querySelector("[data-head]");
      if (needle) needle.style.transform = "rotate(" + (-shown) + "deg)";
      if (label) label.textContent = Math.round(shown) + "°";
    };
    window.addEventListener("deviceorientationabsolute", apply, true);
    window.addEventListener("deviceorientation", apply, true);
  };
  if (iosCompassAsk()) {
    DeviceOrientationEvent.requestPermission().then((ok) => ok === "granted" ? start() : toast("Compass declined. Magnetic north stays unmarked.")).catch(() => toast("Compass declined. Magnetic north stays unmarked."));
    return;
  }
  start();
}
function seekFix() {
  if (!navigator.geolocation) return;
  navigator.geolocation.watchPosition((pos) => {
    HERE.lat = pos.coords.latitude;
    HERE.lng = pos.coords.longitude;
    HERE.label = "Your location";
    HERE.accuracy = Math.round(pos.coords.accuracy || 0);
    world.key = "";
    if (world.follow) paintWorld();
    const note = document.querySelector("[data-fix]");
    if (note) note.textContent = "Fix within " + HERE.accuracy + " m. The map is the ground under the scrolls.";
  }, () => {}, { enableHighAccuracy: true, maximumAge: 20000, timeout: 8000 });
}
function placeLens() {
  return LENS.map((p) => {
    const me = stand();
    const east = (p.lng - me.lng) * 111320 * Math.cos(me.lat * Math.PI / 180);
    const north = (p.lat - me.lat) * 111320;
    return { ...p, east, north, distance: meters(me, p), x: 50 + east / 70, y: 50 - north / 70 };
  });
}
function viewLens() {
  const marks = placeLens().slice().sort((a, b) => a.distance - b.distance);
  return `
    <section class="play-hud">
      <aside class="panel lens-key">
        <div class="eyebrow">PLAY FIELD</div>
        <h2>${esc(HERE.label)}</h2>
        <p>The map behind this scroll is the ground you are on. Caches sit on that ground, the way a supply drop sits on a live map. People in gold frames will talk if you tap them. A choice can leave a quest or a memory. Stepping back takes nothing. Within 180 m the place can seal itself. Skip still costs nothing.</p>
        <p class="note" data-fix>${HERE.accuracy ? "Fix within " + HERE.accuracy + " m." : "Waiting for a device fix. Mill Woods stays on the map until then."}</p>
        ${marks.map((p) => `<button class="lens-row" data-act="lens-poi" data-id="${p.id}"><strong>${p.skin}</strong><small>${p.distance} m · ${p.quest}</small></button>`).join("")}
        <div class="actions"><button class="ghost" data-act="recenter">Center on you</button><button class="primary" data-act="fix">Read this place</button></div>
      </aside>
    </section>`;
}
function openLens(id) {
  const p = placeLens().find((item) => item.id === id);
  if (!p) return;
  const modal = document.getElementById("modal");
  modal.hidden = false;
  modal.innerHTML = `<div class="cache"><div class="ink"><div class="eyebrow">${p.distance} m · ${p.kind}</div><h2>${p.skin}</h2><p class="note">${p.lore}</p><p class="note">Quest: ${p.quest}. Cache: ${p.cache}, appearance only. Skip leaves every earned reward where it is.</p><div class="actions"><button class="ghost" data-act="close">Skip this place</button><button class="primary" data-act="ar" data-id="${p.id}">Open the AR claim</button></div></div></div>`;
}
function sheet() { return LifeCraftEngine.totals(state); }
function gearLine(id) {
  const gear = GEAR.find((item) => item.id === id);
  if (!gear) return "a classed piece";
  const stats = Object.entries(gear.stats).map(([name, value]) => name + " " + value).join(" · ");
  return gear.name + " · " + gear.class + " · " + stats;
}
function statLine() {
  const { stats, build, attune } = sheet();
  return build + " build · Might " + stats.Might + " · Sight " + stats.Sight + " · Craft " + stats.Craft + " · Bond " + stats.Bond + " · Ward " + stats.Ward + (attune ? " · " + attune + " attuned +15%" : "");
}
function viewArmory() {
  const { stats, build, attune } = sheet();
  const worn = SLOTS.map((slot) => {
    const item = GEAR.find((g) => g.id === state.equipped[slot]);
    return `<button class="slot" data-act="cycle" data-id="${slot}"><img src="${item ? item.img : "assets/fiber-edge.jpg"}" alt=""><span><small>${slot}</small><strong>${item ? item.name : "Empty"}</strong><em>${item ? item.buff : "Open"}</em></span></button>`;
  }).join("");
  const jewels = ["ring", "necklace"].map((slot) => {
    const item = (state.trinkets || []).find((piece) => (piece.id || piece.baseItemID) === state.equipped[slot]);
    return `<button class="slot" data-act="cycle-jewel" data-id="${slot}"><img src="${item ? item.img : "assets/fiber-edge.jpg"}" alt=""><span><small>${slot}</small><strong>${item ? item.name : "Empty"}</strong><em>${item ? item.buff : "Open"}</em></span></button>`;
  }).join("");
  const sockets = [0, 1, 2].map((i) => {
    const item = GEAR.find((g) => g.id === (state.runes || [])[i]);
    return `<button class="slot" data-act="wear" data-id="${item ? item.id : ""}"><img src="${item ? item.img : "assets/rune-light-sm.webp"}" alt=""><span><small>rune ${i + 1}</small><strong>${item ? item.name : "Empty"}</strong><em>${item ? item.buff : "Open socket"}</em></span></button>`;
  }).join("");
  const bars = Object.entries(stats).map(([name, value]) => `<div class="bar"><span>${name}</span><i style="width:${Math.min(100, value * 8)}%"></i><b>${value}</b></div>`).join("");
  const wardrobe = ["Necromancer", "Sorcerer", "Assassin", "Barbarian", "Holy Knight"].map((name) => {
    const pieces = SLOTS.map((slot) => {
      const items = GEAR.filter((item) => item.class === name && item.slot === slot).map((item) => {
        const owned = (state.owned || []).includes(item.id);
        const on = state.equipped[item.slot] === item.id;
        const ready = state.level >= item.level; // level is the only wear gate (engine canWear)
        const lock = !owned ? "In a cache" : !ready ? "Lvl " + item.level : item.buff;
        return `<button class="ward ${on ? "on" : ""} ${ready && owned ? "" : "locked"}" data-act="wear" data-id="${item.id}"><img src="${item.img}" alt=""><small>${item.name}</small><em>${lock}</em></button>`;
      }).join("");
      return `<div class="slot-row"><i>${slot}</i>${items}</div>`;
    }).join("");
    return `<div class="class-set"><b><img class="class-thumb" data-cls="${esc(name)}" src="${charArt(name, state.level, state.gender)}" alt="">${name}</b>${pieces}</div>`;
  }).join("");
  const runes = GEAR.filter((item) => item.kind === "rune").map((item) => {
    const owned = (state.owned || []).includes(item.id);
    const on = (state.runes || []).includes(item.id);
    const ready = state.level >= item.level; // level is the only wear gate (engine canWear)
    const lock = !owned ? "In a cache" : !ready ? "Lvl " + item.level : item.buff;
    return `<button class="ward ${on ? "on" : ""} ${ready && owned ? "" : "locked"}" data-act="wear" data-id="${item.id}"><img src="${item.img}" alt=""><small>${item.name}</small><em>${on ? "Set · " + item.buff : lock}</em></button>`;
  }).join("");
  return `<section class="armory">
    <div class="panel">
      <div class="eyebrow">DRESS THE PATH</div>
      <img class="char-portrait armory-portrait" data-cls="${esc(state.className || "")}" ${deferSrc(portrait())} alt="${esc(state.className || "")} figure">
      <h2>${esc(build)}</h2>
      <p>${statLine()}. Stats change the look of the build and tint a matching pillar. They never reduce a mismatched action, and they are not a diagnosis.</p>
      <div class="doll">${worn}${jewels}${sockets}</div>
    </div>
    <aside class="panel">
      <div class="eyebrow">CLASS STATS</div>
      <h2>${attune ? attune + " attuned" : "No single lead"}</h2>
      <div class="bars">${bars}</div>
      <p class="note">Armor, weapons, relics, and runes keep their class. A cache can also drop a ring, a necklace, a quest item, or another quest. Jewel buffs are small and never required. An empty ring or socket costs nothing.</p>
      <div class="wardrobe">${wardrobe}<div class="class-set"><b>Runes · ${(state.runes || []).length}/3</b><div class="slot-row"><i>rune</i>${runes}</div></div><div class="class-set"><b>Jewels</b>${(state.trinkets || []).slice(0, 4).map((item) => `<button class="ward ${rarityCls(item.rarity)} lc-chip ${state.equipped[item.slot] === item.baseItemID ? "on" : ""}" data-act="wear-jewel" data-id="${item.baseItemID}"><img src="${item.img}" alt=""><small>${esc(item.name)}</small><em>${esc(item.slot)} · ${esc(item.buff)}</em></button>`).join("") || "<p class=\"note\">Rings and necklaces arrive in a sealed cache.</p>"}</div><div class="class-set gear-copies"><b>Gear copies · ${Object.keys(state.gearItems || {}).length}</b>${Object.values(state.gearItems || {}).sort((a, b) => (b.at || 0) - (a.at || 0)).slice(0, 12).map((c) => itemTile(c, { wear: true, on: (state.gearEquip || {})[c.kind === "rune" ? "rune:" + c.baseItemID : c.slot] === c.uniqueItemID })).join("") || "<p class=\"note\">Each drop is its own copy with its own rolls.</p>"}</div><div class="class-set"><b>Quest items</b>${(state.questItems || []).map((item) => `<div class="win"><span>${esc(item.name)}</span><b>${esc(item.text)}</b></div>`).join("") || "<p class=\"note\">Quest items stay after a cache is opened. A first word with someone in the hall leaves a keepsake, not a score.</p>"}</div></div>
    </aside>
  </section>`;
}
function sensorPlan(q) {
  if (q.pillar === "Body") return { kind: "motion", need: 20, unit: "steps of motion", note: "Walk or move. The device counts motion. It is a guide, not a measure of worth." };
  if (q.pillar === "Mind") return { kind: "time", need: 60, unit: "seconds of stillness", note: "A minute of quiet. The timer runs while this plate is open." };
  return { kind: "time", need: 30, unit: "seconds", note: "A short hold. Record whenever the action is done." };
}
function openSeal(id) {
  const q = state.quests.find((item) => item.id === id);
  if (!q) return;
  const plan = sensorPlan(q);
  const modal = document.getElementById("modal");
  modal.hidden = false;
  modal.dataset.quest = id;
  modal.innerHTML = `<div class="cache"><div class="eyebrow">CACHE SEAL · ${plan.kind.toUpperCase()}</div><h2>${esc(q.title)}</h2><p class="note">${esc(q.text)} ${plan.note} Accept starts the measure. Decline leaves the seal open and costs nothing.</p><div class="sense"><i data-sense style="width:0%"></i></div><p class="seal-read" data-seal>Waiting</p><div class="actions"><button class="ghost" data-act="decline-seal" data-id="${id}">Decline</button><button class="ghost" data-act="accept-seal" data-id="${id}">Accept</button><button class="primary" data-act="record" data-id="${id}">I did it · record</button></div><p class="note">No sensor needed. The manual record always counts in full.</p></div>`;
}
function askSensor(kind, then) {
  if (DEV) return then(true);
  state.sensors = state.sensors || { place: null, motion: null, camera: null };
  if (state.sensors[kind] === "granted") return then(true);
  if (state.sensors[kind] === "declined") return then(false);
  const names = { place: "this device's place", motion: "motion", camera: "the camera" };
  const modal = document.getElementById("modal");
  modal.hidden = false;
  modal.innerHTML = `<div class="cutscene"><div class="eyebrow">SENSOR</div><h2>Allow ${names[kind]}?</h2><p class="note">It can show progress on a quest or move you on the Lens. It is never a measure of worth. Declining leaves the manual record, and nothing is taken.</p><div class="actions"><button class="ghost" data-act="sensor-no" data-id="${kind}">Decline</button><button class="ghost" data-act="ar-sensor" data-id="${kind}">Open the AR claim</button><button class="primary" data-act="sensor-yes" data-id="${kind}">Allow</button></div></div>`;
  askSensor.pending = then;
}
function watchQuest(id) {
  const q = state.quests.find((item) => item.id === id);
  if (!q) return;
  const plan = sensorPlan(q);
  let got = 0;
  state.watching = state.watching || {};
  state.watching[id] = { kind: plan.kind, need: plan.need, got: 0 };
  if (DEV) { delete state.watching[id]; record(id, "dev"); return; }
  const done = () => {
    stop();
    delete state.watching[id];
    record(id, plan.kind);
    const title = q.title + " is complete";
    toast(title);
    if (window.Notification && Notification.permission === "granted") {
      new Notification("LifeCraft", { body: title });
    } else if (window.Notification && Notification.permission !== "denied") {
      Notification.requestPermission().then((ok) => { if (ok === "granted") new Notification("LifeCraft", { body: title }); });
    }
  };
  const paint = () => {
    state.watching[id].got = got;
    const read = document.querySelector("[data-seal]");
    const bar = document.querySelector("[data-sense]");
    if (read) read.textContent = Math.min(got, plan.need) + " / " + plan.need + " " + plan.unit;
    if (bar) bar.style.width = Math.min(100, got / plan.need * 100) + "%";
    if (got >= plan.need) done();
  };
  const stop = () => { clearInterval(watchQuest.timer); window.removeEventListener("devicemotion", onMotion); };
  const onMotion = (e) => {
    const a = e.accelerationIncludingGravity || e.acceleration;
    if (a && Math.hypot(a.x || 0, a.y || 0, a.z || 0) > 12) { got += 1; paint(); }
  };
  if (plan.kind === "motion") window.addEventListener("devicemotion", onMotion);
  else watchQuest.timer = setInterval(() => { got += 1; paint(); }, 1000);
  paint();
}
function openPlaceSeal(id) {
  const p = placeLens().find((item) => item.id === id);
  if (!p) return;
  const modal = document.getElementById("modal");
  modal.hidden = false;
  modal.dataset.place = id;
  modal.innerHTML = `<div class="cache"><div class="eyebrow">${p.distance} m FROM THE MARK</div><h2>${p.skin}</h2><p class="note">${gearLine(p.gear)}. Within 180 m the place seals the cache and rolls a drop: armor, a weapon, a rune, a ring, a necklace, a quest item, or another quest. Motion can seal it from here. Skip still costs nothing.</p><p class="seal-read" data-seal>Waiting for a place fix or a motion seal.</p><div class="actions"><button class="ghost" data-act="fix" data-id="${id}">Read this place</button><button class="ghost" data-act="motion" data-id="${id}">Seal with motion</button><button class="ghost" data-act="ar" data-id="${id}">Camera claim</button>${DEV ? `<button class="primary" data-act="record-place" data-id="${id}">DEV · record now</button>` : ""}</div></div>`;
}
function sealNote(text) {
  const node = document.querySelector("[data-seal]");
  if (node) node.textContent = text;
}
function keepDrop(drop) {
  if (!drop) return;
  state.trinkets = state.trinkets || [];
  state.questItems = state.questItems || [];
  state.owned = state.owned || [];
  if (drop.kind === "necklace" || drop.kind === "ring") {
    state.trinkets.unshift(drop);
    // Diablo-style: a new jewel lands in the backpack and is only worn straight away into an empty slot or as an upgrade.
    if (!state.equipped[drop.slot] || !window.LCGear || LCGear.powerDelta("j:" + (drop.id || drop.baseItemID)) > 0) state.equipped[drop.slot] = drop.id || drop.baseItemID;
    return;
  }
  if (drop.kind === "quest-item") {
    state.questItems.unshift(drop);
    return;
  }
  if (drop.kind === "quest" && drop.quest) {
    state.quests.unshift(drop.quest);
    return;
  }
  if (drop.baseItemID && !state.owned.includes(drop.baseItemID)) state.owned.push(drop.baseItemID);
  const gear = GEAR.find((item) => item.id === drop.baseItemID);
  if (!gear) return;
  // Per-copy gear (GEAR-RANDOM-SPEC §5.2): every copy keeps its own rolls, keyed by uniqueItemID.
  state.gearItems = state.gearItems || {}; state.gearEquip = state.gearEquip || {};
  if (drop.uniqueItemID) state.gearItems[drop.uniqueItemID] = { uniqueItemID: drop.uniqueItemID, baseItemID: drop.baseItemID, name: drop.name, slot: gear.slot, kind: gear.kind, img: drop.img || gear.img, rarity: drop.rarity || gear.rarity || "Common", ilvl: drop.ilvl || gear.level, rolls: drop.rolls || [], lines: drop.lines || [], at: Date.now() };
  if (state.gearRolls) delete state.gearRolls[drop.baseItemID]; // superseded by the copy
  // Auto-wear only into an empty slot / free rune socket, or when the new copy is an upgrade (LCGear power check);
  // otherwise it waits in the backpack with its comparison tooltip instead of silently replacing a better piece.
  const filled = gear.kind === "rune" ? (state.runes || []).length >= 3 : !!(state.equipped || {})[gear.slot];
  const auto = !filled || !window.LCGear || !drop.uniqueItemID || LCGear.powerDelta("g:" + drop.uniqueItemID) > 0;
  const result = LifeCraftEngine.claimGear(state, gear.id, { noEquip: !auto });
  if (result.success) {
    state = { ...state, ...result.updatedUser };
    if (drop.uniqueItemID && auto) wearCopySlot(drop.uniqueItemID);
  }
}
// The equipped copy per slot (runes: "rune:<id>"); the engine still equips by baseItemID.
function wearCopySlot(uid) {
  const c = state.gearItems && state.gearItems[uid]; if (!c) return;
  state.gearEquip = state.gearEquip || {};
  if (c.kind === "rune") { if ((state.runes || []).includes(c.baseItemID)) state.gearEquip["rune:" + c.baseItemID] = uid; return; }
  if ((state.equipped || {})[c.slot] === c.baseItemID) state.gearEquip[c.slot] = uid;
}
function wearCopy(uid) {
  const c = state.gearItems && state.gearItems[uid]; if (!c) return;
  if (c.kind !== "rune" && (state.equipped || {})[c.slot] !== c.baseItemID) {
    const r = LifeCraftEngine.equip(state, GEAR.find((g) => g.id === c.baseItemID));
    if (r && !r.success) return toast(r.error);
    if (r && r.success) state = { ...state, ...r.updatedUser };
  }
  wearCopySlot(uid); save(); render();
}
function rarityCls(r) { return window.LCBattle && LCBattle.rarityClass ? LCBattle.rarityClass(r) : "lc-rarity lc-rarity-" + String(r || "common").toLowerCase(); }
function itemTile(item, opts) {
  const statIc = (l) => (/% Attack\b/.test(l) ? `<img class="lc-r-icon" src="assets/stat-attack.webp" alt="" onerror="this.remove()">` : "");
  const lines = (item.lines || []).length ? `<ul class="lc-r-lines">${item.lines.map((l) => `<li>${statIc(l)}${esc(l)}</li>`).join("")}</ul>` : "";
  const lvl = item.ilvl || item.itemLevel;
  return `<div class="win lc-chip ${rarityCls(item.rarity)} inv-item" data-uid="${esc(item.uniqueItemID || item.id || "")}"><span class="lc-r-name">${esc(item.name)}</span><span class="lc-r-badge">${esc(item.rarity || "Common")}${lvl ? ` <small>Item level ${lvl}</small>` : ""}</span>${lines}${opts && opts.wear ? `<button class="ghost" data-act="wear-copy" data-id="${esc(item.uniqueItemID)}">${opts.on ? "Worn" : "Wear this copy"}</button>` : ""}</div>`;
}
// Save migration gearVer 1 (GEAR-RANDOM-SPEC §5.5), idempotent: every gear/jewel without rolls gets one deterministic
// roll seeded from its id at ilvl = its level, keeping its rarity; gearRolls move into gearItems copies.
function migrateGear(s) {
  if (!s || s.gearVer >= 1) return s;
  const B = window.LCBattle; if (!B || !B.rollGear || !B.mulberry32) return s;
  const hash = (t) => { let h = 2166136261; t = String(t); for (let i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; };
  const fill = (it, lvl) => {
    if (!it || (it.rolls && it.rolls.length)) return;
    const rar = (B.RARITY_ORDER || []).includes(it.rarity) ? it.rarity : "Common";
    const C = B.HORDE_CONFIG.loot, below = C.ilvlBelow, above = C.ilvlAbove; C.ilvlBelow = 0; C.ilvlAbove = 0;
    let g; try { g = B.rollGear(lvl || 1, B.mulberry32(hash(it.uniqueItemID || it.id || it.baseItemID || it.name)), { rarity: rar }); } finally { C.ilvlBelow = below; C.ilvlAbove = above; }
    Object.assign(it, { ilvl: g.ilvl, itemLevel: g.ilvl, rarity: rar, rolls: g.rolls, lines: g.lines, randomized: 1 });
  };
  s.gearItems = s.gearItems || {}; s.gearEquip = s.gearEquip || {};
  (s.trinkets || []).forEach((t) => fill(t, t.level || s.level));
  (s.inventory || []).forEach((d) => { if (d && (d.type === "GEAR" || d.type === "JEWEL")) fill(d, d.level || s.level); });
  // one copy per owned catalog gear piece (equipped ones become the worn copy)
  (s.owned || []).forEach((id) => {
    const g = GEAR.find((x) => x.id === id); if (!g) return;
    if (Object.values(s.gearItems).some((c) => c.baseItemID === id)) return;
    const uid = "mig-" + id, prev = s.gearRolls && s.gearRolls[id];
    const c = { uniqueItemID: uid, baseItemID: id, name: g.name, slot: g.slot, kind: g.kind, img: g.img, rarity: (prev && prev.rarity) || g.rarity || "Common", ilvl: (prev && prev.ilvl) || g.level || 1, rolls: (prev && prev.rolls) || [], lines: [], at: 0 };
    if (prev && prev.rolls) c.lines = prev.rolls.map((r) => { const S = B.HORDE_CONFIG.loot.stats[r.k]; return S ? `+${r.v}${S.unit} ${S.label}` : ""; }).filter(Boolean);
    else fill(c, g.level || 1);
    s.gearItems[uid] = c;
    if (g.kind === "rune" ? (s.runes || []).includes(id) : (s.equipped || {})[g.slot] === id) s.gearEquip[g.kind === "rune" ? "rune:" + id : g.slot] = uid;
  });
  delete s.gearRolls;
  s.gearVer = 1;
  return s;
}
function decorateDrop(drop) { try { if (drop && window.LCBattle && LCBattle.decorateReveal) LCBattle.decorateReveal(drop); } catch {} }
function today() { return new Date().toISOString().slice(0, 10); }
function finishPlace(id, seal) {
  const p = placeLens().find((item) => item.id === id);
  if (!p) return;
  const claimed = state.claims[id] === today();
  const asked = GEAR.find((item) => item.id === p.gear && item.level <= state.level);
  const rolled = LifeCraftEngine.generateLoot(state, { pillar: "Body", type: "Personal" });
  const gearId = asked ? asked.id : (GEAR.some((item) => item.id === rolled.baseItemID) ? rolled.baseItemID : "");
  const result = gearId ? LifeCraftEngine.claimGear(state, gearId) : { success: true, updatedUser: state, gear: { name: rolled.name } };
  if (!result.success) return toast(result.error);
  state = { ...state, ...result.updatedUser };
  if (!claimed) {
    state.xp += p.xp;
    state.coins += p.coins;
    state.history.unshift({ title: p.quest, pillar: "Body", xp: p.xp, seal });
    state.claims[id] = today();
    var drop = LifeCraftEngine.generateLoot(state, { pillar: "Body", type: "Personal" });
    state.inventory = state.inventory || [];
    state.inventory.unshift(drop);
    keepDrop(drop);
    while (state.xp >= LifeCraftEngine.xpToNext(state.level) && !(window.LCBattle && LCBattle.activeGate && LCBattle.activeGate(state) === state.level)) {
      state.xp -= LifeCraftEngine.xpToNext(state.level);
      state.level += 1;
      state.talents = (state.talents || 0) + 1;
    }
  }
  save();
  tone("loot"); window.LifeCraftSound && LifeCraftSound.play(claimed ? "loot" : "quest-complete");
  toast(claimed ? result.gear.name + " worn again. Today's cache was already open." : result.gear.name + " sealed by " + seal + ". Drop: " + (drop ? drop.name : "kept") + ".");
  document.getElementById("modal").hidden = true;
}
function readFix(placeId) {
  if (DEV) { if (placeId) return finishPlace(placeId, "dev"); const qid = document.getElementById("modal").dataset.quest; if (qid) return record(qid, "dev"); return; }
  sealNote("Asking the device for a place fix…");
  if (!navigator.geolocation) return sealNote("This browser has no place fix. Record the action anyway.");
  navigator.geolocation.getCurrentPosition((pos) => {
    HERE.lat = pos.coords.latitude;
    HERE.lng = pos.coords.longitude;
    HERE.label = "Your location";
    HERE.accuracy = Math.round(pos.coords.accuracy || 0);
    onFix(pos);
    if (geo.watch == null) startGps();
    const here = { lat: pos.coords.latitude, lng: pos.coords.longitude };
    if (placeId) {
      const p = placeLens().find((item) => item.id === placeId);
      const away = meters(here, p);
      if (away <= 180) {
        sealNote("Place seal lit. " + away + " m from " + p.skin + ".");
        finishPlace(placeId, "place");
      } else sealNote(away + " m from " + p.skin + ". Motion or a manual record still finishes it.");
      return;
    }
    const nearest = placeLens().map((p) => ({ ...p, away: meters(here, p) })).sort((a, b) => a.away - b.away)[0];
    const questId = document.getElementById("modal").dataset.quest;
    if (questId) {
      sealNote("Place seal lit near " + nearest.skin + ", " + nearest.away + " m.");
      record(questId, "place");
      return;
    }
    sealNote("Fix read near " + nearest.skin + ", " + nearest.away + " m. Record the quest whenever you are ready.");
  }, () => sealNote("Place fix declined. The quest is still yours to record."), { enableHighAccuracy: true, timeout: 8000, maximumAge: 20000 });
}
function readMotion(placeId) {
  if (DEV) { if (placeId) return finishPlace(placeId, "dev"); const qid = document.getElementById("modal").dataset.quest; if (qid) return record(qid, "dev"); return; }
  sealNote("Tilt or lift the device to seal the cache…");
  const finish = () => {
    window.removeEventListener("devicemotion", onMotion);
    window.removeEventListener("deviceorientation", onOrient);
    if (placeId) finishPlace(placeId, "motion");
    else {
      const id = document.getElementById("modal").dataset.quest;
      if (id) record(id, "motion");
    }
  };
  const onMotion = (e) => {
    const a = e.accelerationIncludingGravity || e.acceleration;
    if (!a) return;
    if (Math.hypot(a.x || 0, a.y || 0, a.z || 0) > 14) finish();
  };
  const onOrient = (e) => { if (Math.abs(e.gamma || 0) > 35 || Math.abs(e.beta || 0) > 50) finish(); };
  const listen = () => {
    window.addEventListener("devicemotion", onMotion);
    window.addEventListener("deviceorientation", onOrient);
    setTimeout(() => sealNote("No motion arrived. Tilt again, or leave the seal. Leaving costs nothing."), 6000);
  };
  if (window.DeviceMotionEvent && typeof DeviceMotionEvent.requestPermission === "function") {
    DeviceMotionEvent.requestPermission().then((ok) => ok === "granted" ? listen() : sealNote("Motion declined. Record the action anyway.")).catch(() => sealNote("Motion declined. Record the action anyway."));
  } else listen();
}
function openAr(id) {
  const p = placeLens().find((item) => item.id === id) || placeLens()[0];
  const modal = document.getElementById("modal");
  modal.hidden = false;
  enableUiArt();
  modal.innerHTML = `<div class="ar"><video autoplay playsinline muted></video><img src="${portrait()}" alt=""><div class="ar-card"><b>${p.skin}</b><span>${p.distance} m · ${p.cache}</span><div class="actions"><button class="ghost" data-act="close">Skip</button><button class="primary" data-act="claim-ar" data-id="${p.id}">Claim the cache</button></div></div></div>`;
  const video = modal.querySelector("video");
  if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
    navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } }).then((stream) => { video.srcObject = stream; modal._stream = stream; }).catch(() => {});
  }
}
function viewSanctum() {
  const bar = xpProgress();
  const n = bar.nxt;
  const pct = bar.pct;
  const active = state.quests.filter((q) => q.status === "active" && (ui.pillar === "All" || q.pillar === ui.pillar) && (ui.type === "All" || q.type === ui.type));
  const shown = ui.status === "Recorded" ? [] : active;
  return `
    <section class="hero">
      <div class="panel">
        <h2 class="kicker">The hall is open.</h2>
        <p>Choose an action that belongs to you. A real step becomes progress. Leaving the board unpinned is allowed.</p>
        <div class="who"><div class="lvl">${state.level}<small>LVL</small></div><div><strong>${esc(state.name)}</strong><br><span>${esc(state.title)} · ${wins()} wins recorded</span></div></div>
        <div class="forge-card">
          <header><span>SOUL FORGE</span><span>${bar.into} / ${n} XP</span></header>
          <h3>Toward level <em>${state.level + 1}</em></h3>
          <div class="track" role="meter" aria-valuenow="${bar.into}" aria-valuemax="${n}"><i style="width:${pct}%"></i></div>
          <div class="fine"><span>EARNED EXPERIENCE</span><span>${pct}% FORGED</span></div>
        </div>
        ${nextMove()}
        ${window.LifeCraftStory ? LifeCraftStory.sanctumCard() : ""}
        ${window.LifeCraftStoryEngine ? `<div class="sanctum-karma">${LifeCraftStoryEngine.meterHtml(state)}<p class="note">Good/Evil is flavour and lane gates only. It never takes XP, gold, levels, skills or gear.</p></div>` : ""}
      </div>
      <aside class="figure-card ${glow()}">
        <div class="vials"><b>WILLPOWER</b><b>FOCUS</b></div>
        <img class="char-portrait" data-cls="${esc(state.className || "")}" ${deferSrc(portrait())} alt="${esc(state.className || "Traveler")} figure" />
        <div class="chip">ARMORY · COSMETIC</div>
        <div class="gear-row">${["head", "chest", "weapon"].map((slot) => {
          const item = GEAR.find((g) => g.id === state.equipped[slot]);
          return `<button class="on" data-act="cycle" data-id="${slot}" title="Appearance only"><img src="${item ? item.img : "assets/fiber-edge.jpg"}" alt="" /><small>${item ? item.name : "Open " + slot}</small></button>`;
        }).join("")}</div>
        <p>Gear changes the look, never the worth. Vials do not drain. The light only brightens as you record wins.</p>
      </aside>
    </section>
    <section class="stats">
      <article class="stat"><header><span>MOMENTUM</span><span>✦</span></header><strong>${wins()} wins</strong><p>Every return counts</p></article>
      <article class="stat"><header><span>XP EARNED</span><span>⚡</span></header><strong>${bar.into}</strong><p>${pct}% toward next level</p></article>
      <article class="stat"><header><span>LAST CACHE</span><span>▣</span></header><strong>${esc((state.inventory && state.inventory[0] && state.inventory[0].name) || "None")}</strong><p>${state.inventory && state.inventory[0] ? state.inventory[0].rarity + " cosmetic" : "Record a quest to forge one"}</p></article>
      <article class="stat"><header><span>ON THE BOARD</span><span>○</span></header><strong>${active.length} quests</strong><p>${active.length ? "Ready when you are" : "You cleared the board"}</p></article>
    </section>
    <section class="panel voices">
      <div class="board-head"><div><div class="eyebrow">VOICES</div><h2>People in the hall</h2></div></div>
      <p class="note">Tap a name. Each line says what it changes: a quest, a memory, or nothing. Stepping back takes nothing.</p>
      <div class="voice-row">${roster().map((npc) => `<button class="voice" data-act="talk" data-id="${npc.id}"><img class="hall-npc" ${deferSrc(hallArt(npc))} alt="" loading="lazy" decoding="async"><span><b>${esc(npc.name)}</b><small>${esc(npc.role)}${standingPhrase(npc) ? " · " + esc(standingPhrase(npc)) : ""}</small></span></button>`).join("")}</div>
    </section>
    <section class="panel">
      <div class="board-head"><div><div class="eyebrow">ACTIVE BOARD</div><h2>Your quests</h2></div><div class="actions"><button class="ghost" data-act="offer">Another start</button><button class="primary" data-act="forge">+ Forge a quest</button></div></div>
      <div class="filters">${["All", ...PILLARS].map((p) => `<button class="${ui.pillar === p ? "on" : ""}" data-act="pillar" data-id="${p}">${p}</button>`).join("")}</div>
      <div class="filters"><span class="tag">TYPE</span>${["All", "Daily", "Weekly", "Main", "Personal"].map((t) => `<button class="${ui.type === t ? "on" : ""}" data-act="type" data-id="${t}">${t}</button>`).join("")}<span class="tag">STATUS</span><button class="on">Active</button></div>
      <div class="quest-list">${shown.length ? shown.map(questCard).join("") : `<div class="empty"><strong>The board is clear.</strong><p>That is a win, not an empty score. Forge the next action that fits today, or leave it until you want one.</p></div>`}</div>
      ${window.LifeCraftAct1Runtime && LifeCraftAct1Runtime.logHtml ? LifeCraftAct1Runtime.logHtml(state) : ""}
    </section>`;
}
function nextMove() {
  const chosen = state.quests.find((q) => q.id === state.chosen && q.status === "active");
  if (!chosen) return `<p class="note">No action is pinned. Choose one below when you want a next step. Leaving it unpinned is allowed.</p>`;
  return `<div class="forge-card"><header><span>NEXT MOVE</span><span>+${chosen.xp} XP</span></header><h3>${esc(chosen.title)}</h3><p class="note">${esc(chosen.text)}</p><button class="primary" data-act="seal" data-id="${chosen.id}">Seal this cache</button></div>`;
}
function questCard(q) {
  const pinned = state.chosen === q.id;
  const done = q.status === "done";
  const storyTag = q.act1Id ? (q.storyKind === "main" ? " · Story" : " · Side") : "";
  return `<article class="quest ${q.pillar.toLowerCase()} ${pinned ? "pinned" : ""} ${done ? "done" : ""}"><div class="rail"></div><div class="q-body"><div class="tag">${q.pillar} · ${q.type}${storyTag}${q.effort ? " · " + q.effort : ""}${q.from ? " · " + esc(q.from) : ""}${q.km ? " · " + q.km + " km" : ""}${pinned ? " · PINNED" : ""}${done ? " · DONE" : ""}</div><h3${done ? ' style="text-decoration:line-through"' : ""}>${esc(q.title)}</h3><p>${esc(q.text)}</p><div class="q-pay"><b class="gold">+${q.xp} XP</b><b class="gold">+${q.coins || 0} gold</b><small>${q.reward === "Gold" ? "Gold-weighted" : "XP-weighted"} · Not today keeps both.${q.localOnly ? " · Local-only." : ""}</small></div></div><div class="actions"><button class="ghost" data-act="choose" data-id="${q.id}">${pinned ? "Pinned" : "Choose"}</button><button class="ghost" data-act="skip" data-id="${q.id}">Not today</button><button class="primary" data-act="seal" data-id="${q.id}">Seal cache</button></div></article>`;
}
function classTree() { return TREES[state.className] || TREES.Necromancer; }

function spellBook() {
  const tree = classTree();
  const moves = tree.filter((sk) => sk.move);
  if (!moves.length) return "";
  const icons = { Necromancer: "assets/rune-sight-sm.webp", Sorcerer: "assets/rune-star-sm.webp", Assassin: "assets/rune-will-sm.webp", Barbarian: "assets/rune-roots-sm.webp", "Holy Knight": "assets/rune-light-sm.webp" };
  const icon = icons[state.className] || "assets/rune-star-sm.webp";
  const rows = moves.map((sk) => {
    const on = state.skills.includes(sk.id);
    return `<li class="${on ? "on" : ""}"><img src="${sk.icon || icon}" alt=""><b>${sk.move}</b><small>${on ? "Ready" : "Locked"}</small><span>${sk.text}</span></li>`;
  }).join("");
  return `<aside class="spellbook"><div class="eyebrow">SPELL BOOK</div><h3>${esc(state.className || "Path")} moves</h3><ul>${rows}</ul><p class="note">Each kept attack appears as its own button in battle. A miss never closes a stone.</p></aside>`;
}

function viewSkills() {
  const tree = classTree();
  const layouts = {
    Necromancer: { n1:[12,72], n2:[26,48], n3:[40,68], n4:[54,42], n5:[68,58], n6:[26,20], n7:[46,18], n8:[86,38] },
    Sorcerer: { s1:[12,58], s2:[28,28], s3:[42,60], s4:[58,34], s5:[72,54], s6:[28,78], s7:[50,78], s8:[88,40] },
    Assassin: { a1:[12,40], a2:[28,64], a3:[42,32], a4:[58,60], a5:[72,38], a6:[28,18], a7:[50,16], a8:[88,52] },
    Barbarian: { b1:[12,64], b2:[28,42], b3:[42,68], b4:[58,38], b5:[72,58], b6:[28,16], b7:[50,18], b8:[88,42] },
    "Holy Knight": { k1:[12,48], k2:[28,68], k3:[42,36], k4:[58,62], k5:[72,42], k6:[28,18], k7:[50,16], k8:[88,56] }
  };
  const pos = layouts[state.className] || Object.fromEntries(tree.map((sk, i) => [sk.id, [16 + i * 10, 40 + (i % 2) * 20]]));
  const runes = { n1:"assets/rune-light-sm.webp", n2:"assets/rune-sight-sm.webp", n3:"assets/rune-will-sm.webp", n4:"assets/rune-star-sm.webp", n5:"assets/rune-roots-sm.webp", n6:"assets/rune-sight-sm.webp", n7:"assets/rune-star-sm.webp", n8:"assets/rune-will-sm.webp", s1:"assets/rune-light-sm.webp", s2:"assets/rune-sight-sm.webp", s3:"assets/rune-will-sm.webp", s4:"assets/rune-star-sm.webp", s5:"assets/rune-hand-sm.webp", s6:"assets/rune-light-sm.webp", s7:"assets/rune-sight-sm.webp", s8:"assets/rune-star-sm.webp", a1:"assets/rune-hand-sm.webp", a2:"assets/rune-will-sm.webp", a3:"assets/rune-sight-sm.webp", a4:"assets/rune-roots-sm.webp", a5:"assets/rune-star-sm.webp", a6:"assets/rune-will-sm.webp", a7:"assets/rune-sight-sm.webp", a8:"assets/rune-star-sm.webp", b1:"assets/rune-roots-sm.webp", b2:"assets/rune-hand-sm.webp", b3:"assets/rune-will-sm.webp", b4:"assets/rune-star-sm.webp", b5:"assets/rune-light-sm.webp", b6:"assets/rune-roots-sm.webp", b7:"assets/rune-hand-sm.webp", b8:"assets/rune-will-sm.webp", k1:"assets/rune-hand-sm.webp", k2:"assets/rune-light-sm.webp", k3:"assets/rune-sight-sm.webp", k4:"assets/rune-star-sm.webp", k5:"assets/rune-will-sm.webp", k6:"assets/rune-light-sm.webp", k7:"assets/rune-hand-sm.webp", k8:"assets/rune-star-sm.webp" };
  const links = [];
  for (const sk of tree) for (const p of sk.prerequisites || []) links.push([p, sk.id]);
  const line = ([a, b]) => {
    if (!pos[a] || !pos[b]) return "";
    const [x1, y1] = pos[a];
    const [x2, y2] = pos[b];
    const live = state.skills.includes(a) && state.skills.includes(b);
    const mx = (x1 + x2) / 2;
    const my = (y1 + y2) / 2 - 6;
    return `<path d="M ${x1} ${y1} Q ${mx} ${my} ${x2} ${y2}" class="${live ? "live" : ""}"/>`;
  };
  return `<section class="constellation">
    <header class="tree-bar">
      <div><div class="eyebrow">SOUL CONSTELLATION</div><h2>The stones remember.</h2></div>
      <div class="talent-orb"><b>${state.talents}</b><small>talents</small></div>
    </header>
    <div class="sky" style="height:640px">
      <svg viewBox="0 0 100 100" preserveAspectRatio="none">${links.map(line).join("")}</svg>
      ${tree.map((s, i) => {
        const on = state.skills.includes(s.id);
        const [x, y] = pos[s.id] || [18 + (i % 5) * 16, 30 + Math.floor(i / 5) * 28];
        return `<button class="rune ${on ? "on" : ""}" style="left:${x}%;top:${y}%" data-act="skill" data-id="${s.id}" title="${esc(s.text)}"><img src="${runes[s.id] || "assets/rune-star-sm.webp"}" alt=""><span class="plate"><strong>${s.name}</strong><small>${on ? (s.move || "Kept") : s.cost + " TP"}</small></span></button>`;
      }).join("")}
    </div>
    <p class="tree-note">An awakened stone never goes dark. Missing a day does not close a path.</p>
    ${spellBook()}
  </section>`;
}
function viewProfile() {
  const counts = Object.fromEntries(PILLARS.map((p) => [p, state.history.filter((h) => h.pillar === p).length]));
  return `<section class="panel compact-head"><div class="eyebrow">THE PLAYER</div><h2>Profile</h2></section>
    <div class="profile-grid">
      <section class="identity panel"><div class="eyebrow">PATHFINDER PROFILE</div><div class="who"><img class="char-portrait profile-portrait" data-cls="${esc(state.className || "")}" ${deferSrc(portrait())} alt="${esc(state.className || "")} figure"><div class="lvl">${initials(state.name)}</div><div><strong>${esc(state.name)}</strong><br><span>Level ${state.level} ${esc(state.title)} · built through real actions</span></div></div>
        ${window.LifeCraftStoryEngine ? `<div class="sanctum-karma">${LifeCraftStoryEngine.meterHtml(state)}</div>` : ""}
        <div class="counts"><div><strong>${state.history.length}</strong><span>CLEARED</span></div><div><strong>${wins()}</strong><span>MOMENTUM</span></div><div><strong>${state.skills.length}</strong><span>SKILLS</span></div></div></section>
      <section class="panel"><div class="eyebrow">YOUR BALANCE</div><div class="balance">${PILLARS.map((p) => `<article><header><span>${p}</span></header><strong>${counts[p] || 0}</strong><span class="tag">quests cleared</span><i style="width:${Math.min(100, (counts[p] || 0) * 30)}%;background:var(--${p.toLowerCase()})"></i></article>`).join("")}</div></section>
    </div>
    <div class="two">
      <section class="panel"><div class="eyebrow">RECENT WINS</div>${state.history.slice(0, 4).map((h) => `<div class="win"><span>${esc(h.title)}</span><b class="gold">+${h.xp} XP</b></div>`).join("")}</section>
      <section class="panel"><div class="eyebrow">CACHES</div>${(state.inventory || []).slice(0, 4).map((item) => itemTile(item)).join("") || `<p class="note">No cache opened yet. Record a quest to forge one.</p>`}</section>
      <section class="panel"><div class="eyebrow">MILESTONES</div>
        <div class="mile"><span>Keep returning<br><small>Log actions at your own pace</small></span><b>${Math.min(100, wins() * 7)}%</b></div>
        <div class="mile"><span>First clear<br><small>Complete your first quest</small></span><b>${state.history.length ? "100%" : "0%"}</b></div>
        <div class="mile"><span>Four pillars<br><small>Touch Mind, Body, Skills, and Connect</small></span><b>${PILLARS.filter((p) => counts[p]).length}/4</b></div>
      </section>
    </div>`;
}
function viewOptions() {
  return `<section class="panel compact-head"><div class="eyebrow">ACCOUNT</div><h2>Options</h2></section>
    <section class="panel"><div class="eyebrow">CHARACTER</div><label class="field">Name in the Sanctum<input id="pname" value="${esc(state.name)}" maxlength="24"></label>
      <button class="primary" data-act="rename">Keep name</button>
      <label class="toggle"><input type="checkbox" data-act="pref" data-id="sound" ${state.sound ? "checked" : ""}> Sound and music</label>
      <label class="toggle"><input type="checkbox" data-act="pref" data-id="npcVoice" ${state.npcVoice !== false ? "checked" : ""}> NPC voices (free device voice, placeholder until recorded voices are ready)</label>
      <label class="toggle"><input type="checkbox" data-act="pref" data-id="motion" ${state.motion ? "checked" : ""}> Motion and glow</label>
      <label class="toggle"><input type="checkbox" data-act="pref" data-id="reminder" ${state.reminder ? "checked" : ""}> Save a reminder preference</label>
      <p class="note">Sensors are optional. A decline never locks a quest.</p>
      <label class="toggle"><input type="checkbox" data-act="sensor-pref" data-id="place" ${state.sensors && state.sensors.place === "granted" ? "checked" : ""}> Allow place</label>
      <label class="toggle"><input type="checkbox" data-act="sensor-pref" data-id="motion" ${state.sensors && state.sensors.motion === "granted" ? "checked" : ""}> Allow motion</label>
      <label class="toggle"><input type="checkbox" data-act="sensor-pref" data-id="camera" ${state.sensors && state.sensors.camera === "granted" ? "checked" : ""}> Allow camera</label>
      <p class="note">A place fix or a motion seal finishes a quest cache. The compass reads magnetic north. Declining either still leaves a manual record, and nothing already earned is taken back.</p>
      <div class="eyebrow">ACCOUNT TOOLS</div>
      <div class="actions"><button class="ghost" data-act="preview">Preview the app</button><button class="ghost" data-act="export-save">Export save</button><button class="ghost" data-act="import-save">Import save</button><button class="ghost" data-act="clear-sensors">Clear sensor grants</button><button class="ghost" data-act="new-game">New game</button><button class="ghost" data-act="reset">Reset this character</button>${devUnlocked() ? `<button class="ghost dev-opt" data-act="dev-toggle" aria-pressed="${DEV}">Dev mode: ${DEV ? "ON" : "off"}</button>` : ""}</div><p class="note privacy-note">Camera, location and motion are optional; declining never costs progress. Saves stay in this browser, and also in your account if you choose to sign in. <a href="privacy.html" target="_blank" rel="noopener">Read the privacy note</a>.</p>
      <p class="note">New game and Reset both clear this browser save and return you to character creation at level 0. Nothing is kept.</p>
      <div class="eyebrow">SUPPORT</div>
      <p class="note"><a class="ghost kofi-tip" href="https://ko-fi.com/ko_kannadian" target="_blank" rel="noopener noreferrer">☕ Support LifeCraft on Ko-fi</a></p>
      <p class="note">Tips are optional and never change anything in the game.</p>
      <p class="note">V1.0 Sanctum is local. A place fix, a motion seal, guilds, the market, and the map hordes are in this build. Cash checkout is not collected. Nothing already earned is taken back.</p>
    </section>`;
}
const LOOT = [
  { id: "cowl", name: "Rune Cowl", img: "assets/cowl.jpg" },
  { id: "helm", name: "Ash Helm", img: "assets/helm.jpg" },
  { id: "plate", name: "Forge Plate", img: "assets/plate.jpg" },
  { id: "vest", name: "Sigil Vest", img: "assets/vest.jpg" },
  { id: "blade", name: "Ember Blade", img: "assets/blade.jpg" },
  { id: "staff", name: "Arcane Staff", img: "assets/staff.jpg" }
];
function openForge() {
  const modal = document.getElementById("modal");
  modal.hidden = false;
  modal.innerHTML = `<form class="sheet" data-act="save-forge">
    <div class="eyebrow">FORGE</div><h2>An action that fits today.</h2>
    <p class="note">Small enough to begin. Declining later keeps what you already earned.</p>
    <label class="field">Quest<input name="title" required maxlength="48" placeholder="Walk once around the block"></label>
    <label class="field">Why it matters<textarea name="text" maxlength="140" placeholder="Because I want the day to include one true thing."></textarea></label>
    <label class="field">Pillar<select name="pillar">${PILLARS.map((p) => `<option>${p}</option>`).join("")}</select></label>
    <label class="field">Type<select name="type">${["Daily", "Weekly", "Main", "Personal"].map((t) => `<option>${t}</option>`).join("")}</select></label>
    <div class="actions"><button class="ghost" type="button" data-act="close">Close</button><button class="primary" type="submit">Place on the board</button></div>
    <div class="eyebrow" style="margin-top:14px">OR TAKE A SUGGESTED START</div>
    ${SUGGESTED.map((s, i) => `<button type="button" class="ghost" data-act="suggest" data-id="${i}" style="margin:6px 6px 0 0">${s.title}</button>`).join("")}
  </form>`;
}
function record(id, seal) {
  if (!state.toured && !DEV) return toast("Finish the tour first. It takes nothing and it pays nothing.");
  const q = state.quests.find((item) => item.id === id);
  if (!q) return;
  const before = JSON.parse(JSON.stringify(state));
  const result = LifeCraftEngine.completeQuest(state, q, { attune: true, seal: seal || "record" });
  if (!result.success) return toast(result.error);
  state = { ...state, ...result.updatedUser };
  const bump = state.level >= 70 ? 1.5 : state.level >= 30 ? 1.25 : 1;
  if (bump > 1 && result.rewardsGained) { state.xp += Math.round(result.rewardsGained.xp * (bump - 1)); state.coins = (state.coins || 0) + Math.round((result.rewardsGained.gold || 0) * (bump - 1)); while (state.xp >= LifeCraftEngine.xpToNext(state.level)) { state.xp -= LifeCraftEngine.xpToNext(state.level); state.level += 1; state.talents = (state.talents || 0) + 1; result.levelsGained += 1; } }
  save();
  ui.undo = before;
  const modal = document.getElementById("modal");
  modal.hidden = false;
  const bonus = result.rewardsGained.bonus ? " · class tint +" + result.rewardsGained.bonus : "";
  modal.innerHTML = `<div class="cache sealed"><div class="eyebrow">REWARD CACHE</div><h2>The cache is sealed.</h2><img class="loom" src="assets/cache-closed.jpg" alt="Sealed cache"><p class="note">${esc(q.title)} is sealed by ${seal || "record"}. Open it when you want. Waiting costs nothing.</p><button class="primary pulse" data-act="open-cache">Open the cache</button></div>`;
  fanfare("gate"); window.LifeCraftSound && LifeCraftSound.play("quest-complete");
  modal.dataset.grant = JSON.stringify({ xp: result.rewardsGained.xp, bonus: result.rewardsGained.bonus || 0, coins: result.rewardsGained.gold, levels: result.levelsGained, title: q.title, item: result.rewardsGained.item, chestId: result.chest.uniqueItemID, bonusText: bonus });
  if (result.shadowBanked) shadowPrompt(result.shadowGate); else toast("Recorded. The next good action is easier to begin.", true);
}
// SHADOW-SPEC hook 2: the gate held the level, so no level-up fanfare; say so and offer the fight.
function shadowPrompt(gate) {
  const g = gate || (window.LCBattle && LCBattle.activeGate ? LCBattle.activeGate() : null);
  if (g == null) return;
  toast(`A Mirror Portal opens for level ${g}. Tap the portal to duel your twin — XP is banked.`, true);
  try { window.dispatchEvent(new CustomEvent("lifecraft:shadowgate", { detail: { gate: g } })); } catch {}
}
function reveal() {
  const grant = JSON.parse(document.getElementById("modal").dataset.grant);
  const opened = LifeCraftEngine.openChest(state, grant.chestId);
  if (opened.success) state = { ...state, ...opened.updatedUser };
  save();
  chime(); window.LifeCraftSound && (LifeCraftSound.play("cache-reveal"), LifeCraftSound.play("xp-gain"), LifeCraftSound.play("gold-gain"));
  const gear = GEAR.find((item) => item.id === opened.itemGained.baseItemID);
  const drop = opened.itemGained;
  keepDrop(drop);
  save();
  const img = (gear && gear.img) || drop.img || lootFallbackArt(drop.name);
  const title = drop.kind === "quest" && drop.quest ? drop.quest.title : drop.name;
  window.__lcLevels = grant.levels || 0;
  window.__lcGold = grant.coins || 0;
  revealRitual(title, img, `+${grant.xp} XP${grant.bonus ? " · class tint +" + grant.bonus : ""} · +${grant.coins} gold. ${esc(drop.buff || "")}. ${esc(drop.text || "")}`, (grant.levels ? "LEVEL " + (state.level) + " · " : "") + (drop.rarity || "CACHE") + " REVEAL", grant.xp, drop.rarity, drop.text);
  decorateDrop(drop);
  if (gear) {
    const wear = document.querySelector(".cutscene");
    if (wear) wear.insertAdjacentHTML("beforeend", `<button class="ghost" data-act="wear" data-id="${gear.id}">Dress the character</button>`);
  }
}
// Import check (adapted from Taskbot's QA dec5 patch): refuse anything that does not look like a save, coerce/clamp numbers,
// and keep only well-typed fields, so load()'s demo-character fallback and tampered values never reach the real save.
// Returns { data } (cleaned copy) or { why } (reason it was refused).
const IMPORT_MAX_BYTES = 3e6;
function sanitizeImport(d) {
  if (!d || typeof d !== "object" || Array.isArray(d)) return { why: "not a save object" };
  if (typeof d.name !== "string" || !d.name.trim()) return { why: "no character name" };
  const out = {};
  const num = (v, max, int) => { const n = typeof v === "string" && v.trim() !== "" ? Number(v) : v; if (typeof n !== "number" || !isFinite(n)) return null; const c = Math.min(max, Math.max(0, n)); return int ? Math.floor(c) : c; };
  const level = num(d.level, 200, true);
  if (level == null) return { why: "level is missing or not a number" };
  out.name = d.name.trim().slice(0, 24); out.level = level;
  for (const [k, max] of [["coins", 999999999], ["xp", 999999999], ["talents", 1000]]) if (d[k] != null) { const n = num(d[k], max, true); if (n == null) return { why: k + " is not a number" }; out[k] = n; }
  if (d.karma != null) {
    const kn = typeof d.karma === "string" && d.karma.trim() !== "" ? Number(d.karma) : d.karma;
    if (typeof kn !== "number" || !isFinite(kn)) return { why: "karma is not a number" };
    out.karma = Math.max(-100, Math.min(100, Math.round(kn)));
  }
  if (d.act1 != null) {
    if (typeof d.act1 !== "object" || Array.isArray(d.act1)) return { why: "act1 is not an object" };
    out.act1 = window.LifeCraftStoryEngine ? LifeCraftStoryEngine.sanitizeAct(d.act1) : d.act1;
    if (out.karma == null && out.act1 && isFinite(out.act1.karma)) out.karma = out.act1.karma;
  }
  if (d.className != null) { if (typeof d.className !== "string") return { why: "className is not text" }; out.className = d.className.slice(0, 40); }
  for (const k of ["quests", "inventory", "owned", "runes", "trinkets", "questItems", "skills", "history", "friends"]) if (d[k] != null) {
    if (!Array.isArray(d[k])) return { why: k + " is not a list" };
    out[k] = d[k].slice(0, 5000).filter((x) => typeof x === "string" || (x && typeof x === "object" && !Array.isArray(x)));
  }
  for (const k of ["equipped", "claims", "talks", "sensors", "spawnsUsed", "potions"]) if (d[k] != null) {
    if (typeof d[k] !== "object" || Array.isArray(d[k])) return { why: k + " is not an object" };
    out[k] = d[k];
  }
  // everything else the game stores (gender, begun, toured, playerId, gearVer, prefs...) passes through only as a plain value
  for (const k of Object.keys(d)) if (!(k in out) && k !== "__lastFix" && k !== "__proto__" && k !== "constructor" && (d[k] == null || ["string", "number", "boolean", "object"].includes(typeof d[k]))) out[k] = typeof d[k] === "number" && !isFinite(d[k]) ? 0 : d[k];
  if (d.__lastFix && isFinite(d.__lastFix.lat) && isFinite(d.__lastFix.lng)) out.__lastFix = { lat: +d.__lastFix.lat, lng: +d.__lastFix.lng, t: +d.__lastFix.t || Date.now() };
  return { data: out };
}
// One backup slot for the character an import replaces. Console: lcRestoreSave() swaps the backup back in (and reloads).
window.lcRestoreSave = function () {
  const b = localStorage.getItem(KEY + ".backup"); if (!b) return "no backup";
  const cur = localStorage.getItem(KEY); localStorage.setItem(KEY, b); if (cur) localStorage.setItem(KEY + ".backup", cur);
  state = load(); save(); setTimeout(() => location.reload(), 200); return "restored";
};
function askImport(text) {
  if (text.length > IMPORT_MAX_BYTES) return toast("That file is too large to be a LifeCraft save.");
  let parsed = null;
  try { parsed = JSON.parse(text); } catch {}
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return toast("That file is not a LifeCraft save.");
  const chk = sanitizeImport(parsed);
  if (chk.why) return toast("That file is not a usable LifeCraft save (" + chk.why + ").");
  const data = chk.data;
  ui.pendingImport = data;
  const modal = document.getElementById("modal");
  modal.hidden = false;
  const who = (d) => esc(d.name || "Traveler") + (d.className ? " the " + esc(d.className) : "") + ", level " + (Number(d.level) || 0);
  modal.innerHTML = `<div class="cutscene"><div class="eyebrow">IMPORT SAVE</div><h2>Load ${who(data)}?</h2><p class="note">This replaces the character on this browser (${who(state)}). Export it first if you want to keep it.</p><div class="actions"><button class="ghost" data-act="close">Keep this character</button><button class="primary" data-act="confirm-import">Load the imported save</button></div></div>`;
}
function toast(text, undo) {
  const el = document.getElementById("toast");
  el.hidden = false;
  el.innerHTML = `<span>${esc(text)}</span>${undo ? `<button class="tiny" data-act="undo">Undo</button>` : ""}`;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => { el.hidden = true; ui.undo = null; }, 8000);
}
function tone(kind) {
  if (!state.sound) return;
  const ctx = tone.ctx || (tone.ctx = new (window.AudioContext || window.webkitAudioContext)());
  if (ctx.state === "suspended") ctx.resume();
  const now = ctx.currentTime;
  const o = ctx.createOscillator();
  const g = ctx.createGain();
  const notes = { click: [520, 0.05], tab: [392, 0.12], cache: [220, 0.22], loot: [440, 0.32] };
  const [freq, dur] = notes[kind] || notes.click;
  o.type = kind === "cache" ? "sine" : "triangle";
  o.frequency.setValueAtTime(freq, now);
  if (kind === "loot") o.frequency.exponentialRampToValueAtTime(880, now + 0.16);
  if (kind === "tab") o.frequency.exponentialRampToValueAtTime(620, now + 0.08);
  g.gain.setValueAtTime(0.045, now);
  g.gain.exponentialRampToValueAtTime(0.001, now + dur);
  o.connect(g); g.connect(ctx.destination); o.start(now); o.stop(now + dur);
}
function chime() { tone("loot"); }
function onClick(e) {
  const b = e.target.closest("[data-act]");
  if (!b || b.dataset.act === "pref") return;
  const act = b.dataset.act;
  const id = b.dataset.id;
  tone(act === "view" ? "tab" : act === "open-cache" || act === "record" ? "cache" : act === "take-loot" ? "loot" : "click");
  if (act === "dev-toggle" && !devUnlocked()) return;
  if (act === "dev-toggle") { setDev(!DEV); toast(DEV ? "Dev mode on. Sensor checks auto-pass." : "Dev mode off. Normal play."); return render(); }
  if (act === "pick-class") {
    document.querySelectorAll(".class-card").forEach((el) => el.classList.remove("on"));
    b.classList.add("on");
    const hidden = document.querySelector(".create input[name=className]");
    if (hidden) hidden.value = id;
    return;
  }
  if (act === "pick-gender") {
    document.querySelectorAll(".gender-row button").forEach((el) => el.classList.toggle("on", el === b));
    const hidden = document.querySelector(".create input[name=gender]");
    if (hidden) hidden.value = id;
    document.querySelectorAll(".create .class-thumb").forEach((img) => { img.src = charArt(img.dataset.cls, 0, id); });
    return;
  }
  if (act === "tour-practice") {
    document.getElementById("modal").hidden = true;
    revealRitual("Practice cache", "assets/cache-burst.jpg", "A rehearsal. It paid nothing. A real seal always pays in full.", "PRACTICE", 0);
    setTimeout(() => advanceTour("practice"), 1600);
    return;
  }
  if (act === "selfie") { const f = document.querySelector(".create"); if (f) openCreate.draft = Object.fromEntries(new FormData(f)); return takeSelfie(); }
  if (act === "selfie-cancel") { const m = document.getElementById("modal"); if (m._stream) m._stream.getTracks().forEach((t) => t.stop()); return openCreate(); }
  if (act === "selfie-take") {
    const video = document.querySelector(".ar video");
    if (video) { const c = document.createElement("canvas"); c.width = 240; c.height = 240; c.getContext("2d").drawImage(video, 0, 0, 240, 240); blendFace(c.toDataURL("image/jpeg", 0.85)); }
    const m = document.getElementById("modal"); if (m._stream) m._stream.getTracks().forEach((t) => t.stop());
    return openCreate();
  }
  if (act === "ar-sensor") { state.sensors.camera = "granted"; save(); return openAr(id || "grove"); }
  if (act === "sensor-yes") { state.sensors[id] = "granted"; save(); document.getElementById("modal").hidden = true; if (askSensor.pending) askSensor.pending(true); return; }
  if (act === "sensor-no") { state.sensors[id] = "declined"; save(); document.getElementById("modal").hidden = true; if (askSensor.pending) askSensor.pending(false); return; }
  if (act === "tour-next") return openTour(Number(id));
  if (act === "tour-skip") { state.toured = true; act1TourDone(); save(); document.getElementById("modal").hidden = true; const cb = document.getElementById("coach"); if (cb) cb.hidden = true; return render(); }
  if (act === "close") {
    const modal = document.getElementById("modal");
    modal.hidden = true;
    modal.innerHTML = "";
    battle = null;
  }
  if (act === "forge") return openForge();
  if (act === "view") { ui.view = id; location.hash = id; sheetOpen(true); }
  if (act === "street-names") { toggleStreetNames(); return; }
  if (act === "recenter") { world.follow = true; world.panX = 0; world.panY = 0; geo.manualBearing = null; geo.target = null; world.gated = ""; geoKick(); return; }
  if (act === "geo-follow") { return askSensor("place", (ok) => { if (ok) startGps(); else { geo.note = "Location declined. Tap the map to walk. Nothing is lost."; paintNote(); } }); }
  if (act === "sim-step") { simStep(id); return; } // movement pad: every player
  if (act === "dock") {
    if (id === "map") { sheetOpen(false); return; }
    if (id === "menu") { document.body.classList.toggle("drawer-open"); if (document.body.classList.contains("drawer-open")) enableUiArt(); return; }
    ui.view = id; location.hash = id; sheetOpen(true);
  }
  if (act === "zoom") { setZoom(world.zoom + (id === "in" ? 1 : -1)); return; }
  if (act === "lens-poi") openLens(id);
  if (act === "life") {
    const mark = (FIELD.life || []).find((item) => item.id === id);
    if (!mark) return;
    fanfare(mark.kind === "bell" ? "croak" : "win");
    const btn = document.querySelector(".life." + mark.kind);
    if (btn) { btn.classList.add("answered"); setTimeout(() => btn.classList.remove("answered"), 900); }
    if (!state.claims["life-" + id]) {
      state.xp += 8;
      state.claims["life-" + id] = true;
      save();
      toast(mark.note + " +8 XP. Skipping it would have kept the same worth.");
    } else toast(mark.note);
  }
  if (act === "horde") { engageHorde(id); return; }
  if (act === "field-cache") { if (!state.toured) { toast("A real cache pays. This touch only shows the motion."); return advanceTour("lens"); } openFieldCache(id); }
  if (act === "strike") strike();
  if (act === "guard") guardTurn();
  if (act === "special") specialTurn(id);
  if (act === "potion") potionTurn(id);
  if (act === "leave-battle") { battle = null; window.LifeCraftSound && window.LifeCraftSound.music("hub"); document.getElementById("modal").hidden = true; toast("You leave. Nothing is lost."); }
  if (act === "join-guild") { burst(b, "red"); if (!state.toured) setTimeout(() => advanceTour("join"), 200);
    const board = hall();
    const guild = board.guilds.find((g) => g.id === id);
    if (!guild || !guild.open) return toast("That hall is not open.");
    if (!guild.members.includes(state.playerId)) guild.members.push(state.playerId);
    state.guildId = guild.id;
    saveHall(board); save();
    toast(guild.name + " is open. You are in. Leaving later costs nothing.");
  }
  if (act === "leave-guild") {
    const board = hall();
    const guild = board.guilds.find((g) => g.id === state.guildId);
    if (guild) guild.members = guild.members.filter((m) => m !== state.playerId);
    state.guildId = "";
    saveHall(board); save();
    toast("You left. Nothing earned was taken.");
  }
  if (act === "make-guild") {
    const name = prompt("Name the hall", "New Hearth");
    if (!name) return;
    const board = hall();
    const gid = "g" + Date.now().toString(36);
    board.guilds.unshift({ id: gid, name: name.slice(0, 28), open: true, members: [state.playerId], quest: { title: "Record 5 real actions", need: 5, progress: 0, xp: 30 } });
    state.guildId = gid;
    saveHall(board); save();
    toast("Hall founded and left open so others can join.");
  }
  if (act === "guild-act") {
    const board = hall();
    const guild = board.guilds.find((g) => g.id === state.guildId);
    if (!guild) return;
    guild.quest.progress += 1;
    if (guild.quest.progress >= guild.quest.need) {
      guild.members.forEach((member) => {
        board.grants[member] = board.grants[member] || [];
        board.grants[member].push({ xp: guild.quest.xp, taken: member === state.playerId });
      });
      state.xp += guild.quest.xp;
      guild.quest.progress = 0;
      fanfare("win");
      toast("The hall quest paid " + guild.quest.xp + " XP to every member.");
    } else toast("Action added. " + guild.quest.progress + " / " + guild.quest.need + ". No one is marked late.");
    saveHall(board); save();
  }
  if (act === "pick-guild-quest") {
    const sample = GUILD_QUESTS.find((q) => q.id === id);
    if (!sample) return;
    if (!state.guildId) return toast(sample.title + " · " + sample.need + " acts · " + sample.xp + " XP to every member. Join a hall to set it.");
    const board = hall();
    const guild = board.guilds.find((g) => g.id === state.guildId);
    if (!guild) return;
    guild.quest = { title: sample.title, need: sample.need, progress: 0, xp: sample.xp };
    saveHall(board);
    toast(sample.title + " is the hall quest. A missed act costs nothing.");
  }
  if (act === "add-friend") {
    const name = prompt("Friend's name", "");
    if (!name) return;
    state.friends = state.friends || [];
    if (!state.friends.includes(name)) state.friends.push(name.slice(0, 24));
    save();
    toast(name + " marked. Talk to them in the hall. Nothing is taken if you do not.");
  }
  if (act === "talk") return openTalk(id);
  if (act === "talk-choice") return onTalkChoice(id, b.dataset.next, b.dataset.choice || "");
  if (act === "greet") {
    const person = others().find((p) => p.name === id || p.id === id);
    if (person) return openTalk(person.id);
    return toast(id + " is on the ground. Add them from Guilds if you know them.");
  }
  if (act === "buy-gold") { burst(b, "gold"); window.LifeCraftSound && LifeCraftSound.play("gold-gain");
    const board = hall();
    const item = board.listings.find((row) => row.id === id);
    if (!item) return;
    const gold = Math.round(item.cash * 50);
    if (state.coins < gold) return toast("Not enough in-game gold (" + gold + "). The $" + item.cash.toFixed(2) + " is a real-cash listing and is not charged.");
    state.coins -= gold;
    if (!(state.owned || []).includes(item.gearId)) state.owned.push(item.gearId);
    board.listings = board.listings.filter((row) => row.id !== id);
    saveHall(board); save();
    toast(item.name + " bought for " + gold + " in-game gold. No real cash was charged.");
  }
  if (act === "list-gear") { burst(b, "red");
    const gear = GEAR.find((item) => item.id === id);
    if (!gear) return;
    const cash = Number(prompt("Cash price in dollars", "4")) || 4;
    const board = hall();
    board.listings.unshift({ id: "list-" + Date.now(), seller: state.name, gearId: gear.id, name: gear.name, img: gear.img, cash: Math.max(1, cash) });
    saveHall(board); window.LifeCraftSound && LifeCraftSound.play("item-sold");
    toast(gear.name + " listed at $" + cash.toFixed(2) + " real cash. Buyers in the stall pay in-game gold only.");
  }
  if (act === "seal") openSeal(id);
  if (act === "seal-place") openPlaceSeal(id);
  if (act === "fix") readFix(id || document.getElementById("modal").dataset.place);
  if (act === "motion") readMotion(id || document.getElementById("modal").dataset.place);
  if (act === "record-place") finishPlace(id, "record");
  if (act === "ar") openAr(id);
  if (act === "claim-ar") finishPlace(id, "camera");
  if (act === "wear") {
    const gear = GEAR.find((item) => item.id === id);
    const result = LifeCraftEngine.equip(state, gear);
    if (!result.success) return toast(result.error);
    state = { ...state, ...result.updatedUser };
    { const latest = Object.values(state.gearItems || {}).filter((c) => c.baseItemID === id).sort((a, b) => (b.at || 0) - (a.at || 0))[0]; if (latest) wearCopySlot(latest.uniqueItemID); } // newest copy of that piece
    save();
    toast(gear.kind === "rune" ? ((state.runes || []).includes(gear.id) ? gear.name + " set. The buff is on the sheet." : gear.name + " lifted. It stays in the armory.") : gear.name + " worn. " + gear.class + " stats are on the sheet.");
    document.getElementById("modal").hidden = true;
  }
  if (act === "cycle-jewel") {
    const options = (state.trinkets || []).filter((item) => item.slot === id);
    if (!options.length) return toast("No jewel in that slot yet. A cache can hold one.");
    const idx = options.findIndex((item) => (item.id || item.baseItemID) === state.equipped[id]);
    const jewel = options[(idx + 1) % options.length];
    state.equipped[id] = jewel.id || jewel.baseItemID;
    save();
    toast(jewel.name + " worn. " + jewel.buff + ".");
  }
  if (act === "compass") askCompass();
  if (act === "pillar") ui.pillar = id;
  if (act === "type") ui.type = id;
  if (act === "offer") {
    const result = LifeCraftEngine.offerStarts(state, SUGGESTED);
    state = { ...state, ...result.updatedUser };
    save();
    toast(result.added.length ? "New starts added. Nothing already on the board was removed." : "Those starts are already waiting.");
  }
  if (act === "take-loot") { window.LifeCraftSound && LifeCraftSound.play("loot");
    const gear = GEAR.find((item) => item.id === id);
    if (gear) state.equipped[gear.slot] = gear.id;
    save();
    toast(gear ? gear.name + " is worn. Worth is unchanged." : "Look kept.");
    document.getElementById("modal").hidden = true;
  }
  
  if (act === "accept-seal") {
    document.getElementById("modal").hidden = true;
    toast("The seal is watching. You can keep playing. It will alert when the quest is done.");
    watchQuest(id);
    return;
  }
  if (act === "decline-seal") { document.getElementById("modal").hidden = true; toast("Declined. The seal stays open. Leaving costs nothing."); return; }

  if (act === "watch") return askSensor(sensorPlan(state.quests.find((q) => q.id === id) || {}).kind === "motion" ? "motion" : "motion", (ok) => ok ? watchQuest(id) : toast("Declined. The seal stays open. Leaving costs nothing."));
  if (act === "record") { burst(b, "gold"); record(id); }
  if (act === "open-cache") return reveal();
  if (act === "wear-copy") return wearCopy(id);
  if (act === "skip") {
    const result = LifeCraftEngine.setAside(state, id);
    if (!result.success) return toast(result.error);
    state = { ...state, ...result.updatedUser };
    save();
    toast("Set aside. Past wins stay, and this quest can return later.");
  }
  if (act === "choose") { if (!state.toured) setTimeout(() => advanceTour("choose"), 200);
    const result = LifeCraftEngine.choose(state, id);
    if (!result.success) return toast(result.error);
    state = { ...state, ...result.updatedUser };
    save();
  }
  if (act === "suggest") {
    const s = SUGGESTED[Number(id)];
    state.quests.unshift({ ...s, id: "q" + Date.now(), status: "active" });
    save();
    document.getElementById("modal").hidden = true;
  }
  if (act === "cycle") {
    const options = GEAR.filter((g) => g.slot === id && state.level >= g.level && (state.owned || []).includes(g.id));
    const idx = options.findIndex((g) => g.id === state.equipped[id]);
    const gear = options[(idx + 1) % options.length];
    if (!gear) return toast("No owned piece in that slot yet.");
    const result = LifeCraftEngine.equip(state, gear);
    if (!result.success) return toast(result.error);
    state = { ...state, ...result.updatedUser };
    save();
  }
  if (act === "skill") {
    if (state.skills.includes(id)) return;
    const skill = SKILLS.find((s) => s.id === id);
    const result = LifeCraftEngine.spendTalent(state, skill);
    if (!result.success) return toast(result.error === "Not enough talent points." ? "Talents arrive with levels. The stone stays open." : result.error);
    state = { ...state, ...result.updatedUser };
    save();
    chime();
    toast(skill.move ? (skill.move + " unlocked. It is ready in battle.") : (skill.name + " kept."));
  }
  if (act === "rename") {
    const value = document.getElementById("pname").value.trim().slice(0, 24);
    if (value) state.name = value;
    save();
  }
  if (act === "wear-jewel") {
    const jewel = (state.trinkets || []).find((item) => (item.id || item.baseItemID) === id);
    if (!jewel) return;
    state.equipped[jewel.slot] = jewel.id || jewel.baseItemID;
    save();
    toast(jewel.name + " worn. " + jewel.buff + ".");
  }
  if (act === "preview") { window.open(location.href, "lifecraft-preview"); toast("Preview opened in a new window."); return; }
  if (act === "export-save") {
    // The last map fix rides along (it lives under its own key), so an import puts the character back where it stood.
    const out = { ...state }; const fix = loadLastFix(); if (fix) out.__lastFix = fix;
    const blob = new Blob([JSON.stringify(out, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "lifecraft-save.json";
    a.click();
    return toast("Save exported. It stays on this device.");
  }
  // Import save (Ko: exported saves must upload back): read the file, check it, confirm, then write it and reload so
  // load() and the gearVer migration treat it exactly like a stored save (old-format saves included).
  if (act === "import-save") {
    const input = document.createElement("input");
    input.type = "file"; input.accept = "application/json,.json"; input.hidden = true;
    input.addEventListener("change", () => { const f = input.files && input.files[0]; input.remove(); if (!f) return; if (f.size > IMPORT_MAX_BYTES) return toast("That file is too large to be a LifeCraft save."); f.text().then(askImport, () => toast("Could not read that file.")); });
    document.body.appendChild(input); input.click();
    return;
  }
  if (act === "confirm-import" && ui.pendingImport) {
    const data = ui.pendingImport; ui.pendingImport = null;
    const fix = data.__lastFix; delete data.__lastFix;
    // keep the character being replaced (one backup slot; console: lcRestoreSave())
    const prev = (() => { try { return localStorage.getItem(KEY); } catch { return null; } })();
    try { if (prev) localStorage.setItem(KEY + ".backup", prev); } catch {}
    try { localStorage.setItem(KEY, JSON.stringify(data)); } catch { return toast("Could not save on this browser. Your current character is unchanged."); }
    // the beforeunload/visibilitychange save() writes `state` on the way out, so state must already be the import
    const next = load();
    if (next.name !== data.name || next.level !== data.level) { try { if (prev) localStorage.setItem(KEY, prev); else localStorage.removeItem(KEY); } catch {} return toast("That save could not be loaded. Your current character is unchanged."); }
    state = next; migrateGear(state); save();
    try { if (fix && isFinite(fix.lat) && isFinite(fix.lng)) localStorage.setItem(LASTFIX, JSON.stringify({ lat: +fix.lat, lng: +fix.lng, t: +fix.t || Date.now() })); } catch {}
    toast("Save imported. Your old character is kept as a backup (console: lcRestoreSave()). Loading now.");
    setTimeout(() => location.reload(), 400);
    return;
  }
  if (act === "clear-sensors") {
    state.sensors = { place: null, motion: null, camera: null };
    save();
    return toast("Sensor grants cleared. A decline still leaves the manual record.");
  }
  if (act === "reset" || act === "new-game") {
    const modal = document.getElementById("modal");
    modal.hidden = false;
    modal.innerHTML = `<div class="cutscene"><div class="eyebrow">${act === "new-game" ? "NEW GAME" : "RESET"}</div><h2>Begin again at level 0?</h2><p class="note">This clears the character on this browser. Name, class, level, gold, and gear are not kept. A decline here changes nothing.</p><div class="actions"><button class="ghost" data-act="close">Keep this character</button><button class="primary" data-act="confirm-reset">Clear and begin</button></div></div>`;
    return;
  }
  if (act === "confirm-reset") {
    localStorage.removeItem(KEY);
    state = blankState();
    save();
    location.hash = "";
    openCreate();
    return;
  }
  if (act === "undo" && ui.undo) { state = ui.undo; ui.undo = null; save(); document.getElementById("modal").hidden = true; document.getElementById("toast").hidden = true; }
  render();
}

const TOUR = [
  { view: "sanctum", need: "", eyebrow: "WELCOME", title: "This is the Sanctum.", text: "A private room for real actions. Your worth is not a streak or a count. A rest day takes nothing.", cta: "Next" },
  { view: "sanctum", need: "choose", eyebrow: "PIN IT", title: "Pin the first quest.", text: "Press Choose on Ten quiet minutes. Pinning keeps it in reach. It pays nothing yet.", cta: "" },
  { view: "sanctum", need: "practice", eyebrow: "THE PAY", title: "Open a practice cache.", text: "This one is a rehearsal. It shows the reveal and pays nothing. A real seal, later, always pays.", cta: "Open the practice cache" },
  { view: "lens", need: "lens", eyebrow: "THE LENS", title: "Touch the marked cache.", text: "On the land, press the glowing coffer. A real cache pays. This one only shows you the motion.", cta: "" },
  { view: "guilds", need: "join", eyebrow: "A HALL", title: "Join an open hall.", text: "One click. You can leave later and keep what you earned. There is no ladder.", cta: "" }
];
let tourStep = 0;

const CLASSES_UI = [
  { id: "Necromancer", line: "Mind. Sight. The quiet work." },
  { id: "Sorcerer", line: "Mind. Sight. The focused work." },
  { id: "Assassin", line: "Skills. Craft. The precise work." },
  { id: "Barbarian", line: "Body. Might. The physical work." },
  { id: "Holy Knight", line: "Connect. Bond. The shared work." }
];
function takeSelfie() {
  const modal = document.getElementById("modal");
  modal.hidden = false;
  modal.innerHTML = `<div class="ar"><video autoplay playsinline muted></video><div class="ar-card"><b>Your face</b><span>Front camera. It is set onto the figure. Skip leaves the iron portrait.</span><div class="actions"><button class="ghost" data-act="selfie-cancel">Skip</button><button class="primary" data-act="selfie-take">Take it</button></div></div></div>`;
  const video = modal.querySelector("video");
  if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
    navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" } }).then((stream) => { video.srcObject = stream; modal._stream = stream; }).catch(() => toast("Camera declined. The iron portrait stays."));
  }
}
function blendFace(dataUrl) {
  const img = new Image();
  img.onload = () => {
    const canvas = document.createElement("canvas");
    canvas.width = 280; canvas.height = 360;
    const ctx = canvas.getContext("2d");
    const base = new Image();
    base.onload = () => {
      ctx.drawImage(base, 0, 0, 280, 360);
      const wide = document.createElement("canvas");
      wide.width = 280; wide.height = 360;
      const w = wide.getContext("2d");
      w.filter = "blur(14px) saturate(1.6) sepia(0.45)";
      w.globalAlpha = 0.22;
      w.drawImage(img, 92, 28, 96, 108);
      ctx.drawImage(wide, 0, 0);
      const diffuse = document.createElement("canvas");
      diffuse.width = 280; diffuse.height = 360;
      const d = diffuse.getContext("2d");
      d.filter = "blur(5px) saturate(1.2) sepia(0.2)";
      d.globalAlpha = 0.3;
      d.drawImage(img, 104, 40, 72, 84);
      ctx.drawImage(diffuse, 0, 0);
      const face = document.createElement("canvas");
      face.width = 280; face.height = 360;
      const f = face.getContext("2d");
      f.save();
      f.beginPath();
      f.ellipse(140, 80, 30, 36, 0, 0, Math.PI * 2);
      f.clip();
      f.filter = "contrast(0.96) saturate(0.72) brightness(0.74) sepia(0.12)";
      f.drawImage(img, 108, 42, 64, 76);
      f.restore();
      const grain = f.getImageData(100, 40, 80, 80);
      for (let i = 0; i < grain.data.length; i += 16) {
        const n = (Math.random() - 0.5) * 8;
        grain.data[i] = Math.max(0, Math.min(255, grain.data[i] + n));
        grain.data[i + 1] = Math.max(0, Math.min(255, grain.data[i + 1] + n));
        grain.data[i + 2] = Math.max(0, Math.min(255, grain.data[i + 2] + n));
      }
      f.putImageData(grain, 100, 40);
      const mask = face.getContext("2d");
      const g = mask.createRadialGradient(140, 80, 8, 140, 82, 40);
      g.addColorStop(0, "rgba(0,0,0,1)");
      g.addColorStop(0.55, "rgba(0,0,0,0.9)");
      g.addColorStop(0.8, "rgba(0,0,0,0.4)");
      g.addColorStop(1, "rgba(0,0,0,0)");
      mask.globalCompositeOperation = "destination-in";
      mask.fillStyle = g;
      mask.fillRect(0, 0, 280, 360);
      ctx.drawImage(face, 0, 0);
      ctx.save();
      ctx.globalCompositeOperation = "multiply";
      const shade = ctx.createRadialGradient(140, 96, 4, 140, 96, 34);
      shade.addColorStop(0, "rgba(30, 18, 12, 0.0)");
      shade.addColorStop(1, "rgba(20, 12, 8, 0.45)");
      ctx.fillStyle = shade;
      ctx.beginPath(); ctx.ellipse(140, 92, 30, 28, 0, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
      ctx.save();
      ctx.globalCompositeOperation = "soft-light";
      const brow = ctx.createLinearGradient(140, 48, 140, 86);
      brow.addColorStop(0, "rgba(246, 231, 178, 0.28)");
      brow.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.fillStyle = brow;
      ctx.beginPath(); ctx.ellipse(140, 66, 26, 16, 0, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
      ctx.save();
      ctx.globalCompositeOperation = "screen";
      const scatter = ctx.createRadialGradient(140, 80, 6, 140, 80, 36);
      scatter.addColorStop(0, "rgba(0, 0, 0, 0)");
      scatter.addColorStop(0.6, "rgba(180, 60, 40, 0.0)");
      scatter.addColorStop(1, "rgba(196, 72, 48, 0.22)");
      ctx.fillStyle = scatter;
      ctx.beginPath(); ctx.ellipse(140, 80, 32, 38, 0, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
      ctx.save();
      ctx.globalCompositeOperation = "screen";
      ctx.strokeStyle = "rgba(201, 162, 74, 0.18)";
      ctx.lineWidth = 2;
      ctx.beginPath(); ctx.ellipse(140, 80, 29, 35, 0, 0, Math.PI * 2); ctx.stroke();
      ctx.restore();
      state.portrait = canvas.toDataURL("image/jpeg", 0.92);
      save();
      toast("Your face is on the figure.");
    };
    base.src = charArt((document.querySelector(".create input[name=className]") || {}).value || (openCreate.draft || {}).className || state.className, 0, (openCreate.draft || {}).gender || state.gender);
  };
  img.src = dataUrl;
}
function openCreate() {
  const modal = document.getElementById("modal");
  modal.hidden = false;
  const cards = CLASSES_UI.map((c) => `<button type="button" class="class-card" data-act="pick-class" data-id="${c.id}"><img class="class-thumb" data-cls="${c.id}" src="${charArt(c.id, 0, (openCreate.draft || {}).gender || "male")}" alt="${c.id}"><b>${c.id}</b><small>${c.line}</small></button>`).join("");
  modal.innerHTML = `<form class="sheet create" data-act="save-create"><div class="eyebrow">A NEW TRAVELER</div><h2>Name yourself. Choose a path.</h2><p class="note">You begin at level 1, with nothing worn and nothing owed. A class tints a matching action. It never reduces another. After this, a short tour. Then the Sanctum opens.</p><label class="field">Name<input name="name" required maxlength="24" placeholder="Your name"></label><div class="gender-row"><button type="button" class="ghost" data-act="pick-gender" data-id="male">Male</button><button type="button" class="ghost" data-act="pick-gender" data-id="female">Female</button></div><input type="hidden" name="gender" value="male"><div class="class-grid">${cards}</div><input type="hidden" name="className" value=""><div class="actions"><button type="button" class="ghost" data-act="selfie">Add your face</button><button class="primary" type="submit">Begin the tour</button></div><p class="note">A face is optional. Skip leaves the iron portrait. Nothing is taken either way.</p><p class="note privacy-note">Camera, location and motion are always optional. Your save stays in this browser. <a href="privacy.html" target="_blank" rel="noopener">Privacy</a></p></form>`;
  const d = { gender: "male", ...(openCreate.draft || {}) };
  if (d.name) modal.querySelector("input[name=name]").value = d.name;
  if (d.gender) { modal.querySelector("input[name=gender]").value = d.gender; const g = modal.querySelector(`[data-act=pick-gender][data-id="${d.gender}"]`); if (g) g.classList.add("on"); }
  if (d.className) { modal.querySelector("input[name=className]").value = d.className; const c = modal.querySelector(`.class-card[data-id="${d.className}"]`); if (c) c.classList.add("on"); }
}
// J15: Act 1 only starts once the tour is done; tell it the tour just ended (ready() is idempotent).
function act1TourDone() { try { window.dispatchEvent(new Event("lifecraft:tour-done")); } catch (e) {} }
function openTour(step) {
  tourStep = step || 0;
  const card = TOUR[tourStep];
  if (!card) { state.toured = true; act1TourDone(); save(); const m = document.getElementById("modal"); m.hidden = true; m.innerHTML = ""; return render(); }
  ui.view = card.view;
  sheetOpen(card.need !== "lens");
  render();
  const modal = document.getElementById("modal");
  if (card.need && card.need !== "practice") { modal.hidden = true; modal.innerHTML = ""; paintCoach(); return; }
  modal.hidden = false;
  const btn = card.need === "practice"
    ? `<button class="primary" data-act="tour-practice">Open the practice cache</button>`
    : `<button class="primary" data-act="tour-next" data-id="${tourStep + 1}">${card.cta || "Next"}</button>`;
  modal.innerHTML = `<div class="cutscene tour"><div class="eyebrow">${card.eyebrow} · ${tourStep + 1} / ${TOUR.length}</div><h2>${card.title}</h2><p class="note">${card.text}</p><div class="actions">${btn}</div></div>`;
}
function paintCoach() {
  const card = TOUR[tourStep];
  if (!card) return;
  let bar = document.getElementById("coach");
  if (!bar) { bar = document.createElement("div"); bar.id = "coach"; document.body.appendChild(bar); }
  bar.hidden = false;
  bar.innerHTML = `<b>Tour step ${tourStep + 1} / ${TOUR.length} · ${card.eyebrow}</b><span>${card.text}</span><button type="button" class="tiny" data-act="tour-skip">Skip tour</button>`;
}
function advanceTour(need) {
  const card = TOUR[tourStep];
  if (!card || card.need !== need) return;
  const bar = document.getElementById("coach");
  if (bar) bar.hidden = true;
  openTour(tourStep + 1);
}
document.body.addEventListener("click", onClick);
document.body.addEventListener("change", (e) => {
  const b = e.target.closest("[data-act='pref']");
  if (!b) return;
  if (b.dataset.act === "sensor-pref") { state.sensors = state.sensors || {}; state.sensors[b.dataset.id] = b.checked ? "granted" : "declined"; }
    else state[b.dataset.id] = b.checked;
  save(); if (b.dataset.id === "sound" && window.LifeCraftSound) LifeCraftSound.refresh();
  render();
});
document.body.addEventListener("submit", (e) => {
  const form = e.target.closest("[data-act='save-forge']");
  if (!form) return;
  e.preventDefault();
  const data = new FormData(form);
  state.quests.unshift({
    id: "q" + Date.now(),
    title: String(data.get("title")).slice(0, 48),
    text: String(data.get("text") || "A chosen action.").slice(0, 140),
    pillar: data.get("pillar"),
    type: data.get("type"),
    xp: data.get("type") === "Main" ? 90 : 40,
    coins: 12,
    status: "active"
  });
  save();
  document.getElementById("modal").hidden = true;
  render();
});
document.addEventListener("submit", (e) => {
  const form = e.target.closest("[data-act=save-create]");
  if (!form) return;
  e.preventDefault();
  const data = new FormData(form);
  const name = String(data.get("name") || "").trim();
  const cls = String(data.get("className") || "");
  const gender = String(data.get("gender") || "male");
  if (!name || !cls) return toast("Name yourself and choose a class.");
  const fresh = freshState(name, cls);
  fresh.gender = gender;
  fresh.playerId = state.playerId || ("p" + Math.random().toString(36).slice(2, 8));
  state = fresh;
  openCreate.draft = null;
  save();
  render();
  openTour(0);
});
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape" || !state.begun || !state.toured) return;
  const modal = document.getElementById("modal");
  if (modal.querySelector(".dialogue")) {
    const who = modal.querySelector("[data-act='talk-choice']");
    if (who && who.dataset.id) return onTalkChoice(who.dataset.id, "leave", "");
    modal.hidden = true;
    modal.innerHTML = "";
    toast("You step back. Nothing was taken.");
    render();
    return;
  }
  modal.hidden = true;
});
function setDev(on) {
  if (!devUnlocked()) { DEV = false; return paintDev(); }
  DEV = !!on;
  document.body.classList.toggle("dev", DEV);
  if (typeof paintNote === "function") paintNote();
  try { if (DEV) localStorage.setItem(DEV_KEY, "1"); else localStorage.removeItem(DEV_KEY); } catch {}
  paintDev();
}
function paintDev() {
  let badge = document.getElementById("dev-badge");
  if (!devUnlocked()) { if (badge) badge.remove(); return; }
  if (!badge) { badge = document.createElement("button"); badge.id = "dev-badge"; badge.type = "button"; badge.dataset.act = "dev-toggle"; document.body.appendChild(badge); }
  badge.classList.toggle("on", DEV);
  badge.textContent = DEV ? "DEV" : "Dev";
  badge.title = DEV ? "Dev mode ON: quests complete with no location, motion or camera. Click to turn off." : "Dev mode off. Click to turn on.";
  badge.setAttribute("aria-pressed", DEV ? "true" : "false");
}
paintDev();
buildShell();
geoInit();
// Loading pass: ask for the player's own bundled OSM cell right away, through realmFetch so the later queue reuses it.
try { const p0 = stand(); const [cx0, cy0] = realmCellOf(p0.lat, p0.lng); const k0 = cx0 + "/" + cy0; if (!realm.cells.has(k0) && !realmLoadCell(k0)) realmFetch(k0, cx0, cy0); } catch (e) {}
if (earlyUiArt()) document.documentElement.classList.add("lc-ui-art"); // before first render, so CSS ground art and portraits fetch like they used to
render();
stride();
if (earlyUiArt()) enableUiArt();
else {
  (window.lcAfterBoot || ((f) => setTimeout(f, 0)))(function () {
    // 2D-first start: the ground overlay and marks are on screen, and we are not heading into 3D.
    setTimeout(function () {
      if (uiArtReady()) return;
      const z = (typeof world !== "undefined" && world.zoom) || 16;
      const going3d = typeof gl3d !== "undefined" && (gl3d.loading || gl3d.mod || gl3d.full || (typeof geo !== "undefined" && geo.pitch > 1) || z >= 18);
      if (!going3d && /(?:^|[?&])earlyUi=1(?:&|$)/.test(location.search)) enableUiArt(); // Dec 23: otherwise wait for map data below
    }, 1200);
    // Lean load pass (Dec 23): on the 2D start, hold the decorative UI art until the first real map data
    // arrives (or 6 s), so it does not compete with map cells and tiles on a slow connection.
    window.addEventListener("lifecraft:mapdata", function onMapArt(e) {
      if (uiArtReady()) { window.removeEventListener("lifecraft:mapdata", onMapArt); return; }
      if (!(e.detail && e.detail.real)) return;
      window.removeEventListener("lifecraft:mapdata", onMapArt);
      const z = (typeof world !== "undefined" && world.zoom) || 16;
      const going3d = typeof gl3d !== "undefined" && (gl3d.loading || gl3d.mod || gl3d.full || (typeof geo !== "undefined" && geo.pitch > 1) || z >= 18);
      if (!going3d) setTimeout(function () { try { enableUiArt(); } catch (x) {} }, 300);
    });
    setTimeout(function () { try { if (!uiArtReady()) { const z = (typeof world !== "undefined" && world.zoom) || 16; const g3 = typeof gl3d !== "undefined" && (gl3d.loading || gl3d.mod || gl3d.full || z >= 18); if (!g3) enableUiArt(); } } catch (x) {} }, 6000);
  });
  setTimeout(function () { try { enableUiArt(); } catch {} }, 15000);
}
if (!state.begun) openCreate();
else if (!state.toured && !location.hash) openTour(0);
if (location.hash === "#forge") openForge();
if (location.hash === "#lens") { ui.view = "lens"; render(); }
if (location.hash === "#ar") openAr("grove");
if (location.hash === "#grove") openLens("grove");
pulse();
setInterval(() => { pulse(); if (document.getElementById("world")) paintWorld(); }, 8000);
setInterval(() => { if (state && state.begun) save(); }, 15000);
document.addEventListener("visibilitychange", () => { if (document.hidden && state) save(); });
window.addEventListener("beforeunload", () => { if (state) save(); });
window.addEventListener("storage", () => { if (document.getElementById("world")) paintWorld(); });
// ---------------------------------------------------------------------------
// Battle enemy as ArtBot's 2.5D sprite (assets/sprites/hordes/<horde>/<creature>/views/front/, phone/ atlas on
// small screens), playing its idle clip; the 2D cut-out stays as the fallback until/unless the atlas loads.
// battle.js still owns the battle; this only decorates the figures after each paint. (Lily)
// ---------------------------------------------------------------------------
function enemySpriteDir(hordeId, creatureId) {
  const root = (typeof HORDE_CONFIG !== "undefined" && HORDE_CONFIG.artRoot) || "assets/sprites/hordes/";
  const phone = typeof innerWidth === "number" && innerWidth < 600;
  return root + hordeId + "/" + creatureId + "/views/front/" + (phone ? "phone/" : "");
}
function decorateEnemySprites() {
  const b = typeof battle !== "undefined" ? battle : null;
  if (!b || !b.hordeId || !b.creatureId || !window.LCBattle || !LCBattle.spriteSheet) return;
  const dir = enemySpriteDir(b.hordeId, b.creatureId);
  document.querySelectorAll("#modal .lc-horde .lc-fig").forEach((fig) => {
    if (fig.querySelector(".lc-enemy-sprite")) return;
    const el = document.createElement("i"); el.className = "lc-sprite lc-enemy-sprite"; el.dataset.dir = dir;
    fig.appendChild(el);
    LCBattle.spriteSheet(el, { dir, frames: dir + "frames.json", atlas: dir + "atlas_albedo.webp" }, ["idle"]);
    // spriteSheet marks loaded sheets "on"; these atlases are lit art (not additive), and the cut-out hides once on.
    const t0 = Date.now(), watch = () => { if (!el.isConnected) return; if (el.classList.contains("on")) { el.classList.remove("lc-additive"); fig.classList.add("has-sprite"); } else if (Date.now() - t0 < 8000) setTimeout(watch, 120); };
    watch();
  });
}
if (typeof paintBattle === "function") {
  const basePaintBattle = paintBattle;
  paintBattle = function () { const r = basePaintBattle.apply(this, arguments); try { decorateEnemySprites(); } catch {} return r; };
}

document.addEventListener("DOMContentLoaded", () => { try { if (typeof state !== "undefined" && state && !(state.gearVer >= 1)) { migrateGear(state); save(); } } catch {} });
// Repeat visits. Playwright sets webdriver, and a worker there would cache the page under test, so tests stay on the network.
(function registerSw() {
  if (!("serviceWorker" in navigator)) return;
  let force = false;
  try { force = /(?:^|[?&])sw=1(?:&|$)/.test(location.search); if (navigator.webdriver && !force) return; } catch (e) { return; }
  const go = () => { navigator.serviceWorker.register("sw.js").catch(() => {}); };
  if (document.readyState === "complete") go(); else window.addEventListener("load", go);
})();
