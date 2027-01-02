/* LifeCraft NPC voices (Jan 1, 2027). Free placeholder voices from the browser's built-in
 * Web Speech API (speechSynthesis). No key, no backend, no audio files. Text still shows.
 * Speaks the NPC line whenever a dialogue (.dialogue) appears in #modal, for story NPCs and villagers.
 * Each NPC keeps one voice: a stable pick from the device voices plus its own pitch and rate.
 * Options toggle "NPC voices" (state.npcVoice, default on). Stops when the dialogue closes, changes or is skipped.
 * Fails silently when speech is not supported. */
(function (g) {
  "use strict";
  // pitch, rate, prefer: consistent character per NPC id (story NPCs first, then the village NPCs).
  var PROFILES = {
    alden: { pitch: 0.9, rate: 0.95 }, maren: { pitch: 1.15, rate: 0.9 }, dorran: { pitch: 0.7, rate: 0.88 },
    tamsin: { pitch: 1.3, rate: 1.08 }, malvane: { pitch: 0.55, rate: 0.82 }, vexa: { pitch: 1.05, rate: 1.0 },
    corvin: { pitch: 0.65, rate: 0.85 }, skarn: { pitch: 0.85, rate: 1.1 }, rook: { pitch: 0.8, rate: 1.02 },
    ixara: { pitch: 0.95, rate: 0.84 }, pennywhistle: { pitch: 0.6, rate: 1.05 },
    warden: { pitch: 0.75, rate: 0.92 }, sera: { pitch: 1.2, rate: 0.95 }, brann: { pitch: 0.68, rate: 0.9 },
    "mirror-haloed": { pitch: 1.18, rate: 0.98 }, "mirror-horned": { pitch: 0.62, rate: 0.9 }
  };
  function hash(s) { var h = 2166136261; s = String(s || ""); for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function profileFor(id) {
    if (PROFILES[id]) return { pitch: PROFILES[id].pitch, rate: PROFILES[id].rate };
    var h = hash(id);
    return { pitch: Math.round((0.6 + (h % 80) / 100) * 100) / 100, rate: Math.round((0.85 + ((h >>> 8) % 25) / 100) * 100) / 100 };
  }
  function synth() { try { return g.speechSynthesis && typeof g.SpeechSynthesisUtterance === "function" ? g.speechSynthesis : null; } catch (x) { return null; } }
  function supported() { return !!synth(); }
  function enabled(user) {
    var u = user;
    if (!u) { try { u = typeof state !== "undefined" ? state : g.state; } catch (x) { u = g.state; } }
    return !(u && u.npcVoice === false);
  }
  function voiceList() {
    var s = synth(); if (!s) return [];
    var all = [];
    try { all = s.getVoices() || []; } catch (x) { all = []; }
    var en = all.filter(function (v) { return /^en/i.test(v.lang || ""); });
    var list = en.length ? en : all;
    return list.slice().sort(function (a, b) { return String(a.name).localeCompare(String(b.name)); });
  }
  function pickVoice(id) { var list = voiceList(); return list.length ? list[hash(id) % list.length] : null; }
  var lastKey = "";
  function stop() {
    lastKey = "";
    var s = synth(); if (!s) return;
    try { s.cancel(); } catch (x) {}
  }
  function speak(id, text, user) {
    var s = synth();
    if (!s || !enabled(user)) return false;
    text = String(text || "").replace(/\s+/g, " ").trim();
    if (!text) return false;
    var key = id + "|" + text;
    if (key === lastKey) return false;
    try {
      s.cancel();
      var u = new g.SpeechSynthesisUtterance(text);
      var p = profileFor(id);
      u.pitch = p.pitch; u.rate = p.rate; u.volume = 1;
      var v = pickVoice(id);
      // A voice object the browser rejects must not silence the line: fall back to the default voice.
      if (v) { try { u.voice = v; } catch (e) {} if (v.lang) u.lang = v.lang; }
      lastKey = key;
      s.speak(u);
      return true;
    } catch (x) { return false; }
  }
  // Reads the open dialogue: speaker id from data-npc, else the speaker name; line = the NPC's note text.
  function readDialogue(modal) {
    if (!modal || modal.hidden) return null;
    var d = modal.querySelector && modal.querySelector(".dialogue");
    if (!d) return null;
    var h = d.querySelector("h2");
    var name = h ? h.textContent.trim() : "";
    var id = d.getAttribute("data-npc") || "";
    if (!id) {
      try {
        var packs = [g.LifeCraftAct1, g.LifeCraftAct2].filter(Boolean);
        for (var i = 0; i < packs.length && !id; i++) (packs[i].npcs || []).forEach(function (n) { if (!id && n.name === name) id = n.id; });
      } catch (x) {}
    }
    var line = d.querySelector("p.note");
    return { id: id || name || "npc", name: name, text: line ? line.textContent : "" };
  }
  function sync() {
    try {
      var modal = g.document && document.getElementById("modal");
      var info = readDialogue(modal);
      if (!info) { if (lastKey) stop(); return; }
      speak(info.id, info.text);
    } catch (x) {}
  }
  function watch() {
    if (!g.document || typeof MutationObserver === "undefined") return;
    var modal = document.getElementById("modal");
    if (!modal) return;
    try {
      new MutationObserver(sync).observe(modal, { childList: true, subtree: true, attributes: true, attributeFilter: ["hidden"] });
      document.addEventListener("change", function (ev) {
        var b = ev.target;
        if (b && b.dataset && b.dataset.act === "pref" && b.dataset.id === "npcVoice" && !b.checked) stop();
      }, false);
      g.addEventListener("pagehide", stop);
    } catch (x) {}
  }
  var api = { supported: supported, enabled: enabled, speak: speak, stop: stop, sync: sync, profileFor: profileFor, pickVoice: pickVoice, readDialogue: readDialogue, PROFILES: PROFILES };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  g.LifeCraftNpcVoice = api;
  if (g.document) { if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", watch); else watch(); }
})(typeof globalThis !== "undefined" ? globalThis : this);
