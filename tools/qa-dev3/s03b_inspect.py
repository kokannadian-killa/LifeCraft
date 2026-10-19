from lc import *
J = """(()=>{const q=(x,y)=>{const a=document.elementsFromPoint(x,y).slice(0,4).map(e=>e.tagName.toLowerCase()+(e.id?'#'+e.id:'')+(typeof e.className==='string'&&e.className?'.'+e.className.trim().split(/\\s+/).join('.'):''));return a};
const r=s=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();return [Math.round(b.left),Math.round(b.top),Math.round(b.right),Math.round(b.bottom),getComputedStyle(e).display]};
return {box:q(60,455),box2:q(30,470),hp:r('.hp-chip')||r('[class*=hp]'),pad:r('.dev-pad'),padW:r('[data-act=sim-step][data-id=w]'),note:r('.dev-note')||r('[class*=dev-banner]'),compass:r('.nordic-compass')}})()"""
with Session('03b-inspect') as s:
    p = s.page
    p.goto(BASE + '?dev=1', wait_until='load'); p.wait_for_timeout(4000)
    s.mark('2d', info=s.ev(J), hpcls=s.ev("(()=>{const e=[...document.querySelectorAll('*')].find(x=>x.children.length===0&&/♥/.test(x.textContent||''));return e?[e.tagName,e.className,e.parentElement.className]:null})()"))
    p.click('[data-act=zoom][data-id=in]'); p.wait_for_timeout(700); p.click('[data-act=zoom][data-id=in]'); p.wait_for_timeout(5000)
    s.mark('3d', info=s.ev(J)); s.shot('03b-3d-inspect')
