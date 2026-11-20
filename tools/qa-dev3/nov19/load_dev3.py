"""Taskbot QA nov19: cold + warm load of a deployed LifeCraft host, Pixel 7 emulation, Lee Ridge GPS.
Usage: python3 load_dev3.py [url] [--throttle] [--out file.json] [--shots dir]
--throttle: 4x CPU + DevTools 'Fast 4G' (9 Mbit/s, 165 ms RTT). Without it: box network/CPU (shared box, noisy).
Returning player (character made, tour done) seeded first; cold = cleared HTTP cache; warm = reload in the same context."""
import json, sys, time, re
from playwright.sync_api import sync_playwright
a = sys.argv[1:]; URL = (a[0] if a and not a[0].startswith('--') else 'https://dev3.lifecraft.world/').rstrip('/') + '/'
opt = lambda k, d: a[a.index(k) + 1] if k in a else d
THR = '--throttle' in a; OUT = opt('--out', ''); SHOTS = opt('--shots', '')
LAT, LNG = 53.46739, -113.44159
def avail(): return int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read()).group(1)) / 2**20
POLL = """() => { try { const s = window.__lcGLStats && __lcGLStats(); return {
 shell: !!document.querySelector('#world') && document.querySelector('#world').children.length > 0,
 fn: typeof setZoom === 'function' && typeof geo !== 'undefined',
 ready: !!(window.LifeCraftMap && LifeCraftMap.dataReady),
 spawns: typeof FIELD !== 'undefined' ? FIELD.hordes.filter(h => h.spawn).length : -1,
 gl: !!(s && s.frame > 3 && typeof gl3d !== 'undefined' && gl3d.full),
 av: !!(typeof gl3d !== 'undefined' && gl3d.stats && gl3d.stats.avatar3d) }; } catch (e) { return { err: String(e) }; } }"""
