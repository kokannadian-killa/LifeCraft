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
    L=Image.new('RGBA',(W,H)); g=ImageDraw.Draw(L)
    for k,(w,al) in enumerate(((34,40),(20,90),(9,230))):
        g.arc((cx-r,hy-r,cx+r,hy+r),start=-70 if k==2 else 0,end=250 if k==2 else 360,fill=(255,190,90,al),width=w)
    g.arc((cx-r,hy-r,cx+r,hy+r),start=262,end=285,fill=(255,170,70,200),width=9)   # broken shard past the crack
    L=L.filter(ImageFilter.GaussianBlur(2)); glow=L.filter(ImageFilter.GaussianBlur(18))
    m=Image.fromarray((~d).astype(np.uint8)*255)   # only over background (behind figure)
    base=im.copy(); bgl=Image.alpha_composite(glow,L); bgl.putalpha(Image.fromarray(np.minimum(np.asarray(bgl)[...,3],np.asarray(m))))
    base=Image.alpha_composite(base,bgl)
    # sword: find the staff flame (bright orange) and turn the staff into a flaming blade
    hsv=a; fl=(a[...,0]>200)&(a[...,1]>90)&(a[...,1]<200)&(a[...,2]<120)
    ys,xs=np.where(fl)
    if len(xs)>20:
        fx,fy=int(np.median(xs)),int(np.min(ys)); g=ImageDraw.Draw(base)
        SW=Image.new('RGBA',(W,H)); s=ImageDraw.Draw(SW); tip=fy-170; guard=fy+190
        s.polygon([(fx,tip),(fx+22,tip+60),(fx+20,guard),(fx-20,guard),(fx-22,tip+60)],fill=(70,62,60,255))
        s.polygon([(fx,tip+8),(fx+8,tip+60),(fx+6,guard),(fx-6,guard),(fx-8,tip+60)],fill=(255,150,60,255))
        s.rectangle((fx-62,guard,fx+62,guard+16),fill=(40,32,30,255)); s.rectangle((fx-62,guard,fx+62,guard+5),fill=(150,110,70,255))
        s.rectangle((fx-9,guard+16,fx+9,guard+90),fill=(30,22,20,255)); s.ellipse((fx-14,guard+86,fx+14,guard+112),fill=(120,30,25,255))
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
