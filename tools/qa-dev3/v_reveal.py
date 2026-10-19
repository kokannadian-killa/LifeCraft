from localsess import *
R = "(s)=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();return [Math.round(b.left),Math.round(b.top),Math.round(b.right),Math.round(b.bottom)]}"
JS = """(d)=>{revealRitual(d.name,d.img,`+29 XP · +12 gold. ${d.buff||''} The horde scatters and gathers elsewhere.`,d.eb,29,d.rarity);LCBattle.decorateReveal(d)}"""
cases = [dict(tag='gear', name='Ash Torc', img='assets/torc-bone.jpg', rarity='Common', ilvl=1, lines=['+2% Attack'], rolls=[{'k':'atk','v':2}], buff='+2% Attack', eb='THE HORDE BREAKS'),
         dict(tag='rare', name="The Gentleman's Charm", img='assets/charm-ward.svg', rarity='Rare', ilvl=9, lines=['+3% Attack','+2 Ward'], rolls=[{'k':'atk','v':3},{'k':'ward','v':2}], buff='', eb='YOU SURVIVED'),
         dict(tag='way', name='Way token', img='assets/way-token.svg', rarity='Common', buff='Quest item', eb='FIELD CACHE'),
         dict(tag='scroll', name='Tallow wick', img='assets/scroll.jpg', rarity='Common', buff='Quest item', eb='FIELD CACHE')]
def over(a, b): return bool(a and b and a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3])
with local('v-reveal') as s:
    p = s.page
    for c in cases:
        s.ev(JS, c); p.wait_for_timeout(2000)
        r = {k: s.ev(R, sel) for k, sel in dict(xp='#modal .xp-count', note='#world .geo-note', badge='#modal .lc-r-badge', lines='#modal .lc-r-lines', frame='#modal .lc-r-frame', item='#modal .lc-r-item', btn='#modal button.primary').items()}
        vis = s.ev("getComputedStyle(document.querySelector('#world .geo-note')).visibility")
        s.mark('reveal ' + c['tag'], **r, noteVis=vis, xpUnderNote=vis != 'hidden' and over(r['xp'], r['note']), frameOverLines=over(r['frame'], r['lines']), frameOverBadge=over(r['frame'], r['badge']), frameInView=bool(r['frame']) and r['frame'][0] >= -2 and r['frame'][2] <= 414)
        s.shot('v7-' + c['tag']); s.ev("document.getElementById('modal').hidden=true"); p.wait_for_timeout(300)
