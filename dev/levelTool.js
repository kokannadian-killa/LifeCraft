// DEV-ONLY: remove before launch.
// LifeCraft dev3 level tool: set the player level (1..100), +/- one level, add XP, reset XP, for testing only.
// Loaded ONLY by the guarded line at the end of index.html, and only when build-dev3.sh has flipped
// `window.LC_DEV3 = false` to true in the built index.html. A normal/prod build never loads this file.
// Second guard: host allowlist — runs only on dev3.lifecraft.world, *.lifecraft-dev3.pages.dev, localhost, 127.0.0.1.
// Removal before launch: delete this file (dev/levelTool.js + dev/REMOVE-BEFORE-LAUNCH.md) and the one
// "DEV-ONLY" <script> line at the end of index.html. Nothing else in the game references it.
(function () { // DEV-ONLY: remove before launch
  "use strict";
  if (!window.LC_DEV3) return; // DEV-ONLY: build flag (build-dev3.sh)
  // DEV-ONLY: host allowlist (not a live denylist): the same zip is uploaded to lifecraft.world, *.lifecraft.pages.dev etc.
  // dev3 hosts / localhost: always on. Any other host (lifecraft.world etc.): only with ?dev=1 (or a past ?dev=1 on this browser, until ?dev=0).
  var DEV_HOST = /^(dev3\.lifecraft\.world|([a-z0-9-]+\.)?lifecraft-dev3\.pages\.dev|localhost|127\.0\.0\.1)$/i.test(location.hostname);
  var DEV_QS = /[?&]dev=1(&|$)/.test(location.search) || (function () { try { return localStorage.getItem("lifecraft.devUnlocked") === "1" && !/[?&]dev=0(&|$)/.test(location.search); } catch (e) { return false; } })();
  if (!DEV_HOST && !DEV_QS) { console.warn("[dev level tool] disabled on this host (dev3 / localhost, or add ?dev=1)"); return; }
  if (window.lcDevLevel) return;

  var MAX = 100, MIN = 1;
  var OPEN_KEY = "lifecraft.devLevelTool.open";
  function S() { try { return typeof state !== "undefined" ? state : null; } catch (e) { return null; } } // app.js global `let state`
  function cost(L) { return LifeCraftEngine.xpToNext(L); }
  function B() { return window.LCBattle || null; }
  function gates() { try { return (B() && B().HORDE_CONFIG && B().HORDE_CONFIG.shadow && B().HORDE_CONFIG.shadow.gates) || []; } catch (e) { return []; } }
  function atGate(s) { try { return !!(B() && B().activeGate && B().activeGate(s) === s.level); } catch (e) { return false; } }

  // Persist + repaint exactly like the game does after any XP grant (save() also enforces Shadow gates).
  function commit(why, lvl0) {
    var s = S(); if (!s) return null;
    if (lvl0 != null && s.level !== lvl0) {
      try { if (s.level > lvl0 && B() && B().SFX) B().SFX.play("levelup"); } catch (e) {}
      try { if (s.level > lvl0 && B() && B().HAPTICS) B().HAPTICS.buzz("victory"); } catch (e) {}
      try { if (typeof toast === "function") toast((s.level > lvl0 ? "Level up! " : "Level down: ") + "now level " + s.level + " (dev tool)"); } catch (e) {}
    }
    try { if (typeof save === "function") save(); } catch (e) { console.warn("[dev level tool] save", e); }
    try { if (typeof render === "function") render(); } catch (e) {}
    try { if (typeof paintWorld === "function" && document.getElementById("world")) paintWorld(); } catch (e) {}
    try { window.dispatchEvent(new CustomEvent("lifecraft:devlevel", { detail: { level: s.level, xp: s.xp, why: why } })); } catch (e) {}
    paint();
    return info();
  }

  // The same loop the game runs after every XP grant (app.js finishPlace / engine completeQuest):
  // xp -= xpToNext(level); level += 1; talents += 1; stops at an uncleared Shadow Self gate.
  function levelLoop(s, cap) {
    var n = 0;
    while (s.xp >= cost(s.level) && !atGate(s) && (cap == null || s.level < cap)) { s.xp -= cost(s.level); s.level += 1; s.talents = (s.talents || 0) + 1; n++; }
    return n;
  }

  // gateMode: "below" (default) = Shadow gates under the target count as cleared, gates at/above it are not;
  // "upto" = the gate AT the target is cleared too; "keep" = leave gate progress alone (save() may then pull you back to an uncleared gate).
  function setLevel(target, gateMode) {
    var s = S(); if (!s) return null;
    target = Math.max(MIN, Math.min(MAX, Math.round(Number(target) || MIN)));
    gateMode = gateMode || (panelGateMode());
    if (gateMode !== "keep" && B() && B().shadowState) {
      var sg = B().shadowState();
      gates().forEach(function (g) { if (g < target || (gateMode === "upto" && g === target)) sg.cleared[g] = true; else delete sg.cleared[g]; });
      sg.bank = 0;
    }
    var into = Math.max(0, s.xp || 0), lvl0 = s.level || 0;
    if (target > (s.level || 0)) {
      // Real level-ups: grant exactly the XP for each level, then run the game's loop.
      var grant = 0; for (var L = s.level || 0; L < target; L++) grant += cost(L);
      s.xp = into + grant;
      levelLoop(s, target);
    } else {
      // Going down: undo level-ups (level -1, talent -1 each), like shadowGateApply does.
      while ((s.level || 0) > target) { s.level -= 1; s.talents = Math.max(0, (s.talents || 0) - 1); }
      if (s.level < MIN) s.level = MIN;
    }
    s.xp = Math.min(into, cost(s.level) - 1);
    return commit("set " + target, lvl0);
  }
  function addXp(n) {
    var s = S(); if (!s) return null;
    var lvl0 = s.level || 0;
    s.xp = Math.max(0, (s.xp || 0) + Math.round(Number(n) || 0));
    levelLoop(s, MAX);
    return commit("xp " + n, lvl0);
  }
  function fillBar() { var s = S(); return s ? addXp(cost(s.level) - (s.xp || 0)) : null; }
  function resetXp() { var s = S(); if (!s) return null; s.xp = 0; return commit("reset xp"); }
  function info() {
    var s = S(); if (!s) return null;
    var g = B() && B().activeGate ? B().activeGate(s) : null;
    var hp = null; try { hp = B() && B().playerMaxHp ? B().playerMaxHp() : null; } catch (e) {}
    var gearReady = 0; try { gearReady = (LifeCraftEngine.GEAR || []).filter(function (x) { return (x.level || 0) <= s.level; }).length; } catch (e) {}
    var overlay = s.level >= 75 ? "Asmodeus" : s.level >= 50 ? "Leviathan" : s.level >= 25 ? "Beelzebub" : "Lucifer";
    return { level: s.level, xp: s.xp, xpToNext: cost(s.level), talents: s.talents || 0, maxHp: hp, gearUnlocked: gearReady, shadowGate: g, overlay: overlay };
  }

  // ---- panel ----
  var css = "#lc-devlvl{position:fixed;left:8px;bottom:calc(76px + env(safe-area-inset-bottom));z-index:9999;background:rgba(18,14,12,.94);color:#e8dcc4;border:1px solid #e23b78;border-radius:6px;padding:8px 10px;font:12px/1.35 system-ui,sans-serif;width:min(272px,calc(100vw - 16px));max-height:calc(100vh - 110px);overflow:auto;box-sizing:border-box;box-shadow:0 4px 16px rgba(0,0,0,.5)}" +
    "#lc-devlvl b.t{color:#ff6fa6;letter-spacing:.08em;font-size:11px}#lc-devlvl .row{display:flex;gap:4px;align-items:center;margin-top:6px;flex-wrap:wrap}" +
    "#lc-devlvl button{background:#2a211b;color:#e8dcc4;border:1px solid #6a5440;border-radius:4px;padding:6px 9px;min-height:34px;min-width:34px;cursor:pointer;font:inherit;touch-action:manipulation}#lc-devlvl button.up{background:#5a1d36;border-color:#e23b78;font-weight:700}#lc-devlvl button:hover{border-color:#e23b78}" +
    "#lc-devlvl input[type=number]{width:56px;min-height:34px;font-size:16px;box-sizing:border-box;background:#0f0c0a;color:#fff;border:1px solid #6a5440;border-radius:4px;padding:3px}#lc-devlvl .x{float:right;padding:0 6px}" +
    "#lc-devlvl .st{margin-top:6px;color:#bfae90;font-size:11px}#lc-devlvl label{font-size:11px;color:#bfae90}" +
    "#lc-devlvl-btn{position:fixed;left:8px;bottom:calc(76px + env(safe-area-inset-bottom));z-index:9998;background:#e23b78;color:#fff;border:1px solid #fff;border-radius:4px;font:800 11px/1 system-ui,sans-serif;padding:9px 11px;min-width:40px;min-height:36px;cursor:pointer;opacity:.9;touch-action:manipulation}#lc-devlvl-set{margin:4px}";
  function el(id) { return document.getElementById(id); }
  function panelGateMode() { var c = el("lc-devlvl-gate"); return c && c.checked ? "upto" : "below"; }
  function devUnlockedNow() { try { return localStorage.getItem("lifecraft.devUnlocked") === "1"; } catch (e) { return false; } }
  function open() { try { localStorage.setItem(OPEN_KEY, "1"); } catch (e) {} build(); paint(); }
  function close() { try { localStorage.removeItem(OPEN_KEY); } catch (e) {} var p = el("lc-devlvl"); if (p) p.remove(); mini(); }
  function toggle() { if (el("lc-devlvl")) close(); else open(); }
  function mini() {
    var b = el("lc-devlvl-btn");
    settingsEntry();
    if (el("lc-devlvl") || !(DEV_HOST || DEV_QS || devUnlockedNow())) { if (b) b.remove(); return; }
    if (!b) { ensureCss(); b = document.createElement("button"); b.id = "lc-devlvl-btn"; b.type = "button"; b.textContent = "LV"; b.title = "DEV level tool (Ctrl+Shift+L)"; b.onclick = open; document.body.appendChild(b); }
  }
  // Settings entry: a "Dev: level tool" button next to New game / Reset in the Settings screen.
  function settingsEntry() {
    var ng = document.querySelector('[data-act="new-game"]'); if (!ng || el("lc-devlvl-set")) return;
    var b = document.createElement("button"); b.id = "lc-devlvl-set"; b.type = "button"; b.className = "ghost dev-opt"; b.textContent = "Dev: level tool";
    b.addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); open(); }, true);
    ng.parentNode.appendChild(b);
  }
  function ensureCss() { if (!el("lc-devlvl-css")) { var st = document.createElement("style"); st.id = "lc-devlvl-css"; st.textContent = css; document.head.appendChild(st); } }
  function build() {
    if (el("lc-devlvl")) return;
    ensureCss();
    var p = document.createElement("div"); p.id = "lc-devlvl"; p.setAttribute("role", "dialog"); p.setAttribute("aria-label", "Dev level tool");
    p.innerHTML = '<b class="t">DEV · LEVEL TOOL</b><button class="x" data-dl="close" title="Close (Ctrl+Shift+L)">✕</button>' +
      '<div class="row"><button class="up" data-dl="plus" title="Level +1">Level up +1</button><button class="up" data-dl="plus5" title="Level +5">+5</button><button data-dl="minus" title="Level -1">−1</button></div>' +
      '<div class="row"><label for="lc-devlvl-in">Set level N</label><input id="lc-devlvl-in" type="number" inputmode="numeric" min="1" max="100" step="1"><button data-dl="set">Set level</button></div>' +
      '<div class="row"><button data-dl="xp100">+100 XP</button><button data-dl="xp1k">+1000 XP</button><button data-dl="fill">Fill bar</button><button data-dl="reset">Reset XP</button></div>' +
      '<div class="row"><label><input id="lc-devlvl-gate" type="checkbox"> also clear the Shadow gate at this level</label></div>' +
      '<div class="st" id="lc-devlvl-st"></div>';
    document.body.appendChild(p);
    p.addEventListener("click", function (e) {
      var t = e.target.closest("[data-dl]"); if (!t) return; e.stopPropagation();
      var s = S(), a = t.dataset.dl, inp = el("lc-devlvl-in");
      if (a === "close") return close();
      if (a === "set") return setLevel(inp.value);
      if (a === "plus" && s) return setLevel((s.level || 0) + 1);
      if (a === "plus5" && s) return setLevel((s.level || 0) + 5);
      if (a === "minus" && s) return setLevel((s.level || 0) - 1);
      if (a === "xp100") return addXp(100);
      if (a === "xp1k") return addXp(1000);
      if (a === "fill") return fillBar();
      if (a === "reset") return resetXp();
    }, true);
    el("lc-devlvl-in").addEventListener("keydown", function (e) { e.stopPropagation(); if (e.key === "Enter") setLevel(e.target.value); });
    mini();
  }
  function paint() {
    var i = info(), st = el("lc-devlvl-st"), inp = el("lc-devlvl-in"); if (!i || !st) return;
    if (inp && document.activeElement !== inp) inp.value = i.level;
    st.innerHTML = "Level <b>" + i.level + "</b> · XP " + i.xp + " / " + i.xpToNext + "<br>Talents " + i.talents + " · Max HP " + (i.maxHp == null ? "?" : i.maxHp) +
      "<br>Gear unlocked " + i.gearUnlocked + " · Overlay " + i.overlay + (i.shadowGate != null ? "<br><span style=color:#ff6fa6>Shadow gate L" + i.shadowGate + " uncleared (XP past it is banked)</span>" : "") +
      "<br><small>LV button / Settings · Ctrl+Shift+L · console: lcDevLevel</small>";
  }
  document.addEventListener("keydown", function (e) {
    if (e.ctrlKey && e.shiftKey && (e.key === "L" || e.key === "l")) { e.preventDefault(); toggle(); }
  }, true);
  function boot() {
    var want = false; try { want = localStorage.getItem(OPEN_KEY) === "1"; } catch (e) {}
    if (want) open(); else mini();
    setInterval(function () { settingsEntry(); if (el("lc-devlvl")) paint(); else mini(); }, 1500);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();

  window.lcDevLevel = { set: setLevel, plus: function (n) { var s = S(); return s && setLevel((s.level || 0) + (Number(n) || 1)); }, minus: function () { var s = S(); return s && setLevel((s.level || 0) - 1); },
    addXp: addXp, fillBar: fillBar, resetXp: resetXp, info: info, open: open, close: close, toggle: toggle, MAX: MAX }; // DEV-ONLY: remove before launch
  console.info("[dev level tool] loaded (DEV-ONLY). Ctrl+Shift+L or lcDevLevel.set(n).");
})(); // DEV-ONLY: remove before launch
