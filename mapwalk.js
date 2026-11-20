// window.LifeCraftMap.isWalkable(lat, lng): false inside a building footprint or a water area from the loaded
// OSM data (realm cells in app.js), true otherwise or when no data is loaded. Polygons are indexed by bbox
// and the index is rebuilt only when the realm data changes.
(function () {
  let idx = null, idxKey = "", grid = null, big = null;
  // r10 load pass: polygons are also bucketed on a ~110 m grid, so blockedBy tests only the few polygons around a point
  // instead of every footprint in the loaded cells (spawns call isWalkable hundreds of times per data event).
  const GLAT = 1000, GLNG = 600, BIG = 64; // buckets per degree; polygons spanning more buckets than BIG are always tested
  function index() {
    if (typeof realm === "undefined") return [];
    const key = realm.ver + ":" + realm.cells.size;
    if (idx && key === idxKey) return idx;
    idx = []; idxKey = key; grid = new Map(); big = [];
    const seen = new Set();
    realm.cells.forEach((cell) => {
      if (!cell || cell.status !== "ok") return;
      for (const f of cell.feats) {
        if (f.syn || !(f.t === "b" || f.t === "s" || (f.t === "w" && f.k === "area")) || !f.c || f.c.length < 3) continue;
        const id = f.t + f.c[0].join() + f.c.length; if (seen.has(id)) continue; seen.add(id);
        let s = 90, n = -90, w = 180, e = -180;
        for (const p of f.c) { if (p[0] < s) s = p[0]; if (p[0] > n) n = p[0]; if (p[1] < w) w = p[1]; if (p[1] > e) e = p[1]; }
        const i = idx.length; idx.push({ s, n, w, e, c: f.c, t: f.t });
        const y0 = Math.floor(s * GLAT), y1 = Math.floor(n * GLAT), x0 = Math.floor(w * GLNG), x1 = Math.floor(e * GLNG);
        if ((y1 - y0 + 1) * (x1 - x0 + 1) > BIG) { big.push(i); continue; }
        for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const k = y * 1e6 + x, b = grid.get(k); if (b) b.push(i); else grid.set(k, [i]); }
      }
    });
    return idx;
  }
  function inside(c, lat, lng) {
    let hit = false;
    for (let i = 0, j = c.length - 1; i < c.length; j = i++) {
      const a = c[i], b = c[j];
      if ((a[0] > lat) !== (b[0] > lat) && lng < (b[1] - a[1]) * (lat - a[0]) / (b[0] - a[0]) + a[1]) hit = !hit;
    }
    return hit;
  }
  function blockedBy(lat, lng) { // first hit in index order (same answer as a full scan)
    const I = index(); if (!I.length) return null;
    let hit = -1;
    const test = (list) => { if (list) for (const i of list) { if (hit >= 0 && i > hit) break; const p = I[i]; if (lat >= p.s && lat <= p.n && lng >= p.w && lng <= p.e && inside(p.c, lat, lng)) { hit = i; break; } } };
    test(grid.get(Math.floor(lat * GLAT) * 1e6 + Math.floor(lng * GLNG))); test(big);
    return hit < 0 ? null : I[hit].t === "b" || I[hit].t === "s" ? "building" : "water";
  }
  // r10: per-cell bounding box of its road / park features (cached on the cell, rebuilt if its feats change), so
  // nearestRoad / edgePoints skip whole cells that can't hold anything within their radius.
  function cellBox(cell) {
    if (cell._bb && cell._bb.f === cell.feats) return cell._bb;
    let s = 90, n = -90, w = 180, e = -180;
    for (const f of cell.feats) { if ((f.t !== "r" && f.t !== "g") || !f.c) continue; for (const p of f.c) { if (p[0] < s) s = p[0]; if (p[0] > n) n = p[0]; if (p[1] < w) w = p[1]; if (p[1] > e) e = p[1]; } }
    return (cell._bb = { f: cell.feats, s, n, w, e });
  }
  function cellFar(cell, lat, lng, kx, lim) {
    const b = cellBox(cell); if (b.s > b.n) return true; // no roads / parks at all
    const dy = Math.max(0, b.s - lat, lat - b.n) * M_LAT, dx = Math.max(0, b.w - lng, lng - b.e) * kx;
    return dx > lim + 1 || dy > lim + 1;
  }
  const M_LAT = 111320, mLng = (lat) => 111320 * Math.cos(lat * Math.PI / 180);
  // ---- prairie survey-grid roads (same grid as rural3d.js prairie fill): where OSM is sparse (fewer than 14 real
  // buildings/roads within 450 m), gravel range roads run N-S every mile and township roads E-W every two miles.
  // They count as roads for nearestRoad / nearestPath / edgePoints and randomWalkablePoint's on-road bias.
  const MILE = 1609.34, gridKx = (lat) => 111320 * Math.cos((Math.floor(lat * 2) / 2 + 0.25) * Math.PI / 180); // 0.5 deg bands: stable grid
  const sparseC = new Map();
  function sparseAt(lat, lng) {
    if (typeof realm === "undefined") return false;
    const key = Math.round(lat * 200) + "," + Math.round(lng * 120) + ":" + realm.ver; if (sparseC.has(key)) return sparseC.get(key);
    let n = 0; const kx = mLng(lat);
    for (const cell of realm.cells.values()) { if (!cell || cell.status !== "ok" || cell.synthetic) continue;
      for (const f of cell.feats) { if (f.syn || (f.t !== "b" && f.t !== "r") || !f.c) continue; const c = f.c[0]; if (Math.abs((c[0] - lat) * M_LAT) < 450 && Math.abs((c[1] - lng) * kx) < 450 && ++n >= 14) break; } if (n >= 14) break; }
    const out = n < 14 && hasData(); if (sparseC.size > 400) sparseC.clear(); sparseC.set(key, out); return out;
  }
  function gridRoad(lat, lng) { // nearest synthetic road point {lat, lng, meters, name}
    const dLat = MILE / M_LAT, dLng = MILE / gridKx(lat), kx = mLng(lat);
    const ix = Math.round(lng / dLng), iy = 2 * Math.round(lat / dLat / 2);
    const dr = Math.abs(lng - ix * dLng) * kx, dt = Math.abs(lat - iy * dLat) * M_LAT;
    return dr <= dt ? { lat, lng: ix * dLng, meters: Math.round(dr * 10) / 10, name: "Range Road " + (((ix % 100) + 100) % 100 + 100), kind: "minor", syn: 1 }
      : { lat: iy * dLat, lng, meters: Math.round(dt * 10) / 10, name: "Township Road " + (((iy % 100) + 100) % 100 + 500), kind: "minor", syn: 1 };
  }
  // Scare level lives in "lifecraft.scares" (hauntloot.js's key); migrate the old "lc.scareLevel" once at load.
  try { const o = localStorage.getItem("lc.scareLevel"); if (o != null) { if (localStorage.getItem("lifecraft.scares") == null) localStorage.setItem("lifecraft.scares", String(Math.max(0, Math.min(3, +o | 0)))); localStorage.removeItem("lc.scareLevel"); } } catch {}
  function hasData() { return typeof realm !== "undefined" && [...realm.cells.values()].some((c) => c && c.status === "ok" && !c.synthetic); }
  // Coverage of the spawn radius: every z15 cell overlapping a SPAWN_R box around the player must be resolved
  // (real data, or a placeholder whose fetch already failed) before dataReady turns true.
  const SPAWN_R = 650;
  function coverage(lat, lng, radiusM) {
    const out = { need: 0, real: 0, synthetic: 0, loading: 0, cells: [] };
    if (typeof realm === "undefined" || typeof realmCellOf !== "function") return out;
    if (lat == null) { const p = typeof stand === "function" ? stand() : null; if (!p) return out; lat = p.lat; lng = p.lng; }
    const r = radiusM || SPAWN_R, dLat = r / M_LAT, dLng = r / mLng(lat);
    const [x0, y0] = realmCellOf(lat + dLat, lng - dLng), [x1, y1] = realmCellOf(lat - dLat, lng + dLng);
    for (let x = Math.min(x0, x1); x <= Math.max(x0, x1); x++) for (let y = Math.min(y0, y1); y <= Math.max(y0, y1); y++) {
      const k = x + "/" + y, c = realm.cells.get(k) || (typeof realmLoadCell === "function" ? realmLoadCell(k) : null);
      out.need++; out.cells.push(k);
      if (c && c.status === "ok" && !c.synthetic) out.real++;
      else if (c && c.synthetic) out.synthetic++; // fetch already failed once: placeholder, retried with backoff
      else out.loading++;
    }
    out.ready = out.need > 0 && out.loading === 0 && out.real > 0;
    return out;
  }
  function covered() { return coverage().ready === true; }
  // Uniform point in the ring [minM, maxM] around center that isWalkable; rejection sampling (60 tries).
  // Returns {lat, lng} or null. Without map data every point is walkable, so it simply returns a ring point.
  function randomWalkablePoint(center, minM, maxM, rnd) {
    // No data yet: never guess (callers retry on lifecraft:mapdata). Remote areas whose fetches all failed still
    // resolve once coverage settles (placeholder ground), so spawns never wait forever.
    if (!hasData() && !(coverage(center.lat, center.lng).need && !coverage(center.lat, center.lng).loading)) return null;
    const r = rnd || Math.random, lat0 = +center.lat, lng0 = +center.lng;
    minM = Math.max(0, +minM || 0); maxM = Math.max(minM + 1, +maxM || minM + 50);
    // Sparse rural / northern ground: widen the ring (x1, x2, x4), then snap to the nearest road or path.
    for (const k of [1, 2, 4]) {
      const lo = minM, hi = Math.min(maxM * k, 5000); let fallback = null;
      for (let i = 0; i < 60; i++) {
        const a = r() * Math.PI * 2, d = Math.sqrt(lo * lo + r() * (hi * hi - lo * lo));
        const p = { lat: lat0 + Math.sin(a) * d / M_LAT, lng: lng0 + Math.cos(a) * d / mLng(lat0) };
        if (!api.isWalkable(p.lat, p.lng) || nearestRoad(p.lat, p.lng, 8, { lanes: true })) continue; // never a raw point on motorway lanes (TaskBot 5cb03c2f)
        const sparse = sparseAt(p.lat, p.lng);
        if (r() < (sparse ? 0.9 : 0.72)) { // on-road bias (players walk roads; rural = city, so higher where roads are sparse): snap as far as the ring allows (cap 900 m), never onto motorway lanes
          // long snaps (> half the ring) only half the time: a road clipping the ring edge would pile every spawn onto one short chord
          const rd = nearestRoad(p.lat, p.lng, Math.min(900, hi), { foot: true });
          if (rd) { const dd = Math.hypot((rd.lat - lat0) * M_LAT, (rd.lng - lng0) * mLng(lat0)); if (dd >= lo && dd <= hi && api.isWalkable(rd.lat, rd.lng) && (rd.meters <= hi * 0.5 || r() < 0.5)) { const q = { lat: rd.lat, lng: rd.lng, onRoad: true }; if (k > 1) q.widened = k; return q; } }
          if (rd && rd.meters > hi * 0.5) { if (k > 1) p.widened = k; return p; } // far road declined: keep this raw point
          if (!fallback) fallback = p; continue; // snap failed: resample; the off-road point is only the last resort
        }
        if (k > 1) p.widened = k; return p;
      }
      if (fallback) { if (k > 1) fallback.widened = k; return fallback; }
    }
    const road = nearestRoad(lat0, lng0, 5000, { foot: true });
    if (road) return { lat: road.lat, lng: road.lng, snapped: true };
    return null;
  }
  // Closest point on any road or path from the loaded OSM data: {lat, lng, meters, name, kind} or null.
  function nearestRoad(lat, lng, maxM, opt) { // opt.foot: walkers (spawns, standing spots) skip motorway lanes (f.mw)
    const foot = !!(opt && opt.foot), lanes = !!(opt && opt.lanes); // lanes: only motorway lanes
    if (typeof realm === "undefined") return null;
    const kx = mLng(lat), lim = maxM || 1500; let best = null;
    realm.cells.forEach((cell) => {
      if (!cell || cell.status !== "ok" || cell.synthetic || cellFar(cell, lat, lng, kx, lim)) return;
      for (const f of cell.feats) {
        if (f.t !== "r" || !f.c || (foot && f.mw) || (lanes && !f.mw)) continue;
        for (let i = 0; i < f.c.length - 1; i++) {
          const ax = (f.c[i][1] - lng) * kx, ay = (f.c[i][0] - lat) * M_LAT, bx = (f.c[i + 1][1] - lng) * kx, by = (f.c[i + 1][0] - lat) * M_LAT;
          if (Math.min(ax, bx) > lim || Math.max(ax, bx) < -lim || Math.min(ay, by) > lim || Math.max(ay, by) < -lim) continue;
          const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy || 1e-9, t = Math.max(0, Math.min(1, -(ax * dx + ay * dy) / L2));
          const px = ax + t * dx, py = ay + t * dy, d = Math.hypot(px, py);
          if (d <= lim && (!best || d < best.meters)) best = { lat: lat + py / M_LAT, lng: lng + px / kx, meters: Math.round(d * 10) / 10, name: f.n || "", kind: f.k };
        }
      }
    });
    if (!lanes && sparseAt(lat, lng)) { const g = gridRoad(lat, lng); if (g.meters <= lim && (!best || g.meters < best.meters)) best = g; }
    return best;
  }
  // Deterministic placeholder village for a z15 cell when no real data could be loaded (3D view only):
  // a street grid every 96 m with modest houses along it. Features carry syn:1.
  function syntheticCell(cx, cy) {
    const box = typeof realmCellBox === "function" ? realmCellBox(cx, cy) : null; if (!box) return [];
    let seed = (cx * 73856093) ^ (cy * 19349663); const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
    const lat0 = box.s, lng0 = box.w, ky = 1 / M_LAT, kx = 1 / mLng(lat0);
    const W = (box.e - box.w) / kx, H = (box.n - box.s) / ky, out = [], B = 96;
    const ll = (x, y) => [Math.round((lat0 + y * ky) * 1e5) / 1e5, Math.round((lng0 + x * kx) * 1e5) / 1e5];
    for (let x = B / 2; x < W; x += B) out.push({ t: "r", k: "minor", n: "", syn: 1, c: [ll(x, 0), ll(x, H)] });
    for (let y = B / 2; y < H; y += B) out.push({ t: "r", k: "minor", n: "", syn: 1, c: [ll(0, y), ll(W, y)] });
    for (let bx = B / 2; bx < W - B; bx += B) for (let by = B / 2; by < H - B; by += B) {
      if (rnd() < 0.18) { out.push({ t: "g", k: "park", n: "", syn: 1, c: [ll(bx + 8, by + 8), ll(bx + B - 8, by + 8), ll(bx + B - 8, by + B - 8), ll(bx + 8, by + B - 8), ll(bx + 8, by + 8)] }); continue; }
      for (let i = 0; i < 4; i++) for (const side of [0, 1]) {
        if (rnd() < 0.2) continue;
        const w = 10 + rnd() * 4, d = 9 + rnd() * 3, x = bx + 10 + i * 20 + rnd() * 3, y = side ? by + B - 12 - d : by + 12;
        out.push({ t: "b", k: "", h: 0, n: "", syn: 1, c: [ll(x, y), ll(x + w, y), ll(x + w, y + d), ll(x, y + d), ll(x, y)] });
      }
    }
    return out;
  }
  // Walkable points along road sidewalks (4.5 m off the centreline, both sides; on the line for paths) and park
  // edges within radiusM of (lat,lng), spaced ~stepM apart. [{lat, lng, kind: "road"|"path"|"park"}], real data only.
  function edgePoints(lat, lng, radiusM, stepM) {
    if (typeof realm === "undefined") return [];
    const R = +radiusM || 150, step = Math.max(3, +stepM || 10), kx = mLng(lat), out = [], seen = new Set();
    const add = (x, y, kind) => {
      if (x * x + y * y > R * R) return;
      const k = Math.round(x / 3) + "," + Math.round(y / 3); if (seen.has(k)) return; seen.add(k);
      const p = { lat: lat + y / M_LAT, lng: lng + x / kx, kind };
      if (api.isWalkable(p.lat, p.lng)) out.push(p);
    };
    realm.cells.forEach((cell) => {
      if (!cell || cell.status !== "ok" || cell.synthetic || cellFar(cell, lat, lng, kx, R)) return;
      for (const f of cell.feats) {
        const road = f.t === "r" && !f.mw, park = f.t === "g"; // never the QEII lanes
        if ((!road && !park) || !f.c) continue;
        for (let i = 0; i < f.c.length - 1; i++) {
          const ax = (f.c[i][1] - lng) * kx, ay = (f.c[i][0] - lat) * M_LAT, bx = (f.c[i + 1][1] - lng) * kx, by = (f.c[i + 1][0] - lat) * M_LAT;
          if (Math.min(ax, bx) > R || Math.max(ax, bx) < -R || Math.min(ay, by) > R || Math.max(ay, by) < -R) continue;
          const L = Math.hypot(bx - ax, by - ay); if (L < 0.5) continue;
          const nx = -(by - ay) / L, ny = (bx - ax) / L, o = road ? (f.k === "path" ? 0 : 4.5) : 0;
          const kind = road ? (f.k === "path" ? "path" : "road") : "park";
          for (let t = 0; t <= L; t += step) {
            const x = ax + (bx - ax) * t / L, y = ay + (by - ay) * t / L;
            if (o) { add(x + nx * o, y + ny * o, kind); add(x - nx * o, y - ny * o, kind); } else add(x, y, kind);
          }
        }
      }
    });
    if (sparseAt(lat, lng)) { // survey-grid roads: both verges every step
      const dLat = MILE / M_LAT, dLng = MILE / gridKx(lat);
      for (let ix = Math.floor((lng - R / kx) / dLng); ix <= Math.ceil((lng + R / kx) / dLng); ix++) { const x = (ix * dLng - lng) * kx; for (let y = -R; y <= R; y += step) { add(x + 4, y, "road"); add(x - 4, y, "road"); } }
      for (let iy = Math.floor((lat - R / M_LAT) / dLat); iy <= Math.ceil((lat + R / M_LAT) / dLat); iy++) { if (iy % 2) continue; const y = (iy * dLat - lat) * M_LAT; for (let x = -R; x <= R; x += step) { add(x, y + 4, "road"); add(x, y - 4, "road"); } }
    }
    return out;
  }
  const api = window.LifeCraftMap = Object.assign(window.LifeCraftMap || {}, {
    randomWalkablePoint, nearestRoad, nearestPath: nearestRoad, edgePoints, syntheticCell, hasData: covered,
    // A believable standing spot near (lat,lng): unchanged if walkable, else the sidewalk of the nearest road
    // (4.5 m from its centreline, on the side of the original point). Null when no change is needed/possible.
    believableSpot(lat, lng) {
      if (api.isWalkable(lat, lng)) return null;
      const r = nearestRoad(lat, lng, 120, { foot: true }); if (!r) return null;
      const kx = mLng(lat), dx = (lng - r.lng) * kx, dy = (lat - r.lat) * M_LAT, d = Math.hypot(dx, dy) || 1;
      const o = r.kind === "path" ? 0.8 : 4.5;
      return { lat: r.lat + dy / d * o / M_LAT, lng: r.lng + dx / d * o / kx };
    },
    isWalkable(lat, lng) { if (!isFinite(lat) || !isFinite(lng)) return true; try { return !blockedBy(+lat, +lng); } catch { return true; } },
    blockedBy
  });
  Object.defineProperty(api, "dataReady", { get: covered, configurable: true, enumerable: true });
  api.coverage = coverage; api.anyData = hasData; api.SPAWN_R = SPAWN_R;
  // Place lore: when the player lingers (stays within LINGER_M for LINGER_MS) the map reports the spot once to
  // LifeCraftStory.placeVisit({lat, lng, tags, name}); it reports again only after leaving and lingering elsewhere.
  const LINGER_M = 40, LINGER_MS = 5 * 60 * 1000;
  const linger = { at: null, since: 0, sent: false };
  function lingerCheck(nowMs) {
    try {
      if (typeof stand !== "function" || !window.LifeCraftStory || typeof LifeCraftStory.placeVisit !== "function") return null;
      const p = stand(), t = nowMs || Date.now(); if (!p || !isFinite(p.lat)) return null;
      const far = !linger.at || Math.hypot((p.lat - linger.at.lat) * M_LAT, (p.lng - linger.at.lng) * mLng(p.lat)) > LINGER_M;
      if (far) { linger.at = { lat: p.lat, lng: p.lng }; linger.since = t; linger.sent = false; return null; }
      if (linger.sent || t - linger.since < LINGER_MS) return null;
      linger.sent = true;
      const r = nearestRoad(p.lat, p.lng, 80), tags = {};
      if (r) { tags.highway = r.kind || "road"; }
      return LifeCraftStory.placeVisit({ lat: p.lat, lng: p.lng, tags }); // story picks the nearest park/landuse feature (and its name) itself
    } catch { return null; }
  }

  // ---------- world props for the 3D map (render-side; spawn/reward rules live in app.js) ----------
  // Ravens: deterministic per z16 tile (seeded by tile coords) so nearby players see the same birds.
  const RAVEN_Z = 17; // ~180-300 m tiles: a few birds always near the player
  function tileRng(x, y, salt) { let a = (Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(salt || 1, 83492791)) >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function tileOf(lat, lng, z) { const n = 2 ** z, s = Math.sin(lat * Math.PI / 180); return [Math.floor((lng + 180) / 360 * n), Math.floor((0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * n)]; }
  function tileBox(x, y, z) { const n = 2 ** z, un = (yy) => 180 / Math.PI * Math.atan(Math.sinh(Math.PI - 2 * Math.PI * yy / n)); return { w: x / n * 360 - 180, e: (x + 1) / n * 360 - 180, n: un(y), s: un(y + 1) }; }
  function ravensNear(lat, lng, radiusM) {
    const R = radiusM || 300, [tx, ty] = tileOf(lat, lng, RAVEN_Z), out = [];
    for (let dx = -3; dx <= 3; dx++) for (let dy = -3; dy <= 3; dy++) {
      const x = tx + dx, y = ty + dy, rnd = tileRng(x, y, 7), b = tileBox(x, y, RAVEN_Z);
      if (rnd() > 0.7) continue;
      let pick = null;
      for (let i = 0; i < 8 && !pick; i++) { const p = { lat: b.s + rnd() * (b.n - b.s), lng: b.w + rnd() * (b.e - b.w) }; if (api.isWalkable(p.lat, p.lng)) pick = p; }
      if (!pick) continue;
      if (Math.hypot((pick.lat - lat) * M_LAT, (pick.lng - lng) * mLng(lat)) > R) continue;
      out.push({ id: `rv-${RAVEN_Z}-${x}-${y}`, lat: pick.lat, lng: pick.lng });
    }
    return out;
  }
  function crumbQuestId() {
    try { const q = (state.quests || []).find((x) => x.status === "active" && /crumb/i.test(x.title || "") && /raven/i.test(x.title || "")); return q ? q.id : null; } catch { return null; }
  }
  // Default prop provider for the 3D layer. Replace LifeCraftMap.mapProps to feed other lists; shape:
  // { chests:[{id,lat,lng,rarity}], caches:[{id,lat,lng}], hordes:[{id,kind,lat,lng,count,level}], ravens:[{id,lat,lng}] }
  function mapProps() {
    const F = typeof FIELD !== "undefined" ? FIELD : {}, claims = (typeof state !== "undefined" && state.claims) || {};
    const me = typeof stand === "function" ? stand() : null;
    return {
      chests: (F.caches || []).filter((c) => !claims["field-" + c.id] && !c.opened).map((c) => ({ id: c.id, lat: c.lat, lng: c.lng, rarity: c.rarity || "common" })),
      caches: (F.lootCaches || F.loot || []).filter((c) => !c.opened && !claims["cache-" + c.id]).map((c) => ({ id: c.id, lat: c.lat, lng: c.lng, rarity: c.rarity })),
      hordes: (F.hordes || []).map((h) => ({ id: h.id, kind: h.kind || h.id, lat: h.lat, lng: h.lng, count: h.count, level: h.level })),
      ravens: me ? ravensNear(me.lat, me.lng, 220) : []
    };
  }
  // 3D world FX API (worldfx.js, loaded with the close view). Calls made before it loads are forwarded once ready.
  const fx = () => window.__lcFxApi || null;
  function ensure3d() { try { if (!fx() && typeof setZoom === "function" && typeof world !== "undefined" && world.zoom < 18) setZoom(19); } catch {} }
  const stageProxy = {};
  ["hit", "lunge", "recoil", "injured", "victory", "death"].forEach((k) => { stageProxy[k] = (...a) => { const f = fx(); if (f && f.stage) return f.stage[k](...a); }; });
  Object.defineProperty(stageProxy, "active", { get: () => !!(fx() && fx().staged()) });
  function stageBattle(opts) {
    ensure3d();
    const go = () => { const f = fx(); if (!f) return false; const o = Object.assign({}, opts || {}); if (!o.heroSrc && typeof charArt === "function" && typeof state !== "undefined") try { o.heroSrc = charArt(state.className, state.level, state.gender); } catch {} f.stageBattle(o); document.getElementById("world") && document.getElementById("world").classList.add("staging"); return true; };
    if (!go()) { let n = 0; const iv = setInterval(() => { if (go() || ++n > 40) clearInterval(iv); }, 150); }
    return stageProxy;
  }
  function endStage() { const f = fx(); if (f) f.endStage(); const w = document.getElementById("world"); if (w) w.classList.remove("staging"); }
  Object.assign(api, {
    ravensNear, mapProps, crumbQuestId, tileOf,
    stageBattle, endStage, stage: stageProxy,
    // haunts (haunts.js, loaded with the 3D view). setScareLevel works before that: the level is stored.
    setScareLevel: (n) => { const h = window.__lcHauntApi; if (h) return h.setScareLevel(n); const v = Math.max(0, Math.min(3, Math.round(+n) || 0)); try { localStorage.removeItem("lc.scareLevel"); localStorage.setItem("lifecraft.scares", String(v)); } catch {} return v; },
    scareLevel: () => { const h = window.__lcHauntApi; if (h) return h.scareLevel(); try { const o = localStorage.getItem("lc.scareLevel"); if (o != null) { if (localStorage.getItem("lifecraft.scares") == null) localStorage.setItem("lifecraft.scares", o); localStorage.removeItem("lc.scareLevel"); } const v = localStorage.getItem("lifecraft.scares"); return v == null ? 2 : +v; } catch { return 2; } },
    debugHaunt: (type) => { const h = window.__lcHauntApi; return h ? h.debugHaunt(type) : { error: "3D view not loaded" }; },
    claimHaunt: (id) => !!(window.__lcHauntApi && __lcHauntApi.claim(id, "tap")),
    hauntState: () => window.__lcHauntApi && __lcHauntApi.state(),
    hauntTypes: () => window.__lcHauntApi ? __lcHauntApi.HAUNT_TYPES.slice() : [],
    spriteDemo: (on) => fx() && fx().spriteDemo(on),
    openChest: (id) => !!(fx() && fx().openById(id)),
    feedRaven: (id) => !!(fx() && fx().feedRaven(id)),
    scoutRaven: (id) => !!(fx() && fx().scoutRaven(id)),
    revealCaches: (ids) => fx() && fx().revealCaches(ids),
    fxState: () => fx() && fx().state()
  });
  api.lingerCheck = lingerCheck; api.linger = linger;
  setInterval(() => { if (!document.hidden) lingerCheck(); }, 30000);
})();
