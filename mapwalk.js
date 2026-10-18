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
        if (!(f.t === "b" || (f.t === "w" && f.k === "area")) || !f.c || f.c.length < 3) continue;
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
  window.LifeCraftMap = Object.assign(window.LifeCraftMap || {}, {
    isWalkable(lat, lng) { if (!isFinite(lat) || !isFinite(lng)) return true; try { return !blockedBy(+lat, +lng); } catch { return true; } },
    blockedBy
  });
})();
