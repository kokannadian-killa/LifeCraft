/* LifeCraft quest guidance (Ko, 2026-10-22: "a way for the user to visually see on the map while in third person mode
   where they need to go to complete quests and it needs to be specific to the individual quests").
   Every active quest gets its own objective mark, placed by distance from where the player stood when it was first
   seen (Daily close, Weekly further, Main furthest; seeded by the quest id, snapped onto a street when the map knows one).
   - 2.5D beacon: a pillar of light in the quest's colour with its own icon (the NPC who gave it, or its pillar rune),
     number, title and distance. Same projection as app.js placeSprites, so it stands on the ground in the chase view
     and on the flat (zoomed-out) map alike.
   - Edge arrow + distance when the mark is off screen or behind the camera.
   - Ground trail along the loaded OSM streets (A* over realm road segments) toward the tracked quest.
   - Minimap (heading-up in third person) with roads, every quest mark and the trail; tap it to zoom out to the map.
   - Tracker panel: every active quest, the tracked one highlighted; tap to track, Record opens its seal.
   - Progress: reaching the mark (within 35 m) lights it ("Record here"); a running sensor seal shows its count; a quest
     that is recorded or set aside loses its mark.  A mark is guidance only: the manual record still counts anywhere.
   Lily, features-qg. Depends on app.js globals (state, geo, camera, project, zp, PERSP, realmFeatures, ...). */
