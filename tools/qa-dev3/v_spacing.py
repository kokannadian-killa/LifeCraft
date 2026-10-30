from localsess import *
with local('v-spacing') as s:
    p = s.page
    p.wait_for_function("FIELD.hordes.filter(h=>h.spawn).length>=10", timeout=60000); p.wait_for_timeout(4000)
    r = s.ev("(()=>{const H=FIELD.hordes;let min=1e9,bad=0;for(let i=0;i<H.length;i++)for(let j=i+1;j<H.length;j++){const d=meters(H[i],H[j]);min=Math.min(min,d);if(d<70)bad++}return {n:H.length,pairsUnder70:bad,minGap:Math.round(min)}})()")
    s.mark('spacing', r=r); print(r)
