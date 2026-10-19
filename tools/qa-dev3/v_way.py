from localsess import *
R = "(s)=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();return [Math.round(b.left),Math.round(b.top),Math.round(b.right),Math.round(b.bottom)]}"
JS = """([name,img])=>{const d={name,img,kind:'quest-item',buff:'Quest item',rarity:'Common'};revealRitual(d.name,d.img,`+20 XP · +8 gold. ${d.name} · Quest item The drop stays at or under your level.`,'FIELD CACHE',20,'Common','A short light for the next page.');LCBattle.decorateReveal(d)}"""
with local('v-way') as s:
    p = s.page
    s.mark('engine way token img', img=s.ev("(()=>{for(let i=0;i<3000;i++){const d=LifeCraftEngine.generateLoot(state,{difficulty:1});if(d&&d.name==='Way token')return d.img}return null})()"))
    for nm, img, tag in [('Way token', 'assets/way-token.svg', 'way'), ('Tallow wick', 'assets/scroll.jpg', 'scroll'), ("The Gentleman's Charm", 'assets/charm-ward.svg', 'charm')]:
        s.ev(JS, [nm, img]); p.wait_for_timeout(1800)
        s.mark('reveal ' + tag, item=s.ev(R, '#modal .loot-pop'), text=s.ev("(document.querySelector('#modal .scroll-text')||{}).innerText||null"), st=s.ev(R, '#modal .scroll-text'), frame=s.ev(R, '#modal .lc-r-frame'))
        s.shot('v6-' + tag); s.ev("document.getElementById('modal').hidden=true")
    s.mark('broken', b=s.broken_images())
