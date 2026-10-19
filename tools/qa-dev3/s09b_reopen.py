from lc import *
with Session('09b-reopen-debug') as s:
    p = s.page
    p.goto(BASE + '?dev=1', wait_until='load'); p.wait_for_timeout(2500)
    s.ev("document.getElementById('modal').hidden=true;battle=null")
    s.ev("""(()=>{window.__ob=[];const o=openBattle;openBattle=function(id){__ob.push({id,gated:world.gated,stack:new Error().stack.split('\\n').slice(1,6).join(' | ')});return o.apply(this,arguments)};})()""")
    h = s.ev("(()=>{initHordes();const me=stand();return FIELD.hordes.filter(h=>!state.claims['horde-'+h.id]).map(h=>({id:h.id,d:Math.round(meters(me,h)),lat:h.lat,lng:h.lng})).sort((a,b)=>a.d-b.d)[0]})()")
    s.mark('stand on horde?', h=h)
    if h['d'] > 30: s.ev("(h)=>walkTo({lat:h.lat,lng:h.lng})", h)
    else: s.ev("(h)=>{world.gated='';checkHorde()}", h)
    p.wait_for_selector('#modal .lc3d', timeout=60000); p.wait_for_timeout(800)
    s.mark('opened', ob=s.ev("__ob"), gated=s.ev("world.gated"))
    s.ev("__ob.length=0; document.querySelector('#modal [data-act=leave-battle]').click()"); p.wait_for_timeout(2500)
    s.mark('after leave', ob=s.ev("__ob"), gated=s.ev("world.gated"), battle=s.ev("!!battle"), hidden=s.ev("document.getElementById('modal').hidden"))
