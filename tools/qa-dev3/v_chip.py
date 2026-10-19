from localsess import *
R = "(s)=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();return [Math.round(b.left),Math.round(b.top),Math.round(b.right),Math.round(b.bottom),getComputedStyle(e).display]}"
with local('v-chip') as s:
    p = s.page
    p.wait_for_timeout(2500)
    chip, pad = s.ev(R, '#lc-satchel'), s.ev(R, '#world .dev-pad')
    s.mark('dev map: chip vs pad', chip=chip, pad=pad, ok=chip[3] <= pad[1]); s.shot('v3-map-chip')
    p.click('[data-act=dock][data-id=sanctum]'); p.wait_for_timeout(1200)
    s.mark('pane open: chip', chip=s.ev(R, '#lc-satchel'), ok=s.ev(R, '#lc-satchel')[4] == 'none'); s.shot('v3-sanctum-pane')
    p.click('[data-act=dock][data-id=map]'); p.wait_for_timeout(800)
    s.mark('back on map: chip', chip=s.ev(R, '#lc-satchel'))
