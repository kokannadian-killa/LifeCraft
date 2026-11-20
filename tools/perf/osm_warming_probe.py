"""r11: /api/osm proxy warm-up that never finishes (dev3 report: ~2 min map data, London never loads).
Serves ROOT, routes /api/osm to an always-"warming" answer after HOLD s (the worker holds RESPOND = 25 s; scaled down so
the run is short) and the public Overpass mirrors to the raw fixtures (fixtures/world, per z15 cell). Reports when the
spawn-radius cells are all real (not synthetic placeholders) and when LifeCraftMap.dataReady turns true.
Usage: python3 osm_warming_probe.py ROOT [--spot london] [--hold 6] [--limit 150] [--mode warming|empty|ok] [--at lat,lng]"""
import sys, json, re, math, time, argparse
sys.path.insert(0, '/workspace/lifecraft/web-mapbot2/tools/perf'); sys.path.insert(0, '/workspace/lifecraft/tools/geo-harness')
_argv = sys.argv[:]; sys.argv = sys.argv[:1]
import loadprofile as lp, harness
sys.argv = _argv
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser(); ap.add_argument('root'); ap.add_argument('--spot', default='london'); ap.add_argument('--hold', type=float, default=6)
ap.add_argument('--limit', type=int, default=150); ap.add_argument('--mode', default='warming'); ap.add_argument('--at', default='', help='lat,lng instead of a named spot (r12: rural bundle check)'); a = ap.parse_args()
def cell_of(lat, lng, z=15):
    n = 2 ** z; x = int((lng + 180) / 360 * n); r = math.radians(lat); y = int((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * n); return x, y
C = {'proxy': 0, 'mirror': 0, 'mirror_hit': 0}
# fake proxy + mirrors on a threaded server (Playwright's sync route handlers run on one thread: sleeping in them
# serialised every request); the routes only redirect there.
import http.server, threading, urllib.parse
class FH(http.server.BaseHTTPRequestHandler):
    def log_message(self, *x): pass
    def send(self, code, body, extra=None):
        b = body.encode(); self.send_response(code); self.send_header('Content-Type', 'application/json'); self.send_header('Access-Control-Allow-Origin', '*')
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self):
        self.send_response(204); self.send_header('Access-Control-Allow-Origin', '*'); self.send_header('Access-Control-Allow-Headers', '*'); self.send_header('Access-Control-Allow-Methods', 'GET,POST'); self.end_headers()
    def do_GET(self):  # /api/osm?bbox=
        C['proxy'] += 1
        if a.mode == 'ok':
            s_, w, n, e = map(float, re.search(r'bbox=([^&]+)', self.path).group(1).split(','))
            body, _ = harness.fixture_body(*cell_of((s_ + n) / 2, (w + e) / 2), a.root); time.sleep(0.3); return self.send(200, body or '{"elements":[]}')
        time.sleep(a.hold)
        self.send(200, json.dumps({'v': 2, 'f': [], 'degraded': True, **({'warming': True, 'retry': 20} if a.mode == 'warming' else {})}), {'Retry-After': '20'})
    def do_POST(self):  # mirror
        C['mirror'] += 1
        q = urllib.parse.unquote_plus(self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode()[5:])
        m = re.search(r'\(([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+)\)', q); body = None
        if m: s_, w, n, e = map(float, m.groups()); body, _ = harness.fixture_body(*cell_of((s_ + n) / 2, (w + e) / 2), a.root)
        if body: C['mirror_hit'] += 1; time.sleep(1.0); return self.send(200, body)
        self.send(504, '')
fsrv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), FH); fsrv.daemon_threads = True; threading.Thread(target=fsrv.serve_forever, daemon=True).start()
FP = fsrv.server_address[1]
def osm(route): route.continue_(url=f'http://127.0.0.1:{FP}/api/osm?' + route.request.url.split('?', 1)[1])
def mirror(route):  # https: answered inline, no delay (a sleep here would block every other route)
    C['mirror'] += 1
    q = urllib.parse.unquote_plus((route.request.post_data or '')[5:])
    m = re.search(r'\(([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+)\)', q); body = None
    if m: s_, w, n, e = map(float, m.groups()); body, _ = harness.fixture_body(*cell_of((s_ + n) / 2, (w + e) / 2), a.root)
    if body: C['mirror_hit'] += 1; return route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=body)
    route.fulfill(status=504, body='')
srv = lp.make_server(a.root); port = srv.server_address[1]; S = dict(zip(('lat', 'lng'), map(float, a.at.split(',')))) if a.at else harness.SPOTS[a.spot]
with sync_playwright() as p:
    b = p.chromium.launch(args=['--disable-dev-shm-usage', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    st = lp.strip_cells(lp.seed_state(b, port, 'lee_ridge'))
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, geolocation={'latitude': S['lat'], 'longitude': S['lng'], 'accuracy': 5}, permissions=['geolocation'], storage_state=st)
    ctx.route(re.compile(r'.*/api/osm.*'), osm); ctx.route(re.compile(r'https://overpass[^/]*/api/interpreter.*'), mirror)
    pg = ctx.new_page(); t0 = time.time(); pg.goto(f'http://127.0.0.1:{port}/')
    ready = allreal = None; last = None; last_r = None
    while time.time() - t0 < a.limit:
        r = pg.evaluate("""() => { const cov = window.LifeCraftMap && LifeCraftMap.coverage ? LifeCraftMap.coverage() : null; let real = 0, syn = 0, n = 0;
          for (const k of (cov && cov.cells) || []) { const c = realm.cells.get(k); n++; if (c && c.status === 'ok' && !c.synthetic) real++; else if (c && c.synthetic) syn++; }
          return { n, real, syn, ready: !!(window.LifeCraftMap && LifeCraftMap.dataReady), src: realm.source || '', inflight: realm.inflight || 0 }; }""")
        t = round(time.time() - t0, 1); last_r = r
        if r['ready'] and ready is None: ready = t
        if r['n'] and r['real'] == r['n'] and allreal is None: allreal = t
        if (r['real'], r['syn']) != last: print(t, json.dumps(r)); last = (r['real'], r['syn'])
        if allreal is not None: break
        time.sleep(0.5)
    res = {'root': a.root, 'spot': a.at or a.spot, 'cells': (last_r or {}).get('n'), 'src': (last_r or {}).get('src'), 'mode': a.mode, 'hold_s': a.hold, 'dataReady_s': ready, 'all_real_s': allreal, 'limit_s': a.limit, **C}
    print('RESULT', json.dumps(res)); b.close()
