"""integrate-v63 (ArtBot): v63 WebP + FX smoke on a BUILT tree (default /tmp/lc-integrate-v63).
Phone (390x844 touch) + desktop (1280x800). Checks: no page errors / console errors, the v63 WebP twins are what the network
loads (tatter, land-cracks, npc-*, player sprite.webp / phone/sprite.webp), FX art loads + renders (beam tints, loot_pop icons,
raven_circle, area_banner ornament). Shots: /workspace/lifecraft/shots/integrate-v63/{phone,desktop}-*.png"""
import sys, os, re, json, time
from pathlib import Path
sys.path.insert(0, '/workspace/lifecraft/tools/geo-harness')
import harness
from harness import GeoGame, serve, SPOTS, ROOT
harness.FIXTURE_DIRS.insert(0, ROOT / 'fixtures/mapbot')
BUILT = Path(os.environ.get('LC_BUILT', '/tmp/lc-integrate-v63'))
SHOTS = Path('/workspace/lifecraft/shots/integrate-v63'); SHOTS.mkdir(parents=True, exist_ok=True)
P = F = 0; RES = {}
def ok(name, cond, info=''):
    global P, F
    if cond: P += 1; print('PASS', name)
    else: F += 1; print('FAIL', name, json.dumps(info, default=str)[:700])

class Game(GeoGame):
    def __init__(self, port, lat, lng, web_root=None, viewport=(390, 844), mobile=True):
        super().__init__(port, lat, lng, web_root=web_root, viewport=viewport)
        if not mobile:   # rebuild the context as a desktop mouse browser
            self.ctx.close()
            self.ctx = self.browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]}, is_mobile=False, has_touch=False,
                geolocation={'latitude': lat, 'longitude': lng, 'accuracy': 5}, permissions=['geolocation'])
            self.ctx.route('**/api/osm*', self._osm); self.ctx.route(re.compile(r'.*/api/interpreter.*'), self._block)
            self.page = self.ctx.new_page(); self.page.on('pageerror', lambda e: self.errors.append(str(e)))
        self.net, self.cons, self.bad = [], [], []
        self.page.on('response', lambda r: self.net.append((r.url, r.status, r.headers.get('content-type', ''))))
        self.page.on('console', lambda m: m.type == 'error' and self.cons.append(m.text))
        self.page.on('requestfailed', lambda r: self.bad.append((r.url, r.failure)))

def _stamps():
    src = (BUILT / 'realm3d.js').read_text() + (BUILT / 'worldfx.js').read_text()
    return {m.group(1): './' + m.group(0) for m in re.finditer(r'(worldfx\.js|juice3d\.js)\?v=[0-9a-f]+', src)}
STAMPED = _stamps()

PROPS = """(()=>{const me=stand(),k=1/111320,kl=1/(111320*Math.cos(me.lat*Math.PI/180));
  const at=(dx,dy)=>({lat:me.lat+dy*k,lng:me.lng+dx*kl});
  window.__testProps={chests:[{id:'b-leg',rarity:'legendary',...at(-9,55)},{id:'b-epic',rarity:'epic',...at(12,38)},{id:'b-rare',rarity:'rare',...at(-14,26)},{id:'b-com',rarity:'common',...at(6,70)},
    {id:'b-near',rarity:'legendary',...at(1.2,6)}], caches:[], hordes:[], ravens:[]};
  LifeCraftMap.mapProps=()=>window.__testProps; setZoom(19)})()"""
STREETS = "gl3d.full && gl3d.stats && (gl3d.stats.roads>=1 || gl3d.stats.prairie>0) && !geo.raf"

def shot(pg, name):
    for i in range(3):   # SwiftShader capture can fail transiently on big viewports
        try: pg.screenshot(path=str(SHOTS / name), timeout=60000); return True
        except Exception as e: print('shot retry', name, str(e)[:120]); pg.wait_for_timeout(1500)
    return False

