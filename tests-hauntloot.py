# Haunts: Playwright checks for hauntloot.js (tasbot haunt rewards; Map Bot owns haunts.js rendering). Uses BASE_URL if set; otherwise serves this folder on a free port.
import os, sys, threading, functools, http.server, socketserver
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
FIRE="((d)=>window.dispatchEvent(new CustomEvent('%s',{detail:d})))"
with sync_playwright() as p:
  b=p.chromium.launch()
  for vp in [{'width':1366,'height':900},{'width':390,'height':844}]:
    tag=f"[{vp['width']}]"
    c=b.new_context(viewport=vp)
    c.route('**/api/osm*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"f":[]}'))
    c.route('**/api/interpreter', lambda r: r.fulfill(status=200, content_type='application/json', body='{"elements":[]}'))
    c.add_init_script("window.__scare=[]; Object.defineProperty(window,'LifeCraftMap',{configurable:true,get(){return this.__lcm},set(v){if(v&&!v.__stubbed){let inner=v.setScareLevel;const f=(n)=>{window.__scare.push(n);try{return inner&&inner(n)}catch(e){}};Object.defineProperty(v,'setScareLevel',{configurable:true,enumerable:true,get(){return f},set(x){if(x!==f)inner=x}});Object.defineProperty(v,'__stubbed',{value:1})}this.__lcm=v}});")
    pg=c.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.on('console',lambda m: m.type=='error' and 'Failed to load resource' not in m.text and errs.append(m.text))
    pg.goto(f'{BASE}/?dev=0'); pg.wait_for_timeout(500)
    pg.fill('form.create input[name=name]','Tess'); pg.click('.class-card[data-id=Sorcerer]',force=True); pg.click('form.create button[type=submit]',force=True); pg.wait_for_timeout(800)
    pg.evaluate("state.toured=true; state.level=12; document.getElementById('modal').hidden=true; save()")
    ok(tag+' hauntloot.js loaded', pg.evaluate("!!window.LCHaunts"))
    ok(tag+' scare level applied on load (default Medium=2)', pg.evaluate("window.__scare.length>0 && window.__scare[window.__scare.length-1]===2"), pg.evaluate("window.__scare"))
    cnt="(state.inventory||[]).length+(state.trinkets||[]).length+(state.questItems||[]).length+(state.quests||[]).length+(state.owned||[]).length"
    n0=pg.evaluate(cnt)
    pg.evaluate((FIRE%'lifecraft:haunt')+"({id:'h-mimic-1',type:'mimic chest',lootable:true,pos:{lat:53.5,lng:-113.4}})")
    pg.evaluate((FIRE%'lifecraft:hauntclaimed')+"({id:'h-mimic-1',type:'mimic chest'})")
    last=pg.evaluate("LCHaunts.last")
    n1=pg.evaluate(cnt)
    ok(tag+' lootable haunt grants loot (lootable remembered from haunt event)', last and last['lootable'] and last['drop'] and n1>n0, (n0,n1,last and last['drop'] and last['drop'].get('name')))
    ok(tag+' loot ilvl at or below player level', last['drop'].get('ilvl',99)<=12 and (last['drop'].get('level') or 0)<=12, (last['drop'].get('ilvl'),last['drop'].get('level')))
    ok(tag+' themed toast shown', pg.evaluate("!document.getElementById('toast').hidden && /mimic/i.test(document.getElementById('toast').textContent)"), pg.evaluate("document.getElementById('toast').textContent"))
    pg.evaluate((FIRE%'lifecraft:hauntclaimed')+"({id:'h-mimic-1',type:'mimic chest',lootable:true})")
    ok(tag+' duplicate claim ignored', pg.evaluate(cnt)==n1 and pg.evaluate("LCHaunts.log[LCHaunts.log.length-1].dup===true"))
    pg.evaluate((FIRE%'lifecraft:haunt')+"({id:'h-rider-1',type:'ghost rider',lootable:false})")
    pg.evaluate((FIRE%'lifecraft:hauntclaimed')+"({id:'h-rider-1',type:'ghost rider'})")
    ok(tag+' non-lootable haunt gives nothing', pg.evaluate(cnt)==n1 and pg.evaluate("LCHaunts.last.drop===null && /rider/i.test(document.getElementById('toast').textContent)"))
    pg.evaluate((FIRE%'lifecraft:hauntclaimed')+"({id:'h-wisp-9',type:'wisp trail',lootable:true})")
    ok(tag+' lootable flag on the claim also works', pg.evaluate("!!LCHaunts.last.drop"))
    lv=pg.evaluate("""(()=>{let ok=true;for(let i=0;i<40;i++){const d=LCHaunts.loot('cursed lantern');if(d&&((d.ilvl||0)>state.level||(d.level||0)>state.level))ok=false}return ok})()""")
    ok(tag+' 40 haunt rolls all at or below player level', lv)
    rg=pg.evaluate("""(()=>{const had=LCBattle.rollGear;LCBattle.rollGear=(L)=>({ilvl:L+10,rarity:'Rare',rolls:[{k:'atk',v:5}],lines:['+5% Attack']});let ok=true,any=false;
      for(let i=0;i<20;i++){const d=LCHaunts.loot('mimic chest');if(d&&d.randomized){any=true;if(d.ilvl>state.level)ok=false}}if(had)LCBattle.rollGear=had;else delete LCBattle.rollGear;return ok&&any})()""")
    ok(tag+' battle.js rollGear used when present, ilvl clamped to player level', rg)
    # reload: claims survive
    pg.reload(); pg.wait_for_timeout(1200)
    n2=pg.evaluate(cnt)
    pg.evaluate((FIRE%'lifecraft:hauntclaimed')+"({id:'h-mimic-1',type:'mimic chest',lootable:true})")
    ok(tag+' claim survives reload', pg.evaluate(cnt)==n2 and pg.evaluate("!!state.hauntsClaimed['h-mimic-1']"))
    # Scares setting in the Satchel
    pg.evaluate("document.getElementById('modal').hidden=true; openSatchel()"); pg.wait_for_timeout(200)
    ok(tag+' Scares control in the Satchel (default Medium)', pg.evaluate("document.querySelector('[data-scares]') && document.querySelector('[data-scares]').value==='2'"))
    pg.select_option('[data-scares]','0'); pg.wait_for_timeout(100)
    ok(tag+' choosing Off calls setScareLevel(0) and persists', pg.evaluate("window.__scare[window.__scare.length-1]===0 && localStorage.getItem('lifecraft.scares')==='0'"))
    pg.select_option('[data-scares]','3'); pg.wait_for_timeout(100)
    pg.reload(); pg.wait_for_timeout(1500)
    ok(tag+' setting applied on load after reload (High=3)', pg.evaluate("window.__scare[window.__scare.length-1]===3 && LCHaunts.scareLevel()===3"), pg.evaluate("window.__scare"))
    pg.evaluate("document.getElementById('modal').hidden=true; openSatchel()"); pg.wait_for_timeout(200)
    ok(tag+' Satchel shows the saved level', pg.evaluate("document.querySelector('[data-scares]').value==='3'"))
    c.close()
  ok('no console/page errors', not errs, errs[:5])
  b.close()
if srv: srv.shutdown()
print('SUMMARY', sum(res), '/', len(res)); sys.exit(0 if all(res) else 1)
