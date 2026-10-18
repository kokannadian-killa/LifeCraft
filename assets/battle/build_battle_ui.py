# Procedural battle UI art for LifeCraft (ArtBot). python3 build_battle_ui.py
import numpy as np, json, math, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops
OUT='/workspace/lifecraft/art/battle'; BOSS='/workspace/lifecraft/art/hordes/_boss_overlay'
rng=np.random.default_rng(7)
def noise(s,sc=8,seed=0):
    r=np.random.default_rng(seed); a=np.zeros((s,s))
    for o in range(4):
        n=max(2,s//(sc*2**(3-o))); g=Image.fromarray((r.random((n,n))*255).astype('uint8')).resize((s,s),Image.BICUBIC)
        a+=np.asarray(g)/255/(2**o)
    return a/a.max()
TIERS={ # base metal, accent glow
 'common':((92,90,88),(150,145,135)),'uncommon':((110,84,48),(120,170,80)),
 'rare':((60,72,96),(90,170,255)),'epic':((62,40,78),(190,90,255)),
 'legendary':((130,92,30),(255,170,40)),'mythic':((28,22,40),(170,120,255))}
ORDER=list(TIERS)
def metal(mask,base,seed,s):
    n=noise(s,6,seed); y=np.linspace(1.25,.65,s)[:,None]
    m=np.asarray(mask.filter(ImageFilter.GaussianBlur(2)),float)/255
    emb=np.asarray(ImageChops.subtract(mask.filter(ImageFilter.GaussianBlur(1.5)),ImageChops.offset(mask,2,2).filter(ImageFilter.GaussianBlur(1.5))),float)/255
    rgb=np.array(base)[None,None,:]*(0.55+0.6*n[...,None])*y[...,None]*(0.6+0.5*m[...,None])+emb[...,None]*90
    return np.clip(rgb,0,255)
def glow(img_l,col,r,k=1.0):
    g=np.asarray(img_l.filter(ImageFilter.GaussianBlur(r)),float)/255*k
    return g[...,None]*np.array(col)[None,None,:],g
def corner_shape(d,s,cx,cy,sx,sy,spikes):
    P=lambda pts:[(cx+sx*x,cy+sy*y) for x,y in pts]
    d.polygon(P([(0,0),(60,0),(46,10),(26,12),(12,26),(10,46),(0,60)]),255)
    d.polygon(P([(8,8),(40,20),(20,40)]),255)
    for i in range(spikes):  # gothic thorns
        t=(i+1)/(spikes+1); L=14+8*(spikes>3)
        d.polygon(P([(60*t,0),(60*t+5,0),(60*t+2,-L*0.0-1)]),255)
    d.ellipse([cx+sx*18-7,cy+sy*18-7,cx+sx*18+7,cy+sy*18+7],255)
def frame(name,ti):
    s=256; base,acc=TIERS[name]; bw=14+ti*2
    m=Image.new('L',(s,s),0); d=ImageDraw.Draw(m)
    d.rounded_rectangle([4,4,s-5,s-5],10,255); d.rounded_rectangle([4+bw,4+bw,s-5-bw,s-5-bw],6,0)
    for cx,cy,sx,sy in[(2,2,1,1),(s-3,2,-1,1),(2,s-3,1,-1),(s-3,s-3,-1,-1)]: corner_shape(d,s,cx,cy,sx,sy,ti+1)
    if ti>=2:  # mid-edge sigils
        for x,y in[(s//2,8),(s//2,s-9),(8,s//2),(s-9,s//2)]: d.regular_polygon((x,y,9+ti),4,0,255)
    rgb=metal(m,base,ti,s); a=np.asarray(m,float)
    inner=Image.new('L',(s,s),0); ImageDraw.Draw(inner).rounded_rectangle([5+bw,5+bw,s-6-bw,s-6-bw],6,outline=255,width=2)
    gl,_=glow(inner,acc,2,1.4); rgb+=gl+np.asarray(inner,float)[...,None]/255*np.array(acc)*.8
    fx=Image.new('L',(s,s),0); fd=ImageDraw.Draw(fx); R=random.Random(ti)
    if name=='rare':  # shimmer streaks
        for k in range(5): o=R.randint(-s,s); fd.line([(o,0),(o+s,s)],180,3)
        fx=ImageChops.multiply(fx,m)
    if name in('epic','mythic','legendary'):  # cracks
        for k in range(14+ti*3):
            x,y=R.choice([(R.uniform(0,s),R.uniform(4,4+bw)),(R.uniform(4,4+bw),R.uniform(0,s)),(R.uniform(0,s),R.uniform(s-4-bw,s-4)),(R.uniform(s-4-bw,s-4),R.uniform(0,s))])
            for j in range(6): nx,ny=x+R.uniform(-9,9),y+R.uniform(-9,9); fd.line([(x,y),(nx,ny)],255,1); x,y=nx,ny
        fx=ImageChops.multiply(fx,m)
    if name=='legendary':  # flames licking outward/inward from band
        fl=np.asarray(m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(5)),float)/255
        fl=np.clip(fl*(noise(s,3,99)**2)*1.6-0.45,0,1)*0.55*(1-np.asarray(m,float)/255*0.7); fx=Image.fromarray(np.maximum(np.asarray(fx),fl*255).astype('uint8'))
    if name=='mythic':  # void lightning
        for k in range(9):
            x,y=R.choice([(R.uniform(10,s-10),6),(6,R.uniform(10,s-10)),(R.uniform(10,s-10),s-7),(s-7,R.uniform(10,s-10))])
            for j in range(10):
                nx=min(s-2,max(1,x+R.uniform(-12,12)));ny=min(s-2,max(1,y+R.uniform(-12,12)))
                fd.line([(x,y),(nx,ny)],255,2 if j<4 else 1); x,y=nx,ny
    if np.asarray(fx).any():
        g,ga=glow(fx,acc,3,2.2); core=np.asarray(fx,float)[...,None]/255
        hot=np.array([255,240,200]) if name!='mythic' else np.array([235,225,255])
        rgb=rgb+g+core*hot; a=np.maximum(a,np.clip(ga*255*1.2,0,255)); a=np.maximum(a,core[...,0]*255)
    if ti>=1: # outer rarity halo
        g,ga=glow(m,acc,4,0.35*ti); rgb=rgb+g*(a[...,None]<10); a=np.maximum(a,ga*255*0.6)
    img=Image.fromarray(np.dstack([np.clip(rgb,0,255),np.clip(a,0,255)]).astype('uint8'),'RGBA')
    p=f'{OUT}/frame_{name}.webp'; img.save(p,quality=88,method=6); return p,img
def badge(name,ti):
    s=256; base,acc=TIERS[name]; m=Image.new('L',(s,s),0); d=ImageDraw.Draw(m)
    d.polygon([(128,14),(232,60),(214,170),(128,244),(42,170),(24,60)],255)
    for k in range(ti): ang=-90+(k-(ti-1)/2)*28; r=math.radians(ang); d.polygon([(128+100*math.cos(r)-10,60+60*math.sin(r)),(128+150*math.cos(r),60+110*math.sin(r)-10),(128+100*math.cos(r)+10,60+60*math.sin(r))],255)
    rgb=metal(m,base,ti+20,s); gem=Image.new('L',(s,s),0); ImageDraw.Draw(gem).regular_polygon((128,128,52),[3,4,5,6,7,8][ti] if ti else 40,0,255)
    gm=np.asarray(gem,float)[...,None]/255; sh=np.linspace(1.4,.5,s)[:,None,None]
    rgb=rgb*(1-gm)+gm*np.clip(np.array(acc)*sh,0,255); g,ga=glow(gem,acc,10,1.0+0.3*ti); rgb+=g*.6
    a=np.maximum(np.asarray(m,float),ga*120*(ti>=3))
    img=Image.fromarray(np.dstack([np.clip(rgb,0,255),np.clip(a,0,255)]).astype('uint8'),'RGBA').resize((64,64),Image.LANCZOS)
    p=f'{OUT}/badge_{name}.webp'; img.save(p,quality=90,method=6); return p,img
def icon(name):
    s=256; m=Image.new('L',(s,s),0); d=ImageDraw.Draw(m)
    if name=='attack':
        d.polygon([(128,14),(146,40),(146,170),(110,170),(110,40)],255); d.rectangle([66,168,190,186],255); d.rectangle([118,186,138,228],255); d.ellipse([110,224,146,250],255)
    elif name=='ward':
        d.polygon([(128,16),(224,52),(212,158),(128,240),(44,158),(32,52)],255); d.polygon([(128,52),(186,74),(178,148),(128,200),(78,148),(70,74)],0); d.polygon([(118,60),(138,60),(138,190),(118,190)],255); d.rectangle([80,100,176,118],255)
    elif name=='crit':
        pts=[]; [pts.append((128+(108 if i%2==0 else 40)*math.cos(math.radians(i*22.5-90)),128+(108 if i%2==0 else 40)*math.sin(math.radians(i*22.5-90)))) for i in range(16)]; d.polygon(pts,255); d.ellipse([104,104,152,152],0); d.ellipse([116,116,140,140],255)
    elif name=='max_hp':
        d.ellipse([28,40,134,146],255); d.ellipse([122,40,228,146],255); d.polygon([(34,112),(222,112),(128,236)],255); d.rectangle([118,70,138,150],0); d.rectangle([90,100,166,120],0)
    elif name=='dodge':
        for k in range(5): d.polygon([(40+k*14,200-k*34),(230,40+k*6),(60+k*18,214-k*30)],255)
        d.ellipse([196,26,240,70],255)
    rgb=metal(m,(150,140,128),hash(name)%100,s); warm=np.linspace(0,1,s)[None,:,None]*np.array([60,30,0]); rgb=rgb+warm*(np.asarray(m)[...,None]>0)
    edge=ImageChops.subtract(m.filter(ImageFilter.MaxFilter(9)),m); g,ga=glow(m,(255,150,50),6,0.8)
    ol=np.asarray(edge,float)[...,None]/255; rgb=rgb*(1-ol)+ol*np.array([28,20,16]); a=np.maximum(np.maximum(np.asarray(m,float),np.asarray(edge,float)),ga*90)
    rgb=rgb+g*(np.asarray(m.filter(ImageFilter.MaxFilter(9)))[...,None]==0)
    img=Image.fromarray(np.dstack([np.clip(rgb,0,255),np.clip(a,0,255)]).astype('uint8'),'RGBA').resize((64,64),Image.LANCZOS)
    p=f'{OUT}/icon_{name}.webp'; img.save(p,quality=90,method=6); return p,img
def atlas(path_dir,fname,cell,cols,rows,drawfn,clips):
    W,H=cell*cols,cell*rows; A=np.zeros((H,W,3),np.float32)
    for i in range(cols*rows):
        f=drawfn(i,cell); r,c=divmod(i,cols); A[r*cell:(r+1)*cell,c*cell:(c+1)*cell]=f
    os.makedirs(path_dir,exist_ok=True); A=np.clip(A,0,255).astype('uint8')
    # additive: black = no contribution; alpha=luminance for engines needing it
    al=A.max(2); Image.fromarray(np.dstack([A,al]),'RGBA').save(f'{path_dir}/{fname}',quality=85,method=6)
    meta={'cell':[cell,cell],'cols':cols,'rows':rows,'atlas':[W,H],'pivot_px':[cell//2,cell//2],'clips':clips,'maps':{'albedo':fname},'additive':True}
    json.dump(meta,open(f'{path_dir}/frames.json','w'),indent=1); return meta
YY,XX=None,None
def burst(name,ti):
    acc=np.array(TIERS[name][1],float); hot=np.array([255,235,190]) if name!='mythic' else np.array([230,220,255])
    def fn(i,s):
        y,x=np.mgrid[0:s,0:s]-s/2+.5; r=np.hypot(x,y)/(s/2); th=np.arctan2(y,x)
        rev=i<16; t=(i/15) if rev else ((i-16)/16)
        nr=8+4*ti; R=random.Random(ti)
        rays=np.abs(np.cos(th*nr/2+ (t*2*math.pi/nr if not rev else 0)))**(12) 
        if rev:
            e=1-(1-t)**3; ring=np.exp(-((r-e*0.95)/0.06)**2)*(1-t)*1.4
            core=np.exp(-(r/(0.15+0.3*e))**2)*(1.3-0.7*t); ray=rays*np.clip(1-r/(0.2+0.8*e),0,1)*(1-0.4*t)
        else:
            pulse=0.85+0.15*math.sin(t*2*math.pi); ring=np.exp(-((r-0.55)/0.05)**2)*0.35*pulse
            core=np.exp(-(r/0.35)**2)*0.7*pulse; ray=rays*np.clip(1-r/0.9,0,1)*0.6
        v=(core+ray*0.9+ring)[...,None]; img=v*acc+np.clip(v-0.6,0,1)*hot
        # sparkles
        P=Image.new('L',(s,s),0); d=ImageDraw.Draw(P)
        for k in range(20+ti*8):
            a0=R.uniform(0,2*math.pi); sp=R.uniform(.3,1); ph=R.random()
            rr=(t*sp*0.95) if rev else ((ph+t*0.5*sp)%1)*0.85
            px,py=s/2+math.cos(a0)*rr*s/2,s/2+math.sin(a0)*rr*s/2; z=R.choice([1,2,3])
            d.line([(px-z*2,py),(px+z*2,py)],255); d.line([(px,py-z*2),(px,py+z*2)],255)
        sp_=np.asarray(P.filter(ImageFilter.GaussianBlur(.8)),float)[...,None]/255*2
        img=img+sp_*hot
        if name=='mythic':  # void lightning arcs
            L=Image.new('L',(s,s),0); d=ImageDraw.Draw(L); R2=random.Random(i*31)
            for k in range(3 if rev and t<.2 else 2):
                a0=R2.uniform(0,6.28); x0,y0=s/2,s/2
                for j in range(8): rr=(j+1)/8*0.9*s/2; a0+=R2.uniform(-.4,.4); nx,ny=s/2+math.cos(a0)*rr,s/2+math.sin(a0)*rr; d.line([(x0,y0),(nx,ny)],255,2); x0,y0=nx,ny
            l=np.asarray(L.filter(ImageFilter.GaussianBlur(1.5)),float)[...,None]/255; img=img+l*np.array([200,170,255])*1.5
        if name=='legendary':
            f=np.clip(noise(s,3,i)*np.exp(-((r-0.5)/0.3)**2)-0.35,0,1)[...,None]*2*np.array([255,120,20]); img=img+f*(0.6 if rev else 0.4)
        return img*np.clip((1-r)*3,0,1)[...,None]
    d=f'{OUT}/loot_{name}'
    return d,atlas(d,'atlas.webp',256,8,4,fn,{'reveal':{'start':0,'count':16,'fps':24,'loop':False},'loop':{'start':16,'count':16,'fps':12,'loop':True}})
def boss_fn(i,s):
    t=i/16; y,x=np.mgrid[0:s,0:s]-s/2+.5; yy=y-30; r=np.hypot(x/1.0,yy/0.55)/(s/2); th=np.arctan2(yy,x)
    flick=noise(s,4,i%16)*0.5+0.5
    ring=np.exp(-((r-0.8)/0.08)**2)*(0.8+0.2*math.sin(t*6.28))
    flames=np.clip(np.cos(th*9+t*6.28)*0.5+0.5,0,1)**3*np.exp(-((r-0.85)/0.18)**2)*(y<s*0.3)*flick
    img=(ring*0.9+flames*1.3)[...,None]*np.array([220,50,20])+np.clip(ring-0.7,0,1)[...,None]*np.array([255,200,120])
    # crown (top)
    C=Image.new('L',(s,s),0); d=ImageDraw.Draw(C); bob=4*math.sin(t*6.28); cy=48+bob
    d.rectangle([84,cy+22,172,cy+34],255)
    for k,hgt in enumerate([26,38,50,38,26]): cx=92+k*18; d.polygon([(cx-9,cy+22),(cx,cy+22-hgt),(cx+9,cy+22)],255)
    c=np.asarray(C,float)[...,None]/255; g=np.asarray(C.filter(ImageFilter.GaussianBlur(5)),float)[...,None]/255
    sh=np.linspace(1.3,.6,s)[:,None,None]; img=img*(1-c)+c*np.array([255,175,60])*sh+g*np.array([255,120,30])*(0.8+0.3*math.sin(t*12.56))
    gem=Image.new('L',(s,s),0); ImageDraw.Draw(gem).ellipse([122,cy+24,134,cy+33],255); gm=np.asarray(gem.filter(ImageFilter.GaussianBlur(1)),float)[...,None]/255
    return img*(1-gm)+gm*np.array([255,40,30])*1.3
if __name__=='__main__':
    res={'frames':{},'badges':{},'loot_reveal':{},'stat_icons':{}}; prev=[]
    for ti,n in enumerate(ORDER):
        p,f=frame(n,ti); q,b=badge(n,ti); res['frames'][n]=p; res['badges'][n]=q; prev.append((f,b))
    icons=[]
    for n in['attack','ward','crit','max_hp','dodge']: p,im=icon(n); res['stat_icons'][n]=p; icons.append(im)
    bursts=[]
    for ti,n in [(3,'epic'),(4,'legendary'),(5,'mythic')]: d,m=burst(n,ti); res['loot_reveal'][n]={'dir':d,'atlas':d+'/atlas.webp','frames':d+'/frames.json'}; bursts.append(d)
    m=atlas(BOSS,'atlas.webp',256,4,4,boss_fn,{'loop':{'start':0,'count':16,'fps':12,'loop':True}})
    res['boss_overlay']={'dir':BOSS,'atlas':BOSS+'/atlas.webp','frames':BOSS+'/frames.json'}
    # preview
    P=Image.new('RGBA',(6*270+20,880),(18,14,12,255)); dr=ImageDraw.Draw(P)
    for i,(f,b) in enumerate(prev):
        bg=Image.new('RGBA',(256,256),(40,32,26,255)); bg.alpha_composite(f); P.alpha_composite(bg,(10+i*270,10)); P.alpha_composite(b,(10+i*270+96,272)); dr.text((10+i*270,340),ORDER[i],fill=(230,200,150))
    for i,im in enumerate(icons): P.alpha_composite(im,(10+i*90,370))
    for i,d in enumerate(bursts+[BOSS]):
        a=Image.open(d+'/atlas.webp').convert('RGB'); cell=a.crop((256*3,0,256*4,256)) if i<3 else a.crop((0,0,256,256)); loopc=a.crop((0,512,256,768)) if i<3 else a.crop((256*2,0,256*3,256))
        P.paste(cell,(10+i*400,450)); P.paste(loopc,(10+i*400+130,450+128-0)) if False else P.paste(loopc.resize((128,128)),(10+i*400+262,450))
    dr.text((10,720),'rarity frames + badges | stat icons: attack ward crit max_hp dodge | loot reveal epic/legendary/mythic | boss overlay',fill=(230,200,150))
    P.convert('RGB').save(OUT+'/preview.png'); res['preview']=OUT+'/preview.png'
    json.dump(res,open(OUT+'/_build_result.json','w'),indent=1); print('ok')
