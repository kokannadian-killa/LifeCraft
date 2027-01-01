/* LifeCraft Act story engine (Act 1+). Pure rules + optional DOM.
   Required pack format is documented at the top of story-act1.js.
   No audio. No penalties. Gating only hides optional content. */
(function (g) {
  "use strict";

  var KARMA_MIN = -100, KARMA_MAX = 100;
  var LANE_GOOD = 20, LANE_EVIL = -20;
  var POI_MAX_M = 2000;
  var FALLBACK_M = 180;
  var STAGES = [
    { id: "villainous", min: -100, max: -68, label: "Villainous" },
    { id: "wicked", min: -67, max: -35, label: "Wicked" },
    { id: "shady", min: -34, max: -12, label: "Shady" },
    { id: "neutral", min: -11, max: 11, label: "Neutral" },
    { id: "kind", min: 12, max: 34, label: "Kind-ish" },
    { id: "good", min: 35, max: 67, label: "Good" },
    { id: "saintly", min: 68, max: 100, label: "Saintly" }
  ];
  var APPEAR = {
    saintly: { tint: "warm-bright", aura: "gold-strong", eyes: "none", outline: "halo" },
    good: { tint: "warm", aura: "gold", eyes: "none", outline: "soft-halo" },
    kind: { tint: "warm-soft", aura: "gold-faint", eyes: "none", outline: "none" },
    neutral: { tint: "none", aura: "none", eyes: "none", outline: "none" },
    shady: { tint: "cool", aura: "ember-faint", eyes: "none", outline: "shadow-soft" },
    wicked: { tint: "dark", aura: "ember", eyes: "red", outline: "shadow" },
    villainous: { tint: "darker", aura: "ember-strong", eyes: "ember", outline: "shadow-strong" }
  };
  var POI_KINDS = { park: 1, garden: 1, playground: 1, chapel: 1, hall: 1, stall: 1, library: 1, cafe: 1, monument: 1 };
  var STORY_KINDS = { park: 1, garden: 1, playground: 1, wood: 1, chapel: 1, hall: 1, stall: 1, library: 1, cafe: 1, grave: 1 };

  function clampKarma(n) {
    n = Number(n);
    if (!isFinite(n)) return 0;
    n = Math.round(n);
    if (n < KARMA_MIN) return KARMA_MIN;
    if (n > KARMA_MAX) return KARMA_MAX;
    return n;
  }
  function isInt(n) { return typeof n === "number" && isFinite(n) && Math.round(n) === n; }
  function stageOf(karma) {
    var k = clampKarma(karma);
    for (var i = 0; i < STAGES.length; i++) if (k >= STAGES[i].min && k <= STAGES[i].max) return STAGES[i];
    return STAGES[3];
  }
  function appearanceForStage(stageId) {
    var id = typeof stageId === "object" && stageId ? stageId.id : stageId;
    return APPEAR[id] || APPEAR.neutral;
  }
  function laneFromKarma(karma) {
    var k = clampKarma(karma);
    if (k >= LANE_GOOD) return "good";
    if (k <= LANE_EVIL) return "evil";
    return "both";
  }
  function introLean(origin) {
    if (!origin) return 0;
    var text = String((origin.become || "") + " " + (origin.leaving || "") + " " + ((origin.goals || []).join(" ")) + " " + (origin.calling || "")).toLowerCase();
    var good = /kinder|connected|calm|rest|family|connect|sleep|kind/.test(text);
    var bold = /braver|career|stronger|quit|money|ambition/.test(text);
    if (good && !bold) return 12;
    if (bold && !good) return -12;
    return 0;
  }
  function blankAct(origin) {
    return {
      v: 1,
      act: 1,
      karma: introLean(origin),
      kmTravelled: 0,
      started: false,
      firstPoi: null,
      quests: {},
      counters: { chests: 0, defeats: 0, byKind: {} },
      localOnly: true
    };
  }
  function sanitizeAct(raw, origin) {
    var b = blankAct(origin);
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) return b;
    var out = {
      v: 1,
      act: 1,
      karma: clampKarma(raw.karma != null ? raw.karma : b.karma),
      kmTravelled: isFinite(Number(raw.kmTravelled)) ? Math.max(0, Number(raw.kmTravelled)) : 0,
      started: !!raw.started,
      firstPoi: raw.firstPoi && typeof raw.firstPoi === "object" ? raw.firstPoi : null,
      // J21: saved anchor for Act 1 NPC positions (kept across reloads; dropped if malformed).
      npcAnchor: raw.npcAnchor && isFinite(Number(raw.npcAnchor.lat)) && isFinite(Number(raw.npcAnchor.lng)) ? { lat: Number(raw.npcAnchor.lat), lng: Number(raw.npcAnchor.lng) } : null,
      quests: raw.quests && typeof raw.quests === "object" && !Array.isArray(raw.quests) ? raw.quests : {},
      counters: raw.counters && typeof raw.counters === "object" ? raw.counters : b.counters,
      localOnly: true
    };
    if (!out.counters || typeof out.counters !== "object") out.counters = b.counters;
    out.counters.chests = Math.max(0, Math.floor(Number(out.counters.chests) || 0));
    out.counters.defeats = Math.max(0, Math.floor(Number(out.counters.defeats) || 0));
    out.counters.byKind = out.counters.byKind && typeof out.counters.byKind === "object" ? out.counters.byKind : {};
    return out;
  }
  function ensureAct(user, origin) {
    user = user || {};
    user.karma = clampKarma(user.karma != null ? user.karma : (user.act1 && user.act1.karma));
    user.act1 = sanitizeAct(user.act1, origin || (user.storyOrigin) || null);
    if (user.karma !== user.act1.karma) {
      if (user.act1.karma && !user.karma) user.karma = user.act1.karma;
      else user.act1.karma = user.karma;
    }
    return user;
  }

  function meters(a, b) {
    if (!a || !b || !isFinite(a.lat) || !isFinite(b.lat)) return Infinity;
    var R = 6371000;
    var dLat = (b.lat - a.lat) * Math.PI / 180;
    var dLng = (b.lng - a.lng) * Math.PI / 180;
    var s = Math.sin(dLat / 2) * Math.sin(dLat / 2) + Math.cos(a.lat * Math.PI / 180) * Math.cos(b.lat * Math.PI / 180) * Math.sin(dLng / 2) * Math.sin(dLng / 2);
    return 2 * R * Math.asin(Math.min(1, Math.sqrt(s)));
  }
  function featKind(f) {
    if (!f) return "";
    if (f.t === "g") return f.k === "wood" ? "wood" : f.k === "grave" ? "grave" : (f.k === "park" ? "park" : "");
    if (f.t === "p") {
      if (f.k === "chapel") return "chapel";
      if (f.k === "hall") return "hall";
      if (f.k === "stall") return "stall";
      return f.k || "";
    }
    if (f.k === "chapel") return "chapel";
    if (f.am === "library" || /library/i.test(f.n || "")) return "library";
    if (f.am === "cafe" || f.am === "restaurant" || f.am === "pub") return "cafe";
    if (f.am === "place_of_worship") return "chapel";
    if (f.am === "school" || f.am === "community_centre") return "hall";
    if (f.leisure === "park" || f.leisure === "garden" || f.leisure === "playground") return "park";
    return "";
  }
  function featCenter(f) {
    if (isFinite(f.lat) && isFinite(f.lng)) return { lat: +f.lat, lng: +f.lng };
    var c = f.c && f.c[0];
    if (c && isFinite(c[0]) && isFinite(c[1])) return { lat: c[0], lng: c[1] };
    if (c && isFinite(c.lat)) return { lat: c.lat, lng: c.lng };
    return null;
  }
  function collectPois(list) {
    var out = [];
    (list || []).forEach(function (f) {
      var kind = f.kind || featKind(f);
      if (!kind || !(STORY_KINDS[kind] || POI_KINDS[kind])) return;
      var at = featCenter(f);
      if (!at) return;
      out.push({ name: f.n || f.name || "", kind: kind, lat: at.lat, lng: at.lng, real: f.real !== false && !f.syn });
    });
    return out;
  }
  function pickNearestPoi(origin, pois, opts) {
    opts = opts || {};
    var maxM = opts.maxM != null ? opts.maxM : POI_MAX_M;
    var gpsOff = !!opts.gpsOff;
    var list = collectPois(pois);
    var best = null, bd = Infinity;
    if (!gpsOff && origin && isFinite(origin.lat)) {
      list.forEach(function (p) {
        var d = meters(origin, p);
        if (d < bd && d <= maxM) { bd = d; best = p; }
      });
    }
    if (best) {
      return {
        name: best.name || storyName(best.kind),
        kind: best.kind,
        lat: best.lat,
        lng: best.lng,
        real: true,
        fallback: false,
        meters: Math.round(bd),
        label: (best.name ? best.name + " · " : "") + storyName(best.kind)
      };
    }
    var here = origin && isFinite(origin.lat) ? origin : { lat: 53.46739, lng: -113.44159 };
    var fb = {
      name: "the Broken Village lantern",
      kind: "landmark",
      lat: here.lat + (FALLBACK_M / 111320),
      lng: here.lng,
      real: false,
      fallback: true,
      meters: FALLBACK_M,
      label: "the Broken Village lantern (story landmark · near you)"
    };
    return fb;
  }
  function storyName(kind) {
    return ({ park: "the Whispering Grove", wood: "the Thornwood", chapel: "the Ashen Chapel", hall: "the Old Hall", stall: "the Lantern Market", library: "the Lantern Library", cafe: "the Kettle House", grave: "the Quiet Acre", garden: "the Whispering Grove", playground: "the Whispering Grove" })[kind] || "the Crossroads Stone";
  }

  function npcById(pack, id) {
    var list = (pack && pack.npcs) || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  function questById(pack, id) {
    var list = (pack && pack.quests) || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  function dialogueFor(npc, lane) {
    if (!npc || !npc.dialogue) return { greeting: "" };
    var laneKey = lane === "evil" ? "evil" : "good";
    return npc.dialogue[laneKey] || npc.dialogue.good || npc.dialogue.evil || npc.dialogue.both || {};
  }
  function visibleQuest(q, lane, karma) {
    if (!q) return false;
    var k = clampKarma(karma);
    // J20 (Ko, Dec 13): main-lane story quests show at any karma; the +/-20 gate is only for optional (side) content.
    if (q.kind === "main") return true;
    if (q.lane === "good" && k < LANE_GOOD) return false;
    if (q.lane === "evil" && k > LANE_EVIL) return false;
    if (q.lane === "both" || q.lane === "shared") return true;
    if (lane === "both") return false;
    return q.lane === lane;
  }
  function visibleNpc(npc, karma) {
    if (!npc) return false;
    // J20 (Ko, Dec 13): main-lane story NPCs are visible at any karma. Optional side content stays gated in visibleQuest.
    return true;
  }

  function validateStoryPack(pack) {
    var errors = [];
    if (!pack || typeof pack !== "object") return { ok: false, errors: ["pack missing"] };
    var npcs = pack.npcs || [];
    var nids = {};
    npcs.forEach(function (n, i) {
      if (!n || !n.id) errors.push("npc[" + i + "] missing id");
      else nids[n.id] = n;
      if (!n.name) errors.push((n && n.id) + " missing name");
      if (!n.role) errors.push((n && n.id) + " missing role");
      if (!n.lane) errors.push((n && n.id) + " missing lane");
      var d = n && n.dialogue;
      if (!d || typeof d !== "object") errors.push((n && n.id) + " missing dialogue");
      else {
        ["good", "evil"].forEach(function (lane) {
          var block = d[lane] || d.both;
          if (!block || typeof block !== "object") errors.push((n && n.id) + " missing dialogue." + lane);
          else if (!block.greeting && !(block.lines && block.lines.length)) errors.push((n && n.id) + " missing " + lane + " lines");
        });
      }
    });
    var mains = { good: 0, evil: 0 };
    (pack.quests || []).forEach(function (q, i) {
      var tag = (q && q.id) || ("quest[" + i + "]");
      if (!q) { errors.push("empty quest " + i); return; }
      if (!isInt(q.karma)) errors.push(tag + " missing integer karma");
      if (q.npc && !nids[q.npc]) errors.push(tag + " unknown npc " + q.npc);
      var isChoice = q.choiceQuest === true || q.kind === "choice" || (Array.isArray(q.choices) && q.choices.length);
      if (q.choiceQuest === true && (!q.choices || !q.choices.length)) errors.push(tag + " is a choice quest with no choices");
      (q.choices || []).forEach(function (c, j) {
        if (!c || !isInt(c.karma)) errors.push(tag + " choice[" + j + "] missing integer karma");
      });
      if (isChoice && (!q.choices || !q.choices.length)) errors.push(tag + " choice quest empty");
      if (q.kind === "main" && q.lane === "good") mains.good += Number(q.km) || 0;
      if (q.kind === "main" && q.lane === "evil") mains.evil += Number(q.km) || 0;
      if (q.kind === "main" && (q.lane === "both" || q.lane === "shared")) {
        mains.good += Number(q.km) || 0;
        mains.evil += Number(q.km) || 0;
      }
    });
    pack._mainKm = mains;
    return { ok: errors.length === 0, errors: errors, mainKm: mains };
  }

  function snapshotWorth(user) {
    return {
      xp: user && user.xp,
      coins: user && user.coins,
      level: user && user.level,
      skills: JSON.stringify((user && user.skills) || []),
      gear: JSON.stringify((user && user.equipped) || {}),
      owned: JSON.stringify((user && user.owned) || [])
    };
  }
  function sameWorth(a, b) {
    return a.xp === b.xp && a.coins === b.coins && a.level === b.level && a.skills === b.skills && a.gear === b.gear && a.owned === b.owned;
  }

  function questRow(user, q) {
    var a = ensureAct(user);
    return (a.act1.quests || {})[q.id] || { status: "idle", progress: 0 };
  }
  function setRow(user, qid, row) {
    ensureAct(user);
    user.act1.quests[qid] = row;
    return row;
  }
  function startQuest(user, pack, questId, poi) {
    var q = questById(pack, questId);
    if (!q) return { ok: false, error: "unknown quest" };
    ensureAct(user);
    var row = { status: "active", progress: 0, poi: poi || user.act1.firstPoi || null, startedAt: Date.now() };
    setRow(user, questId, row);
    user.act1.started = true;
    syncBoardQuest(user, q, row, pack);
    return { ok: true, quest: q, row: row };
  }
  function syncBoardQuest(user, q, row, pack) {
    user.quests = user.quests || [];
    var existing = user.quests.find(function (x) { return x.act1Id === q.id || x.id === "act1-" + q.id; });
    var poi = (row && row.poi) || (user.act1 && user.act1.firstPoi);
    var where = poi && poi.label ? " Meet them at " + poi.label + "." : "";
    var text = (q.text || "") + where;
    var rec = {
      id: existing ? existing.id : "act1-" + q.id,
      pillar: q.pillar || "Skills",
      type: q.kind === "main" ? "Main" : "Personal",
      title: q.title,
      text: text,
      effort: q.effort || "Short",
      xp: q.xp || 40,
      coins: q.coins || 10,
      status: row.status === "done" ? "done" : row.status === "aside" ? "aside" : "active",
      from: (npcById(pack, q.npc) || {}).name || "Act 1",
      act1Id: q.id,
      storyKind: q.kind,
      km: q.km || 0,
      localOnly: q.localOnly || false
    };
    if (existing) Object.assign(existing, rec);
    else user.quests.unshift(rec);
    return rec;
  }
  function declineQuest(user, pack, questId) {
    var before = snapshotWorth(user);
    var q = questById(pack, questId);
    ensureAct(user);
    var row = questRow(user, q || { id: questId });
    row.status = "aside";
    setRow(user, questId, row);
    if (q) syncBoardQuest(user, q, row, pack);
    var after = snapshotWorth(user);
    return { ok: true, unchanged: sameWorth(before, after), worth: after };
  }
  function failQuest(user, pack, questId) { return declineQuest(user, pack, questId); }
  function abandonQuest(user, pack, questId) { return declineQuest(user, pack, questId); }

  function applyKarma(user, delta, emit) {
    ensureAct(user);
    var prev = clampKarma(user.act1.karma);
    var next = clampKarma(prev + (isInt(delta) ? delta : 0));
    user.act1.karma = next;
    user.karma = next;
    var a = stageOf(prev), b = stageOf(next);
    var crossed = a.id !== b.id;
    var info = { prev: prev, next: next, delta: next - prev, stage: b, prevStage: a, crossed: crossed };
    if (crossed && emit !== false) fireStage(b, info);
    return info;
  }
  function fireStage(stage, info) {
    if (typeof CustomEvent === "undefined") return;
    try {
      var ev = new CustomEvent("lifecraft:karma-stage", { detail: { stage: stage.id, label: stage.label, karma: info.next, prev: info.prevStage.id } });
      if (typeof window !== "undefined" && window.dispatchEvent) window.dispatchEvent(ev);
      else if (typeof g.dispatchEvent === "function") g.dispatchEvent(ev);
    } catch (x) {}
  }

  function applyChoice(user, pack, questId, choiceId, emit) {
    var q = questById(pack, questId);
    if (!q) return { ok: false, error: "unknown quest" };
    var choice = null;
    (q.choices || []).forEach(function (c) { if (c.id === choiceId) choice = c; });
    if (!choice) return { ok: false, error: "unknown choice" };
    if (!isInt(choice.karma)) return { ok: false, error: "choice missing karma" };
    var info = applyKarma(user, choice.karma, emit);
    ensureAct(user);
    var row = questRow(user, q);
    if (choice.next === "accept" || choice.action === "accept") {
      if (row.status !== "active" && row.status !== "done") startQuest(user, pack, questId, user.act1.firstPoi);
    } else if (choice.next === "decline" || choice.action === "decline") {
      declineQuest(user, pack, questId);
    } else if (choice.next === "complete" || choice.action === "complete") {
      completeQuest(user, pack, questId, { skipKarma: true });
    }
    return { ok: true, choice: choice, karma: info };
  }

  function completeQuest(user, pack, questId, opts) {
    opts = opts || {};
    var q = questById(pack, questId);
    if (!q) return { ok: false, error: "unknown quest" };
    ensureAct(user);
    var row = questRow(user, q);
    row.status = "done";
    row.progress = 1;
    setRow(user, questId, row);
    if (!opts.skipKarma && isInt(q.karma)) applyKarma(user, q.karma, opts.emit);
    if (q.kind === "main") user.act1.kmTravelled = (Number(user.act1.kmTravelled) || 0) + (Number(q.km) || 0);
    syncBoardQuest(user, q, row, pack);
    maybeChain(user, pack, q);
    return { ok: true, row: row, km: user.act1.kmTravelled };
  }
  function maybeChain(user, pack, done) {
    if (!done.next) return;
    var n = questById(pack, done.next);
    if (!n) return;
    if (!visibleQuest(n, laneFromKarma(user.act1.karma), user.act1.karma) && n.lane !== "both" && n.lane !== done.lane) return;
    startQuest(user, pack, n.id, user.act1.firstPoi);
  }

  function bumpObjective(user, pack, type, n, kind) {
    ensureAct(user);
    n = n == null ? 1 : n;
    if (type === "chests") user.act1.counters.chests += n;
    if (type === "defeat") {
      user.act1.counters.defeats += n;
      var k = kind || "any";
      user.act1.counters.byKind[k] = (user.act1.counters.byKind[k] || 0) + n;
    }
    (pack.quests || []).forEach(function (q) {
      var row = questRow(user, q);
      if (row.status !== "active") return;
      var o = q.objective || {};
      if (o.type === "chests" && type === "chests" && user.act1.counters.chests >= (o.n || 1)) completeQuest(user, pack, q.id);
      if (o.type === "defeat" && type === "defeat") {
        var have = o.kind && o.kind !== "any" ? (user.act1.counters.byKind[o.kind] || 0) : user.act1.counters.defeats;
        if (have >= (o.n || 1)) completeQuest(user, pack, q.id);
      }
    });
  }
  function reachPlace(user, pack, questId, at) {
    var q = questById(pack, questId);
    if (!q) return { ok: false };
    var o = q.objective || {};
    var row = questRow(user, q);
    if (row.status !== "active") return { ok: false, error: "not active" };
    var target = row.poi || user.act1.firstPoi;
    if (o.type === "reach" && target && at && meters(at, target) <= (o.radiusM || 80)) {
      return completeQuest(user, pack, questId);
    }
    if (o.type === "talk") return { ok: false };
    return { ok: false };
  }
  function talkProgress(user, pack, npcId) {
    var done = [];
    (pack.quests || []).forEach(function (q) {
      var row = questRow(user, q);
      if (row.status !== "active") return;
      var o = q.objective || {};
      if (o.type === "talk" && (o.npc || q.npc) === npcId) {
        completeQuest(user, pack, q.id);
        done.push(q.id);
      }
    });
    return done;
  }
  function recordManual(user, pack, boardQuestId) {
    var board = (user.quests || []).find(function (x) { return x.id === boardQuestId; });
    var id = (board && board.act1Id) || (String(boardQuestId || "").indexOf("act1-") === 0 ? boardQuestId.slice(5) : boardQuestId);
    var q = questById(pack, id);
    if (!q) return { ok: false };
    var o = q.objective || {};
    if (o.type === "manual" || o.type === "reach" || o.type === "talk" || o.type === "defeat" || o.type === "chests" || !o.type) {
      return completeQuest(user, pack, q.id);
    }
    return { ok: false, error: "not a recordable objective" };
  }

  // Story purpose (feature 104, Jan 1 2027): opening chapter, a beat after each main quest, and the Act 1 ending.
  // Derived from saved quest rows, so old saves get it too and nothing new needs sanitizing.
  var PURPOSE = {
    good: {
      open: "Pennywhistle rings the bell over the Broken Village. The Dimmer, Malvane, is snuffing the lanterns one by one, and the east road is going dark. Your purpose: follow the lantern road, keep the village lit, and choose who you become. Every choice moves your Good/Evil meter. Declining never takes XP, gold, levels or gear.",
      beats: {
        "g-m1": "The first lantern is lit at a real place. The village notices you.",
        "g-m2": "Alden chalks your road on his map. The road remembers kind boots.",
        "g-m3": "Maren keeps the kindness you named beside the hearth.",
        "g-m4": "Dorran hangs your rough-made thing by the forge. Finished beats perfect.",
        "g-m5": "Tam admits, loudly, that you both won the dare.",
        "g-m6": "The lantern on the east road stays lit. Malvane slips back into the dark, and Act 1 is done."
      },
      end: "Act 1 complete: the Broken Village keeps its light because of you. At level 25 the road leads on to Act 2. Side quests and your Good/Evil path stay open."
    },
    evil: {
      open: "Pennywhistle rings the bell, softer than usual. The Ember Court is watching the Broken Village, and the Ashen Throne wants a name worth hearing. Your purpose: walk the darker story road, make your mark, and choose who you become. Story villainy only: in real life, be decent. Every choice moves your Good/Evil meter. Declining never takes XP, gold, levels or gear.",
      beats: {
        "e-m1": "The first spark catches at a real place. Someone at the Court saw it.",
        "e-m2": "Vexa stamps your street into the Court ledger, in very small writing.",
        "e-m3": "Corvin grades your six pages. Mostly cookbooks. Mostly.",
        "e-m4": "Rook pays the wager and pretends he meant to lose.",
        "e-m5": "Skarn's candle bargain is done, wrapped in a plain sack.",
        "e-m6": "You stood before the Ashen Throne and did not kneel. Ixara remembers your name, and Act 1 is done."
      },
      end: "Act 1 complete: the Ashen Throne knows your name. At level 25 the road leads on to Act 2. Side quests and your Good/Evil path stay open."
    }
  };
  function purposeLane(user, pack) {
    var rows = (user.act1 && user.act1.quests) || {};
    var evilStarted = (pack.quests || []).some(function (q) { return q.lane === "evil" && q.kind === "main" && rows[q.id]; });
    var goodStarted = (pack.quests || []).some(function (q) { return q.lane === "good" && q.kind === "main" && rows[q.id]; });
    if (evilStarted && !goodStarted) return "evil";
    if (goodStarted) return "good";
    return laneFromKarma(user.act1 ? user.act1.karma : 0) === "evil" ? "evil" : "good";
  }
  function purposeModel(user, pack) {
    ensureAct(user);
    var lane = purposeLane(user, pack);
    var P = (pack.purpose && pack.purpose[lane]) || PURPOSE[lane];
    var mains = (pack.quests || []).filter(function (q) { return q.kind === "main" && q.lane === lane; });
    var beats = [], goal = null, doneCount = 0;
    mains.forEach(function (q, i) {
      var row = questRow(user, q);
      if (row.status === "done") { doneCount++; if (P.beats[q.id]) beats.push({ id: q.id, text: P.beats[q.id] }); }
      else if (!goal) {
        var npc = npcById(pack, q.npc) || {};
        goal = { id: q.id, title: q.title, text: q.text || "", npc: npc.name || "", step: i + 1, total: mains.length, status: row.status };
      }
    });
    var complete = mains.length > 0 && doneCount === mains.length;
    return { lane: lane, title: pack.title || "Act 1", opening: P.open, beats: beats, goal: goal, complete: complete,
      ending: complete ? P.end : "", done: doneCount, total: mains.length };
  }

  function logModel(user, pack) {
    ensureAct(user);
    var lane = laneFromKarma(user.act1.karma);
    var groups = { story: [], side: [], done: [] };
    (pack.quests || []).forEach(function (q) {
      if (!visibleQuest(q, lane, user.act1.karma) && questRow(user, q).status === "idle") return;
      var row = questRow(user, q);
      var item = { id: q.id, title: q.title, kind: q.kind, km: q.km || 0, status: row.status, done: row.status === "done", npc: q.npc };
      if (row.status === "done") groups.done.push(item);
      else if (q.kind === "main") groups.story.push(item);
      else groups.side.push(item);
    });
    return { groups: groups, km: user.act1.kmTravelled || 0, karma: user.act1.karma, stage: stageOf(user.act1.karma), lane: lane };
  }

  function startAct(user, pack, ctx) {
    ctx = ctx || {};
    ensureAct(user, ctx.origin);
    if (!user.act1.started) {
      var lean = introLean(ctx.origin);
      if ((user.karma === 0 || user.karma == null) && lean) applyKarma(user, lean, false);
    }
    var poi = pickNearestPoi(ctx.here || ctx.originPos, ctx.pois || [], { gpsOff: ctx.gpsOff });
    user.act1.firstPoi = poi;
    user.act1.started = true;
    var lane = laneFromKarma(user.act1.karma);
    var first = (pack.firstByLane && (pack.firstByLane[lane] || pack.firstByLane.both)) || pack.firstQuest;
    if (!first) {
      var mains = (pack.quests || []).filter(function (q) { return q.kind === "main" && (q.lane === lane || q.lane === "both"); });
      first = mains[0] && mains[0].id;
    }
    if (first) startQuest(user, pack, first, poi);
    return { ok: true, poi: poi, first: first, lane: lane };
  }

  function meterHtml(user) {
    ensureAct(user);
    var k = user.act1.karma;
    var st = stageOf(k);
    var pct = ((k - KARMA_MIN) / (KARMA_MAX - KARMA_MIN)) * 100;
    return '<span class="karma-meter" title="Good/Evil · flavour only, never takes XP or gear" data-stage="' + st.id + '">' +
      '<small class="karma-label">' + st.label + '</small>' +
      '<span class="karma-track" aria-hidden="true"><i class="karma-fill"></i><b class="karma-mark" style="left:' + pct + '%"></b></span>' +
      '<i class="karma-pulse" hidden></i></span>';
  }
  function reducedMotion() {
    try { return !!(typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches); } catch (x) { return false; }
  }
  function applyLook(user) {
    if (typeof document === "undefined") return appearanceForStage(stageOf((user && user.act1 && user.act1.karma) || 0));
    ensureAct(user);
    var st = stageOf(user.act1.karma);
    var look = appearanceForStage(st);
    var root = document.documentElement;
    root.setAttribute("data-karma-stage", st.id);
    root.setAttribute("data-karma-aura", look.aura);
    root.setAttribute("data-karma-eyes", look.eyes);
    root.setAttribute("data-karma-outline", look.outline);
    if (reducedMotion()) root.setAttribute("data-karma-motion", "reduce");
    else root.removeAttribute("data-karma-motion");
    var mark = document.querySelector(".karma-mark");
    if (mark) {
      var pct = ((user.act1.karma - KARMA_MIN) / (KARMA_MAX - KARMA_MIN)) * 100;
      mark.style.left = pct + "%";
    }
    var lab = document.querySelectorAll(".karma-label");
    for (var i = 0; i < lab.length; i++) lab[i].textContent = st.label;
    return look;
  }
  function pulseDelta(delta) {
    if (typeof document === "undefined" || !delta) return;
    var el = document.querySelector(".karma-pulse");
    if (!el) return;
    el.hidden = false;
    el.textContent = (delta > 0 ? "+" : "") + delta;
    el.classList.remove("on");
    void el.offsetWidth;
    el.classList.add("on");
    setTimeout(function () { el.hidden = true; el.classList.remove("on"); }, 900);
  }

  function placeNpcs(pack, here, karma) {
    here = here || { lat: 53.46739, lng: -113.44159 };
    var out = [];
    (pack.npcs || []).forEach(function (n, i) {
      if (!visibleNpc(n, karma)) return;
      if (n.map === false) return;
      var ang = (i / Math.max(1, pack.npcs.length)) * Math.PI * 2 + 0.4;
      var dist = 55 + (i % 4) * 28;
      var lat = n.lat != null ? n.lat : here.lat + (Math.cos(ang) * dist) / 111320;
      var lng = n.lng != null ? n.lng : here.lng + (Math.sin(ang) * dist) / (111320 * Math.cos(here.lat * Math.PI / 180));
      out.push({
        id: n.id, name: n.name, role: n.role, lane: n.lane, lat: lat, lng: lng,
        villager: n.art, figure: n.art, img: n.art || "assets/figure.jpg",
        token: n.token || (n.name.split(" ")[0] + " token"),
        tokenText: n.tokenText || "A keepsake. Local-only flavour.",
        act1: true
      });
    });
    return out;
  }

  var api = {
    KARMA_MIN: KARMA_MIN, KARMA_MAX: KARMA_MAX, STAGES: STAGES, LANE_GOOD: LANE_GOOD, LANE_EVIL: LANE_EVIL,
    clampKarma: clampKarma, stageOf: stageOf, appearanceForStage: appearanceForStage, laneFromKarma: laneFromKarma,
    introLean: introLean, blankAct: blankAct, sanitizeAct: sanitizeAct, ensureAct: ensureAct,
    meters: meters, collectPois: collectPois, pickNearestPoi: pickNearestPoi, storyName: storyName,
    npcById: npcById, questById: questById, dialogueFor: dialogueFor, visibleQuest: visibleQuest, visibleNpc: visibleNpc,
    validateStoryPack: validateStoryPack, snapshotWorth: snapshotWorth, sameWorth: sameWorth,
    startAct: startAct, startQuest: startQuest, declineQuest: declineQuest, failQuest: failQuest, abandonQuest: abandonQuest,
    applyChoice: applyChoice, applyKarma: applyKarma, completeQuest: completeQuest,
    bumpObjective: bumpObjective, reachPlace: reachPlace, talkProgress: talkProgress, recordManual: recordManual,
    logModel: logModel, purposeModel: purposeModel, meterHtml: meterHtml, applyLook: applyLook, pulseDelta: pulseDelta, placeNpcs: placeNpcs,
    questRow: questRow
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  g.LifeCraftStoryEngine = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
