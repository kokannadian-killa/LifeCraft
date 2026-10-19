"""LifeCraft phone performance benchmark.
Usage (from /workspace/lifecraft): .venv/bin/python tools/perf/bench.py [--root web] [--label web] [--idle 20] [--walk 60] [--spots lee_ridge,edm_downtown] [--no-throttle]
Emulates Pixel 7 (412x915, DPR 2.6, mobile/touch), 4x CPU throttle and Fast 3G via CDP, spoofs GPS, zooms to the 3D chase view,
measures 20 s idle + 60 s walk replay at 1.4 m/s, writes tools/perf/results/<label>-<ts>.json and .md."""
import argparse, json, math, os, statistics, subprocess, sys, threading, time
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'geo-harness'))
from harness import GeoGame, serve, SPOTS, ROOT, interpolate, meters

PIXEL7_UA = 'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Mobile Safari/537.36'
FAST3G = dict(offline=False, latency=562.5, downloadThroughput=int(1.44e6 / 8 * 0.9), uploadThroughput=int(675e3 / 8 * 0.9))

# Installed before any page script: rAF frame log, long tasks, live WebGL object counts, and a hook that
# counts game renders (applyCamera is a global function declaration in classic app.js, so wrapping it works).
INIT = r"""
(() => {
  const P = window.__perf = { frames: [], long: [], gl: { tex: 0, buf: 0, prog: 0 }, renders: 0, t0: performance.now(), firstStreets: null, firstData: null };
  const loop = (t) => { P.frames.push(t); requestAnimationFrame(loop); }; requestAnimationFrame(loop);
  try { new PerformanceObserver((l) => { for (const e of l.getEntries()) P.long.push([e.startTime, e.duration]); }).observe({ type: 'longtask', buffered: true }); } catch (e) { P.noLongTask = String(e); }
  for (const C of [window.WebGLRenderingContext, window.WebGL2RenderingContext]) if (C) {
    const pr = C.prototype, wrap = (n, k, d) => { const f = pr[n]; pr[n] = function () { P.gl[k] += d; return f.apply(this, arguments); }; };
    wrap('createTexture', 'tex', 1); wrap('deleteTexture', 'tex', -1); wrap('createBuffer', 'buf', 1); wrap('deleteBuffer', 'buf', -1); wrap('createProgram', 'prog', 1); wrap('deleteProgram', 'prog', -1);
  }
  const hook = () => {
    if (typeof applyCamera === 'function' && !applyCamera.__p) { const f = applyCamera; window.applyCamera = function () { P.renders++; return f.apply(this, arguments); }; window.applyCamera.__p = 1; }
    const now = performance.now();
    if (P.firstData == null && window.LifeCraftMap && LifeCraftMap.dataReady) P.firstData = now;
    if (P.firstStreets == null) { try { const s = gl3d.stats; if (s && s.roads > 0) P.firstStreets = now; } catch (e) {} }
  };
  setInterval(hook, 50); document.addEventListener('DOMContentLoaded', hook);
})();
"""

def pct(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, max(0, int(round(p / 100 * (len(xs) - 1)))))] if xs else None

def snapshot(pg):
    return pg.evaluate("""() => { const P = window.__perf; let st = null, r3 = null;
      try { st = gl3d.stats; } catch (e) {} try { r3 = gl3d.mod && gl3d.mod.stats ? gl3d.mod.stats() : null; } catch (e) {}
      let gls = null; try { gls = window.__lcGLStats ? window.__lcGLStats() : null; } catch (e) { gls = { error: String(e) }; }
      return { gls, now: performance.now(), frames: P.frames.length, long: P.long.length, renders: P.renders, gl: { ...P.gl },
        heap: performance.memory ? performance.memory.usedJSHeapSize : null,
        exposed: ['renderer', 'THREE', 'LifeCraftRealm', 'R'].filter(k => k in window),
        r3, glFull: (() => { try { return gl3d.full; } catch (e) { return null; } })(), glFailed: (() => { try { return gl3d.failed; } catch (e) { return null; } })() }; }""")

def kill_renderers():
    # Watchdog: a renderer whose main thread is pegged never answers CDP, so Playwright waits forever.
    # Kill our own renderer processes (children of this python's driver) so the call fails with 'Target crashed'.
    me = os.getpid(); n = 0
    for pid in os.listdir('/proc'):
        if not pid.isdigit(): continue
        try:
            cmd = open(f'/proc/{pid}/cmdline', 'rb').read().split(b'\0')
            if b'--type=renderer' not in cmd: continue
            q = int(pid)
            while q > 1:
                q = int(open(f'/proc/{q}/stat').read().rsplit(')', 1)[1].split()[1])
                if q == me: os.kill(int(pid), 9); n += 1; break
        except Exception: pass
    log(f'WATCHDOG killed {n} renderer(s)')

