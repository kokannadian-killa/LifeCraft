from lc import *
with Session('06-settings') as s:
    p = s.page
    p.goto(BASE + '?dev=1', wait_until='load'); p.wait_for_timeout(3000)
    s.mark('scares key at boot', v=s.ev("localStorage.getItem('lifecraft.scares')"), battle=s.ev("LCBattle.scareLevel()"), map=s.ev("window.LifeCraftMap&&LifeCraftMap.scareLevel?LifeCraftMap.scareLevel():null"))
    s.timed('open More menu', lambda: (p.click('[data-act=dock][data-id=menu]'), p.wait_for_timeout(800)))
    s.shot('06-more-menu'); s.mark('menu text', txt=s.ev("document.body.innerText.slice(0,0)+((document.querySelector('#side')||{}).innerText||'').slice(0,400)"))
    s.timed('open Options', lambda: (s.ev("(()=>{const b=[...document.querySelectorAll('[data-act=view][data-id=options], button')].find(b=>b.dataset.id==='options'||/^\\s*Options/.test(b.innerText));b.click()})()"), p.wait_for_selector('[data-act=pref][data-id=sound]', timeout=10000)))
    p.wait_for_timeout(800); s.shot('06-options'); s.shot('06-options-full', full=True); s.mark('overflow', o=s.overflow(), imgs=s.broken_images())
    before = s.ev("state.sound")
    s.ev("document.querySelector('[data-act=pref][data-id=sound]').scrollIntoView()")
    p.click('[data-act=pref][data-id=sound]'); p.wait_for_timeout(500)
    mid = s.ev("({state:state.sound,cb:document.querySelector('[data-act=pref][data-id=sound]').checked,saved:JSON.parse(localStorage.getItem('lifecraft.v1.sanctum')).sound,play:!!(window.LifeCraftSound&&LifeCraftSound.play('loot'))})")
    p.click('[data-act=pref][data-id=sound]'); p.wait_for_timeout(500)
    after = s.ev("({state:state.sound,cb:document.querySelector('[data-act=pref][data-id=sound]').checked,saved:JSON.parse(localStorage.getItem('lifecraft.v1.sanctum')).sound})")
    s.mark('sound toggle', before=before, off=mid, on=after, api=s.ev("window.LifeCraftSound?Object.keys(LifeCraftSound):null"))
    # satchel
    s.ev("document.getElementById('modal').hidden=true")
    s.timed('open satchel (button)', lambda: (p.click('#lc-satchel'), p.wait_for_selector('#modal .cutscene.satchel', timeout=10000)))
    p.wait_for_timeout(800); s.shot('06-satchel'); s.mark('satchel', txt=s.ev("document.getElementById('modal').innerText.slice(0,600)"), imgs=s.broken_images(), o=s.overflow(), scrollable=s.ev("(()=>{const c=document.querySelector('#modal .cutscene.satchel');return [c.scrollHeight,c.clientHeight,getComputedStyle(c).overflowY]})()"))
    has = s.ev("!!document.querySelector('[data-scares]')"); s.mark('scares select present', has=has)
    for lvl in [0, 1, 2, 3]:
        if not has: break
        p.select_option('[data-scares]', str(lvl)); p.wait_for_timeout(300)
        s.mark(f'scares={lvl}', ls=s.ev("localStorage.getItem('lifecraft.scares')"), battle=s.ev("LCBattle.scareLevel()"), map=s.ev("window.LifeCraftMap&&LifeCraftMap.scareLevel?LifeCraftMap.scareLevel():(window.__lcHauntApi?__lcHauntApi.scareLevel():null)"),
               sting=s.ev("(()=>{const a=window.LifeCraftSound&&LifeCraftSound.play('stalker-sting');if(a&&a.pause)a.pause();return !!a})()"))
    s.shot('06-satchel-scares3')
    # reopen satchel: persisted?
    s.ev("document.querySelector('[data-satchel-close]')&&document.querySelector('[data-satchel-close]').click()"); p.wait_for_timeout(500)
    p.click('#lc-satchel'); p.wait_for_timeout(800)
    s.mark('reopen satchel select value', v=s.ev("(document.querySelector('[data-scares]')||{}).value"))
    # bestiary/inventory
    s.mark('inventory', inv=s.ev("(state.inventory||[]).map(i=>i.name||i.id).slice(0,10)"), potions=s.ev("potions()"))
