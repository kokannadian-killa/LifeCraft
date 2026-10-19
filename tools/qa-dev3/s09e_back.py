from lc import *
with Session('09e-defeat-back-debug') as s:
    p = s.page
    p.goto(BASE + '?dev=1', wait_until='load'); p.wait_for_timeout(2500)
    s.ev("document.getElementById('modal').hidden=true;battle=null")
    s.ev("""(()=>{window.__ob=[];const o=openBattle;openBattle=function(id){__ob.push({id,gated:world.gated,walk:!!geo.walk,stack:new Error().stack.split('\\n').slice(1,5).join(' | ')});return o.apply(this,arguments)};})()""")
    h = s.ev("(()=>{initHordes();const me=stand();return FIELD.hordes.map(h=>({id:h.id,d:Math.round(meters(me,h)),lat:h.lat,lng:h.lng})).sort((a,b)=>a.d-b.d)[0]})()")
    s.ev("(h)=>walkTo({lat:h.lat,lng:h.lng})", h)
    p.wait_for_selector('#modal .lc3d', timeout=60000)
    p.wait_for_function("!geo.walk", timeout=30000)
    s.mark('opened; walk finished', ob=s.ev("__ob"), d=s.ev("(h)=>Math.round(meters(stand(),h))", h))
    p.wait_for_selector('#modal .lc-defeat', timeout=120000)
    s.ev("__ob.length=0"); p.click('#modal button:has-text("Back to the map")'); p.wait_for_timeout(3000)
    s.mark('after Back', ob=s.ev("__ob"), battle=s.ev("!!battle"), hidden=s.ev("document.getElementById('modal').hidden"), gated=s.ev("world.gated"))
    s.shot('09e-after-back')