class Watchdog:
    def __init__(self, secs, out, tag): self.t = threading.Timer(secs, self.fire); self.out, self.tag = out, tag
    def fire(self): self.out.setdefault('watchdog', []).append(self.tag); kill_renderers()
    def __enter__(self): self.t.start(); return self
    def __exit__(self, *a): self.t.cancel()

def phase(g, cdp, secs, walk_pts=None):
    pg = g.page
    a = snapshot(pg); fa = pg.evaluate('window.__perf.frames.length'); la = pg.evaluate('window.__perf.long.length')
    heaps = []; m0 = cdp.send('Performance.getMetrics')
    t_end = time.time() + secs
    if walk_pts:
        fixes = interpolate(walk_pts, 1.4, 1.0)[: int(secs) + 1]
        for f in fixes:
            g.set_position(f['lat'], f['lng']); pg.wait_for_timeout(1000)
            heaps.append(cdp.send('Runtime.getHeapUsage')['usedSize'])
    while time.time() < t_end:
        pg.wait_for_timeout(1000); heaps.append(cdp.send('Runtime.getHeapUsage')['usedSize'])
    b = snapshot(pg)
    fr = pg.evaluate(f'window.__perf.frames.slice({fa})'); lt = pg.evaluate(f'window.__perf.long.slice({la})')
    dts = [y - x for x, y in zip(fr, fr[1:])]
    dur = (b['now'] - a['now']) / 1000
    fps_inst = [1000 / d for d in dts if d > 0]
    # p5 FPS over 1 s windows (robust to rAF jitter)
    wins = []; i = 0
    for k in range(int(dur)):
        lo, hi = fr[0] + k * 1000 if fr else 0, (fr[0] + (k + 1) * 1000) if fr else 0
        wins.append(sum(1 for t in fr if lo <= t < hi))
    heaps = [h for h in heaps if h]
    return {
        'seconds': round(dur, 1), 'raf_fps_mean': round(len(dts) / dur, 1) if dur else None,
        'raf_fps_p5_1s': pct(wins, 5), 'frame_ms_p95': round(pct(dts, 95), 1) if dts else None, 'frame_ms_max': round(max(dts), 1) if dts else None,
        'game_renders_per_s': round((b['renders'] - a['renders']) / dur, 1),
        'long_tasks': len(lt), 'long_task_ms_total': round(sum(d for _, d in lt)), 'long_task_ms_max': round(max([d for _, d in lt] or [0])),
        'heap_mb_start': round(heaps[0] / 2**20, 1) if heaps else None, 'heap_mb_end': round(heaps[-1] / 2**20, 1) if heaps else None, 'heap_mb_max': round(max(heaps) / 2**20, 1) if heaps else None,
        'gl_stats': b.get('gls'), 'renderer_calls_tris': b['r3'], 'gl_live_objects': b['gl'], 'scene': b['r3'] and {k: b['r3'].get(k) for k in ('houses', 'roads', 'trees', 'draws')},
        'gl_full': b['glFull'], 'gl_failed': b['glFailed'], 'window_exposes_renderer': b['exposed'],
    }

def walk_path(s):
    # ~84 m out-and-back loop (60 s at 1.4 m/s): 30 m N, 30 m E, back diagonally.
    dl = 30 / 111320; dg = 30 / (111320 * math.cos(math.radians(s['lat'])))
    return [s, {'lat': s['lat'] + dl, 'lng': s['lng']}, {'lat': s['lat'] + dl, 'lng': s['lng'] + dg}, s, {'lat': s['lat'] + dl, 'lng': s['lng']}]

def shot(g, out, path):
    # CSS-scale screenshot: a full DPR 2.6 capture has crashed the SwiftShader renderer (edm_downtown).
    try: g.page.screenshot(path=str(path), scale='css', timeout=60000)
    except Exception as e: out.setdefault('screenshot_errors', []).append(f'{path.name}: {str(e)[:80]}')

def log(*a): print(time.strftime('%H:%M:%S'), *a, file=sys.stderr, flush=True)

def mem_avail_gb():
    for l in open('/proc/meminfo'):
        if l.startswith('MemAvailable:'): return int(l.split()[1]) / 2**20

