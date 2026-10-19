"""Isolated repro of tests-e2e-map.py section 4 (realm overlay -> 3D) with telemetry.
Run: .venv/bin/python tools/diag/e2e_london.py <web_root> [--tags leeridge,london] [--heap MB] [--out name]
Serves web_root with python http.server (same as LC_URL runs: /api/osm 404s, /api/interpreter routed to the
overpass-<tag>.json fixture exactly like the test). Samples every 500 ms after setZoom(18): JS heap,
__lcGLStats(), gl3d.stats/full/failed, webglcontextlost events, console errors. Appends JSON lines to
tools/diag/e2e_london-<out>.jsonl as it goes so a crash keeps the data."""
import json, os, socket, subprocess, sys, time, re, urllib.parse as up
from pathlib import Path
from playwright.sync_api import sync_playwright
a = sys.argv[1:]; web = Path(a[0]).resolve()
opt = lambda k, d: a[a.index(k) + 1] if k in a else d
tags = opt('--tags', 'leeridge,london').split(','); heap = opt('--heap', None); name = opt('--out', 'run')
LOG = Path(__file__).parent / f'e2e_london-{name}.jsonl'; LOG.write_text('')
def log(**k): k['t'] = round(time.time(), 1); LOG.open('a').write(json.dumps(k) + '\n'); print(json.dumps(k)[:300], flush=True)
FIX = {k: json.load(open(web / f'fixtures/overpass-{k}.json')) for k in ('leeridge', 'london')}
def realm_route(r):
    body = up.unquote_plus(r.request.post_data or ''); m = re.search(r'\(([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+)\)', body)
    s, w, n, e = map(float, m.groups()); src = FIX['london' if s > 50 and w > -10 else 'leeridge']
    def inside(el):
        g = [q for q in (el.get('geometry') or [{'lat': el.get('lat'), 'lon': el.get('lon')}]) if q and q.get('lat') is not None]
        if not g: return False
        la = sum(q['lat'] for q in g) / len(g); lo = sum(q['lon'] for q in g) / len(g); return s <= la < n and w <= lo < e
    els = [el for el in src['elements'] if inside(el)]; log(ev='interpreter', bbox=[s, w, n, e], elements=len(els))
    r.fulfill(status=200, content_type='application/json', body=json.dumps({'elements': els}))
sk = socket.socket(); sk.bind(('', 0)); port = sk.getsockname()[1]; sk.close()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port)], cwd=web, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
PROBE = """() => { const o = { heapMB: performance.memory ? +(performance.memory.usedJSHeapSize / 2**20).toFixed(1) : null, lost: window.__lost || 0 };
  try { o.gls = window.__lcGLStats ? __lcGLStats() : null } catch (e) { o.gls = String(e) }
  try { o.full = gl3d.full; o.failed = gl3d.failed; o.stats = gl3d.stats && { houses: gl3d.stats.houses, roads: gl3d.stats.roads, trees: gl3d.stats.trees, draws: gl3d.stats.draws } } catch (e) {}
  try { o.cells = realm.cells.size; o.shown = realm.shown } catch (e) {}
  return o }"""
INIT = """window.__lost = 0; const _gc = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (t, ...r) {
  if (/webgl/.test(t) && !this.__h) { this.__h = 1; this.addEventListener('webglcontextlost', () => { window.__lost++; console.error('WEBGL CONTEXT LOST') }) } return _gc.call(this, t, ...r) };"""
try:
    with sync_playwright() as p:
        args = [f'--js-flags=--max-old-space-size={heap}'] if heap else []
        b = p.chromium.launch(args=args); log(ev='launch', args=args, tags=tags, web=str(web))
        for tag in tags:
            lat, lng = {'leeridge': (53.46739, -113.44159), 'london': (51.5115, -0.1250)}[tag]
            c = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, geolocation={'latitude': lat, 'longitude': lng}, permissions=['geolocation'])
            c.route('**/api/interpreter', realm_route); c.add_init_script(INIT)
            pg = c.new_page(); crashed = []
            pg.on('crash', lambda *_: crashed.append(1) or log(ev='CRASH', tag=tag))
            pg.on('console', lambda m: m.type == 'error' and log(ev='console', tag=tag, text=m.text[:200]))
            pg.on('pageerror', lambda e: log(ev='pageerror', tag=tag, text=str(e)[:200]))
            pg.on('requestfailed', lambda r: '/api/' in r.url and log(ev='reqfail', url=r.url[:120]))
            pg.on('response', lambda r: '/api/osm' in r.url and log(ev='osm', status=r.status, url=r.url[:100]))
            pg.goto(f'http://localhost:{port}/'); pg.wait_for_timeout(500)
            pg.fill('form.create input[name=name]', 'Ko'); pg.click('.class-card[data-id=Sorcerer]', force=True)
            pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(400)
            pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;sheetOpen(false)")
            pg.evaluate("if (typeof HORDE_CONFIG !== 'undefined') HORDE_CONFIG.triggerRange = -1")
            pg.wait_for_timeout(9000); log(ev='flat', tag=tag, **pg.evaluate(PROBE))
            pg.evaluate('setZoom(17)'); pg.wait_for_timeout(1500)
            pg.evaluate('setZoom(18)'); log(ev='zoom18', tag=tag)
            for i in range(180):
                if crashed: break
                try: s = pg.evaluate(PROBE)
                except Exception as e: log(ev='probe-fail', tag=tag, i=i, err=str(e)[:160]); break
                if i % 2 == 0 or s.get('full'): log(ev='sample', tag=tag, i=i, **s)
                if s.get('full') and s.get('stats'): log(ev='3D-OK', tag=tag); break
                pg.wait_for_timeout(500)
            try: c.close()
            except Exception: pass
        b.close()
finally:
    srv.kill()