def measure(c, pg, label):
    cdp = c.new_cdp_session(pg); cdp.send('Network.enable')
    if THR:
        cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
        cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 165, 'downloadThroughput': int(9e6 / 8), 'uploadThroughput': int(1.5e6 / 8)})
    if label == 'cold': cdp.send('Network.clearBrowserCache')
    reqs = {}
    cdp.on('Network.requestWillBeSent', lambda e: reqs.setdefault(e['requestId'], {'url': e['request']['url'], 't': e['timestamp'], 'type': e.get('type')}))
    def resp(e):
        r = reqs.setdefault(e['requestId'], {'url': e['response']['url']}); h = {k.lower(): v for k, v in e['response']['headers'].items()}
        r.update(status=e['response']['status'], cache=h.get('cache-control', ''), enc=h.get('content-encoding', ''), fromcache=e['response'].get('fromDiskCache') or e['response'].get('fromServiceWorker'), cf=h.get('cf-cache-status', ''))
    cdp.on('Network.responseReceived', resp)
    def fin(e):
        r = reqs.get(e['requestId'])
        if r is not None: r['bytes'] = e['encodedDataLength']; r['end'] = e['timestamp']
    cdp.on('Network.loadingFinished', fin)
    cdp.on('Network.requestServedFromCache', lambda e: reqs.get(e['requestId']) is not None and reqs[e['requestId']].update(memcache=True))
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.on('console', lambda m: m.type == 'error' and errs.append(m.text[:200]))
    w0 = time.time(); pg.goto(URL + '?intro=0', wait_until='commit')
    T = {}; st = {}; zoomed = False
    def snap(k):
        if SHOTS:
            try: pg.screenshot(path=f'{SHOTS}/load-{"thr" if THR else "fast"}-{label}-{k}.jpg', type='jpeg', quality=55, scale='css', timeout=15000)
            except Exception: pass
    while time.time() - w0 < 150:
        try: st = pg.evaluate(POLL)
        except Exception as e: st = {'err': str(e)[:100]}
        t = round(time.time() - w0, 2)
        for k in ('shell', 'ready', 'gl', 'av'):
            if st.get(k) and k not in T: T[k] = t; T[k + '_req'] = len(reqs); T[k + '_mb'] = round(sum(r.get('bytes', 0) for r in reqs.values()) / 2**20, 2); snap(k)
        if st.get('spawns', -1) > 0 and 'spawns' not in T: T['spawns'] = t
        if st.get('fn') and not zoomed:
            try: pg.evaluate("geo.target=null;setZoom(18)"); zoomed = True; T['zoom_called'] = t
            except Exception: pass
        if 'gl' in T and 'av' in T and 'ready' in T: break
        time.sleep(0.1)
    T['playable'] = max(T.get('gl', 999), T.get('av', 999), T.get('ready', 999))
    pg.wait_for_timeout(8000)
    nav = pg.evaluate("""(() => { const n = performance.getEntriesByType('navigation')[0] || {}; const f = performance.getEntriesByName('first-contentful-paint')[0];
      const lcp = (window.__lcp || 0);
      return { ttfb: n.responseStart, fcp: f ? f.startTime : null, lcp, dcl: n.domContentLoadedEventEnd, load: n.loadEventEnd,
        sync: [...document.querySelectorAll('script[src]')].filter(s => !s.async && !s.defer && s.type !== 'module').map(s => s.getAttribute('src').split('?')[0]),
        css: [...document.querySelectorAll('link[rel=stylesheet]')].map(l => l.getAttribute('href').split('?')[0]),
        lt: (window.__lt || []).reduce((a, x) => a + x, 0), ltn: (window.__lt || []).length, ltmax: Math.max(0, ...(window.__lt || [])),
        gl: window.__lcGLStats ? (({ texMB, texN, calls, sprites }) => ({ texMB, texN, calls, sprites }))(__lcGLStats()) : null }; })()""")
    rs = [r for r in reqs.values() if r.get('url','').startswith('http')]; tot = sum(r.get('bytes', 0) for r in rs)
    host = URL.split('/')[2]
    def short(u): return u.split('?')[0].replace(URL, '')
    by = {}
    for r in rs:
        u = short(r['url']); k = ('ext:' + r['url'].split('/')[2]) if host not in r['url'] else ('/'.join(u.split('/')[:3]) if u.startswith('assets/') or u.startswith('art/') else u.split('/')[0] or 'index')
        d = by.setdefault(k, [0, 0]); d[0] += 1; d[1] += r.get('bytes', 0)
    res = dict(label=label, throttled=THR, url=URL, **{k: (round(v) if isinstance(v, float) else v) for k, v in nav.items()}, T=T, final_state=st,
               req_total=len(rs), mb_total=round(tot / 2**20, 2), from_cache=sum(1 for r in rs if r.get('fromcache') or r.get('memcache')),
               errors=errs[:10], n4xx=sorted({str(r.get('status')) + ' ' + short(r['url']) for r in rs if (r.get('status') or 0) >= 400}),
               biggest=sorted(((round(r.get('bytes', 0) / 1024), short(r['url']), r.get('enc', ''), r.get('cache', '')[:40]) for r in rs), reverse=True)[:20],
               by_dir=[[k, v[0], round(v[1] / 2**20, 2)] for k, v in sorted(by.items(), key=lambda kv: -kv[1][1])[:20]],
               by_type={}, uncompressed_text=sorted({short(r['url']) for r in rs if re.search(r'\.(js|css|json|html|svg)$', r['url'].split('?')[0]) and host in r['url'] and not r.get('enc') and r.get('bytes', 0) > 20000})[:20],
               no_cache_assets=sorted({(short(r['url']), r.get('cache', '')) for r in rs if host in r['url'] and re.search(r'(no-cache|max-age=0|^$)', r.get('cache', '')) and r.get('bytes', 0) > 30000})[:20])
    for r in rs:
        k = r.get('type') or 'other'; d = res['by_type'].setdefault(k, [0, 0]); d[0] += 1; d[1] += r.get('bytes', 0)
    res['by_type'] = {k: [v[0], round(v[1] / 2**20, 2)] for k, v in sorted(res['by_type'].items(), key=lambda kv: -kv[1][1])}
    cdp.detach(); return res
w = 0
while avail() < 4 and w < 1200: time.sleep(15); w += 15
with sync_playwright() as p:
    dev = dict(p.devices['Pixel 7']); dev.pop('default_browser_type', None)
    b = p.chromium.launch(args=['--renderer-process-limit=1', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    c = b.new_context(**dev, geolocation={'latitude': LAT, 'longitude': LNG, 'accuracy': 5}, permissions=['geolocation'])
    c.add_init_script("window.__lt=[];try{new PerformanceObserver(l=>{for(const e of l.getEntries())__lt.push(Math.round(e.duration))}).observe({type:'longtask',buffered:true});new PerformanceObserver(l=>{for(const e of l.getEntries())window.__lcp=Math.round(e.startTime)}).observe({type:'largest-contentful-paint',buffered:true})}catch(e){}")
    pg = c.new_page(); pg.goto(URL + '?intro=0'); pg.wait_for_timeout(1500)
    try:
        pg.fill('form.create input[name=name]', 'Ko', timeout=15000); pg.click('.class-card[data-id=Sorcerer]', force=True)
        pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(800); pg.evaluate("state.toured=true;save()")
    except Exception as e: print('create skipped', str(e)[:100])
    pg.close()
    out = []
    pg = c.new_page(); out.append(measure(c, pg, 'cold')); pg.close()
    pg = c.new_page(); out.append(measure(c, pg, 'warm')); pg.close()
    b.close()
print(json.dumps(out, indent=1, default=list))
if OUT: open(OUT, 'w').write(json.dumps(out, indent=1, default=list))
