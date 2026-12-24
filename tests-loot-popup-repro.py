# WIP reproduction, not a pass/fail test yet: stands between two caches, taps "Keep the reward" and logs when the next loot popup opens.
# Seen Dec 24 on c18c8a16b: Keep closes the popup, and the next one opens about 70 ms later in the same spot.
# Run against a server that has the art: LC_URL=http://127.0.0.1:PORT/ python3 tests-loot-popup-repro.py
import os, json, time, sys
from playwright.sync_api import sync_playwright
U=os.environ.get('LC_URL','http://127.0.0.1:18765/')
TOUCH=os.environ.get('TOUCH','1')=='1'
with sync_playwright() as p:
    b=p.chromium.launch()
    c=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=2)
    c.route('**/api/interpreter', lambda r: r.fulfill(status=200, content_type='application/json', body='{"elements":[]}'))
    c.route('**/api/osm*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"f":[]}'))
    pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(U+'?dev=0'); pg.wait_for_timeout(1500)
    pg.fill('form.create input[name=name]','Pop'); pg.click('.class-card[data-id=Sorcerer]',force=True); pg.click('form.create button[type=submit]',force=True); pg.wait_for_timeout(800)
    pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;document.getElementById('modal').innerHTML=''")
    pg.wait_for_timeout(5000)
    # find two caches within 40 m of each other and stand between them
    spot=pg.evaluate("""(()=>{const cs=FIELD.caches.filter(c=>!c.tour);for(const a of cs)for(const d of cs){if(a!==d&&meters(a,d)<90)return {lat:(a.lat+d.lat)/2,lng:(a.lng+d.lng)/2,a:a.id,b:d.id,sep:Math.round(meters(a,d))}}return null})()""")
    print('spot',spot)
    pg.evaluate("window.__log=[];const m=document.getElementById('modal');new MutationObserver(()=>{__log.push([Math.round(performance.now()),m.hidden,(m.querySelector('h2')||{}).textContent||'',(m.querySelector('.eyebrow')||{}).textContent||''])}).observe(m,{attributes:true,childList:true,subtree:false});for(const t of ['pointerdown','pointerup','click','touchstart','touchend'])document.addEventListener(t,e=>{const k=e.target.closest&&e.target.closest('#modal [data-act]');__log.push([Math.round(performance.now()),t,k?k.dataset.act+'|'+k.textContent.trim():(e.target.id||e.target.className||e.target.tagName)])},true)")
    pg.evaluate(f"geo.pos={{lat:{spot['lat']},lng:{spot['lng']}}}; if(geo.target!==undefined) geo.target=null;")
    # wait for first popup
    for i in range(40):
        pg.wait_for_timeout(250)
        st=pg.evaluate("(()=>{const m=document.getElementById('modal');return [m.hidden,(m.querySelector('h2')||{}).textContent,(m.querySelector('.eyebrow')||{}).textContent]})()")
        if not st[0] and st[1]: break
    print('first',st, i)
    pg.wait_for_timeout(1500)
    btn=pg.query_selector('#modal [data-act=close]')
    print('btn', btn and btn.text_content())
    box=btn.bounding_box()
    t0=pg.evaluate("Math.round(performance.now())")
    if TOUCH: pg.touchscreen.tap(box['x']+box['width']/2, box['y']+box['height']/2)
    else: pg.mouse.click(box['x']+box['width']/2, box['y']+box['height']/2)
    for i in range(16):
        pg.wait_for_timeout(250)
        st=pg.evaluate("(()=>{const m=document.getElementById('modal');return [Math.round(performance.now()),m.hidden,(m.querySelector('h2')||{}).textContent,(m.querySelector('.eyebrow')||{}).textContent]})()")
        print(' after', st[0]-t0, st[1:])
    print(json.dumps(pg.evaluate("__log")))
    print(pg.evaluate("JSON.stringify({claims:Object.keys(state.claims||{}), near:FIELD.caches.map(c=>[c.id,Math.round(meters(stand(),c))]).filter(x=>x[1]<80), fx: window.__lcFx && [...__lcFx.chests.keys()].length})"))
    pg.screenshot(path='popup-after-keep.png')
    b.close()
    print(errs)
