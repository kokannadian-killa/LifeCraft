"""Prep lord sheets: Lucifer cracked halo + flaming sword layer (all views); Beelzebub back-view skull face painted out."""
import numpy as np, sys
from PIL import Image, ImageDraw, ImageFilter
S='/workspace/lifecraft/art-drop/modelsheets/lords'; O='/workspace/lifecraft/art/template2d/sources/lords'
def arr(p): return np.asarray(Image.open(p).convert('RGB')).astype(np.float32)
def fig_bbox(a):   # figure vs grey bg: deviation from per-column-edge bg estimate
    bg=np.median(np.concatenate([a[:,:40].reshape(-1,3),a[:,-40:].reshape(-1,3)]),0); d=np.abs(a-bg).sum(2)>60
    ys,xs=np.where(d); return d
def head(a):
    d=fig_bbox(a); H,W=d.shape; top=np.argmax(d[:,W//2-120:W//2+120].any(1)); return W//2,top
def lucifer(v):
    im=Image.open(f'{S}/lucifer/{v}.png').convert('RGBA'); a=arr(f'{S}/lucifer/{v}.png'); W,H=im.size
    # halo: cracked warm ring behind/above the horned crown (drawn under the figure via figure mask)
    d=fig_bbox(a); cx=W//2; ys=np.where(d[:,cx-60:cx+60].any(1))[0]; ty=ys[0]
    hy=ty+150; r=150
    HALO=v!='34'   # v37: the rerolled 34 sheet already paints a halo
    L=Image.new('RGBA',(W,H)); g=ImageDraw.Draw(L)
    for k,(w,al) in enumerate(((34,40),(20,90),(9,230))):
        g.arc((cx-r,hy-r,cx+r,hy+r),start=-70 if k==2 else 0,end=250 if k==2 else 360,fill=(255,190,90,al),width=w)
    g.arc((cx-r,hy-r,cx+r,hy+r),start=262,end=285,fill=(255,170,70,200),width=9)   # broken shard past the crack
    L=L.filter(ImageFilter.GaussianBlur(2)); glow=L.filter(ImageFilter.GaussianBlur(18))
    m=Image.fromarray((~d).astype(np.uint8)*255)   # only over background (behind figure)
    base=im.copy(); bgl=Image.alpha_composite(glow,L); bgl.putalpha(Image.fromarray(np.minimum(np.asarray(bgl)[...,3],np.asarray(m))))
    if HALO: base=Image.alpha_composite(base,bgl)
    # sword (v30): erase the staff below the hand, then a flaming blade whose grip sits in the fist
    fl=(a[...,0]>200)&(a[...,1]>90)&(a[...,1]<200)&(a[...,2]<120); fl[:,:W//2]=False
    ys,xs=np.where(fl); fx=int(np.median(xs)); hy=620
    (x0,y0),(x1,y1)={'front':((630,620),(606,1188)),'34':((676,664),(633,1216)),'back':((636,630),(612,1172))}[v]   # staff line measured on the sheets (hand -> ground)
    k=(x1-x0)/(y1-y0); b=x0-k*y0; hy=y0
    B_=np.asarray(base.convert('RGB')).astype(np.float32).copy()
    for y in range(hy+30,y1+14):
        x=int(round(k*y+b)); l=B_[y,x-11]; r=B_[y,x+11]
        for t,xx in enumerate(range(x-10,x+11)): B_[y,xx]=l+(r-l)*(t/21)
    base=Image.fromarray(B_.clip(0,255).astype(np.uint8)).convert('RGBA')
    gx=int(round(k*hy+b)); guard=hy-44; tip=guard-380
    SW=Image.new('RGBA',(W,H)); sd=ImageDraw.Draw(SW)
    sd.polygon([(gx,tip),(gx+20,tip+70),(gx+17,guard),(gx-17,guard),(gx-20,tip+70)],fill=(70,62,60,255))
    sd.polygon([(gx,tip+10),(gx+7,tip+70),(gx+5,guard),(gx-5,guard),(gx-7,tip+70)],fill=(255,150,60,255))
    sd.rectangle((gx-58,guard,gx+58,guard+14),fill=(40,32,30,255)); sd.rectangle((gx-58,guard,gx+58,guard+4),fill=(150,110,70,255))
    sd.rectangle((gx-7,guard+14,gx+7,hy-14),fill=(30,22,20,255))
    sd.ellipse((gx-12,hy+26,gx+12,hy+48),fill=(120,30,25,255)); sd.rectangle((gx-5,hy+16,gx+5,hy+28),fill=(30,22,20,255))
    gl=SW.filter(ImageFilter.GaussianBlur(14)); ga=np.asarray(gl).copy(); ga[...,:3]=(255,120,40); ga[...,3]=(ga[...,3]*.7).astype(np.uint8)
    base=Image.alpha_composite(base,Image.fromarray(ga)); base=Image.alpha_composite(base,SW)
    base.convert('RGB').save(f'{O}/lucifer_{v}.png')
def beel_back():   # the back sheet carries a second skull on the upper backplate that reads as a face: patch it with ribbed back-armour from just below
    im=Image.open(f'{S}/beelzebub/back.png').convert('RGB'); W,H=im.size
    box=(350,402,450,528); src=im.crop((350,528,450,654)).filter(ImageFilter.GaussianBlur(1))
    m=Image.new('L',src.size,0); ImageDraw.Draw(m).ellipse((4,4,96,122),fill=255); m=m.filter(ImageFilter.GaussianBlur(8))
    im.paste(src,box[:2],m); im.save(f'{O}/beelzebub_back.png')
for v in ('front','34','back'): lucifer(v)
beel_back()
