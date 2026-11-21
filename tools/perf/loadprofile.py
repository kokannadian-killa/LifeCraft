"""LifeCraft cold-load profiler (Map Bot, round 8).
Usage (from /workspace/lifecraft): .venv/bin/python <web>/tools/perf/loadprofile.py <web> [--label L] [--profiles phone,desktop]
        [--spot lee_ridge] [--warm] [--trace] [--zoom-at ready|never] [--runs 1]
- Serves <web> like Cloudflare Pages would: gzip for text, Cache-Control from _headers, /api/osm answered from the
  fixtures as a warm edge-cache HIT (+40 ms edge time), so CDP network throttling applies to every request
  (route.fulfill would bypass it). Overpass mirrors are blocked; OSM raster tiles are fetched live.
- Seeds a returning player (character made, tour done) in a throwaway context, drops cached OSM cells (cold) and
  opens a fresh context: empty HTTP cache, empty Cache Storage / service worker.
- phone: 390x844 DPR3 mobile, 4x CPU throttle, Fast 4G (9 Mbit/s down, 1.5 up, 165 ms RTT = DevTools preset).
  desktop: 1280x800 DPR1, no CPU throttle, 30 Mbit/s / 40 ms.
- The player asks for the 3D chase view as soon as the app shell is up (setZoom(19) when #world exists), so the timeline
  shows flat map -> 3D first frame -> 3D playable (streets + houses + textured avatar) -> dataReady -> settled.
- Milestones are performance.now() ms since navigation start. Long tasks via PerformanceObserver; WebGL shader
  compile/link and texture upload ms by wrapping the WebGL calls (main-thread blocking time); request count and
  bytes (encodedDataLength, i.e. on the wire) by type from the CDP Network log.
- --trace also records a Playwright trace (screenshots) and a CDP performance trace for the phone cold run.
Writes tools/perf/results/load-<label>-<ts>/results.json + summary.md."""
import argparse, gzip, json, os, re, socket, subprocess, sys, threading, time, urllib.parse, http.server, functools, contextlib, fnmatch
from datetime import datetime
from pathlib import Path
HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / 'geo-harness'))
import harness
from harness import SPOTS, ROOT, cell_of, fixture_body
harness.FIXTURE_DIRS.insert(0, harness.ROOT / 'fixtures/mapbot')

PIXEL_UA = 'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Mobile Safari/537.36'
FAST4G = dict(offline=False, latency=165, downloadThroughput=int(9e6 / 8), uploadThroughput=int(1.5e6 / 8))
DESK = dict(offline=False, latency=40, downloadThroughput=int(30e6 / 8), uploadThroughput=int(10e6 / 8))
GZ = ('.js', '.mjs', '.css', '.json', '.html', '.svg', '.webmanifest', '.txt')

def parse_headers(root):
    rules = []; cur = None
    p = Path(root) / '_headers'
    if not p.exists(): return rules
    for line in p.read_text().splitlines():
        if not line.strip() or line.strip().startswith('#'): continue
        if not line[0].isspace(): cur = [line.strip(), {}]; rules.append(cur)
        elif cur and ':' in line: k, v = line.strip().split(':', 1); cur[1][k.strip()] = v.strip()
    return rules

def headers_for(rules, path):
    out = {}
    for pat, h in rules:
        rx = '^' + re.escape(pat).replace('\\*', '.*') + '$'
        if re.match(rx, path): out.update(h)
    return out

