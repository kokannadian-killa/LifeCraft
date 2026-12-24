"""features-qg: Diablo-style inventory (gearui.js) + per-quest map guidance (questguide.js).
Run: LC_URL=http://localhost:8775/ python3 tests-features.py   (or through tools/diag/e2e_guard.py --suite tests-features.py)
LC_SHOTS=<dir> also writes feat-*.png screenshots."""
import os, sys, json, re, urllib.parse
from playwright.sync_api import sync_playwright

URL = os.environ.get('LC_URL', 'http://localhost:8775/')
SHOTS = os.environ.get('LC_SHOTS', '')
FIXDIR = next((d for d in [os.environ.get('LC_FIXTURES', ''), 'fixtures', '../fixtures', '/workspace/lifecraft/fixtures'] if d and os.path.isdir(d)), None)
FIX = {k: json.load(open(f'{FIXDIR}/overpass-{k}.json')) for k in ('leeridge', 'london')} if FIXDIR else None
FAIL, ERR = [], []
def ok(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (f'  [{extra}]' if not cond and extra != '' else ''), flush=True)
    if not cond: FAIL.append(name)
def shot(pg, name, until=None):
    # until=CSS selector: headless swiftshader sometimes drops DOM layers over the WebGL world for a frame,
    # so retake (up to 8x) until that element's box has painted (non-dark) pixels.
    if not SHOTS: return
    os.makedirs(SHOTS, exist_ok=True); path = os.path.join(SHOTS, name)
    for i in range(8 if until else 1):
        pg.screenshot(path=path)
        if not until: return
        try:
            from PIL import Image
            r = pg.evaluate(f"(()=>{{const e=document.querySelector({json.dumps(until)}); if(!e) return null; const r=e.getBoundingClientRect(); return [r.x,r.y,r.x+r.width,r.y+Math.min(r.height,120)].map(Math.round)}})()")
            if not r: return
            px = Image.open(path).convert('RGB').crop(tuple(r)).getdata()
            if sum(1 for q in px if q[0] > 150 and q[1] > 120) > 200: return
        except Exception: return
        pg.wait_for_timeout(500)
def realm_route(r):
    if not FIX: return r.abort()
    body = urllib.parse.unquote_plus(r.request.post_data or '')
    m = re.search(r'\(([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+)\)', body)
    if not m: return r.fulfill(status=200, content_type='application/json', body='{"elements":[]}')
    s, w, n, e = map(float, m.groups()); src = FIX['london' if s > 50 and w > -10 else 'leeridge']
    def inside(el):
        g = [q for q in (el.get('geometry') or [{'lat': el.get('lat'), 'lon': el.get('lon')}]) if q and q.get('lat') is not None]
        if not g: return False
        la = sum(q['lat'] for q in g) / len(g); lo = sum(q['lon'] for q in g) / len(g)
        return s <= la < n and w <= lo < e
    r.fulfill(status=200, content_type='application/json', body=json.dumps({'elements': [el for el in src['elements'] if inside(el)]}))
def boot(pg, cls='Sorcerer'):
    pg.goto(URL); pg.wait_for_timeout(500)
    pg.fill('form.create input[name=name]', 'Ko'); pg.click(f'.class-card[data-id={cls}]', force=True)
    pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(400)
    pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;sheetOpen(false)")
    pg.wait_for_timeout(300)
    pg.evaluate("if (typeof HORDE_CONFIG !== 'undefined') HORDE_CONFIG.triggerRange = -1")
