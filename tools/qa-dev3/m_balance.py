from localsess import *
label = sys.argv[1]
with local('m-balance-' + label) as s:
    p = s.page
    p.wait_for_function("FIELD.hordes.filter(h=>h.spawn).length>=15", timeout=60000); p.wait_for_timeout(3000)
    r = s.ev("""(()=>{const me=stand();const H=FIELD.hordes.filter(h=>h.spawn).map(h=>({d:Math.round(meters(me,h)),lvl:h.level,hid:h.hordeId}));
      const memo={};const win=(l,hid)=>{const k=l+'|'+hid;if(memo[k]==null)memo[k]=LCBattle.simBattles(1,l,LCBattle.POLICIES.smart,400,null,hid);return memo[k]};
      const ring=(a,b)=>{const xs=H.filter(h=>h.d>=a&&h.d<b);if(!xs.length)return null;const lv={};xs.forEach(h=>lv['L'+h.lvl]=(lv['L'+h.lvl]||0)+1);
        return {n:xs.length,levels:lv,avgWin:Math.round(xs.reduce((t,h)=>t+win(h.lvl,h.hid),0)/xs.length*100),unwinnable:xs.filter(h=>win(h.lvl,h.hid)<0.2).length}};
      const nearest=H.slice().sort((a,b)=>a.d-b.d).slice(0,5).map(h=>[h.d,'L'+h.lvl,Math.round(win(h.lvl,h.hid)*100)+'%']);
      return {player:state.level,n:H.length,'0-200m':ring(0,200),'200-400m':ring(200,400),'400m+':ring(400,1e9),nearest,
        byLevel:Object.fromEntries([1,2,3,4,5].map(l=>['L'+l,Math.round(LCBattle.simBattles(1,l,LCBattle.POLICIES.smart,400)*100)]))}})()""")
    s.mark('balance ' + label, r=r)
    print(json.dumps(r, indent=1))