def make_server(root, edge_ms=40, stats=None):
    rules = parse_headers(root); root = Path(root)
    class H(http.server.SimpleHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def __init__(s, *a, **k): super().__init__(*a, directory=str(root), **k)
        def log_message(s, *a): pass
        def send_body(s, code, body, ctype, extra):
            ae = s.headers.get('Accept-Encoding', '')
            if 'gzip' in ae and len(body) > 600 and (ctype.startswith('text/') or 'json' in ctype or 'javascript' in ctype or 'svg' in ctype):
                body = gzip.compress(body, 6); extra = {**extra, 'Content-Encoding': 'gzip', 'Vary': 'Accept-Encoding'}
            s.send_response(code); s.send_header('Content-Type', ctype); s.send_header('Content-Length', str(len(body)))
            for k, v in extra.items(): s.send_header(k, v)
            s.end_headers()
            if s.command != 'HEAD': s.wfile.write(body)
        def do_GET(s):
            u = urllib.parse.urlparse(s.path)
            if u.path == '/api/osm':
                q = urllib.parse.parse_qs(u.query); sw, w, n, e = map(float, q['bbox'][0].split(','))
                cx, cy = cell_of((sw + n) / 2, (w + e) / 2); body, kind = fixture_body(cx, cy, root)
                time.sleep(edge_ms / 1000)
                if body is None: return s.send_body(200, b'{"f":[],"degraded":true}', 'application/json; charset=utf-8', {'X-Cache': 'EMPTY', 'Cache-Control': 'no-store'})
                if stats is not None: stats.append((cx, cy))
                return s.send_body(200, body.encode(), 'application/json; charset=utf-8', {'X-Cache': 'HIT', 'Cache-Control': 'public, max-age=3600'})
            path = u.path
            fp = root / urllib.parse.unquote(path.lstrip('/'))
            if path == '/' or fp.is_dir(): fp = fp / 'index.html'
            if not fp.is_file(): return s.send_body(404, b'not found', 'text/plain', {'Cache-Control': 'no-store'})
            ext = fp.suffix.lower()
            ctype = {'.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.html': 'text/html; charset=utf-8',
                     '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.wav': 'audio/wav',
                     '.mp4': 'video/mp4', '.webm': 'video/webm', '.glb': 'model/gltf-binary', '.ktx2': 'image/ktx2', '.wasm': 'application/wasm', '.ico': 'image/x-icon',
                     '.webmanifest': 'application/manifest+json'}.get(ext, 'application/octet-stream')
            extra = headers_for(rules, path)
            st = fp.stat(); etag = '"%x-%x"' % (int(st.st_mtime), st.st_size); extra['ETag'] = etag
            if s.headers.get('If-None-Match') == etag:
                s.send_response(304); [s.send_header(k, v) for k, v in extra.items()]; s.send_header('Content-Length', '0'); s.end_headers(); return
            s.send_body(200, fp.read_bytes(), ctype, extra)
        def do_HEAD(s): s.do_GET()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

INIT = r"""
(() => {
  if (window.top !== window) return;
  const P = window.__lp = { m: {}, long: [], gl: { compileMs: 0, linkMs: 0, nCompile: 0, nLink: 0, texMs: 0, nTex: 0, texBig: [], progParamMs: 0 }, zoomAsked: null, fps: [] };
  const mark = (k) => { if (P.m[k] == null) P.m[k] = Math.round(performance.now()); };
  try { new PerformanceObserver((l) => { for (const e of l.getEntries()) P.long.push([Math.round(e.startTime), Math.round(e.duration)]); }).observe({ type: 'longtask', buffered: true }); } catch (e) {}
  try { new PerformanceObserver((l) => { for (const e of l.getEntries()) if (e.name === 'first-contentful-paint') P.m.fcp = Math.round(e.startTime); }).observe({ type: 'paint', buffered: true }); } catch (e) {}
  for (const C of [window.WebGLRenderingContext, window.WebGL2RenderingContext]) if (C) {
    const pr = C.prototype;
    const time = (n, k, c, big) => { const f = pr[n]; if (!f) return; pr[n] = function () { const t = performance.now(); try { return f.apply(this, arguments); } finally { const d = performance.now() - t; P.gl[k] += d; if (c) P.gl[c]++; if (big && d > 8) { const a = arguments, im = a[a.length - 1]; P.gl.texBig.push([Math.round(t), Math.round(d), im && im.width ? im.width + 'x' + im.height : '', (im && (im.currentSrc || im.src || '')).toString().split('/').slice(-3).join('/').slice(0, 80)]); } } }; };
    time('compileShader', 'compileMs', 'nCompile'); time('linkProgram', 'linkMs', 'nLink'); time('getProgramParameter', 'progParamMs');
    time('texImage2D', 'texMs', 'nTex', 1); time('texSubImage2D', 'texMs', 'nTex', 1); time('compressedTexImage2D', 'texMs', 'nTex', 1); time('texImage3D', 'texMs', 'nTex', 1);
  }
  let lastTex = 0, lastTexN = -1, t3 = 0;
  const poll = () => {
    const now = performance.now();
    try {
      const w = document.getElementById('world');
      if (w && w.querySelector('.ground') && typeof setZoom === 'function' && typeof world !== 'undefined') {
        mark('shell');
        if (window.__lpZoom && P.zoomAsked == null && document.getElementById('modal') && document.getElementById('modal').hidden) { P.zoomAsked = Math.round(now); try { setZoom(19); } catch (e) {} }
        const tiles = [...w.querySelectorAll('.ground img.tile')];
        if (tiles.some((i) => i.complete && i.naturalWidth)) mark('tile1');
        const svg = w.querySelector('svg.realm'); const paths = svg ? svg.querySelectorAll('path,polyline,polygon').length : 0;
        if (paths > 0) mark('streets2d');
        if (tiles.length && tiles.every((i) => i.complete) && paths > 0) mark('flat');
        if (typeof gl3d !== 'undefined') {
          if (gl3d.loading) mark('gl_import');
          if (gl3d.mod) mark('gl_mod');
          const st = gl3d.stats;
          if (st) { mark('gl_frame1'); if (gl3d.full) mark('gl_full');
            if (st.roads > 0) mark('gl_roads'); if (st.houses > 0) mark('gl_houses');
            if (st.avatar3d) mark('gl_avatar');
            if (st.roads > 0 && st.houses > 0 && st.avatar3d && gl3d.full) mark('playable');
            const lq = window.__lcSprites && window.__lcSprites.lq; // r8 scheduler: every requested atlas landed
            if (P.m.playable != null && lq && lq.run === 0 && !lq.q.some((x) => x.length) && !lq.up.length) mark('spritesIdle');
          }
        }
        if (window.LifeCraftMap && LifeCraftMap.dataReady) mark('dataReady');
        const SP = window.__lcSprites; if (SP) { if (SP.man) mark('spr_manifest'); if (P.m.spr_player == null) for (const k of SP.defs.keys()) if (k.includes('/player/')) { mark('spr_player'); break; } }
        const MSx = window.__lcMapSprites; if (MSx && MSx.stats && MSx.stats.avatarArt) mark('avatar_cls');
        const g = window.__lcGLStats ? window.__lcGLStats() : null;
        if (g && g.texN !== lastTexN) { lastTexN = g.texN; lastTex = now; P.texMB = g.texMB; P.texN = g.texN; }
        P.lastTexChange = Math.round(lastTex);
      }
    } catch (e) { P.err = String(e); }
  };
  setInterval(poll, 50);
  const raf = (t) => { P.fps.push(Math.round(t)); if (P.fps.length > 20000) P.fps.shift(); requestAnimationFrame(raf); }; requestAnimationFrame(raf);
})();
"""

def classify(url, mime):
    u = url.split('?')[0]
    if '/api/osm' in u or 'overpass' in u or '/assets/osm/' in u: return 'osm-data'
    if 'tile.openstreetmap.org' in u or '/assets/tiles/' in u: return 'osm-raster-tiles'
    if 'fonts.g' in u: return 'fonts'
    if u.endswith(('.js', '.mjs')): return 'js'
    if u.endswith('.css'): return 'css'
    if '/assets/terrain' in u: return 'terrain'
    if '/assets/backdrops' in u: return 'backdrops'
    if re.search(r'\.(mp3|ogg|wav|m4a)$', u): return 'audio'
    if re.search(r'\.(mp4|webm)$', u): return 'video'
    if '/assets/sprites/' in u or '/assets/buildings' in u or 'atlas' in u: return 'sprite-atlases' if not u.endswith('.json') else 'sprite-json'
    if '/assets/art3d/' in u: return 'art3d'
    if u.endswith('.json'): return 'json-other'
    if re.search(r'\.(png|webp|jpg|jpeg|gif|svg|ico)$', u): return 'images-other'
    return 'other'

def seed_state(browser, port, spot):
    s = SPOTS[spot]
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, geolocation={'latitude': s['lat'], 'longitude': s['lng'], 'accuracy': 5}, permissions=['geolocation'])
    ctx.route(re.compile(r'.*/api/interpreter.*'), lambda r: r.abort())
    pg = ctx.new_page(); pg.set_default_timeout(120000)
    pg.goto(f'http://127.0.0.1:{port}/'); pg.wait_for_timeout(800)
    pg.fill('form.create input[name=name]', 'Ko'); pg.click('.class-card[data-id=Sorcerer]', force=True)
    pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(500)
    pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;sheetOpen(false)")
    pg.wait_for_timeout(1500)
    st = ctx.storage_state(); ctx.close()
    return st

