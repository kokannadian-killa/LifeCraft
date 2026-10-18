import json
from playwright.sync_api import sync_playwright
S='/workspace/lifecraft/shots/'; R=[]; errs=[]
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
 ('horde', "document.querySelector('[data-act=horde]').click()"),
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
        pg=c.new_page(); pg.on('pageerror',lambda e:errs.append(f'{w}x{h} '+str(e)))
        pg.goto('http://localhost:8765/?dev=0'); pg.wait_for_timeout(500)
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
        c.close()
    ok('no JS errors', not errs, str(errs[:5]))
    b.close()
print('MODAL SUMMARY',sum(R),'/',len(R))
