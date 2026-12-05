"""Intro film checks on a deployed host: plays once, Skip for everyone, 720p source, muted when Sound is off,
first-frame time on Pixel 7 slow 4G. navigator.webdriver is hidden so the real-visitor path runs (no ?intro hook).
Run: python3 tools/qa-dev3/dec5/intro_check.py URL OUT.json SHOTDIR"""
import json, sys, time
from playwright.sync_api import sync_playwright
URL, OUT, SHOTS = sys.argv[1].rstrip('/') + '/', sys.argv[2], sys.argv[3]
R = {}
HIDE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false });"
INFO = """(() => { const r = document.getElementById('intro'); if (!r) return null; const v = r.querySelector('video'), s = r.querySelector('.intro-skip'), b = r.querySelector('.intro-begin');
  return { state: r.dataset.state || '', end: r.dataset.end || '', src: v.currentSrc || v.querySelector('source').src, muted: v.muted, volume: v.volume, paused: v.paused, ready: v.readyState,
           t: v.currentTime, h: v.videoHeight, skip: !!s && s.offsetParent !== null, begin: !!b && !b.hidden, beginText: b ? b.innerText : '' }; })()"""
with sync_playwright() as pw:
    br = pw.chromium.launch(headless=True, args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
    def ctx(throttle=False, autoplay=True):
        b = br if autoplay else blocked
        c = b.new_context(viewport={'width': 412, 'height': 915}, device_scale_factor=2.625, is_mobile=True, has_touch=True,
                          geolocation={'latitude': 53.46739, 'longitude': -113.44159, 'accuracy': 5}, permissions=['geolocation'])
        c.add_init_script(HIDE); pg = c.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)[:150]))
        if throttle:
            cdp = c.new_cdp_session(pg); cdp.send('Network.enable')
            cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 165, 'downloadThroughput': 9e6 / 8, 'uploadThroughput': 1.5e6 / 8})
            cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
        return c, pg
    blocked = pw.chromium.launch(headless=True, args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=document-user-activation-required'])
    # 1) first visit (autoplay allowed): intro shows, 720p, Skip visible
    c, pg = ctx(); pg.goto(URL); pg.wait_for_timeout(3000); R['first_visit'] = pg.evaluate(INFO)
    pg.screenshot(path=f'{SHOTS}/intro-first-visit.jpg', type='jpeg', quality=60, scale='css')
    try: pg.click('#intro .intro-skip', timeout=3000); pg.wait_for_timeout(1200)
    except Exception as e: R['skip_err'] = str(e)[:150]
    R['after_skip'] = {'intro_gone': pg.evaluate("!document.getElementById('intro')"), 'seen': pg.evaluate("localStorage.getItem('lifecraft.introSeen')"),
                       'game_visible': pg.evaluate("!document.documentElement.classList.contains('intro-on')")}
    pg.reload(); pg.wait_for_timeout(2500); R['second_visit_intro'] = pg.evaluate(INFO)
    pg.goto(URL + '?intro=1'); pg.wait_for_timeout(2500); R['replay_hook'] = pg.evaluate(INFO); R['errors_1'] = pg.errs; c.close()
    # 2) autoplay blocked (a real phone without a gesture): Tap to begin + Skip both shown
    c, pg = ctx(autoplay=False); pg.goto(URL); pg.wait_for_timeout(3000); R['blocked_autoplay'] = pg.evaluate(INFO)
    pg.screenshot(path=f'{SHOTS}/intro-blocked-autoplay.jpg', type='jpeg', quality=60, scale='css'); c.close()
    # 3) sound OFF save: film muted, no Tap-to-begin needed
    c, pg = ctx(autoplay=False); pg.goto(URL + '?intro=0'); pg.wait_for_timeout(800)
    pg.evaluate("localStorage.setItem('lifecraft.v1.sanctum', JSON.stringify({name:'Mute', className:'Sorcerer', level:1, begun:true, toured:true, sound:false}))")
    pg.goto(URL); pg.wait_for_timeout(3000); R['sound_off'] = pg.evaluate(INFO)
    pg.screenshot(path=f'{SHOTS}/intro-sound-off.jpg', type='jpeg', quality=60, scale='css'); c.close()
    # 4) Pixel 7 slow 4G cold: time to intro first frame, time to skip -> game
    c, pg = ctx(throttle=True); t0 = time.time(); pg.goto(URL, wait_until='commit'); first = None; skipv = None
    while time.time() - t0 < 40:
        i = pg.evaluate(INFO)
        if i and skipv is None and i['skip']: skipv = round(time.time() - t0, 2)
        if i and i['ready'] >= 2 and first is None: first = round(time.time() - t0, 2)
        if (first and skipv) or (i and i['end']): break
        pg.wait_for_timeout(200)
    R['slow4g'] = {'skip_visible_s': skipv, 'first_frame_s': first, 'info': pg.evaluate(INFO)}
    c.close(); br.close(); blocked.close()
json.dump(R, open(OUT, 'w'), indent=1); print(json.dumps(R, indent=1))
