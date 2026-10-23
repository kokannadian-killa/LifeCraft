"""v62: pairwise alpha IoU of candidate key poses as they would be tiled (same scale/feet/hip alignment as v57_pack.tile).
usage: v62_eval.py <class> <view> <scale> key1[:lean[:sx]],key2,...   -> IoU matrix + contact sheet /workspace/artbot_tmp/v62/eval_<class>_<view>.png"""
import sys, os, json, numpy as np
from PIL import Image
cls,view,sc,ks=sys.argv[1],sys.argv[2],float(eval(sys.argv[3])),sys.argv[4].split(',')
sys.argv=[sys.argv[0],'barbarian']; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import v57_pack as V
K=f'/workspace/artbot_tmp/v57/keys/{cls}'; d=f'/workspace/lifecraft/art/sprites/player/{cls}/views/{view}'
meta=json.load(open(d+'/frames.json')); cw,ch=meta['cell']
AL=Image.open(d+'/atlas_albedo.webp').convert('RGBA'); idle=np.array(AL.crop((0,0,cw,ch)))[...,3]/255.; ihip=V.P.hipx(np.kron(idle,np.ones((2,2))))/2
T=[];names=[]
for k in ks:
    p=k.split(':'); n=p[0]; lean=float(p[1]) if len(p)>1 else 0; sx=float(p[2]) if len(p)>2 else 1
    im=Image.open(f'{K}/{view}_{n}.png').convert('RGBA'); big,_,_=V.tile(im,meta,sc,1,sx,lean,0,ihip); T.append(big.resize((cw,ch),Image.LANCZOS)); names.append(k)
M=[np.array(t)[...,3]>60 for t in T]
iou=lambda a,b:(a&b).sum()/max(1,(a|b).sum())
print('      '+' '.join(f'{n[:6]:>6}' for n in names))
for i,n in enumerate(names): print(f'{n[:6]:>6}'+' '.join(f'{iou(M[i],M[j]):6.2f}' for j in range(len(M))))
S=Image.new('RGB',(cw*len(T)+cw,ch),(80,80,86)); S.paste(AL.crop((0,0,cw,ch)),(0,0),AL.crop((0,0,cw,ch)))
for i,t in enumerate(T): S.paste(t,(cw*(i+1),0),t)
S=S.resize((S.width*2,S.height*2),Image.LANCZOS); S.save(f'/workspace/artbot_tmp/v62/eval_{cls}_{view}_{len(ks)}_{abs(hash(sys.argv[-1]))%1000}.png'); print('sheet',S.size)
