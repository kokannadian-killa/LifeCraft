"""Map-first / geolocation suite for LifeCraft."""
import math, sys
from playwright.sync_api import sync_playwright
import os
URL = os.environ.get('LC_URL', 'http://localhost:8765/')
R = []
def ok(name, cond, info=''):
    R.append((name, bool(cond))); print(('PASS ' if cond else 'FAIL ') + name + (('  ' + str(info)) if info else ''))

def boot(pg):
    pg.goto(URL); pg.wait_for_timeout(500)
    pg.fill('form.create input[name=name]', 'Ko'); pg.click('.class-card[data-id=Sorcerer]', force=True)
    pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(400)
    pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;sheetOpen(false)")
    pg.wait_for_timeout(300)
    pg.evaluate("if (typeof HORDE_CONFIG !== 'undefined') HORDE_CONFIG.triggerRange = -1")  # map suite: no battle gates (tests-battle covers them)

def clear_modal(pg):
    pg.evaluate("try{battle=null}catch(e){};const m=document.getElementById('modal');if(m)m.hidden=true;world.gated=''")


import json as _json, re as _re, urllib.parse as _up
from lc_testpaths import find_fixtures as _find_fixtures, SHOTS
_FIXDIR = _find_fixtures('leeridge', 'london')
if not _FIXDIR:
    # The OSM fixtures are large and gitignored. Without them this suite cannot run offline, so skip rather than crash.
    print('SKIP tests-e2e-map.py: fixtures/overpass-leeridge.json and overpass-london.json not found. '
          'Copy them into ./fixtures/ or set LC_FIXTURES=<dir>.')
    raise SystemExit(0)
_FIX = {k: _json.load(open(os.path.join(_FIXDIR, f'overpass-{k}.json'))) for k in ('leeridge', 'london')}
def realm_route(r):
    body = _up.unquote_plus(r.request.post_data or '')
    m = _re.search(r'\(([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+)\)', body)
    s, w, n, e = map(float, m.groups())
    src = _FIX['london' if s > 50 and w > -10 else 'leeridge']
    def inside(el):
        g = [q for q in (el.get('geometry') or [{'lat': el.get('lat'), 'lon': el.get('lon')}]) if q and q.get('lat') is not None]
        if not g: return False
        la = sum(q['lat'] for q in g) / len(g); lo = sum(q['lon'] for q in g) / len(g)
        return s <= la < n and w <= lo < e
    r.fulfill(status=200, content_type='application/json', body=_json.dumps({'elements': [el for el in src['elements'] if inside(el)]}))

ERR = []
def settle(pg, t=60000):
    pg.wait_for_function('!geo.raf && !geo.walk', timeout=t, polling=200); pg.wait_for_timeout(300)
