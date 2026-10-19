# v21 painted haunts: Pollinations flux refs (art-drop/artbot-gen/v2/h_*.jpg, free endpoint, no key) -> matte -> readability lift -> 2.5D frames.
# Spectral ones (black bg) use luminance as alpha and render additive; solid ones use rembg + readability + cool rim.
import sys, math, numpy as np
sys.path.insert(0,'/workspace/lifecraft/art/sprites/tools'); sys.path.insert(0,'/workspace/lifecraft/art/template2d')
from fx import build
from PIL import Image, ImageEnhance
import cutout, readability
G='/workspace/lifecraft/art-drop/artbot-gen/v2/'
def load(name,mode,tint=None,wm=.94):
    im=Image.open(G+name).convert('RGB'); w,h=im.size; im=im.crop((0,0,w,int(h*wm))); a_=np.asarray(im).astype(float)
    if mode=='lum':
        L=a_.max(2)/255; A=np.clip((L-.12)/.6,0,1)**1.2; rgb=a_/255
        if tint is not None: g=a_.mean(2,keepdims=True)/255; rgb=np.clip(g*np.array(tint)*1.6,0,1)*.6+rgb*.4
        out=np.dstack([rgb,A])
    else:
        A=cutout.matte(a_.astype(np.uint8)); rgba=np.dstack([a_,A*255]).astype(np.uint8)
        rgba=readability.apply(rgba).astype(float); out=rgba/255
        if tint is not None: g=out[...,:3].mean(2,keepdims=True); out[...,:3]=np.clip(g*np.array(tint)*1.7,0,1)
    ys,xs=np.where(out[...,3]>.05); out=out[ys.min():ys.max()+1,xs.min():xs.max()+1]
    return Image.fromarray((out*255).astype(np.uint8),'RGBA')
def place(img,S,scale=.92,dx=0,dy=0,rot=0,sx=1,sy=1,alpha=1,anchor='center'):
    w,h=img.size; k=scale*S/max(w,h); im=img.resize((max(1,int(w*k*sx)),max(1,int(h*k*sy))),Image.LANCZOS)
    if rot: im=im.rotate(rot,expand=True,resample=Image.BICUBIC)
    c=Image.new('RGBA',(S,S)); x=(S-im.width)//2+int(dx*S); y=((S-im.height)//2 if anchor=='center' else S-im.height)+int(dy*S)
    c.alpha_composite(im,(max(min(x,S-1),-im.width+1),y)) if 0<=x and x+im.width<=S and 0<=y and y+im.height<=S else c.paste(im,(x,y),im)
    a=np.asarray(c).astype(float)/255; a[...,3]*=alpha; return a
def keyed(src,f):
    cache={}
    def fn(t,r,S):
        if S not in cache: cache[S]=src()
        return f(cache[S],t,S)
    return fn
J={}
J['window_face']=(keyed(lambda:load('h_window_face_s7.jpg','lum',(.75,.9,1)),lambda im,t,S:place(im,S,.95,0,.02*math.sin(t*6.28),alpha=math.sin(t*math.pi)**1.4)),12,8,True,192,True,1.0)
J['elevator_scream']=(keyed(lambda:load('h_elevator_scream_s7.jpg','lum'),lambda im,t,S:place(im,S,.9*(1+.06*math.sin(t*math.pi)),.008*math.sin(t*60),0,sy=1+.1*math.sin(t*math.pi),alpha=math.sin(t*math.pi))),12,10,False,256,True,6.0)
J['shadow_runner']=(keyed(lambda:load('h_shadow_runner_s7.jpg','matte'),lambda im,t,S:place(im,S,.9,-.04+.08*t,-.03*abs(math.sin(t*12.57)),sy=1-.04*abs(math.sin(t*12.57)))),12,14,True,192,False,1.8)
J['ground_hands']=(keyed(lambda:load('h_ground_hands_s7.jpg','matte'),lambda im,t,S:(lambda a:(a.__setitem__((slice(int(S*.97),None),),0),a)[1])(place(im,S,.95,0,.98-min(1,t*1.5)*.98,rot=3*math.sin(t*9),anchor='bottom'))),10,10,False,192,False,1.0)
J['headless_rider']=(keyed(lambda:load('h_headless_rider_s7.jpg','lum',(.5,1,.7)),lambda im,t,S:place(im,S,.95,0,-.02*abs(math.sin(t*12.57)),rot=2*math.sin(t*12.57))),8,10,True,256,True,2.4)
J['ghost_wagon']=(keyed(lambda:load('h_ghost_wagon_s7.jpg','matte',(.5,1,.75)),lambda im,t,S:place(im,S,.95,0,-.015*abs(math.sin(t*12.57)),rot=1.5*math.sin(t*6.28),alpha=.8)),8,10,True,256,True,2.2)
def lant():
    im=np.asarray(load('h_cursed_lantern_s7.jpg','matte')).astype(float)/255; L=im[...,:3].max(2); k=np.clip((L-.5)/.3,0,1)[...,None]
    im[...,:3]=im[...,:3]*(1-k)+k*np.array([.55,1,.6])*L[...,None]; return Image.fromarray((im*255).astype(np.uint8),'RGBA')
def lant_emis(u,S,_c={}):
    if S not in _c:
        im=lant(); a=place(im,S,.9); L=a[...,:3].max(2); _c[S]=np.clip((L-.55)/.35,0,1)[...,None]*np.array([.4,1,.55])*a[...,3:]
    return _c[S]*(.75+.25*math.sin(u*6.28*3))
J['cursed_lantern']=(keyed(lant,lambda im,t,S:place(im,S,.9,0,0,rot=4*math.sin(t*6.28))),8,10,True,128,False,.6,lant_emis)
for k,v in J.items():
    fn,n,fps,loop,S,add,hm=v[:7]; em=v[7] if len(v)>7 else None
    build('haunts',k,fn,n,fps,loop,S,add,height=hm,notes='painted (Pollinations flux ref, free endpoint) + template matte/readability; src/haunts_painted.py',emis=em)
