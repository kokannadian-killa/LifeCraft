from lc import *
def closeall(p, s):
    for k in range(6):
        b = p.query_selector('#modal:not([hidden]) button.primary, #modal:not([hidden]) [data-act=close]')
        if not b or not b.is_visible(): return
        b.click(); p.wait_for_timeout(900)
with Session('08-sanctum') as s:
    p = s.page
    p.goto(BASE + '?dev=1', wait_until='load'); p.wait_for_timeout(2500); closeall(p, s)
    s.timed('open Quests (sanctum) from dock', lambda: (p.click('[data-act=dock][data-id=sanctum]'), p.wait_for_selector('#view .hero', state='visible', timeout=10000)))
    p.wait_for_timeout(1000); s.shot('08-sanctum-top')
    s.mark('sanctum', imgs=s.broken_images(), txt=s.ev("document.getElementById('view').innerText.slice(0,500)"))
    # scroll the pane to bottom in 3 steps
    for i in range(3):
        s.ev("(()=>{const v=document.querySelector('.main');const sc=[...document.querySelectorAll('*')].filter(e=>e.scrollHeight>e.clientHeight+20&&/auto|scroll/.test(getComputedStyle(e).overflowY)&&e.closest('.main'));(sc[0]||document.scrollingElement).scrollBy(0,700)})()"); p.wait_for_timeout(700); s.shot(f'08-sanctum-scroll{i}')
    lvl0 = s.ev("[state.level,state.xp,state.coins,(state.history||[]).length]")
    q = s.ev("(()=>{const b=document.querySelector('#view [data-act=choose]');return b?b.dataset.id:null})()")
    s.mark('choose quest', id=q, before=lvl0)
    if q:
        s.ev("(id)=>{const b=document.querySelector('#view [data-act=choose][data-id=\"'+id+'\"]');b.scrollIntoView({block:'center'})}", q); p.wait_for_timeout(400)
        s.timed('choose (pin) quest', lambda: (p.click(f'#view [data-act=choose][data-id="{q}"]'), p.wait_for_timeout(800)))
        s.shot('08-pinned')
        rb = s.ev("(()=>{const b=document.querySelector('#view [data-act=record], #view [data-act=seal]');if(!b)return null;b.scrollIntoView({block:'center'});return b.dataset.act+':'+(b.dataset.id||'')})()")
        s.mark('record button', b=rb)
        if rb:
            act = rb.split(':')[0]
            t = time.time(); p.click(f'#view [data-act={act}] >> nth=0')
            try: p.wait_for_selector('#modal:not([hidden])', timeout=15000)
            except Exception: pass
            s.mark('record -> modal', ms=int((time.time()-t)*1000), txt=s.ev("document.getElementById('modal').hidden?null:document.getElementById('modal').innerText.slice(0,300)"))
            p.wait_for_timeout(1500); s.shot('08-record-modal')
            for k in range(6):
                b = p.query_selector('#modal:not([hidden]) button.primary')
                if not b or not b.is_visible(): break
                s.mark(f'modal {k}', txt=s.ev("document.getElementById('modal').innerText.slice(0,200)"), imgs=s.broken_images()); s.shot(f'08-modal-{k}'); b.click(); p.wait_for_timeout(1200)
    s.mark('after record', after=s.ev("[state.level,state.xp,state.coins,(state.history||[]).length]"))
    # guild hall
    s.ev("document.getElementById('modal').hidden=true")
    s.timed('open Guilds via More', lambda: (p.click('[data-act=dock][data-id=menu]'), p.wait_for_timeout(600), s.ev("[...document.querySelectorAll('#side button')].find(b=>/Guilds/.test(b.innerText)).click()"), p.wait_for_timeout(1000)))
    s.shot('08-guilds'); s.mark('guilds', imgs=s.broken_images(), txt=s.ev("document.getElementById('view').innerText.slice(0,300)"))
    s.timed('open Profile via More', lambda: (p.click('[data-act=dock][data-id=menu]'), p.wait_for_timeout(600), s.ev("[...document.querySelectorAll('#side button')].find(b=>/Profile/.test(b.innerText)).click()"), p.wait_for_timeout(1000)))
    s.shot('08-profile'); s.mark('profile', imgs=s.broken_images())
    s.timed('open Armory dock', lambda: (p.click('[data-act=dock][data-id=armory]'), p.wait_for_timeout(1200)))
    s.shot('08-armory'); s.mark('armory', imgs=s.broken_images(), txt=s.ev("document.getElementById('view').innerText.slice(0,300)"))
    s.timed('open Skill tree via More', lambda: (p.click('[data-act=dock][data-id=menu]'), p.wait_for_timeout(600), s.ev("[...document.querySelectorAll('#side button')].find(b=>/Skill tree/.test(b.innerText)).click()"), p.wait_for_timeout(1000)))
    s.shot('08-skills'); s.mark('skills', imgs=s.broken_images())
    s.timed('open Market via More', lambda: (p.click('[data-act=dock][data-id=menu]'), p.wait_for_timeout(600), s.ev("[...document.querySelectorAll('#side button')].find(b=>/Market/.test(b.innerText)).click()"), p.wait_for_timeout(1000)))
    s.shot('08-market'); s.mark('market', imgs=s.broken_images())
