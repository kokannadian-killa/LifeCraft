"""LifeCraft geo test harness (Playwright, sync API).

- serve(root)            -> read-only static server for a checkout on a free port (context manager).
- GeoGame(port, lat, lng) -> browser context with faked geolocation; /api/osm is answered from fixtures
                             (fixtures/world, fixtures/cells raw Overpass JSON, else web/assets/osm compact {f}),
                             and direct Overpass mirrors are blocked so tests never hit the network.
- game.walk(points, speed=1.4, tick=1.0) replays a path via watchPosition updates (set_geolocation).
"""
import contextlib, gzip, functools, http.server, json, math, os, re, socket, threading, urllib.parse
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(os.environ.get('LC_ROOT') or Path(__file__).resolve().parents[2])  # /workspace/lifecraft (or the repo when committed)
FIXTURE_DIRS = [Path(p) for p in os.environ.get('LC_FIXTURE_DIRS', '').split(':') if p] or [ROOT / 'fixtures/world', ROOT / 'fixtures/cells']
SPOTS = json.loads((Path(__file__).parent / 'spots.json').read_text())
Z = 15
M_LAT = 111320.0

def meters(a, b):
    la = math.radians((a['lat'] + b['lat']) / 2)
    return math.hypot((a['lat'] - b['lat']) * M_LAT, (a['lng'] - b['lng']) * M_LAT * math.cos(la))

def cell_of(lat, lng):
    n = 2 ** Z; s = math.sin(math.radians(max(-85.05, min(85.05, lat))))
    return int((lng + 180) / 360 * n), int((0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n)

def interpolate(points, speed=1.4, tick=1.0):
    """Points [(lat,lng)|{lat,lng}] -> fixes every `tick` s at `speed` m/s along the polyline."""
    pts = [p if isinstance(p, dict) else {'lat': p[0], 'lng': p[1]} for p in points]
    out = [pts[0]]; step = speed * tick
    for a, b in zip(pts, pts[1:]):
        d = meters(a, b); k = max(1, round(d / step))
        out += [{'lat': a['lat'] + (b['lat'] - a['lat']) * i / k, 'lng': a['lng'] + (b['lng'] - a['lng']) * i / k} for i in range(1, k + 1)]
    return out

def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0)); return s.getsockname()[1]

class _RO(http.server.SimpleHTTPRequestHandler):
    def do_POST(self): self.send_error(405)
    do_PUT = do_DELETE = do_PATCH = do_POST
    def log_message(self, *a): pass

@contextlib.contextmanager
def serve(root=None, port=None):
    root = root or (ROOT / 'web' if (ROOT / 'web' / 'index.html').exists() else ROOT)
    port = port or free_port()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(_RO, directory=str(root)))
    t = threading.Thread(target=srv.serve_forever, daemon=True); t.start()
    try: yield port
    finally: srv.shutdown(); srv.server_close()

def fixture_body(cx, cy, web_root):
    name = f'{Z}_{cx}_{cy}.json'
    for d in FIXTURE_DIRS:
        if (d / name).exists(): return (d / name).read_text(), 'raw'
        if (d / (name + '.gz')).exists(): return gzip.decompress((d / (name + '.gz')).read_bytes()).decode(), 'raw'
    p = Path(web_root) / 'assets/osm' / name
    if p.exists(): return p.read_text(), 'compact'   # {"v":2,"cell":..,"f":[..]} also accepted by realmFetch
    return None, None

class GeoGame:
    def __init__(self, port, lat, lng, web_root=None, viewport=(390, 844), headless=True, browser=None):
        self.port, self.web_root = port, web_root or (ROOT / 'web' if (ROOT / 'web' / 'index.html').exists() else ROOT)
        self.served, self.missing, self.blocked, self.errors = [], [], [], []
        self._own = browser is None
        self._pw = sync_playwright().start() if self._own else None
        self.browser = self._pw.chromium.launch(headless=headless) if self._own else browser
        self.ctx = self.browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]}, is_mobile=True, has_touch=True,
                                            geolocation={'latitude': lat, 'longitude': lng, 'accuracy': 5}, permissions=['geolocation'])
        self.ctx.route('**/api/osm*', self._osm)
        self.ctx.route(re.compile(r'.*/api/interpreter.*'), self._block)
        self.page = self.ctx.new_page()
        self.page.on('pageerror', lambda e: self.errors.append(str(e)))

    def _block(self, route):
        self.blocked.append(route.request.url); route.abort()

    def _osm(self, route):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query)
        s, w, n, e = map(float, q['bbox'][0].split(','))
        cx, cy = cell_of((s + n) / 2, (w + e) / 2)
        body, kind = fixture_body(cx, cy, self.web_root)
        if body is None:
            self.missing.append((cx, cy))   # degraded => app falls back to bundled/synthetic (mirrors are blocked)
            return route.fulfill(status=200, content_type='application/json', body='{"f":[],"degraded":true}')
        self.served.append((cx, cy, kind))
        route.fulfill(status=200, content_type='application/json', body=body)

    def boot(self, name='Ko', cls='Sorcerer'):
        pg = self.page
        pg.goto(os.environ.get('LC_URL') or f'http://127.0.0.1:{self.port}/'); pg.wait_for_timeout(500)  # LC_URL: a deployed host (e2e_guard --url); OSM still from fixtures
        pg.fill('form.create input[name=name]', name); pg.click(f'.class-card[data-id={cls}]', force=True)
        pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(400)
        pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;sheetOpen(false)")
        pg.evaluate("if (typeof startGps==='function') startGps(); if (typeof HORDE_CONFIG!=='undefined') HORDE_CONFIG.triggerRange=-1")
        return self

    def set_position(self, lat, lng, accuracy=5):
        self.ctx.set_geolocation({'latitude': lat, 'longitude': lng, 'accuracy': accuracy})

    def walk(self, points, speed=1.4, tick=1.0, realtime=False):
        """Replay a path; each fix fires watchPosition. realtime=False waits ~100 ms per tick."""
        fixes = interpolate(points, speed, tick)
        for f in fixes:
            self.set_position(f['lat'], f['lng'])
            self.page.wait_for_timeout(tick * 1000 if realtime else 100)
        return fixes

    def stand(self): return self.page.evaluate('stand()')

    def wait_data(self, timeout=60000):
        self.page.wait_for_function('window.LifeCraftMap && LifeCraftMap.dataReady === true', timeout=timeout, polling=250)

    def close(self):
        with contextlib.suppress(Exception): self.ctx.close()
        if self._own:
            with contextlib.suppress(Exception): self.browser.close()
            self._pw.stop()
    def __enter__(self): return self
    def __exit__(self, *a): self.close()
