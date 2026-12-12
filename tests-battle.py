# Battle/Horde e2e. Run: python tests-battle.py
# Uses BASE_URL if set (e.g. BASE_URL=http://localhost:8765); otherwise serves this folder itself on a free port.
import os, sys, threading, functools, http.server, socketserver
from lc_testpaths import SHOTS
from playwright.sync_api import sync_playwright
errs=[]; res=[]
BASE=os.environ.get('BASE_URL','').rstrip('/')
srv=None
if not BASE:
  class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
  socketserver.TCPServer.allow_reuse_address=True
  srv=socketserver.ThreadingTCPServer(('127.0.0.1',0), functools.partial(Q, directory=os.path.dirname(os.path.abspath(__file__))))
  srv.daemon_threads=True
  threading.Thread(target=srv.serve_forever, daemon=True).start()
  BASE=f'http://127.0.0.1:{srv.server_address[1]}'
print('BASE', BASE)
def ok(n,c,i=''): res.append(bool(c)); print(('PASS ' if c else 'FAIL ')+n, i)
# Route handlers can fire twice for one request when the page navigates or closes mid-request (more often on a loaded
# machine); the second fulfill() raises "Route is already handled" and killed the whole run. Ignore only that error.
import playwright.sync_api as _pw
def _safe_route(handler):
  def wrapped(route):
    try: return handler(route)
    except Exception as e:
      if 'already handled' not in str(e): raise
  return wrapped
for _cls in (_pw.Page, _pw.BrowserContext):
  _orig_route = _cls.route
  def _route(self, url, handler, *a, _o=_orig_route, **k): return _o(self, url, _safe_route(handler), *a, **k)
  _cls.route = _route