def wait_mem(min_gb, max_wait):
    t0 = time.time()
    while mem_avail_gb() < min_gb:
        if time.time() - t0 > max_wait: raise SystemExit(f'free memory stayed below {min_gb} GB for {max_wait} s ({mem_avail_gb():.1f} GB); aborting')
        log(f'waiting for memory: {mem_avail_gb():.1f} GB available < {min_gb} GB'); time.sleep(15)
    return round(mem_avail_gb(), 1)

def run_spot(port, root, name, args, browser):
    s = SPOTS[name]; mem = wait_mem(args.min_free_gb, args.mem_wait); log(name, 'start', f'{mem} GB free')
    g = GeoGame(port, s['lat'], s['lng'], web_root=root, viewport=(412, 915), browser=browser)
    g.ctx.close()
    g.ctx = g.browser.new_context(viewport={'width': 412, 'height': 915}, device_scale_factor=2.6, is_mobile=True, has_touch=True, user_agent=PIXEL7_UA,
                                  geolocation={'latitude': s['lat'], 'longitude': s['lng'], 'accuracy': 5}, permissions=['geolocation'])
    g.ctx.route('**/api/osm*', g._osm); g.ctx.route('**/api/interpreter*', g._block)
    g.ctx.add_init_script(INIT)
    g.page = g.ctx.new_page(); g.page.on('pageerror', lambda e: g.errors.append(str(e)))
    g.page.set_default_navigation_timeout(300000); g.page.set_default_timeout(120000)
    cdp = g.ctx.new_cdp_session(g.page); cdp.send('Performance.enable'); cdp.send('Network.enable')
    if not args.no_throttle:
        cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4}); cdp.send('Network.emulateNetworkConditions', FAST3G)
    out = {'spot': name, 'lat': s['lat'], 'lng': s['lng'], 'mem_free_gb_at_start': mem}
    try:
        wd = Watchdog(600, out, 'boot+3d'); wd.__enter__()
        t0 = time.time(); g.boot()
        out['boot_s'] = round(time.time() - t0, 1)
        log(name, 'booted'); g.wait_data(120000); log(name, 'data')
        for _ in range(3): g.page.evaluate('setZoom(world.zoom+1)') if g.page.evaluate('world.zoom') < 19 else None
        g.page.evaluate('setZoom(Math.max(19, world.zoom))')
        try: g.page.wait_for_function('(() => { try { return gl3d.full && gl3d.stats && gl3d.stats.roads > 0 } catch (e) { return false } })()', timeout=120000, polling=250)
        except Exception as e: out['note_3d'] = '3D view did not show streets within 120 s'
        g.wait_data(120000); g.page.wait_for_timeout(2000); shot(g, out, Path(args.outdir) / f'{name}-ready.png'); wd.__exit__()
        t = g.page.evaluate('({nav: 0, data: window.__perf.firstData, streets: window.__perf.firstStreets, zoom: world.zoom, third: geo.third})')
        out['time_to_data_s'] = t['data'] and round(t['data'] / 1000, 2)
        out['time_to_first_3d_streets_s'] = t['streets'] and round(t['streets'] / 1000, 2)
        out['zoom'] = t['zoom']; out['third'] = t['third']
        log(name, '3d', out.get('note_3d', 'ok')); g.page.wait_for_timeout(2000)
        with Watchdog(args.idle + 180, out, 'idle'): out['idle'] = phase(g, cdp, args.idle)
        g.wait_data(30000); g.page.wait_for_timeout(2000); shot(g, out, Path(args.outdir) / f'{name}-idle.png')
        log(name, 'idle done')
        with Watchdog(args.walk + 240, out, 'walk'): out['walk'] = phase(g, cdp, args.walk, walk_path(s))
        g.wait_data(30000); g.page.wait_for_timeout(2000); shot(g, out, Path(args.outdir) / f'{name}-walk.png')
        out['cells_served'] = len(g.served); out['cells_missing'] = len(g.missing); out['overpass_blocked'] = len(g.blocked)
        out['webgl'] = g.page.evaluate("(()=>{const c=document.createElement('canvas').getContext('webgl');if(!c)return null;const e=c.getExtension('WEBGL_debug_renderer_info');return e?c.getParameter(e.UNMASKED_RENDERER_WEBGL):c.getParameter(c.RENDERER)})()")
    except Exception as e:
        out['error'] = f'{type(e).__name__}: {str(e)[:300]}'
    out['page_errors'] = g.errors[:5]
    g.close(); return out

