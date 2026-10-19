from lc import *
with Session('06b-options-layout') as s:
    p = s.page
    p.goto(BASE + '?dev=1', wait_until='load'); p.wait_for_timeout(2500)
    for v in ['options', 'sanctum', 'profile', 'armory', 'guilds', 'market', 'skills', 'lens']:
        t = time.time()
        s.ev(f"(()=>{{ui.view='{v}';render();}})()") if s.ev("typeof render==='function'") else None
        p.wait_for_timeout(1200)
        s.mark(f'view {v}', ms=int((time.time()-t)*1000), o=s.overflow(), imgs=s.broken_images(),
               w=s.ev("(()=>{const v=document.getElementById('view');const r=v.getBoundingClientRect();const c=v.firstElementChild;const cr=c?c.getBoundingClientRect():null;return {view:[Math.round(r.left),Math.round(r.right)],first:cr?[c.className,Math.round(cr.left),Math.round(cr.right),Math.round(c.scrollWidth)]:null}})()"))
        s.shot(f'06b-view-{v}')
