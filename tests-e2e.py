import json, sys
from lc_testpaths import SHOTS, asset_list
from playwright.sync_api import sync_playwright
import os; U=os.environ.get('LC_URL','http://localhost:8765/').rstrip('/')+'/'  # serve this folder, or LC_URL=https://dev3.lifecraft.world/
S=SHOTS
ASSETS=asset_list()
errs=[]; results=[]
def ok(name, cond, info=''):
    results.append((name, bool(cond), info)); print(('PASS ' if cond else 'FAIL ')+name, info)
def st(pg): return pg.evaluate("JSON.parse(localStorage.getItem('lifecraft.v1.sanctum')||'null')")
def keys(pg): return pg.evaluate("Object.keys(localStorage)")
def modal_close(pg):
    pg.evaluate("document.getElementById('modal').hidden=true");
def dismiss_unexpected_modal(pg):
    # After the tour, 50 m auto-pickup can open a field-cache / loot reveal that intercepts later clicks.
    # Close that popup in the harness only; loot behaviour and the loot popup stay unchanged.
    for _ in range(8):
        blocking = pg.evaluate("""() => {
          const m = document.getElementById('modal');
          if (!m || m.hidden || !m.childElementCount) return false;
          const t = (m.innerText || '');
          return /FIELD CACHE|LOOT CACHE|REVEAL/i.test(t);
        }""")
        if not blocking and not pg.is_visible('#modal'):
            return
        c = pg.query_selector('#modal [data-act=close]')
        if c and c.is_visible():
            try: c.click()
            except Exception: modal_close(pg)
        else:
            modal_close(pg)
        pg.wait_for_timeout(200)
    modal_close(pg) 