def md(res):
    L = [f"# LifeCraft perf: {res['label']} ({res['timestamp']})", '', f"root `{res['root']}` @ `{res['commit']}`; Pixel 7 412x915 DPR 2.6; CPU 4x={not res['no_throttle']}; Fast 3G={not res['no_throttle']}; headless Chromium, WebGL: {res['spots'][0].get('webgl')}", '',
         '| spot | phase | **long-task ms total** / max (count) | heap MB start/end/max | rAF fps mean / p5 | draw calls | triangles | textures | geometries | programs | live GL tex/buf (hook) |', '|' + '---|' * 11]
    for s in res['spots']:
        for ph in ('idle', 'walk'):
            p = s.get(ph)
            if not p: continue
            r = p['renderer_calls_tris'] or {}; g = p.get('gl_stats') or {}; src = 'gls' if g.get('calls') is not None else 'r3'
            L.append(f"| {s['spot']} | {ph} | **{p['long_task_ms_total']}** / {p['long_task_ms_max']} ({p['long_tasks']}) | {p['heap_mb_start']}/{p['heap_mb_end']}/{p['heap_mb_max']} | {p['raf_fps_mean']} / {p['raf_fps_p5_1s']} | {g.get('calls', r.get('calls'))} | {g.get('triangles', r.get('tris'))} | {g.get('textures')} | {g.get('geometries')} | {g.get('programs')} | {p['gl_live_objects']['tex']}/{p['gl_live_objects']['buf']} |")
    L += ['', '| spot | boot s | time to map data s | time to first 3D streets s | zoom | scene (houses/roads/trees) | errors |', '|---|---|---|---|---|---|---|']
    for s in res['spots']:
        sc = (s.get('walk') or {}).get('scene') or {}
        L.append(f"| {s['spot']} | {s.get('boot_s')} | {s.get('time_to_data_s')} | {s.get('time_to_first_3d_streets_s')} | {s.get('zoom')} | {sc.get('houses')}/{sc.get('roads')}/{sc.get('trees')} | {s.get('error') or s.get('note_3d') or (s['page_errors'][:1] or '')} |")
    L += ['', 'Primary metric: long-task total ms (the count mostly tracks frames under SwiftShader). Draw calls/triangles/textures/geometries/programs from window.__lcGLStats() (three.js renderer.info) when present, else realm3d.js stats() (textures/geometries/programs blank). Live GL tex/buf from a WebGL create/delete hook. Times are s since navigation start.']
    return '\n'.join(L) + '\n'

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=str(ROOT / 'web')); ap.add_argument('--label', default=None)
    ap.add_argument('--idle', type=int, default=20); ap.add_argument('--walk', type=int, default=60); ap.add_argument('--spots', default='lee_ridge,edm_downtown')
    ap.add_argument('--no-throttle', action='store_true'); ap.add_argument('--heap-mb', type=int, default=512); ap.add_argument('--min-free-gb', type=float, default=4); ap.add_argument('--mem-wait', type=int, default=900); args = ap.parse_args()
    root = Path(args.root).resolve(); label = args.label or root.name; ts = datetime.now().strftime('%Y%m%d-%H%M%S')
    args.outdir = ROOT / 'tools/perf/results' / f'{label}-{ts}'; Path(args.outdir).mkdir(parents=True, exist_ok=True)
    commit = subprocess.run(['git', '-C', str(root), 'log', '-1', '--format=%h %s'], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', '-C', str(root), 'status', '--porcelain'], capture_output=True, text=True).stdout.strip()
    res = {'label': label, 'timestamp': ts, 'root': str(root), 'commit': commit, 'dirty': bool(dirty), 'no_throttle': args.no_throttle, 'spots': []}
    from playwright.sync_api import sync_playwright
    res['heap_limit_mb'] = args.heap_mb
    with serve(root) as port, sync_playwright() as pw:
        wait_mem(args.min_free_gb, args.mem_wait)
        browser = pw.chromium.launch(args=[f'--js-flags=--max-old-space-size={args.heap_mb}', '--renderer-process-limit=1', '--disable-dev-shm-usage'])
        try:
            for n in args.spots.split(','):
                r = run_spot(port, root, n, args, browser); res['spots'].append(r); print(json.dumps(r)[:600], flush=True)
        finally: browser.close()
    (Path(args.outdir) / 'results.json').write_text(json.dumps(res, indent=2)); (Path(args.outdir) / 'summary.md').write_text(md(res))
    print(md(res)); print('wrote', args.outdir)
