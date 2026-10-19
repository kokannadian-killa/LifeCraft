"""Cost of LifeCraftMap.randomWalkablePoint per call (ms), 300 seeded calls, no throttle. Run: rwp_cost.py web_root spot..."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / 'geo-harness'))
from harness import GeoGame, serve, SPOTS
from playwright.sync_api import sync_playwright
web = Path(sys.argv[1]); out = {}
with serve(web) as port, sync_playwright() as pw:
    br = pw.chromium.launch()
    for n in sys.argv[2:]:
        s = SPOTS[n]; g = GeoGame(port, s['lat'], s['lng'], web_root=web, browser=br); g.boot(); g.wait_data(90000)
        out[n] = g.page.evaluate("""(c) => { let a = 5; const r = () => (a = (a * 16807) % 2147483647) / 2147483647; const ts = [];
          for (const [lo, hi] of [[50, 600], [0, 120], [15, 35]]) { const t0 = performance.now(); for (let i = 0; i < 300; i++) LifeCraftMap.randomWalkablePoint(c, lo, hi, r); ts.push([lo + '-' + hi, +((performance.now() - t0) / 300).toFixed(3)]); }
          const t1 = performance.now(); for (let i = 0; i < 300; i++) LifeCraftMap.nearestRoad(c.lat + i * 1e-5, c.lng, 150); return { ms_per_call: Object.fromEntries(ts), nearestRoad_ms: +((performance.now() - t1) / 300).toFixed(3) }; }""", s)
        g.close(); print(n, out[n], flush=True)
    br.close()
print(json.dumps(out))