GIVE = """(([lvl, specs]) => {
  const sg = LCBattle.shadowState(); LCBattle.HORDE_CONFIG.shadow.gates.forEach(g => { sg.cleared[g] = 1; }); // no Shadow gate holding the test level back
  state.level = lvl; const out = [];
  for (const [slot, rarity, want, off] of specs) {
    const pool = LifeCraftEngine.GEAR.filter(g => g.class === state.className && g.slot === slot && g.kind !== 'rune').sort((a,b)=>a.level-b.level);
    const g = pool.filter(x => x.level <= want).pop() || pool[0];
    let s = 7 + out.length; const rng = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
    const r = LCBattle.rollGear(g.level + (off || 0), rng, { rarity });
    const uid = 'T' + slot + out.length;
    keepDrop({ type: 'GEAR', uniqueItemID: uid, baseItemID: g.id, name: g.name, slot: g.slot, kind: g.kind, img: g.img, rarity: r.rarity, ilvl: r.ilvl, itemLevel: r.ilvl, rolls: r.rolls, lines: r.lines });
    out.push(uid);
  }
  save(); return out;
})"""
def open_inv(pg):
    pg.evaluate("(()=>{const m=document.getElementById('modal'); if(m){ m.hidden=true; }})()")  # loot popup can cover the dock; loot stays frozen
    pg.evaluate("sheetOpen && sheetOpen(true)") if pg.evaluate("typeof sheetOpen==='function'") else None
    pg.evaluate("(()=>{const b=document.querySelector('[data-act=view][data-id=armory]'); if(b) b.click(); else { ui.view='armory'; render(); }})()")
    # plate-in uses fill-mode both, so a stalled entrance animation leaves opacity 0 and Playwright treats the inventory as hidden.
    pg.wait_for_selector('[data-gi-root]', state='attached', timeout=8000)
    pg.evaluate("(()=>{const v=document.getElementById('view'); if(v) v.classList.remove('enter');})()")
    pg.wait_for_selector('[data-gi-root]', timeout=8000); pg.wait_for_timeout(300)
def dismiss_loot_modal(pg):
    # 50 m auto-pickup can open the loot popup over later clicks. Harness only; loot stays frozen.
    pg.evaluate("(()=>{const m=document.getElementById('modal'); if(m){ m.hidden=true; }})()")
def center(pg, sel):
    r = pg.evaluate(f"(()=>{{const e=document.querySelector({json.dumps(sel)}); e.scrollIntoView({{block:'center'}}); const r=e.getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2]}})()")
    return r

