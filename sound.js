/* LifeCraft sound: SFX + music, gated by the in-game sound option (state.sound). */
(function () {
  var BASE = "assets/audio/";
  var SFX = {
    "quest-complete": ["quest-complete", "quest-complete-2"],
    "xp-gain": ["xp-tick-gain"],
    "gold-gain": ["gold-gain", "gold-gain-2"],
    "cache-reveal": ["cache-gold-reveal"],
    "loot": ["loot-grab"],
    "item-sold": ["item-sold"],
    "raven": ["raven-flyby-call-1", "raven-flyby-call-2", "raven-flyby-call-3", "raven-flyby-call-4"],
    "raven-flying": ["raven-flying", "raven-sound-flying"],
    "pane-face": ["pane-face-startle"],
    "strike": ["user-strike-lunge-1", "user-strike-lunge-2", "user-strike-lunge-3", "user-strike-lunge-4"],
    "horde-answer": ["horde-answer-lunge-1", "horde-answer-lunge-2"],
    "male-attack": ["male-medieval-attack-1", "male-medieval-attack-3", "male-medieval-attack-4"],
    "male-injured": ["male-medieval-attack-injured"],
    "injured": ["female-injured", "female-injured-or-death"],
    // Stalkers (STALKERS-SPEC): original synthesized cues; also need Scares > 0 (lifecraft.scares 0-3)
    "stalker-sting": ["stalker-sting"],
    "stalker-heartbeat": ["stalker-heartbeat"],
    "stalker-whisper": ["stalker-whisper"]
  };
  var MUSIC = {
    "hub": ["sanctum-hub", "sanctum-hub-2"],
    "guild": ["guild-hearth", "guild-hearth-2"],
    "combat": ["one-more-pull"],
    "combat-loop": ["blade-loop"],
    "market": ["strings-shadowed-market-square"],
    "town": ["strings-halls-of-the-forgotten-town"],
    "stonegate": ["strings-stonegate-reverie"],
    "old-hall": ["strings-ruin-of-the-old-hall"],
    "ascension": ["runes-of-ascension"],
    "iron-sky": ["runes-of-the-iron-sky"]
  };
  var SFX_VOL = 0.8, MUSIC_VOL = 0.3, FADE = 1200;
  var gate = function () { return true; };
  var unlocked = false, cache = {}, cur = null, curTrack = null, wanted = null, ravenT = null;
  function pick(a) { return a[Math.floor(Math.random() * a.length)]; }
  function introOn() { var i = window.lifecraftIntro; return !!(i && i.root && document.body.contains(i.root)); }
  function ok() { return !!gate() && unlocked && !introOn(); }
  function load(path) { if (!cache[path]) { var a = new Audio(); a.preload = "auto"; a.src = path; cache[path] = a; } return cache[path]; }
  function fade(a, to, ms, done) {
    var from = a.volume, t0 = Date.now();
    clearInterval(a._f);
    a._f = setInterval(function () {
      var k = Math.min(1, (Date.now() - t0) / ms); a.volume = from + (to - from) * k;
      if (k >= 1) { clearInterval(a._f); if (done) done(); }
    }, 50);
  }
  function play(ev) {
    var list = SFX[ev]; if (!list || !ok()) return null;
    if (ev.indexOf("stalker-") === 0) { var sc = 0; try { sc = Number(localStorage.getItem("lifecraft.scares") || 0); } catch (e) {} if (!(sc > 0)) return null; }
    var base = load(BASE + "sfx/" + pick(list) + ".mp3");
    var a = base.cloneNode(); a.volume = SFX_VOL;
    var p = a.play(); if (p && p.catch) p.catch(function () {});
    return a;
  }
  function music(track) {
    wanted = track || null;
    if (!ok() || !wanted || !MUSIC[wanted]) { if (!wanted || !gate()) stopMusic(); return; }
    if (curTrack === wanted && cur) return;
    var old = cur; curTrack = wanted;
    var a = load(BASE + "music/" + pick(MUSIC[wanted]) + ".mp3");
    a.loop = true; a.volume = 0; a.currentTime = 0;
    var p = a.play(); if (p && p.catch) p.catch(function () {});
    fade(a, MUSIC_VOL, FADE); cur = a;
    if (old && old !== a) fade(old, 0, FADE, function () { old.pause(); });
    raven();
  }
  function stopMusic() { if (cur) { var o = cur; fade(o, 0, 400, function () { o.pause(); }); } cur = null; curTrack = null; }
  function stop() { stopMusic(); wanted = null; clearTimeout(ravenT); }
  function raven() {
    clearTimeout(ravenT);
    ravenT = setTimeout(function () { if (curTrack === "hub" && Math.random() < 0.6) play("raven"); raven(); }, 60000 + Math.random() * 90000);
  }
  function unlock() { if (unlocked) return; unlocked = true; if (wanted) music(wanted); }
  ["pointerdown", "keydown", "touchstart"].forEach(function (e) { window.addEventListener(e, unlock, { capture: true, passive: true }); });
  window.addEventListener("lifecraft:intro-done", function () { if (wanted) music(wanted); });
  window.LifeCraftSound = {
    play: play, music: music, stop: stop, events: Object.keys(SFX), tracks: Object.keys(MUSIC),
    setGate: function (fn) { gate = fn; },
    refresh: function () { if (!gate()) { var w = wanted; stop(); wanted = w; } else if (wanted) music(wanted); },
    _state: function () { return { unlocked: unlocked, track: curTrack, wanted: wanted }; }
  };
})();
