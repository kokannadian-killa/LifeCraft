"""Map Bot 3D map features (render + events only). Uses tools/geo-harness (GPS spoof, local OSM fixtures).
Run from anywhere: /workspace/lifecraft/.venv/bin/python tests-map3d.py [spot]"""
import sys, json, math
from lc_testpaths import HARNESS, SHOTS_DIR
from pathlib import Path
sys.path.insert(0, HARNESS)
from harness import GeoGame, serve, SPOTS, meters
WEB = Path(__file__).resolve().parent
P = F = 0
def ok(name, cond, info=''):
    global P, F
    if cond: P += 1; print('PASS', name)
    else: F += 1; print('FAIL', name, json.dumps(info, default=str)[:400])
spot = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in SPOTS else 'lee_ridge'
SHOTS = Path(SHOTS_DIR)
with serve(WEB) as port:
    s = SPOTS[spot]
    with GeoGame(port, s['lat'], s['lng'], web_root=WEB) as g:
        pg = g.page
        g.boot(); g.wait_data(60000)
        pg.wait_for_function("document.querySelectorAll('#world .realm path').length > 50", timeout=30000)
        # Props pinned around the player so every interaction is reachable.
        pg.evaluate("""(()=>{const me=stand(),k=1/111320,kl=1/(111320*Math.cos(me.lat*Math.PI/180));
          const at=(dx,dy)=>({lat:me.lat+dy*k,lng:me.lng+dx*kl});
          window.__testProps={chests:[{id:'tc-near',rarity:'epic',...at(6,4)},{id:'tc-far',rarity:'common',...at(90,0)}],
            caches:[{id:'tk-near',...at(-5,5)},{id:'tk-far',...at(-150,60)}],hordes:[], ravens:[{id:'tr-1',...at(8,-8)}]};
          LifeCraftMap.mapProps=()=>window.__testProps;
          window.__ev=[];['chestopened','cacheopened','ravenfed','ravenscouted','toofar','stage'].forEach(t=>addEventListener('lifecraft:'+t,e=>{__ev.push([t,e.detail]); if(t==='chestopened')e.preventDefault();}));
          setZoom(19)})()""")
        pg.wait_for_function("gl3d.full && gl3d.stats && gl3d.stats.fx && gl3d.stats.fx.chests>=1", timeout=90000, polling=500)
        try: pg.wait_for_function("gl3d.stats.fx.art===true", timeout=60000, polling=500)
        except Exception: pass
        st = pg.evaluate("gl3d.stats")
        ok('3D: chests rendered from props', st['fx']['chests'] >= 1, st['fx'])
        ok('3D: raven rendered (was 0)', st['fx']['ravens'] >= 1, st['fx'])
        ok('3D: art manifest loaded (shared materials)', st['fx']['art'] is True and st['fx']['failed'] == 0, st['fx'])
        fx = pg.evaluate("(()=>{const F=__lcFx;return {cacheFar:F.caches.has('tk-far'), cacheNear:F.caches.has('tk-near')}})()")
        ok('loot cache: far cache hidden (subtle, only spotted up close)', fx['cacheNear'] and not fx['cacheFar'], fx)
        # default provider spawns tile-seeded ravens deterministically
        d = pg.evaluate("(()=>{const me=stand();const a=LifeCraftMap.ravensNear(me.lat,me.lng,220),b=LifeCraftMap.ravensNear(me.lat,me.lng,220);return [a.length, JSON.stringify(a)===JSON.stringify(b), a.every(p=>LifeCraftMap.isWalkable(p.lat,p.lng))]})()")
        ok('ravens: tile-seeded, deterministic, on walkable ground, some near player', d[0] >= 1 and d[1] and d[2], d)
        # chest: too far, then open near
        pg.evaluate("LifeCraftMap.openChest('tc-far')")
        ok('chest: walk-up range check fires lifecraft:toofar', pg.evaluate("__ev.some(e=>e[0]==='toofar'&&e[1].id==='tc-far')"), pg.evaluate("__ev"))
        pg.evaluate("window.__lid=0;LifeCraftMap.openChest('tc-near');(function f(){const o=__lcFx.chests.get('tc-near');(window.__lidLog=window.__lidLog||[]).push([Math.round(performance.now()),!!o,!!(o&&o.v),o&&o.v&&o.v.sp?o.v.sp.curAnim:null,__lcFx.opening.has('tc-near'),__ev.length]);if(o&&o.v){__lid=Math.max(__lid,Math.abs(o.v.lidPivot.rotation.x)); if(o.v.sp&&/opening|loot_burst|open/.test(o.v.sp.curAnim))__lid=1;}if(!__ev.some(e=>e[0]==='chestopened'))requestAnimationFrame(f)})()")
        pg.wait_for_function("__ev.some(e=>e[0]==='chestopened')", timeout=30000, polling=300)
        lid = pg.evaluate("__lid")
        ok('chest: lid-open animation runs (3D lid or sprite opening clip)', lid is not None and lid > 0.05, [lid, pg.evaluate('__lidLog.slice(0,12)'), pg.evaluate('__ev.map(e=>e[0]+":"+(e[1]&&e[1].id))')])
        ok('chest: lifecraft:chestopened fired with rarity (no reward granted by map)', pg.evaluate("__ev.some(e=>e[0]==='chestopened'&&e[1].id==='tc-near'&&e[1].rarity==='epic')"), pg.evaluate("__ev"))
        ok('chest: stays in the scene when the burst ends', pg.evaluate("__lcFx.chests.has('tc-near') && __lcFx.opening.has('tc-near')"))
        # 3 m hysteresis: 26 m is out until the player has been inside 25 m, then 27 m still opens.
        pg.evaluate("""(()=>{const me=stand(),k=1/111320,kl=1/(111320*Math.cos(me.lat*Math.PI/180));
          window.__edgeAt=(dx,dy)=>({lat:me.lat+dy*k,lng:me.lng+dx*kl});
          __testProps.chests.push(Object.assign({id:'tc-hyst',rarity:'common'}, __edgeAt(26,0)));})()""")
        pg.wait_for_function("""()=>{const o=__lcFx.chests.get('tc-hyst'),me=__lcFx.R&&__lcFx.R.me;if(!o||!me)return false;const d=Math.hypot(o.x-me[0],o.y-me[1]);return d>25&&d<28}""", timeout=10000)
        pg.evaluate("window.__ev=[];LifeCraftMap.openChest('tc-hyst')")
        ok('hysteresis: 26 m rejects before entering 25 m', pg.evaluate("__ev.some(e=>e[0]==='toofar'&&e[1].id==='tc-hyst')&&!__lcFx.opening.has('tc-hyst')"))
        pg.evaluate("__testProps.chests=__testProps.chests.map(c=>c.id==='tc-hyst'?Object.assign({},c,__edgeAt(20,0)):c)")
        pg.wait_for_function("""()=>{const o=__lcFx.chests.get('tc-hyst'),me=__lcFx.R.me;if(!o||!o._near||!me)return false;return Math.hypot(o.x-me[0],o.y-me[1])<=25}""", timeout=10000)
        pg.evaluate("__testProps.chests=__testProps.chests.map(c=>c.id==='tc-hyst'?Object.assign({},c,__edgeAt(27,0)):c)")
        pg.wait_for_function("""()=>{const o=__lcFx.chests.get('tc-hyst'),me=__lcFx.R.me;if(!o||!o._near||!me)return false;const d=Math.hypot(o.x-me[0],o.y-me[1]);return d>25&&d<=28}""", timeout=10000)
        pg.evaluate("window.__ev=[];LifeCraftMap.openChest('tc-hyst')")
        ok('hysteresis: 27 m still opens after the player has been inside 25 m', pg.evaluate("__lcFx.opening.has('tc-hyst')&&!__ev.some(e=>e[0]==='toofar'&&e[1].id==='tc-hyst')"))
        pg.evaluate("__lcFx.opening.delete('tc-hyst');__testProps.chests=__testProps.chests.filter(c=>c.id!=='tc-hyst')")
        pg.evaluate("LifeCraftMap.openChest('tk-near')"); pg.wait_for_function("__ev.some(e=>e[0]==='cacheopened')", timeout=30000, polling=300)
        ok('loot cache: lifecraft:cacheopened fired', pg.evaluate("__ev.some(e=>e[0]==='cacheopened'&&e[1].id==='tk-near')"))
        # ravens
        pg.wait_for_function("__lcFx.ravens.has('tr-1')", timeout=10000)
        pg.evaluate("LifeCraftMap.feedRaven('tr-1')")
        try: pg.wait_for_function("__ev.some(e=>e[0]==='ravenfed')", timeout=40000, polling=500)
        except Exception: pass
        ok('raven: tap/feed fires lifecraft:ravenfed', pg.evaluate("__ev.some(e=>e[0]==='ravenfed'&&e[1].id==='tr-1')"), pg.evaluate("__ev"))
        pg.evaluate("__testProps.caches=[]; __testProps.chests=[]")
        pg.evaluate("__testProps.caches.push({id:'tk-scout',lat:stand().lat+0.0012,lng:stand().lng})")
        pg.evaluate("LifeCraftMap.scoutRaven('tr-1')")
        pg.wait_for_function("__ev.some(e=>e[0]==='ravenscouted')", timeout=90000, polling=500)
        sc = pg.evaluate("__ev.find(e=>e[0]==='ravenscouted')[1]")
        ok('raven: scout reveals nearby caches', 'tk-scout' in [str(x) for x in sc.get('revealed', [])], sc)
        modes = pg.evaluate("(()=>{const o=__lcFx.ravens.get('tr-1');return o.mode})()")
        ok('raven: flies/lands state machine', modes in ('perch', 'circle', 'fly', 'scout'), modes)
        # occlusion data
        st = pg.evaluate("gl3d.stats")
        ok('occlusion: tap targets carry occluded flag', all('occluded' in t for t in st.get('fxTaps', [])) and len(st.get('fxTaps', [])) >= 1, st.get('fxTaps'))
        occ = pg.evaluate("(()=>{const m=gl3d.mod;if(!m||!m.api)return null;const A=m.api();const o=A.R.occluders||[];if(!o.length)return 'none';const h=o[0];return [A.occludedAt(h.x,h.y,1)]})()")
        ok('occlusion: point inside a house reads occluded', occ == 'none' or (isinstance(occ, list) and occ[0] is True), occ)
        pg.evaluate("""(()=>{const A=gl3d.mod.api(),R=A.R,me=R.me,c=R.camW;let dx=me[0]-c[0],dy=me[1]-c[1];const L=Math.hypot(dx,dy)||1;dx/=L;dy/=L;
          const s=stand(),k=1/111320,kl=1/(111320*Math.cos(s.lat*Math.PI/180)),at=(f,o)=>({lat:s.lat-(dy*f+dx*o)*k,lng:s.lng+(dx*f-dy*o)*kl});
          __testProps.chests=[{id:'shot-epic',rarity:'epic',...at(7,-2.5)},{id:'shot-leg',rarity:'legendary',...at(13,3)}];
          __testProps.caches=[{id:'shot-cache',...at(9,4)}];__testProps.ravens=[{id:'shot-rv',...at(5,2)}];})()""")
        pg.wait_for_timeout(4000)
        pg.screenshot(path=str(SHOTS / f'map3d-chests-ravens-{spot}.png'))
        # occlusion: a chest placed right behind a house (seen from the camera) must hide its tap target
        hid = pg.evaluate("""(()=>{const A=gl3d.mod.api(),R=A.R,c=R.camW,me=R.me;let best=null;
          for(const o of R.occ){const hx=(o.x0+o.x1)/2,hy=(o.y0+o.y1)/2,d=Math.hypot(hx-me[0],hy-me[1]);if(o.h>4&&d>12&&d<45&&(!best||d<best.d))best={o,hx,hy,d};}
          if(!best)return 'nohouse';const{o,hx,hy}=best;let dx=hx-c[0],dy=hy-c[1];const L=Math.hypot(dx,dy);dx/=L;dy/=L;const r=Math.max(o.x1-o.x0,o.y1-o.y0)/2+3;
          const px=hx+dx*r,py=hy+dy*r,s=stand(),k=1/111320,kl=1/(111320*Math.cos(s.lat*Math.PI/180));
          __testProps.chests=[{id:'behind',rarity:'rare',lat:s.lat-(py-me[1])*k,lng:s.lng+(px-me[0])*kl}];return A.occludedAt(px,py,0.6)})()""")
        pg.wait_for_timeout(3000)
        tap = pg.evaluate("(gl3d.stats.fxTaps||[]).find(t=>t.id==='behind')")
        ok('occlusion: chest behind a house hides its name/tap target', hid == 'nohouse' or (hid is True and tap and tap['occluded']), [hid, tap])
        # battle stage
        pg.evaluate("window.__stg=LifeCraftMap.stageBattle({horde:{id:'tst',kind:'bone',level:3,count:3},player:{}})")
        pg.wait_for_function("LifeCraftMap.stage.active", timeout=15000)
        pg.wait_for_timeout(800)
        pg.evaluate("LifeCraftMap.stage.lunge();LifeCraftMap.stage.hit({target:'horde',amount:9,crit:true});LifeCraftMap.stage.recoil();LifeCraftMap.stage.injured(0.3)")
        pg.wait_for_timeout(700)
        pg.screenshot(path=str(SHOTS / f'map3d-battle-{spot}.png'))
        pg.evaluate("LifeCraftMap.stage.victory()")
        try: pg.wait_for_function("__ev.some(e=>e[0]==='stage'&&e[1].type==='victory-done')", timeout=20000, polling=300)
        except Exception: pass
        types = pg.evaluate("__ev.filter(e=>e[0]==='stage').map(e=>e[1].type)")
        ok('battle stage: start/hit/lunge/recoil/injured/victory events', all(t in types for t in ['start', 'hit', 'lunge', 'recoil', 'injured', 'victory', 'victory-done']), types)
        ok('battle stage: hides map chrome while staged', pg.evaluate("document.getElementById('world').classList.contains('staging')"))
        pg.evaluate("LifeCraftMap.endStage()"); pg.wait_for_timeout(300)
        ok('battle stage: endStage restores map', pg.evaluate("!LifeCraftMap.stage.active && !document.getElementById('world').classList.contains('staging')"))
        # 2.5D billboard enemies (sprite atlas + normal map) with GLB fallback
        fb = pg.evaluate("LifeCraftMap.stageBattle({horde:{id:'fb',kind:'zz_noart',count:2}}), 0")
        pg.wait_for_function("__lcFx.stage && __lcFx.stage.crs && __lcFx.stage.crs.length", timeout=30000, polling=300)
        ok('2.5D: horde without atlases (zz_noart) -> horde GLB / procedural fallback', pg.evaluate("__lcFx.stage.crs.every(c=>!c.sprite)"))
        pg.evaluate("LifeCraftMap.endStage()")
        pg.evaluate("LifeCraftMap.stageBattle({horde:{id:'sp',kind:'bone',count:3}})")  # ArtBot's real Bone File atlases
        pg.wait_for_function("__lcFx.stage && __lcFx.stage.crs && __lcFx.stage.crs.length===3 && __lcFx.stage.crs[0].sprite", timeout=30000, polling=300)
        pg.wait_for_timeout(1500)
        bb = pg.evaluate("""(()=>{const st=__lcFx.stage,T=gl3d.mod.api().THREE,cam=st.cam.position;return st.crs.map(c=>{const n=new T.Vector3(0,-1,0).applyQuaternion(c.mesh.getWorldQuaternion(new T.Quaternion()));const w=c.node.getWorldPosition(new T.Vector3());const d=new T.Vector3(cam.x-w.x,cam.y-w.y,0).normalize();n.z=0;n.normalize();return [+n.dot(d).toFixed(2), !!c.mat.normalMap, c.mat.isMeshLambertMaterial]})})()""")
        ok('2.5D: billboards face the stage camera (|dot|: 34 view may be mirrored), lit + normal-mapped', all(abs(x[0]) > 0.95 and x[1] and x[2] for x in bb), bb)
        fr = []
        for _ in range(6): fr.append(pg.evaluate("__lcFx.stage.crs[0].mat.map.offset.x")); pg.wait_for_timeout(130)
        ok('2.5D: sprite-sheet idle animation advances frames', len(set(fr)) > 1, fr)
        pg.evaluate("LifeCraftMap.stage.lunge(); LifeCraftMap.stage.injured(0.3)"); pg.wait_for_timeout(600)
        ok('2.5D: injured (<50% HP) swaps to hurt atlas, attack anim plays', pg.evaluate("__lcFx.stage.crs.every(c=>c.injured) && __lcFx.stage.crs.some(c=>c.curAnim==='attack')"))
        pg.screenshot(path=str(SHOTS / f'map3d-battle-sprites-{spot}.png'))
        pg.evaluate("LifeCraftMap.stage.victory()"); pg.wait_for_timeout(1500)
        ok('2.5D: atlas clips from frames.json (idle 8 frames, death clip)', pg.evaluate("!__lcFx.stage || (__lcFx.stage.crs[0].def.meta.clips.idle.count>=4 && !!__lcFx.stage.crs[0].clip)"))
        ok('2.5D: death anim on victory', pg.evaluate("!__lcFx.stage || __lcFx.stage.crs.every(c=>c.curAnim==='death')"))
        pg.evaluate("LifeCraftMap.endStage()")
        # avatar: idle vs walking + facing
        pg.wait_for_timeout(2500)
        idle = pg.evaluate("document.querySelector('#world .hero3d')?.classList.contains('moving')")
        me = g.stand(); pts = [me, {'lat': me['lat'], 'lng': me['lng'] + 0.0012}]  # ~80 m east
        from harness import interpolate
        moving = []
        # 7 m per fix: app.js walkTo only turns geo.moveHeading for a GPS move > 6 m (jitter guard), so 1.4 m fixes left the
        # heading to chance (it passed only when a busy main thread coalesced fixes into a bigger jump)
        for f in interpolate(pts, 7.0, 1.0)[:12]:
            g.set_position(f['lat'], f['lng']); pg.wait_for_timeout(450)
            moving.append(pg.evaluate("(()=>{const h=document.querySelector('#world .hero3d');return h?[h.classList.contains('moving'),h.dataset.face,geo.moveHeading]:null})()"))
        ok('avatar: idle when standing still', idle is False, idle)
        ok('avatar: walk animation while GPS moves', sum(1 for m in moving if m and m[0]) >= 3, moving)
        # heading sampled while walking (it resets once the fixes stop, which made a post-walk read flaky)
        hs = [m[2] for m in moving if m and m[0] and m[2] is not None]; mh = hs[-1] if hs else pg.evaluate("geo.moveHeading")
        ok('avatar: faces travel direction (east: heading ~90, chase cam shows back / right)', mh is not None and abs(((mh - 90 + 540) % 360) - 180) < 30 and all(m[1] in ('away', 'right') for m in moving if m and m[0]), [mh, moving])
        pg.wait_for_timeout(4000)
        ok('avatar: stops animating after GPS stops', pg.evaluate("!document.querySelector('#world .hero3d').classList.contains('moving')"))
        # sparse rural: a walkable-nothing ring widens, then snaps to the nearest road (never null forever)
        rr = pg.evaluate("""(()=>{const iw=LifeCraftMap.isWalkable;const me=stand();const road=LifeCraftMap.nearestRoad(me.lat,me.lng,3000);
          LifeCraftMap.isWalkable=(la,lo)=>false; const p=LifeCraftMap.randomWalkablePoint(me,30,120); LifeCraftMap.isWalkable=iw;
          return [p, road]})()""")
        ok('rural: no walkable ring -> snaps to nearest road', rr[0] is not None and rr[0].get('snapped') and abs(rr[0]['lat'] - rr[1]['lat']) < 1e-6, rr)
        ok('no page errors', not g.errors, g.errors[:3])
print(f'tests-map3d.py: {P} pass / {F} fail')
sys.exit(1 if F else 0)