with sync_playwright() as p:
    b = p.chromium.launch(args=['--renderer-process-limit=1', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-compositing'])
    # ---------------- Desktop: inventory ----------------
    c = b.new_context(viewport={'width': 1440, 'height': 900}, geolocation={'latitude': 53.5461, 'longitude': -113.4938}, permissions=['geolocation'])
    c.route('**/api/interpreter', realm_route); c.route('**/api/osm*', lambda r: r.abort())
    pg = c.new_page(); pg.on('pageerror', lambda e: ERR.append(str(e)))
    boot(pg)
    ok('scripts loaded', pg.evaluate("!!window.LCGear && !!window.LCQuestGuide"))
    # Chrome on Android delivers deviceorientationabsolute with absolute=false. A plain deviceorientation alpha is relative.
    pg.evaluate("geo.compass=null; geo.compassRaw=null; startHeading.bound=false; startHeading.listening=false; startHeading()")
    got = pg.evaluate("""() => {
      window.dispatchEvent(new DeviceOrientationEvent('deviceorientationabsolute', { alpha: 90, absolute: false }));
      const abs = geo.compass;
      window.dispatchEvent(new DeviceOrientationEvent('deviceorientation', { alpha: 10, absolute: false }));
      return { abs, afterRelative: geo.compass, listening: !!startHeading.listening };
    }""")
    ok('android absolute compass event sets a heading; a relative event does not replace it',
       got.get('listening') and got.get('abs') is not None and abs(got['abs'] - 270) < 1 and abs(got['afterRelative'] - got['abs']) < 1, got)
    sw = pg.context.request.get(URL + 'sw.js')
    sw_body = sw.text()
    ok('service worker script is served, caches static files, and leaves /api/ alone', sw.status == 200 and 'lifecraft-static' in sw_body and '/api/' in sw_body)
    idb = pg.evaluate("""async () => {
      const rec = { at: Date.now(), f: [{ t: 'r', k: 'path' }] };
      const put = await realmOsmPut('test-cell', rec);
      const got = await realmOsmGet('test-cell');
      return { put, n: got && got.f && got.f.length, k: got && got.f && got.f[0].k };
    }""")
    ok('map cells round-trip through IndexedDB', idb.get('put') is True and idb.get('n') == 1 and idb.get('k') == 'path', idb)
    ok('features.css injected lazily', pg.evaluate("!!document.getElementById('lc-features-css')"))
    # a level-30+ piece no longer needs a skill unlock
    lvl30 = pg.evaluate("""(()=>{const g=LifeCraftEngine.GEAR.find(x=>x.class===state.className&&x.level>=30&&x.kind!=='rune');
      const u={...state, level: 40, owned:[...(state.owned||[]), g.id], skills: []}; return [LifeCraftEngine.canWear(u,g), LifeCraftEngine.canWear({...u, level: 10}, g)]})()""")
    ok('level-30+ armour wearable without a skill unlock', lvl30[0] == '', lvl30)
    ok('level gate still applies', 'Level' in lvl30[1], lvl30)
    hp0 = pg.evaluate("playerMaxHp()"); gb0 = pg.evaluate("JSON.stringify(gearBonus(state))")
    uids = pg.evaluate(GIVE, [24, [['head', 'Rare', 20, 0], ['chest', 'Epic', 22, 0], ['hands', 'Uncommon', 18, 0], ['weapon', 'Legendary', 24, 0], ['feet', 'Common', 10, 0], ['relic', 'Rare', 20, 0],
                               ['chest', 'Common', 5, 0], ['head', 'Mythic', 24, 0], ['weapon', 'Common', 3, 0], ['hands', 'Epic', 30, 0]]])
    ok('drops landed as per-copy items', len(uids) == 10 and pg.evaluate(f"Object.keys(state.gearItems).length>=10"))
    worn_chest = pg.evaluate("state.gearEquip.chest")
    ok('weaker drop did not replace a better worn chest', worn_chest == uids[1], [worn_chest, uids])
    ok('gear HP applies outside battle (playerMaxHp)', pg.evaluate("playerMaxHp()") >= hp0 + pg.evaluate("gearBonus(state).hp") - 1 and pg.evaluate("gearBonus(state).hp") >= 0)
    ok('gearBonus grew with worn gear', pg.evaluate("JSON.stringify(gearBonus(state))") != gb0)
    pg.evaluate("(()=>{const m=document.getElementById('modal'); if(m){ m.hidden=true; }})()")  # auto-pickup popup can cover inventory; loot stays frozen
    open_inv(pg)
    ok('inventory replaces the armory view', pg.is_visible('.gi-doll') and pg.is_visible('.gi-grid[data-gi-bag]'))
    slots = pg.evaluate("[...document.querySelectorAll('.gi-doll .gi-slot')].map(s=>s.dataset.slot)")
    ok('paper doll has every slot', all(s in slots for s in ['head', 'necklace', 'chest', 'hands', 'weapon', 'relic', 'ring', 'feet', 'rune:0', 'rune:1', 'rune:2']), slots)
    ok('backpack shows rarity frames and item levels', pg.evaluate("document.querySelectorAll('.gi-cell[data-gi] .gi-frame').length>0 && [...document.querySelectorAll('.gi-cell[data-gi] .gi-ilvl')].every(x=>+x.textContent>0)"))
    ok('stats panel shows power and sources', pg.is_visible('[data-gi-power]') and pg.evaluate("document.querySelectorAll('.gi-stat').length>=5"))
    ok('old catalog folded away', pg.evaluate("!!document.querySelector('details.gi-catalog') && !document.querySelector('details.gi-catalog').open"))
    # hover tooltip with side-by-side compare
    key = pg.evaluate(f"'g:{uids[7]}'")  # Mythic head in the bag (or worn if it was an upgrade)
    bagkey = pg.evaluate("(()=>{const c=[...document.querySelectorAll('.gi-cell[data-gi]')].find(x=>!x.classList.contains('too-high')&&LCGear.find(x.dataset.gi)&&LCGear.find(x.dataset.gi).slot!=='rune'&&LCGear.wornIn(LCGear.find(x.dataset.gi).slot)); return c&&c.dataset.gi})()")
    ok('a backpack item has a worn counterpart to compare', bool(bagkey), bagkey)
    pg.evaluate("(()=>{const m=document.getElementById('modal'); if(m){ m.hidden=true; }})()")
    x, y = center(pg, f'.gi-cell[data-gi="{bagkey}"]'); pg.mouse.move(x, y); pg.wait_for_timeout(250)
    ok('hover opens the tooltip', pg.is_visible('#gi-tip'))
    ok('tooltip compares side by side', pg.evaluate("document.querySelectorAll('#gi-tip .gi-card').length===2"))
    ok('tooltip shows deltas', pg.evaluate("document.querySelectorAll('#gi-tip .gi-delta li.up, #gi-tip .gi-delta li.down').length>0"))
    shot(pg, 'feat-compare-tooltip.png')
    pg.mouse.move(5, 5); pg.wait_for_timeout(150)
    # double-click equips
    it = pg.evaluate(f"LCGear.find({json.dumps(bagkey)})")
    p0 = pg.evaluate("LCGear.effective(state).power"); d = pg.evaluate(f"LCGear.compare(LCGear.find({json.dumps(bagkey)})).diff.power")
    pg.evaluate("(()=>{const m=document.getElementById('modal'); if(m){ m.hidden=true; }})()")
    x, y = center(pg, f'.gi-cell[data-gi="{bagkey}"]'); pg.mouse.click(x, y); pg.mouse.click(x, y); pg.wait_for_timeout(300)
    ok('double-click equips', pg.evaluate(f"LCGear.find({json.dumps(bagkey)}).worn"), it['slot'])
    ok('power changes by the compared amount', abs(pg.evaluate("LCGear.effective(state).power") - (p0 + d)) <= 1, [p0, d])
    # Equip button in the pinned tooltip
    k2 = pg.evaluate("(()=>{const c=[...document.querySelectorAll('.gi-cell[data-gi]')].find(x=>!x.classList.contains('too-high')&&LCGear.find(x.dataset.gi).kind==='armor'); return c&&c.dataset.gi})()")
    pg.evaluate("(()=>{const m=document.getElementById('modal'); if(m){ m.hidden=true; }})()")
    x, y = center(pg, f'.gi-cell[data-gi="{k2}"]'); pg.mouse.click(x, y); pg.wait_for_timeout(450)
    ok('click pins the tooltip with an Equip button', pg.is_visible('#gi-tip [data-gi-equip]'))
    pg.click('#gi-tip [data-gi-equip]'); pg.wait_for_timeout(300)
    ok('Equip button wears the piece', pg.evaluate(f"LCGear.find({json.dumps(k2)}).worn"))
    # drag and drop onto the doll
    print('  bag:', pg.evaluate("JSON.stringify(LCGear.items().filter(i=>!i.worn).map(i=>[i.key,i.slot,i.req,i.tooHigh]))"))
    k3 = pg.evaluate("(()=>{const w=LCGear.wornIn('weapon'); LCGear.takeOff('weapon'); return w.key})()"); pg.wait_for_timeout(250)
    ok('take-off puts the piece back in the backpack', pg.evaluate(f"!!document.querySelector('.gi-cell[data-gi=\"{k3}\"]')"))
    slot3 = pg.evaluate(f"LCGear.find({json.dumps(k3)}).slot")
    pg.evaluate("document.querySelector('.gi-doll').scrollIntoView({block:'start'})"); pg.wait_for_timeout(100)
    rect = lambda sel: pg.evaluate(f"(()=>{{const r=document.querySelector({json.dumps(sel)}).getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}})()")
    tx, ty = rect(f'.gi-slot[data-slot="{slot3}"]'); x, y = rect(f'.gi-cell[data-gi="{k3}"]')
    pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + 20, y + 5, steps=3); pg.mouse.move((x + tx) / 2, (y + ty) / 2, steps=4); pg.wait_for_timeout(300)
    tx, ty = rect(f'.gi-slot[data-slot="{slot3}"]')  # the sheet may have auto-scrolled while dragging (cell near an edge): aim where the slot is now
    pg.mouse.move(tx, ty, steps=6); pg.wait_for_timeout(200); pg.mouse.move(tx + 1, ty + 1)
    ok('drag highlights the fitting slot', pg.evaluate(f"document.querySelector('.gi-slot[data-slot=\"{slot3}\"]').classList.contains('gi-over')"))
    pg.mouse.up(); pg.wait_for_timeout(300)
    ok('drag onto the doll equips', pg.evaluate(f"LCGear.find({json.dumps(k3)}).worn"), slot3)
    # double-click a worn slot takes it off
    x, y = center(pg, '.gi-slot[data-slot="feet"]')
    had = pg.evaluate("!!LCGear.wornIn('feet')"); pg.mouse.click(x, y); pg.mouse.click(x, y); pg.wait_for_timeout(300)
    ok('double-click a worn slot takes it off', had and not pg.evaluate("LCGear.wornIn('feet')"))
    # too-high piece cannot be worn
    hi = pg.evaluate("""(()=>{const g=LifeCraftEngine.GEAR.find(x=>x.class===state.className&&x.slot==='head'&&x.level>state.level+5);
      keepDrop({type:'GEAR',uniqueItemID:'THI',baseItemID:g.id,name:g.name,slot:g.slot,kind:g.kind,img:g.img,rarity:'Rare',ilvl:g.level,rolls:[],lines:[]}); save(); render(); return LCGear.find('g:THI')})()""")
    ok('above-level drop stays in the backpack marked too-high', hi and hi.get('tooHigh') and not hi.get('worn'))
    pg.evaluate("LCGear.equipKey('g:THI')"); ok('above-level piece refuses to equip', not pg.evaluate("LCGear.find('g:THI').worn"))
    pg.evaluate("render()"); pg.wait_for_timeout(300)
    # battle uses the same numbers
    ok('battle start uses gearBonus', pg.evaluate("(()=>{const g=gearBonus(state); return g.atk>0 || g.def>0})()"))
    pg.evaluate("window.scrollTo(0,0); document.querySelector('.gi-doll-panel').scrollIntoView({block:'start'})"); pg.wait_for_timeout(200)
    shot(pg, 'feat-inventory.png')
    pg.evaluate("document.querySelector('.gi-doll-panel').scrollIntoView({block:'start'})")
    if SHOTS: pg.locator('.gi-doll-panel').screenshot(path=os.path.join(SHOTS, 'feat-paperdoll.png'))
    c.close()

    # ---------------- Desktop: quest guidance in third person ----------------
    c = b.new_context(viewport={'width': 1440, 'height': 900}, geolocation={'latitude': 53.5461, 'longitude': -113.4938}, permissions=['geolocation'])
    c.route('**/api/interpreter', realm_route); c.route('**/api/osm*', lambda r: r.abort())
    pg = c.new_page(); pg.on('pageerror', lambda e: ERR.append(str(e)))
    boot(pg)
    pg.evaluate("""(()=>{ const mk=(id,pillar,type,title)=>({id,pillar,type,title,text:'t',xp:20,coins:5,status:'active'});
      state.quests = state.quests.filter(q=>q.status!=='active');
      state.quests.unshift(mk('qa','Body','Daily','Walk the river path'), mk('qb','Mind','Weekly','Read two chapters'), mk('qc','Connect','Main','Call an old friend'), mk('qd','Skills','Personal','Sketch a doorway'));
      save(); render(); })()""")
    pg.wait_for_timeout(1500)
    pg.evaluate("LCQuestGuide.frame(true)")
    spots = pg.evaluate("state.quests.filter(q=>q.status==='active').map(q=>[q.id,q.type,q.spot&&meters(stand(),q.spot)])")
    ok('every active quest has its own map spot', all(s[2] is not None for s in spots), spots)
    dd = {s[0]: s[2] for s in spots}
    ok('spots placed by distance (Daily near, Main far)', dd['qa'] < 450 and dd['qc'] > 500, dd)
    ok('spots are distinct', len({round(v) for v in dd.values()}) == 4, dd)
    ok('minimap present', pg.is_visible('.qg-mini'))
    ok('tracker lists all quests', pg.evaluate("document.querySelectorAll('.qg-tracker li').length") == 4)
    pg.evaluate("setZoom(18)")
    try: pg.wait_for_function("geo.third", timeout=30000, polling=200)
    except Exception as e: ok('third person reached', False, str(e)[:80])
    pg.wait_for_timeout(1500)
    pg.evaluate("LCQuestGuide.track('qa'); geo.manualBearing = bearingTo(stand(), state.quests.find(q=>q.id==='qa').spot); geoKick()")
    pg.wait_for_timeout(2500); pg.evaluate("applyCamera()")  # GL mode keeps geo.raf busy, so wait on the result instead
    try: pg.wait_for_function("(()=>{LCQuestGuide.frame(true); const b=LCQuestGuide._.beacons.get('qa'); return b && b.beacon.style.display!=='none'})()", timeout=30000, polling=300)
    except Exception: pass
    vis = pg.evaluate("""(()=>{const b=LCQuestGuide._.beacons.get('qa'); return {beacon: b.beacon.style.display!=='none', on: b.beacon.classList.contains('on'), edge: b.edge.style.display}})()""")
    ok('tracked quest beacon stands on screen ahead of the player', vis['beacon'] and vis['on'], vis)
    edges = pg.evaluate("[...LCQuestGuide._.beacons.values()].filter(b=>b.edge.style.display!=='none').length")
    ok('off-screen quests show edge arrows', edges >= 1, edges)
    ok('edge arrows show distance', pg.evaluate("[...document.querySelectorAll('.qg-edge em')].some(e=>/\\d+ (m|km)/.test(e.textContent))"))
    trail = pg.evaluate("(()=>{const cv=document.querySelector('.qg-trail'),g=cv.getContext('2d'),d=g.getImageData(0,0,cv.width,cv.height).data;let n=0;for(let i=3;i<d.length;i+=16)if(d[i]>0)n++;return n})()")
    ok('ground trail drawn to the tracked quest', trail > 50, trail)
    ok('trail follows roads when streets are loaded', pg.evaluate("!!(LCQuestGuide._.path && (LCQuestGuide._.path.roads || LCQuestGuide.graph().nodes.length===0))"))
    shot(pg, 'feat-quest-third.png', until='.qg-tracker')
    dismiss_loot_modal(pg)
    pg.click('.qg-tracker li[data-q="qc"] [data-qg-track]'); pg.wait_for_timeout(300)
    ok('tracker switches the tracked quest', pg.evaluate("state.qgTracked") == 'qc' and pg.evaluate("document.querySelector('.qg-tracker li.on').dataset.q") == 'qc')
    ok('switched quest beacon/edge highlighted', pg.evaluate("LCQuestGuide._.beacons.get('qc').edge.classList.contains('on')||LCQuestGuide._.beacons.get('qc').beacon.classList.contains('on')"))
    # reach the mark
    pg.evaluate("(()=>{const q=state.quests.find(q=>q.id==='qa'); geo.pos={lat:q.spot.lat,lng:q.spot.lng}; geo.lat=q.spot.lat; geo.lng=q.spot.lng; geo.target=null; LCQuestGuide.frame(true)})()")
    pg.wait_for_timeout(300)
    ok('reaching the mark updates the quest marker', pg.evaluate("!!state.quests.find(q=>q.id==='qa').spot.reached"))
    # completion removes the marker
    pg.evaluate("(()=>{state.quests.find(q=>q.id==='qb').status='done'; save(); render(); LCQuestGuide.frame(true)})()"); pg.wait_for_timeout(200)
    ok('completed quest marker removed', pg.evaluate("!LCQuestGuide._.beacons.has('qb') && !document.querySelector('.qg-tracker li[data-q=qb]')"))
    pg.evaluate("setZoom(16)"); pg.wait_for_timeout(2500)
    ok('markers also on the flat zoomed map', pg.evaluate("[...LCQuestGuide._.beacons.values()].some(b=>b.beacon.style.display!=='none'||b.edge.style.display!=='none')"))
    shot(pg, 'feat-quest-map.png', until='.qg-tracker')
    c.close()

    # ---------------- Phone ----------------
    c = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, geolocation={'latitude': 53.5461, 'longitude': -113.4938}, permissions=['geolocation'])
    c.route('**/api/interpreter', realm_route); c.route('**/api/osm*', lambda r: r.abort())
    pg = c.new_page(); pg.on('pageerror', lambda e: ERR.append(str(e)))
    boot(pg)
    pg.evaluate("""(()=>{ const mk=(id,pillar,type,title)=>({id,pillar,type,title,text:'t',xp:20,coins:5,status:'active'});
      state.quests = state.quests.filter(q=>q.status!=='active'); state.quests.unshift(mk('pa','Body','Daily','Walk the river path'), mk('pb','Connect','Main','Call an old friend')); save(); render(); })()""")
    pg.wait_for_timeout(1200); pg.evaluate("setZoom(18)")
    try: pg.wait_for_function("geo.third", timeout=30000, polling=200)
    except Exception: pass
    pg.wait_for_timeout(1500)
    pg.evaluate("LCQuestGuide.track('pa'); geo.manualBearing = bearingTo(stand(), state.quests.find(q=>q.id==='pa').spot); geoKick()"); pg.wait_for_timeout(2500); pg.evaluate("applyCamera()")
    try: pg.wait_for_function("(()=>{LCQuestGuide.frame(true); const b=LCQuestGuide._.beacons.get('pa'); return b && b.beacon.style.display!=='none'})()", timeout=30000, polling=300)
    except Exception: pass
    ok('phone: minimap + tracker visible', pg.is_visible('.qg-mini') and pg.is_visible('.qg-tracker'))
    pinfo = pg.evaluate("(()=>{const b=LCQuestGuide._.beacons.get('pa'); return {third:geo.third, beacon:b&&b.beacon.style.display, edge:b&&b.edge.style.display, t:b&&b.beacon.style.transform}})()")
    ok('phone: tracked quest beacon visible', pinfo.get('beacon') not in (None, 'none'), pinfo)
    shot(pg, 'feat-quest-third-phone.png', until='.qg-tracker')
    pg.evaluate("setZoom(16)"); pg.wait_for_timeout(1500)
    uids = pg.evaluate(GIVE, [24, [['head', 'Rare', 20, 0], ['chest', 'Epic', 22, 0], ['weapon', 'Legendary', 24, 0], ['head', 'Mythic', 24, 0], ['chest', 'Common', 5, 0], ['hands', 'Rare', 20, 0]]])
    open_inv(pg)
    bagkey = pg.evaluate("(()=>{const c=[...document.querySelectorAll('.gi-cell[data-gi]')].find(x=>!x.classList.contains('too-high')&&LCGear.find(x.dataset.gi).kind==='armor'&&LCGear.wornIn(LCGear.find(x.dataset.gi).slot)); return c&&c.dataset.gi})()")
    pg.evaluate("window.__ev=[]; ['pointerdown','pointerup','pointercancel','click'].forEach(t=>document.addEventListener(t,e=>{if(window.__ev.length<30) window.__ev.push(t+':'+(e.pointerType||'')+':'+Math.round(e.timeStamp)+':'+String(e.target.className||e.target.id||e.target.tagName).slice(0,24))},true))")
    dismiss_loot_modal(pg)
    pg.locator(f'.gi-cell[data-gi="{bagkey}"]').tap(); pg.wait_for_timeout(450)
    ok('phone: tap opens the item sheet', pg.evaluate("document.getElementById('gi-tip').classList.contains('sheet') && !document.getElementById('gi-tip').hidden"),
       pg.evaluate("JSON.stringify({key:" + json.dumps(bagkey) + ", ev:window.__ev, tip:(t=>t&&[t.hidden,t.className])(document.getElementById('gi-tip')), drag:document.body.classList.contains('gi-dragging'), mq:matchMedia('(max-width: 980px)').matches})"))
    shot(pg, 'feat-compare-tooltip-phone.png')
    dismiss_loot_modal(pg)
    pg.locator('#gi-tip [data-gi-equip]').tap(); pg.wait_for_timeout(300)
    ok('phone: Equip in the sheet wears it', pg.evaluate(f"LCGear.find({json.dumps(bagkey)}).worn"))
    pg.evaluate("document.querySelector('.gi-doll-panel').scrollIntoView({block:'start'})"); pg.wait_for_timeout(200)
    shot(pg, 'feat-inventory-phone.png')
    c.close(); b.close()

ok('no page errors', not ERR, ERR[:5])
print(f"\n{'ALL PASS' if not FAIL else str(len(FAIL)) + ' FAILED: ' + ', '.join(FAIL)}")
sys.exit(1 if FAIL else 0)
