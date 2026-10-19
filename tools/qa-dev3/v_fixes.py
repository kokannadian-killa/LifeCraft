"""Verify the qa fixes. Usage: v_fixes.py local|dev3. local = serve this worktree (OSM from fixtures)."""
import sys, contextlib
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'geo-harness'))
from lc import *
import lc
target = sys.argv[1]
if target == 'local':
    from harness import serve, fixture_body, cell_of
    import urllib.parse
    cm = serve(QA)
else: cm = contextlib.nullcontext(None)
with cm as port:
    base = f'http://127.0.0.1:{port}/' if port else BASE
    with Session(f'v-fixes-{target}', profile=f'/tmp/dev3-verify-{target}', fresh=True) as s:
        p = s.page
        if port:
            def osm(route):
                q = urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query); S, W, N, E = map(float, q['bbox'][0].split(','))
                body, kind = fixture_body(*cell_of((S+N)/2, (W+E)/2), QA)
                route.fulfill(status=200, content_type='application/json', body=body or '{"f":[]}')
            s.ctx.route('**/api/osm*', osm)
        p.goto(base + '?dev=1', wait_until='load'); p.wait_for_selector('form.create', state='visible')
        p.fill('form.create input[name=name]', 'Ko V'); p.locator('.class-card[data-id=Sorcerer]').click()
        p.click('form.create button[type=submit]'); p.wait_for_timeout(800)
        s.ev("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;sheetOpen(false)")
        p.wait_for_timeout(1500)
        # F1 Options width
        p.click('[data-act=dock][data-id=menu]'); p.wait_for_timeout(500)
        s.ev("[...document.querySelectorAll('#side button')].find(b=>/Options/.test(b.innerText)).click()"); p.wait_for_timeout(1000)
        w = s.ev("Math.round(Math.max(...[...document.querySelectorAll('#view > *')].map(e=>e.getBoundingClientRect().right)))")
        s.mark('F1 options max right edge (<=412 ok)', right=w, ok=w <= 412); s.shot(f'v-{target}-options')
        # F2 scroll reset
        p.click('[data-act=dock][data-id=sanctum]'); p.wait_for_timeout(800)
        s.ev("document.getElementById('view').scrollTop=1500"); p.wait_for_timeout(300)
        before = s.ev("document.getElementById('view').scrollTop")
        p.click('[data-act=dock][data-id=menu]'); p.wait_for_timeout(500)
        s.ev("[...document.querySelectorAll('#side button')].find(b=>/Guilds/.test(b.innerText)).click()"); p.wait_for_timeout(900)
        after = s.ev("document.getElementById('view').scrollTop")
        s.mark('F2 scrollTop sanctum -> guilds (0 ok)', before=before, after=after, ok=after == 0)
        p.click('[data-act=dock][data-id=map]'); p.wait_for_timeout(800)
        # F3 glide stops at the gate: fake horde 50 m north, glide 200 m north
        r = s.ev("""(()=>{initHordes();const me=stand();FIELD.hordes.length=0;const h={...shift(me.lat,me.lng,0,50),id:'qa-h',name:'QA Horde · Lvl 1',level:1,count:3,hordeId:'ash_walkers',img:''};FIELD.hordes.push(h);world.gated='';
                 const dest=shift(me.lat,me.lng,0,200);walkTo(dest);return {h:{lat:h.lat,lng:h.lng},dest}})()""")
        p.wait_for_selector('#modal .lc3d', timeout=30000); p.wait_for_timeout(4500)
        d = s.ev("(h)=>Math.round(meters(stand(),h))", r['h'])
        s.mark('F3 hero distance from horde 4.5 s after gate (<30 ok; ~150 = glide carried on)', d=d, walk=s.ev("!!geo.walk"), ok=d < 30)
        s.ev("document.querySelector('#modal [data-act=leave-battle]').click()"); p.wait_for_timeout(500)
        # F4 plural
        s.ev("document.getElementById('modal').hidden=true;battle=null;LCBattle.openStalker('the_gentleman')"); p.wait_for_timeout(1200)
        t = s.ev("(document.querySelector('#modal .duelist.foe small')||{}).textContent||''")
        s.mark('F4 stalker foe line', txt=t, ok=' 1 figure ·' in t)
