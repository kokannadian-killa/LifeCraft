from lc import *
def st(p): return p.evaluate("JSON.parse(localStorage.getItem('lifecraft.v1.sanctum')||'null')")
with Session('02-create', fresh=True) as s:
    p = s.page
    s.timed('goto ?dev=1 load', lambda: p.goto(BASE + '?dev=1', wait_until='load'))
    s.timed('create form visible', lambda: p.wait_for_selector('form.create', state='visible'))
    s.mark('intro present?', intro=s.ev("!!document.getElementById('intro')"))
    p.wait_for_timeout(1500); s.shot('02-create-sheet')
    s.mark('overflow', o=s.overflow())
    s.mark('create sheet geometry', g=s.ev("(()=>{const f=document.querySelector('form.create');const r=f.getBoundingClientRect();const cs=getComputedStyle(f);return {top:r.top,left:r.left,w:r.width,h:r.height,sh:f.scrollHeight,ch:f.clientHeight,pad:cs.padding,overflowY:cs.overflowY,cards:document.querySelectorAll('.class-card').length}})()"))
    p.fill('form.create input[name=name]', 'Ko QA')
    p.click('[data-act=pick-gender][data-id=female]')
    card = p.locator('.class-card[data-id=Sorcerer]'); card.scroll_into_view_if_needed(); card.click()
    p.wait_for_timeout(500); s.shot('02-create-filled')
    s.timed('submit create -> state saved', lambda: (p.click('form.create button[type=submit]'), p.wait_for_function("(JSON.parse(localStorage.getItem('lifecraft.v1.sanctum')||'null')||{}).className", timeout=15000)))
    p.wait_for_timeout(1200); s.shot('02-after-create')
    sv = st(p); s.mark('saved', name=sv.get('name'), cls=sv.get('className'), g=sv.get('gender'), lvl=sv.get('level'))
    # tour
    for i in range(16):
        sv = st(p)
        if sv.get('toured'): break
        coach = p.inner_text('#coach') if p.query_selector('#coach') and p.is_visible('#coach') else ''
        modal = p.inner_text('#modal')[:160] if p.is_visible('#modal') else ''
        s.mark(f'tour {i}', coach=coach[:160], modal=modal); s.shot(f'02-tour-{i:02d}')
        t = time.time()
        if p.is_visible('[data-act=tour-practice]'): p.click('[data-act=tour-practice]'); p.wait_for_timeout(3000)
        elif p.is_visible('[data-act=tour-next]'): p.click('[data-act=tour-next]')
        elif 'PIN IT' in coach: s.ev("document.getElementById('modal').hidden=true"); p.click('[data-act=choose] >> nth=0')
        elif 'THE LENS' in coach: s.ev("document.getElementById('modal').hidden=true"); p.click('[data-act=field-cache] >> nth=0', force=True)
        elif 'A HALL' in coach: s.ev("document.getElementById('modal').hidden=true"); p.click('[data-act=join-guild] >> nth=0')
        else:
            c = p.query_selector('#modal [data-act=close]')
            if c and c.is_visible(): c.click()
            else: s.ev("document.getElementById('modal').hidden=true")
        s.mark(f'tour {i} action', ms=int((time.time()-t)*1000))
        p.wait_for_timeout(800)
    s.mark('tour done', toured=st(p).get('toured'))
    p.wait_for_timeout(1000); s.shot('02-after-tour'); s.mark('broken', imgs=s.broken_images(), o=s.overflow())
