"""World spawns (app.js): hordes, chests and rare loot caches seeded per ~250 m cell + 3 h window.
Run: serve this folder, then  LC_URL=http://localhost:8765/ python tests-spawns.py"""
import os, sys
from playwright.sync_api import sync_playwright
URL = os.environ.get('LC_URL', 'http://localhost:8765/'); R = []; errs = []
def ok(n, c, i=''): R.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n + (('  ' + str(i)) if i != '' else ''))
SPOTS = {'leeridge': (53.4552, -113.4281), 'tokyo': (35.6595, 139.7005), 'london': (51.5079, -0.1281), 'sydney': (-33.8688, 151.2093), 'reykjavik': (64.1466, -21.9426)}
NEAR = "((r)=>({h:FIELD.hordes.filter(x=>x.spawn&&meters(stand(),x)<=r).length,c:FIELD.caches.filter(x=>x.spawn&&!x.loot&&meters(stand(),x)<=r).length}))"
def go(pg, lat, lng): pg.evaluate(f"geo.pos={{lat:{lat},lng:{lng}}}; LifeCraftSpawns.sync(true)")
with sync_playwright() as p:
    b = p.chromium.launch()
    for vp in [{'width': 390, 'height': 844}, {'width': 1366, 'height': 900}]:
        tag = f"[{vp['width']}]"
        c = b.new_context(viewport=vp)
        c.route('**/api/osm*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"f":[]}'))
        c.route('**/api/interpreter', lambda r: r.fulfill(status=200, content_type='application/json', body='{"elements":[]}'))
        pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL + '?dev=0'); pg.wait_for_timeout(500)
        pg.fill('form.create input[name=name]', 'Ko'); pg.click('.class-card[data-id=Sorcerer]', force=True)
        pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(400)
        pg.evaluate("state.toured=true; save(); document.getElementById('modal').hidden=true; HORDE_CONFIG.triggerRange=-1; LifeCraftSpawns.SPAWN.noDataMs=0")
        ok(tag + ' battle.js own spawner yields to world spawns', pg.evaluate("HORDE_CONFIG.count===0 && FIELD.hordes.every(h=>h.spawn)"))
        # deterministic per cell + window
        d = pg.evaluate("(()=>{const S=LifeCraftSpawns,cell=S.cellsAround(stand())[12],w=S.window();const a=JSON.stringify(S.planCell(cell,w)),b2=JSON.stringify(S.planCell(cell,w)),n=JSON.stringify(S.planCell(cell,w+1));return [a===b2,a!==n]})()")
        ok(tag + ' same cell+window -> same spawns; next window differs', d == [True, True], d)
        # QA nov19: a point whose own OSM cell hasn't loaded is not used (it could sit in a house); after cellWaitMs it is.
        # Keep the default cellWaitMs (60s) for this check. If it is 0, Date.now()-boot can be > 0 in the same evaluate and far looks ready.
        cr = pg.evaluate("(()=>{const S=LifeCraftSpawns,b=S.state.boot,me=stand(),far={lat:me.lat+0.05,lng:me.lng+0.05};S.state.boot=Date.now();const a=[S.cellReady(me),S.cellReady(far)];S.state.boot=Date.now()-S.SPAWN.cellWaitMs-1;a.push(S.cellReady(far));S.state.boot=b;return a})()")
        ok(tag + ' spawn points wait for their own OSM cell (then place anyway after cellWaitMs)', cr == [True, False, True], cr)
        # OSM is stubbed empty and the later tests teleport: don't wait for cells
        pg.evaluate("LifeCraftSpawns.SPAWN.cellWaitMs=0")
        # density worldwide. A single 3 h window at one coordinate can be sparse
        # (Lee Ridge has had 1 chest within 300 m on master too). If the live
        # 300 m count is short, also accept the spot when the median over the
        # day's 8 windows still has a few of each, and the current window is not empty.
        DENSITY = """(()=>{
          const near=(r)=>({h:FIELD.hordes.filter(x=>x.spawn&&meters(stand(),x)<=r).length,c:FIELD.caches.filter(x=>x.spawn&&!x.loot&&meters(stand(),x)<=r).length});
          const live=near(300);
          if(live.h>=3 && live.c>=3) return Object.assign({ok:true,how:'live'}, live);
          const S=LifeCraftSpawns, me=stand(), w0=S.window(), cells=S.cellsAround(me);
          const per=[];
          for(let dw=0; dw<8; dw++){
            let h=0,c=0;
            for(const cell of cells){
              const plan=S.planCell(cell, w0+dw);
              if(!plan) continue;
              for(const s of plan){
                if(meters(me,{lat:s.lat,lng:s.lng})>300) continue;
                if(s.type==='horde') h++;
                else if(s.type==='chest') c++;
              }
            }
            per.push({h,c});
          }
          const mid=(k)=>{const a=per.map(p=>p[k]).sort((x,y)=>x-y); const n=a.length; return n? (n%2? a[(n-1)/2] : (a[n/2-1]+a[n/2])/2) : 0;};
          const mh=mid('h'), mc=mid('c');
          return {ok: live.h>=1 && live.c>=1 && mh>=3 && mc>=3, how:'median-windows', h:live.h, c:live.c, mh, mc, per};
        })()"""
        for name, (lat, lng) in SPOTS.items():
            go(pg, lat, lng); n = pg.evaluate(DENSITY)
            ok(tag + f' {name}: a few hordes and chests within 300 m', n.get('ok'), n)
        # rarity of loot caches (over many cells)
        rate = pg.evaluate("(()=>{const S=LifeCraftSpawns,w=S.window(),M=LifeCraftMap,rw=M.randomWalkablePoint;M.randomWalkablePoint=(c,a,b,r)=>({lat:c.lat+(r()-.5)*.002,lng:c.lng+(r()-.5)*.003});try{let n=0,k=0;for(let i=0;i<20;i++)for(let j=0;j<20;j++){const cy=20000+i,cx=300000+j,rowLat=(cy+.5)*250/111320,kx=111320*Math.cos(rowLat*Math.PI/180);const p=S.planCell({cx,cy,center:{lat:rowLat,lng:(cx+.5)*250/kx}},w);k++;if(p.some(s=>s.type==='cache'))n++}return n/k}finally{M.randomWalkablePoint=rw}})()")
        ok(tag + ' loot caches rare (~1 per 4-5 cells)', 0.12 <= rate <= 0.32, rate)
        # walking around: spawns stay put
        go(pg, *SPOTS['leeridge'])
        before = pg.evaluate("FIELD.hordes.concat(FIELD.caches).filter(x=>x.spawn).map(x=>x.id+'@'+x.lat.toFixed(6)+','+x.lng.toFixed(6))")
        go(pg, SPOTS['leeridge'][0] + 0.0009, SPOTS['leeridge'][1] + 0.0005)
        after = pg.evaluate("FIELD.hordes.concat(FIELD.caches).filter(x=>x.spawn).map(x=>x.id+'@'+x.lat.toFixed(6)+','+x.lng.toFixed(6))")
        common = set(before) & set(after)
        ok(tag + ' walking 100 m keeps spawns in place', len(common) >= len(before) * 0.6 and all(i.split('@')[0] not in [a.split('@')[0] for a in after] or i in after for i in before), (len(before), len(common)))
        # walkable only (stub: south half blocked) and null -> not placed, retried later
        go(pg, *SPOTS['london'])
        pg.evaluate("window.__w=LifeCraftMap.isWalkable; LifeCraftMap.isWalkable=()=>false; LifeCraftSpawns.state.placed.clear(); LifeCraftSpawns.sync(true)")
        ok(tag + ' no walkable spot -> nothing placed, no crash', pg.evaluate("FIELD.hordes.filter(h=>h.spawn).length + FIELD.caches.filter(c=>c.spawn).length") == 0 and pg.evaluate("LifeCraftSpawns.state.placed.size") == 0)
        pg.evaluate("LifeCraftMap.isWalkable=(lat)=>lat>stand().lat; LifeCraftSpawns.sync(true)")
        ok(tag + ' retried later: spawns appear, only on walkable ground', pg.evaluate("(()=>{const a=FIELD.hordes.concat(FIELD.caches).filter(x=>x.spawn);return a.length>5&&a.every(x=>x.lat>stand().lat)})()"))
        pg.evaluate("LifeCraftMap.isWalkable=(lat)=>lat<stand().lat; window.dispatchEvent(new Event('lifecraft:mapdata'))")
        ok(tag + ' mapdata re-plans cells that became unwalkable', pg.evaluate("FIELD.hordes.concat(FIELD.caches).filter(x=>x.spawn).every(x=>x.lat<stand().lat)"))
        pg.evaluate("LifeCraftMap.isWalkable=__w; LifeCraftSpawns.state.placed.clear(); LifeCraftSpawns.sync(true)")
        ok(tag + ' no horde pops in within 45 m', pg.evaluate("FIELD.hordes.filter(h=>h.spawn).every(h=>meters(stand(),h)>=45)"), pg.evaluate("FIELD.hordes.filter(h=>h.spawn&&meters(stand(),h)<45).map(h=>[h.id,h.name,Math.round(meters(stand(),h))])"))
        # hidden loot cache: not drawn until within 40 m, reveal sound gated
        go(pg, *SPOTS['leeridge'])
        cache = pg.evaluate("(()=>{for(let i=0;i<60;i++){const c=FIELD.caches.find(x=>x.loot&&meters(stand(),x)>60);if(c)return c;geo.pos=shift(stand().lat,stand().lng,260,0);LifeCraftSpawns.sync(true)}return null})()")
        ok(tag + ' found a loot cache by walking', cache is not None)
        if cache:
            pg.evaluate("paintWorld()")
            ok(tag + ' loot cache hidden beyond 40 m', pg.query_selector(f".field-cache[data-id='{cache['id']}']") is None)
            pg.evaluate("window.__plays=[]; const o=LifeCraftSound.play; LifeCraftSound.play=function(e){__plays.push(e);return o.apply(this,arguments)}; state.sound=false")
            pg.evaluate(f"geo.pos=shift({cache['lat']},{cache['lng']},20,0); LifeCraftSpawns.sync(true); paintWorld()")
            ok(tag + ' revealed within 40 m (violet loot cache drawn)', pg.query_selector(f".field-cache.loot[data-id='{cache['id']}']") is not None)
            ok(tag + ' reveal sound off when sound option off', 'cache-reveal' not in pg.evaluate("__plays"))
            pg.evaluate("state.sound=true; __plays=[]")
            xp0 = pg.evaluate("state.xp+state.level*1e6")
            pg.evaluate(f"openFieldCache('{cache['id']}')")
            ok(tag + ' loot cache pays + loot sound with sound on', pg.evaluate("state.xp+state.level*1e6") > xp0 and 'loot' in pg.evaluate("__plays"))
            pg.evaluate("document.getElementById('modal').hidden=true")
        # chest consumed for its window, persisted across reload.
        # J2: the pickup frame must not save or repaint the whole map; the save lands on idle.
        go(pg, *SPOTS['leeridge'])
        chest = pg.evaluate("FIELD.caches.find(x=>x.spawn&&!x.loot).id")
        snap = pg.evaluate("""(id) => {
          const before = localStorage.getItem(KEY);
          const sel = '#world .marks .field-cache[data-id="' + CSS.escape(String(id)) + '"]';
          paintWorld();
          const had = !!document.querySelector(sel);
          let paints = 0;
          const pw = paintWorld;
          paintWorld = function () { paints++; return pw.apply(this, arguments); };
          let snap;
          try {
            openFieldCache(id);
            snap = {
              had,
              paints,
              savedNow: localStorage.getItem(KEY) !== before,
              marker: !!document.querySelector(sel),
              modal: !document.getElementById('modal').hidden
            };
          } finally {
            paintWorld = pw;
            document.getElementById('modal').hidden = true;
          }
          return snap;
        }""", chest)
        ok(tag + ' pickup does not repaint the map', snap['had'] is True and snap['paints'] == 0, snap)
        ok(tag + ' pickup drops only the claimed marker', snap['marker'] is False, snap)
        ok(tag + ' pickup shows the reward without saving on that frame', snap['modal'] is True and snap['savedNow'] is False, snap)
        pg.wait_for_function("""(id) => { try { return JSON.parse(localStorage.getItem(KEY)).spawnsUsed[id] != null; } catch (e) { return false; } }""", arg=chest, timeout=4000)
        ok(tag + ' opened chest saved as used', pg.evaluate("""(id) => JSON.parse(localStorage.getItem(KEY)).spawnsUsed[id]""", chest) == pg.evaluate("LifeCraftSpawns.window()"))
        pg.reload(); pg.wait_for_timeout(600)
        pg.evaluate(f"LifeCraftSpawns.SPAWN.noDataMs=0; geo.pos={{lat:{SPOTS['leeridge'][0]},lng:{SPOTS['leeridge'][1]}}}; LifeCraftSpawns.sync(true)")
        ok(tag + ' consumed chest stays gone after reload', pg.evaluate(f"!FIELD.caches.some(x=>x.id==='{chest}') && FIELD.caches.some(x=>x.spawn)"))
        # spawned horde: win -> gone for its window, battle hooks intact
        pg.evaluate("HORDE_CONFIG.idleMs=1e6; document.getElementById('modal').hidden=true; world.gated='x'")
        hid = pg.evaluate("FIELD.hordes.find(h=>h.spawn).id")
        pg.evaluate("window.__bc=null; addEventListener('lifecraft:battlecreature',e=>{__bc=e.detail.spawnId})")
        pg.evaluate(f"openBattle('{hid}')")
        ok(tag + ' spawned horde opens the battle', pg.evaluate("!!battle && battle.id") == hid)
        ok(tag + ' spawned hordes use the 8-band roster', pg.evaluate("FIELD.hordes.filter(h=>h.spawn).every(h=>HORDE_ROSTER[h.hordeId]&&h.band!=null&&h.base===HORDE_ROSTER[h.hordeId].name)"))
        cur = pg.evaluate("(()=>{const c=LCBattle.current;return c&&{spawnId:c.spawnId,hordeId:c.hordeId,creatureId:c.creatureId}})()")
        ok(tag + ' LCBattle.current set for the spawned horde', cur and cur['spawnId'] == hid and cur['creatureId'], cur)
        ok(tag + ' lifecraft:battlecreature fired', pg.evaluate("__bc") == hid)
        xp0 = pg.evaluate("state.xp+state.level*1e6")
        pg.evaluate("winBattle()")
        ok(tag + ' win pays, horde gone and stays used', pg.evaluate("state.xp+state.level*1e6") > xp0 and pg.evaluate(f"!FIELD.hordes.some(h=>h.id==='{hid}') && !!state.spawnsUsed['{hid}']"))
        pg.evaluate("LifeCraftSpawns.sync(true)")
        ok(tag + ' won horde not re-spawned on sync', pg.evaluate(f"!FIELD.hordes.some(h=>h.id==='{hid}')"))
        c.close()
    b.close()
ok('no page errors', not errs, errs[:3])
print(f"{sum(R)}/{len(R)} passed"); sys.exit(0 if all(R) else 1)
