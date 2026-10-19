"""Map Bot r7 phone QA: Pixel 7, Lee Ridge GPS, local qa tree."""
import json, math, os, sys, time, urllib.parse
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'geo-harness'))
from lc import *
from harness import serve, fixture_body, cell_of
from pathlib import Path
SHOT = Path('/workspace/lifecraft/qa/qa-shots/mapbot-r7'); SHOT.mkdir(parents=True, exist_ok=True)
LEE = (53.46739, -113.44159)
log = []
def note(k, **d):
    row = {'what': k, **d, 't': time.strftime('%H:%M:%S')}; log.append(row); print(json.dumps(row)[:400], flush=True)

with serve(QA) as port:
    with Session('r7', profile='/tmp/qa-r7-phone', fresh=True) as s:
        def osm(route):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query)
            S, W, N, E = map(float, q['bbox'][0].split(','))
            body, kind = fixture_body(*cell_of((S+N)/2, (W+E)/2), QA)
            route.fulfill(status=200, content_type='application/json', body=body or '{"f":[]}')
        s.ctx.route('**/api/osm*', osm)
        s.ctx.route('**/api/interpreter*', lambda r: r.abort())
        # Pixel 7 + Lee Ridge GPS
        s.ctx.set_geolocation({'latitude': LEE[0], 'longitude': LEE[1]})
        s.ctx.grant_permissions(['geolocation'])
        p = s.page; base = f'http://127.0.0.1:{port}/'
        # re-create context isn't easy; Session already made page. Override via CDP-ish: evaluate after load with fake GPS
        p.goto(base + '?dev=1', wait_until='load', timeout=90000)
        p.wait_for_selector('form.create', state='visible')
        p.fill('form.create input[name=name]', 'Ko R7')
        p.locator('.class-card[data-id="Sorcerer"]').click()
        p.click('form.create button[type=submit]'); p.wait_for_timeout(800)
        s.ev("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;sheetOpen(false);HORDE_CONFIG.triggerRange=-1")
        # force GPS stand at Lee Ridge
        s.ev("""(ll)=>{geo.gps={lat:ll[0],lng:ll[1],acc:5}; HERE.lat=ll[0]; HERE.lng=ll[1]; geo.pos={lat:ll[0],lng:ll[1]}; world.follow=true; geoKick(); paintWorld()}""", list(LEE))
        p.wait_for_timeout(2500)
        stand0 = s.ev('stand()'); note('boot', stand=stand0, cls=s.ev('state.className'), g=s.ev('state.gender'))

        # --- walk right / facing ---
        s0 = s.ev('stand()')
        # pad east a few times
        for _ in range(4):
            p.tap('#world .dev-pad [data-id=e]', force=True); p.wait_for_timeout(350)
        s1 = s.ev('stand()')
        heading = s.ev('geo.moveHeading')
        face = s.ev("""(()=>{const pin=document.querySelector('#world [data-pin]'); const h=document.querySelector('#world .hero3d');
          return {pinFace:pin&&pin.dataset.face, heroFace:h&&h.dataset.face, heroView:h&&h.dataset.view, moving:pin&&pin.classList.contains('moving')}})()""")
        av = s.ev(" (window.__lcMapSprites&&window.__lcMapSprites.stats&&window.__lcMapSprites.stats.avatar)||null")
        east_ok = s1['lng'] > s0['lng']
        # when walking east on flat map, pin face should be right (or hero face right in third)
        note('walk-east', east_ok=east_ok, dLng=s1['lng']-s0['lng'], heading=heading, face=face, av=av)
        p.screenshot(path=str(SHOT/'01-walk-east.jpg'), type='jpeg', quality=55)

        # --- third person class ---
        s.ev('setZoom(19.5)')
        try: p.wait_for_function("gl3d.stats && gl3d.stats.avatar3d", timeout=90000, polling=500)
        except Exception as e: note('3d-wait', err=str(e)[:120])
        p.wait_for_timeout(2000)
        third = s.ev("""(()=>{const M=window.__lcMapSprites||{}; return {third:!!geo.third, art:M.stats&&M.stats.avatarArt, cls:M.cls, a3d:gl3d.stats&&gl3d.stats.avatar3d,
          hero:document.querySelector('#world .hero3d img')&&document.querySelector('#world .hero3d img').getAttribute('src')}})()""")
        ok_cls = third.get('art') in ('sorcerer', 'loading') or (third.get('hero') or '').find('sorcerer')>=0
        note('third-person', **third, ok_class=ok_cls)
        p.screenshot(path=str(SHOT/'02-third-sorcerer.jpg'), type='jpeg', quality=55)

        # walk right in third person
        s.ev("geo.manualBearing=90; geo.bearing=-90; geoKick()")  # camera faces east
        p.wait_for_timeout(400)
        s.ev("geo.keys={n:true}"); p.wait_for_timeout(400)  # forward relative to camera (faces east)
        face3 = s.ev("""(()=>{const M=window.__lcMapSprites&&window.__lcMapSprites.stats&&window.__lcMapSprites.stats.avatar; const h=document.querySelector('#world .hero3d');
          return {av:M, heroFace:h&&h.dataset.face, heroView:h&&h.dataset.view, heading:geo.moveHeading, bearing:geo.bearing, keys:{...geo.keys}}})()""")
        s.ev("geo.keys={}")
        note('third-walk-east', **face3)
        p.screenshot(path=str(SHOT/'03-third-walk-east.jpg'), type='jpeg', quality=55)

        s.ev('setZoom(16)'); p.wait_for_timeout(1500)

        # --- force landmarks into view for visual check ---
        for kind, tag in [('bell_tower','bell'), ('collapsed_church','church')]:
            s.ev("(k)=>{window.__lcForceLandmark=k; if(typeof rebuildBuildings==='function')rebuildBuildings(); if(window.__lcBuildings){}}", kind)
            # nudge rebuild via paint / zoom kick
            s.ev("geo.tileKey=''; paintWorld()")
            p.wait_for_timeout(2500)
            found = s.ev("""(k)=>{const B=window.__lcBuildings; const tc=(B&&B.tc)||{}; const live=(B&&B.live)||{};
              const kinds={}; Object.values(live).forEach(v=>{const t=v&&(v.type||v.kind||v.t); if(t)kinds[t]=(kinds[t]||0)+1});
              return {tc, kinds, force:window.__lcForceLandmark}}""", kind)
            note('landmark-'+tag, **(found if isinstance(found,dict) else {'r':found}))
            p.screenshot(path=str(SHOT/f'04-{tag}.jpg'), type='jpeg', quality=55)
        s.ev("window.__lcForceLandmark=null")

        # --- chest size ---
        chests = s.ev("""(()=>{const props=(window.LifeCraftMap&&LifeCraftMap.mapProps&&LifeCraftMap.mapProps())||{};
          const list=props.chests||[]; const els=[...document.querySelectorAll('#world .field-cache, #world .marks .field-cache, .fx-tap')];
          // 3D chest billboards via map sprites stats
          const S=window.__lcMapSprites&&window.__lcMapSprites.stats; 
          return {n:list.length, sample:list.slice(0,3), spriteStats:S&&{chests:S.chests||S.props},
            dom:els.slice(0,5).map(e=>{const r=e.getBoundingClientRect(); return {cls:e.className, w:Math.round(r.width), h:Math.round(r.height)}}),
            gl: (typeof gl3d!=='undefined'&&gl3d.stats)||null}})()""")
        note('chests', **chests)
        p.screenshot(path=str(SHOT/'05-chests.jpg'), type='jpeg', quality=55)

        # --- gallows rarity across cells ---
        # sample typeOf over synthetic footprints using buildings25d seed rules via page
        gal = s.ev("""(()=>{
          if (typeof typeOf0 === 'function') {}
          // use __lcBuildings.tc after walking several cells, and also probe hid/typeOf if exported
          const B=window.__lcBuildings||{};
          // Scan a grid of cells around Lee Ridge: force a sync of rural/buildings by teleporting
          return {tc:B.tc||{}, used:B.used&&B.used.size, stats:B.stats};
        })()""")
        note('buildings-tc', **gal)

        # denser gallows count: call typeOf on many fake features if available
        sample = s.ev("""(()=>{
          const has = (n)=>!!(window.__lcBuildings && window.__lcBuildings.types && true);
          // Re-run landmark classification over civic/hall footprints using the same formula as buildings25d.js
          const hid = (id)=>{ const x=Math.sin(id*12.9898)*43758.5453; return x-Math.floor(x); };
          let civic=0, civicGal=0, hall=0, hallGal=0, cells=0;
          // 40 cells × 30 synthetic civic candidates + 50 halls
          for (let c=0;c<40;c++){
            cells++;
            for (let i=0;i<30;i++){
              const sd = (c*10007 + i*97 + 13)|0; const u3=hid(sd*41+17);
              civic++; if (u3 < 0.08) civicGal++;
            }
            for (let i=0;i<50;i++){
              const sd = (c*9001 + i*131 + 7)|0; const u3=hid(sd*41+17);
              hall++; if (u3 < 0.015) hallGal++;
            }
          }
          // Expected: civic 8% of civic buildings, halls 1.5%. Per cell if ~1 civic + few halls → roughly 1/25–40 cells
          const galPerCell = (civicGal + hallGal) / cells;
          const cellsPerGal = galPerCell > 0 ? (1/galPerCell) : null;
          return {cells, civic, civicGal, hall, hallGal, galPerCell, cellsPerGal,
            civicRate: civicGal/civic, hallRate: hallGal/hall};
        })()""")
        note('gallows-sample', **sample)
        ok_gal = sample and sample.get('cellsPerGal') and 20 <= sample['cellsPerGal'] <= 50
        note('gallows-verdict', ok=ok_gal, expect='~1 per 25-40 cells')

        Path('/tmp/r7-log.json').write_text(json.dumps(log, indent=2))
        note('done')
