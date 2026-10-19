import sys
from localsess import *
cls, gender = sys.argv[1], sys.argv[2]
PROBE = """(()=>{const M=window.__lcMapSprites||{};const h=document.querySelector('#world .hero3d img');const hs=document.querySelector('#world .hero3d');
return {cls:state.className,g:state.gender,save:(()=>{try{const j=JSON.parse(localStorage.getItem('lifecraft.v1.sanctum'));return j.className+'/'+j.gender}catch(e){return 'ERR'}})(),
mcls:M.cls&&(M.cls.cls+'/'+M.cls.gender),art:M.stats&&M.stats.avatarArt,av:M.stats&&M.stats.avatar,a3d:typeof gl3d!=='undefined'&&gl3d.stats&&gl3d.stats.avatar3d,full:typeof gl3d!=='undefined'&&gl3d.full,
hero:h&&h.getAttribute('src'),heroOp:hs&&hs.style.opacity,third:geo.third,zoom:world.zoom}})()"""
with local('p-av', cls=cls, gender=gender) as s:
    p = s.page
    s.mark('top-down', **s.ev(PROBE))
    s.ev("setZoom(19.5)")
    for t in (2, 5, 10):
        p.wait_for_timeout(t * 1000 - (0 if t == 2 else (3000 if t == 5 else 5000)))
        s.mark(f'third t={t}', **s.ev(PROBE))
    s.shot(f'p-av-{cls.replace(" ","")}-{gender}')
