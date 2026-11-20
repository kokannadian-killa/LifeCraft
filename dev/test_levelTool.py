# DEV-ONLY test for dev/levelTool.js (dev3 build vs LC_DEV3=0 build)
# Usage: build with LC_WEB=<worktree> LC_OUT=/tmp/lc-dev3-devtools ./build-dev3.sh and LC_DEV3=0 into /tmp/lc-prodlike, serve them on :18791 / :18792 (python3 -m http.server), then run this.
import json, os
from playwright.sync_api import sync_playwright
S='/workspace/lifecraft/shots/devtools-level/'
res=[]
def ok(n,c,i=''): res.append((n,bool(c))); print(('PASS ' if c else 'FAIL ')+n, i)
SEED={"name":"Ko","className":"Barbarian","gender":"male","begun":True,"toured":True,"level":3,"xp":50,"talents":3,"skills":["light"],"quests":[],"history":[],"playerId":"pdev1"}
def st(pg): return pg.evaluate("JSON.parse(localStorage.getItem('lifecraft.v1.sanctum')||'null')")
def page(b, port, dev=False):
    ctx=b.new_context(viewport={'width':1366,'height':900})
    ctx.route('**/api/interpreter', lambda r: r.fulfill(status=200, content_type='application/json', body='{"elements":[]}'))
    ctx.route('**/api/osm*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"f":[]}'))
    ctx.add_init_script("if(!sessionStorage.getItem('seeded')){sessionStorage.setItem('seeded','1');localStorage.setItem('lifecraft.v1.sanctum',"+json.dumps(json.dumps(SEED))+");}")
    pg=ctx.new_page(); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    reqs=[]; pg.on('request', lambda r: reqs.append(r.url))
    pg.goto(f'http://localhost:{port}/'+('?dev=1' if dev else '')); pg.wait_for_timeout(3500)
    try: pg.evaluate("document.getElementById('modal').hidden=true")
    except Exception: pass
    return ctx,pg,errs,reqs