with sync_playwright() as p:
  b=p.chromium.launch()
  for vp in [{'width':1366,'height':900},{'width':390,'height':844}]:
    c=b.new_context(viewport=vp); 
    c.route('**/api/osm*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"f":[]}'))
    c.route('**/api/interpreter', lambda r: r.fulfill(status=200, content_type='application/json', body='{"elements":[]}'))
    FAKE_MANIFEST='{"hordes":{"horde_ash_walkers":{"file":"hordes/horde_ash_walkers.glb","animated":true},"horde_bone_file":{"file":"hordes/horde_bone_file.glb","animated":true}}}'
    if vp['width']==1366: c.route('**/art/manifest.json', lambda r: r.fulfill(status=200, content_type='application/json', body=FAKE_MANIFEST))
    else: c.route('**/art/manifest.json', lambda r: r.fulfill(status=404, body='nope'))
    c.route('**/assets/osm/*', lambda r: r.fulfill(status=404, body=''))  # no bundled OSM tiles: map data never flips mid-test (spawn stubs stay in force)
    pg=c.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.on('console',lambda m: m.type=='error' and 'Failed to load resource' not in m.text and errs.append(m.text))
    pg.add_init_script("window.__until=(c,f)=>{const t0=Date.now();(function k(){let ok=false;try{ok=c()}catch(e){}if(ok||Date.now()-t0>20000)f();else setTimeout(k,50)})()}")
    pg.goto(f'{BASE}/?dev=0'); pg.wait_for_timeout(500)
    pg.fill('form.create input[name=name]','Tess'); pg.click('.class-card[data-id=Sorcerer]',force=True); pg.click('form.create button[type=submit]',force=True); pg.wait_for_timeout(600)
    pg.evaluate("state.toured=true; document.getElementById('modal').hidden=true; LifeCraftSpawns.off(); LCBattle.initHordes()")  # engine spawner under test; world spawns (app.js) covered by tests-spawns.py
    tag=f"[{vp['width']}]"
    C=pg.evaluate("LCBattle.HORDE_CONFIG")
    # --- new-player HP ---
    ok(tag+' new player max HP 80, starts full', pg.evaluate("[LCBattle.playerMaxHp(), LCBattle.playerHp()]")==[80,80], pg.evaluate("[LCBattle.playerMaxHp(), state.hp]"))
    # --- spawn rules (walkable stub: only north of the player is walkable) ---
    REINIT="LifeCraftMap.isWalkable=(lat,lng)=>%s; initHordes.done=false; LCBattle.initHordes(); FIELD.hordes.map(h=>[h.lat,h.lng])"
    pg.evaluate("window.LifeCraftMap=window.LifeCraftMap||{}; LCBattle.HORDE_CONFIG.boss.enabled=false")  # boss tested separately
    pg.evaluate(REINIT % "lat>stand().lat")
    d=pg.evaluate("FIELD.hordes.map(h=>meters(stand(),h))")
    ok(tag+' spawn distance within 40-400 m', len(d)==C['count'] and min(d)>=C['spawnMin']-1 and max(d)<=C['spawnMax']+1, (min(d),max(d),len(d)))
    gaps=pg.evaluate("(()=>{const H=FIELD.hordes,g=[];for(let i=0;i<H.length;i++)for(let j=i+1;j<H.length;j++)g.push(meters(H[i],H[j]));return g})()")
    ok(tag+' min gap between hordes', min(gaps)>=C['minGap']*C['relaxGap']-1 and sum(1 for g in gaps if g<C['minGap'])<=2, (min(gaps), sum(1 for g in gaps if g<C['minGap'])))
    ok(tag+' walkable-only (stub)', pg.evaluate("FIELD.hordes.every(h=>h.lat>stand().lat)"))
    pg.evaluate("const o=FIELD.hordes[0]; window.__old=[o.lat,o.lng]; LCBattle.respawnHorde(o.id)")
    ok(tag+' respawn obeys walkable + moves', pg.evaluate("FIELD.hordes.every(h=>h.lat>stand().lat) && FIELD.hordes.length===LCBattle.HORDE_CONFIG.count && meters({lat:__old[0],lng:__old[1]}, FIELD.hordes[0])>=LCBattle.HORDE_CONFIG.respawnMove-1"))
    pg.evaluate("LifeCraftMap.isWalkable=()=>false; window.__n=FIELD.hordes.length; LCBattle.respawnHorde(FIELD.hordes[1].id)")
    ok(tag+' no walkable spot: graceful (dropped, no crash)', pg.evaluate("FIELD.hordes.length===__n-1"))
    pg.evaluate("LifeCraftMap.isWalkable=()=>true; LCBattle.topUpHordes(true)")  # un-stub: master's bundled OSM tiles flip dataReady later and revalidate would drop every horde under the all-blocked stub
    # --- roster: 8 hordes x 4 creatures, bands, encounter exposure, art ---
    R=pg.evaluate("LCBattle.HORDE_ROSTER")
    ids=['ash_walkers','bone_file','iron_shades','moss_court','fallen_choir','fly_court','drowned_tide','velvet_masque']
    ok(tag+' roster has the 8 hordes', sorted(R)==sorted(ids) and [R[i]['name'] for i in ids[4:]]==['Fallen Choir','Fly Court','Drowned Tide','Velvet Masque'], list(R))
    cs=pg.evaluate("Object.keys(LCBattle.HORDE_ROSTER).every(h=>{const c=LCBattle.HORDE_ROSTER[h].creatures;return ['grunt','caster','skirmisher','elite'].every(id=>{const s=LCBattle.creatureStats(h,id,1);return c[id]&&['hp','atk','def','speed'].every(k=>typeof s[k]==='number')&&c[id].attacks.length>=1&&c[id].attacks.length<=2})&&Object.keys(c).length===4})")
    ok(tag+' each horde: 4 creatures, stats + 1-2 attacks', cs)
    bands=pg.evaluate("LCBattle.HORDE_CONFIG.bands.map(b=>b.horde)")
    ok(tag+' 8 bands, one home horde each', len(bands)==8 and sorted(bands)==sorted(ids), bands)
    ok(tag+' band + level scaling', pg.evaluate("LCBattle.creatureStats('velvet_masque','grunt',8).hp>LCBattle.creatureStats('ash_walkers','grunt',1).hp && LCBattle.bandFor(1).horde==='ash_walkers' && LCBattle.bandFor(80).horde==='velvet_masque'"))
    w=pg.evaluate("(()=>{const n={};for(let i=0;i<4000;i++){const c=LCBattle.pickCreature();n[c]=(n[c]||0)+1}return n})()")
    ok(tag+' spawn weights: elite rarest', w.get('elite',0)>0 and w['elite']==min(w.values()) and w['elite']<4000*0.15, w)
    pg.evaluate("LCBattle.HORDE_CONFIG.artManifest='art/manifest.json'; LCBattle.ART.tried=false; window.__ev=null; addEventListener('lifecraft:battlecreature',e=>__ev=e.detail,{once:true}); LCBattle.HORDE_CONFIG.idleMs=1e6; world.gated='x'; const h=FIELD.hordes[0]; h.hordeId='bone_file'; h.kind='bone_file'; openBattle(h.id)")
    tu=pg.evaluate("""(()=>{const el=document.getElementById('lc-tut');return {shown:!!el&&!el.hidden,steps:LCBattle.TUTORIAL.length,paused:battle&&battle.paused,txt:el&&el.textContent}})()""")
    ok(tag+' first fight shows tutorial (<=4 steps), horde auto-attack paused', tu['shown'] and 3<=tu['steps']<=4 and tu['paused'] and 'Health' in tu['txt'], tu)
    pg.evaluate("LCBattle.HORDE_CONFIG.idleMs=150; armIdle()"); pg.wait_for_timeout(450)
    ok(tag+' no idle hit while tutorial open', pg.evaluate("battle.turn===0 && battle.you===battle.youMax"), pg.evaluate("[battle.turn,battle.you,battle.youMax]"))
    pg.evaluate("document.querySelector('[data-tut-next]').click()")
    ok(tag+' tutorial Next advances', pg.evaluate("document.getElementById('lc-tut').dataset.step==='1'"))
    pg.evaluate("LCBattle.HORDE_CONFIG.idleMs=1e6; document.querySelector('[data-tut-skip]').click()")
    ok(tag+' skip closes, resumes idle timer, saved (state + localStorage)', pg.evaluate("document.getElementById('lc-tut').hidden && !battle.paused && state.battleTutorial===1 && localStorage.getItem('lifecraft.battleTutorial')==='1' && LCBattle.tutorialSeen()"))
    pg.evaluate("document.querySelector('[data-tut]').click()")
    ok(tag+' replay from battle "?" button', pg.evaluate("!document.getElementById('lc-tut').hidden && battle.paused"))
    pg.evaluate("document.querySelector('[data-tut-skip]').click()")
    pg.wait_for_function("LCBattle.ART.tried")
    cur=pg.evaluate("LCBattle.current"); ev=pg.evaluate("__ev")
    ok(tag+' encounter exposes horde+creature (LCBattle.current + event)', cur and cur['hordeId']=='bone_file' and cur['creatureId'] in ['grunt','caster','skirmisher','elite'] and ev and ev['creatureId']==cur['creatureId'] and cur['art']['dir']==f"assets/sprites/hordes/bone_file/{cur['creatureId']}/", cur)
    ok(tag+' creature name shown in battle UI', cur['creatureName'] in pg.inner_text('#modal'))
    pg.evaluate("battle=null; document.getElementById('modal').hidden=true")
    if vp['width']==1366:
      pg.wait_for_function("!!LCBattle.ART.manifest", timeout=20000)
      ok(tag+' art manifest read (guarded) -> model path', pg.evaluate("LCBattle.artFor('ash_walkers','elite').model")=='art/hordes/horde_ash_walkers.glb')
    else:
      pg.wait_for_timeout(300)
      ok(tag+' no manifest -> 2D art fallback', pg.evaluate("LCBattle.ART.manifest===null && LCBattle.artFor('fly_court','grunt').model===null && /assets\/horde-.*\.png/.test(LCBattle.artFor('fly_court','grunt').fallback)"))
    ok(tag+' max HP still 80 (hpVer 2)', pg.evaluate("LCBattle.playerMaxHp()===80 && LCBattle.HORDE_CONFIG.hpVersion===2"))
    el=pg.evaluate("Object.keys(LCBattle.HORDE_ROSTER).every(h=>{const e=LCBattle.creatureStats(h,'elite',1),g=LCBattle.creatureStats(h,'grunt',1);return e.hp>g.hp&&e.atk>g.atk})")
    ok(tag+' elites stay tougher than grunts after tune-down', el)
    # --- horde traits ---
    tr=pg.evaluate("Object.keys(LCBattle.HORDE_ROSTER).map(h=>{const t=LCBattle.HORDE_CONFIG.traits[h];return [h,t&&t.id,!!(t&&t.icon&&t.tip&&t.tip.length>20)]})")
    ok(tag+' 8 distinct traits with icon + tooltip', len(set(x[1] for x in tr))==8 and all(x[2] for x in tr), tr)
    T=pg.evaluate('''(()=>{const C=LCBattle.HORDE_CONFIG,cc=C.critChance;C.critChance=0;const mk=(h)=>{const b=LCBattle.newBattle({id:'t',level:5,hordeId:h},5,0,'grunt');b.you=b.youMax-1;b.playerAttacked=true;return b};
      const hi=()=>0.99,lo=()=>0.01,out={};
      let b=mk('ash_walkers');LCBattle.battleStep(b,'strike',hi);out.burn=LCBattle.battleStep(b,'strike',hi).burn>0;
      out.thorns=LCBattle.battleStep(mk('bone_file'),'strike',hi).thorns>0;
      const g1=LCBattle.battleStep(mk('iron_shades'),'guard',hi).taken, b0=mk('iron_shades');b0.trait=null;const g0=LCBattle.battleStep(b0,'guard',hi).taken;out.guardbreak=g1>g0;
      b=mk('moss_court');out.regrow=LCBattle.battleStep(b,'strike',hi).regrow>0;
      b=mk('fallen_choir');b.foe=Math.floor(b.foeMax*0.3);out.crescendo=LCBattle.battleStep(b,'guard',hi).events.includes('crescendo');
      out.swarm=LCBattle.battleStep(mk('fly_court'),'guard',lo).events.includes('swarm');
      b=mk('drowned_tide');b.you=10;const h1=LCBattle.battleStep(b,'heal',hi).healed;b=mk('drowned_tide');b.trait=null;b.you=10;const h0=LCBattle.battleStep(b,'heal',hi).healed;
      b=mk('drowned_tide');b.fury=3;LCBattle.battleStep(b,'guard',hi);out.undertow=h1<h0&&b.fury===2;
      b=mk('velvet_masque');const f=b.foe;const r=LCBattle.battleStep(b,'strike',lo);out.veil=r.dealt===0&&r.events.includes('dodge')&&b.foe===f;
      C.critChance=cc;return out})()''')
    ok(tag+' each trait mechanic works (deterministic rng)', all(T.values()), T)
    pg.evaluate("LCBattle.HORDE_CONFIG.idleMs=1e6; world.gated='x'; const h=FIELD.hordes[0]; h.hordeId='iron_shades'; h.kind='iron_shades'; openBattle(h.id)")
    chip=pg.evaluate("(()=>{const e=document.querySelector('#modal .lc-trait');return e&&[e.dataset.trait,e.title,e.textContent]})()")
    ok(tag+' trait chip shown in battle UI (icon + tooltip)', chip and chip[0]=='guardbreak' and 'Guard' in chip[1], chip)
    pg.evaluate("battle=null; document.getElementById('modal').hidden=true")
    # --- haptics ---
    pg.evaluate("window.__vib=[]; Object.defineProperty(navigator,'vibrate',{configurable:true,value:(p)=>{__vib.push(JSON.stringify(p));return true}}); LCBattle.HAPTICS.set(true)")
    pg.evaluate("LCBattle.HORDE_CONFIG.idleMs=1e6; world.gated='x'; openBattle(FIELD.hordes[2].id); const cc=LCBattle.HORDE_CONFIG.critChance; LCBattle.HORDE_CONFIG.critChance=1; battle.busy=false; document.querySelector('[data-act=strike]').click(); LCBattle.HORDE_CONFIG.critChance=cc")
    pg.evaluate("battle.busy=false; battle.foe=1; battle.youMax=battle.youMax; LCBattle.HORDE_CONFIG.critChance=0; document.querySelector('[data-act=strike]').click()")
    pg.wait_for_function("LCBattle.HAPTICS.log.includes('victory')", timeout=20000)
    v=pg.evaluate("__vib")
    ok(tag+' haptics: short buzz on crit, pattern on victory', v[:1]==['[35]'] and '[40,40,90]' in v, v)
    pg.evaluate("LCBattle.HORDE_CONFIG.critChance=0.12; document.getElementById('modal').hidden=true; LCBattle.HORDE_CONFIG.idleMs=1e6; openBattle(FIELD.hordes[3].id); battle.you=1; battle.busy=false; document.querySelector('[data-act=strike]').click()")
    pg.wait_for_function("LCBattle.HAPTICS.log.includes('defeat')", timeout=20000)
    ok(tag+' haptics: pattern on defeat', '[90,60,90,60,180]' in pg.evaluate("__vib"))
    pg.evaluate("LCBattle.HORDE_CONFIG.idleMs=1e6; document.getElementById('modal').hidden=true; __vib.length=0; LCBattle.openSatchel()")
    pg.evaluate("document.querySelector('[data-vibrate]').click()")
    off=pg.evaluate("[localStorage.getItem('lifecraft.vibrate'), LCBattle.HAPTICS.buzz('crit'), __vib.length]")
    ok(tag+' vibration toggle in Satchel turns haptics off', off==['0', False, 0], off)
    pg.evaluate("document.querySelector('[data-satchel-close]').click(); LCBattle.HAPTICS.set(true); Object.defineProperty(navigator,'vibrate',{configurable:true,value:undefined})")
    ok(tag+' unsupported vibrate: silently skipped', pg.evaluate("LCBattle.HAPTICS.buzz('defeat')===false"))
    rp=pg.evaluate("""(()=>{const C=LCBattle.HORDE_CONFIG,cc=C.critChance;C.critChance=0;const r=()=>0.5;const mk=(g)=>{const b=LCBattle.newBattle({id:'t',level:100,hordeId:'velvet_masque'},100,0,'grunt');b.gear=g;b.foe=b.foeMax=1e6;b.trait=null;return b};
      const run=(g)=>{const b=mk(g);const t=[];for(let i=0;i<3;i++){b.you=b.youMax=1e6;t.push(LCBattle.battleStep(b,'strike',r).taken)}return t};
      const cap={atk:LCBattle.atkCurve(100)*1.05,def:0},typ={atk:LCBattle.typicalGear(100).atk,def:0};const a=run(cap),b=run(typ),n=run(null);C.critChance=cc;return {a,b,n}})()""")
    ok(tag+' reckless pressure: back-to-back strikes hurt only over-geared players', rp['a'][2]>rp['a'][0]*1.05 and abs(rp['b'][2]-rp['b'][0])<=1 and abs(rp['n'][2]-rp['n'][0])<=1, rp)
    # --- demon lords ---
    ld=pg.evaluate("""(()=>{const C=LCBattle.HORDE_CONFIG,L=C.lords,all=[].concat(...Object.values(L).map(l=>l.hordes));
      const ok=Object.keys(L).join()==='lucifer,beelzebub,belial,leviathan'&&all.length===8&&new Set(all).size===8&&Object.values(L).every(l=>l.lore&&l.sigil&&l.color&&l.aura&&l.boss.trait&&l.boss.attacks.length>=2);
      const map={velvet_masque:'lucifer',fallen_choir:'lucifer',fly_court:'beelzebub',bone_file:'beelzebub',iron_shades:'belial',ash_walkers:'belial',drowned_tide:'leviathan',moss_court:'leviathan'};
      const own=Object.entries(map).every(([h,l])=>LCBattle.lordOf(h)===l);
      const rot=['2026-01-05','2026-01-12','2026-01-19','2026-01-26','2026-02-02'].map(d=>LCBattle.weeklyBoss(new Date(d+'T12:00:00')).lordId);
      const art=LCBattle.lordArt('belial');return {ok,own,rot,art:art.dir,ov:!!(art.overlay&&art.overlay.dir)}})()""")
    ok(tag+' four lords rule two hordes each (lore, sigil, aura, boss)', ld['ok'] and ld['own'], ld)
    ok(tag+' lords rotate weekly (ISO week mod 4)', ld['rot']==['belial','leviathan','lucifer','beelzebub','belial'], ld['rot'])
    ok(tag+' lord art path assets/lords/<lord>/ (ArtBot manifest, guarded) with overlay fallback', ld['art']=='assets/lords/belial/' and ld['ov'], ld)
    la=pg.evaluate("(()=>{const o=LCBattle._lordArt.m;LCBattle._lordArt.m={lucifer:{dir:'lords/lucifer/',frames:'frames.json',sigil:'sigil.png',banner:'banner.webp',height_m:3.4}};const a=LCBattle.lordArt('lucifer'),z=LCBattle.lordArt('belial');LCBattle._lordArt.m=o;return {d:a.dir,s:a.sigil,b:a.banner,f:a.sprite&&a.sprite.frames,h:a.sprite&&a.sprite.height_m,zs:z.sigil}})()")
    ok(tag+' lord manifest: sigil/banner/frames resolved under assets/lords/<id>/', la=={'d':'assets/lords/lucifer/','s':'assets/lords/lucifer/sigil.png','b':'assets/lords/lucifer/banner.webp','f':'assets/lords/lucifer/frames.json','h':3.4,'zs':'assets/lords/belial/sigil.png'}, la)
    pg.evaluate("document.getElementById('modal').hidden=true; battle=null; LCBattle.HORDE_CONFIG.idleMs=1e9; const h=FIELD.hordes.find(x=>!x.boss); h.hordeId='fly_court'; h.kind='fly_court'; openBattle(h.id)"); pg.wait_for_timeout(200)
    lb=pg.evaluate("({lord:LCBattle.current&&LCBattle.current.lordId,banner:(document.querySelector('#modal .lc-lord')||{}).textContent,aura:battle.aura&&battle.aura.id})")
    ok(tag+" battle shows 'Legion of Beelzebub' banner; current.lordId", lb['lord']=='beelzebub' and 'LEGION OF BEELZEBUB' in (lb['banner'] or '') and lb['aura']=='gluttony', lb)
    pg.evaluate("document.querySelector('[data-act=leave-battle]').click()"); pg.wait_for_timeout(150)
    au=pg.evaluate("""(()=>{const C=LCBattle.HORDE_CONFIG,cc=C.critChance;C.critChance=0;const r=()=>0.5;
      const mk=(h)=>{const b=LCBattle.newBattle({id:'t',level:90,hordeId:h},90,0,'grunt');b.trait=null;b.you=b.youMax=1e6;b.playerAttacked=true;return b};
      const w=mk('iron_shades'),w0=mk('iron_shades');w0.aura=null;const tw=LCBattle.battleStep(w,'idle',r).taken,tw0=LCBattle.battleStep(w0,'idle',r).taken;
      const g=mk('fly_court');g.foe=g.foeMax-50;const f0=g.foe;LCBattle.battleStep(g,'guard',r);C.critChance=cc;return {war:[tw,tw0],feast:g.foe>f0}})()""")
    ok(tag+' lord auras apply (Belial war hits harder, Beelzebub gluttony heals)', au['war'][0]>au['war'][1] and au['feast'], au)
    mg2=pg.evaluate("""(()=>{const keep=state.bossWins;state.bossWins={'2026-W40':1760000000000,'2026-W41':true,'bad':null};const w=LCBattle.bossWinsState();
      const r={a:w['2026-W40'],b:w['2026-W41'],bad:'bad' in w,beat:LCBattle.bossBeaten('2026-W40')&&LCBattle.bossBeaten('2026-W41')};state.bossWins=keep;return r})()""")
    ok(tag+' bossWins migration keeps legacy weeks beaten', mg2['a']['t']==1760000000000 and mg2['b']['t']==0 and not mg2['bad'] and mg2['beat'], mg2)
    # --- weekly boss ---
    pg.evaluate("LCBattle.HORDE_CONFIG.boss.enabled=true; if(window.LifeCraftMap) LifeCraftMap.isWalkable=()=>true; FIELD.hordes.splice(0,2)")
    wb=pg.evaluate("""(()=>{const a=LCBattle.weeklyBoss(new Date(2026,9,18)),b=LCBattle.weeklyBoss(new Date(2026,9,14)),c=LCBattle.weeklyBoss(new Date(2026,9,25));
      const wk=new Set();for(let i=0;i<20;i++)wk.add(LCBattle.weeklyBoss(new Date(2026,0,1+7*i)).hordeId);
      return {a,b,c,var:wk.size,iso:LCBattle.isoWeek(new Date(2026,0,1))}})()""")
    ok(tag+' weekly boss deterministic per ISO week, varies across weeks', wb['a']==wb['b'] and wb['a']['week']=='2026-W42' and wb['a']['lordId']=='belial' and wb['c']['lordId']=='leviathan' and wb['var']==4 and wb['iso']=='2026-W01', wb)
    bs=pg.evaluate("""(()=>{const st=JSON.stringify(state);LCBattle.initHordes();const h=LCBattle.ensureBoss();const n=FIELD.hordes.filter(x=>x.boss).length;LCBattle.ensureBoss();const n2=FIELD.hordes.filter(x=>x.boss).length;
      const reg=LCBattle.newBattle({id:'r',level:20,hordeId:h?h.hordeId:'ash_walkers'},20,0,'elite'),bb=LCBattle.newBattle({id:'b',level:20,hordeId:h?h.hordeId:'ash_walkers',boss:true},20,0);
      return {h:!!h,id:h&&h.id,n,n2,name:h&&h.name,bigger:bb.foeMax>reg.foeMax,boss:bb.boss}})()""")
    ok(tag+' boss spawns once, marked on the map, more HP', bs['h'] and bs['n']==1 and bs['n2']==1 and bs['id'].startswith('boss-') and 'Weekly Boss' in bs['name'] and any(n in bs['name'] for n in ('Lucifer','Beelzebub','Belial','Leviathan')) and bs['bigger'] and bs['boss'], bs)
    bw=pg.evaluate("""(()=>{const h=FIELD.hordes.find(x=>x.boss);const xp0=state.xp,c0=state.coins,lv=state.level;LCBattle.HORDE_CONFIG.idleMs=1e9;
      document.getElementById('modal').hidden=true;openBattle(h.id);const cur=LCBattle.current;const boss=document.querySelector('#modal .lc-boss .lc-boss-aura')!==null;
      battle.foe=1;battle.cd=0;document.querySelector('[data-act=special]').click();return new Promise(r=>__until(()=>!!document.querySelector('#modal .cutscene.ritual'),()=>{const el=document.querySelector('#modal .cutscene.ritual');
      r({cur,boss,rar:el&&el.dataset.rarity,eyebrow:el&&el.querySelector('.eyebrow').textContent,beaten:LCBattle.bossBeaten(),left:FIELD.hordes.some(x=>x.boss),again:!!LCBattle.ensureBoss(),gold:state.coins-c0})}))})()""")
    ok(tag+' boss fight: boss stage, Epic+ reveal, recorded once/week, gone after win', bw['cur']['creatureId']=='boss' and bw['cur']['lordId'] in ('lucifer','beelzebub','belial','leviathan') and bw['boss'] and bw['rar'] in ('epic','legendary','mythic') and 'BOSS' in bw['eyebrow'] and bw['beaten'] and not bw['left'] and not bw['again'] and bw['gold']>0, bw)
    pg.evaluate("document.getElementById('modal').hidden=true")
    ua=pg.evaluate("""(()=>{const keep=LCBattle.ART.manifest;LCBattle.ART.manifest={battle_ui:{frames:{epic:'art/battle/frame_epic.webp'},badges:{epic:'art/battle/badge_epic.webp'},stat_icons:{crit:'art/battle/icon_crit.webp'},
      loot_reveal:{epic:{dir:'art/battle/loot_epic',atlas:'art/battle/loot_epic/atlas.webp',frames:'art/battle/loot_epic/frames.json'}},loot_epic_128:{dir:'art/battle/loot_epic',atlas:'art/battle/loot_epic/atlas_128.webp',frames:'art/battle/loot_epic/frames_128.json'},
      boss_overlay:{dir:'art/hordes/_boss_overlay',atlas:'art/hordes/_boss_overlay/atlas.webp',frames:'art/hordes/_boss_overlay/frames.json'}}};
      const r={f:LCBattle.uiArt('frame_epic'),b:LCBattle.uiArt('badge_epic'),i:LCBattle.uiArt('icon_crit'),l:LCBattle.uiArt('loot_epic'),o:LCBattle.uiArt('boss_overlay')};LCBattle.ART.manifest=null;
      r.fb=LCBattle.uiArt('frame_epic');r.fl=LCBattle.uiArt('loot_mythic');LCBattle.ART.manifest=keep;r.small=innerWidth<600;return r})()""")
    ok(tag+' battle_ui manifest lookup (128px loot on phones) + default-path fallback', ua['f']=='art/battle/frame_epic.webp' and ua['i'].endswith('icon_crit.webp') and ua['o']['atlas'].endswith('_boss_overlay/atlas.webp')
       and ua['l']['atlas'].endswith('atlas_128.webp' if ua['small'] else 'loot_epic/atlas.webp') and ua['fb']=='assets/battle/frame_epic.webp' and ua['fl']['frames'].endswith('frames_128.json' if ua['small'] else '/frames.json'), ua)
    # --- randomized gear drops + rarity visuals ---
    rg=pg.evaluate("""(()=>{let s=1;const r=()=>{s=(s*16807)%2147483647;return s/2147483647};const L=40,out=[];for(let i=0;i<400;i++)out.push(LCBattle.rollGear(L,r));
      const C=LCBattle.HORDE_CONFIG.loot,cnt=Object.fromEntries(C.rarities.map(x=>[x.id,x.rolls]));
      const lvOk=out.every(g=>g.ilvl>=Math.max(1,L+C.ilvlBelow)&&g.ilvl<=L+C.ilvlAbove), cOk=out.every(g=>g.rolls.length===cnt[g.rarity]&&g.lines.length===g.rolls.length);
      const fmt=out.every(g=>g.lines.every(l=>/^\+\d+(% (Attack|Crit|Dodge)| (Ward|Max HP))$/.test(l)));
      const low=Array.from({length:200},()=>LCBattle.rollGear(1,r).ilvl).every(v=>v>=1);
      const ilvls=new Set(out.map(g=>g.ilvl)).size, rars=new Set(out.map(g=>g.rarity)).size;
      const boss=LCBattle.rollGear(20,r,{minRarity:'Epic'});
      return {above:out.some(g=>g.ilvl>L)&&C.ilvlAbove===10&&C.ilvlBelow===-10,lvOk,cOk,fmt,low,ilvls,rars,boss:LCBattle.RARITY_ORDER.indexOf(boss.rarity)>=3,sample:out[0].lines}})()""")
    ok(tag+' gear drop ilvl within player level -10..+10, clamped >=1, some above level', rg['lvOk'] and rg['low'] and rg['ilvls']>12 and rg['above'], rg)
    ok(tag+' gear drop roll count by rarity, readable lines', rg['cOk'] and rg['fmt'] and rg['rars']>=4, rg['sample'])
    ok(tag+' minRarity option (boss) honoured', rg['boss'])
    rb=pg.evaluate("""(()=>{const st=JSON.parse(JSON.stringify(state));const E=LifeCraftEngine;const g=E.GEAR.find(x=>x.kind!=='rune'&&x.slot!=='rune');
      const d={type:'GEAR',kind:'armor',baseItemID:g.id,slot:g.slot};const save=state;state={...st,gearRolls:{}};LCBattle.randomizeDrop(d,10);
      state.gearRolls[g.id]={rolls:[{k:'atk',v:5},{k:'crit',v:99},{k:'hp',v:12},{k:'dodge',v:3}]};const u={...state,level:10,equipped:{[g.slot]:g.id},runes:[],trinkets:[]};
      const b=LCBattle.gearBonus(u), b0=LCBattle.gearBonus({...u,gearRolls:{}}); state=save; return {d:!!(d.randomized&&d.lines&&d.buff),b,b0}})()""")
    ok(tag+' randomized drop decorated; battle gear reads rolls (crit capped)', rb['d'] and rb['b']['atk']>rb['b0']['atk'] and rb['b']['crit']==0.15 and rb['b']['hp']==12 and rb['b']['dodge']==0.03, rb)
    rv=pg.evaluate("""(()=>{const out={};for(const r of LCBattle.RARITY_ORDER){revealRitual('Test','assets/cache-open.jpg','n','THE HORDE BREAKS',0,r);LCBattle.decorateReveal({rarity:r,ilvl:7,lines:['+12% Attack','+5 Ward']});
      const el=document.querySelector('#modal .cutscene.ritual');out[r]=[el.classList.contains('lc-rarity-'+r.toLowerCase()),el.querySelectorAll('.lc-r-lines li').length,getComputedStyle(el.querySelector('.lc-r-name')).color]}
      document.getElementById('modal').hidden=true;return out})()""")
    ok(tag+' rarity reveal classes + lines for all 6 tiers, distinct colours', all(v[0] and v[1]==2 for v in rv.values()) and len(set(v[2] for v in rv.values()))==6, rv)
    # --- gear (read-only) ---
    g=pg.evaluate('''(()=>{const E=LifeCraftEngine,cls=state.className,set=E.CLASSES[cls];const snap=JSON.stringify(state);
      const u0={...state,equipped:{},runes:[],trinkets:[]};const g0=LCBattle.gearBonus(u0);
      const pieces=E.GEAR.filter(x=>x.class===cls&&x.level===100);const eq={};pieces.forEach(p=>eq[p.slot]=p.id);
      const big=LCBattle.gearBonus({...state,level:1,equipped:eq,runes:[],trinkets:[]});
      const typ=LCBattle.gearBonus({...state,level:10,equipped:Object.fromEntries(E.GEAR.filter(x=>x.class===cls&&x.level===10).map(p=>[p.slot,p.id])),runes:[],trinkets:[]});
      return {g0,big,typ,unchanged:snap===JSON.stringify(state),caps:LCBattle.HORDE_CONFIG.gear}})()''')
    ok(tag+' gear: none = no bonus; save not modified', g['g0']['atk']==0 and g['g0']['def']==0 and g['unchanged'], g['g0'])
    ok(tag+' gear: bonuses capped by level curve', g['big']['atk']<=0.15*g['caps']['capOver']+1e-9 and g['big']['def']<=0.08*g['caps']['capOver']+1e-9 and g['big']['atk']>0, g['big'])
    cv=pg.evaluate("[1,10,50,100].map(L=>[LCBattle.atkCurve(L),LCBattle.defCurve(L)])")
    ok(tag+' gear curve: ~+15% at L1-10, >+100% at L100, ward modest', abs(cv[0][0]-0.15)<0.01 and abs(cv[1][0]-0.15)<0.01 and 1.1<=cv[3][0]<=1.2 and cv[0][0]<cv[2][0]<cv[3][0] and cv[3][1]<=0.35, cv)
    hs=pg.evaluate("[LCBattle.battleStats(100,0,100).foeMax, Math.round(LCBattle.HORDE_CONFIG.foeHpBase+100*LCBattle.HORDE_CONFIG.foeHpPerLvl)]")
    ok(tag+' hordes compensate for typical gear at high level', hs[0]>hs[1], hs)
    ok(tag+' gear: on-level set gives modest bonus', 0.08<=g['typ']['atk']<=0.16, g['typ'])
    d=pg.evaluate("(()=>{const C=LCBattle.HORDE_CONFIG,cc=C.critChance;C.critChance=0;const mk=()=>{const b=LCBattle.newBattle({id:'t',level:5,hordeId:'fallen_choir'},5,0,'grunt');return b};const a=mk(),b=mk();b.gear={atk:0.15,def:0.1};const r=()=>0.99;const ra=LCBattle.battleStep(a,'strike',r),rb=LCBattle.battleStep(b,'strike',r);C.critChance=cc;return [ra.dealt,rb.dealt,ra.taken,rb.taken]})()")
    ok(tag+' gear applied in combat (more dealt, less taken)', d[1]>d[0] and d[3]<d[2], d)
    # --- map-2 hooks (stubbed) ---
    pg.evaluate("window.__LCM=Object.assign({},window.LifeCraftMap)")
    INIT="initHordes.done=false; LCBattle.initHordes(); FIELD.hordes.length"
    RULES="(()=>{const C=LCBattle.HORDE_CONFIG,H=FIELD.hordes;let g=1e9;for(let i=0;i<H.length;i++)for(let j=i+1;j<H.length;j++)g=Math.min(g,meters(H[i],H[j]));return H.every(h=>{const d=meters(stand(),h);return d>=C.spawnMin-1&&d<=C.spawnMax+1})&&g>=C.minGap*C.relaxGap-1})()"
    pg.evaluate("LifeCraftMap.isWalkable=()=>true; LifeCraftMap.edgePoints=(lat,lng,r)=>Array.from({length:80},(_, i)=>{const a=i*2.399,d=150+(i*37)%200;return shift(lat,lng,Math.sin(a)*d,Math.cos(a)*d)});"+INIT)
    ne=pg.evaluate("FIELD.hordes.filter(h=>h.edge).length")
    ok(tag+' prefers edgePoints, rules still hold', ne>=C['count']//3 and pg.evaluate(RULES) and pg.evaluate("FIELD.hordes.length")==C['count'], ne)
    pg.evaluate("LifeCraftMap.edgePoints=(lat,lng)=>[shift(lat,lng,5,5),shift(lat,lng,900,0),[lat,lng]];"+INIT)
    ok(tag+' out-of-range edge points rejected', pg.evaluate("FIELD.hordes.every(h=>!h.edge)") and pg.evaluate(RULES))
    pg.evaluate("delete LifeCraftMap.edgePoints; window.__ok=new Set(); LifeCraftMap.isWalkable=(lat,lng)=>__ok.has(lat.toFixed(7)+','+lng.toFixed(7)); LifeCraftMap.randomWalkablePoint=(c,mn,mx)=>{const a=Math.random()*6.283,d=mn+Math.random()*(mx-mn);const p=shift(c.lat,c.lng,Math.sin(a)*d,Math.cos(a)*d);__ok.add(p.lat.toFixed(7)+','+p.lng.toFixed(7));return p};"+INIT)
    ok(tag+' randomWalkablePoint fallback fills hordes', pg.evaluate("FIELD.hordes.length")>=C['count']-1 and pg.evaluate("FIELD.hordes.every(h=>h.fallback)") and pg.evaluate(RULES), pg.evaluate("FIELD.hordes.length"))
    pg.evaluate("delete LifeCraftMap.randomWalkablePoint; LifeCraftMap.isWalkable=()=>true;"+INIT)
    pg.evaluate("LifeCraftMap.isWalkable=(lat)=>lat<stand().lat; window.__near=FIELD.hordes.filter(h=>meters(stand(),h)<LCBattle.HORDE_CONFIG.revalidateSafeRange).map(h=>h.id); LifeCraftMap.dataReady=true; window.dispatchEvent(new Event('lifecraft:mapdata'))")
    rv=pg.evaluate("[LCBattle.revalidateHordes.last, FIELD.hordes.every(h=>LifeCraftMap.isWalkable(h.lat,h.lng)||__near.includes(h.id))]")
    ok(tag+' mapdata event relocates unwalkable hordes (not near player)', rv[0]>0 and rv[1], rv)
    pg.evaluate("world.gated='x'; LCBattle.HORDE_CONFIG.idleMs=1e6; LifeCraftMap.isWalkable=()=>true;"+INIT+"; const h=FIELD.hordes.find(h=>meters(stand(),h)>150); openBattle(h.id); window.__bid=h.id; LifeCraftMap.isWalkable=()=>false; LCBattle.revalidateHordes()")
    ok(tag+' revalidate skips horde in battle', pg.evaluate("FIELD.hordes.some(h=>h.id===__bid)"))
    pg.evaluate("battle=null; document.getElementById('modal').hidden=true; delete LifeCraftMap.dataReady")
    pg.evaluate("window.LifeCraftMap=undefined;"+INIT)
    ok(tag+' no-hooks path: spawns + rules, revalidate no-op', pg.evaluate("FIELD.hordes.length")==C['count'] and pg.evaluate(RULES) and pg.evaluate("LCBattle.revalidateHordes()")==0)
    pg.evaluate("window.LifeCraftMap=__LCM")
    pg.evaluate(REINIT % "true")
    if vp['width']==1366:
      def layout(seed=None):
        if seed is None: pg.evaluate("localStorage.removeItem(LCBattle.HORDE_CONFIG.seedKey)")
        else: pg.evaluate(f"localStorage.setItem(LCBattle.HORDE_CONFIG.seedKey,'{seed}')")
        pg.reload(); pg.wait_for_timeout(700)
        return pg.evaluate("window.LifeCraftMap=window.LifeCraftMap||{};" + (REINIT % "true"))
      a1=layout(); a2=layout()
      ok(tag+' no repeats across reloads', a1!=a2 and a1[0]!=a2[0])
      s1=layout(424242); s2=layout(424242)
      ok(tag+' saved seed reproduces layout', s1==s2 and s1!=a1)
      pg.evaluate("localStorage.removeItem(LCBattle.HORDE_CONFIG.seedKey)")
      pg.evaluate("document.getElementById('modal').hidden=true")
    # --- save migration ---
    m=pg.evaluate("""(()=>{state.level=4; delete state.hpVer; const o=LCBattle.HORDE_CONFIG.oldHp, sk=(state.skills||[]).length;
      const oldMax=Math.round(o.base+4*o.perLvl+sk*o.perSkill); state.hp=Math.round(oldMax*0.5);
      const r1=LCBattle.migrateHp(); const hp1=state.hp, max1=LCBattle.playerMaxHp(); const r2=LCBattle.migrateHp();
      return {oldMax,newMax:max1,hp1,hp2:state.hp,r1,r2,ver:state.hpVer}})()""")
    ok(tag+' migration never lowers max, keeps HP %', m['newMax']>=m['oldMax'] and abs(m['hp1']/m['newMax']-0.5)<0.03, m)
    ok(tag+' migration idempotent (version flag)', m['r1'] and not m['r2'] and m['hp1']==m['hp2'] and m['ver']==C['hpVersion'], m)
    pg.evaluate("state.level=0; state.hp=LCBattle.playerMaxHp()")
    # --- free-roam regen +1 / 3 s, none in battle ---
    pg.evaluate("document.getElementById('modal').hidden=true; battle=null; LCBattle.rest.debug=false; LCBattle.rest.since=Date.now(); LCBattle.rest.jolt=Date.now()")
    # deterministic: drive the regen clock by 6.0 s in one synchronous step (no sleeps)
    g=pg.evaluate("(()=>{state.hp=10; LCBattle.rest.regenAcc=0; LCBattle.rest.tick=Date.now()-6000; LCBattle.restTick(); return state.hp-10})()")
    ok(tag+' regen +1 HP per 3 s outside battle', g==2, (g, pg.evaluate("[LCBattle.isResting(), Date.now()-LCBattle.rest.since, Date.now()-LCBattle.rest.jolt, LCBattle.rest.debug, LCBattle.playerMaxHp()]")))
    pg.evaluate("LCBattle.HORDE_CONFIG.idleMs=60000; world.gated='x'; openBattle(FIELD.hordes[0].id); battle.you=10; state.hp=10")
    pg.evaluate("LCBattle.rest.tick=Date.now()-9000; LCBattle.restTick()")
    ok(tag+' no regen inside battle', pg.evaluate("state.hp===10 && battle.you===10"), pg.evaluate("[state.hp,battle&&battle.you]"))
    pg.evaluate("battle=null; document.getElementById('modal').hidden=true; state.hp=LCBattle.playerMaxHp()")
    n=pg.evaluate("FIELD.hordes.length"); ok(tag+' spawn count == config', n==pg.evaluate("LCBattle.HORDE_CONFIG.count"), n)
    lv=pg.evaluate("FIELD.hordes.map(h=>h.level-state.level)"); ok(tag+' levels spread below/at/above', min(lv)<0 or max(lv)>0, lv)
    # turn flow
    pg.evaluate("world.gated='x'; LCBattle.HORDE_CONFIG.idleMs=60000; openBattle(FIELD.hordes[0].id)")
    ok(tag+' battle open with two HP bars', pg.locator('.duelist i').count()==2)
    ok(tag+' 3D horde figures with ground shadows', pg.locator('.lc-horde .lc-fig .lc-shadow').count()>=1 and (pg.locator('.lc-horde .lc-fig img:visible').count()>=1 or pg.locator('.lc-horde .lc-fig .lc-enemy-sprite.on').count()>=1), pg.locator('.lc-fig img:visible').count())  # cut-out or ArtBot sprite
    hp0=pg.evaluate("battle.foe"); pg.evaluate("document.querySelector('[data-act=strike]').click()"); pg.wait_for_timeout(900)
    ok(tag+' strike lowers foe HP, foe answers', pg.evaluate("battle.foe")<hp0 and pg.evaluate("battle.you<battle.youMax"), pg.evaluate("[battle.foe,battle.you,battle.turn]"))
    # potion buy + use
    pg.evaluate("state.coins=100; state.potions={heal:0,fury:0}"); pg.evaluate("document.querySelector('.lc-shop [data-buy=heal]').click()"); pg.wait_for_timeout(100)
    ok(tag+' buy potion costs gold', pg.evaluate("state.potions.heal===1 && state.coins===100-LCBattle.HORDE_CONFIG.potionPrice.heal"))
    # Deterministic: the heal turn's counter-hit is random and at 5 HP could KILL the player; loseBattle() then fires after
    # animMs and nulls `battle`, cancelling the queued winBattle() of the forced win below (the old [390] flake). Blunt the
    # counter (dmgScale 1e-9 -> exactly 1 damage; NOT 0, the engine reads `dmgScale || 1`) and wait for the heal turn to fully resolve before forcing the win.
    pg.evaluate("battle.you=5; state.hp=5; battle._ds=battle.dmgScale; battle.dmgScale=1e-9"); pg.evaluate("battle.busy=false; document.querySelector('[data-act=potion][data-id=heal]').click()")
    lt=pg.evaluate("LCBattle.lastTurn")  # read synchronously from the engine hook: HP after the heal, before the counter-hit
    ok(tag+' heal potion used as turn', pg.evaluate("state.potions.heal===0") and lt['action']=='heal' and lt['healed']>0 and lt['youBefore']==5 and lt['youAfterAct']==5+lt['healed'] and lt['turn']==2, lt); pg.wait_for_timeout(600)
    pg.wait_for_function("battle && !battle.busy && battle.phase==='answer'", timeout=8000)
    pg.evaluate("battle.dmgScale=battle._ds; battle.you=battle.youMax")
    # win: loot + xp + gold + relocation
    before=pg.evaluate("({xp:state.xp,lvl:state.level,coins:state.coins,inv:(state.inventory||[]).length+(state.trinkets||[]).length+(state.questItems||[]).length+(state.quests||[]).length+(state.owned||[]).length,id:battle.id,pos:[FIELD.hordes[0].lat,FIELD.hordes[0].lng]})")
    pg.evaluate("battle.foe=1; battle.trait=null; battle.busy=false"); pg.evaluate("document.querySelector('[data-act=strike]').click()")
    try: pg.wait_for_function(f"state.coins>{before['coins']} && !FIELD.hordes.some(h=>h.id==='{before['id']}')", timeout=8000)  # win resolves after the turn animation (slow under load)
    except Exception: pass
    after=pg.evaluate("({xp:state.xp,lvl:state.level,coins:state.coins,inv:(state.inventory||[]).length+(state.trinkets||[]).length+(state.questItems||[]).length+(state.quests||[]).length+(state.owned||[]).length,ids:FIELD.hordes.map(h=>h.id),h:FIELD.hordes[0]})")
    ok(tag+' win gives loot+xp+gold', after['coins']>before['coins'] and after['inv']>before['inv'] and (after['xp']>before['xp'] or after['lvl']>before['lvl']), (before,after['coins'],after['inv']))
    moved=pg.evaluate(f"meters({{lat:{before['pos'][0]},lng:{before['pos'][1]}}}, FIELD.hordes[0])")
    ok(tag+' defeated horde respawns elsewhere', before['id'] not in after['ids'] and moved>60 and len(after['ids'])==n, moved)
    # defeat by idling after the first attack (the horde does not swing before that): nothing lost
    pg.evaluate("document.getElementById('modal').hidden=true; LCBattle.HORDE_CONFIG.idleMs=300; window.__lostId=FIELD.hordes[1].id; openBattle(FIELD.hordes[1].id); battle.you=battle.youMax; battle._ds=battle.dmgScale; battle.dmgScale=1e-9; battle.busy=false; document.querySelector('[data-act=strike]').click()")
    pg.wait_for_function("battle && battle.playerAttacked && !battle.busy", timeout=8000)
    pg.evaluate("battle.dmgScale=battle._ds; battle.you=1; state.hp=1")
    snap=pg.evaluate("JSON.stringify({x:state.xp,l:state.level,c:state.coins,i:state.inventory,t:state.trinkets,e:state.equipped,p:state.potions})")
    try: pg.wait_for_function("battle===null && !!document.querySelector('#modal [data-battle-refight]')", timeout=10000)  # idleMs + answer + lose anims: slow under load
    except Exception: pass
    ok(tag+' idle player is defeated', pg.evaluate("battle===null") and "The horde holds. You're restored, try again!" in pg.inner_text('#modal'))
    ok(tag+' defeat restores FULL HP', pg.evaluate("state.hp===LCBattle.playerMaxHp() && LCBattle.HORDE_CONFIG.defeatHpRestore===1"), pg.evaluate("[state.hp,LCBattle.playerMaxHp()]"))
    ok(tag+' defeated horde still on the field', pg.evaluate("FIELD.hordes.some(h=>h.id===__lostId)"))
    pg.evaluate("LCBattle.HORDE_CONFIG.idleMs=1e6; document.querySelector('[data-battle-refight]').click()")
    ok(tag+' fight again re-opens same horde at full HP', pg.evaluate("!!battle && battle.id===__lostId && battle.you===battle.youMax"), pg.evaluate("battle&&[battle.id,__lostId,battle.you,battle.youMax]"))
    pg.evaluate("battle=null; document.getElementById('modal').hidden=true")
    ok(tag+' defeat loses nothing (xp/gold/items/potions)', snap==pg.evaluate("JSON.stringify({x:state.xp,l:state.level,c:state.coins,i:state.inventory,t:state.trinkets,e:state.equipped,p:state.potions})"))
    # rest regen
    pg.evaluate("document.getElementById('modal').hidden=true; state.hp=2; LCBattle.rest.debug=true; LCBattle.HORDE_CONFIG.restRegenPerMin=60; LCBattle.restTick()")
    pg.wait_for_timeout(2500); pg.evaluate("LCBattle.restTick()")
    ok(tag+' rest regenerates HP', pg.evaluate("state.hp")>2, pg.evaluate("state.hp"))
    # sound delegation to Ko's sound.js (spy on LifeCraftSound)
    pg.evaluate("document.getElementById('modal').hidden=true; LCBattle.rest.debug=false; state.sound=true; window.__snd=[]; const L=window.LifeCraftSound; if(L){['play','music'].forEach(f=>{const o=L[f]; L[f]=(a)=>{__snd.push(f+':'+a); try{return o(a)}catch(e){}}})}")
    if pg.evaluate("!!window.LifeCraftSound"):
      pg.evaluate("openBattle(FIELD.hordes[3].id); battle.cd=0"); pg.evaluate("document.querySelector('[data-act=special]').click()"); pg.wait_for_timeout(900); pg.evaluate("render()"); want=pg.evaluate("LifeCraftSound._state().wanted")
      pg.evaluate("battle.foe=1; battle.trait=null; battle.busy=false; document.querySelector('[data-act=strike]').click()"); pg.wait_for_timeout(1200)
      snd=pg.evaluate("__snd")
      ok(tag+' battle sounds delegate to LifeCraftSound', all(x in snd for x in ['music:combat','play:strike','play:horde-answer','play:quest-complete','music:hub']), snd)
      i=snd.index('play:quest-complete') if 'play:quest-complete' in snd else len(snd)
      ok(tag+' combat music kept mid-fight (after app render)', want=='combat', want)
      ok(tag+' hub music after win', pg.evaluate("LifeCraftSound._state().wanted")=='hub')
      ok(tag+' no unknown sound events', all(x.split(':')[1] in pg.evaluate("LifeCraftSound.events.concat(LifeCraftSound.tracks)") for x in snd), snd)
      pg.evaluate("document.getElementById('modal').hidden=true")
    # perf: per-turn frame budget on this viewport
    base=pg.evaluate("new Promise(r=>{let f=0,s=performance.now();function k(n){f++;if(n-s<1500)requestAnimationFrame(k);else r(f/1.5)}requestAnimationFrame(k)})")
    pg.evaluate("LCBattle.rest.debug=false; openBattle(FIELD.hordes[2].id)")
    t=pg.evaluate("""new Promise(r=>{let f=0,s=performance.now(),w=0,last=s;function k(n){f++;w=Math.max(w,n-last);last=n;if(n-s<1500)requestAnimationFrame(k);else r({fps:f/1.5,worst:w})}document.querySelector('[data-act=strike]').click();requestAnimationFrame(k)})""")
    for _ in range(2):  # shared-CPU box: a busy neighbour can stall one 1.5 s sample; re-sample before judging
      if t['fps']>=20 or t['fps']>=0.6*base: break
      pg.evaluate("battle&&(battle.busy=false)"); pg.wait_for_timeout(500)
      base=pg.evaluate("new Promise(r=>{let f=0,s=performance.now();function k(n){f++;if(n-s<1500)requestAnimationFrame(k);else r(f/1.5)}requestAnimationFrame(k)})")
      t=pg.evaluate("""new Promise(r=>{let f=0,s=performance.now(),w=0,last=s;function k(n){f++;w=Math.max(w,n-last);last=n;if(n-s<1500)requestAnimationFrame(k);else r({fps:f/1.5,worst:w})}document.querySelector('[data-act=strike]').click();requestAnimationFrame(k)})""")
    t['map_only_fps']=base; ok(tag+' battle animation fps ok (>=20 or >=60% of map alone; headless/shared CPU)', t['fps']>=20 or t['fps']>=0.6*base, t)
    pg.screenshot(path=SHOTS+f"battle-{vp['width']}.png")
    bsx=pg.evaluate("""(()=>{const st=LCBattle.battleStatsState();return {w:st.wins,l:st.losses,v:st.v,b:st.bosses,r:st.recent.length,xp:st.xp,rare:st.rarest&&st.rarest.rarity,best:st.best}})()""")
    ok(tag+' battle record tracks wins/losses/boss/xp/rarest', bsx['v']==1 and bsx['w']>=2 and bsx['l']>=1 and bsx['b']>=1 and bsx['xp']>0 and bsx['r']>=3 and bsx['rare'] and bsx['best']>=1, bsx)
    mg=pg.evaluate("""(()=>{const keep=state.battleStats;state.battleStats={wins:3,recent:'bad'};const s=LCBattle.battleStatsState();const r={wins:s.wins,losses:s.losses,arr:Array.isArray(s.recent),v:s.v};
      for(let i=0;i<15;i++)LCBattle.recordFight({hordeId:'ash_walkers',level:3,turn:4,creature:{name:'x'}},i%3?'win':'lose',{xp:5,gold:2});r.cap=s.recent.length;r.streak=s.streak;r.best=s.best;state.battleStats=keep;return r})()""")
    ok(tag+' stats migration keeps data, fills fields; last 10 kept; streaks', mg['wins']==3 and mg['losses']==0 and mg['arr'] and mg['v']==1 and mg['cap']==10 and mg['best']>=2, mg)
    pg.evaluate("document.getElementById('modal').hidden=true; battle=null; openSatchel()"); pg.wait_for_timeout(150)
    pg.evaluate("document.querySelector('[data-stats]').click()"); pg.wait_for_timeout(150)
    sp=pg.evaluate("""(()=>{const m=document.querySelector('#modal .lc-stats');return m&&{tiles:m.querySelectorAll('.lc-st-grid div').length,hordes:m.querySelectorAll('.lc-st-hordes li').length,recent:m.querySelectorAll('.lc-st-recent li').length,rare:!!m.querySelector('.lc-st-rare.lc-rarity')}})()""")
    ok(tag+' stats panel opens from Satchel with rarity-styled rarest drop', sp and sp['tiles']==8 and sp['hordes']==12 and sp['recent']>=3 and sp['rare'], sp)
    pg.evaluate("document.querySelector('[data-stats-back]').click()"); pg.wait_for_timeout(100)
    pg.evaluate("document.querySelector('.satchel [data-tut]').click()")
    ok(tag+' tutorial replay from Satchel', pg.evaluate("!document.getElementById('lc-tut').hidden"))
    pg.evaluate("document.querySelector('[data-tut-skip]').click(); document.querySelector('[data-satchel-close]').click()")
    # --- Shadow Self ---
    sh=pg.evaluate("""(()=>{const keep=JSON.stringify({l:state.level,x:state.xp,t:state.talents,sg:state.shadowGates});
      state.shadowGates=undefined;state.level=12;state.xp=30;state.talents=5;const sg=LCBattle.shadowState();
      const g=LCBattle.activeGate();const banked=LCBattle.shadowGateApply();const after={l:state.level,x:state.xp,t:state.talents,bank:sg.bank};
      const again=LCBattle.shadowGateApply();state.xp=40;LCBattle.shadowGateApply();
      return {v:sg.v,g,banked,after,again,bank2:sg.bank,keep}})()""")
    exp=sum(int(100*l**1.15) for l in (10,11))+30
    ok(tag+' shadow gate at L10: levels/XP past the gate banked, not lost (versioned save)', sh['v']==1 and sh['g']==10 and sh['after']['l']==10 and sh['after']['x']==0 and sh['after']['bank']==exp and sh['after']['t']==3, (sh, exp))
    ok(tag+' gate apply idempotent; later XP also banked', sh['again']==0 and sh['bank2']==exp+40, sh)
    pg.evaluate("document.getElementById('modal').hidden=true; battle=null; LCBattle.HORDE_CONFIG.idleMs=1e9"); pg.wait_for_timeout(3300)
    ok(tag+" 'Your Shadow awaits' banner shown", pg.evaluate("!!document.getElementById('lc-shadow-banner') && /Shadow awaits/.test(document.getElementById('lc-shadow-banner').textContent)"))
    pg.evaluate("document.getElementById('lc-shadow-banner').click()"); pg.wait_for_timeout(200)
    so=pg.evaluate("({cur:LCBattle.current, fig:!!document.querySelector('#modal .lc-shadow-fig img'), tag:(document.querySelector('#modal .lc-shadow-tag')||{}).textContent, trait:battle&&battle.trait.id, log:battle&&battle.log})")
    ok(tag+' shadow battle: mirrored avatar, mirror trait, taunt, current.shadow', so['cur']['shadow'] and so['cur']['creatureId']=='shadow' and so['fig'] and 'SHADOW' in so['tag'] and so['trait']=='mirror' and '\u201c' in so['log'], so)
    ls=pg.evaluate("""(()=>{const xp=state.xp,c=state.coins,bank=state.shadowGates.bank;battle.you=1;battle.busy=false;battle.foe=battle.foeMax;LCBattle.HORDE_CONFIG.idleMs=1e9;document.querySelector('[data-act=strike]').click();
      return new Promise(r=>__until(()=>!!document.querySelector('#modal .lc-defeat'),()=>r({hp:state.hp,max:LCBattle.playerMaxHp(),xp:state.xp===xp,c:state.coins===c,bank:state.shadowGates.bank===bank,tries:state.shadowGates.tries[10],again:!!document.querySelector('[data-battle-refight^=shadow-]'),gate:LCBattle.activeGate()}),1500))})()""")
    ok(tag+' shadow defeat: full HP, nothing lost, retry offered, taunts escalate (tries)', ls['hp']==ls['max'] and ls['xp'] and ls['c'] and ls['bank'] and ls['tries']==1 and ls['again'] and ls['gate']==10, ls)
    pg.evaluate("document.querySelector('[data-battle-refight^=shadow-]').click()"); pg.wait_for_timeout(200)
    wn=pg.evaluate("""(()=>{const bank=state.shadowGates.bank;battle.foe=1;battle.busy=false;battle.cd=0;document.querySelector('[data-act=special]').click();
      return new Promise(r=>__until(()=>!!document.querySelector('#modal .cutscene.ritual'),()=>{const el=document.querySelector('#modal .cutscene.ritual');r({cleared:!!state.shadowGates.cleared[10],bank:state.shadowGates.bank,lvl:state.level,banked:bank,gate:LCBattle.activeGate(),rar:el&&el.dataset.rarity,eb:el&&el.querySelector('.eyebrow').textContent})},1500))})()""")
    ok(tag+' shadow win: gate cleared, banked XP released (levels up), Epic+ reveal', wn['cleared'] and wn['bank']==0 and wn['lvl']>10 and wn['gate'] is None and wn['rar'] in ('epic','legendary','mythic') and 'SHADOW' in wn['eb'], wn)
    fn=pg.evaluate("""(()=>{document.getElementById('modal').hidden=true;battle=null;const sg=state.shadowGates;[10,25,40,60,80].forEach(g=>sg.cleared[g]=1);state.level=100;state.xp=0;
      const g=LCBattle.activeGate();LCBattle.openShadow();const fin=battle.final;battle.foe=1;battle.busy=false;battle.cd=0;document.querySelector('[data-act=special]').click();
      return new Promise(r=>__until(()=>!!document.querySelector('#modal .cutscene.ritual'),()=>{const el=document.querySelector('#modal .cutscene.ritual');r({g,fin,title:state.title,final:!!sg.final,rar:el&&el.dataset.rarity,eb:el&&el.querySelector('.eyebrow').textContent})},1500))})()""")
    ok(tag+' L100 final shadow: true final boss, Mythic reward + Shadowbane title', fn['g']==100 and fn['fin'] and fn['title']=='Shadowbane' and fn['final'] and fn['rar']=='mythic' and 'FINAL' in fn['eb'], fn)
    pg.evaluate("document.getElementById('modal').hidden=true")
    # --- Stalkers ---
    pg.evaluate("document.getElementById('modal').hidden=true;document.getElementById('modal').innerHTML='';battle=null;LCBattle.HORDE_CONFIG.idleMs=1e9")
    ro=pg.evaluate("""(()=>{const S=LCBattle.STALKERS,ids=Object.keys(S),bad=ids.filter(id=>{const s=S[id];return !(s.name&&s.intro&&s.weapon&&s.trait&&s.trait.id&&s.trait.name&&s.trait.tip&&s.place&&s.rarity&&(s.hours===null||s.hours.length===2))});
      const banned=/jason|freddy|krueger|myers|pennywise|ghostface|leatherface|chucky|candyman|hannibal|bundy|dahmer|gacy|zodiac|ripper|manson|ramirez|bateman|jigsaw|samara/i;
      return {n:ids.length,bad,names:new Set(ids.map(i=>S[i].name)).size,banned:ids.filter(i=>banned.test(S[i].name+' '+S[i].intro+' '+i)),places:[...new Set(ids.map(i=>S[i].place))].length,rar:[...new Set(ids.map(i=>S[i].rarity))].length,
        req:['butcher_hollow','grinning_gus','lantern_man','the_gentleman','sister_hush'].every(i=>S[i])}})()""")
    ok(tag+' stalkers: 30 original entries with name/intro/weapon/trait/conditions/rarity, no banned names', ro['n']==30 and not ro['bad'] and ro['names']==30 and not ro['banned'] and ro['places']>=6 and ro['rar']>=5 and ro['req'], ro)
    tw=pg.evaluate("""(()=>{const L=LCBattle;const dusk=L.eligibleStalkers(19,null).some(e=>e.id==='lantern_man'),noon=L.eligibleStalkers(12,null).some(e=>e.id==='lantern_man');
      const wrap=L.inHours([22,5],2)&&!L.inHours([22,5],12);const pk=L.eligibleStalkers(12,'park').find(e=>e.id==='sister_hush').w>L.eligibleStalkers(12,null).find(e=>e.id==='sister_hush').w;return {dusk,noon,wrap,pk}})()""")
    ok(tag+' stalker conditions: Lantern Man dusk only, midnight wrap, place preference boosts weight', tw['dusk'] and not tw['noon'] and tw['wrap'] and tw['pk'], tw)
    sc=pg.evaluate("""(()=>{const L=LCBattle,K=L.STALKER_CFG,S=L._stalk,o=[];S.lurker=null;
      const r=(lvl,force)=>{localStorage.setItem('lifecraft.scares',String(lvl));S.pos={lat:stand().lat+0.001,lng:stand().lng};return L.stalkerTick({rng:()=>0.001,now:Date.now()+1e12})};
      S.last=0;localStorage.setItem('lifecraft.scares','0');S.pos={lat:stand().lat+0.001,lng:stand().lng};const off=L.stalkerTick({rng:()=>0.001,force:true});
      localStorage.setItem('lifecraft.scares','3');S.last=Date.now();const st=LCBattle.stalkerStats();st.last=Date.now();S.pos={lat:stand().lat+0.001,lng:stand().lng};const cool=L.stalkerTick({rng:()=>0.001,now:Date.now()+5*60000});
      S.pos={lat:stand().lat,lng:stand().lng};const still=L.stalkerTick({rng:()=>0.001,now:Date.now()+1e9});
      battle={};S.pos={lat:stand().lat+0.001,lng:stand().lng};const inb=L.stalkerTick({rng:()=>0.001,now:Date.now()+1e9});battle=null;
      return {off,cool,still,inb,ch:K.chance,gap:K.gapMin.slice(1),lvl:L.scareLevel()}})()""")
    ok(tag+' ambush gating: scares 0 never, cooldown 20-30 min, must be moving, never during battle; chance rises with scares', sc['off'] is None and sc['cool'] is None and sc['still'] is None and sc['inb'] is None and sc['ch'][1]<sc['ch'][2]<sc['ch'][3] and all(20<=g<=30 for g in sc['gap']), sc)
    lk=pg.evaluate("""(()=>{const L=LCBattle,S=L._stalk;S.lurker=null;localStorage.setItem('lifecraft.scares','2');const p=stand();S.pos={lat:p.lat+0.001,lng:p.lng};
      const r=L.stalkerTick({force:true,id:'sister_hush',rng:()=>0.01});const d0=LCBattle.uneaseLevel();S.lurker.lat=p.lat+0.0004;S.lurker.lng=p.lng;const d1=LCBattle.uneaseLevel();
      const vig=!!document.getElementById('lc-unease');return {r,d0,d1,vig,id:S.lurker.id}})()""")
    ok(tag+' lurker: dread phase spawns, unease vignette intensifies as it nears', lk['r']=='lurk' and lk['id']=='sister_hush' and lk['d1']>lk['d0'] and lk['vig'], lk)
    js=pg.evaluate("(()=>{const S=LCBattle._stalk,p=stand();S.lurker.lat=p.lat;S.lurker.lng=p.lng;S.lurker.t=Date.now();LCBattle.stalkerTick({rng:()=>0.9});return ({jump:!!document.getElementById('lc-jump'),txt:(document.getElementById('lc-jump')||{}).textContent||'',met:LCBattle.stalkerStats().met,cx:!!LCBattle.stalkerStats().codex.sister_hush,unease:!!document.getElementById('lc-unease')})})()")  # read in the same task as the tick: the overlay lives ~1.1 s
    ok(tag+' walking into the lurker: jump-scare entrance with name + intro, unease cleared', js['jump'] and 'Sister Hush' in js['txt'] and not js['unease'], js)
    pg.wait_for_function("!!document.querySelector('#modal .lc-stalker-fight')", timeout=20000)
    sb=pg.evaluate("""(()=>{const el=document.querySelector('#modal .lc-stalker-fight'),lv=el.querySelector('[data-act="leave-battle"]');return {cur:LCBattle.current.stalker,eyes:!!el.querySelector('.lc-s-eyes'),grain:!!el.querySelector('.lc-s-grain'),
      leave:lv&&lv.disabled,tag:(el.querySelector('.lc-stalker-tag')||{}).textContent,trait:battle.trait.id,lvl:battle.level,pl:state.level,cx:!!LCBattle.stalkerStats().codex.sister_hush}})()""")
    ok(tag+' stalker fight: dark arena, red eyes, grain, cannot flee on turn 1, level-scaled, codex discovered', sb['cur']=='sister_hush' and sb['eyes'] and sb['grain'] and sb['leave'] and 'STALKER' in sb['tag'] and sb['trait']=='hush' and sb['lvl']==sb['pl'] and sb['cx'], sb)
    t2=pg.evaluate("""(()=>{battle.busy=false;battle.you=battle.youMax;document.querySelector('[data-act=guard]').click();return new Promise(r=>__until(()=>battle&&!battle.busy,()=>{const lv=document.querySelector('#modal [data-act="leave-battle"]');battle.you=Math.round(battle.youMax*0.2);battle.busy=false;paintBattle();r({leave:lv&&!lv.disabled,low:!!document.querySelector('#modal .lc-stalker-fight.lc-lowhp')})},900))})()""")
    ok(tag+' after turn 1 Leave unlocks; low HP adds blood vignette', t2['leave'] and t2['low'], t2)
    sw=pg.evaluate("""(()=>{const d=LCBattle.stalkerStats().defeated;battle.foe=1;battle.busy=false;battle.cd=0;document.querySelector('[data-act=special]').click();
      return new Promise(r=>__until(()=>!!document.querySelector('#modal .cutscene.ritual'),()=>{const el=document.querySelector('#modal .cutscene.ritual');r({def:LCBattle.stalkerStats().defeated-d,cx:LCBattle.stalkerStats().codex.sister_hush.defeated,rar:el&&el.dataset.rarity,eb:(el&&el.querySelector('.eyebrow')||{}).textContent})},1200))})()""")
    ok(tag+' stalker win: Rare+ loot (better than hordes), defeated + codex counted', sw['def']==1 and sw['cx']==1 and sw['rar'] in ('rare','epic','legendary','mythic') and 'SURVIVED' in (sw['eb'] or ''), sw)
    sl=pg.evaluate("""(()=>{document.getElementById('modal').hidden=true;battle=null;const xp=state.xp,c=state.coins,s=LCBattle.stalkerStats().survived;LCBattle.openStalker('the_long_man');battle.you=1;battle.busy=false;battle.foe=battle.foeMax;document.querySelector('[data-act=strike]').click();
      return new Promise(r=>__until(()=>!!document.querySelector('#modal .lc-defeat'),()=>r({xp:state.xp===xp,c:state.coins===c,surv:LCBattle.stalkerStats().survived-s,hp:state.hp,max:LCBattle.playerMaxHp(),again:!!document.querySelector('[data-battle-refight]')}),1500))})()""")
    ok(tag+' stalker loss costs nothing (no refight; counted as escaped)', sl['xp'] and sl['c'] and sl['surv']==1 and sl['hp']==sl['max'] and not sl['again'], sl)
    cx=pg.evaluate("(()=>{document.getElementById('modal').hidden=true;battle=null;LCBattle.openStats();const el=document.querySelector('#modal .lc-st-codex');return {n:el?el.children.length:0,found:el?el.querySelectorAll('.found').length:0,hordes:document.querySelectorAll('#modal .lc-st-hordes li').length}})()")
    ok(tag+' battle record: stalker codex of 30 (discovered vs unknown)', cx['n']==30 and cx['found']>=2 and cx['hordes']==12, cx)
    rm=pg.evaluate("""(()=>{document.getElementById('modal').hidden=true;battle=null;const css=[...document.styleSheets].map(s=>{try{return [...s.cssRules].map(r=>r.cssText).join('\\n')}catch(e){return ''}}).join('\\n');return /prefers-reduced-motion[^{]*\\{[^]*lc-s-flicker/.test(css)&&/lc-scare-1/.test(css)})()""")
    ok(tag+' reduced-motion + Scares Low CSS present for stalker effects', rm)
    # --- Stalker art (ArtBot manifest, lazy) ---
    FJ='{"cell":[112,215],"cols":8,"rows":5,"atlas":[896,1075],"clips":{"idle":{"start":0,"count":8,"fps":6,"loop":true},"attack":{"start":8,"count":10,"fps":12,"loop":false},"hit":{"start":18,"count":4,"fps":12,"loop":false},"death":{"start":22,"count":12,"fps":9,"loop":false}},"maps":{"albedo":"atlas_albedo.webp"}}'
    hits=[]
    pg.route('**/assets/stalkers/**', lambda r: (hits.append(r.request.url), r.fulfill(status=200, content_type='application/json', body=FJ) if r.request.url.endswith('.json') else r.fulfill(status=200, path=os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets/horde-ash.png'))))
    sa=pg.evaluate("""(()=>{const M={};Object.keys(LCBattle.STALKERS).forEach(id=>M[id]={dir:'stalkers/'+id+'/',frames:'frames.json',portrait:'portrait.webp',height_m:id==='the_long_man'?3.0:1.8});LCBattle._lordArt.stalkers=M;
      const a=LCBattle.stalkerArt('grinning_gus');return {d:a.dir,p:a.portrait,f:a.frames,h:LCBattle.stalkerArt('the_long_man').height_m}})()""")
    ok(tag+' stalker art resolved via manifest under assets/stalkers/<id>/', sa=={'d':'assets/stalkers/grinning_gus/','p':'assets/stalkers/grinning_gus/portrait.webp','f':'assets/stalkers/grinning_gus/frames.json','h':3.0}, sa)
    pg.evaluate("document.getElementById('modal').hidden=true;battle=null;LCBattle.openStalker('grinning_gus')")
    pg.wait_for_function("!!document.querySelector('#modal .lc-stalker-sil.lc-s-art .lc-s-bb')", timeout=20000)
    bb=pg.evaluate("(()=>{const s=document.querySelector('#modal .lc-stalker-sil');return {bg:s.querySelector('.lc-s-bb').style.backgroundImage,hm:s.style.getPropertyValue('--hm'),grain:!!document.querySelector('#modal .lc-s-grain')}})()")
    other=[u for u in hits if '/stalkers/' in u and 'grinning_gus' not in u]
    ok(tag+' stalker billboard animates the encountered stalker only (lazy, phone atlas on small screens), horror overlays kept', 'grinning_gus/views/34/' in bb['bg'] and (('/phone/' in bb['bg'])==(vp['width']<=600)) and bb['grain'] and not other, (bb, other[:3]))
    if vp['width']<=600:
      lm=pg.evaluate("""(()=>{const M=LCBattle._lordArt.stalkers;M.the_quiet_kid.height_m=1.3;M.the_long_man.height_m=2.7;M.grinning_gus.height_m=1.85;const out={};
        for(const id of ['grinning_gus','the_quiet_kid','the_long_man']){document.getElementById('modal').hidden=true;battle=null;LCBattle.openStalker(id);const el=document.querySelector('#modal .lc-stalker-fight');
          const s=el.querySelector('.lc-stalker-sil'),h=el.querySelector('.duelist.you img').getBoundingClientRect().height;out[id]=s.offsetHeight;out.hero=Math.round(h);out[id+'_top']=s.getBoundingClientRect().top;out.ctop=el.getBoundingClientRect().top}return out})()""")
      r=lambda k: lm[k]/lm['hero']
      ok(tag+' phone: stalkers sized in proportion to the hero via height_m (1.8 m ~ hero, kid smaller, Long Man tall not dominant)', 0.95<=r('grinning_gus')<=1.15 and abs(r('the_quiet_kid')-1.3/1.8*1.04)<0.06 and abs(r('the_long_man')-2.7/1.8*1.04)<0.08 and r('the_long_man')<1.7 and lm['the_long_man_top']>=lm['ctop'], lm)
    pg.evaluate("document.getElementById('modal').hidden=true;battle=null;LCBattle.openStats()")
    cp=pg.evaluate("[...document.querySelectorAll('#modal .lc-cx-portrait')].map(i=>i.getAttribute('src')+'|'+i.loading)")
    ok(tag+' codex portraits only for discovered stalkers, lazy-loaded', cp and all('|lazy' in x for x in cp) and len(cp)<=4, cp)
    pg.evaluate("document.getElementById('modal').hidden=true;LCBattle._lordArt.stalkers=null")
    pg.unroute('**/assets/stalkers/**')
    # --- Bestiary ---
    pg.evaluate("document.getElementById('modal').hidden=true;battle=null")
    bl=pg.evaluate("""(()=>{const L=LCBattle.BESTIARY_LORE,S=Object.keys(LCBattle.STALKERS),H=[];Object.keys(LCBattle.HORDE_ROSTER).forEach(h=>['grunt','caster','skirmisher','elite'].forEach(c=>H.push(h+'/'+c)));
      const all=[...Object.values(L.lords),...Object.values(L.stalkers),...Object.values(L.hordes)];
      return {l:Object.keys(L.lords).length,s:Object.keys(L.stalkers).length,h:Object.keys(L.hordes).length,sOk:S.every(i=>L.stalkers[i]),hOk:H.every(k=>L.hordes[k]),weak:all.every(c=>c.lines.some(x=>/^Weakness:/.test(x)))}})()""")
    ok(tag+' bestiary lore embedded: 4 lords, 30 stalkers, 32 horde enemies, every card has a weakness', bl=={'l':4,'s':30,'h':32,'sOk':True,'hOk':True,'weak':True}, bl)
    fnm=pg.evaluate("""(()=>{const a=LCBattle.finalCreatureName('bone_file','grunt','x'),E0=LCBattle._lordArt.entries;LCBattle._lordArt.entries={'hordes/bone_file/grunt':{name:'Velvet Placeholder'},'hordes/new_h/grunt':{name:'Manifest Name'}};const b=LCBattle.finalCreatureName('new_h','grunt','x')+'|'+LCBattle.finalCreatureName('bone_file','grunt','x');LCBattle._lordArt.entries=E0;
      return {a,b,elite:LCBattle.finalCreatureName('velvet_masque','elite','x')}})()""")
    ok(tag+' final horde names (NAMES.md) win; manifest names fill gaps only', fnm=={'a':'Skeleton Footman','b':'Manifest Name|Skeleton Footman','elite':'Asmoday, the Masque King'}, fnm)
    sn=pg.evaluate("""(()=>{state.bestiary={v:1,hordes:{},lords:{}};const h=FIELD.hordes.find(x=>!x.boss);world.gated='x';openBattle(h.id);const k=battle.hordeId+'/'+battle.creatureId,nm=battle.creature.name,txt=document.querySelector('#modal').innerText;
      const r={k,seen:!!state.bestiary.hordes[k],lord:!!state.bestiary.lords[battle.lordId],final:nm===LCBattle.BESTIARY_LORE.hordes[k].name,inText:txt.includes(nm)};battle=null;document.getElementById('modal').hidden=true;return r})()""")
    ok(tag+' fighting marks the enemy + its lord as met; battle text uses the final name', sn['seen'] and sn['lord'] and sn['final'] and sn['inText'], sn)
    bx=pg.evaluate("""(()=>{LCBattle.openBestiary('hordes');const m=document.querySelector('#modal .lc-bestiary');const met=m.querySelectorAll('.lc-bx-card.met'),un=m.querySelectorAll('.lc-bx-card.unmet');const c=met[0];
      const img=c&&c.querySelector('img');return {n:met.length+un.length,met:met.length,unText:un[0]&&un[0].querySelector('b').textContent,sil:!!(un[0]&&un[0].querySelector('.lc-bx-sil')),lazy:img&&img.loading,src:img&&img.getAttribute('src'),lore:c&&c.querySelectorAll('.lc-bx-lore li').length,unImg:[...un].some(u=>u.querySelector('img'))}})()""")
    ok(tag+' bestiary hordes tab: 32 cards, met = lazy portrait + lore, unmet = silhouette + ? ? ? (no image fetched)', bx['n']==32 and bx['met']>=1 and bx['unText']=='? ? ?' and bx['sil'] and bx['lazy']=='lazy' and bx['src'].endswith('/portrait.webp') and bx['lore']>=2 and not bx['unImg'], bx)
    pg.wait_for_timeout(600)
    fb=pg.evaluate("(()=>{const c=document.querySelector('#modal .lc-bx-card.met');return {img:!!c.querySelector('img'),fb:!!c.querySelector('.lc-bx-fb'),name:c.querySelector('.lc-bx-name').textContent}})()")
    ok(tag+' missing portrait falls back gracefully (emoji, name + lore kept)', (fb['img'] or fb['fb']) and fb['name'], fb)
    tb=pg.evaluate("""(()=>{document.querySelector('[data-bx-tab=stalkers]').click();const a=document.querySelectorAll('#modal .lc-bx-card').length,ms=document.querySelectorAll('#modal .lc-bx-card.met').length;document.querySelector('[data-bx-tab=lords]').click();
      const l=document.querySelectorAll('#modal .lc-bx-card').length;const tabs=[...document.querySelectorAll('[data-bx-tab]')].map(b=>b.textContent.trim());document.querySelector('#modal .lc-bx-card.met')&&document.querySelector('#modal .lc-bx-card.met').click();
      return {a,ms,l,tabs,open:!!document.querySelector('#modal .lc-bx-card.open')}})()""")
    ok(tag+' bestiary tabs: 30 stalkers (codex met), 4 lords, counts in tabs, tap opens lore', tb['a']==30 and tb['ms']>=1 and tb['l']==4 and all('/' in t for t in tb['tabs']) and tb['open'], tb)
    pg.evaluate("document.getElementById('modal').hidden=true;LCBattle.openSatchel()")
    ok(tag+' bestiary reachable from Satchel', pg.evaluate("!!document.querySelector('#modal [data-bestiary]')"))
    pg.evaluate("document.querySelector('#modal [data-bestiary]').click()")
    ok(tag+' Satchel -> Bestiary opens', pg.evaluate("!!document.querySelector('#modal .lc-bestiary')"))
    pg.evaluate("document.getElementById('modal').hidden=true")
    # --- Lord boss billboard + death sequence (ArtBot v36/v37) ---
    LB="(lid)=>{document.getElementById('modal').hidden=true;battle=null;LCBattle.HORDE_CONFIG.idleMs=1e9;const L=LCBattle.HORDE_CONFIG.lords[lid];const h={id:'boss-test-'+lid,boss:true,lordId:lid,hordeId:L.hordes[0],kind:L.hordes[0],level:state.level||1,name:'Weekly Boss: '+L.name,count:1,lat:stand().lat,lng:stand().lng,week:'T'};FIELD.hordes=FIELD.hordes.filter(x=>!String(x.id).startsWith('boss-test'));FIELD.hordes.push(h);world.gated='x';openBattle(h.id);return h.id}"
    pg.evaluate("window.__lb="+LB+";LCBattle.loadLordManifest()"); pg.wait_for_timeout(400)
    pg.evaluate("__lb('lucifer')")
    pg.wait_for_function("!!document.querySelector('#modal .lc-lord-sil.lc-s-art .lc-s-bb')", timeout=20000)
    la=pg.evaluate("(()=>{const s=document.querySelector('#modal .lc-lord-sil');return {bg:s.querySelector('.lc-s-bb').style.backgroundImage,hm:+s.style.getPropertyValue('--hm'),art:document.querySelector('#modal .lc3d').classList.contains('lc-lord-art'),cut:getComputedStyle(document.querySelector('#modal .lc-lord-cut')).display,ov:(()=>{const o=document.querySelector('#modal .lc-boss-overlay');return o?getComputedStyle(o).display:'none'})(),clip:s.dataset.clip}})()")
    ok(tag+' lord boss billboard: assets/lords/<id>/views/34 (phone atlas on small screens), height_m scaled, cut-out + generic boss overlay hidden', 'assets/lords/lucifer/views/34/' in la['bg'] and (('/phone/' in la['bg'])==(vp['width']<=600)) and la['hm']>1.5 and la['art'] and la['cut']=='none' and la['ov']=='none' and la['clip']=='idle', la)
    pg.evaluate("window.__vib=[]; Object.defineProperty(navigator,'vibrate',{configurable:true,value:(p)=>{__vib.push(JSON.stringify(p));return true}}); LCBattle.HAPTICS.set(true)")
    ld=pg.evaluate("""(()=>{battle.foe=1;battle.cd=0;battle.busy=false;document.querySelector('[data-act=special]').click();
      return new Promise(r=>__until(()=>!!document.querySelector('#modal .lc-lord-death'),()=>{const el=document.querySelector('#modal .lc3d');const s=el&&el.querySelector('.lc-lord-sil');
        const seen={fx:!!document.querySelector('#modal .lc-lord-death'),sigil:!!document.querySelector('#modal .lc-ld-sigil'),dying:!!(el&&el.classList.contains('lc-lord-dying')),shake:document.body.classList.contains('lc-lordfall-shake'),reveal:!!document.querySelector('#modal .cutscene.ritual')};
        __until(()=>s&&s.dataset.clip==='death',()=>{seen.clip=s&&s.dataset.clip;seen.f0=s&&+s.dataset.frame;__until(()=>!!document.querySelector('#modal .cutscene.ritual'),()=>{seen.after=!!document.querySelector('#modal .cutscene.ritual');seen.eb=(document.querySelector('#modal .cutscene.ritual .eyebrow')||{}).textContent;seen.vib=__vib.slice();r(seen)})})}))})()""")
    ok(tag+' boss victory: lord death clip + sigil flare + shake + haptic before the reveal', ld['fx'] and ld['sigil'] and ld['dying'] and ld['shake'] and not ld['reveal'] and ld['clip']=='death' and ld['f0']>=22 and ld['after'] and 'BOSS' in (ld['eb'] or '') and '[60,40,120,40,260]' in ld['vib'], ld)
    nf=pg.evaluate("""(()=>{const M=LCBattle._lordArt.m;const keep=M&&M.belial;if(M)M.belial={...keep,dir:'lords/__missing__/'};const A=LCBattle._stalkerArt;Object.keys(A.frames||{}).forEach(k=>{if(String(k).indexOf('belial')>=0)delete A.frames[k]});Object.keys(A.pending||{}).forEach(k=>{if(String(k).indexOf('belial')>=0)delete A.pending[k]});const id=__lb('belial');battle.foe=1;battle.cd=0;battle.busy=false;document.querySelector('[data-act=special]').click();
      return new Promise(r=>__until(()=>!!document.querySelector('#modal .lc3d.lc-ld-noart')||!!document.querySelector('#modal .cutscene.ritual'),()=>{const css=!!document.querySelector('#modal .lc3d.lc-ld-noart .lc-ld-ring'),cut=!!document.querySelector('#modal .lc-lord-cut');
        __until(()=>!!document.querySelector('#modal .cutscene.ritual'),()=>{if(M)M.belial=keep;r({css,cut,reveal:!!document.querySelector('#modal .cutscene.ritual')})})}))})()""")
    ok(tag+' lord death without art: CSS burst + sigil over the cut-out, then reveal', nf['css'] and nf['cut'] and nf['reveal'], nf)
    pg.emulate_media(reduced_motion='reduce')
    rm=pg.evaluate("""(()=>{__lb('leviathan');return new Promise(r=>__until(()=>!!document.querySelector('#modal .lc-lord-sil.lc-s-art'),()=>{const t0=performance.now();battle.foe=1;battle.cd=0;battle.busy=false;document.querySelector('[data-act=special]').click();
      __until(()=>!!document.querySelector('#modal .lc-lord-death'),()=>{const shake=document.body.classList.contains('lc-lordfall-shake'),anim=getComputedStyle(document.querySelector('#modal .lc-ld-ring')).animationName;
        __until(()=>!!document.querySelector('#modal .cutscene.ritual'),()=>r({shake,anim,ms:Math.round(performance.now()-t0)}))})}))})()""")
    pg.emulate_media(reduced_motion='no-preference')
    ok(tag+' lord death honours reduced motion (no shake, no animation, short hold)', not rm['shake'] and rm['anim']=='none' and rm['ms']<4000, rm)
    pg.evaluate("document.getElementById('modal').hidden=true;battle=null;FIELD.hordes=FIELD.hordes.filter(x=>!String(x.id).startsWith('boss-test'))")
    # --- v37 reroll art: velvet_masque / fly_court / lucifer / butcher_hollow incl. phone atlases ---
    rr=pg.evaluate("""(async()=>{const urls=[];for(const h of ['velvet_masque','fly_court'])for(const c of ['grunt','caster','skirmisher','elite'])for(const v of ['front','34'])for(const ph of ['','phone/']){urls.push(`assets/sprites/hordes/${h}/${c}/views/${v}/${ph}frames.json`,`assets/sprites/hordes/${h}/${c}/views/${v}/${ph}atlas_albedo.webp`)}
      for(const d of ['assets/lords/lucifer/','assets/stalkers/butcher_hollow/'])for(const ph of ['','phone/'])urls.push(d+'views/34/'+ph+'frames.json',d+'views/34/'+ph+'atlas_albedo.webp');
      const bad=[];await Promise.all(urls.map(u=>fetch(u,{method:'HEAD'}).then(x=>{if(!x.ok)bad.push(u)}).catch(()=>bad.push(u))));return {n:urls.length,bad}})()""")
    ok(tag+' v37 reroll art present: velvet_masque/fly_court (front+34, phone), Lucifer + butcher_hollow 3/4 (+phone)', rr['n']==72 and not rr['bad'], rr)
    vm=pg.evaluate("""(()=>{document.getElementById('modal').hidden=true;battle=null;const h=FIELD.hordes.find(x=>!x.boss);h.hordeId='velvet_masque';h.kind='velvet_masque';world.gated='x';openBattle(h.id);return battle.creatureId})()""")
    try: pg.wait_for_function("!!document.querySelector('#modal .lc-fig.has-sprite')", timeout=15000)
    except Exception: pass
    vs=pg.evaluate("(()=>{const e=document.querySelector('#modal .lc-enemy-sprite');return {on:!!document.querySelector('#modal .lc-fig.has-sprite'),dir:e&&e.dataset.dir}})()")
    ok(tag+' velvet_masque reroll sprite loads in battle (phone atlas at 390)', vs['on'] and 'velvet_masque/'+vm+'/views/' in (vs['dir'] or '') and (('/phone/' in vs['dir'])==(vp['width']<600)), vs)
    pg.evaluate("document.getElementById('modal').hidden=true;battle=null")
    pg.evaluate("localStorage.setItem('lifecraft.scares','2')")
    c.close()
  ok('no console/page errors', not errs, errs[:5])
  b.close()
if srv: srv.shutdown(); srv.server_close()
print('SUMMARY', sum(res), '/', len(res)); sys.exit(0 if all(res) else 1)