def strip_cells(st):
    st = json.loads(json.dumps(st))
    for o in st.get('origins', []): o['localStorage'] = [kv for kv in o['localStorage'] if not kv['name'].startswith('lifecraft.realm2.')]
    return st

def run_once(browser, port, spot, prof, st, args, outdir, tag, warm_ctx=None):
    s = SPOTS[spot]; phone = prof == 'phone'
    if warm_ctx is None:
        opts = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True, user_agent=PIXEL_UA) if phone else dict(viewport={'width': 1280, 'height': 800}, device_scale_factor=1)
        ctx = browser.new_context(**opts, geolocation={'latitude': s['lat'], 'longitude': s['lng'], 'accuracy': 5}, permissions=['geolocation'], storage_state=st, service_workers='allow')
        # no ctx.route here: Playwright request interception disables the HTTP cache (the warm run must see it).
        # Overpass mirrors are only tried when /api/osm fails, which the local edge never does.
        ctx.add_init_script(INIT + ("\nwindow.__lpZoom = 1;" if args.zoom_at == 'ready' else ''))
    else: ctx = warm_ctx
    pg = ctx.new_page(); pg.set_default_timeout(180000); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)[:200]))
    cdp = ctx.new_cdp_session(pg); cdp.send('Network.enable', {'maxTotalBufferSize': 0})
    if warm_ctx is not None: pass
    else: cdp.send('Network.clearBrowserCache')
    cdp.send('Network.setCacheDisabled', {'cacheDisabled': False})
    if phone: cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4}); cdp.send('Network.emulateNetworkConditions', FAST4G)
    else: cdp.send('Network.emulateNetworkConditions', DESK)
    reqs = {}
    def on_req(e): reqs[e['requestId']] = {'url': e['request']['url'], 't': e['timestamp'], 'type': e.get('type')}
    def on_resp(e):
        r = reqs.get(e['requestId']);
        if r: r['status'] = e['response']['status']; r['mime'] = e['response'].get('mimeType'); r['cached'] = e['response'].get('fromDiskCache') or e['response'].get('fromServiceWorker') or e['response'].get('fromPrefetchCache')
    def on_fin(e):
        r = reqs.get(e['requestId']);
        if r: r['bytes'] = e.get('encodedDataLength', 0); r['tend'] = e['timestamp']
    def on_fail(e):
        r = reqs.get(e['requestId']);
        if r: r['failed'] = e.get('errorText'); r['tend'] = e['timestamp']
    cdp.on('Network.requestWillBeSent', on_req); cdp.on('Network.responseReceived', on_resp); cdp.on('Network.loadingFinished', on_fin); cdp.on('Network.loadingFailed', on_fail)
    trace_file = None
    if args.trace and tag.startswith('phone-cold'):
        ctx.tracing.start(screenshots=True, snapshots=False, title=tag)
        cdp.send('Tracing.start', {'transferMode': 'ReturnAsStream', 'traceConfig': {'includedCategories': ['devtools.timeline', 'disabled-by-default-devtools.timeline', 'disabled-by-default-devtools.timeline.frame', 'v8.execute', 'blink.user_timing', 'loading', 'gpu', 'disabled-by-default-v8.compile', 'disabled-by-default-v8.cpu_profiler']}})
    t0 = time.time(); out = {'tag': tag, 'profile': prof, 'spot': spot}
    try:
        pg.goto(f'http://127.0.0.1:{port}/' if warm_ctx is None else pg.url if False else f'http://127.0.0.1:{port}/', wait_until='commit')
        pg.wait_for_function('() => window.__lp && (window.__lp.m.playable != null || window.__lp.err) && window.__lp.m.dataReady != null', timeout=args.timeout * 1000, polling=500)
        # settle: wait until no texture count change for 3 s (max 25 s)
        t1 = time.time()
        while time.time() - t1 < 25:
            pg.wait_for_timeout(1000)
            if pg.evaluate('performance.now() - (window.__lp.lastTexChange || 0)') > 3000: break
        pg.wait_for_timeout(500)
        if args.shot: pg.screenshot(path=str(outdir / f'{tag}.png'), scale='css')
    except Exception as e:
        out['error'] = f'{type(e).__name__}: {str(e)[:200]}'
    try:
        P = pg.evaluate('''() => { const P = window.__lp; let st = null, gls = null; try { st = gl3d.stats && { roads: gl3d.stats.roads, houses: gl3d.stats.houses, calls: gl3d.stats.calls, avatar3d: !!gl3d.stats.avatar3d }; } catch (e) {}
          try { gls = window.__lcGLStats && window.__lcGLStats(); } catch (e) {}
          let bm = null; try { bm = gl3d.mod.api().R.buildMs.slice(0, 8); } catch (e) {}
          return { m: P.m, long: P.long, gl: P.gl, zoomAsked: P.zoomAsked, now: performance.now(), stats: st, gls, buildMs: bm, err: P.err, nav: performance.getEntriesByType('navigation')[0] && performance.getEntriesByType('navigation')[0].toJSON(), fps: P.fps }; }''')
    except Exception as e:
        P = {'m': {}, 'long': [], 'gl': {}, 'err': str(e)}
    if trace_file is None and args.trace and tag.startswith('phone-cold'):
        try:
            ctx.tracing.stop(path=str(outdir / f'{tag}-playwright-trace.zip'))
            done = threading.Event(); hold = {}
            cdp.on('Tracing.tracingComplete', lambda e: (hold.update(e), done.set()))
            cdp.send('Tracing.end')
            for _ in range(240):
                if done.is_set(): break
                pg.wait_for_timeout(500)
            if 'stream' in hold:
                with open(outdir / f'{tag}-cdp-trace.json', 'w') as f:
                    while True:
                        r = cdp.send('IO.read', {'handle': hold['stream'], 'size': 1 << 20}); f.write(r['data'])
                        if r.get('eof'): break
                cdp.send('IO.close', {'handle': hold['stream']})
        except Exception as e: out['trace_error'] = str(e)[:200]
    # network summary
    by = {}; tstart = min([r['t'] for r in reqs.values()] or [0])
    for r in reqs.values():
        if r['url'].startswith('data:') or r['url'].startswith('blob:'): continue
        k = classify(r['url'], r.get('mime'))
        b = by.setdefault(k, {'n': 0, 'kb': 0.0, 'n304': 0, 'cached': 0, 'failed': 0, 'last_end_s': 0})
        b['n'] += 1; b['kb'] += (r.get('bytes') or 0) / 1024
        if r.get('status') == 304: b['n304'] += 1
        if r.get('cached'): b['cached'] += 1
        if r.get('failed') or (r.get('status') or 0) >= 400: b['failed'] += 1
        if r.get('tend'): b['last_end_s'] = max(b['last_end_s'], round(r['tend'] - tstart, 2))
    for b in by.values(): b['kb'] = round(b['kb'], 1)
    m = P.get('m', {})
    lt = P.get('long', [])
    def lt_between(a, b): return [d for s0, d in lt if (a or 0) <= s0 < (b or 1e12)]
    out.update({'milestones_ms': m, 'zoom_asked_ms': P.get('zoomAsked'), 'stats': P.get('stats'), 'gls': P.get('gls'), 'build_ms': P.get('buildMs'),
                'long_tasks': {'n': len(lt), 'total_ms': sum(d for _, d in lt), 'max_ms': max([d for _, d in lt] or [0]),
                               'to_playable_ms': sum(lt_between(0, m.get('playable'))), 'top': sorted(lt, key=lambda x: -x[1])[:12]},
                'gl': {k: (round(v) if isinstance(v, float) else v) for k, v in (P.get('gl') or {}).items() if k != 'texBig'}, 'tex_big': sorted((P.get('gl') or {}).get('texBig', []), key=lambda x: -x[1])[:15],
                'tex_big_total_ms': sum(x[1] for x in (P.get('gl') or {}).get('texBig', [])),
                'network': by, 'requests': len(reqs), 'kb_total': round(sum(b['kb'] for b in by.values()), 1), 'errors': errors[:5], 'page_err': P.get('err'),
                'wall_s': round(time.time() - t0, 1)})
    fps = P.get('fps') or []
    if m.get('playable'):
        after = [t for t in fps if m['playable'] <= t <= m['playable'] + 5000]
        gaps = [b - a for a, b in zip(after, after[1:])]
        out['first5s_after_playable'] = {'frames': len(after), 'max_gap_ms': max(gaps or [0])}
    reqlist = sorted([{'u': r['url'].replace(f'http://127.0.0.1:{port}', '')[:120], 's': round(r['t'] - tstart, 2), 'e': round(r.get('tend', r['t']) - tstart, 2), 'kb': round((r.get('bytes') or 0) / 1024, 1), 'st': r.get('status'), 'c': classify(r['url'], r.get('mime'))} for r in reqs.values()], key=lambda x: x['s'])
    (outdir / f'{tag}-requests.json').write_text(json.dumps(reqlist, indent=0))
    if warm_ctx is None and args.warm:
        out['_ctx'] = ctx
    else:
        pg.close()
        if warm_ctx is None: ctx.close()
    return out