with sync_playwright() as p:
    b=p.chromium.launch(args=['--renderer-process-limit=1'])
    # ---- dev3 build ----
    ctx,pg,errs,reqs=page(b,18791,dev=True)
    ok('dev3: levelTool.js requested', any('dev/levelTool.js' in u for u in reqs))
    ok('dev3: lcDevLevel API present', pg.evaluate("!!window.lcDevLevel"))
    ok('dev3: LV button shown after ?dev=1', pg.is_visible('#lc-devlvl-btn'))
    hp0=pg.evaluate("LCBattle.playerMaxHp()"); i0=pg.evaluate("lcDevLevel.info()"); print('before', i0)
    pg.keyboard.press('Control+Shift+L'); pg.wait_for_timeout(300)
    ok('dev3: Ctrl+Shift+L opens panel', pg.is_visible('#lc-devlvl'))
    pg.fill('#lc-devlvl-in','30'); pg.click('#lc-devlvl [data-dl=set]'); pg.wait_for_timeout(600)
    s=st(pg); i1=pg.evaluate("lcDevLevel.info()"); print('after set 30', i1)
    ok('set 30: saved level 30', s['level']==30, s['level'])
    ok('set 30: talents +27 (one per level, like real level-ups)', s['talents']==3+27, s['talents'])
    ok('set 30: xp kept inside the level (50)', s['xp']==50, s['xp'])
    ok('set 30: max HP went up', i1['maxHp']>hp0, f"{hp0}->{i1['maxHp']}")
    ok('set 30: more gear unlocked', i1['gearUnlocked']>i0['gearUnlocked'], f"{i0['gearUnlocked']}->{i1['gearUnlocked']}")
    ok('set 30: shadow gates 10,25 cleared, 40+ not', s['shadowGates']['cleared'].get('10') and s['shadowGates']['cleared'].get('25') and not s['shadowGates']['cleared'].get('40'), s['shadowGates'])
    ok('set 30: HUD shows Lv 30', 'Lv 30' in pg.inner_text('body'))
    pg.wait_for_timeout(3500)  # battle.js gate interval runs every 3 s
    ok('set 30: level survives the shadow-gate interval', st(pg)['level']==30)
    pg.screenshot(path=S+'panel-L30-desktop.png')
    pg.click('#lc-devlvl [data-dl=plus]'); pg.wait_for_timeout(300); ok('+ -> 31', st(pg)['level']==31)
    pg.click('#lc-devlvl [data-dl=plus5]'); pg.wait_for_timeout(300); s=st(pg); ok('+5 -> 36, talents +5', s['level']==36 and s['talents']==3+33, (s['level'],s['talents']))
    pg.evaluate("lcDevLevel.set(31)")
    pg.click('#lc-devlvl [data-dl=minus]'); pg.click('#lc-devlvl [data-dl=minus]'); pg.wait_for_timeout(300); s=st(pg)
    ok('- - -> 29, talents -1 each', s['level']==29 and s['talents']==3+26, (s['level'],s['talents']))
    pg.click('#lc-devlvl [data-dl=reset]'); pg.wait_for_timeout(200); ok('reset XP -> 0', st(pg)['xp']==0)
    pg.click('#lc-devlvl [data-dl=xp100]'); pg.wait_for_timeout(200); ok('+100 XP', st(pg)['xp']==100)
    pg.click('#lc-devlvl [data-dl=fill]'); pg.wait_for_timeout(200); s=st(pg); ok('fill bar -> level up to 30, xp 0', s['level']==30 and s['xp']==0, (s['level'],s['xp']))
    r=pg.evaluate("lcDevLevel.set(40)"); s=st(pg); ok('console set(40): level 40, gate 40 uncleared (as if just reached)', s['level']==40 and r['shadowGate']==40, r)
    pg.evaluate("lcDevLevel.addXp(5000)"); s=st(pg); ok('addXp at uncleared gate 40: level held, XP banked (real gate rule)', s['level']==40 and s['shadowGates']['bank']>0, (s['level'],s['shadowGates']['bank']))
    r=pg.evaluate("lcDevLevel.set(100)"); ok('set(100) max', st(pg)['level']==100)
    r=pg.evaluate("lcDevLevel.set(500)"); ok('set(500) clamps to 100', st(pg)['level']==100)
    r=pg.evaluate("lcDevLevel.set(0)"); ok('set(0) clamps to 1', st(pg)['level']==1)
    pg.evaluate("lcDevLevel.set(55)")
    pg.reload(); pg.wait_for_timeout(3500)
    s=st(pg); ok('reload: level 55 persisted', s['level']==55, s['level'])
    ok('reload: HUD Lv 55 + panel reopened', 'Lv 55' in pg.inner_text('body') and pg.is_visible('#lc-devlvl'))
    pg.evaluate("document.getElementById('modal').hidden=true")
    pg.screenshot(path=S+'panel-L55-after-reload.png')
    ok('dev3: no page errors', not errs, errs[:3])
    ctx.close()
    # phone view screenshot
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
    ctx.route('**/api/*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"elements":[],"f":[]}'))
    ctx.add_init_script("if(!sessionStorage.getItem('seeded')){sessionStorage.setItem('seeded','1');localStorage.setItem('lifecraft.v1.sanctum',"+json.dumps(json.dumps(SEED))+");localStorage.setItem('lifecraft.devLevelTool.open','1');}")
    pg=ctx.new_page()
    pg.goto('http://localhost:18791/?dev=1'); pg.wait_for_timeout(3500); pg.evaluate("document.getElementById('modal').hidden=true; lcDevLevel.set(12)"); pg.wait_for_timeout(400)
    pg.screenshot(path=S+'panel-L12-phone.png'); ctx.close()
    # dev3-like host without ?dev=1: LV button + Settings entry still there; tap works on a phone
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
    ctx.route('**/api/*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"elements":[],"f":[]}'))
    ctx.add_init_script("if(!sessionStorage.getItem('seeded')){sessionStorage.setItem('seeded','1');localStorage.setItem('lifecraft.v1.sanctum',"+json.dumps(json.dumps(SEED))+");}")
    pg=ctx.new_page(); perr=[]; pg.on('pageerror',lambda e:perr.append(str(e)))
    pg.goto('http://localhost:18791/'); pg.wait_for_timeout(3500); pg.evaluate("document.getElementById('modal').hidden=true"); pg.wait_for_timeout(1700)
    ok('phone, no ?dev=1: LV button visible on dev host', pg.is_visible('#lc-devlvl-btn'))
    pg.tap('#lc-devlvl-btn'); pg.wait_for_timeout(300); ok('phone: tap LV opens panel', pg.is_visible('#lc-devlvl'))
    pg.tap('#lc-devlvl [data-dl=plus]'); pg.wait_for_timeout(300); ok('phone: tap Level up +1 -> 4', st(pg)['level']==4, st(pg)['level'])
    ok('phone: no page errors', not perr, perr[:3]); pg.screenshot(path=S+'panel-phone-tap.png'); ctx.close()
    # ---- LC_DEV3=0 build (prod-like) ----
    ctx,pg,errs,reqs=page(b,18792,dev=True)
    ok('no-flag build: levelTool.js never requested', not any('levelTool' in u for u in reqs))
    ok('no-flag build: no lcDevLevel', pg.evaluate("typeof window.lcDevLevel")=='undefined')
    pg.keyboard.press('Control+Shift+L'); pg.wait_for_timeout(300)
    ok('no-flag build: no panel / button', not pg.query_selector('#lc-devlvl') and not pg.query_selector('#lc-devlvl-btn'))
    ok('no-flag build: no page errors', not errs, errs[:3])
    pg.screenshot(path=S+'no-flag-build.png'); ctx.close()
    # ---- dev3 build on the live hostname (host guard) ----
    ctx=b.new_context(); pg=ctx.new_page()
    ctx.route('http://lifecraft.world/**', lambda r: r.fulfill(status=200, content_type='text/html', body=open(os.environ.get('LC_DEV3_DIR', '/tmp/lc-dev3-devtools') + '/index.html').read().split('<script src="intro.js')[0]+'<script>window.LC_DEV3=true;</script><script src="http://lifecraft.world/dev/levelTool.js"></script>') if r.request.url.endswith('/') else r.fulfill(status=200, content_type='application/javascript', body=open(os.environ.get('LC_DEV3_DIR', '/tmp/lc-dev3-devtools') + '/dev/levelTool.js').read()))
    pg.goto('http://lifecraft.world/'); pg.wait_for_timeout(500)
    ok('host guard: inert on lifecraft.world even with the flag on', pg.evaluate("typeof window.lcDevLevel")=='undefined')
    ctx.close()
    # ---- the SAME dev3 build (flag on) served from each host: only dev3 hosts may load the tool (index.html gate + levelTool.js gate) ----
    import mimetypes, os, urllib.parse
    DEV3 = os.environ.get('LC_DEV3_DIR', '/tmp/lc-dev3-devtools')
    def serve(r):
        path = urllib.parse.urlparse(r.request.url).path.lstrip('/') or 'index.html'; f = os.path.join(DEV3, path)
        if path.startswith('api/'): return r.fulfill(status=200, content_type='application/json', body='{"elements":[],"f":[]}')
        if not os.path.isfile(f): return r.fulfill(status=404, body='')
        r.fulfill(status=200, content_type=mimetypes.guess_type(f)[0] or 'application/octet-stream', body=open(f, 'rb').read())
    for host, want, q in [(h, w, '') for h, w in (('lifecraft.world', False), ('www.lifecraft.world', False), ('6b0e57c9.lifecraft.pages.dev', False), ('lifecraft.pages.dev', False),
                       ('dev3.lifecraft.world', True), ('6b0e57c9.lifecraft-dev3.pages.dev', True))] + [('lifecraft.world', True, '?dev=1'), ('www.lifecraft.world', True, '?dev=1')]:
        ctx = b.new_context(); hreq = []; ctx.route(f'https://{host}/**', serve); pg = ctx.new_page(); pg.on('request', lambda q: hreq.append(q.url))
        ctx.add_init_script("if(!sessionStorage.getItem('seeded')){sessionStorage.setItem('seeded','1');localStorage.setItem('lifecraft.v1.sanctum',"+json.dumps(json.dumps(SEED))+");}")
        pg.goto(f'https://{host}/{q}'); pg.wait_for_timeout(1500)
        got = pg.evaluate("typeof window.lcDevLevel") != 'undefined'; asked = any('levelTool' in u for u in hreq)
        ok(f'host gate {host}{q}: tool {"on" if want else "off"} (flag-on build)', got == want and asked == want, (got, asked))
        ctx.close()
    b.close()
print(sum(c for _,c in res),'/',len(res),'passed')
