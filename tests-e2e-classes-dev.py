import json
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont
S='/workspace/lifecraft/shots/'; R=[]; errs=[]
def ok(n,c,i=''): R.append(bool(c)); print(('PASS ' if c else 'FAIL ')+n, i)
CL=["Necromancer","Sorcerer","Assassin","Barbarian","Holy Knight"]
def st(pg): return json.loads(pg.evaluate("localStorage.getItem('lifecraft.v1.sanctum')"))
def create(pg,cls,g='male',q=''):
    pg.goto('http://localhost:8765/'+q); pg.wait_for_timeout(500)
    pg.fill('form.create input[name=name]','T'); pg.click(f'[data-act=pick-gender][data-id={g}]'); pg.click(f'.class-card[data-id="{cls}"]')
    pg.click('form.create button[type=submit]'); pg.wait_for_timeout(300)
    pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;const c=document.getElementById('coach');if(c)c.hidden=true;ui.view='sanctum';render()")
with sync_playwright() as p:
    b=p.chromium.launch()
    # creation picker thumbs
    c=b.new_context(viewport={'width':1366,'height':900}); pg=c.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
    c.route('**/api/interpreter', lambda r: r.fulfill(status=200, content_type='application/json', body='{"elements":[]}'))  # offline OSM stub
    pg.goto('http://localhost:8765/'); pg.wait_for_timeout(500)
    for g in ['male','female']:
        pg.click(f'[data-act=pick-gender][data-id={g}]'); pg.wait_for_timeout(300)
        srcs=pg.eval_on_selector_all('.create .class-thumb','e=>e.map(i=>[i.getAttribute("src"),i.naturalWidth])')
        ok(f'picker thumbs distinct+loaded ({g})', len({s for s,_ in srcs})==5 and all(w>0 for _,w in srcs), str([s for s,_ in srcs]))
    pg.screenshot(path=S+'13-create-classes.png'); c.close()
    shots=[]
    for g in ['male','female']:
        seen={}
        for cls in CL:
            c=b.new_context(viewport={'width':1366,'height':900}); pg=c.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
            c.route('**/api/interpreter', lambda r: r.fulfill(status=200, content_type='application/json', body='{"elements":[]}'))  # offline OSM stub
            create(pg,cls,g)
            src=pg.get_attribute('.figure-card img.char-portrait','src'); w=pg.evaluate("document.querySelector('.figure-card img.char-portrait').naturalWidth")
            side=pg.get_attribute('.avatar-sm img','src')
            pg.click('[data-act=view][data-id=profile] >> nth=0'); pg.wait_for_timeout(200); prof=pg.get_attribute('.profile-portrait','src')
            pg.click('[data-act=view][data-id=armory] >> nth=0'); pg.wait_for_timeout(200); arm=pg.get_attribute('.armory-portrait','src')
            ok(f'{cls}/{g} same art everywhere', src==side==prof==arm and w>0, src)
            seen[cls]=src
            # level tiers
            tiers=pg.evaluate(f"[0,10,20,30,40,50,60,70,80,100].map(l=>charArt({json.dumps(cls)},l,{json.dumps(g)}))")
            if g=='male' and cls=='Necromancer': ok('necro tiers use 40/60/80 art', all(f'-{t}.png' in ' '.join(tiers) for t in (40,60,80)), str(tiers))
            pg.click('[data-act=view][data-id=sanctum] >> nth=0'); pg.wait_for_timeout(300)
            f=f'/tmp/cls-{g}-{cls}.png'; pg.locator('.figure-card img.char-portrait').screenshot(path=f); shots.append((g,cls,f)); c.close()
        ok(f'5 distinct class portraits ({g})', len(set(seen.values()))==5, json.dumps(seen))
    # dev mode
    c=b.new_context(viewport={'width':1366,'height':900}); pg=c.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
    c.route('**/api/interpreter', lambda r: r.fulfill(status=200, content_type='application/json', body='{"elements":[]}'))  # offline OSM stub
    pg.goto('http://localhost:8765/'); pg.wait_for_timeout(300)
    ok('public visitor: no floating dev button', pg.query_selector('#dev-badge') is None)
    pg.evaluate("document.getElementById('modal').hidden=true;ui.view='options';render()"); pg.wait_for_timeout(200)
    ok('public visitor: no Options dev toggle', pg.query_selector('.dev-opt') is None and 'Dev mode' not in pg.inner_text('#view'))
    pg.goto('http://localhost:8765/?dev=1'); pg.wait_for_timeout(300)
    pg.fill('form.create input[name=name]','D'); pg.click('.class-card[data-id=Barbarian]'); pg.click('form.create button[type=submit]'); pg.wait_for_timeout(300)
    ok('DEV badge shown', pg.inner_text('#dev-badge')=='DEV' and 'on' in pg.get_attribute('#dev-badge','class'))
    pg.evaluate("document.getElementById('modal').hidden=true;const c=document.getElementById('coach');if(c)c.hidden=true")
    # sensor path (Accept = motion watch) with no geolocation/motion permissions; tour NOT finished
    body=[q for q in st(pg)['quests'] if q['pillar']=='Body'][0]
    pg.evaluate(f"openSeal({json.dumps(body['id'])})"); pg.click('#modal [data-act=accept-seal]'); pg.wait_for_timeout(400)
    s=st(pg); ok('dev: motion quest completes instantly, no sensors', any(q['id']==body['id'] and q['status']=='done' for q in s['quests']) and s['xp']+s['level']>0, f"xp={s['xp']} lvl={s['level']}")
    pg.screenshot(path=S+'14-dev-complete.png')
    pg.evaluate("document.getElementById('modal').hidden=true")
    # location path: place seal, Read this place with geolocation denied
    pid=pg.evaluate("placeLens()[0].id"); x0=st(pg)['xp']; l0=st(pg)['level']
    pg.evaluate(f"openPlaceSeal({json.dumps(pid)})"); pg.click('#modal [data-act=fix]'); pg.wait_for_timeout(400)
    s=st(pg); ok('dev: location quest completes with no location', s['claims'].get(pid) and (s['xp']!=x0 or s['level']!=l0))
    # persisted & toggle
    pg.goto('http://localhost:8765/'); pg.wait_for_timeout(300); ok('dev persists without ?dev', pg.inner_text('#dev-badge')=='DEV')
    pg.click('#dev-badge'); pg.wait_for_timeout(200); ok('floating toggle turns off', pg.inner_text('#dev-badge')=='Dev' and pg.evaluate("localStorage.getItem('lifecraft.dev')") is None)
    pg.evaluate("document.getElementById('modal').hidden=true;const c=document.getElementById('coach');if(c)c.hidden=true"); pg.click('[data-act=view][data-id=options] >> nth=0'); pg.wait_for_timeout(200)
    pg.click('#view .dev-opt'); pg.wait_for_timeout(200); ok('Options toggle turns on', pg.inner_text('#dev-badge')=='DEV' and 'ON' in pg.inner_text('#view .dev-opt'))
    pg.screenshot(path=S+'15-options-dev.png')
    pg.evaluate('state.toured=true;save()'); pg.goto('http://localhost:8765/?dev=0'); pg.wait_for_timeout(300); ok('?dev=0 turns off and hides dev UI', pg.query_selector('#dev-badge') is None and pg.evaluate("localStorage.getItem('lifecraft.devUnlocked')") is None)
    pg.evaluate("document.getElementById('modal').hidden=true;ui.view='options';render()"); pg.wait_for_timeout(200); ok('?dev=0: Options toggle hidden', pg.query_selector('.dev-opt') is None)
    pg.goto('http://localhost:8765/'); pg.wait_for_timeout(300); ok('dev UI stays hidden after reload', pg.query_selector('#dev-badge') is None)
    # normal mode unchanged: accept seal does not complete instantly
    q=[q for q in st(pg)['quests'] if q['status']=='active'][0]
    pg.evaluate("document.getElementById('modal').hidden=true")
    pg.evaluate(f"openSeal({json.dumps(q['id'])})"); pg.click('#modal [data-act=accept-seal]'); pg.wait_for_timeout(400)
    ok('normal mode: sensor seal still waits', any(x['id']==q['id'] and x['status']=='active' for x in st(pg)['quests']))
    ok('no JS errors', not errs, str(errs[:5]))
    b.close()
# compose classes.png
W,H=220,330; img=Image.new('RGB',(W*5+60, H*2+110),'#0e0b10'); d=ImageDraw.Draw(img)
try: F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',16)
except: F=ImageFont.load_default()
for g,cls,f in shots:
    r=0 if g=='male' else 1; i=CL.index(cls); im=Image.open(f).convert('RGB'); im.thumbnail((W-10,H-40))
    x=30+i*W+(W-im.width)//2; y=50+r*(H+30); img.paste(im,(x,y)); d.text((30+i*W+8,y+im.height+6),f'{cls} ({g[0].upper()})',fill='#c9a24a',font=F)
d.text((30,14),'LifeCraft class portraits (Sanctum figure, level 0) - top: male, bottom: female',fill='#f6e7c8',font=F)
img.save(S+'classes.png'); print('EXTRA SUMMARY',sum(R),'/',len(R))
