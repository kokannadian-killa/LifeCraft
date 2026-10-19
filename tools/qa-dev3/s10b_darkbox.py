from lc import *
J = """(()=>{const pts=[[40,600],[80,610],[140,620],[60,735],[100,745]];return pts.map(([x,y])=>[x,y,document.elementsFromPoint(x,y).slice(0,3).map(e=>e.tagName.toLowerCase()+(e.id?'#'+e.id:'')+(typeof e.className==='string'&&e.className?'.'+e.className.trim().split(/\\s+/).slice(0,3).join('.'):'')+'['+getComputedStyle(e).backgroundColor+']')])})()"""
with Session('10b-darkbox') as s:
    p = s.page
    p.goto(BASE + '?dev=0&intro=0', wait_until='load'); p.wait_for_timeout(3000)
    s.ev("document.getElementById('modal').hidden=true;battle=null")
    p.click('[data-act=zoom][data-id=in]'); p.wait_for_timeout(600); p.click('[data-act=zoom][data-id=in]'); p.wait_for_timeout(3000)
    lat = LAT
    for i in range(12):
        lat += 1.4/111320; s.ctx.set_geolocation({'latitude': lat, 'longitude': LNG, 'accuracy': 5}); p.wait_for_timeout(1000)
        if i in (3, 7, 11):
            s.mark(f'pts {i}', pts=s.ev(J), sat=s.ev("(()=>{const b=document.getElementById('lc-satchel');if(!b)return null;const r=b.getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom),getComputedStyle(b).display,getComputedStyle(b).visibility,b.textContent]})()"))
            s.shot(f'10b-walk-{i}')
