import sys
from localsess import *
SLUG = {'Necromancer': 'necromancer', 'Sorcerer': 'sorcerer', 'Assassin': 'assassin', 'Barbarian': 'barbarian', 'Holy Knight': 'holy_knight'}
TOP = """(()=>{const pin=document.querySelector('#world [data-pin] img');const M=window.__lcMapSprites||{};return {cls:state.className,g:state.gender,third:!!geo.third,pin:pin&&pin.getAttribute('src'),pinVis:pin&&getComputedStyle(pin.closest('[data-pin]')).opacity}})()"""
WATCH = """(want)=>new Promise(res=>{const seen=[],heroSeen=[];const t0=performance.now();const tick=()=>{const M=window.__lcMapSprites||{};const a=M.stats&&M.stats.avatarArt;const h=document.querySelector('#world .hero3d');const hs=h&&h.querySelector('img').getAttribute('src');
 const drawn=!!(gl3d.stats&&gl3d.stats.avatar3d);const lbl=(drawn?'3D:':'')+a;if(seen[seen.length-1]!==lbl)seen.push(lbl);const hl=(+h.style.opacity>0?'shown:':'hidden:')+hs;if(heroSeen[heroSeen.length-1]!==hl)heroSeen.push(hl);
 if((drawn&&a===want)||performance.now()-t0>60000){res({ms:Math.round(performance.now()-t0),seen,heroSeen,av:M.stats&&M.stats.avatar,mcls:M.cls})}else setTimeout(tick,100)};tick()})"""
def check(s, cls, g):
    p = s.page; want = SLUG[cls] + ('_f' if g == 'female' else ''); tag = f"{SLUG[cls]}-{g}"
    s.ev("setZoom(16)"); p.wait_for_timeout(1200)
    t = s.ev(TOP); ok_top = t['cls'] == cls and t['g'] == g and t['pin'] and (('-f' in t['pin']) == (g == 'female') or 'sorc-f.png' in t['pin'])
    s.mark(f'top-down {tag}', **t, ok=bool(ok_top)); s.shot(f'v-av-top-{tag}')
    s.ev("setZoom(19.5)")
    r = s.ev(WATCH, want)
    wrong = [x for x in r['seen'] if x.startswith('3D:') and x != '3D:' + want]
    heroWrong = [x for x in r['heroSeen'] if x.startswith('shown:') and f'/player/{want}/' not in x]
    s.mark(f'third {tag}', want=want, **r, ok=not wrong and not heroWrong and r['seen'][-1] == '3D:' + want, wrong3d=wrong, heroWrong=heroWrong)
    s.shot(f'v-av-third-{tag}')
ONLY_F = len(sys.argv) > 1 and sys.argv[1] == '--female'
for cls in ([a for a in sys.argv[1:] if a != '--female'] or SLUG):
    if ONLY_F:
        with local('v-av', cls=cls, gender='female') as s: check(s, cls, 'female')
        continue
    with local('v-av', cls=cls) as s:
        check(s, cls, 'male')
        s.ev("state.gender='female';save()"); s.page.reload(wait_until='load'); s.page.wait_for_timeout(2500)
        s.ev("document.getElementById('modal').hidden=true")
        check(s, cls, 'female')