def run(port, tag, mobile, vp):
    s = SPOTS['lee_ridge']
    with Game(port, s['lat'], s['lng'], web_root=BUILT, viewport=vp, mobile=mobile) as g:
        pg = g.page
        g.boot('Ko', 'Sorcerer'); pg.reload()
        pg.wait_for_function("document.documentElement.classList.contains('art-ok')", timeout=30000, polling=200)
        pg.evaluate("if (typeof startGps==='function') startGps(); if (typeof HORDE_CONFIG!=='undefined') HORDE_CONFIG.triggerRange=-1")
        g.wait_data(120000)
        pg.evaluate(PROPS)
        # built trees stamp module URLs (?v=hash): import the SAME instance the game loaded, not a fresh unstamped copy
        # (stamps read from the built importer: the resource-timing buffer caps at 250 entries, and a fresh unstamped copy would
        #  re-run module top level and clobber window.__lcFx / __lcJuice)
        pg.evaluate("window.MOD=n=>(" + json.dumps(STAMPED) + ")[n]||('./'+n)")
        pg.wait_for_function(STREETS + " && gl3d.stats.fx && gl3d.stats.fx.chests>=5", timeout=180000, polling=500)
        time.sleep(3)
        ph = pg.evaluate("classAvatarArt.phone()")
        hero = pg.evaluate("(()=>{const i=document.querySelector('#world .hero3d img');return i?{src:i.currentSrc||i.src,w:i.naturalWidth,miss:i.classList.contains('art-missing')}:null})()")
        pg.evaluate("geo.bearing=0; applyCamera()"); time.sleep(1.5)
        shot(pg, f'{tag}-map-beams.png')
        b = pg.evaluate("(()=>{const o={};for(const [id,c] of __lcFx.chests){const p=c.v.pillar;o[id]={col:'#'+p.material.color.getHexString(),vis:p.visible,map:!!(p.material.map&&p.material.map.image)}}return o})()")
        try: pg.wait_for_function("gl3d.stats.juice.live.circling>=1", timeout=25000, polling=400)
        except Exception: pass
        circ = pg.evaluate("gl3d.stats.juice.live.circling")
        shot(pg, f'{tag}-ravens-circling.png')
        pg.evaluate("window.__seen={pops:0};setInterval(()=>{const j=gl3d.stats.juice;if(j&&j.live.pops)__seen.pops=1},30)")
        pg.evaluate("import(MOD('worldfx.js')).then(m=>m.openById('b-near'))")
        try: pg.wait_for_function("__seen.pops", timeout=20000, polling=50)
        except Exception: pass
        time.sleep(0.25); shot(pg, f'{tag}-chest-open-lootpop.png')
        pops = pg.evaluate("__seen.pops"); time.sleep(2.5)
        # in-page sampler: the banner removes itself after 3.6 s and slow software-GL frames can miss it from Python
        pg.evaluate("""window.__ban=null;const t=setInterval(()=>{const b=document.querySelector('.lc-jb.on');if(!b)return;const e=b.querySelector('em');
          __ban={cls:b.className,em:!!e,bg:e?getComputedStyle(e).backgroundImage:'',h:e?e.getBoundingClientRect().height:0};clearInterval(t)},20)""")
        pg.evaluate("import(MOD('juice3d.js')).then(m=>m.areaBanner('Lee Ridge Cemetery','grave'))")
        try: pg.wait_for_function("window.__ban", timeout=10000, polling=50)
        except Exception: pass
        shot(pg, f'{tag}-area-banner.png')
        ban = pg.evaluate("window.__ban")
        # parchment panel (tatter) + an NPC dialogue (npc-*.webp)
        time.sleep(3)
        pg.evaluate("(()=>{const n=(typeof NPCS!=='undefined'&&NPCS.find(x=>x.id==='sera'))||NPCS[0]; if (typeof talkTo==='function') talkTo(n.id); else document.querySelector('[data-act=talk]')&&document.querySelector('[data-act=talk]').click()})()")
        pg.wait_for_timeout(1500)
        npcimg = pg.evaluate("[...document.querySelectorAll('img.npc-face, #world .npc img')].map(i=>({src:i.currentSrc||i.src,w:i.naturalWidth}))")
        shot(pg, f'{tag}-npc-dialogue.png')
        pg.evaluate("document.getElementById('modal').hidden=true")
        if hasattr(pg, 'evaluate'): pg.evaluate("typeof sheetOpen==='function'&&sheetOpen(true)")
        pg.wait_for_timeout(1200)
        pane = pg.evaluate("(()=>{const p=document.querySelector('.panel, .sheet, .cache');return p?{bg:getComputedStyle(p).backgroundImage.slice(0,200),mask:(getComputedStyle(p).maskImage||getComputedStyle(p).webkitMaskImage||'').slice(0,200)}:null})()")
        shot(pg, f'{tag}-parchment-panel.png')
        time.sleep(1)
        urls = [(u.split('?')[0].split('/assets/', 1)[-1], st, ct) for u, st, ct in g.net if '/assets/' in u]
        def got(rx): return sorted({u for u, st, ct in urls if re.search(rx, u) and st < 400})
        R = dict(phone=ph, hero=hero, beams=b, circling=circ, pops=pops, banner=ban, npcimg=npcimg[:4], panel=pane,
                 webp_twins=got(r'^(tatter|land-cracks|npc-[a-z]+)\.(webp|png|jpg)$'), sprite=got(r'player/.*/sprite\.(webp|png)$'),
                 fx=got(r'sprites/(fx/(loot_beam|loot_pop|area_banner)|ravens/raven_circle)/'), ktx2=got(r'\.ktx2$'), avif=got(r'\.avif$'),
                 http_err=sorted({(u, st) for u, st, ct in urls if st >= 400})[:10], failed=g.bad[:10], cons=g.cons[:10], errors=g.errors[:10],
                 webp_ct=sorted({ct for u, st, ct in urls if u.endswith('.webp')}))
        RES[tag] = R
        T = tag + ': '
        ok(T + 'no page errors', not g.errors, g.errors[:5])
        ok(T + 'no console errors', not g.cons, g.cons[:8])
        ok(T + 'no failed asset requests / HTTP >= 400', not R['http_err'] and not [f for f in g.bad if '/assets/' in f[0]], [R['http_err'], g.bad[:5]])
        ok(T + 'tatter loads as WebP only', 'tatter.webp' in R['webp_twins'] and 'tatter.png' not in R['webp_twins'], R['webp_twins'])
        ok(T + 'land-cracks loads as WebP only', 'land-cracks.webp' in R['webp_twins'] and 'land-cracks.jpg' not in R['webp_twins'], R['webp_twins'])
        ok(T + 'npc-* load as WebP only (>=1, no PNG)', any(re.match(r'npc-.*\.webp', u) for u in R['webp_twins']) and not any(re.match(r'npc-.*\.png', u) for u in R['webp_twins']), R['webp_twins'])
        want = 'phone/sprite.webp' if mobile else '/sprite.webp'
        ok(T + f'hero sprite is {want} (phone()={ph})', R['sprite'] and all(u.endswith('sprite.webp') for u in R['sprite']) and all(('/phone/' in u) == mobile for u in R['sprite']) and hero and hero['w'] > 0, [R['sprite'], hero])
        ok(T + 'beam art + rarity tints', b.get('b-com', {}).get('col') == '#9c9890' and b.get('b-rare', {}).get('col') == '#2f6bff' and b.get('b-epic', {}).get('col') == '#9b4dff' and b.get('b-leg', {}).get('col') == '#ffb020' and any('loot_beam/beam.webp' in u for u in R['fx']), [b, R['fx']])
        ok(T + 'raven_circle loaded + ravens circling', circ >= 1 and any('raven_circle/atlas_albedo.webp' in u for u in R['fx']), [circ, R['fx']])
        ok(T + 'loot_pop icons loaded + pops shown on chest open', pops and any('loot_pop/atlas_albedo.webp' in u for u in R['fx']), [pops, R['fx']])
        ok(T + 'area banner uses the ornament', ban and ban['em'] and 'ornament' in ban['bg'] and ban['h'] > 0, ban)
        ok(T + 'no KTX2 / AVIF downloaded by default', not R['ktx2'] and not R['avif'], [R['ktx2'], R['avif']])

with serve(BUILT) as port:
    for tag, mob, vp in (('phone', True, (390, 844)), ('desktop', False, (1280, 800))):
        try: run(port, tag, mob, vp)
        except Exception as e: ok(tag + ' ran', False, repr(e)[:600])
json.dump(RES, open(SHOTS / 'results.json', 'w'), indent=1, default=str)
print(f'INTEGRATE-V63 SUMMARY {P} / {P + F}')
sys.exit(1 if F else 0)
