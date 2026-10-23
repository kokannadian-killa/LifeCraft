"""Lily perf: cold-load measurement for LifeCraft (headless Chromium, Playwright).
Returning player (a saved Sorcerer in localStorage), Edmonton GPS fix, cold HTTP cache each run.
Metrics: FCP, DOMContentLoaded, load, playable (3D realm drawing + spawn-radius map data ready + hero billboard),
requests/bytes until playable and after a settle window, biggest files, 404s, console errors, sync scripts.
Usage: python tools/perf/measure_load.py <base_url> [--dev] [--phone] [--settle 15] [--osm-from https://lifecraft.world] [--json out.json]"""
import json, sys, time
from playwright.sync_api import sync_playwright
a = sys.argv[1:]; URL = a[0].rstrip('/') + '/'; opt = lambda k, d: a[a.index(k) + 1] if k in a else d
DEV = '--dev' in a; PHONE = '--phone' in a; SETTLE = float(opt('--settle', 15)); OSM = opt('--osm-from', ''); OUT = opt('--json', '')
LAT, LNG = 53.5461, -113.4938
SAVE_JS = """(() => { const s = { name: 'Ko', cls: 'Sorcerer' }; })()"""
def avail_gb():
    import re; return int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read()).group(1)) / 2**20
def run():
    w = 0
    while avail_gb() < 4 and w < 900: time.sleep(10); w += 10  # shared box: same 4 GB preflight as tools/diag/e2e_guard.py
    print('preflight waited', w, 's, avail', round(avail_gb(), 1), 'GB', flush=True)
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--renderer-process-limit=1', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        vp = {'width': 390, 'height': 844} if PHONE else {'width': 1280, 'height': 800}
        c = b.new_context(viewport=vp, is_mobile=PHONE, has_touch=PHONE, geolocation={'latitude': LAT, 'longitude': LNG}, permissions=['geolocation'])
        if OSM:
            import urllib.request
            def osm(r):
                try:
                    u = OSM.rstrip('/') + r.request.url[r.request.url.index('/api/osm'):]
                    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'lc-perf'}), timeout=45) as f:
                        r.fulfill(status=f.status, body=f.read(), headers={'Content-Type': f.headers.get('Content-Type', 'application/json')})
                except Exception as e: r.fulfill(status=502, body=str(e))
            c.route('**/api/osm*', osm)
        # 1) make a returning player (character created, tour done), then drop the HTTP cache
        pg = c.new_page(); pg.goto(URL + '?intro=0' + ('&dev=1' if DEV else '')); pg.wait_for_timeout(800)
        try:
            pg.fill('form.create input[name=name]', 'Ko', timeout=8000); pg.click('.class-card[data-id=Sorcerer]', force=True)
            pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(500)
            pg.evaluate("state.toured=true;save()")
        except Exception as e: print('create skipped', e)
        pg.close()
        # 2) cold measured load
        pg = c.new_page(); cdp = c.new_cdp_session(pg); cdp.send('Network.enable'); cdp.send('Network.clearBrowserCache'); cdp.send('Network.setCacheDisabled', {'cacheDisabled': False})
        reqs = {}; errs = []; t0 = [0]
        def on_req(e): reqs[e['requestId']] = {'url': e['request']['url'], 't': e['timestamp'], 'type': e.get('type')}
        def on_resp(e):
            r = reqs.setdefault(e['requestId'], {'url': e['response']['url']}); r['status'] = e['response']['status']
        def on_fin(e):
            r = reqs.get(e['requestId']); 
            if r is not None: r['bytes'] = e['encodedDataLength']; r['end'] = e['timestamp']
        def on_fail(e):
            r = reqs.get(e['requestId']); 
            if r is not None: r['failed'] = e.get('errorText'); r['end'] = e['timestamp']
        cdp.on('Network.requestWillBeSent', on_req); cdp.on('Network.responseReceived', on_resp); cdp.on('Network.loadingFinished', on_fin); cdp.on('Network.loadingFailed', on_fail)
        pg.on('console', lambda m: errs.append(m.text[:200]) if m.type == 'error' else None); pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)[:200]))
        q = '?intro=0' + ('&dev=1' if DEV else '')
        w0 = time.time(); pg.goto(URL + q, wait_until='commit')
        playable = None; t_map = None; t_3d = None; t_zoom = None; marks = {}
        # Poll: map data ready (flat map + spawn radius) -> then zoom into third person like a player would -> 3D realm drawing
        # with billboards + the player's 3D avatar = playable.
        while time.time() - w0 < 90:
            try:
                st = pg.evaluate("""() => { try { const s = window.__lcGLStats && __lcGLStats();
                    return { fn: typeof setZoom === 'function' && typeof geo !== 'undefined', ready: !!(window.LifeCraftMap && LifeCraftMap.dataReady),
                      marks: document.querySelectorAll('#world .marks > *').length,
                      gl: !!(s && s.frame > 3 && typeof gl3d !== 'undefined' && gl3d.full && (!window.__lcSprites || __lcSprites.defs.size > 0)),
                      av: !!(typeof gl3d !== 'undefined' && gl3d.stats && gl3d.stats.avatar3d) }; } catch (e) { return { err: String(e) }; } }""")
            except Exception as e: st = {'err': str(e)}
            t = time.time() - w0
            if st.get('fn') and t_zoom is None:
                try: pg.evaluate("geo.target=null;setZoom(18)"); t_zoom = t
                except Exception: pass
            if st.get('ready') and t_map is None: t_map = t; marks['at_map'] = st.get('marks')
            if st.get('gl') and st.get('av') and t_3d is None: t_3d = t; n3d = len(reqs); b3d = sum(r.get('bytes', 0) for r in reqs.values())
            if t_3d is not None and t_map is not None: playable = t; break
            time.sleep(0.1)
        if playable is None: print('playable timeout', st)
        n_play = len(reqs); b_play = sum(r.get('bytes', 0) for r in reqs.values())
        crashed = 'crash' in str(st.get('err', '')).lower()
        try:
            if not crashed: pg.wait_for_timeout(int(SETTLE * 1000))
            nav = pg.evaluate("""(() => { const n = performance.getEntriesByType('navigation')[0] || {}; const f = performance.getEntriesByName('first-contentful-paint')[0];
            return { fcp: f ? f.startTime : null, dcl: n.domContentLoadedEventEnd, load: n.loadEventEnd,
                     sync: [...document.querySelectorAll('script[src]')].filter(s => !s.async && !s.defer && s.type !== 'module').map(s => s.getAttribute('src')),
                     gl: window.__lcGLStats ? __lcGLStats() : null }; })()""")
        except Exception as e: nav = {'fcp': None, 'dcl': 0, 'load': 0, 'sync': [], 'gl': None, 'crash': str(e)[:120]}
        rs = list(reqs.values())
        res = {'url': URL + q, 'phone': PHONE, 'fcp_ms': nav['fcp'] and round(nav['fcp']), 'dcl_ms': round(nav['dcl'] or 0), 'load_ms': round(nav['load'] or 0),
               'crash': nav.get('crash') or (str(st.get('err')) if st.get('err') else None), 'map_ready_s': t_map and round(t_map, 2), 'third_person_drawn_s': t_3d and round(t_3d, 2), 'req_at_3d': t_3d and n3d, 'mb_at_3d': t_3d and round(b3d / 1048576, 2), 'third_person_playable_s': playable and round(playable, 2), 'req_at_playable': n_play, 'mb_at_playable': round(b_play / 1048576, 2),
               'req_total': len(rs), 'mb_total': round(sum(r.get('bytes', 0) for r in rs) / 1048576, 2),
               'n404': sorted({r['url'].split('?')[0].replace(URL, '') for r in rs if r.get('status') == 404}),
               'failed': sorted({(r['url'].split('?')[0].replace(URL, ''), r['failed']) for r in rs if r.get('failed') and 'ERR_ABORTED' not in r['failed']}),
               'biggest': sorted(((round(r.get('bytes', 0) / 1024), r['url'].split('?')[0].replace(URL, '')) for r in rs), reverse=True)[:15],
               'by_type': {}, 'console_errors': errs[:20], 'sync_scripts': nav['sync'], 'gl': nav['gl'] and {k: nav['gl'].get(k) for k in ('texMB', 'texN', 'calls', 'sprites')}}
        for r in rs:
            k = r['url'].split('?')[0].rsplit('.', 1)[-1][:6] if '.' in r['url'].split('?')[0][-7:] else 'other'
            d = res['by_type'].setdefault(k, [0, 0]); d[0] += 1; d[1] += r.get('bytes', 0)
        bd = {}
        for r in rs:
            u = r['url'].split('?')[0].replace(URL, ''); parts = u.split('/'); k = '/'.join(parts[:3]) if u.startswith('assets/') else parts[0]
            d = bd.setdefault(k, [0, 0]); d[0] += 1; d[1] += r.get('bytes', 0)
        res['by_dir'] = [[k, v[0], round(v[1] / 1048576, 2)] for k, v in sorted(bd.items(), key=lambda kv: -kv[1][1])[:25]]
        res['by_type'] = {k: [v[0], round(v[1] / 1048576, 2)] for k, v in sorted(res['by_type'].items(), key=lambda kv: -kv[1][1])}
        b.close(); return res
r = run(); print(json.dumps(r, indent=1, default=list))
if OUT: open(OUT, 'w').write(json.dumps(r, indent=1, default=list))
