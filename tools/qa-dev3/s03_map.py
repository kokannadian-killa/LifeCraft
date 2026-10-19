from lc import *
with Session('03-map') as s:
    p = s.page
    s.timed('goto ?dev=1 load', lambda: p.goto(BASE + '?dev=1', wait_until='load'))
    s.timed('map view: Map tab click', lambda: (p.wait_for_selector('nav >> text=Map', timeout=15000), p.click('.tabbar >> text=Map') if p.query_selector('.tabbar') else p.click('text=Map >> nth=-1')))
    p.wait_for_timeout(2500)
    s.mark('geo', g=s.ev("({mode:geoMode(),pos:stand(),gps:geo.gps,note:geo.note,zoom:typeof world!=='undefined'?world.z:null,hordes:FIELD.hordes.length,near:FIELD.hordes.map(h=>Math.round(meters(stand(),h))).sort((a,b)=>a-b).slice(0,5),gl:!!window.__lcGLStats})"))
    s.mark('fps idle', fps=s.fps(3000), lt=s.lt())
    s.shot('03-map-idle'); s.mark('broken', imgs=s.broken_images())
    # zoom controls
    for sel in ['[data-act=zoom-in]', '[aria-label*="Zoom in" i]']:
        if p.query_selector(sel): s.timed('zoom in x2', lambda: (p.click(sel), p.wait_for_timeout(600), p.click(sel))); break
    p.wait_for_timeout(2000); s.shot('03-map-zoomed'); s.mark('zoom', z=s.ev("typeof world!=='undefined'?world.z:null"))
    # keyboard walk north 6 s
    t0 = s.lt()['now']; start = s.ev("stand()")
    p.keyboard.down('w'); p.wait_for_timeout(6000); p.keyboard.up('w')
    p.wait_for_timeout(800)
    end = s.ev("stand()"); s.mark('keyboard walk W 6s', moved_m=s.ev("([a,b])=>Math.round(meters(a,b)*10)/10", [start, end]), lt=s.lt(t0))
    s.shot('03-map-after-kbwalk')
    # tap-to-move: tap 120 px above centre
    W, H = 412, 839; t0 = s.lt()['now']; start = s.ev("stand()")
    s.timed('tap-to-move walk settles', lambda: (p.touchscreen.tap(W//2 + 40, H//2 - 140), p.wait_for_function("!geo.walk && !geo.raf", timeout=30000)))
    end = s.ev("stand()"); s.mark('tap walk', moved_m=s.ev("([a,b])=>Math.round(meters(a,b)*10)/10", [start, end]), lt=s.lt(t0))
    s.mark('fps after walk', fps=s.fps(3000))
    s.shot('03-map-after-tap'); s.mark('broken', imgs=s.broken_images(), o=s.overflow())
    s.mark('gl', gl=s.ev("window.__lcGLStats?__lcGLStats():null"), osm=s.ev("performance.getEntriesByType('resource').filter(e=>e.name.includes('/api/osm')).map(e=>[e.name.slice(-40),Math.round(e.duration),e.responseStatus])"))
