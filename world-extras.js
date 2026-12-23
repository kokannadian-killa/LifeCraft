// world-extras.js: three small world features (Ko, Dec 23 2026). Loaded lazily after the map has data.
// 1) Campfire cooking at real public parks (tap the campfire, roast a potion drop into a trail snack with a short buff, hear a rumor).
// 2) Secret traveling merchant: one nearby public park per day, only for strong karma (Good+ sky-wagon peddler, Wicked- shady smuggler).
// 3) Territory marks on public landmarks near hordes the player has beaten.
// Local only: everything is saved in localStorage. Public places only (parks / landmarks from map data), never homes.
(function () {
  "use strict";
  if (window.LCWorldExtras) return;
  var KEY = "lifecraft.worldextras.v1";
  var CAP_MARKS = 24;
  var BUFF_MS = 10 * 60 * 1000;
  var RUMORS = [
    "The baker on the corner swears her rye bread rose twice as high during the last full moon.",
    "A mail carrier says the ravens near the library now queue politely.",
    "Someone painted a tiny moustache on the park statue. The statue looks distinguished.",
    "The geese by the pond have formed a committee. Nobody knows what it decides.",
    "Old Tam claims the fountain hums a sea shanty when nobody is listening.",
    "A dog named Biscuit has been seen returning library books. Overdue, of course."
  ];
  var GOOD_WARES = [
    { id: "sun-charm", icon: "\u2600\uFE0F", name: "Blessed Sun Charm", cost: 25, buff: "xp", text: "+10% XP from battles for 10 min" },
    { id: "dawn-lantern", icon: "\uD83C\uDFEE", name: "Dawn Lantern Charm", cost: 40, buff: "gold", text: "+10% gold from battles for 10 min" }
  ];
  var EVIL_WARES = [
    { id: "gloom-monocle", icon: "\uD83D\uDD76\uFE0F", name: "Cursed Monocle of Mild Menace", cost: 25, buff: "gold", text: "+10% gold from battles for 10 min" },
    { id: "sock-doom", icon: "\uD83E\uDDE6", name: "Hexed Sock of Looming Doom", cost: 40, buff: "xp", text: "+10% XP from battles for 10 min" }
  ];

  function load() { try { return JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { return {}; } }
  function store(d) { try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) {} }
  function S() { try { return typeof state !== "undefined" ? state : null; } catch (e) { return null; } }
  function karma() {
    var s = S(); if (!s) return 0;
    var k = typeof s.karma === "number" ? s.karma : (s.act1 && typeof s.act1.karma === "number" ? s.act1.karma : 0);
    return Math.max(-100, Math.min(100, k));
  }
  // Merchant side from the existing meter stages: Good (35..67) or Saintly => good; Wicked (-67..-35) or Villainous => evil.
  function merchantSide(k) { return k >= 35 ? "good" : k <= -35 ? "evil" : null; }
  function territorySide(k) { return k < 0 ? "evil" : "good"; }
  function dayKey(d) { d = d || new Date(); return d.getFullYear() + "-" + (d.getMonth() + 1) + "-" + d.getDate(); }
  function hash(str) { var h = 2166136261; for (var i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function centroid(c) {
    if (!c || !c.length) return null;
    var la = 0, ln = 0, n = 0;
    for (var i = 0; i < c.length; i++) { var p = c[i]; if (!p) continue; var a = Array.isArray(p) ? p[0] : p.lat, b = Array.isArray(p) ? p[1] : p.lng; if (isFinite(a) && isFinite(b)) { la += a; ln += b; n++; } }
    return n ? { lat: la / n, lng: ln / n } : null;
  }
  function dist(a, b) { try { if (typeof meters === "function") return meters(a, b); } catch (e) {} var R = 6371000, dLa = (b.lat - a.lat) * Math.PI / 180, dLn = (b.lng - a.lng) * Math.PI / 180; var x = Math.sin(dLa / 2) * Math.sin(dLa / 2) + Math.cos(a.lat * Math.PI / 180) * Math.cos(b.lat * Math.PI / 180) * Math.sin(dLn / 2) * Math.sin(dLn / 2); return 2 * R * Math.asin(Math.sqrt(x)); }
  function me() {
    try { if (typeof stand === "function") { var p = stand(); if (p && isFinite(p.lat)) return { lat: p.lat, lng: p.lng }; } } catch (e) {}
    return null;
  }
  // Map features from loaded cells. Parks: t "g", k "park" (leisure park/garden/playground and recreation grass).
  function feats() {
    var out = [];
    try { if (typeof realm !== "undefined" && realm && realm.cells) realm.cells.forEach(function (c) { if (c && c.status === "ok" && !c.synthetic && Array.isArray(c.feats)) out = out.concat(c.feats); }); } catch (e) {}
    return out;
  }
  function parks(list) {
    var seen = {}, out = [];
    (list || feats()).forEach(function (f) {
      if (!f || f.t !== "g" || f.k !== "park") return;
      var c = centroid(f.c); if (!c) return;
      var id = "park-" + (f.id != null ? f.id : c.lat.toFixed(5) + "," + c.lng.toFixed(5));
      if (seen[id]) return; seen[id] = 1;
      out.push({ id: id, name: f.n || "Park", lat: c.lat, lng: c.lng });
    });
    return out;
  }
  // Public landmarks: named parks, chapels, halls, silos/elevators. Never homes or unnamed buildings.
  function landmarks(list) {
    var seen = {}, out = [];
    (list || feats()).forEach(function (f) {
      if (!f || !f.n) return;
      var ok = (f.t === "g" && f.k === "park") || (f.t === "b" && (f.k === "chapel" || f.k === "hall")) || (f.t === "p" && f.k === "hall") || (f.t === "s" && (f.k === "silo" || f.k === "elevator"));
      if (!ok) return;
      var c = f.t === "p" && Array.isArray(f.c) && !Array.isArray(f.c[0]) ? { lat: f.c[0], lng: f.c[1] } : centroid(f.c);
      if (!c || !isFinite(c.lat)) return;
      var id = "lm-" + (f.id != null ? f.id : f.n + c.lat.toFixed(5));
      if (seen[id]) return; seen[id] = 1;
      out.push({ id: id, name: f.n, lat: c.lat, lng: c.lng });
    });
    return out;
  }
  function nearest(list, from, maxM) {
    var best = null, bd = Infinity;
    list.forEach(function (p) { var d = dist(from, p); if (d < bd && (maxM == null || d <= maxM)) { bd = d; best = p; } });
    return best;
  }
  // Daily merchant spot: deterministic from the local date, picked among parks within 3 km (or the nearest few).
  function merchantSpot(day, list, from) {
    if (!list.length) return null;
    var pool = from ? list.filter(function (p) { return dist(from, p) <= 3000; }) : list.slice();
    if (!pool.length && from) pool = list.slice().sort(function (a, b) { return dist(from, a) - dist(from, b); }).slice(0, 3);
    pool = pool.slice().sort(function (a, b) { return a.id < b.id ? -1 : a.id > b.id ? 1 : 0; });
    return pool[hash("merchant-" + day) % pool.length];
  }
  // Territory: a landmark is claimed when a horde within 250 m of it has been beaten.
  function claimedLandmarks(lms, wonHordes) {
    var out = [];
    lms.forEach(function (lm) { if (wonHordes.some(function (h) { return dist(lm, h) <= 250; })) out.push(lm); });
    return out.slice(0, CAP_MARKS);
  }
  function wonHordes() {
    var d = load(), w = d.won || [];
    return w;
  }
  function buffActive(d) { d = d || load(); return d.buff && d.buff.until > Date.now() ? d.buff : null; }

  // ---------- UI ----------
  function css() {
    if (document.getElementById("lcx-css")) return;
    var st = document.createElement("style"); st.id = "lcx-css";
    st.textContent = "#world .marks .extra-mark.lcx{pointer-events:auto;cursor:pointer;font-size:26px;line-height:1;filter:drop-shadow(0 2px 2px rgba(0,0,0,.6));z-index:31}" +
      "#world .marks .extra-mark.lcx-terr{font-size:20px;pointer-events:none}" +
      "#world .marks .extra-mark.lcx-evil.lcx-terr{text-shadow:0 0 10px #a050ff,0 0 18px #a050ff}" +
      "#world .marks .extra-mark.lcx-good.lcx-terr{text-shadow:0 0 8px #ffd86b}" +
      ".lcx-sheet{padding:14px}.lcx-sheet .lcx-row{display:flex;gap:8px;align-items:center;justify-content:space-between;margin:8px 0;padding:8px;border:1px solid rgba(255,220,150,.25);border-radius:10px}" +
      ".lcx-rumor{font-style:italic;margin-top:10px;opacity:.9}.lcx-buff{position:absolute;left:50%;transform:translateX(-50%);top:calc(env(safe-area-inset-top,0px) + 118px);z-index:40;font-size:12px;padding:3px 8px;border-radius:10px;background:rgba(20,14,8,.8);color:#ffe6a8;pointer-events:none}";
    document.head.appendChild(st);
  }
  function modal() { return document.getElementById("modal"); }
  function openSheet(html) { var m = modal(); if (!m) return; m.innerHTML = '<div class="sheet lcx-sheet" role="dialog">' + html + '<button type="button" class="ghost" data-lcx="close">Close</button></div>'; m.hidden = false; }
  function closeSheet() { var m = modal(); if (m) { m.hidden = true; } }
  function toastMsg(t) { try { if (typeof toast === "function") return toast(t); } catch (e) {} }
  function esc2(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }

  function potionList() {
    var s = S(); var p = (s && s.potions) || {};
    var out = [];
    if (p.heal > 0) out.push({ id: "heal", icon: "\uD83E\uDDEA", name: "Healing potion", n: p.heal });
    if (p.fury > 0) out.push({ id: "fury", icon: "\uD83C\uDF36\uFE0F", name: "Fury potion", n: p.fury });
    return out;
  }
  function openCampfire() {
    var list = potionList();
    var rows = list.map(function (p) { return '<div class="lcx-row"><span>' + p.icon + " " + esc2(p.name) + " \u00D7" + p.n + '</span><button type="button" class="primary" data-lcx="cook" data-id="' + p.id + '">Roast</button></div>'; }).join("");
    var rumor = RUMORS[Math.floor(Math.random() * RUMORS.length)];
    openSheet('<div class="eyebrow">\uD83D\uDD25 CAMPFIRE</div><h2>Trail snacks</h2><p class="note">Roast a potion you won from monsters into a trail snack. Each snack gives +10% XP for 10 minutes. Gear is never used.</p>' +
      (rows || '<p class="note">No potion drops to roast yet. Win a horde battle to find some.</p>') +
      '<p class="lcx-rumor">\uD83D\uDDE3\uFE0F A passing local leans in: "' + esc2(rumor) + '"</p>');
  }
  function cook(id) {
    var s = S(); if (!s) return false;
    s.potions = s.potions || { heal: 1, fury: 0 };
    if (!(s.potions[id] > 0)) { toastMsg("Nothing to roast."); return false; }
    s.potions[id]--;
    var d = load(); d.buff = { kind: "xp", mult: 1.1, until: Date.now() + BUFF_MS, label: "\uD83C\uDF62 Trail snack: +10% XP" }; store(d);
    try { if (typeof save === "function") save(); } catch (e) {}
    closeSheet(); toastMsg("Roasted! +10% XP for 10 minutes."); paintBuff();
    return true;
  }
  function openMerchant() {
    var side = merchantSide(karma()); if (!side) return;
    var s = S() || {}; var wares = side === "good" ? GOOD_WARES : EVIL_WARES;
    var rows = wares.map(function (w) { return '<div class="lcx-row"><span>' + w.icon + " <b>" + esc2(w.name) + "</b><br><small>" + esc2(w.text) + "</small></span><button type=\"button\" class=\"primary\" data-lcx=\"buy\" data-id=\"" + w.id + "\">" + w.cost + " gold</button></div>"; }).join("");
    var head = side === "good" ? '<div class="eyebrow">\u2601\uFE0F SKY-WAGON PEDDLER</div><h2>Blessed charms</h2><p class="note">A glowing wagon drifts down. "For a kind soul, a fair price."</p>'
      : '<div class="eyebrow">\uD83C\uDFAA SHADY SMUGGLER</div><h2>Cursed gag gear</h2><p class="note">A cloaked figure opens a coat full of oddities. "No refunds. No questions."</p>';
    openSheet(head + '<p class="note">Your gold: ' + (s.coins || 0) + "</p>" + rows);
  }
  function buy(id) {
    var side = merchantSide(karma()); if (!side) return false;
    var w = (side === "good" ? GOOD_WARES : EVIL_WARES).filter(function (x) { return x.id === id; })[0]; if (!w) return false;
    var s = S(); if (!s) return false;
    if (!((s.coins || 0) >= w.cost)) { toastMsg("Not enough gold."); return false; }
    s.coins -= w.cost;
    var d = load(); d.buff = { kind: w.buff, mult: 1.1, until: Date.now() + BUFF_MS, label: w.icon + " " + w.name }; d.bought = (d.bought || 0) + 1; store(d);
    try { if (typeof save === "function") save(); } catch (e) {}
    closeSheet(); toastMsg(w.name + ": " + w.text + "."); paintBuff();
    return true;
  }
  function paintBuff() {
    var b = buffActive(); var el = document.getElementById("lcx-buff");
    if (!b) { if (el) el.remove(); return; }
    if (!el) { el = document.createElement("div"); el.id = "lcx-buff"; el.className = "lcx-buff"; (document.querySelector(".main") || document.body).appendChild(el); }
    var mins = Math.max(1, Math.ceil((b.until - Date.now()) / 60000));
    el.textContent = (b.label || "Buff") + " \u00B7 " + mins + " min";
  }

  // ---------- map marks ----------
  var placed = { camp: "", merchant: "", terr: "" };
  function api() { var M = window.LifeCraftMap; return M && typeof M.addMarker === "function" ? M : null; }
  function put(id, lat, lng, cls, html, kind) { var M = api(); if (!M) return; M.addMarker({ id: id, lat: lat, lng: lng, className: cls, kind: kind, html: html }); }
  function drop(id) { var M = api(); if (M && typeof M.removeMarker === "function") M.removeMarker(id); }
  function refresh() {
    if (!api()) return;
    var from = me(); var ps = parks();
    // campfires: up to 3 nearest parks
    var near = from ? ps.slice().sort(function (a, b) { return dist(from, a) - dist(from, b); }).slice(0, 3) : ps.slice(0, 3);
    var ck = near.map(function (p) { return p.id; }).join("|");
    if (ck !== placed.camp) { placed.camp.split("|").forEach(function (id) { if (id) drop("lcx-camp-" + id); }); near.forEach(function (p) { put("lcx-camp-" + p.id, p.lat, p.lng, "lcx lcx-camp", "\uD83D\uDD25", "campfire"); }); placed.camp = ck; }
    // merchant
    var side = merchantSide(karma()); var spot = side ? merchantSpot(dayKey(), ps, from) : null;
    var mk = spot ? side + spot.id : "";
    if (mk !== placed.merchant) { drop("lcx-merchant"); if (spot) put("lcx-merchant", spot.lat + 0.00008, spot.lng + 0.00008, "lcx lcx-merchant lcx-" + side, side === "good" ? "\uD83D\uDED2\u2728" : "\uD83E\uDD77", "merchant"); placed.merchant = mk; }
    // territory
    var k = karma(), ts = territorySide(k); var claimed = claimedLandmarks(landmarks(), wonHordes());
    var tk = ts + claimed.map(function (p) { return p.id; }).join("|");
    if (tk !== placed.terr) {
      placed.terr.split("|").slice(1).forEach(function (id) { if (id) drop("lcx-terr-" + id); });
      claimed.forEach(function (p) { put("lcx-terr-" + p.id, p.lat, p.lng, "lcx-terr lcx-" + ts, ts === "good" ? "\uD83C\uDF3A\uD83C\uDFEE" : "\uD83C\uDFF4\u2620\uFE0F", "territory"); });
      placed.terr = tk;
    }
    paintBuff();
  }

  // Horde wins: battle stats (byHorde) grow on a win. Record the horde's spot from the battle creature event.
  var lastFoe = null;
  window.addEventListener("lifecraft:battlecreature", function (e) {
    var c = e && e.detail; if (!c) return;
    try { var h = typeof FIELD !== "undefined" && FIELD.hordes ? FIELD.hordes.filter(function (x) { return x.id === c.spawnId; })[0] : null; if (h && isFinite(h.lat)) lastFoe = { lat: h.lat, lng: h.lng }; } catch (x) {}
  });
  function wins() { var s = S(); return s && s.battleStats && typeof s.battleStats.wins === "number" ? s.battleStats.wins : 0; }
  function bonus(xp, gold) {
    var b = buffActive(), s = S(); if (!b || !s) return;
    if (b.kind === "xp" && xp > 0) s.xp = (s.xp || 0) + Math.round(xp * (b.mult - 1));
    if (b.kind === "gold" && gold > 0) s.coins = (s.coins || 0) + Math.round(gold * (b.mult - 1));
  }
  var lastWins = wins();
  function checkWins() {
    var w = wins(); if (w <= lastWins) { lastWins = w; return; }
    lastWins = w;
    var at = lastFoe || me(); if (!at) return;
    var d = load(); d.won = d.won || [];
    if (!d.won.some(function (h) { return dist(h, at) < 5; })) { d.won.push({ lat: at.lat, lng: at.lng }); if (d.won.length > 60) d.won = d.won.slice(-60); store(d); }
    refresh();
  }

  document.addEventListener("click", function (e) {
    var t = e.target; if (!t || !t.closest) return;
    var mark = t.closest(".extra-mark[data-mark-id^='lcx-']");
    if (mark) {
      var id = mark.getAttribute("data-mark-id");
      if (id.indexOf("lcx-camp-") === 0) { e.stopPropagation(); openCampfire(); }
      else if (id === "lcx-merchant") { e.stopPropagation(); openMerchant(); }
      return;
    }
    var b = t.closest("[data-lcx]"); if (!b) return;
    var a = b.getAttribute("data-lcx");
    if (a === "close") closeSheet();
    else if (a === "cook") cook(b.getAttribute("data-id"));
    else if (a === "buy") buy(b.getAttribute("data-id"));
  }, true);

  css();
  window.addEventListener("lifecraft:mapdata", function () { refresh(); });
  setInterval(function () { checkWins(); refresh(); }, 5000);
  refresh();

  window.LCWorldExtras = { parks: parks, landmarks: landmarks, merchantSpot: merchantSpot, merchantSide: merchantSide, territorySide: territorySide, claimedLandmarks: claimedLandmarks, dayKey: dayKey, karma: karma, cook: cook, buy: buy, openCampfire: openCampfire, openMerchant: openMerchant, refresh: refresh, bonus: bonus, KEY: KEY, CAP_MARKS: CAP_MARKS };
})();
