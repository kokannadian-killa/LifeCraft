import json
from lc_testpaths import SHOTS
from playwright.sync_api import sync_playwright
import os; U=os.environ.get('LC_URL','http://localhost:8765/').rstrip('/')+'/'  # serve this folder, or LC_URL=https://dev3.lifecraft.world/
S=SHOTS; R=[]; errs=[]
def ok(n,c,i=''): R.append(bool(c)); print(('PASS ' if c else 'FAIL ')+n, i)
SIZES=[(360,640,True),(390,844,True),(1280,720,False)]
POPS=[
 ('create', "openCreate()"),
 ('tour', "openTour(0)"),
 ('forge', "openForge()"),
 ('seal', "openSeal(state.quests.find(q=>q.status==='active').id)"),
 ('sensor', "askSensor('place',()=>{})"),
 ('place-seal', "openPlaceSeal(placeLens()[0].id)"),
 ('cache-sealed', "record(state.quests.find(q=>q.status==='active').id)"),
 ('cache-reveal', "record(state.quests.find(q=>q.status==='active').id); reveal()"),
 ('reset', "document.querySelector('[data-act=new-game]')?.click() || (ui.view='options',render(),document.querySelector('[data-act=new-game]').click())"),
 ('npc', "document.querySelector('#view [data-act=talk]').click()"),
 ('horde', "(()=>{const h=document.querySelector('[data-act=horde]');const horde=FIELD.hordes.find(x=>x.id===h.dataset.id);if(horde)geo.pos={lat:horde.lat,lng:horde.lng};battle=null;h.click();})()"),
 ('ar', "openAr(placeLens()[0].id)"),
 ('selfie', "takeSelfie()"),
]
CHECK="""(()=>{const m=document.getElementById('modal');if(m.hidden)return {hidden:true};const el=m.firstElementChild;if(!el)return {empty:true};
const vw=innerWidth,vh=innerHeight,r=el.getBoundingClientRect();
const btns=[...el.querySelectorAll('button')].filter(b=>b.offsetParent);
const bad=[];for(const b of btns){b.scrollIntoView({block:'center'});const q=b.getBoundingClientRect();if(q.top<-1||q.bottom>vh+1||q.left<-1||q.right>vw+1)bad.push(b.textContent.trim().slice(0,20));
 const top=document.elementFromPoint(Math.min(vw-1,Math.max(0,q.left+q.width/2)),Math.min(vh-1,Math.max(0,q.top+q.height/2)));if(top&&!b.contains(top)&&top!==b)bad.push('covered:'+b.textContent.trim().slice(0,20)+' by '+(top.id||top.className||top.tagName));}
el.scrollTop=0;
return {cls:el.className,box:[Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)],vw,vh,inside:r.left>=-1&&r.top>=-1&&r.right<=vw+1&&r.bottom<=vh+1,nbtn:btns.length,bad}})()"""
with sync_playwright() as p:
    b=p.chromium.launch()
    for w,h,mob in SIZES:
        c=b.new_context(viewport={'width':w,'height':h},is_mobile=mob,has_touch=mob,device_scale_factor=2 if mob else 1)
        c.route('**/api/interpreter', lambda r: r.fulfill(status=200, content_type='application/json', body='{"elements":[]}'))  # offline OSM stub
        c.route('**/api/osm*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"f":[]}'))  # offline proxy stub
        pg=c.new_page(); pg.on('pageerror',lambda e:errs.append(f'{w}x{h} '+str(e)))
        pg.goto(U+'?dev=0'); pg.wait_for_timeout(500)
        pg.fill('form.create input[name=name]','Fit'); pg.click('.class-card[data-id=Sorcerer]',force=True); pg.click('form.create button[type=submit]',force=True); pg.wait_for_timeout(300)
        pg.evaluate("state.toured=true;state.quests.push(...Array.from({length:8},(_,i)=>({id:'fx'+i,pillar:'Mind',type:'Daily',title:'Fit '+i,text:'x',xp:10,coins:1,status:'active'})));save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;ui.view='sanctum';render()")
        for name,js in POPS:
            pg.evaluate("(()=>{const m=document.getElementById('modal');if(m._stream)m._stream.getTracks().forEach(t=>t.stop());m.hidden=true;m.innerHTML='';ui.view='sanctum';render();})()")
            try: pg.evaluate(js)
            except Exception as e: ok(f'{w}x{h} {name} opens',False,str(e)[:120]); continue
            pg.wait_for_timeout(700)
            r=pg.evaluate(CHECK)
            if r.get('hidden') or r.get('empty'): ok(f'{w}x{h} {name} opens',False,str(r)); continue
            ok(f'{w}x{h} {name} fits viewport + buttons reachable', r['inside'] and not r['bad'], json.dumps(r))
            if name in ('create','cache-reveal','npc','horde','place-seal'): pg.screenshot(path=S+f'fit-{w}x{h}-{name}.png')
        # completion scroll with the tour hint bar active
        pg.evaluate("(()=>{const m=document.getElementById('modal');m.hidden=true;m.innerHTML='';state.toured=false;openTour(1);})()"); pg.wait_for_timeout(300)
        ok(f'{w}x{h} tour hint bar labeled', pg.is_visible('#coach') and 'Tour step 2 / 5' in pg.inner_text('#coach'), pg.inner_text('#coach') if pg.query_selector('#coach') else '')
        pg.evaluate("(()=>{state.toured=true;const q=state.quests.find(q=>q.status==='active');record(q.id);const g=JSON.parse(document.getElementById('modal').dataset.grant);g.item='x';document.getElementById('modal').dataset.grant=JSON.stringify(g);reveal();})()"); pg.wait_for_timeout(1500)
        r=pg.evaluate("""(()=>{const b=document.querySelector('#modal [data-act=close]');b.scrollIntoView({block:'center'});const q=b.getBoundingClientRect();const t=document.elementFromPoint(q.left+q.width/2,q.top+q.height/2);
          const vis=e=>{if(!e)return false;const r=e.getBoundingClientRect();const cs=getComputedStyle(e);return r.width>0&&r.height>0&&cs.visibility!=='hidden'&&cs.opacity!=='0'&&r.bottom>0&&r.top<innerHeight};
          const note=document.querySelector('#modal .reward-note');const st=document.querySelector('#modal .scroll-text');
          return {top:t===b||b.contains(t),by:t&&(t.id||t.className),coach:!!document.getElementById('coach')&&getComputedStyle(document.getElementById('coach')).display!=='none',
            note:note&&vis(note)?note.innerText.trim():'',scroll:st?(vis(st)?st.innerText.trim():'HIDDEN'):'n/a',noteColor:note&&getComputedStyle(note).color}})()""")
        ok(f'{w}x{h} completion close button on top (not blocked)', r['top'] and not r['coach'], json.dumps(r))
        ok(f'{w}x{h} completion text visible + non-empty', len(r['note'])>10 and r['scroll']!='HIDDEN' and (r['scroll']=='n/a' or len(r['scroll'])>10), json.dumps(r))
        pg.evaluate("revealRitual('Iron nail','assets/scroll.jpg','+40 XP · +12 gold. Quest item. A small proof the work was finished.','Common REVEAL',40)"); pg.wait_for_timeout(1200)
        r2=pg.evaluate("(()=>{const st=document.querySelector('#modal .scroll-text');const b=document.querySelector('#modal [data-act=close]');b.scrollIntoView({block:'center'});const q=b.getBoundingClientRect();const t=document.elementFromPoint(q.left+q.width/2,q.top+q.height/2);st.scrollIntoView({block:'center'});const r=st.getBoundingClientRect();return {text:st.innerText.trim(),inview:r.top>=0&&r.bottom<=innerHeight&&r.width>40,color:getComputedStyle(st).color,closeTop:t===b||b.contains(t)}})()")
        ok(f'{w}x{h} scroll reward shows its words', len(r2['text'])>20 and r2['inview'] and r2['closeTop'], json.dumps(r2))
        pg.screenshot(path=S+f'fit-{w}x{h}-completion.png')
        pg.evaluate("(()=>{const q=state.quests.find(q=>q.status==='active');record(q.id);reveal();})()"); pg.wait_for_timeout(1500)
        pg.click('#modal [data-act=close]'); pg.wait_for_timeout(300); ok(f'{w}x{h} completion closes by click', pg.evaluate("document.getElementById('modal').hidden"))
        # Loot popup presentation: jewel art, readable reward line, scroll words, HUD stays behind the card.
        pg.evaluate("(()=>{ui.view='sanctum'; if(typeof sheetOpen==='function') sheetOpen(false); render();})()"); pg.wait_for_timeout(400)
        pg.evaluate("""() => { window.__lcGold=14; revealRitual('Oath Ring','','+45 XP · class tint +7 · +14 gold. +2 Ward · +1% Crit. A random buff, not a change in worth.','RARE REVEAL',45,'Rare'); decorateDrop({name:'Oath Ring',kind:'ring',slot:'ring',rarity:'Rare',ilvl:11,lines:['+2 Ward','+1% Crit'],buff:'+2 Ward · +1% Crit'}); }"""); pg.wait_for_timeout(1200)
        ring=pg.evaluate("""(()=>{const pop=document.querySelector('#modal img.loot-pop, #modal img.lc-r-item'); const note=document.querySelector('#modal .reward-note'); const close=document.querySelector('#modal [data-act=close]');
          const hit=(el)=>{if(!el)return null; const r=el.getBoundingClientRect(); const t=document.elementFromPoint(Math.min(innerWidth-1,Math.max(0,r.left+r.width/2)), Math.min(innerHeight-1,Math.max(0,r.top+r.height/2))); return t&&(el===t||el.contains(t));};
          const src=(pop&& (pop.currentSrc||pop.src))||'';
          return {src, missing:!!(pop&&pop.classList.contains('art-missing')), nat:pop&&pop.naturalWidth, note:note&&note.innerText.trim(), noteTop:hit(note), closeTop:hit(close), modalZ:getComputedStyle(document.getElementById('modal')).zIndex};})()""")
        ok(f'{w}x{h} oath ring reveal shows ring art', ring['nat'] and ring['nat']>64 and not ring['missing'] and 'ring-rune' in ring['src'], json.dumps(ring))
        ok(f'{w}x{h} oath ring reward line and Keep stay on top', ring['noteTop'] and ring['closeTop'] and len(ring['note'] or '')>10, json.dumps(ring))
        pg.screenshot(path=S+f'fit-{w}x{h}-oath-ring.png')
        pg.evaluate("""() => { window.__lcGold=10; revealRitual('Sealed note','assets/scroll.jpg','+30 XP · +10 gold. Quest item. No plate of this level was in the cache.','COMMON REVEAL',30,'Common','No plate of this level was in the cache.'); decorateDrop({name:'Sealed note',kind:'quest-item',rarity:'Common',img:'assets/scroll.jpg',text:'No plate of this level was in the cache.',buff:'Quest item'}); }"""); pg.wait_for_timeout(1200)
        note=pg.evaluate("""(()=>{const scroll=document.querySelector('#modal .loot-scroll'); const img=scroll&&scroll.querySelector('img'); const text=document.querySelector('#modal .scroll-text'); const frame=document.querySelector('#modal .lc-r-frame');
          const span=text&&text.querySelector('span'); const box=text&&text.getBoundingClientRect();
          return {scrolls:document.querySelectorAll('#modal .loot-scroll img').length, src:img&&(img.currentSrc||img.src), frame:!!frame, words:text&&text.innerText.trim(), clipped:!!(span&&span.scrollWidth>span.clientWidth+1), textW:box&&Math.round(box.width), scrollW:scroll&&Math.round(scroll.getBoundingClientRect().width)};})()""")
        ok(f'{w}x{h} sealed note shows one scroll with unclipped words', note['scrolls']==1 and note['src'] and 'scroll.jpg' in note['src'] and not note['frame'] and 'No plate of this level was in the cache.' in (note['words'] or '') and not note['clipped'], json.dumps(note))
        pg.screenshot(path=S+f'fit-{w}x{h}-sealed-note.png')
        pg.evaluate("""() => { window.__lcGold=8; revealRitual('First Light','assets/rune-light-sm.webp','+20 XP · +8 gold. First Light · +1% Dodge · +1% Crit. The drop stays at or under your level.','FIELD CACHE',20,'Common'); decorateDrop({name:'First Light',kind:'rune',slot:'rune',rarity:'Common',ilvl:1,img:'assets/rune-light-sm.webp',lines:['+1% Dodge','+1% Crit'],buff:'+1% Dodge · +1% Crit'}); }"""); pg.wait_for_timeout(1200)
        light=pg.evaluate("""(()=>{const note=document.querySelector('#modal .reward-note'); const close=document.querySelector('#modal [data-act=close]');
          const hit=(el)=>{if(!el)return null; const r=el.getBoundingClientRect(); const t=document.elementFromPoint(Math.min(innerWidth-1,Math.max(0,r.left+r.width/2)), Math.min(innerHeight-1,Math.max(0,r.top+r.height/2))); return t&&(el===t||el.contains(t));};
          const r=note&&note.getBoundingClientRect();
          return {text:note&&note.innerText.trim(), clipped:!!(note&&(note.scrollWidth>note.clientWidth+1||r.left<0||r.right>innerWidth||r.bottom>innerHeight)), noteTop:hit(note), closeTop:hit(close), closeBottom:close&&Math.round(close.getBoundingClientRect().bottom), vh:innerHeight};})()""")
        ok(f'{w}x{h} first light reward line stays fully readable', light['text'] and 'The drop stays at or under your level.' in light['text'] and not light['clipped'] and light['noteTop'] and light['closeTop'] and light['closeBottom']<=light['vh']+1, json.dumps(light))
        pg.screenshot(path=S+f'fit-{w}x{h}-first-light.png')
        pg.evaluate("""() => { window.__lcGold=14; toast('Recorded. The next good action is easier to begin.', true); revealRitual('Storm Torc','assets/torc-bone.jpg','+55 XP · class tint +8 · +14 gold. +2 Ward. A random buff, not a change in worth.','COMMON REVEAL',55,'Common'); decorateDrop({name:'Storm Torc',kind:'torc',slot:'torc',rarity:'Common',ilvl:11,img:'assets/torc-bone.jpg',lines:['+2 Ward'],buff:'+2 Ward'}); }"""); pg.wait_for_timeout(1200)
        torc=pg.evaluate("""(()=>{const note=document.querySelector('#modal .reward-note'); const close=document.querySelector('#modal [data-act=close]'); const toast=document.getElementById('toast'); const pop=document.querySelector('#modal img.loot-pop, #modal img.lc-r-item');
          const hit=(el)=>{if(!el)return null; const r=el.getBoundingClientRect(); const t=document.elementFromPoint(Math.min(innerWidth-1,Math.max(0,r.left+r.width/2)), Math.min(innerHeight-1,Math.max(0,r.top+r.height/2))); return t&&(el===t||el.contains(t));};
          const r=note&&note.getBoundingClientRect(); const tr=toast&&toast.getBoundingClientRect();
          const toastHit=tr&&document.elementFromPoint(Math.min(innerWidth-1,Math.max(0,tr.left+tr.width/2)), Math.min(innerHeight-1,Math.max(0,tr.top+Math.max(1,tr.height/2))));
          return {src:pop&&(pop.currentSrc||pop.src), text:note&&note.innerText.trim(), clipped:!!(note&&(note.scrollWidth>note.clientWidth+1||r.left<0||r.right>innerWidth||r.bottom>innerHeight)), noteTop:hit(note), closeTop:hit(close), toastHidden:!!(toast&&(toast.hidden||getComputedStyle(toast).visibility==='hidden')), toastOnTop:!!(toastHit&&(toast===toastHit||toast.contains(toastHit)))};})()""")
        ok(f'{w}x{h} storm torc reveal keeps art, reward line, and Keep clear of the record toast', torc['src'] and 'torc-bone' in torc['src'] and torc['text'] and 'A random buff, not a change in worth.' in torc['text'] and not torc['clipped'] and torc['noteTop'] and torc['closeTop'] and torc['toastHidden'] and not torc['toastOnTop'], json.dumps(torc))
        pg.screenshot(path=S+f'fit-{w}x{h}-storm-torc.png')
        pg.evaluate("document.getElementById('modal').hidden=true; document.getElementById('modal').innerHTML=''")
        c.close()
    ok('no JS errors', not errs, str(errs[:5]))
    b.close()
print('MODAL SUMMARY',sum(R),'/',len(R))