# SwiftShader's GPU process keeps 1-2.4 GB after a 3D section and is shared by every context of a browser; on the shared
# box that got the run OOM-killed (TaskBot diag E2E-LONDON-CRASH.md: desktop chase cam ~check 76). A fresh browser
# before each 3D-heavy context gives that memory back.
ARGS = ['--renderer-process-limit=1']
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    def fresh():
        global b
        try: b.close()
        except Exception: pass
        b = p.chromium.launch(args=ARGS); return b
    # 1. Mobile, GPS granted: map is the default, unobstructed view
    c = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                      geolocation={'latitude': 53.5461, 'longitude': -113.4938}, permissions=['geolocation'])
    c.route('**/api/interpreter', realm_route)
    pg = c.new_page(); pg.on('pageerror', lambda e: ERR.append(str(e)))
    boot(pg); pg.wait_for_timeout(1200)
    ok('mobile: geo mode is gps', pg.evaluate('geoMode()') == 'gps')
    pos = pg.evaluate('stand()')
    ok('mobile: player stands at the emulated fix', abs(pos['lat'] - 53.5461) < 1e-4 and abs(pos['lng'] + 113.4938) < 1e-4, pos)
    ok('mobile: sheet closed by default', not pg.evaluate("document.body.classList.contains('sheet-open')"))
    hits = pg.evaluate("""(()=>{const pts=[[60,250],[195,300],[330,250],[100,500],[195,600],[300,480],[60,700],[195,420]];
      return pts.map(([x,y])=>{const e=document.elementFromPoint(x,y);return !!(e&&e.closest('#world'))})})()""")
    ok('mobile: map unobstructed at 8 sample points', all(hits), hits)
    wr = pg.evaluate("(()=>{const r=document.getElementById('world').getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()")
    ok('mobile: map fills the viewport', wr[0] <= 1 and wr[1] <= 1 and wr[2] >= 389 and wr[3] >= 780, wr)
    ok('mobile: bottom dock visible', pg.is_visible('#dock'))
    pg.screenshot(path=SHOTS+'map-mobile-default.png')

    def pin_center():
        return pg.evaluate("(()=>{const p=document.querySelector('[data-pin]').getBoundingClientRect(),w=document.getElementById('world').getBoundingClientRect();return [p.x+p.width/2-w.x,p.y+p.height-w.y]})()")
    def overlay_vs_mark():
        return pg.evaluate("""(()=>{const o=document.querySelector('#world .geo-overlay').getBoundingClientRect();const m=document.querySelector('#world .marks .node, #world .marks .npc');const r=m.getBoundingClientRect();const el=document.querySelector('#world .geo-overlay');const sz=el.style.backgroundSize.split(',').map(t=>parseFloat(t));const bp=el.style.backgroundPosition.split(',').map(t=>t.trim().split(' ').map(parseFloat));
      return sz.map((S,i)=>{const m=(v)=>((v%S)+S)%S;return [m(r.x-o.x-bp[i][0]),m(r.y-o.y-bp[i][1]),S]})})()""")
    pc0 = pin_center(); reg0 = overlay_vs_mark()
    ok('mobile: pin at screen centre', abs(pc0[0] - 195) < 30 and abs(pc0[1] - wr[3] / 2) < 60, pc0)
    # Move the emulated position ~300 m north-east
    c.set_geolocation({'latitude': 53.5488, 'longitude': -113.4895}); pg.wait_for_timeout(1000); settle(pg)
    pos2 = pg.evaluate('stand()')
    ok('mobile: marker follows new GPS fix', abs(pos2['lat'] - 53.5488) < 2e-4 and abs(pos2['lng'] + 113.4895) < 2e-4, pos2)
    pc1 = pin_center()
    ok('mobile: map follows (pin stays centred)', abs(pc1[0] - pc0[0]) < 6 and abs(pc1[1] - pc0[1]) < 6, pc1)
    reg1 = overlay_vs_mark()
    wrap = lambda a, b, S: min(abs(a-b), S-abs(a-b)) < 1.5
    regw = pg.evaluate("""(()=>{const el=document.querySelector('#world .geo-overlay');const sz=el.style.backgroundSize.split(',').map(t=>parseFloat(t));const bp=el.style.backgroundPosition.split(',').map(t=>parseFloat(t.trim()));const wx=parseFloat(el.style.left)+geo.anchor.x;return sz.map((S,i)=>{const r=((wx+bp[i])%S+S)%S;return Math.min(r,S-r)})})()""")
    ok('mobile: overlay texture stays registered to the ground (pinned to world px)', all(v < 1.5 for v in regw), regw)
    bg = pg.evaluate("""(()=>{const o=document.querySelector('#world .geo-overlay');const cs=getComputedStyle(o);return [cs.backgroundPosition, o.style.left, o.style.top, geo.anchor.x, geo.anchor.y, world.zoom]})()""")
    print('   overlay', bg)
    # GPS mode, no ?dev=1: tap-to-move walks the figure (it used to only mark a target); the movement pad and keys work too
    before = pg.evaluate('stand()')
    pg.evaluate("document.head.insertAdjacentHTML('beforeend','<style>.qg-tracker,.qg-mini{display:none!important}</style>'); LifeCraftSpawns.off(); FIELD.hordes.length=0; paintWorld()")  # tap geometry only: world spawns (tests-spawns.py) would catch taps; quest tracker/minimap (tests-features.py) hidden too
    print("   tap hit", pg.evaluate("(()=>{const e=document.elementFromPoint(195,260);return e?e.tagName+'.'+e.className+'#'+e.id:null})()")); pg.touchscreen.tap(195, 260); pg.wait_for_timeout(600); clear_modal(pg)
    settle(pg)
    after = pg.evaluate('stand()')
    ok('gps tap: walks the figure (no dev mode needed)', abs(after['lat'] - before['lat']) > 1e-5, (before, after))
    ok('gps tap: no leftover destination target', pg.evaluate('!geo.target'))
    ok('no dev: movement pad visible', pg.is_visible('#world .dev-pad') and not pg.evaluate("document.body.classList.contains('dev')"))
    s0 = pg.evaluate('stand()'); pg.tap('#world .dev-pad [data-id=n]'); pg.wait_for_timeout(600); settle(pg)
    s1 = pg.evaluate('stand()'); ok('no dev: pad steps north', s1['lat'] > s0['lat'] + 5e-5, (s0, s1))
    c.set_geolocation({'latitude': 53.5488, 'longitude': -113.4895}); pg.wait_for_timeout(1500)  # a fix from the same real spot
    s1b = pg.evaluate('stand()'); ok('no dev: a same-spot GPS fix does not snap the pad walk back', abs(s1b['lat'] - s1['lat']) < 1e-6, (s1, s1b))
    pg.keyboard.down('ArrowRight'); pg.wait_for_timeout(600); pg.keyboard.up('ArrowRight'); pg.wait_for_timeout(200)
    s2 = pg.evaluate('stand()'); ok('no dev: arrow key walks east', s2['lng'] > s1b['lng'], (s1b, s2))
    ok('no dev: intro Skip / dev badge stay dev-only', pg.evaluate("geoMode()") == 'gps' and 'DEV' not in pg.evaluate("document.querySelector('[data-geo-note]').textContent"))
    sat = pg.evaluate("(()=>{const a=document.getElementById('lc-satchel'),p=document.querySelector('#world .dev-pad');if(!a||!p)return null;const r=a.getBoundingClientRect(),q=p.getBoundingClientRect();return [r.bottom,q.top,getComputedStyle(a).display]})()")
    ok('no dev: HP/potion chip clear of the pad', sat is None or sat[2] == 'none' or sat[0] <= sat[1], sat)
    c.set_geolocation({'latitude': 53.5500, 'longitude': -113.4870}); pg.wait_for_timeout(1200); settle(pg)  # walking for real still moves the figure
    s3 = pg.evaluate('stand()'); ok('no dev: a real GPS move still relocates the figure', abs(s3['lat'] - 53.5500) < 2e-4 and abs(s3['lng'] + 113.4870) < 2e-4, s3)
    # Dock opens/closes the sheet
    pg.click('#dock [data-act=dock][data-id=sanctum], #dock button:nth-child(2)'); pg.wait_for_timeout(500)
    ok('dock: opens the panel sheet', pg.evaluate("document.body.classList.contains('sheet-open')"))
    pg.screenshot(path=SHOTS+'map-mobile-panel.png')
    pg.click('#dock button:nth-child(1)'); pg.wait_for_timeout(500)
    ok('dock: map button closes the sheet', not pg.evaluate("document.body.classList.contains('sheet-open')"))
    # Zoom past threshold -> third-person
    c.set_geolocation({'latitude': 53.5461, 'longitude': -113.4938}); pg.wait_for_timeout(1500)
    pg.evaluate('geo.target=null;setZoom(18)'); settle(pg)
    # Life-size world: stand 7 m south of the nearest villager, facing north, so they are in view.
    ll = pg.evaluate("(()=>{const me=stand();let best=null;document.querySelectorAll('#world .marks .npc').forEach(m=>{const q=unproject(geo.anchor.x+parseFloat(m.style.left),geo.anchor.y+parseFloat(m.style.top),zp());const d=meters(me,q);if(!best||d<best.d)best={d,lat:q.lat,lng:q.lng}});return best})()")
    c.set_geolocation({'latitude': ll['lat'] - 7 / 111320, 'longitude': ll['lng'] - 3 / 66400}); pg.wait_for_timeout(800)
    pg.evaluate('geo.moveHeading=0;geo.heading=null;geoKick()'); settle(pg); clear_modal(pg); pg.evaluate("document.getElementById('modal').hidden=true")
    st = pg.evaluate("[document.getElementById('world').classList.contains('third'), geo.pitch]")
    ok('zoom>=18: third-person view', st[0] and abs(st[1] - 64) < 1, st)
    # The DOM hero's opacity has a 0.25 s CSS transition and the 3D avatar can come up a frame later: wait until the
    # computed opacity matches its inline target (or the 3D avatar owns the hero) so a starved CPU can't catch it mid-fade.
    try: pg.wait_for_function("(()=>{const h=document.querySelector('#world .hero3d');const live=typeof gl3d!=='undefined'&&gl3d.full&&gl3d.stats&&gl3d.stats.avatar3d;return live||Math.abs(parseFloat(getComputedStyle(h).opacity)-parseFloat(h.style.opacity||'0'))<0.02})()", timeout=15000, polling=200)
    except Exception: pass
    hr = pg.evaluate("(()=>{const h=document.querySelector('#world .hero3d'),r=h.getBoundingClientRect(),i=h.querySelector('img');return [r.height,r.width,getComputedStyle(h).opacity,r.bottom,camera().ps.y+document.getElementById('world').getBoundingClientRect().y,i.naturalWidth/i.naturalHeight]})()")
    ok('3D hero: 18-25% of screen height', 0.18*844 <= hr[0] <= 0.25*844, hr)
    ok('3D hero: unsquashed proportions + visible', abs(hr[1]/hr[0] - 0.67) < 0.05 and (float(hr[2]) > 0.9 or pg.evaluate("typeof gl3d!=='undefined' && !!gl3d.full && !!(gl3d.stats && gl3d.stats.avatar3d)")), hr)  # Lily: DOM hero fades out once Map Bot's 3D avatar is up
    ok('3D hero: feet at the ground point', abs((hr[3] - hr[0]*0.04) - hr[4]) < 12, hr)
    sp = pg.evaluate("""(()=>{const H=innerHeight,W=innerWidth;return [...document.querySelectorAll('#world .sprites .sprite')].filter(n=>getComputedStyle(n).display!=='none').map(n=>{const r=n.getBoundingClientRect();const i=n.querySelector('img')||n;const ir=i.getBoundingClientRect();return {cls:n.className,k:parseFloat(n.style.getPropertyValue('--k')),bottom:r.bottom,top:parseFloat(n.style.top),left:parseFloat(n.style.left),z:+n.style.zIndex,ih:ir.height,iw:ir.width,nat:(i.naturalWidth||1)/(i.naturalHeight||1),cx:r.x+r.width/2,cy:ir.y+ir.height/2,rot:getComputedStyle(n).rotate}})})()""")
    print('   dbg', pg.evaluate("[document.querySelectorAll('#world .sprites .sprite').length, document.querySelector('#world .sprites').hidden, document.querySelectorAll('#world .marks .bb').length, [...document.querySelectorAll('#world .sprites .sprite')].slice(0,3).map(n=>n.style.cssText)]"))
    print('   bad', [(x['cls'][:20], round(x['iw']), round(x['ih']), round(x['nat'],2)) for x in sp if x['ih']>10 and abs(x['iw']/max(1,x['ih'])-x['nat'])>=0.08])
    ok('3D icons: sprites shown (no squash: image keeps natural aspect)', len(sp) >= 1 and all(abs(x['iw']/max(1,x['ih']) - x['nat']) < 0.08 for x in sp if x['ih'] > 10), len(sp))
    ok('3D icons: upright (no plane rotation)', all(x['rot'] in ('none', '') for x in sp))
    ok('3D icons: farther = smaller (k drops with screen height)', all(a['k'] >= b2['k'] - 1e-3 for a in sp for b2 in sp if a['top'] > b2['top'] + 2))
    ok('3D icons: depth-sorted (nearer draws on top)', all(a['z'] >= b2['z'] for a in sp for b2 in sp if a['top'] > b2['top'] + 1))
    u = pg.evaluate("parseFloat(getComputedStyle(document.getElementById('world')).getPropertyValue('--u'))")
    npcs = [x for x in sp if 'npc' in x['cls']]
    # Lily: villager webps now start after the 3D avatar; wait for src + decode before asserting.
    try: pg.wait_for_function("() => { const a=[...document.querySelectorAll('#world .sprites .npc img')]; return a.length>=1 && a.every(i => (i.getAttribute('src')||'').includes('assets/npc-') && i.naturalWidth>0); }", timeout=15000, polling=200)
    except Exception: pass
    vill = pg.evaluate("[...document.querySelectorAll('#world .sprites .npc img')].map(i=>[i.getAttribute('src'), i.naturalWidth>0, getComputedStyle(i.closest('.sprite')).opacity])")
    ok('villagers: every NPC uses villager art, loaded and fully opaque', len(vill) >= 1 and all(v[0] and v[0].startswith('assets/npc-') and v[1] and v[2] == '1' for v in vill), vill[:3])
    pg.evaluate("document.querySelectorAll('.toast,#toast').forEach(t=>t.hidden=true)")
    pg.screenshot(path=SHOTS+'npc-villagers.png')
    ok('3D scale: NPCs are player height (1.8 m x k)', npcs and all(abs(x['ih'] - 1.8*u*x['k']) < 3 for x in npcs), [(round(x['ih']), round(1.8*u*x['k'])) for x in npcs][:3])
    ch = [x for x in sp if 'field-cache' in x['cls']]; hs = [x for x in sp if 'cottage' in x['cls']]
    ok('3D scale: chests knee-to-waist (~0.8 m), houses several times taller', all(abs(x['ih'] - 0.8*u*x['k']) < 3 for x in ch) and all(abs(x['ih'] - 5.5*u*x['k']) < 4 for x in hs), (len(ch), len(hs)))
    tgt = None
    clear_modal(pg); pg.evaluate("document.getElementById('modal').hidden=true")
    for x in sorted(sp, key=lambda a: -a['z']):
        if 'cottage' in x['cls'] or not (0 < x['cx'] < 385 and 130 < x['cy'] < 760): continue
        hit = pg.evaluate(f"(()=>{{const e=document.elementFromPoint({x['cx']},{x['cy']});const m=e&&e.closest('#world .sprites .sprite');return m?m.dataset.act||'':null}})()")
        if hit: tgt = hit; break
    if tgt is None: print('   tapdbg', [(x['cls'][:24], round(x['cx']), round(x['cy']), pg.evaluate(f"(()=>{{let e=document.elementFromPoint({x['cx']},{x['cy']});const o=[];while(e&&o.length<6){{o.push(e.tagName+'.'+e.className);e=e.parentElement}}return o.join(' < ')}})()")) for x in sp])
    ok('3D icons: tappable (hit-test reaches a sprite)', tgt is not None, tgt)
    if tgt:
        pass
    pg.evaluate("document.querySelectorAll('.toast,#toast').forEach(t=>t.hidden=true)")
    pg.screenshot(path=SHOTS+'map-mobile-3d.png')
    try: pg.wait_for_function("() => { const a=[...document.querySelectorAll('#world .marks .npc.folk img')]; return a.length>=2 && a.every(i => (i.getAttribute('src')||'').includes('npc-')); }", timeout=8000, polling=200)
    except Exception: pass
    folk = pg.evaluate("[...document.querySelectorAll('#world .marks .npc.folk img')].map(i=>i.getAttribute('src'))")
    ok('Mara and Jon are cut-out figures, not badges', len(folk) >= 2 and all(f and 'npc-' in f for f in folk) and not pg.query_selector('#world .marks .other-pin'), folk)
    pg.evaluate("openTalk('sera')")
    try: pg.wait_for_function("() => { const i=document.querySelector('#modal .dialogue img.npc-face'); return i && (i.getAttribute('src')||'').includes('npc-sera') && i.getBoundingClientRect().height>120; }", timeout=8000, polling=200)
    except Exception: pass
    dl = pg.evaluate("(()=>{const i=document.querySelector('#modal .dialogue img.npc-face');const r=i.getBoundingClientRect();return [i.getAttribute('src'),r.height,document.querySelector('#modal .talk-choices').innerText.slice(0,200)]})()")
    ok('dialogue shows the villager figure', 'npc-sera' in dl[0] and dl[1] > 120, dl[:2])
    ok('choice lines in plain language', 'What happens' in dl[2] and 'Consequence' not in dl[2], dl[2][:80])
    pg.evaluate("document.querySelectorAll('.toast,#toast').forEach(t=>t.hidden=true)")
    pg.screenshot(path=SHOTS+'npc-dialogue.png')
    pg.evaluate("document.getElementById('modal').hidden=true")
    pg.evaluate('setZoom(16)'); settle(pg)
    st = pg.evaluate("[document.getElementById('world').classList.contains('third'), geo.pitch]")
    ok('zoom back: returns to flat map', (not st[0]) and st[1] < 1, st)
    c.close()

    # 2. Location denied -> fallback note, tap-to-move across many points (free mode)
    c = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    c.route('**/api/interpreter', realm_route)
    pg = c.new_page(); pg.on('pageerror', lambda e: ERR.append(str(e)))
    boot(pg); pg.wait_for_timeout(1500)
    note = pg.evaluate("document.querySelector('[data-geo-note]').textContent")
    ok('denied: fallback note shown', ('Mill Woods' in note or 'last known' in note), note)
    ok('denied: free mode', pg.evaluate('geoMode()') == 'free')
    pg.evaluate("document.head.insertAdjacentHTML('beforeend','<style>.qg-tracker,.qg-mini{display:none!important}</style>'); LifeCraftSpawns.off(); paintWorld()")  # tap geometry only (spawns covered by tests-spawns.py); quest tracker/minimap hidden (tests-features.py)
    mpp = pg.evaluate('156543.03392*Math.cos(stand().lat*Math.PI/180)/Math.pow(2,world.zoom)')
    good = 0; ui = []; pts = [(x, y) for x in (70, 150, 240, 320) for y in (200, 330, 470, 600)]
    for (x, y) in pts:
        clear_modal(pg)
        w = pg.evaluate("(()=>{const r=document.getElementById('world').getBoundingClientRect();const c=camera();return [r.x,r.y,c.ps.x,c.ps.y]})()")
        if pg.evaluate(f"!!(document.elementFromPoint({x},{y})||{{closest:()=>0}}).closest('.marks .node,.marks .npc,.marks .horde,.marks .field-cache,.marks .life,.marks .other-pin,[data-pin]')"):
            good += 1; continue  # tapping a mark opens it instead of walking
        if pg.evaluate(f"!!(document.elementFromPoint({x},{y})||{{closest:()=>0}}).closest('#lc-satchel,#world .dev-pad,#world .world-chrome')"):
            good += 1; ui.append((x, y)); continue  # map UI over that point (movement pad + HP/potion chip are on for every player now)
        s0 = pg.evaluate('stand()')
        pg.touchscreen.tap(x, y); pg.wait_for_timeout(120)
        pg.evaluate('if(geo.walk){geo.walk.dur=60}')
        # wait for the walk to finish instead of a fixed 450 ms: under CPU starvation rAF drops to ~1 fps and the
        # walk was still mid-way when stand() was read (a 'miss' that is only timing)
        try: pg.wait_for_function('!geo.walk && !geo.raf', timeout=15000, polling=100)
        except Exception: pass
        pg.wait_for_timeout(150); clear_modal(pg)
        s1 = pg.evaluate('stand()')
        dx = x - w[0] - w[2]; dy = y - w[1] - w[3]
        exp_e, exp_n = dx * mpp, -dy * mpp
        got_e = (s1['lng'] - s0['lng']) * 111320 * math.cos(math.radians(s0['lat'])); got_n = (s1['lat'] - s0['lat']) * 110574
        err = math.hypot(got_e - exp_e, got_n - exp_n); want = math.hypot(exp_e, exp_n)
        if err < max(4, want * 0.04): good += 1
        else: print('   miss', (x, y), round(exp_e), round(exp_n), round(got_e), round(got_n))
    ok(f'tap-to-move: {good}/{len(pts)} taps land where tapped', good == len(pts) and len(ui) <= 2, {'ui_points': ui})
    # Tap in 3D: tap above the player walks forward (north at bearing 0)
    pg.evaluate('setZoom(18)'); pg.wait_for_timeout(1600); clear_modal(pg)
    s0 = pg.evaluate('stand()'); pg.touchscreen.tap(195, 330); pg.wait_for_timeout(120)
    pg.evaluate('if(geo.walk){geo.walk.dur=60}'); pg.wait_for_timeout(450)
    s1 = pg.evaluate('stand()')
    br = pg.evaluate('-geo.bearing')  # geo.bearing is the CSS map rotation; the view heading is its negative
    mv = pg.evaluate(f"bearingTo({{lat:{s0['lat']},lng:{s0['lng']}}},{{lat:{s1['lat']},lng:{s1['lng']}}})")
    dd = abs((mv - br + 540) % 360 - 180)
    ok('3D tap: walks forward along the view heading', dd < 15, (round(br), round(mv)))
    c.close()

    # 3. Dev mode simulation
    c = b.new_context(viewport={'width': 1366, 'height': 860})
    c.route('**/api/interpreter', realm_route)
    pg = c.new_page(); pg.on('pageerror', lambda e: ERR.append(str(e)))
    pg.goto(URL + '?dev=1'); pg.wait_for_timeout(400); boot(pg)
    ok('dev: sim mode', pg.evaluate('geoMode()') == 'sim')
    ok('dev: movement pad visible', pg.is_visible('#world .dev-pad'))
    s0 = pg.evaluate('stand()'); pg.click('#world .dev-pad [data-id=n]'); pg.wait_for_timeout(500)
    s1 = pg.evaluate('stand()'); ok('dev: pad steps north', s1['lat'] > s0['lat'])
    pg.keyboard.down('ArrowRight'); pg.wait_for_timeout(600); pg.keyboard.up('ArrowRight'); pg.wait_for_timeout(200)
    s2 = pg.evaluate('stand()'); ok('dev: arrow key walks east', s2['lng'] > s1['lng'])
    pg.goto(URL + '?dev=0'); pg.wait_for_timeout(600)
    pg.evaluate("sheetOpen(false)"); pg.wait_for_timeout(300)
    pg.screenshot(path=SHOTS+'map-desktop.png')
    pg.evaluate("sheetOpen(true)"); pg.wait_for_timeout(500)
    ch = pg.evaluate("(()=>{const a=document.querySelector('#world .world-chrome').getBoundingClientRect(),p=document.getElementById('pane').getBoundingClientRect();return [a.right,p.left]})()")
    ok('desktop: map controls not under the side pane', ch[0] <= ch[1] + 1, ch)
    pg.screenshot(path=SHOTS+'map-desktop-panel.png')
    c.close()

    # 4. Realm overlay from real OSM features: Lee Ridge Road (Mill Woods) and London
    for tag, lat, lng in (('leeridge', 53.46739, -113.44159), ('london', 51.5115, -0.1250)):
        fresh(); c = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, geolocation={'latitude': lat, 'longitude': lng}, permissions=['geolocation'])
        c.route('**/api/interpreter', realm_route)
        pg = c.new_page(); pg.on('pageerror', lambda e: ERR.append(str(e)))
        boot(pg); pg.wait_for_timeout(9000)
        sh = pg.evaluate("realm.shown")
        ok(f'realm {tag}: houses and streets drawn from OSM', sh['b'] > 100 and sh['r'] > 20 and pg.evaluate("document.getElementById('world').classList.contains('realm-on')"), sh)
        ok(f'realm {tag}: caps respected', sh['b'] <= 900 and sh['r'] <= 600)
        ok(f'realm {tag}: cached by cell (or served from the bundled base set)', pg.evaluate("realm.source==='bundled' || Object.keys(localStorage).filter(k=>k.startsWith('lifecraft.realm2.')).length >= 1"))
        # registration: a building vertex projects to the same plane point as a mark would
        reg = pg.evaluate("""(()=>{const f=realmFeatures().find(f=>f.t==='b');if(!f)return [0,0,'no building drawn yet'];const P=project(f.c[0][0],f.c[0][1],world.zoom);const d=document.querySelector('#world .realm .rb').getAttribute('d');return [P.x-geo.anchor.x,P.y-geo.anchor.y,d.slice(0,40)]})()""")
        ok(f'realm {tag}: geo-anchored in plane coords', 'M' in reg[2], reg)
        pg.evaluate('setZoom(17)'); pg.wait_for_timeout(1500)
        labels = pg.evaluate("document.querySelectorAll('#world .realm text.rl').length")
        ok(f'realm {tag}: street names readable', labels >= 1, labels)
        pg.click('#world [data-act=street-names]'); pg.wait_for_timeout(600)
        ok(f'realm {tag}: street names can be hidden', pg.evaluate("document.querySelectorAll('#world .realm text.rl').length") == 0)
        pg.click('#world [data-act=street-names]'); pg.wait_for_timeout(600)
        pg.evaluate("document.querySelectorAll('.toast,#toast').forEach(t=>t.hidden=true)")
        if tag == 'leeridge': pg.screenshot(path=SHOTS+'map-overlay-flat.png')
        else: pg.screenshot(path=SHOTS+'map-overlay-flat-london.png')
        pg.evaluate('setZoom(18)'); pg.wait_for_timeout(2000)
        pg.wait_for_function("gl3d.full && gl3d.stats", timeout=90000, polling=300)
        hs = pg.evaluate("gl3d.stats")
        ok(f'realm {tag}: houses stand up in 3D (WebGL extrusions)', hs['houses'] >= 3, hs)
        if tag == 'leeridge':
            pg.evaluate("document.querySelectorAll('.toast,#toast').forEach(t=>t.hidden=true)")
            pg.screenshot(path=SHOTS+'map-overlay-3d.png')
        c.close()
    # Desktop overlay
    c = b.new_context(viewport={'width': 1366, 'height': 860}, geolocation={'latitude': 53.46739, 'longitude': -113.44159}, permissions=['geolocation'])
    c.route('**/api/interpreter', realm_route)
    pg = c.new_page(); boot(pg); pg.wait_for_timeout(9000); pg.evaluate('setZoom(17)'); pg.wait_for_timeout(1500)
    pg.screenshot(path=SHOTS+'map-overlay-desktop.png'); c.close()
    # Fallback: proxy + Overpass unreachable outside the bundled area (Calgary: Edmonton cells are bundled since nov19) -> basic map + note, no errors
    c = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, geolocation={'latitude': 51.0447, 'longitude': -114.0719}, permissions=['geolocation'])
    c.route('**/api/interpreter', lambda r: r.abort()); c.route('**/api/osm*', lambda r: r.abort())
    pg = c.new_page(); pg.on('pageerror', lambda e: ERR.append(str(e)))
    boot(pg); pg.wait_for_timeout(4000)
    note = pg.evaluate("document.querySelector('[data-geo-note]').textContent")
    ok('realm fallback: basic map + note when data fails', pg.evaluate("realm.failed && !document.getElementById('world').classList.contains('realm-on')") and "couldn't load" in note, note)
    ok('realm fallback: tiles still drawn', pg.evaluate("document.querySelectorAll('#world .ground img').length") > 4)
    pg.evaluate("geo.target=null;setZoom(18)"); pg.wait_for_function("gl3d.full && gl3d.stats && !geo.raf", timeout=90000, polling=300)
    ok('realm fallback: 3D view never empty (placeholder village while retrying)', pg.evaluate("gl3d.stats.houses > 20 && [...realm.cells.values()].some(c=>c.synthetic && c.retryAt > Date.now())"), pg.evaluate("gl3d.stats"))
    c.close()
    # Bundled fallback: default Lee Ridge spot shows the overlay even with every network source down
    c = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, geolocation={'latitude': 53.46739, 'longitude': -113.44159}, permissions=['geolocation'])
    c.route('**/api/interpreter', lambda r: r.abort()); c.route('**/api/osm*', lambda r: r.fulfill(status=504, content_type='application/json', body='{"error":"all mirrors failed"}'))
    pg = c.new_page(); pg.on('pageerror', lambda e: ERR.append(str(e)))
    boot(pg); pg.wait_for_timeout(5000)
    bs = pg.evaluate("[realm.source, document.getElementById('world').classList.contains('realm-on'), realm.shown && realm.shown.b]")
    ok('bundled fallback: Lee Ridge overlay with proxy + mirrors down', bs[0] == 'bundled' and bs[1] and (bs[2] or 0) > 20, bs)
    c.close()
    # Proxy first: /api/osm serves compact JSON, direct mirrors never touched
    import subprocess
    comp = _FIX['leeridge']  # the worker passes raw Overpass JSON through
    seen = {'osm': [], 'mirror': 0}
    def osm(r): seen['osm'].append(r.request.url); r.fulfill(status=200, content_type='application/json', body=_json.dumps(comp))
    def mir(r): seen['mirror'] += 1; r.abort()
    c = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, geolocation={'latitude': 53.46739, 'longitude': -113.44159}, permissions=['geolocation'])
    c.route('**/api/osm*', osm); c.route('**/api/interpreter', mir)
    c.route('**/assets/osm/**', lambda r: r.abort())  # Lily perf: bundled cells now go first (instant); the proxy is first among network sources
    pg = c.new_page(); pg.on('pageerror', lambda e: ERR.append(str(e)))
    boot(pg); pg.wait_for_timeout(4000)
    ps = pg.evaluate("[realm.source, document.getElementById('world').classList.contains('realm-on')]")
    ok('proxy: /api/osm used first (cell not bundled), same-origin, bbox param', ps == ['proxy', True] and seen['osm'] and '/api/osm?bbox=' in seen['osm'][0] and seen['osm'][0].startswith(URL), (ps, seen['osm'][:1]))
    ok('proxy: direct mirrors not called when proxy works', seen['mirror'] == 0, seen['mirror'])
    c.close()
    # Chase camera (headless renders slowly, so wait for the camera animation to settle rather than a fixed time)
    def settle(pg, t=60000):
        pg.wait_for_function("!geo.raf && !geo.walk", timeout=t, polling=150); pg.wait_for_timeout(200)
    for vw, vh, mob, shot in ((390, 844, True, SHOTS+'map-chase-cam.png'), (1366, 860, False, SHOTS+'map-chase-cam-desktop.png')):
        fresh(); c = b.new_context(viewport={'width': vw, 'height': vh}, is_mobile=mob, has_touch=mob, geolocation={'latitude': 53.46739, 'longitude': -113.44159}, permissions=['geolocation'])
        c.route('**/api/osm*', osm); c.route('**/api/interpreter', realm_route)
        pg = c.new_page(); pg.on('pageerror', lambda e: ERR.append(str(e)))
        boot(pg); pg.wait_for_timeout(3000)
        if mob: pg.evaluate("sheetOpen(false)")
        pg.evaluate("geo.target=null;geo.compass=null;geo.heading=null;geo.moveHeading=90;setZoom(18)"); settle(pg)
        z18 = pg.evaluate("(()=>{const h=document.querySelector('#world .hero3d').getBoundingClientRect();return [h.height, geo.pitch, geo.bearing, camera().ps.y/camera().H]})()")
        pg.evaluate("setZoom(20)"); settle(pg)
        z20 = pg.evaluate("(()=>{const w=document.getElementById('world').getBoundingClientRect(),h=document.querySelector('#world .hero3d').getBoundingClientRect();return {zoom:world.zoom,h:h.height,cx:h.x+h.width/2-w.x,feet:h.bottom-w.y,W:w.width,H:w.height,pitch:geo.pitch,bearing:geo.bearing,u:parseFloat(getComputedStyle(document.getElementById('world')).getPropertyValue('--u')),tiles:[...document.querySelectorAll('#world .ground img')].slice(0,1).map(i=>[i.dataset.k,i.getBoundingClientRect().width>0, i.style.width])[0]}})()")
        if mob:
            ok('chase: zoom past 19 allowed (ZMAX 21)', pg.evaluate("setZoom(25),world.zoom") == 21)
            pg.evaluate("setZoom(20)"); settle(pg)
        tag = 'mobile' if mob else 'desktop'
        ok(f'chase {tag}: camera faces heading (bearing = -heading)', abs(((z18[2] + 90 + 180) % 360) - 180) < 2 and abs(((z20['bearing'] + 90 + 180) % 360) - 180) < 2, (z18[2], z20['bearing']))
        ok(f'chase {tag}: lower camera at closer zoom (pitch rises)', z20['pitch'] > z18[1] + 4 and z18[1] >= 63, (z18[1], z20['pitch']))
        ok(f'chase {tag}: player in lower-centre', abs(z20['cx'] - z20['W']/2) < 6 and 0.72 < z20['feet']/z20['H'] < 0.84, z20)
        ok(f'chase {tag}: player large (>=30% of height at z20, grows with zoom)', z20['h'] >= 0.30 * z20['H'] and z20['h'] > z18[0] * 1.3, (round(z18[0]), round(z20['h'])))
        ok(f'chase {tag}: life-size zoom skips raster tiles (3D world instead)', pg.evaluate("document.getElementById('world').classList.contains('deep') || document.getElementById('world').classList.contains('gl-full')"))
        sp = pg.evaluate("[...document.querySelectorAll('#world .sprites .npc')].filter(n=>getComputedStyle(n).display!=='none').map(n=>[n.querySelector('img').getBoundingClientRect().height, parseFloat(n.style.getPropertyValue('--k'))])")
        ok(f'chase {tag}: NPCs life size next to the player (1.8 m x k)', all(abs(h - 1.8 * z20['u'] * k) < 3 for h, k in sp), sp[:3])
        # Smooth turn: new heading eases in over frames, not a jump
        pg.evaluate("geo.moveHeading=180;geoKick()"); pg.wait_for_function("geo.bearing < -91", polling='raf')
        mid = pg.evaluate("geo.bearing"); settle(pg); end = pg.evaluate("geo.bearing")
        ok(f'chase {tag}: heading change is smoothed', -178 < mid < -92 and abs(((end + 180 + 180) % 360) - 180) < 2, (mid, end))
        if mob:
            pg.evaluate("geo.compass=45;geoKick()"); settle(pg)
            ok('chase: device compass drives the camera when present', abs(((pg.evaluate('geo.bearing') + 45 + 180) % 360) - 180) < 2)
            pg.evaluate("geo.compass=null;geo.moveHeading=20;geoKick()"); settle(pg)
            pg.evaluate("setZoom(19)"); settle(pg)
        pg.evaluate("document.querySelectorAll('.toast,#toast').forEach(t=>t.hidden=true)")
        pg.screenshot(path=shot)
        pg.evaluate("setZoom(16)"); settle(pg)
        ok(f'chase {tag}: flat view kept at lower zooms', pg.evaluate("geo.pitch") < 1 and not pg.evaluate("document.getElementById('world').classList.contains('third')"))
        c.close()
    # 3D realm (WebGL) at close zoom: real footprints, true heights, tiles hidden; flat view unchanged
    for vw, vh, mob, tag in ((390, 844, True, 'mobile'), (1366, 860, False, 'desktop')):
        fresh(); c = b.new_context(viewport={'width': vw, 'height': vh}, is_mobile=mob, has_touch=mob, geolocation={'latitude': 53.46739, 'longitude': -113.44159}, permissions=['geolocation'])
        c.route('**/api/interpreter', realm_route); c.route('**/api/osm*', lambda r: r.fulfill(status=404, body='no'))
        pg = c.new_page(); pg.on('pageerror', lambda e: ERR.append(str(e)))
        pg.add_init_script("addEventListener('lifecraft:mapdata',()=>{window.__mapEv=(window.__mapEv||0)+1})")
        boot(pg); pg.wait_for_function("realm.cells.size >= 3 && [...realm.cells.values()].every(c=>c.status==='ok')", timeout=30000)
        flat = pg.evaluate("[document.querySelectorAll('#world .ground img').length, getComputedStyle(document.querySelector('#world .ground')).visibility, document.getElementById('world').classList.contains('gl-on')]")
        if mob:
            wk = pg.evaluate("""(()=>{let b=null,w=null;realm.cells.forEach(c=>c.feats.forEach(f=>{if(!b&&f.t==='b'&&f.c.length>4){const la=f.c.slice(0,-1).reduce((s,p)=>s+p[0],0)/(f.c.length-1),lo=f.c.slice(0,-1).reduce((s,p)=>s+p[1],0)/(f.c.length-1);b=[la,lo]}}));
              const r=[LifeCraftMap.isWalkable(b[0],b[1]), LifeCraftMap.isWalkable(53.46739,-113.44159+0.00001), LifeCraftMap.isWalkable(10,10)];
              realm.cells.forEach(c=>c.feats.forEach(f=>{if(!w&&f.t==='w'&&f.k==='area'){const la=f.c.slice(0,-1).reduce((s,p)=>s+p[0],0)/(f.c.length-1),lo=f.c.slice(0,-1).reduce((s,p)=>s+p[1],0)/(f.c.length-1);w=[la,lo]}}));
              r.push(w?LifeCraftMap.isWalkable(w[0],w[1]):false); return r})()""")
            ok('isWalkable: false in a building, true on the street, true with no data, false in water', wk == [False, True, True, False], wk)
        ok(f'3D realm {tag}: flat view keeps tiles, no WebGL', flat[0] > 4 and flat[1] == 'visible' and not flat[2], flat)
        pg.evaluate("geo.target=null;geo.moveHeading=200;setZoom(18)")
        pg.wait_for_function("gl3d.full && gl3d.stats && !geo.raf", timeout=90000, polling=300)
        st = pg.evaluate("[gl3d.stats, getComputedStyle(document.querySelector('#world .ground')).display, getComputedStyle(document.querySelector('#world .gl3d')).opacity, zp(), 2**zp()/(156543.03392*Math.cos(HERE.lat*Math.PI/180)), parseFloat(getComputedStyle(document.getElementById('world')).getPropertyValue('--u'))]")
        s3 = st[0]
        ok(f'3D realm {tag}: WebGL world drawn over hidden tiles', st[1] == 'none' and float(st[2]) == 1, st[1:3])
        ok(f'3D realm {tag}: real OSM houses extruded (>100) with roads, trees, fences', s3['houses'] > 100 and s3['roads'] > 20 and s3['trees'] > 20, s3)
        ok(f'3D realm {tag}: roughly true heights (avg 4.5-9 m) and real footprints (avg 60-400 m2)', 4.5 <= s3['avgH'] <= 9 and 60 <= s3['avgFootprint'] <= 400, (s3['avgH'], s3['avgFootprint']))
        ok(f'3D realm {tag}: batched draw calls (<= 40 meshes, culled by quadrant)', s3['draws'] <= 40 and s3['calls'] <= 60, (s3['draws'], s3['calls']))
        ok(f'3D realm {tag}: figures drawn as depth-tested standees + ambient wanderers', s3['figures'] >= 3 and s3['wanderers'] >= 1, (s3['figures'], s3['wanderers']))
        ok(f'3D realm {tag}: DPR capped (<= 1.5)', s3['dpr'] <= 1.5, s3['dpr'])
        ok(f'3D realm {tag}: DOM sprite art hidden under GL standees', pg.evaluate("document.getElementById('world').classList.contains('gl-figs')"))
        if mob:
            # dataReady now waits for every z15 cell in the 650 m spawn radius (LifeCraftMap.coverage()); cells load lazily
            try: pg.wait_for_function("LifeCraftMap.dataReady === true", timeout=60000, polling=250)
            except Exception: print('   coverage', pg.evaluate("JSON.stringify(LifeCraftMap.coverage())"))
            api = pg.evaluate("""(()=>{const c={lat:53.46739,lng:-113.44159};const pts=[];for(let i=0;i<20;i++)pts.push(LifeCraftMap.randomWalkablePoint(c,30,200));
              const okp=pts.filter(Boolean).every(p=>{const d=meters(c,p);return d>=29&&d<=201&&LifeCraftMap.isWalkable(p.lat,p.lng)});
              const r=LifeCraftMap.nearestRoad(53.46739,-113.44159);const sp=LifeCraftMap.believableSpot(53.46739,-113.44159);
              const ep=LifeCraftMap.edgePoints(53.46739,-113.44159,120);
              return [pts.filter(Boolean).length, okp, !!r && r.meters < 200, sp===null || LifeCraftMap.isWalkable(sp.lat,sp.lng), LifeCraftMap.nearestPath===LifeCraftMap.nearestRoad, ep.length>20 && ep.every(p=>LifeCraftMap.isWalkable(p.lat,p.lng)&&meters(c,p)<=121), LifeCraftMap.dataReady, window.__mapEv||0]})()""")
            lg = pg.evaluate("(()=>{if(!window.LifeCraftStory)return 'nostory';let n=0,arg=null;const o=LifeCraftStory.placeVisit;LifeCraftStory.placeVisit=v=>{n++;arg=v};const t=Date.now();LifeCraftMap.linger.at=null;LifeCraftMap.lingerCheck(t);LifeCraftMap.lingerCheck(t+60000);const a=n;LifeCraftMap.lingerCheck(t+6*60000);LifeCraftMap.lingerCheck(t+7*60000);LifeCraftStory.placeVisit=o;return [a,n,!!arg&&isFinite(arg.lat)]})()")
            ok('place lore: lingering 5 min reports one placeVisit({lat,lng,tags})', lg == [0, 1, True], lg)
            ok('map API: randomWalkablePoint in ring & walkable, nearestRoad/nearestPath, believableSpot, edgePoints walkable, dataReady + lifecraft:mapdata events', api[0] >= 15 and all(api[1:7]) and api[7] > 0, api)
        ok(f'3D realm {tag}: life-size scale (plane px/m == figure --u)', abs(st[4] - st[5]) / st[5] < 0.01, st[3:])
        import io
        from PIL import Image
        clear_modal(pg); pg.evaluate("document.getElementById('modal').hidden=true")
        im = Image.open(io.BytesIO(pg.screenshot())).convert('L').resize((40, 40)); d = list(im.getdata())
        px = [sum(1 for v in d if v > 40), round(sum(d) / len(d), 1)]
        ok(f'3D realm {tag}: rendered world has visible lit content', px[0] > 150 and px[1] > 18, px)
        hr = pg.evaluate("(()=>{const h=document.querySelector('#world .hero3d').getBoundingClientRect();return [h.height/innerHeight, document.querySelector('#world .hero3d img').getAttribute('src')]})()")
        ok(f'3D realm {tag}: player back view kept at life size', 0.18 <= hr[0] <= 0.3 and ('back-' in hr[1] or '/views/back/' in hr[1]), hr)  # 1e8ba4db: the DOM hero uses the class sprite's own back view
        pg.evaluate("document.querySelectorAll('.toast,#toast').forEach(t=>t.hidden=true)")
        clear_modal(pg); pg.evaluate("document.getElementById('modal').hidden=true")
        pg.screenshot(path=SHOTS+f'map3d-after-{tag}.png')
        pg.evaluate("setZoom(20)"); pg.wait_for_function("gl3d.full && !geo.raf", timeout=90000, polling=300); pg.wait_for_timeout(500)
        pg.screenshot(path=SHOTS+f'map3d-after-{tag}-z20.png')
        # tap-to-move on the 3D ground still lands on the ground ahead of the player (free mode)
        pg.evaluate("setZoom(16)"); pg.wait_for_function("!geo.raf && geo.pitch < 1", timeout=60000, polling=300)
        back = pg.evaluate("[document.getElementById('world').classList.contains('gl-on'), getComputedStyle(document.querySelector('#world .ground')).visibility, getComputedStyle(document.querySelector('#world .ground')).display]")
        ok(f'3D realm {tag}: back to flat view restores tiles', not back[0] and back[1] == 'visible' and back[2] != 'none', back)
        c.close()
    # Intro film (?intro=1 opts in; automated browsers skip it otherwise)
    BLOCK = "HTMLMediaElement.prototype.play=function(){this.dataset.tried=(+(this.dataset.tried||0)+1);return Promise.reject(new DOMException('blocked','NotAllowedError'))}"
    c = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    c.add_init_script(BLOCK)
    pg = c.new_page(); pg.on('pageerror', lambda e: ERR.append(str(e)))
    pg.goto(URL + '?intro=1'); pg.wait_for_timeout(1500)
    st = pg.evaluate("(()=>{const r=document.getElementById('intro');const v=r&&r.querySelector('video');const b=r&&r.querySelector('.intro-begin');return r&&[r.getBoundingClientRect().width,r.getBoundingClientRect().height,getComputedStyle(r).zIndex,v.currentSrc||v.querySelector('source').src,v.muted,!b.hidden,!!r.querySelector('.intro-skip'),r.dataset.state]})()")
    ok('intro: fullscreen overlay with the film over the app', st and st[0] == 390 and st[1] == 844 and 'intro-720.mp4' in st[3], st)
    ok('intro: autoplay with sound tried; blocked -> Tap to begin', st and st[4] is False and st[5] and st[7] == 'blocked', st)
    ok('intro: Skip shown for everyone', st and st[6])
    pg.screenshot(path=SHOTS+'intro.png')
    pg.evaluate("HTMLMediaElement.prototype.play=function(){return Promise.resolve()}")
    pg.click('#intro .intro-begin'); pg.wait_for_timeout(300)
    ok('intro: tap starts playback with sound', pg.evaluate("[document.getElementById('intro').dataset.state, document.querySelector('#intro video').muted]") == ['playing', False])
    pg.evaluate("document.querySelector('#intro video').dispatchEvent(new Event('ended'))"); pg.wait_for_timeout(200)
    ok('intro: fades out when the film ends', pg.evaluate("document.getElementById('intro').classList.contains('out')"))
    pg.wait_for_timeout(900)
    ok('intro: removed, app usable after', pg.evaluate("!document.getElementById('intro') && !!document.querySelector('form.create')"))
    ok('intro: remembered as seen', pg.evaluate("localStorage.getItem('lifecraft.introSeen')==='1'"))
    c.add_init_script("Object.defineProperty(Navigator.prototype,'webdriver',{get:()=>false})")
    pg2 = c.new_page(); pg2.goto(URL); pg2.wait_for_timeout(800)
    ok('intro: plays once only (not shown on the next visit)', pg2.evaluate("!document.getElementById('intro')"))
    c2 = b.new_context(viewport={'width': 390, 'height': 844}); c2.add_init_script(BLOCK); c2.add_init_script("Object.defineProperty(Navigator.prototype,'webdriver',{get:()=>false})")
    pg3 = c2.new_page(); pg3.goto(URL); pg3.wait_for_timeout(800)
    ok('intro: first visit (normal browser) shows it', pg3.evaluate("!!document.getElementById('intro')")); c2.close()
    c.close()
    c = b.new_context(viewport={'width': 1366, 'height': 860}); c.add_init_script(BLOCK)
    pg = c.new_page(); pg.goto(URL + '?dev=1&intro=1'); pg.wait_for_timeout(1200)
    ok('intro: Skip button in dev mode', pg.evaluate("!!document.querySelector('#intro .intro-skip')"))
    pg.click('#intro .intro-skip'); pg.wait_for_timeout(900)
    ok('intro: Skip goes to the app', pg.evaluate("!document.getElementById('intro')"))
    c.close()
    c = b.new_context(viewport={'width': 390, 'height': 844}); c.route('**/intro-720.mp4*', lambda r: r.abort())
    pg = c.new_page(); pg.goto(URL + '?intro=1'); pg.wait_for_timeout(2000)
    ok('intro: video load failure goes straight to the app', pg.evaluate("!document.getElementById('intro')"))
    c.close()
    c = b.new_context(viewport={'width': 390, 'height': 844}); pg = c.new_page(); pg.goto(URL); pg.wait_for_timeout(500)
    ok('intro: test hook skips it for automated runs', pg.evaluate("!document.getElementById('intro')"))
    c.close()
    b.close()
ok('no page errors', not ERR, ERR[:3])
print(f"\n{sum(1 for _, v in R if v)}/{len(R)} passed")
sys.exit(0 if all(v for _, v in R) else 1)
