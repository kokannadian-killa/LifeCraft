import json,sys
# usage: mkcfg.py cls  -> standard strips from gens/<cls>_<view>_{walk,attack}.jpg
cls=sys.argv[1]; c=json.load(open('cfg_v16.json'))
S=[];P={}
W=lambda k,s=1,t=1:[k,s,t,0,0]
for v in ['front','34','side','back']:
    S.append({"id":f"{v}W","file":f"gens/{cls}_{v}_walk.jpg","view":v,"names":["w1","w2","w3","w4"]})
    S.append({"id":f"{v}Atk","file":f"gens/{cls}_{v}_attack.jpg","view":v,"names":["windup","mid","impact","recover"],"scale_from":["recover"]})
    order=json.loads(sys.argv[2]) if len(sys.argv)>2 else {}
    o=order.get(v,["w2","w3","w4","w1"])  # contact, pass, contact, pass
    walk=[W(o[0]),W(o[0],.965,1.01),W(o[1]),W(o[1],1,1.015),W(o[2]),W(o[2],.965,1.01),W(o[3]),W(o[3],1,1.015)]
    P[v]={"idle":"@breath6:=sprite","walk":walk,"run":f"@run6:{o[0]},{o[1]},{o[1]},{o[2]},{o[3]},{o[3]}",
          "attack":("@attack8:" if v in('side','34') else "@attack8f:")+"windup,mid,impact,recover"}
c['classes'].setdefault(cls,{})
c['classes'][cls]['strips']=S; c['classes'][cls]['plan']=P
json.dump(c,open('cfg_v16.json','w'),indent=1)
print([s['id'] for s in S])
