from localsess import *
import os
os.makedirs('../../qa-shots/haunt-card', exist_ok=True)
with local('v-haunt') as s:
    p = s.page
    s.ev("HORDE_CONFIG.triggerRange = -1")
    # force a lantern haunt via Map Bot API, then claim
    r = s.ev("""(()=>{try{const M=window.LifeCraftMap||window.__lcHauntApi; if(!M||!M.debugHaunt) return {err:'no debugHaunt'}; const a=M.debugHaunt('lantern'); return a||{ok:1}}catch(e){return {err:String(e)}}})()""")
    s.mark('spawn lantern', **(r if isinstance(r,dict) else {'r':r}))
    p.wait_for_timeout(1500)
    live = s.ev("(__lcHauntApi&&__lcHauntApi.state&&__lcHauntApi.state())||null")
    s.mark('live', live=live)
    # claim via API if present
    if live and live.get('live'):
        hid = live['live'][0]['id']
        s.ev("(id)=>{const H=window.__lcHauntApi; return H&&H.claim&&H.claim(id,'tap')}", hid)
        p.wait_for_timeout(800)
    else:
        # open card directly
        s.ev("LCHaunts.openCard({id:'t1',type:'lantern',claimed:true},{});")
        p.wait_for_timeout(500)
    card = s.ev("""(()=>{const c=document.querySelector('#modal .lc-haunt-card'); if(!c)return null; const img=c.querySelector('img'); return {h2:c.querySelector('h2')&&c.querySelector('h2').innerText, lore:(c.querySelector('.lc-haunt-lore')||{}).innerText, img:img&&img.getAttribute('src'), imgOk:img&&img.naturalWidth>0, broken:!img||img.naturalWidth===0}})()""")
    s.mark('card', **(card or {'missing':True}))
    # also face (big, may need house)
    s.ev("document.getElementById('modal').hidden=true; document.getElementById('modal').innerHTML=''")
    s.ev("LCHaunts.openCard({id:'t2',type:'face'}, 'tap')"); p.wait_for_timeout(600)
    s.shot('../../qa-shots/haunt-card/face-tap')
    # fix shot path - localsess may put under qa-shots/dev3