(function () {
  "use strict";
  const COLORS = { Mind: "#8b7cff", Body: "#ffb020", Skills: "#ff5d8f", Connect: "#3dceb0" };
  const RUNE = { Mind: "assets/rune-sight-sm.webp", Body: "assets/rune-roots-sm.webp", Skills: "assets/rune-will-sm.webp", Connect: "assets/rune-hand-sm.webp" };
  const BAND = { Daily: [120, 350], Personal: [150, 500], Weekly: [400, 1100], Main: [600, 1800] };
  const REACH_M = 35, REPLACE_KM = 30;
  const QG = { el: null, trail: null, mini: null, beacons: new Map(), path: null, pathKey: "", pathAt: 0, lastTick: 0, graph: null, graphKey: "", collapsed: false };
  const h = (s) => (typeof esc === "function" ? esc(s) : String(s == null ? "" : s));
  function hash(s) { let x = 2166136261; s = String(s); for (let i = 0; i < s.length; i++) { x ^= s.charCodeAt(i); x = Math.imul(x, 16777619); } return x >>> 0; }
  function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  const fmtDist = (m) => (m < 950 ? Math.round(m / 5) * 5 + " m" : (m / 1000).toFixed(m < 9950 ? 1 : 0) + " km");
  const ok = () => typeof state !== "undefined" && state && Array.isArray(state.quests) && typeof geo !== "undefined";
  function active() { return ok() ? state.quests.filter((q) => q && q.status === "active") : []; }
  function color(q) {
    const base = COLORS[q.pillar] || "#c9a24a";
    // Each quest gets its own shade of its pillar colour so two Body quests never look identical.
    const sh = ((hash(q.id) % 7) - 3) * 9;
    return { base, hue: sh };
  }
  function iconFor(q) {
    try {
      if (q.from && typeof NPCS !== "undefined") { const n = NPCS.find((x) => x.name === q.from); if (n && typeof hallArt === "function") return hallArt(n); }
    } catch (e) {}
    if (q.story) return "assets/parchment.jpg";
    return RUNE[q.pillar] || "assets/scroll.jpg";
  }
  function glyph(q) { return q.type === "Main" ? "✦" : q.type === "Weekly" ? "☾" : q.type === "Daily" ? "☀" : "◆"; }

  // ---------- Placement: by distance, deterministic per quest ----------
  function snap(p) {
    try {
      const M = window.LifeCraftMap;
      if (M && typeof M.believableSpot === "function") { const q = M.believableSpot(p.lat, p.lng); if (q && isFinite(q.lat)) return { lat: +q.lat, lng: +q.lng }; }
    } catch (e) {}
    const g = graph(); if (!g || !g.nodes.length) return p;
    let best = null, bd = 160;
    for (const n of g.nodes) { const d = meters(p, n); if (d < bd) { bd = d; best = n; } }
    return best ? { lat: best.lat, lng: best.lng } : p;
  }
  function place(q, from) {
    const band = BAND[q.type] || [200, 600], r = rng(hash(q.id + ":spot"));
    const d = band[0] + (band[1] - band[0]) * r(), b = r() * 2 * Math.PI;
    const p = shift(from.lat, from.lng, Math.sin(b) * d, Math.cos(b) * d);
    const s = snap(p);
    q.spot = { lat: +s.lat.toFixed(6), lng: +s.lng.toFixed(6), at: Date.now(), d: Math.round(d) };
    return q.spot;
  }
  function ensureSpots() {
    if (!ok()) return false;
    const me = stand(); let changed = false;
    for (const q of active()) {
      if (!q.spot || !isFinite(q.spot.lat) || meters(me, q.spot) > REPLACE_KM * 1000) { place(q, me); changed = true; }
      else if (!q.spot.snapped && QG.graph && QG.graph.nodes.length && !q.spot.reached) { // first time streets are known: settle onto one
        const s = snap(q.spot); if (meters(s, q.spot) > 1) { q.spot.lat = +s.lat.toFixed(6); q.spot.lng = +s.lng.toFixed(6); } q.spot.snapped = 1; changed = true;
      }
    }
    if (!state.qgTracked || !active().some((q) => q.id === state.qgTracked)) {
      const pin = active().find((q) => q.id === state.chosen);
      const near = active().slice().sort((a, b) => meters(me, a.spot) - meters(me, b.spot))[0];
      const want = (pin || near || {}).id || null;
      if (want !== state.qgTracked) { state.qgTracked = want; changed = true; }
    }
    return changed;
  }
  function track(id) { if (!ok()) return; state.qgTracked = id; QG.pathKey = ""; try { save(); } catch (e) {} paintTracker(); frame(true); }

  // ---------- Progress ----------
  function progressOf(q) {
    const w = state.watching && state.watching[q.id];
    if (w && w.need) return { kind: "seal", got: Math.min(w.got || 0, w.need), need: w.need };
    if (q.spot && q.spot.reached) return { kind: "reached" };
    return { kind: "travel" };
  }
  function checkReach() {
    const me = stand(); let changed = false;
    for (const q of active()) {
      if (!q.spot || q.spot.reached) continue;
      if (meters(me, q.spot) <= REACH_M) {
        q.spot.reached = Date.now(); changed = true;
        try { toast("You reached the mark for “" + q.title + "”. Record it here when it's done."); } catch (e) {}
        try { window.LifeCraftSound && LifeCraftSound.play("quest-complete"); } catch (e) {} // sound.js gates on the sound option
      }
    }
    if (changed) { try { save(); } catch (e) {} paintTracker(); }
  }

  // ---------- Road graph + A* ----------
  function graph() {
    let feats = [];
    try { feats = typeof realmFeatures === "function" ? realmFeatures() : []; } catch (e) { feats = []; }
    const key = (typeof realm !== "undefined" ? realm.ver + ":" + realm.cells.size : "") + ":" + feats.length;
    if (QG.graph && QG.graphKey === key) return QG.graph;
    const idx = new Map(), nodes = [], adj = [];
    const id = (c) => { const k = c[0] + "," + c[1]; let i = idx.get(k); if (i == null) { i = nodes.length; idx.set(k, i); nodes.push({ lat: c[0], lng: c[1] }); adj.push([]); } return i; };
    for (const f of feats) {
      if (f.t !== "r" || f.mw || !f.c || f.c.length < 2) continue;
      const w = f.k === "path" ? 0.92 : f.k === "minor" ? 1 : 1.08; // prefer footways a little, main roads a little less
      let prev = id(f.c[0]);
      for (let j = 1; j < f.c.length; j++) { const cur = id(f.c[j]); const d = meters(nodes[prev], nodes[cur]) * w; adj[prev].push([cur, d]); adj[cur].push([prev, d]); prev = cur; }
    }
    QG.graph = { nodes, adj }; QG.graphKey = key;
    return QG.graph;
  }
  function nearestNode(g, p, maxM) { let best = -1, bd = maxM; for (let i = 0; i < g.nodes.length; i++) { const n = g.nodes[i]; if (Math.abs(n.lat - p.lat) > 0.01 || Math.abs(n.lng - p.lng) > 0.016) continue; const d = meters(p, n); if (d < bd) { bd = d; best = i; } } return best; }
  function route(from, to) {
    const g = graph(); const straight = [from, to];
    if (!g.nodes.length) return { pts: straight, roads: false };
    const s = nearestNode(g, from, 220); if (s < 0) return { pts: straight, roads: false };
    const goalNear = nearestNode(g, to, 160);
    const H = (i) => meters(g.nodes[i], to);
    const open = [[H(s), s]], gs = new Map([[s, 0]]), came = new Map(), closed = new Set();
    let bestI = s, bestH = H(s), steps = 0;
    while (open.length && steps++ < 25000) {
      let mi = 0; for (let i = 1; i < open.length; i++) if (open[i][0] < open[mi][0]) mi = i;
      const [, cur] = open.splice(mi, 1)[0];
      if (closed.has(cur)) continue; closed.add(cur);
      const hc = H(cur); if (hc < bestH) { bestH = hc; bestI = cur; }
      if (cur === goalNear) { bestI = cur; break; }
      for (const [nx, w] of g.adj[cur]) {
        if (closed.has(nx)) continue;
        const ng = gs.get(cur) + w;
        if (ng < (gs.has(nx) ? gs.get(nx) : Infinity)) { gs.set(nx, ng); came.set(nx, cur); open.push([ng + H(nx), nx]); }
      }
      if (open.length > 6000) open.sort((a, b) => a[0] - b[0]).length = 3000;
    }
    const chain = []; let c = bestI; while (c != null) { chain.push(g.nodes[c]); c = came.get(c); }
    chain.reverse();
    return { pts: [from, ...chain, to], roads: chain.length > 1 };
  }

  // ---------- Projection (same math as app.js placeSprites) ----------
  function proj(lat, lng, cam, me) {
    const P = project(lat, lng, zp()), x = P.x - geo.anchor.x - me.x, y = P.y - geo.anchor.y - me.y;
    const c = Math.cos(cam.p), s = Math.sin(cam.p), cb = Math.cos(cam.b), sb = Math.sin(cam.b);
    const u1 = x * cb - y * sb, v1 = x * sb + y * cb, den = PERSP - v1 * s, k = den > 40 ? PERSP / den : 0;
    return { sx: cam.ps.x + u1 * k, sy: cam.ps.y + v1 * c * k, k, u1, v1, s, c };
  }

  // ---------- DOM ----------
  function build() {
    const w = document.getElementById("world"); if (!w || !w.dataset.built) return false;
    if (QG.el && w.contains(QG.el)) return true;
    const sprites = w.querySelector(".sprites");
    const trail = document.createElement("canvas"); trail.className = "qg-trail"; trail.setAttribute("aria-hidden", "true");
    if (sprites) w.insertBefore(trail, sprites); else w.appendChild(trail);
    const el = document.createElement("div"); el.className = "qg-layer";
    el.innerHTML = `<div class="qg-beacons" aria-hidden="true"></div><div class="qg-edges" aria-hidden="true"></div>
      <button type="button" class="qg-mini" data-qg-mini aria-label="Minimap: tap for the full map"><canvas width="160" height="160"></canvas><i class="qg-mini-n">N</i></button>
      <section class="qg-tracker" aria-label="Quest tracker"><header><button type="button" data-qg-collapse aria-expanded="true" aria-label="Collapse or expand quests"><span>QUESTS</span><b data-qg-count></b><i aria-hidden="true">▾</i></button></header><ol data-qg-list></ol></section>`;
    w.appendChild(el);
    ["pointerdown", "pointerup", "wheel", "click"].forEach((ev) => el.addEventListener(ev, (e) => { if (e.target.closest(".qg-tracker,.qg-mini,.qg-beacon,.qg-edge")) e.stopPropagation(); }, ev === "wheel" ? { passive: true } : false));
    el.addEventListener("click", onClick);
    QG.el = el; QG.trail = trail; QG.mini = el.querySelector(".qg-mini canvas"); QG.beacons.clear();
    QG.collapsed = (() => { try { const saved = localStorage.getItem("lifecraft.qgCollapsed"); return saved == null ? window.matchMedia("(max-width: 980px)").matches : saved === "1"; } catch (e) { return window.matchMedia("(max-width: 980px)").matches; } })();
    paintTracker();
    return true;
  }
  function onClick(e) {
    const t = e.target;
    const tr = t.closest("[data-qg-track]"); if (tr) { track(tr.dataset.qgTrack); return; }
    if (t.closest("[data-qg-collapse]")) { QG.collapsed = !QG.collapsed; try { localStorage.setItem("lifecraft.qgCollapsed", QG.collapsed ? "1" : "0"); } catch (x) {} paintTracker(); return; }
    if (t.closest("[data-qg-mini]")) {
      const hid = pickMiniHorde(e);
      if (hid) {
        try { if (typeof requestBattle === "function") requestBattle(hid); else if (typeof openBattle === "function") openBattle(hid); } catch (x) {}
        return;
      }
      try { setZoom(geo.third ? 16 : 18); } catch (x) {}
      return;
    }
    const rec = t.closest("[data-qg-seal]"); if (rec) { try { openSeal(rec.dataset.qgSeal); } catch (x) {} return; }
  }
  function paintTracker() {
    if (!QG.el) return;
    const list = QG.el.querySelector("[data-qg-list]"), box = QG.el.querySelector(".qg-tracker");
    const qs = active(), me = stand();
    box.classList.toggle("collapsed", QG.collapsed); box.hidden = !qs.length;
    QG.el.querySelector("[data-qg-count]").textContent = qs.length ? String(qs.length) : "";
    QG.el.querySelector("[data-qg-collapse]").setAttribute("aria-expanded", String(!QG.collapsed));
    const sorted = qs.slice().sort((a, b) => (b.id === state.qgTracked) - (a.id === state.qgTracked) || meters(me, a.spot || me) - meters(me, b.spot || me));
    const html = sorted.map((q) => {
      const n = qs.indexOf(q) + 1, on = q.id === state.qgTracked, pr = progressOf(q), c = color(q), d = q.spot ? meters(me, q.spot) : 0;
      const status = pr.kind === "seal" ? `Seal ${pr.got}/${pr.need}` : pr.kind === "reached" ? "At the mark · record it" : fmtDist(d);
      return `<li class="${on ? "on" : ""} ${pr.kind}" style="--qc:${c.base};--qh:${c.hue}deg" data-q="${h(q.id)}">
        <button type="button" class="qg-row" data-qg-track="${h(q.id)}" aria-pressed="${on}"><span class="qg-ico"><img src="${h(iconFor(q))}" alt="" loading="lazy"><b>${n}</b></span>
        <span class="qg-txt"><b>${h(q.title)}</b><small>${glyph(q)} ${h(q.pillar)} · ${h(q.type)} · <em data-qg-dist>${status}</em></small></span></button>
        ${on ? `<button type="button" class="qg-rec" data-qg-seal="${h(q.id)}" aria-label="${pr.kind === "reached" ? "Record" : "Seal"} ${h(q.title)}">${pr.kind === "reached" ? "Record" : "Seal"}</button>` : ""}</li>`;
    }).join("");
    if (html !== QG.listHtml) { QG.listHtml = html; list.innerHTML = html; } // untouched rows stay put (taps never land on a replaced node)
  }

  // ---------- Per-frame paint ----------
  const drawAfter = performance.now() + 2000;
  function frame(force) {
    // Let the player's sprites / first 3D frame win the initial decode + layout budget.
    if (!force && performance.now() < drawAfter) return;
    if (!ok() || !geo.anchor) return;
    if (!build()) return;
    const now = performance.now();
    if (force || now - QG.lastTick > 500) { QG.lastTick = now; if (ensureSpots()) { try { save(); } catch (e) {} } checkReach(); paintTracker(); }
    const cam = camera(), me = planePoint(stand().lat, stand().lng), qs = active();
    const third = geo.pitch > 1, W = cam.W, H = cam.H;
    QG.el.classList.toggle("third", third);
    // beacons + edge arrows
    const bwrap = QG.el.querySelector(".qg-beacons"), ewrap = QG.el.querySelector(".qg-edges"), seen = new Set();
    const top = third ? 64 : 70, bottom = H - (window.matchMedia("(max-width: 980px)").matches ? 150 : 90), left = 34, right = W - 34;
    qs.forEach((q, i) => {
      if (!q.spot) return;
      seen.add(q.id);
      let b = QG.beacons.get(q.id);
      if (!b) {
        const c = color(q);
        b = { beacon: document.createElement("div"), edge: document.createElement("div") };
        b.beacon.className = "qg-beacon"; b.edge.className = "qg-edge";
        b.beacon.style.cssText = b.edge.style.cssText = `--qc:${c.base};--qh:${c.hue}deg`;
        b.beacon.innerHTML = `<i class="qg-pillar"></i><i class="qg-ring"></i><span class="qg-head"><img src="${h(iconFor(q))}" alt="" loading="lazy" decoding="async"><b>${i + 1}</b></span><small><span class="qg-t">${h(q.title)}</span><em></em></small>`;
        b.edge.innerHTML = `<i class="qg-arrow"></i><span><b>${i + 1}</b><em></em></span>`;
        bwrap.appendChild(b.beacon); ewrap.appendChild(b.edge); QG.beacons.set(q.id, b);
      }
      const on = q.id === state.qgTracked, d = meters(stand(), q.spot), pr = progressOf(q);
      const P = proj(q.spot.lat, q.spot.lng, cam, me);
      const k = P.k ? Math.max(third ? (on ? 0.6 : 0.46) : 0.6, Math.min(1.25, P.k)) : 0;
      // Tracked beacons keep a lower top cutoff so a far/horizon target stays a beacon
      // (label then dodges the tracker) instead of flipping to an edge arrow.
      const onScreen = P.k > 0 && P.sx > 6 && P.sx < W - 6 && P.sy > (on ? 8 : top - 10) && P.sy < H + 40;
      b.beacon.classList.toggle("on", on); b.beacon.classList.toggle("reached", pr.kind === "reached"); b.edge.classList.toggle("on", on);
      b.beacon.classList.toggle("dodge-hud", onScreen && P.sx > W - 290);
      const label = pr.kind === "seal" ? `${pr.got}/${pr.need}` : pr.kind === "reached" ? "Record here" : fmtDist(d);
      const em = b.beacon.querySelector("small em"); if (em.textContent !== label) em.textContent = label;
      if (onScreen) {
        b.beacon.style.display = ""; b.edge.style.display = "none";
        b.beacon.style.transform = `translate(${P.sx.toFixed(1)}px,${P.sy.toFixed(1)}px) scale(${k.toFixed(3)})`;
        b.beacon.style.zIndex = String(on ? 3000 : 1000 + Math.round(P.sy));
        b.beacon.style.setProperty("--ph", Math.round((third ? 150 : 70) + (on ? 40 : 0)) + "px");
      } else {
        b.beacon.style.display = "none";
        // direction: projected point when in front, plane direction when behind the camera
        let dx, dy;
        if (P.k > 0) { dx = P.sx - W / 2; dy = P.sy - H / 2; } else { dx = P.u1; dy = Math.abs(P.v1) + 1; }
        const L = Math.hypot(dx, dy) || 1; dx /= L; dy /= L;
        const cx = W / 2, cy = (top + bottom) / 2;
        const tx = dx > 0 ? (right - cx) / dx : dx < 0 ? (left - cx) / dx : Infinity, ty = dy > 0 ? (bottom - cy) / dy : dy < 0 ? (top - cy) / dy : Infinity;
        const t = Math.min(tx, ty), ex = cx + dx * t, ey = cy + dy * t;
        b.edge.style.display = "";
        b.edge.style.transform = `translate(${ex.toFixed(1)}px,${ey.toFixed(1)}px)`;
        b.edge.querySelector(".qg-arrow").style.transform = `rotate(${Math.atan2(dy, dx).toFixed(3)}rad)`;
        const ee = b.edge.querySelector("em"); if (ee.textContent !== label) ee.textContent = label;
        b.edge.style.zIndex = on ? "5" : "4";
      }
    });
    dodgeLabels(force === true);
    for (const [id, b] of QG.beacons) if (!seen.has(id)) { b.beacon.remove(); b.edge.remove(); QG.beacons.delete(id); }
    drawTrail(cam, me, qs);
    drawMini(qs, cam);
  }
  function trackedQuest(qs) { return (qs || active()).find((q) => q.id === state.qgTracked && q.spot) || null; }
  function currentPath(q) {
    if (q.spot && q.spot.reached) { QG.path = null; QG.pathKey = ""; return { pts: [], roads: false }; }
    const me = stand(), key = q.id + ":" + q.spot.lat + "," + q.spot.lng + ":" + QG.graphKey;
    const moved = QG.pathFrom ? meters(me, QG.pathFrom) : Infinity, now = performance.now();
    if (!QG.path || QG.pathKey !== key || moved > 12 || (now - QG.pathAt > 4000 && moved > 2)) {
      graph(); QG.path = route({ lat: me.lat, lng: me.lng }, q.spot); QG.pathKey = q.id + ":" + q.spot.lat + "," + q.spot.lng + ":" + QG.graphKey; QG.pathFrom = { lat: me.lat, lng: me.lng }; QG.pathAt = now;
    }
    const pts = QG.path.pts;
    // Drop waypoints already reached. Leaving pts[0] stuck on an old start drew a stale line back across the map.
    while (pts.length > 2 && meters(me, pts[1]) < 22) pts.splice(1, 1);
    pts[0] = { lat: me.lat, lng: me.lng };
    return QG.path;
  }

  // Shift a visible beacon's title off the tracker / minimap (screen-space, then /scale).
  // Never leave the world: if a left dodge would clip the edge, go up/down instead.
  function dodgeLabels(force) {
    const world = document.getElementById("world");
    if (!world || !QG.el) return;
    // perf/smooth-play: measuring forces a synchronous layout (the top main-thread cost while playing). Measure at most
    // every 150 ms (labels keep their last dodge in between, and the 1 s resting tick still settles them).
    const now = performance.now();
    if (force !== true && now - (QG.dodgeAt || 0) < 150) return;
    QG.dodgeAt = now;
    const wr = world.getBoundingClientRect();
    const huds = [QG.el.querySelector(".qg-tracker"), QG.el.querySelector(".qg-mini")].filter((el) => el && !el.hidden);
    if (!huds.length) return;
    const overlap = (a, r) => {
      const x = Math.max(0, Math.min(a.right, r.right) - Math.max(a.left, r.left));
      const y = Math.max(0, Math.min(a.bottom, r.bottom) - Math.max(a.top, r.top));
      return x * y;
    };
    const pad = 4; // probe allows 1 px past the world edge
    // perf/smooth-play: read every rect first, then write once per beacon. The old loop reset --dodge-x/y and re-read
    // getBoundingClientRect up to 10 times per beacon, forcing a synchronous layout on each read (twice per frame, since
    // questcues reruns it): the top main-thread cost in the steady-state profile. Same geometry: the label's rect without
    // its current dodge (stored unscaled px times the current scale) is the base, then the shifts are pure arithmetic.
    const hr = huds.map((el) => el.getBoundingClientRect()), jobs = [];
    for (const [, b] of QG.beacons) {
      if (b.beacon.style.display === "none") continue;
      const lab = b.beacon.querySelector("small");
      if (!lab) continue;
      const sc = +(/scale\(([\d.]+)\)/.exec(b.beacon.style.transform) || [0, 1])[1] || 1;
      const r0 = lab.getBoundingClientRect(), px = (b.ddx || 0) * sc, py = (b.ddy || 0) * sc;
      jobs.push({ b, sc, a: { left: r0.left - px, right: r0.right - px, top: r0.top - py, bottom: r0.bottom - py } });
    }
    for (const { b, sc, a } of jobs) {
      let dx = 0, dy = 0;
      for (let n = 0; n < 10; n++) {
        let ox = 0, oy = 0;
        const L0 = a.left + dx, R0 = a.right + dx, T0 = a.top + dy, B0 = a.bottom + dy;
        for (const r of hr) {
          if (overlap({ left: L0 + ox, right: R0 + ox, top: T0 + oy, bottom: B0 + oy }, r) < 80) continue;
          const left = L0 + ox, right = R0 + ox, top = T0 + oy, bottom = B0 + oy;
          const roomLeft = left - wr.left - pad;
          const needLeft = right - r.left + 8;
          if (needLeft > 1 && needLeft <= roomLeft) ox += -needLeft;
          else {
            const roomUp = top - wr.top - pad;
            const needUp = bottom - r.top + 8;
            if (needUp > 1 && needUp <= roomUp) oy += -needUp;
            else {
              const roomDown = wr.bottom - bottom - pad;
              const needDown = r.bottom - top + 8;
              if (needDown > 1 && needDown <= roomDown) oy += needDown;
              else if (roomLeft > 1) ox += -Math.min(roomLeft, Math.max(0, needLeft));
            }
          }
        }
        // Clamp to the world so a scale/rounding overshoot cannot clip the edge.
        const nl = L0 + ox, nr = R0 + ox, nt = T0 + oy, nb = B0 + oy;
        if (nl < wr.left + pad) ox += (wr.left + pad) - nl;
        if (nr > wr.right - pad) ox += (wr.right - pad) - nr;
        if (nt < wr.top + pad) oy += (wr.top + pad) - nt;
        if (nb > wr.bottom - pad) oy += (wr.bottom - pad) - nb;
        if (!ox && !oy) break;
        dx += ox; dy += oy;
      }
      const ux = +(dx / sc).toFixed(1), uy = +(dy / sc).toFixed(1);
      if (ux !== b.ddx || b.ddx === undefined) { b.ddx = ux; b.beacon.style.setProperty("--dodge-x", ux.toFixed(1) + "px"); }
      if (uy !== b.ddy || b.ddy === undefined) { b.ddy = uy; b.beacon.style.setProperty("--dodge-y", uy.toFixed(1) + "px"); }
    }
  }
  function drawTrail(cam, me, qs) {
    const cv = QG.trail; if (!cv) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1), W = cam.W, H = cam.H;
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); cv.style.width = W + "px"; cv.style.height = H + "px"; QG.trailBlank = false; }
    const q = trackedQuest(qs);
    if (!q && QG.trailBlank) return; // perf/smooth-play: nothing tracked and already blank: skip the full-screen clear each frame
    const g = cv.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
    QG.trailBlank = !q; if (!q) return;
    const path = currentPath(q), col = color(q).base;
    // project with near-plane clipping (den > 40 => v1 < (PERSP-40)/s)
    const pts = path.pts.map((p) => proj(p.lat, p.lng, cam, me));
    const s = Math.sin(cam.p), c = Math.cos(cam.p), vmax = s > 0.01 ? (PERSP - 60) / s : Infinity;
    const toScreen = (u, v) => { const k = PERSP / (PERSP - v * s); return [cam.ps.x + u * k, cam.ps.y + v * c * k, k]; };
    const segs = [];
    for (let i = 0; i < pts.length - 1; i++) {
      let a = pts[i], b = pts[i + 1], ua = a.u1, va = a.v1, ub = b.u1, vb = b.v1;
      if (va > vmax && vb > vmax) continue;
      if (va > vmax) { const t = (vmax - va) / (vb - va); ua += (ub - ua) * t; va = vmax; }
      if (vb > vmax) { const t = (vmax - vb) / (va - vb); ub += (ua - ub) * t; vb = vmax; }
      segs.push([toScreen(ua, va), toScreen(ub, vb)]);
    }
    g.lineCap = "round"; g.lineJoin = "round";
    for (const pass of [0, 1]) {
      for (const [A, B] of segs) {
        const k = (A[2] + B[2]) / 2, w = Math.max(2, Math.min(pass ? 6 : 18, (pass ? 5 : 16) * Math.min(k, 1.4)));
        g.beginPath(); g.moveTo(A[0], A[1]); g.lineTo(B[0], B[1]);
        g.strokeStyle = pass ? "rgba(255,190,110,0.9)" : hexA(col, 0.38); g.lineWidth = w;
        g.setLineDash(pass ? [Math.max(2, 6 * Math.min(k, 1.4)), Math.max(4, 14 * Math.min(k, 1.4))] : []);
        g.stroke();
      }
    }
    g.setLineDash([]);
  }
  function hexA(hex, a) { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16 & 255},${n >> 8 & 255},${n & 255},${a})`; }
  function pickMiniHorde(e) {
    const list = QG.miniHordes || [], cv = QG.mini;
    if (!e || !cv || !list.length) return null;
    const box = cv.getBoundingClientRect();
    if (!box.width || !box.height) return null;
    const x = (e.clientX - box.left) * (cv.width / box.width), y = (e.clientY - box.top) * (cv.height / box.height);
    let best = null, bestD = 22;
    for (const h of list) {
      const d = Math.hypot(x - h.x, y - h.y);
      if (d <= bestD) { bestD = d; best = h.id; }
    }
    return best;
  }
  function drawMini(qs, cam) {
    const cv = QG.mini; if (!cv) return;
    const now = performance.now(); if (now - (QG.miniAt || 0) < 180) return; QG.miniAt = now;
    const g = cv.getContext("2d"), S = cv.width, R = S / 2, me = stand(), range = 600; // metres to the rim
    const rot = cam.b || 0; // same rotation as the ground plane: heading-up in the chase view
    const cosL = Math.cos(me.lat * Math.PI / 180);
    const xy = (p) => { const e = (p.lng - me.lng) * 111320 * cosL, n = (p.lat - me.lat) * 111320; const x = e * Math.cos(rot) - (-n) * Math.sin(rot), y = e * Math.sin(rot) + (-n) * Math.cos(rot); return [R + x / range * R, R + y / range * R]; };
    g.clearRect(0, 0, S, S);
    g.save(); g.beginPath(); g.arc(R, R, R - 2, 0, Math.PI * 2); g.clip();
    g.fillStyle = "rgba(14,11,16,0.86)"; g.fillRect(0, 0, S, S);
    let feats = []; try { feats = realmFeatures(); } catch (e) {}
    g.lineCap = "round";
    for (const f of feats) {
      if (f.t !== "r" || !f.c || f.c.length < 2) continue;
      const a = f.c[0]; if (Math.abs(a[0] - me.lat) > 0.012 && Math.abs(f.c[f.c.length - 1][0] - me.lat) > 0.012) continue;
      g.strokeStyle = f.k === "major" ? "rgba(201,162,74,0.75)" : f.k === "minor" ? "rgba(201,184,154,0.45)" : "rgba(155,149,168,0.3)";
      g.lineWidth = f.k === "major" ? 3 : f.k === "minor" ? 2 : 1;
      g.beginPath(); f.c.forEach((c2, j) => { const [x, y] = xy({ lat: c2[0], lng: c2[1] }); j ? g.lineTo(x, y) : g.moveTo(x, y); }); g.stroke();
    }
    const tq = trackedQuest(qs);
    if (tq && QG.path) { g.strokeStyle = hexA(color(tq).base, 0.95); g.lineWidth = 2.5; g.setLineDash([4, 4]); g.beginPath(); QG.path.pts.forEach((p, j) => { const [x, y] = xy(p); j ? g.lineTo(x, y) : g.moveTo(x, y); }); g.stroke(); g.setLineDash([]); }
    const hs = [];
    try {
      (typeof FIELD !== "undefined" && FIELD.hordes ? FIELD.hordes : []).forEach((h) => {
        if (!h || (typeof state !== "undefined" && state.claims && state.claims["horde-" + h.id])) return;
        let [x, y] = xy(h); const dx = x - R, dy = y - R, Lh = Math.hypot(dx, dy), maxH = R - 8;
        if (Lh > maxH) { x = R + dx / Lh * maxH; y = R + dy / Lh * maxH; }
        g.fillStyle = "#c42828"; g.strokeStyle = "rgba(0,0,0,0.8)"; g.lineWidth = 1.2;
        g.beginPath(); g.arc(x, y, 5.5, 0, Math.PI * 2); g.fill(); g.stroke();
        hs.push({ id: h.id, x, y });
      });
    } catch (err) {}
    QG.miniHordes = hs;
    qs.forEach((q, i) => {
      if (!q.spot) return; let [x, y] = xy(q.spot); const dx = x - R, dy = y - R, L = Math.hypot(dx, dy), max = R - 10;
      const out = L > max; if (out) { x = R + dx / L * max; y = R + dy / L * max; }
      const on = q.id === state.qgTracked, rr = on ? 8 : 6;
      g.fillStyle = color(q).base; g.strokeStyle = on ? "#fff4d6" : "rgba(0,0,0,0.8)"; g.lineWidth = on ? 2.5 : 1.5;
      g.beginPath(); if (out) { const a = Math.atan2(dy, dx); g.moveTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); g.lineTo(x + Math.cos(a + 2.4) * rr, y + Math.sin(a + 2.4) * rr); g.lineTo(x + Math.cos(a - 2.4) * rr, y + Math.sin(a - 2.4) * rr); g.closePath(); } else g.arc(x, y, rr, 0, Math.PI * 2);
      g.fill(); g.stroke();
      g.fillStyle = "#120d08"; g.font = "bold 9px sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; if (!out) g.fillText(String(i + 1), x, y + 0.5);
    });
    // player arrow (points along the travel heading; heading-up view => straight up when walking ahead)
    const mh = (geo.moveHeading || 0) * Math.PI / 180, ahead = xy(shift(me.lat, me.lng, Math.sin(mh) * 50, Math.cos(mh) * 50)), hd = Math.atan2(ahead[1] - R, ahead[0] - R) + Math.PI / 2;
    g.translate(R, R); g.rotate(hd); g.fillStyle = "#f6e7b2"; g.strokeStyle = "#000"; g.lineWidth = 1.5;
    g.beginPath(); g.moveTo(0, -9); g.lineTo(6, 7); g.lineTo(0, 3); g.lineTo(-6, 7); g.closePath(); g.fill(); g.stroke();
    g.restore();
    g.strokeStyle = "#c9a24a"; g.lineWidth = 2; g.beginPath(); g.arc(R, R, R - 2, 0, Math.PI * 2); g.stroke();
    const n = QG.el.querySelector(".qg-mini-n"); if (n) { const [nx, ny] = xy(shift(me.lat, me.lng, 0, range * 0.8)); if (!QG.miniWAt || now - QG.miniWAt > 1000) { QG.miniWAt = now; QG.miniW = QG.el.querySelector(".qg-mini").clientWidth; } const f = (QG.miniW || S) / S; /* perf/smooth-play: width read once a second, not a forced layout per draw */ n.style.left = (nx * f) + "px"; n.style.top = (ny * f) + "px"; }
  }

  // ---------- Install: after every app.js camera update ----------
  function install() {
    if (typeof applyCamera !== "function" || applyCamera.qg) return false;
    const base = applyCamera;
    applyCamera = function () { const r = base.apply(this, arguments); try { frame(false); } catch (e) { if (!QG.warned) { QG.warned = true; console.warn("quest guide:", e); } } return r; }; // eslint-disable-line no-global-assign
    applyCamera.qg = true;
    // quest board changes (record / set aside / new quest) outside the map: repaint on every app render too
    if (typeof render === "function" && !render.qg) { const r0 = render; render = function () { const r = r0.apply(this, arguments); try { if (QG.el) { frame(true); } } catch (e) {} return r; }; render.qg = true; } // eslint-disable-line no-global-assign
    setInterval(() => { try { if (!document.hidden && QG.el) frame(false); } catch (e) {} }, 1000); // reach checks / seal counts while the camera rests
    return true;
  }
  if (!install()) document.addEventListener("DOMContentLoaded", install);
  window.LCQuestGuide = { frame, track, place, route, graph, active, ensureSpots, progressOf, dodgeLabels, _: QG };
})();