def md(res):
    L = [f"# LifeCraft cold-load profile: {res['label']} ({res['ts']})", '', f"`{res['root']}` @ `{res['commit']}`, spot {res['spot']}; zoom-at={res['zoom_at']}", '']
    keys = ['fcp', 'shell', 'tile1', 'streets2d', 'flat', 'gl_import', 'gl_mod', 'gl_frame1', 'gl_full', 'gl_roads', 'gl_houses', 'spr_manifest', 'avatar_cls', 'spr_player', 'gl_avatar', 'playable', 'spritesIdle', 'dataReady']
    L += ['| run | ' + ' | '.join(keys) + ' | settled (last tex) |', '|' + '---|' * (len(keys) + 2)]
    for r in res['runs']:
        m = r.get('milestones_ms', {})
        L.append(f"| {r['tag']} | " + ' | '.join(str(m.get(k, '')) for k in keys) + f" | {r.get('gls', {}) and (r.get('gls') or {}).get('texN')} tex |")
    L += ['', '| run | requests | KB on wire | long tasks n / total ms / max | long ms before playable | shader compile+link+param ms (n) | tex upload ms (n) | texMB | draw calls | errors |', '|' + '---|' * 10]
    for r in res['runs']:
        lt, g = r.get('long_tasks', {}), r.get('gl', {})
        L.append(f"| {r['tag']} | {r.get('requests')} | {r.get('kb_total')} | {lt.get('n')} / {lt.get('total_ms')} / {lt.get('max_ms')} | {lt.get('to_playable_ms')} | {g.get('compileMs', 0) + g.get('linkMs', 0) + g.get('progParamMs', 0)} ({g.get('nLink')}) | {g.get('texMs')} ({g.get('nTex')}) | {(r.get('gls') or {}).get('texMB')} | {(r.get('stats') or {}).get('calls')} | {r.get('error') or (r.get('errors') or [''])[0]} |")
    for r in res['runs']:
        L += ['', f"### {r['tag']}: bytes by type", '', '| type | n | KB | 304 | cache/SW | failed | last done s |', '|---|---|---|---|---|---|---|']
        for k, b in sorted(r.get('network', {}).items(), key=lambda kv: -kv[1]['kb']): L.append(f"| {k} | {b['n']} | {b['kb']} | {b['n304']} | {b['cached']} | {b['failed']} | {b['last_end_s']} |")
        if r.get('tex_big'): L += ['', 'Biggest texture uploads (start ms, ms, size, src): ' + '; '.join(f"{a}/{b}ms {c} {d}" for a, b, c, d in r['tex_big'][:8])]
        L += ['', 'Longest tasks (start ms, ms): ' + ', '.join(f"{a}:{b}" for a, b in r.get('long_tasks', {}).get('top', [])[:10]), f"First builds: {r.get('build_ms')}"]
    return '\n'.join(L) + '\n'

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('root'); ap.add_argument('--label', default=None); ap.add_argument('--profiles', default='phone,desktop')
    ap.add_argument('--spot', default='lee_ridge'); ap.add_argument('--warm', action='store_true'); ap.add_argument('--trace', action='store_true')
    ap.add_argument('--zoom-at', default='ready'); ap.add_argument('--runs', type=int, default=1); ap.add_argument('--timeout', type=int, default=240); ap.add_argument('--shot', action='store_true')
    ap.add_argument('--outdir', default=os.environ.get('LC_PERF_OUT', ''))  # r16: e.g. /tmp/r16 to keep results off the repo disk
    args = ap.parse_args()
    root = Path(args.root).resolve(); label = args.label or root.name; ts = datetime.now().strftime('%Y%m%d-%H%M%S')
    outdir = (Path(args.outdir) if args.outdir else HERE.parent / 'results') / f'load-{label}-{ts}'; outdir.mkdir(parents=True, exist_ok=True)
    commit = subprocess.run(['git', '-C', str(root), 'log', '-1', '--format=%h %s'], capture_output=True, text=True).stdout.strip()[:90]
    res = {'label': label, 'ts': ts, 'root': str(root), 'commit': commit, 'spot': args.spot, 'zoom_at': args.zoom_at, 'runs': []}
    from playwright.sync_api import sync_playwright
    srv = make_server(root); port = srv.server_address[1]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--js-flags=--max-old-space-size=768', '--disable-dev-shm-usage', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        try:
            st = seed_state(browser, port, args.spot); cold = strip_cells(st)
            for prof in args.profiles.split(','):
                for i in range(args.runs):
                    tag = f'{prof}-cold{"" if args.runs == 1 else i + 1}'
                    r = run_once(browser, port, args.spot, prof, cold, args, outdir, tag)
                    ctx = r.pop('_ctx', None); res['runs'].append(r); print(json.dumps({k: r.get(k) for k in ('tag', 'milestones_ms', 'requests', 'kb_total', 'error')}), flush=True)
                    if ctx is not None:
                        r2 = run_once(browser, port, args.spot, prof, cold, args, outdir, f'{prof}-warm', warm_ctx=ctx); res['runs'].append(r2)
                        print(json.dumps({k: r2.get(k) for k in ('tag', 'milestones_ms', 'requests', 'kb_total', 'error')}), flush=True)
                        with contextlib.suppress(Exception): ctx.close()
        finally: browser.close(); srv.shutdown()
    (outdir / 'results.json').write_text(json.dumps(res, indent=1, default=str)); (outdir / 'summary.md').write_text(md(res))
    print(md(res)); print('wrote', outdir)
