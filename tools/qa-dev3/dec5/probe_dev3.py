"""Taskbot QA nov19: health regen, spawn placement and sound gating on a deployed host (default dev3).
Pixel 7 emulation, GPS = Lee Ridge Road, Mill Woods (53.46739, -113.44159). Writes JSON to stdout/--out and JPEGs to --shots.
Usage: python3 probe_dev3.py [url] --part health|spawns|sound [--out f.json] [--shots dir]"""
import json, sys, time, re
from playwright.sync_api import sync_playwright
a = sys.argv[1:]; URL = (a[0] if a and not a[0].startswith('--') else 'https://dev3.lifecraft.world/').rstrip('/') + '/'
opt = lambda k, d: a[a.index(k) + 1] if k in a else d
PART = opt('--part', 'health'); OUT = opt('--out', ''); SHOTS = opt('--shots', '/tmp')
LAT, LNG = 53.46739, -113.44159
STUB = """(()=>{window.__aud=[];window.__osc=0;const RA=window.Audio;class FA{constructor(s){this.src=s||'';this.volume=1;this.loop=false;this.paused=true;this.currentTime=0;this.preload=''}
play(){this.paused=false;window.__aud.push({src:String(this.src).split('?')[0].split('/').slice(-2).join('/'),loop:this.loop,t:Math.round(performance.now())});return Promise.resolve()}pause(){this.paused=true}cloneNode(){return new FA(this.src)}addEventListener(){}}
window.Audio=FA;const AC=window.AudioContext;if(AC){const o=AC.prototype.createOscillator;AC.prototype.createOscillator=function(){window.__osc++;return o.call(this)}}})()"""
def main(p):
    dev = dict(p.devices['Pixel 7']); dev.pop('default_browser_type', None)
    b = p.chromium.launch(args=['--renderer-process-limit=1', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    c = b.new_context(**dev, geolocation={'latitude': LAT, 'longitude': LNG, 'accuracy': 5}, permissions=['geolocation'])
    errs = []
    def page():
        pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.set_default_timeout(30000); return pg
    def create(pg, q='?intro=0'):
        pg.goto(URL + q); pg.wait_for_timeout(1500)
        pg.fill('form.create input[name=name]', 'Ko'); pg.click('.class-card[data-id=Sorcerer]', force=True)
        pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(800)
    R = {'url': URL, 'part': PART, 'build': None}
    if PART == 'health':
        pg = page(); create(pg)
        R['build'] = pg.evaluate("(document.querySelector('script[src*=\"app.js\"]')||{}).src")
        R['fresh'] = pg.evaluate("({level:state.level, skills:(state.skills||[]).length, hp:state.hp, playerHp:LCBattle.playerHp(), max:LCBattle.playerMaxHp(), cfg:{base:HORDE_CONFIG.youHpBase,perLvl:HORDE_CONFIG.youHpPerLvl,perSkill:HORDE_CONFIG.youHpPerSkill,every:HORDE_CONFIG.regenEveryMs,amt:HORDE_CONFIG.regenAmount,restAfter:HORDE_CONFIG.restAfterMs,restPerMin:HORDE_CONFIG.restRegenPerMin}})")
        pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;render()"); pg.wait_for_timeout(500)
        R['chip_fresh'] = pg.evaluate("(document.getElementById('lc-satchel')||{}).textContent||null")
        pg.screenshot(path=f'{SHOTS}/health-fresh.jpg', type='jpeg', quality=60, scale='css')
        # drop to 40 HP, stand still, sample every second for 110 s (rest bonus starts 60 s after the last move)
        pg.evaluate("LCBattle.rest.since=Date.now(); LCBattle.rest.last=null; state.hp=40; save(); window.__t0=Date.now()")
        S = []
        for i in range(111):
            S.append(pg.evaluate("[Math.round((Date.now()-__t0)/100)/10, state.hp, LCBattle.isResting()]")); pg.wait_for_timeout(1000)
            if i == 30: pg.screenshot(path=f'{SHOTS}/health-30s.jpg', type='jpeg', quality=60, scale='css')
        R['samples'] = S
        def at(t): return next(s[1] for s in S if s[0] >= t)
        R['gain_0_30s'] = at(30) - 40; R['gain_0_57s'] = at(57) - 40; R['gain_60_110s'] = S[-1][1] - at(60)
        R['first_rest_s'] = next((s[0] for s in S if s[2]), None)
        # in battle: no regen
        R['chip_end'] = pg.evaluate("(document.getElementById('lc-satchel')||{}).textContent||null")
    elif PART == 'spawns':
        pg = page(); create(pg)
        pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;HORDE_CONFIG.triggerRange=-1;render()")
        t0 = time.time()
        while time.time() - t0 < 120 and not pg.evaluate("!!(window.LifeCraftMap&&LifeCraftMap.dataReady)"): pg.wait_for_timeout(1000)
        R['dataReady_s'] = round(time.time() - t0, 1); pg.wait_for_timeout(6000)
        R['cov'] = pg.evaluate("(({need,real,synthetic,loading})=>({need,real,synthetic,loading}))(LifeCraftMap.coverage())")
        CLS = """(p)=>{const M=LifeCraftMap;const rd=M.nearestRoad(p.lat,p.lng,300,{foot:true});const lane=M.nearestRoad(p.lat,p.lng,8,{lanes:true});
          return {lat:+p.lat.toFixed(6),lng:+p.lng.toFixed(6),walk:M.isWalkable(p.lat,p.lng),blocked:M.blockedBy?M.blockedBy(p.lat,p.lng):null,road_m:rd?rd.meters:null,road_kind:rd?rd.kind:null,road:rd?rd.name:null,lane:!!lane}}"""
        R['live'] = pg.evaluate(f"(()=>{{const C={CLS};const me=stand();return [...FIELD.hordes.filter(h=>h.spawn).map(h=>({{type:'horde',id:h.id,d:Math.round(meters(me,h)),...C(h)}})),...FIELD.caches.filter(x=>x.spawn).map(x=>({{type:x.loot?'cache':'chest',id:x.id,d:Math.round(meters(me,x)),...C(x)}}))]}})()")
        R['planned'] = pg.evaluate(f"(()=>{{const C={CLS};const S=LifeCraftSpawns,W=S.window(),out=[];let nulls=0;for(let w=W;w<W+12;w++)for(const cell of S.cellsAround(stand())){{const pl=S.planCell(cell,w);if(!pl){{nulls++;continue}}for(const s of pl)out.push({{w:w-W,type:s.type,...C(s)}})}}return {{nulls,pts:out}}}})()")
        R['me'] = pg.evaluate("stand()")
        pg.screenshot(path=f'{SHOTS}/spawns-flat.jpg', type='jpeg', quality=60, scale='css')
        try:
            pg.evaluate("geo.target=null;setZoom(18)"); pg.wait_for_timeout(9000); pg.screenshot(path=f'{SHOTS}/spawns-3d.jpg', type='jpeg', quality=60, scale='css')
        except Exception as e: R['shot3d_err'] = str(e)[:120]
    elif PART == 'spawns2':
        # timeline: live spawns + the load status of the z15 cell each one sits in, every ~15 s until dataReady (max 300 s)
        pg = page(); create(pg)
        pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;HORDE_CONFIG.triggerRange=-1;render()")
        SNAP = """(()=>{const M=LifeCraftMap,me=stand();const st=(p)=>{const k=realmCellOf(p.lat,p.lng).join('/');const c=realm.cells.get(k);return {cell:k,status:c?(c.synthetic?'synthetic':c.status):'none'}};
          const all=[...FIELD.hordes.filter(h=>h.spawn).map(h=>({type:'horde',...h})),...FIELD.caches.filter(x=>x.spawn).map(x=>({type:x.loot?'cache':'chest',...x}))];
          return {t:Math.round(performance.now()/1000),ready:!!M.dataReady,cov:(({need,real,synthetic,loading})=>({need,real,synthetic,loading}))(M.coverage()),src:realm.source||null,warming:!!realm.warming,
            pts:all.map(p=>({type:p.type,id:p.id,lat:+p.lat.toFixed(6),lng:+p.lng.toFixed(6),d:Math.round(meters(me,p)),walk:M.isWalkable(p.lat,p.lng),...st(p)}))}})()"""
        R['snaps'] = []; t0 = time.time()
        while time.time() - t0 < 300:
            sn = pg.evaluate(SNAP); R['snaps'].append(sn)
            if len(R['snaps']) == 1: pg.screenshot(path=f'{SHOTS}/spawns-early.jpg', type='jpeg', quality=60, scale='css')
            if sn['ready']: break
            pg.wait_for_timeout(15000)
        pg.wait_for_timeout(5000); R['snaps'].append(pg.evaluate(SNAP)); R['ready_s'] = round(time.time() - t0, 1)
        pg.screenshot(path=f'{SHOTS}/spawns-late.jpg', type='jpeg', quality=60, scale='css')
    elif PART == 'sound':
        c.add_init_script(STUB)
        # 1) brand-new visitor, intro on (?intro=1 is the automated-browser hook; real browsers get it on every visit)
        pg = page(); pg.goto(URL + '?intro=1'); pg.wait_for_timeout(2500)
        R['intro_new'] = pg.evaluate("(()=>{const v=document.querySelector('#intro video');const b=document.querySelector('#intro .intro-begin');return v?{muted:v.muted,volume:v.volume,paused:v.paused,state:document.getElementById('intro').dataset.state||null,begin:b&&!b.hidden?b.innerText.replace(/\\n/g,' / '):null}:null})()")
        pg.screenshot(path=f'{SHOTS}/sound-intro-new.jpg', type='jpeg', quality=60, scale='css')
        pg.close()
        # 2) returning player, sound OFF in Options, intro again
        pg = page(); create(pg); pg.evaluate("state.toured=true;state.sound=false;save()")
        pg.goto(URL + '?intro=1'); pg.wait_for_timeout(2500)
        R['intro_sound_off'] = pg.evaluate("(()=>{const v=document.querySelector('#intro video');const b=document.querySelector('#intro .intro-begin');return v?{muted:v.muted,volume:v.volume,state:document.getElementById('intro').dataset.state||null,begin:b&&!b.hidden?b.innerText.replace(/\\n/g,' / '):null,stateSound:state.sound}:null})()")
        try:
            pg.click('#intro .intro-begin', timeout=3000); pg.wait_for_timeout(1200)
            R['intro_sound_off_after_tap'] = pg.evaluate("(()=>{const v=document.querySelector('#intro video');return v?{muted:v.muted,volume:v.volume,paused:v.paused,state:document.getElementById('intro').dataset.state||null}:null})()")
        except Exception as e: R['intro_tap_err'] = str(e)[:100]
        pg.screenshot(path=f'{SHOTS}/sound-intro-sound-off.jpg', type='jpeg', quality=60, scale='css')
        pg.close()
        # 3) sound ON, no intro: nothing before a gesture, hub music after one
        pg = page(); pg.goto(URL + '?intro=0'); pg.wait_for_timeout(1500)
        pg.evaluate("state.sound=true;save();LifeCraftSound.refresh();LifeCraftSound.play('quest-complete')"); pg.wait_for_timeout(300)
        R['before_gesture'] = pg.evaluate("({aud:__aud.slice(),unlocked:LifeCraftSound._state().unlocked,wanted:LifeCraftSound._state().wanted})")
        pg.touchscreen.tap(200, 700); pg.wait_for_timeout(600)
        R['after_gesture'] = pg.evaluate("({aud:__aud.slice(),st:LifeCraftSound._state()})")
        # 4) turn sound off through the real Options toggle
        pg.evaluate("document.getElementById('modal').hidden=true;ui.view='options';sheetOpen&&sheetOpen(true);render()"); pg.wait_for_timeout(500)
        box = pg.query_selector("[data-act=pref][data-id=sound]")
        R['toggle_found'] = bool(box); R['toggle_checked_before'] = box.is_checked() if box else None
        pg.screenshot(path=f'{SHOTS}/sound-options-on.jpg', type='jpeg', quality=60, scale='css')
        if box: box.scroll_into_view_if_needed(); pg.wait_for_timeout(300); pg.screenshot(path=f'{SHOTS}/sound-options-on.jpg', type='jpeg', quality=60, scale='css'); box.evaluate('e=>e.click()'); pg.wait_for_timeout(1500)
        R['after_off'] = pg.evaluate("({sound:state.sound, saved:JSON.parse(localStorage.getItem('lifecraft.v1.sanctum')||'{}').sound, st:LifeCraftSound._state(), musicPaused: __aud.length? null:null})")
        pg.screenshot(path=f'{SHOTS}/sound-options-off.jpg', type='jpeg', quality=60, scale='css')
        pg.evaluate("__aud.length=0;__osc=0")
        # fire every sound path we can reach with sound off
        pg.evaluate("""(()=>{const L=LifeCraftSound;L.events.forEach(e=>L.play(e));L.music('hub');L.music('combat');try{LCBattle.SFX.play('attack');LCBattle.SFX.play('victory');LCBattle.SFX.play('crit')}catch(e){};
          try{typeof chime==='function'&&chime()}catch(e){};try{typeof fanfare==='function'&&fanfare('win')}catch(e){};try{typeof tone==='function'&&tone('loot')}catch(e){};
          try{localStorage.setItem('lifecraft.scares','3');L.play('stalker-sting')}catch(e){}})()"""); pg.wait_for_timeout(800)
        R['while_off'] = pg.evaluate("({aud:__aud.slice(),osc:__osc})")
        # 5) persistence across reload, and nothing after a gesture
        pg.reload(); pg.wait_for_timeout(1500); pg.evaluate("__aud.length=0"); pg.touchscreen.tap(200, 700); pg.wait_for_timeout(800)
        R['reload_off'] = pg.evaluate("({sound:state.sound, aud:__aud.slice(), st:LifeCraftSound._state()})")
        # 6) back on
        pg.evaluate("ui.view='options';render()"); pg.wait_for_timeout(300)
        bx = pg.query_selector("[data-act=pref][data-id=sound]")
        if bx: bx.evaluate('e=>e.click()'); pg.wait_for_timeout(1000)
        R['back_on'] = pg.evaluate("({sound:state.sound, aud:__aud.slice(), st:LifeCraftSound._state()})")
        R['defaults'] = pg.evaluate("({sfxMuteKey:localStorage.getItem('lifecraft.sfx.mute'), vibrate:localStorage.getItem('lifecraft.vibrate')})")
    R['errors'] = errs[:10]; b.close(); return R
w = 0
while int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read()).group(1)) / 2**20 < 4 and w < 1200: time.sleep(15); w += 15
with sync_playwright() as p: R = main(p)
s = json.dumps(R, indent=1, default=str); print(s[:20000])
if OUT: open(OUT, 'w').write(s)