with sync_playwright() as p:
    b=p.chromium.launch()
    ctx=b.new_context(viewport={'width':1366,'height':900})
    ctx.route('**/api/interpreter', lambda r: r.fulfill(status=200, content_type='application/json', body='{"elements":[]}'))  # offline OSM stub
    ctx.route('**/api/osm*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"f":[]}'))  # offline proxy stub
    pg=ctx.new_page()
    pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e)))
    pg.on('console',lambda m: m.type=='error' and 'Failed to load resource' not in m.text and errs.append('CONSOLE '+m.text))
    bad=[]; seen=set()
    def onresp(r):
        if r.url.startswith(U):
            seen.add(r.url[len(U):])
            if r.status>=400: bad.append(str(r.status)+' '+r.url)
    ctx.on('response',onresp)
    pg.goto(U); pg.wait_for_timeout(1500)
    ok('art loaded (html.art-ok)', pg.evaluate("document.documentElement.classList.contains('art-ok')"))
    body=pg.inner_text('body')
    ok('first visit has no demo character', 'Alex Mercer' not in body and 'Lv 5' not in body)
    ok('manifest + favicon linked', pg.evaluate("!!document.querySelector('link[rel=manifest]') && !!document.querySelector('link[rel=icon]')"))
    ok('privacy link on create sheet', pg.is_visible('form.create a[href="privacy.html"]'))
    ok('create sheet visible', pg.is_visible('form.create'))
    pg.screenshot(path=S+'01-create-desktop.png')
    pg.fill('form.create input[name=name]','Ko')
    pg.click('[data-act=pick-gender][data-id=female]')
    pg.click('.class-card[data-id=Necromancer]')
    pg.click('form.create button[type=submit]'); pg.wait_for_timeout(500)
    s=st(pg); ok('character saved', s and s.get('name')=='Ko' and s.get('className')=='Necromancer' and s.get('gender')=='female' and s.get('level')==1, str(keys(pg)))
    pg.screenshot(path=S+'02-tour.png')
    # tour: run through
    for i in range(12):
        if st(pg).get('toured'): break
        txt=pg.inner_text('#modal') if pg.is_visible('#modal') else ''
        if pg.is_visible('[data-act=tour-practice]'): pg.click('[data-act=tour-practice]'); pg.wait_for_timeout(2500); 
        elif pg.is_visible('[data-act=tour-next]'): pg.click('[data-act=tour-next]')
        elif 'PIN IT' in (pg.inner_text('#coach') if pg.query_selector('#coach') else ''): modal_close(pg); pg.click('[data-act=choose] >> nth=0')
        elif 'THE LENS' in (pg.inner_text('#coach') if pg.query_selector('#coach') else ''): modal_close(pg); pg.click('[data-act=field-cache] >> nth=0', force=True)
        elif 'A HALL' in (pg.inner_text('#coach') if pg.query_selector('#coach') else ''): modal_close(pg); pg.click('[data-act=join-guild] >> nth=0')
        else:
            # close any cutscene
            c=pg.query_selector('#modal [data-act=close]')
            if c and c.is_visible(): c.click()
            else: modal_close(pg)
        pg.wait_for_timeout(600)
    ok('tour completes', st(pg).get('toured'), pg.inner_text('#coach') if pg.query_selector('#coach') else '')
    ok('tour coach bar hidden after tour', not pg.is_visible('#coach'))
    modal_close(pg)
    pg.wait_for_timeout(700)  # auto-pickup runs on a 500 ms gate once toured
    dismiss_unexpected_modal(pg)
    pg.click('[data-act=view][data-id=sanctum] >> nth=0'); pg.wait_for_timeout(400)
    pg.screenshot(path=S+'03-sanctum-desktop.png', full_page=True)
    # forge a quest
    dismiss_unexpected_modal(pg)
    pg.click('[data-act=forge] >> nth=0'); pg.wait_for_timeout(400)
    ok('forge sheet opens', pg.is_visible('[data-act=save-forge]'))
    pg.screenshot(path=S+'04-forge.png')
    pg.fill('[data-act=save-forge] [name=title]','Drink a glass of water')
    pg.click('[data-act=save-forge] [type=submit]'); pg.wait_for_timeout(400)
    s=st(pg); ok('quest added', any(q['title']=='Drink a glass of water' for q in s['quests']))
    # complete quests until level up
    lvl0=s['level']; coins0=s.get('coins',0); done=0
    for _ in range(6):
        btn=pg.query_selector('#view [data-act=seal]')
        if not btn: break
        modal_close(pg); btn.click(); pg.wait_for_timeout(400)
        if done==0: pg.screenshot(path=S+'05a-seal-sheet.png')
        pg.click('#modal [data-act=record]'); pg.wait_for_timeout(500)
        if done==0: pg.screenshot(path=S+'05-cache-sealed.png')
        if pg.is_visible('[data-act=open-cache]'):
            pg.click('[data-act=open-cache]'); pg.wait_for_timeout(1500)
            if done==0: pg.screenshot(path=S+'06-cache-reveal.png')
        done+=1
        modal_close(pg); pg.evaluate("render && render()")
    s=st(pg); ok('quests completed', done>=3, f'done={done} history={len(s["history"])}')
    ok('xp/gold/level gained', s['level']>lvl0 and s['coins']>coins0, f"lvl {lvl0}->{s['level']} coins {coins0}->{s['coins']} xp={s['xp']} inv={len(s.get('inventory',[]))}")
    # armory
    pg.click('[data-act=view][data-id=armory] >> nth=0'); pg.wait_for_timeout(500)
    pg.screenshot(path=S+'07-armory-desktop.png', full_page=True)
    pg.evaluate("document.querySelectorAll('details.gi-catalog').forEach(d=>d.open=true)"); pg.wait_for_timeout(200)  # class looks now live in the collapsible catalog under the Diablo-style backpack
    wear=pg.query_selector_all('[data-act=wear]')
    ok('armory has wearable gear', len(wear)>0, f'{len(wear)} wear buttons')
    eq=None
    okids=pg.evaluate("(()=>{const s=JSON.parse(localStorage.getItem('lifecraft.v1.sanctum'));return LifeCraftEngine.GEAR.filter(g=>g.level<=s.level&&(s.owned||[]).includes(g.id)).map(g=>g.id)})()"); print('wearable ids',okids)
    wear=[w for w in wear if w.get_attribute('data-id') in okids]
    for w in wear[:60]:
        if not w.is_visible(): continue
        gid=w.get_attribute('data-id'); modal_close(pg); w.click(); pg.wait_for_timeout(250)
        s=st(pg)
        if 'set.' in pg.inner_text('#toast') or 'worn' in pg.inner_text('#toast'): print('DBG',gid,s.get('runes'),s.get('equipped'),s.get('level'))
        if gid in (list(s['equipped'].values())+s.get('runes',[])): eq=gid; break
        if 'lifted' in pg.inner_text('#toast'): pg.locator(f'[data-act=wear][data-id="{gid}"]').first.click(); pg.wait_for_timeout(250); s=st(pg)
        if gid in s.get('runes',[]): eq=gid; break
    ok('gear equipped', eq, str(eq)+' toast: '+pg.inner_text('#toast'))
    pg.screenshot(path=S+'07b-armory-equipped.png')
    for v in ['skills','profile','guilds','market','lens','options']:
        modal_close(pg)
        el=pg.query_selector(f'[data-act=view][data-id={v}]')
        if el: el.click(); pg.wait_for_timeout(400); pg.screenshot(path=S+f'08-{v}.png', full_page=True); ok('view '+v+' renders', len(pg.inner_text('#view'))>40)
    # NPC talk
    modal_close(pg); pg.click('[data-act=view][data-id=sanctum] >> nth=0'); pg.wait_for_timeout(300); t=[x for x in pg.query_selector_all('#view [data-act=talk]') if x.is_visible()]; t=t[0] if t else None
    if t: t.click(force=True); pg.wait_for_timeout(400); pg.screenshot(path=S+'09-npc.png'); ok('npc dialogue opens', pg.is_visible('#modal'))
    # reload persistence
    before=st(pg); pg.reload(); pg.wait_for_timeout(800); after=st(pg)
    ok('persists after reload', after['name']=='Ko' and after['level']==before['level'] and after['coins']==before['coins'] and not pg.is_visible('form.create'))
    ok('top bar shows character', 'Ko' in pg.inner_text('#side'))
    # inactivity: simulate long gap
    pg.evaluate("(()=>{const k='lifecraft.v1.sanctum';const s=JSON.parse(localStorage.getItem(k));s.lastSeen=0;s.lastActive=0;localStorage.setItem(k,JSON.stringify(s))})()")
    pg.reload(); pg.wait_for_timeout(800); a2=st(pg)
    ok('no loss after inactivity', a2['level']==after['level'] and a2['xp']==after['xp'] and a2['coins']==after['coins'])
    # mobile
    m=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    m.route('**/api/interpreter', lambda r: r.fulfill(status=200, content_type='application/json', body='{"elements":[]}'))  # offline OSM stub
    m.route('**/api/osm*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"f":[]}'))  # offline proxy stub
    mp=m.new_page(); mp.on('pageerror',lambda e:errs.append('M PAGEERR '+str(e)))
    mp.goto(U); mp.wait_for_timeout(800)
    mp.screenshot(path=S+'10-create-mobile.png')
    mp2=m.new_page(); mp.close(); mp=mp2; mp.on('pageerror',lambda e:errs.append('M PAGEERR '+str(e)))
    mp.add_init_script("if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('lifecraft.v1.sanctum', %s)}" % json.dumps(json.dumps(after)))
    m.clear_cookies(); mp.goto(U); mp.wait_for_timeout(800)
    ok('mobile loads saved character', not mp.is_visible('form.create'))
    mp.screenshot(path=S+'11-sanctum-mobile.png'); mp.evaluate("document.querySelector('#top').scrollIntoView()"); mp.wait_for_timeout(300); mp.screenshot(path=S+'11a-sanctum-mobile-hud.png')
    mp.evaluate("(document.querySelector('#view .quest')||document.querySelector('#view .board-head')||document.querySelector('#view')).scrollIntoView()"); mp.wait_for_timeout(300); mp.screenshot(path=S+'11b-quests-mobile.png')
    ow=mp.evaluate("document.documentElement.scrollWidth"); ok('mobile no horizontal overflow', ow<=392, f'scrollWidth={ow}')
    small=mp.evaluate("[...document.querySelectorAll('#view *')].filter(e=>e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType==3&&n.textContent.trim())&&e.offsetParent).map(e=>parseFloat(getComputedStyle(e).fontSize)).filter(f=>f<11).length")
    ok('mobile text >=11px', small==0, f'{small} tiny text nodes'); print(mp.evaluate("[...document.querySelectorAll('#view *')].filter(e=>e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType==3&&n.textContent.trim())&&e.offsetParent&&parseFloat(getComputedStyle(e).fontSize)<11).map(e=>e.tagName+'.'+e.className+':'+getComputedStyle(e).fontSize+':'+e.textContent.slice(0,20))"))
    mp.click('#dock [data-id=armory]'); mp.wait_for_timeout(400); mp.screenshot(path=S+'12-armory-mobile.png')
    ok('no local 404s', not bad, '\n'.join(bad[:20]))
    ok('no JS errors', not errs, '\n'.join(errs[:15]))
    pr=b.new_page(); r=pr.goto(U+'privacy.html'); ok('privacy page 200', r.status==200 and 'optional' in pr.inner_text('body'))
    r=pr.goto(U+'manifest.webmanifest'); ok('manifest valid json', r.status==200 and json.loads(pr.evaluate('document.body.innerText'))['name']=='LifeCraft')
    pr.goto(U); pr.wait_for_timeout(300)
    allbad=pr.evaluate("""Promise.all(%s.map(f=>fetch(f,{method:'HEAD'}).then(r=>r.ok?null:f)))""" % json.dumps(ASSETS))
    allbad=[x for x in allbad if x]; ok(f'all {len(ASSETS)} referenced images served', not allbad, str(allbad[:10]))
    imgs=pr.evaluate("""Promise.all(%s.map(f=>new Promise(res=>{const i=new Image();i.onload=()=>res(i.naturalWidth>0?null:f);i.onerror=()=>res(f);i.src=f})))""" % json.dumps(ASSETS))
    imgs=[x for x in imgs if x]; ok(f'all {len(ASSETS)} images decode', not imgs, str(imgs[:10]))
    b.close()
print('SUMMARY', sum(r[1] for r in results), '/', len(results))
