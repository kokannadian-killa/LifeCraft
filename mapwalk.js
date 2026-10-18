// window.LifeCraftMap.isWalkable(lat, lng): false inside a building footprint or a water area from the loaded
// OSM data (realm cells in app.js), true otherwise or when no data is loaded. Polygons are indexed by bbox
// and the index is rebuilt only when the realm data changes.
(function () {
  let idx = null, idxKey = "";
  function index() {
    if (typeof realm === "undefined") return [];
    const key = realm.ver + ":" + realm.cells.size;
    if (idx && key === idxKey) return idx;
    idx = []; idxKey = key;
    const seen = new Set();
    realm.cells.forEach((cell) => {
      if (!cell || cell.status !== "ok") return;
      for (const f of cell.feats) {
        if (f.syn || !(f.t === "b" || (f.t === "w" && f.k === "area")) || !f.c || f.c.length < 3) continue;
        const id = f.t + f.c[0].join() + f.c.length; if (seen.has(id)) continue; seen.add(id);
        let s = 90, n = -90, w = 180, e = -180;
        for (const p of f.c) { if (p[0] < s) s = p[0]; if (p[0] > n) n = p[0]; if (p[1] < w) w = p[1]; if (p[1] > e) e = p[1]; }
        idx.push({ s, n, w, e, c: f.c, t: f.t });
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
  function blockedBy(lat, lng) {
    for (const p of index()) if (lat >= p.s && lat <= p.n && lng >= p.w && lng <= p.e && inside(p.c, lat, lng)) return p.t === "b" ? "building" : "water";
    return null;
  }
  const M_LAT = 111320, mLng = (lat) => 111320 * Math.cos(lat * Math.PI / 180);
  function hasData() { return typeof realm !== "undefined" && [...realm.cells.values()].some((c) => c && c.status === "ok" && !c.synthetic); }
  // Uniform point in the ring [minM, maxM] around center that isWalkable; rejection sampling (60 tries).
  // Returns {lat, lng} or null. Without map data every point is walkable, so it simply returns a ring point.
  function randomWalkablePoint(center, minM, maxM, rnd) {
    const r = rnd || Math.random, lat0 = +center.lat, lng0 = +center.lng;
    minM = Math.max(0, +minM || 0); maxM = Math.max(minM + 1, +maxM || minM + 50);
    for (let i = 0; i < 60; i++) {
      const a = r() * Math.PI * 2, d = Math.sqrt(minM * minM + r() * (maxM * maxM - minM * minM));
      const p = { lat: lat0 + Math.sin(a) * d / M_LAT, lng: lng0 + Math.cos(a) * d / mLng(lat0) };
      if (api.isWalkable(p.lat, p.lng)) return p;
    }
    return null;
  }
  // Closest point on any road or path from the loaded OSM data: {lat, lng, meters, name, kind} or null.
  function nearestRoad(lat, lng, maxM) {
    if (typeof realm === "undefined") return null;
    const kx = mLng(lat), lim = maxM || 1500; let best = null;
    realm.cells.forEach((cell) => {
      if (!cell || cell.status !== "ok" || cell.synthetic) return;
      for (const f of cell.feats) {
        if (f.t !== "r" || !f.c) continue;
        for (let i = 0; i < f.c.length - 1; i++) {
          const ax = (f.c[i][1] - lng) * kx, ay = (f.c[i][0] - lat) * M_LAT, bx = (f.c[i + 1][1] - lng) * kx, by = (f.c[i + 1][0] - lat) * M_LAT;
          if (Math.min(ax, bx) > lim || Math.max(ax, bx) < -lim || Math.min(ay, by) > lim || Math.max(ay, by) < -lim) continue;
          const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy || 1e-9, t = Math.max(0, Math.min(1, -(ax * dx + ay * dy) / L2));
          const px = ax + t * dx, py = ay + t * dy, d = Math.hypot(px, py);
          if (d <= lim && (!best || d < best.meters)) best = { lat: lat + py / M_LAT, lng: lng + px / kx, meters: Math.round(d * 10) / 10, name: f.n || "", kind: f.k };
        }
      }
    });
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
      if (!cell || cell.status !== "ok" || cell.synthetic) return;
      for (const f of cell.feats) {
        const road = f.t === "r", park = f.t === "g";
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
    return out;
  }
  const api = window.LifeCraftMap = Object.assign(window.LifeCraftMap || {}, {
    randomWalkablePoint, nearestRoad, nearestPath: nearestRoad, edgePoints, syntheticCell, hasData,
    // A believable standing spot near (lat,lng): unchanged if walkable, else the sidewalk of the nearest road
    // (4.5 m from its centreline, on the side of the original point). Null when no change is needed/possible.
    believableSpot(lat, lng) {
      if (api.isWalkable(lat, lng)) return null;
      const r = nearestRoad(lat, lng, 120); if (!r) return null;
      const kx = mLng(lat), dx = (lng - r.lng) * kx, dy = (lat - r.lat) * M_LAT, d = Math.hypot(dx, dy) || 1;
      const o = r.kind === "path" ? 0.8 : 4.5;
      return { lat: r.lat + dy / d * o / M_LAT, lng: r.lng + dx / d * o / kx };
    },
    isWalkable(lat, lng) { if (!isFinite(lat) || !isFinite(lng)) return true; try { return !blockedBy(+lat, +lng); } catch { return true; } },
    blockedBy
  });
  Object.defineProperty(api, "dataReady", { get: hasData, configurable: true, enumerable: true });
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
  api.lingerCheck = lingerCheck; api.linger = linger;
  setInterval(() => { if (!document.hidden) lingerCheck(); }, 30000);
})();
