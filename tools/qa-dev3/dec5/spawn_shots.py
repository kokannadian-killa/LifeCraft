"""Map screenshots of spawns on dev3 (sheet closed): flat z17 at ~15 s (cells loading) and after dataReady, plus 3D."""
import sys, time
from playwright.sync_api import sync_playwright
URL = 'https://dev3.lifecraft.world/'; SH = sys.argv[1]
with sync_playwright() as p:
    dev = dict(p.devices['Pixel 7']); dev.pop('default_browser_type', None)
    b = p.chromium.launch(args=['--renderer-process-limit=1', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    c = b.new_context(**dev, geolocation={'latitude': 53.46739, 'longitude': -113.44159, 'accuracy': 5}, permissions=['geolocation'])
    pg = c.new_page(); pg.goto(URL + '?intro=0'); pg.wait_for_timeout(1500)
    pg.fill('form.create input[name=name]', 'Ko'); pg.click('.class-card[data-id=Sorcerer]', force=True); pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(800)
    pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;HORDE_CONFIG.triggerRange=-1;ui.sheet=false;render();setZoom(16)")
    t0 = time.time(); shot = False
    while time.time() - t0 < 240:
        if not shot and time.time() - t0 > 15: pg.screenshot(path=f'{SH}/spawns-map-15s.jpg', type='jpeg', quality=60, scale='css'); shot = True
        if pg.evaluate("!!LifeCraftMap.dataReady"): break
        pg.wait_for_timeout(2000)
    pg.wait_for_timeout(5000); print('ready after', round(time.time() - t0))
    pg.screenshot(path=f'{SH}/spawns-map-ready.jpg', type='jpeg', quality=60, scale='css')
    pg.evaluate("setZoom(18)"); pg.wait_for_timeout(10000); pg.screenshot(path=f'{SH}/spawns-3d-ready.jpg', type='jpeg', quality=60, scale='css')
    b.close()
