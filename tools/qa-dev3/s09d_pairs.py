from lc import *
with Session('09d-horde-pairs') as s:
    p = s.page
    p.goto(BASE + '?dev=1', wait_until='load'); p.wait_for_timeout(3000)
    r = s.ev("""(()=>{initHordes();const H=FIELD.hordes;const out=[];for(let i=0;i<H.length;i++)for(let j=i+1;j<H.length;j++){const d=meters(H[i],H[j]);if(d<60)out.push([H[i].id,H[i].name,H[j].id,H[j].name,Math.round(d)])}
      const bone=H.find(h=>h.id==='sh--30072_23806_165963-0');const nearBone=bone?H.filter(h=>h!==bone&&meters(h,bone)<40).map(h=>[h.id,h.name,Math.round(meters(h,bone))]):null;
      return {n:H.length,sh:H.filter(h=>String(h.id).startsWith('sh-')).length,pairs:out,nearBone}})()""")
    s.mark('horde pairs < 60 m', r=r)
