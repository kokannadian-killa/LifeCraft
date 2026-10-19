from lc import *
import math
with Session('10-gps-walk') as s:
    p = s.page
    s.timed('goto ?dev=0&intro=0 load', lambda: p.goto(BASE + '?dev=0&intro=0', wait_until='load'))
    p.wait_for_timeout(4000)
    s.mark('mode', mode=s.ev("geoMode()"), dev=s.ev("document.body.classList.contains('dev')"), pos=s.ev("stand()"), note=s.ev("geo.note"))
    s.ev("document.getElementById('modal').hidden=true;battle=null")
    s.shot('10-gps-start')
    # zoom into 3D chase view like a phone user
    p.click('[data-act=zoom][data-id=in]'); p.wait_for_timeout(600); p.click('[data-act=zoom][data-id=in]'); p.wait_for_timeout(3000)
    lt0 = s.lt()['now']
    lat, lng = LAT, LNG; step = 1.4 / 111320.0; lagm = []; gates = []
    for i in range(45):
        lat += step  # due north 1.4 m/s
        s.ctx.set_geolocation({'latitude': lat, 'longitude': lng, 'accuracy': 5}); p.wait_for_timeout(1000)
        if i % 5 == 4:
            st = s.ev("(f)=>({lag:Math.round(meters(stand(),f)*10)/10,battle:!!battle,modal:!document.getElementById('modal').hidden})", {'lat': lat, 'lng': lng})
            lagm.append(st['lag'])
            if st['battle'] or st['modal']:
                gates.append(i); s.shot(f'10-gps-gate-{i}'); s.ev("document.querySelector('#modal [data-act=leave-battle]')&&document.querySelector('#modal [data-act=leave-battle]').click()"); p.wait_for_timeout(500)
                b = p.query_selector('#modal:not([hidden]) button.primary, #modal:not([hidden]) [data-act=close]')
                if b and b.is_visible(): b.click()
        if i == 20: s.shot('10-gps-walking')
    s.mark('gps walk 63 m north @1.4 m/s', lag_m=lagm, gates=gates, lt=s.lt(lt0), fps=s.fps(3000), moved=s.ev("(f)=>Math.round(meters(stand(),f))", {'lat': LAT, 'lng': LNG}))
    s.shot('10-gps-end'); s.mark('broken', imgs=s.broken_images())
