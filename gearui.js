/* LifeCraft inventory + equipment (Ko, 2026-10-22: "like in the rpg diablo ... pick and see what is in ur backpack/lootbag
   and see its attributes and another place that shows everything ur wearing currently and how the buffs/item abilities
   actually make u stronger vs the previous piece/s").
   - Backpack grid (rarity frame, item level, red when above your level) + paper doll (every worn slot + 3 rune sockets).
   - Tooltip on hover / tap / long-press with every attribute, side-by-side with the worn piece, green/red deltas.
   - "If you wear this": the real change to Attack, Damage taken, Crit, Dodge, Max HP and Power, computed by running the
     same code the fights use (LCBattle.gearBonus / LifeCraftEngine.totals) on a copy of the save with the item worn.
   - Equip: double-click / double-tap, drag onto a slot (mouse or long-press drag on touch), or the Equip button.
   - Character panel: totals and where every point comes from.
   Replaces app.js viewArmory (the old all-class catalog stays, folded, under "Every look"). Art is only requested when
   the Armory opens (img loading=lazy, CSS frames). Lily, features-qg. */
(function () {
  "use strict";
  const E = () => (typeof LifeCraftEngine !== "undefined" ? LifeCraftEngine : window.LifeCraftEngine), B = () => (typeof LCBattle !== "undefined" ? LCBattle : window.LCBattle);
  const STAT_KEYS = ["Might", "Sight", "Craft", "Bond", "Ward"];
  const ROLL = { atk: ["Attack", "%"], ward: ["Ward", ""], crit: ["Crit", "%"], hp: ["Max HP", ""], dodge: ["Dodge", "%"] };
  const DOLL = [
    { slot: "head", label: "Helm" }, { slot: "necklace", label: "Amulet" }, { slot: "chest", label: "Chest" },
    { slot: "hands", label: "Gloves" }, { slot: "weapon", label: "Weapon" }, { slot: "relic", label: "Relic" },
    { slot: "ring", label: "Ring" }, { slot: "feet", label: "Boots" },
    { slot: "rune:0", label: "Rune" }, { slot: "rune:1", label: "Rune" }, { slot: "rune:2", label: "Rune" }
  ];
  const SLOT_LABEL = Object.fromEntries(DOLL.map((d) => [d.slot, d.label]));
  const KIND_OF = (slot) => (slot === "ring" || slot === "necklace" ? "jewel" : slot === "weapon" ? "weapon" : String(slot).startsWith("rune") ? "rune" : "armor");
  const ui = { filter: "all", sort: "new", sel: null, tip: null, catOpen: false, lastTap: { key: "", t: 0 } };
  // Lily: the catalog keeps its open/closed state across re-renders (wearing a look from it used to collapse it under the finger)
  document.addEventListener("toggle", (e) => { const d = e.target; if (d && d.classList && d.classList.contains("gi-catalog")) ui.catOpen = d.open; }, true);
  const clone = (o) => JSON.parse(JSON.stringify(o));
  const h = (s) => (typeof esc === "function" ? esc(s) : String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])));
  const rc = (r) => (typeof rarityCls === "function" ? rarityCls(r) : "lc-rarity lc-rarity-" + String(r || "common").toLowerCase());
  const catalog = (id) => (E() ? E().GEAR.find((g) => g.id === id) : null);

  // ---------- Items: one list for everything the player owns ----------
  function items(u) {
    u = u || state; const out = [], eq = u.equipped || {}, ge = u.gearEquip || {}, runes = u.runes || [];
    const copies = Object.values(u.gearItems || {}), seenBase = new Set();
    for (const c of copies) {
      const g = catalog(c.baseItemID); if (!g) continue; seenBase.add(c.baseItemID);
      out.push({ key: "g:" + c.uniqueItemID, src: "copy", uid: c.uniqueItemID, id: g.id, name: c.name || g.name, slot: g.kind === "rune" ? "rune" : g.slot, kind: g.kind === "rune" ? "rune" : g.slot === "weapon" ? "weapon" : "armor",
        cls: g.class, img: c.img || g.img, rarity: c.rarity || g.rarity || "Common", ilvl: c.ilvl || g.level, req: g.level || 1, stats: g.stats || {}, rolls: c.rolls || [], skills: g.skills || [], at: c.at || 0, text: g.mark });
    }
    for (const id of u.owned || []) { // catalog pieces without a rolled copy (old saves / starting rune)
      if (seenBase.has(id)) continue; const g = catalog(id); if (!g) continue;
      out.push({ key: "c:" + id, src: "catalog", id, name: g.name, slot: g.kind === "rune" ? "rune" : g.slot, kind: g.kind === "rune" ? "rune" : g.slot === "weapon" ? "weapon" : "armor", cls: g.class, img: g.img, rarity: g.rarity || "Common", ilvl: g.level, req: g.level || 1, stats: g.stats || {}, rolls: [], skills: g.skills || [], at: 0, text: g.mark });
    }
    for (const t of u.trinkets || []) {
      const id = t.id || t.baseItemID;
      out.push({ key: "j:" + id, src: "jewel", id, name: t.name, slot: t.slot, kind: "jewel", cls: t.class, img: t.img, rarity: t.rarity || "Common", ilvl: t.ilvl || t.level || 1, req: 0, stats: t.stats || {}, rolls: t.rolls || [], skills: [], at: Number(String(id).split("-")[1]) || 0, text: t.text });
    }
    // worn flags
    const wornCopy = {};
    for (const it of out) {
      if (it.kind === "rune") continue;
      if (it.kind === "jewel") { it.worn = eq[it.slot] === it.id; continue; }
      if (eq[it.slot] !== it.id) continue;
      if (it.src === "copy") { if (ge[it.slot] === it.uid) it.worn = true; else (wornCopy[it.slot] = wornCopy[it.slot] || []).push(it); }
      else it.worn = true;
    }
    for (const [slot, list] of Object.entries(wornCopy)) if (!out.some((x) => x.worn && x.slot === slot)) list.sort((a, b) => b.at - a.at)[0].worn = true;
    const runeSeen = new Set();
    for (const it of out) if (it.kind === "rune" && runes.includes(it.id) && !runeSeen.has(it.id)) {
      const pick = ge["rune:" + it.id]; if (it.src === "copy" && pick && pick !== it.uid) continue;
      it.worn = true; runeSeen.add(it.id); it.socket = runes.indexOf(it.id);
    }
    for (const it of out) { it.tooHigh = (u.level || 0) < it.req; it.lines = lineList(it); }
    return out;
  }
  function lineList(it) {
    const L = [];
    for (const [k, v] of Object.entries(it.stats || {})) if (v) L.push({ k, v, text: "+" + v + " " + k });
    for (const r of it.rolls || []) { const R = ROLL[r.k]; if (R) L.push({ k: "roll:" + r.k, v: r.v, text: "+" + r.v + R[1] + " " + R[0] }); }
    return L;
  }
  function find(key, u) { return items(u).find((i) => i.key === key) || null; }
  function wornIn(slot, u) {
    const all = items(u);
    if (String(slot).startsWith("rune:")) { const i = Number(slot.slice(5)); const id = ((u || state).runes || [])[i]; return id ? all.find((x) => x.kind === "rune" && x.worn && x.id === id) || null : null; }
    return all.find((x) => x.worn && x.kind !== "rune" && x.slot === slot) || null;
  }
  // Which doll slot an item goes to (runes: first free socket, else the given / first socket).
  function targetSlot(it, prefer, u) {
    u = u || state;
    if (it.kind === "rune") { if (prefer && String(prefer).startsWith("rune:")) return prefer; const n = (u.runes || []).length; return "rune:" + (n < 3 ? n : 0); }
    return it.slot;
  }
  function fits(it, slot) { return it.kind === "rune" ? String(slot).startsWith("rune:") : it.slot === slot; }

  // ---------- Wear / take off on a save object (pure; the UI applies it to state) ----------
  // Shallow-copy only equipped / gearEquip / runes (sorting used to deep-clone the whole save per compare).
  function wearOn(u, it, slot) {
    const next = Object.assign({}, u, {
      equipped: Object.assign({}, u.equipped || {}),
      gearEquip: Object.assign({}, u.gearEquip || {}),
      runes: (u.runes || []).slice()
    });
    slot = slot || targetSlot(it, null, next);
    if (it.kind === "jewel") { next.equipped[it.slot] = it.id; return next; }
    if (it.kind === "rune") {
      const i = Number(String(slot).slice(5)) || 0, have = next.runes.indexOf(it.id);
      if (have >= 0) next.runes.splice(have, 1);
      if (i < next.runes.length) { const old = next.runes[i]; delete next.gearEquip["rune:" + old]; next.runes[i] = it.id; } else next.runes.push(it.id);
      next.runes = next.runes.slice(0, 3);
      if (it.uid) next.gearEquip["rune:" + it.id] = it.uid;
      return next;
    }
    next.equipped[it.slot] = it.id;
    if (it.uid) next.gearEquip[it.slot] = it.uid; else delete next.gearEquip[it.slot];
    return next;
  }
  function offOn(u, slot) {
    const next = clone(u); next.equipped = next.equipped || {}; next.gearEquip = next.gearEquip || {};
    if (String(slot).startsWith("rune:")) { const i = Number(slot.slice(5)); const id = (next.runes || [])[i]; if (id) { next.runes.splice(i, 1); delete next.gearEquip["rune:" + id]; } return next; }
    delete next.equipped[slot]; delete next.gearEquip[slot]; return next;
  }

  // ---------- Effective power: the numbers the fights use ----------
  function effective(u) {
    u = u || state;
    const t = E() ? E().totals(u) : { stats: {} }, b = B();
    const L = Math.max(1, u.level || 1), sk = (u.skills || []).length;
    const gb = b && b.gearBonus ? b.gearBonus(u) : { atk: 0, def: 0, crit: 0, dodge: 0, hp: 0 };
    const baseHp = b && b.battleStats ? b.battleStats(L, sk, 1).youMax : 80, baseCrit = (b && b.HORDE_CONFIG && b.HORDE_CONFIG.critChance) || 0.12;
    const rolls = b && b.equippedRolls ? b.equippedRolls(u) : { atk: 0, ward: 0, crit: 0, hp: 0, dodge: 0 };
    const atk = gb.atk || 0, def = gb.def || 0, crit = baseCrit + (gb.crit || 0), dodge = gb.dodge || 0, hp = baseHp + (gb.hp || 0);
    const off = (1 + atk) * (1 + 0.5 * crit) / (1 + 0.5 * baseCrit), tough = (hp / baseHp) / Math.max(0.05, (1 - def) * (1 - dodge));
    return { stats: t.stats || {}, build: t.build, attune: t.attune, rolls, atk, def, crit, dodge, hp, baseHp, baseCrit, power: Math.round(100 * Math.sqrt(off * tough)) };
  }
  const EFF_ROWS = [
    { k: "power", label: "Power", fmt: (v) => String(v), d: (v) => (v > 0 ? "+" : "") + v },
    { k: "atk", label: "Attack bonus", fmt: (v) => "+" + Math.round(v * 100) + "%", d: (v) => (v > 0 ? "+" : "") + Math.round(v * 100) + "%" },
    { k: "def", label: "Damage blocked", fmt: (v) => Math.round(v * 100) + "%", d: (v) => (v > 0 ? "+" : "") + Math.round(v * 100) + "%" },
    { k: "crit", label: "Crit chance", fmt: (v) => Math.round(v * 100) + "%", d: (v) => (v > 0 ? "+" : "") + Math.round(v * 100) + "%" },
    { k: "dodge", label: "Dodge", fmt: (v) => Math.round(v * 100) + "%", d: (v) => (v > 0 ? "+" : "") + Math.round(v * 100) + "%" },
    { k: "hp", label: "Max HP", fmt: (v) => String(Math.round(v)), d: (v) => (v > 0 ? "+" : "") + Math.round(v) }
  ];
  function compare(it, slot) {
    slot = slot || targetSlot(it);
    const now = effective(state), cur = wornIn(slot), then = effective(wearOn(state, it, slot));
    const diff = {}; for (const r of EFF_ROWS) diff[r.k] = then[r.k] - now[r.k];
    const st = {}; for (const k of STAT_KEYS) st[k] = (then.stats[k] || 0) - (now.stats[k] || 0);
    return { now, then, cur, diff, stats: st, slot };
  }
  function powerDelta(key) {
    if (ui.deltas && ui.deltas.has(key)) return ui.deltas.get(key);
    try { const it = find(key); if (!it || it.worn || it.tooHigh) return 0; return compare(it).diff.power; } catch (e) { return 0; }
  }
  // One Map of power deltas per backpack render. compare() also calls wornIn(), which
  // rebuilds the whole item list, so a 200-item sort used to do that once per item and freeze.
  // Power only needs one shared "worn now" score, then effective(wearOn) per item.
  function cacheDeltas(bag) {
    const m = new Map();
    let nowP = null;
    const base = () => (nowP == null ? (nowP = effective(state).power) : nowP);
    for (const it of bag) {
      if (it.worn) { m.set(it.key, 0); continue; }
      try { m.set(it.key, effective(wearOn(state, it)).power - base()); } catch (e) { m.set(it.key, 0); }
    }
    ui.deltas = m;
    return m;
  }

  // ---------- Actions ----------
  function equipKey(key, slot) {
    const it = find(key); if (!it) return false;
    if (it.tooHigh) { say("Needs level " + it.req + ". It stays in your backpack until then."); return false; }
    slot = slot || targetSlot(it);
    if (!fits(it, slot)) { say(it.name + " goes in the " + (SLOT_LABEL[targetSlot(it)] || it.slot) + " slot."); return false; }
    if (it.worn && !(it.kind === "rune" && it.socket !== Number(String(slot).slice(5)))) { say(it.name + " is already worn."); return false; }
    const before = effective(state).power;
    state = { ...state, ...wearOn(state, it, slot) };
    const after = effective(state).power, d = after - before;
    try { window.LifeCraftSound && LifeCraftSound.play("loot"); } catch (e) {} // gated by the sound option inside sound.js
    save(); ui.sel = key; hideTip(); render();
    say(it.name + " equipped. Power " + before + " → " + after + (d ? " (" + (d > 0 ? "+" : "") + d + ")" : ""));
    flash(slot);
    return true;
  }
  function takeOff(slot) {
    const cur = wornIn(slot); if (!cur) return false;
    const before = effective(state).power;
    state = { ...state, ...offOn(state, slot) };
    save(); hideTip(); render();
    say(cur.name + " is back in your backpack. Power " + before + " → " + effective(state).power + ".");
    return true;
  }
  function say(t) { try { toast(t); } catch (e) {} }
  function flash(slot) { requestAnimationFrame(() => { const n = document.querySelector(`.gi-slot[data-slot="${slot}"]`); if (n) { n.classList.remove("gi-flash"); void n.offsetWidth; n.classList.add("gi-flash"); } }); }

  // ---------- Rendering ----------
  function cellHtml(it, opts) {
    opts = opts || {};
    const tier = String(it.rarity || "Common").toLowerCase();
    const up = !it.worn && !it.tooHigh ? (ui.deltas && ui.deltas.has(it.key) ? ui.deltas.get(it.key) : powerDelta(it.key)) : 0;
    return `<button type="button" class="gi-cell ${rc(it.rarity)} ${it.worn ? "worn" : ""} ${it.tooHigh ? "too-high" : ""} ${ui.sel === it.key ? "sel" : ""}" data-gi="${h(it.key)}" data-tier="${tier}" draggable="true" aria-label="${h(it.name)}, ${h(it.rarity)}, item level ${it.ilvl}">
      <img src="${h(it.img)}" alt="" loading="lazy" decoding="async"><i class="gi-frame" aria-hidden="true"></i>
      <b class="gi-ilvl">${it.ilvl}</b>${it.worn ? `<em class="gi-e" title="Worn">E</em>` : up > 0 ? `<em class="gi-up" title="Upgrade: +${up} Power">▲</em>` : up < 0 ? `<em class="gi-down" title="${up} Power">▼</em>` : ""}
    </button>`;
  }
  function slotHtml(d) {
    const it = wornIn(d.slot);
    return `<div class="gi-slot ${it ? rc(it.rarity) + " filled" : "empty"}" data-slot="${d.slot}" data-area="${d.slot.replace(":", "")}" ${it ? `data-gi="${h(it.key)}" draggable="true" tabindex="0"` : ""} role="button" aria-label="${h(d.label)}: ${it ? h(it.name) : "empty"}">
      ${it ? `<img src="${h(it.img)}" alt="" loading="lazy" decoding="async"><i class="gi-frame" aria-hidden="true"></i><b class="gi-ilvl">${it.ilvl}</b>` : `<span class="gi-sil" aria-hidden="true"></span>`}
      <small>${h(d.label)}</small>
    </div>`;
  }
  function itemCard(it, title, cmp) {
    if (!it) return `<div class="gi-card empty"><div class="gi-card-h">${h(title)}</div><p class="note">Nothing worn here. Anything is an upgrade.</p></div>`;
    const lines = it.lines.map((l) => {
      let cls = "";
      if (cmp) { const o = cmp.lines.find((x) => x.k === l.k); cls = !o || l.v > o.v ? "up" : l.v < o.v ? "down" : ""; }
      return `<li class="${cls}">${l.text}</li>`;
    }).join("");
    const gone = cmp ? cmp.lines.filter((o) => !it.lines.some((l) => l.k === o.k)).map((o) => `<li class="down lost">${o.text.replace("+", "−")} (lost)</li>`).join("") : "";
    const kind = it.kind === "jewel" ? (it.slot === "ring" ? "Ring" : "Amulet") : it.kind === "rune" ? "Rune" : SLOT_LABEL[it.slot] || it.slot;
    return `<div class="gi-card ${rc(it.rarity)}"><div class="gi-card-h">${h(title)}</div>
      <div class="gi-card-top"><img src="${h(it.img)}" alt="" loading="lazy"><div><b class="gi-name">${h(it.name)}</b><span class="gi-sub">${h(it.rarity)} ${h(kind)}${it.cls && it.cls !== "Any" ? " · " + h(it.cls) : ""}</span><span class="gi-sub">Item level ${it.ilvl}${it.req ? ` · <span class="${it.tooHigh ? "req-bad" : ""}">Requires level ${it.req}</span>` : ""}</span></div></div>
      <ul class="gi-lines">${lines || `<li class="dim">No stats</li>`}${gone}</ul>
      ${it.skills && it.skills.length ? `<p class="gi-skill">Grants: ${it.skills.map(h).join(", ")}</p>` : ""}
      ${it.text ? `<p class="gi-flav">${h(it.text)}</p>` : ""}</div>`;
  }
  function deltaRows(c) {
    const rows = EFF_ROWS.map((r) => {
      const v = c.diff[r.k], z = Math.abs(v) < (r.k === "power" || r.k === "hp" ? 0.5 : 0.005);
      return `<li class="${z ? "same" : v > 0 ? "up" : "down"}"><span>${r.label}</span><b>${r.fmt(c.then[r.k])}</b><em>${z ? "=" : r.d(v)}</em></li>`;
    }).join("");
    const st = STAT_KEYS.filter((k) => c.stats[k]).map((k) => `<li class="${c.stats[k] > 0 ? "up" : "down"}"><span>${k}</span><b>${c.then.stats[k] || 0}</b><em>${c.stats[k] > 0 ? "+" : ""}${c.stats[k]}</em></li>`).join("");
    return `<ul class="gi-delta">${rows}${st}</ul>`;
  }
  function tipHtml(it, pinned) {
    const slot = targetSlot(it), c = it.worn ? null : compare(it, slot);
    const cur = c ? c.cur : null;
    const verdict = !c ? "" : it.tooHigh ? `<p class="gi-verdict bad">Needs level ${it.req}. You are level ${state.level}.</p>` : c.diff.power > 0 ? `<p class="gi-verdict good">Upgrade: Power +${c.diff.power}</p>` : c.diff.power < 0 ? `<p class="gi-verdict bad">Weaker: Power ${c.diff.power}</p>` : `<p class="gi-verdict">Same Power${cur ? ", different look" : ""}</p>`;
    const btns = pinned ? `<div class="gi-tip-actions">${it.worn ? `<button class="ghost" data-gi-off="${h(it.kind === "rune" ? "rune:" + it.socket : it.slot)}">Take off</button>` : `<button class="primary" data-gi-equip="${h(it.key)}" ${it.tooHigh ? "disabled" : ""}>Equip</button>`}<button class="ghost" data-gi-close>Close</button></div>` : `<p class="gi-hint">Double-click or drag to a slot to equip.</p>`;
    return `<div class="gi-tip-cards">${itemCard(it, it.worn ? "Worn" : "In backpack", it.worn ? null : cur)}${it.worn ? "" : itemCard(cur, "Worn now", null)}</div>
      ${c ? `<div class="gi-if"><div class="gi-card-h">If you wear this</div>${verdict}${deltaRows(c)}</div>` : ""}${btns}`;
  }
  function statsHtml() {
    const ef = effective(state), all = items().filter((i) => i.worn);
    const src = (pred) => all.map((i) => { const v = pred(i); return v ? `<span>${h(i.name)} <b>+${v}</b></span>` : ""; }).filter(Boolean).join("") || `<span class="dim">Nothing worn</span>`;
    const cls = E() && E().CLASSES[state.className], main = cls ? cls.stat : "";
    const rows = STAT_KEYS.map((k) => `<details class="gi-stat"><summary><span>${k}${k === main ? ` <small>· your class stat</small>` : ""}</span><b>${ef.stats[k] || 0}</b></summary><div class="gi-src">${src((i) => (i.stats || {})[k])}</div></details>`).join("");
    const rr = Object.entries(ROLL).map(([k, [lab, unit]]) => `<details class="gi-stat"><summary><span>${lab} rolls</span><b>+${ef.rolls[k] || 0}${unit}</b></summary><div class="gi-src">${src((i) => ((i.rolls || []).find((r) => r.k === k) || {}).v)}</div></details>`).join("");
    const eff = EFF_ROWS.map((r) => `<li><span>${r.label}</span><b>${r.fmt(ef[r.k])}</b></li>`).join("");
    return `<div class="eyebrow">CHARACTER</div><h2 class="gi-power">Power <b data-gi-power>${ef.power}</b></h2>
      <p class="note">These are the numbers your fights use${main ? `: ${h(state.className)} attack grows with <b>${main}</b>, Ward and Ward rolls block damage, rolls add crit, dodge and HP` : ""}. Max HP also applies on the map (rest and potions).</p>
      <ul class="gi-eff">${eff}</ul>${ef.attune ? `<p class="note">${h(ef.attune)} attuned: +15% XP on ${h(ef.attune)} quests.</p>` : ""}
      <div class="gi-stats">${rows}${rr}</div>`;
  }
  function bagCellsHtml(bag) {
    const F = { all: () => true, armor: (i) => i.kind === "armor", weapon: (i) => i.kind === "weapon", jewel: (i) => i.kind === "jewel", rune: (i) => i.kind === "rune" };
    const S = { new: (a, b) => b.at - a.at, power: (a, b) => (b.tooHigh - a.tooHigh) || (powerOf(b) - powerOf(a)), rarity: (a, b) => rank(b.rarity) - rank(a.rarity) || b.ilvl - a.ilvl, slot: (a, b) => String(a.slot).localeCompare(String(b.slot)) };
    cacheDeltas(bag);
    const shown = bag.filter(F[ui.filter] || F.all).sort(S[ui.sort] || S.new);
    const cells = shown.map((i) => cellHtml(i)).join("") + Array.from({ length: Math.max(0, (shown.length < 20 ? 20 : Math.ceil(shown.length / 5) * 5) - shown.length) }, () => `<span class="gi-cell blank" aria-hidden="true"></span>`).join("");
    return { shown, cells, bag };
  }
  function renderBag() {
    const grid = document.querySelector("[data-gi-root] [data-gi-bag]");
    if (!grid) { try { if (typeof render === "function") render(); } catch (e) {} return; }
    const bag = items().filter((i) => !i.worn);
    const { shown, cells } = bagCellsHtml(bag);
    grid.innerHTML = cells;
    const note = grid.parentElement && grid.parentElement.querySelector(":scope > p.note");
    const want = shown.length ? "" : (bag.length ? "Nothing of that kind in the backpack." : "Your backpack is empty. Caches, quests and fights drop gear here.");
    if (want) {
      if (note) note.textContent = want;
      else grid.insertAdjacentHTML("afterend", `<p class="note">${want}</p>`);
    } else if (note) note.remove();
  }
  function viewInventory() {
    const all = items(), bag = all.filter((i) => !i.worn);
    const { shown, cells } = bagCellsHtml(bag);
    const legacy = (typeof viewInventory.legacy === "function" ? viewInventory.legacy() : "");
    const qi = (state.questItems || []).map((item) => `<div class="win"><span>${h(item.name)}</span><b>${h(item.text)}</b></div>`).join("");
    return `<section class="armory gi" data-gi-root>
      <div class="panel gi-doll-panel"><div class="eyebrow">EQUIPPED</div><h2>${h(state.name || "")}<small> · Lv ${state.level} ${h(state.className || "")}</small></h2>
        <div class="gi-doll" data-cls="${h(state.className || "")}">
          <img class="gi-figure char-portrait armory-portrait" data-cls="${h(state.className || "")}" ${typeof deferSrc === "function" ? deferSrc(typeof portrait === "function" ? portrait() : "") : ("src=\"" + (typeof portrait === "function" && portrait() || "") + "\"")} alt="${h(state.className || "")} figure">
          ${DOLL.map(slotHtml).join("")}
        </div>
        <p class="gi-hint">Tap an item to see it. Double-tap, drag it onto a slot, or press Equip to wear it. Double-tap a worn slot to take it off.</p>
      </div>
      <div class="panel gi-bag-panel"><div class="eyebrow">BACKPACK · ${bag.length} ITEM${bag.length === 1 ? "" : "S"}</div>
        <div class="gi-tools"><div class="filters">${[["all", "All"], ["armor", "Armour"], ["weapon", "Weapons"], ["jewel", "Jewels"], ["rune", "Runes"]].map(([k, n]) => `<button class="${ui.filter === k ? "on" : ""}" data-gi-filter="${k}">${n}</button>`).join("")}</div>
          <label class="gi-sort">Sort <select data-gi-sort>${[["new", "Newest"], ["power", "Best upgrade"], ["rarity", "Rarity"], ["slot", "Slot"]].map(([k, n]) => `<option value="${k}" ${ui.sort === k ? "selected" : ""}>${n}</option>`).join("")}</select></label></div>
        <div class="gi-grid" data-gi-bag>${cells}</div>
        ${shown.length ? "" : `<p class="note">${bag.length ? "Nothing of that kind in the backpack." : "Your backpack is empty. Caches, quests and fights drop gear here."}</p>`}
        <div class="gi-legend"><span class="up">▲ upgrade</span><span class="down">▼ weaker</span><span>E worn</span><span class="req-bad">red = above your level</span></div>
      </div>
      <aside class="panel gi-stats-panel">${statsHtml()}</aside>
      <details class="panel gi-catalog"${ui.catOpen ? " open" : ""}><summary>Every look · all class sets and runes</summary>${legacy}</details>
      ${qi ? `<div class="panel"><div class="eyebrow">QUEST ITEMS</div>${qi}</div>` : ""}
    </section>`;
  }
  const RANKS = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"];
  function rank(r) { return Math.max(0, RANKS.indexOf(r)); }
  function powerOf(it) { return (ui.deltas && ui.deltas.has(it.key)) ? ui.deltas.get(it.key) : powerDelta(it.key); }

  // ---------- Tooltip ----------
  function tipEl() { let t = document.getElementById("gi-tip"); if (!t) { t = document.createElement("div"); t.id = "gi-tip"; t.className = "gi-tip"; t.hidden = true; document.body.appendChild(t); } return t; }
  function showTip(key, anchor, pinned, at) {
    const it = find(key); if (!it) return;
    const t = tipEl(); t.innerHTML = tipHtml(it, pinned); t.hidden = false; t.classList.toggle("pinned", !!pinned); ui.tip = key;
    const phone = window.matchMedia("(max-width: 980px)").matches;
    t.classList.toggle("sheet", phone && pinned);
    if (phone && pinned) { t.style.left = t.style.top = ""; return; }
    const r = anchor ? anchor.getBoundingClientRect() : { left: (at && at.x) || 100, right: (at && at.x) || 100, top: (at && at.y) || 100, bottom: (at && at.y) || 100 };
    const W = t.offsetWidth, H = t.offsetHeight, vw = innerWidth, vh = innerHeight;
    let x = r.right + 12; if (x + W > vw - 8) x = Math.max(8, r.left - W - 12);
    let y = Math.min(vh - H - 8, Math.max(8, r.top - 20));
    t.style.left = x + "px"; t.style.top = y + "px";
  }
  function hideTip(force) { const t = document.getElementById("gi-tip"); if (t && (force !== false)) { t.hidden = true; ui.tip = null; } }

  // ---------- Input: hover, tap, double, long-press, drag ----------
  let drag = null, press = null;
  function root(e) { return e.target.closest && e.target.closest("[data-gi-root]"); }
  function onOver(e) {
    if (!root(e) || e.pointerType === "touch" || drag) return;
    const c = e.target.closest("[data-gi]"); const t = document.getElementById("gi-tip");
    if (t && !t.hidden && (e.target.closest("#gi-tip") || (t.classList.contains("pinned") && (!c || ui.tip === c.dataset.gi)))) return;
    if (c) showTip(c.dataset.gi, c, false); else if (t && !t.hidden && !e.target.closest("#gi-tip")) hideTip();
  }
  function onDown(e) {
    ui.lastPointer = performance.now();
    const c = root(e) && e.target.closest("[data-gi]"); if (!c || e.button > 0) return;
    press = { key: c.dataset.gi, el: c, x: e.clientX, y: e.clientY, id: e.pointerId, touch: e.pointerType !== "mouse", t: performance.now(), ts: e.timeStamp, timer: 0, long: false };
    if (press.touch) press.timer = setTimeout(() => { if (!press) return; press.long = true; startDrag(e.clientX, e.clientY); try { navigator.vibrate && navigator.vibrate(12); } catch (x) {} }, 380);
  }
  function startDrag(x, y) {
    if (!press || drag) return;
    const it = find(press.key); if (!it) return;
    hideTip();
    const g = document.createElement("div"); g.className = "gi-ghost " + rc(it.rarity); g.innerHTML = `<img src="${h(it.img)}" alt="">`; document.body.appendChild(g);
    drag = { key: press.key, it, ghost: g, from: press.el.dataset.slot || null, sx: x, sy: y };
    document.querySelectorAll(".gi-slot").forEach((s) => s.classList.toggle("gi-ok", fits(it, s.dataset.slot)));
    document.body.classList.add("gi-dragging"); moveGhost(x, y);
  }
  function scrollerOf(n) { for (; n && n !== document.body; n = n.parentElement) { const o = getComputedStyle(n).overflowY; if ((o === "auto" || o === "scroll") && n.scrollHeight > n.clientHeight + 2) return n; } return document.scrollingElement || document.documentElement; }
  function autoScroll() { // drag near the top/bottom edge scrolls the sheet so the doll and the backpack are both reachable
    if (!drag) return; const sc = drag.scroller, r = sc === document.scrollingElement || sc === document.documentElement ? { top: 0, bottom: innerHeight } : sc.getBoundingClientRect();
    if (!drag.armed) { drag.armed = Math.hypot(drag.x - drag.sx, drag.y - drag.sy) > 40; } // not while still on the start cell
    const y = drag.y, edge = 60, v = !drag.armed ? 0 : y < r.top + edge ? -Math.ceil((r.top + edge - y) / 5) : y > r.bottom - edge ? Math.ceil((y - (r.bottom - edge)) / 5) : 0;
    if (v) { sc.scrollTop += v; moveGhost(drag.x, drag.y, true); }
    drag.raf = requestAnimationFrame(autoScroll);
  }
  function moveGhost(x, y, fromScroll) { if (drag) { drag.x = x; drag.y = y; if (!fromScroll && !drag.raf) { drag.scroller = scrollerOf(document.querySelector("[data-gi-root]")); drag.raf = requestAnimationFrame(autoScroll); } drag.ghost.style.left = x + "px"; drag.ghost.style.top = y + "px"; const over = document.elementFromPoint(x, y); document.querySelectorAll(".gi-slot.gi-over").forEach((n) => n.classList.remove("gi-over")); const s = over && over.closest(".gi-slot"); if (s && fits(drag.it, s.dataset.slot)) s.classList.add("gi-over"); } }
  function onMove(e) {
    if (!press) return;
    if (drag) { e.preventDefault(); moveGhost(e.clientX, e.clientY); return; }
    const d = Math.hypot(e.clientX - press.x, e.clientY - press.y);
    if (d > 8) { if (press.touch) { clearTimeout(press.timer); press = null; } else startDrag(e.clientX, e.clientY); }
  }
  function onUp(e) {
    if (!press) return;
    clearTimeout(press.timer);
    const p = press; press = null;
    // A busy frame (the 3D world rendering behind the sheet) can run the long-press timer before a quick tap's
    // pointerup is dispatched. The event timestamps say when the finger really lifted: short and still => a tap.
    if (drag && p.long && e.timeStamp - p.ts < 380 && Math.hypot(e.clientX - p.x, e.clientY - p.y) < 10) { endDrag(); p.long = false; }
    if (drag) {
      const over = document.elementFromPoint(e.clientX, e.clientY), s = over && over.closest(".gi-slot"), bag = over && over.closest("[data-gi-bag]");
      const d = drag; endDrag();
      if (s && fits(d.it, s.dataset.slot)) equipKey(d.key, s.dataset.slot);
      else if (bag && d.from) takeOff(d.from);
      else if (s) say(d.it.name + " goes in the " + (SLOT_LABEL[targetSlot(d.it)] || d.it.slot) + " slot.");
      return;
    }
    if (p.long) return;
    // tap / click: double within 350 ms equips (or takes off a worn slot), single pins the tooltip
    const now = performance.now(), dbl = ui.lastTap.key === p.key && now - ui.lastTap.t < 350;
    ui.lastTap = { key: p.key, t: now };
    if (dbl) { ui.lastTap = { key: "", t: 0 }; const slot = p.el.dataset.slot; if (slot) takeOff(slot); else equipKey(p.key); return; }
    ui.sel = p.key; document.querySelectorAll(".gi-cell.sel,.gi-slot.sel").forEach((n) => n.classList.remove("sel")); p.el.classList.add("sel");
    showTip(p.key, p.el, true);
  }
  function endDrag() { if (!drag) return; cancelAnimationFrame(drag.raf); drag.ghost.remove(); drag = null; document.body.classList.remove("gi-dragging"); document.querySelectorAll(".gi-ok,.gi-over").forEach((n) => n.classList.remove("gi-ok", "gi-over")); }
  function onClick(e) {
    const t = e.target;
    if (t.closest("[data-gi-equip]")) { e.stopPropagation(); return equipKey(t.closest("[data-gi-equip]").dataset.giEquip); }
    if (t.closest("[data-gi-off]")) { e.stopPropagation(); return takeOff(t.closest("[data-gi-off]").dataset.giOff); }
    if (t.closest("[data-gi-close]")) { e.stopPropagation(); return hideTip(); }
    if (t.closest("[data-gi-filter]")) { ui.filter = t.closest("[data-gi-filter]").dataset.giFilter; return render(); }
    const tip = document.getElementById("gi-tip");
    if (tip && !tip.hidden && tip.classList.contains("pinned") && !t.closest("#gi-tip") && !t.closest("[data-gi]")) hideTip();
  }
  function onKey(e) {
    const c = e.target.closest && e.target.closest("[data-gi]"); if (!c || !root(e)) { if (e.key === "Escape") hideTip(); return; }
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); if (c.dataset.slot) takeOff(c.dataset.slot); else equipKey(c.dataset.gi); }
    if (e.key === "Escape") hideTip();
  }
  // Keyboard focus only: on phones a tap focuses the cell *after* touchend (synthesized mousedown), which used to swap
  // the pinned item sheet (with its Equip button) for a plain hover tip.
  function onFocus(e) {
    const c = root(e) && e.target.closest("[data-gi]"); if (!c) return;
    if (performance.now() - (ui.lastPointer || -1e9) < 1000) return;
    const t = document.getElementById("gi-tip"); if (t && !t.hidden && t.classList.contains("pinned")) return;
    showTip(c.dataset.gi, c, false);
  }
  document.addEventListener("pointerover", onOver);
  document.addEventListener("pointerdown", onDown);
  document.addEventListener("pointermove", onMove, { passive: false });
  document.addEventListener("pointerup", onUp);
  document.addEventListener("touchmove", (e) => { if (drag || (press && press.long)) e.preventDefault(); }, { passive: false }); // keep the page still while a long-press drag is live
  document.addEventListener("pointercancel", () => { if (press) clearTimeout(press.timer); press = null; endDrag(); });
  document.addEventListener("click", onClick, true);
  document.addEventListener("keydown", onKey);
  document.addEventListener("focusin", onFocus);
  document.addEventListener("dragstart", (e) => { if (root(e) && e.target.closest("[data-gi]")) e.preventDefault(); }); // pointer drag owns it
  document.addEventListener("contextmenu", (e) => { if (root(e) && e.target.closest("[data-gi]")) e.preventDefault(); }); // long-press on phones
  document.addEventListener("change", (e) => { if (e.target.matches && e.target.matches("[data-gi-sort]")) { ui.sort = e.target.value; renderBag(); } });

  // ---------- Install over app.js ----------
  function loadCss() {
    if (document.getElementById("lc-features-css")) return;
    const me = document.currentScript || [...document.scripts].find((s) => /gearui\.js/.test(s.src));
    const v = me && /[?&]v=([^&]+)/.exec(me.src || ""); const l = document.createElement("link");
    l.id = "lc-features-css"; l.rel = "stylesheet"; l.href = "features.css" + (v ? "?v=" + v[1] : ""); document.head.appendChild(l);
  }
  function install() {
    if (typeof viewArmory !== "function" || viewArmory.gi) return;
    viewInventory.legacy = viewArmory; viewInventory.gi = true;
    viewArmory = viewInventory; // eslint-disable-line no-global-assign
    try { if (typeof render === "function" && document.querySelector("[data-act=view][data-id=armory].on, #dock [data-id=armory].on")) render(); } catch (e) {}
  }
  loadCss(); install();
  window.LCGear = { items, find, wornIn, effective, compare, powerDelta, equipKey, takeOff, wearOn, offOn, viewInventory, showTip, hideTip, EFF_ROWS, DOLL };
})();
