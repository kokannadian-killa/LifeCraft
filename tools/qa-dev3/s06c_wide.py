from lc import *
J = """(()=>{const v=document.getElementById('view');const out=[];v.querySelectorAll('*').forEach(el=>{const r=el.getBoundingClientRect();if(r.right>414&&r.width>0){const cs=getComputedStyle(el);out.push([el.tagName.toLowerCase()+'.'+(typeof el.className==='string'?el.className.trim().replace(/\\s+/g,'.'):''),Math.round(r.left),Math.round(r.right),Math.round(r.width),cs.whiteSpace,cs.minWidth,cs.width,cs.display,cs.flexWrap,(el.innerText||'').slice(0,40)])}});return out.slice(0,25)})()"""
with Session('06c-wide') as s:
    p = s.page
    p.goto(BASE + '?dev=1', wait_until='load'); p.wait_for_timeout(2500)
    for v in ['options', 'armory', 'skills', 'sanctum']:
        s.ev(f"(()=>{{ui.view='{v}';render();}})()"); p.wait_for_timeout(1000)
        s.mark(f'wide {v}', w=s.ev(J))
