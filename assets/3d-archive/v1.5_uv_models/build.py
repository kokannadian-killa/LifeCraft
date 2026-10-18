import numpy as np, trimesh, json, os, io, struct
from PIL import Image, ImageDraw, ImageFilter
exec(open('lib.py').read())   # pnoise, cells, rows, colorize, normal (periodic -> seamless)
from trimesh.creation import box, cylinder, cone, icosphere
tf=trimesh.transformations
N=512; OUT='textures'; MP='../art-drop/map-pack'; os.makedirs(MP,exist_ok=True)
def lift(a,g=1.0): return a  # placeholder
TEX={}  # name -> dict(albedo PIL, normal PIL|None, rough PIL|None, tile m, alpha bool)
def add(name,h,alb,tile,rough=True,alpha=None):
    im=Image.fromarray(alb)
    if alpha is not None: im=im.convert('RGBA'); im.putalpha(Image.fromarray((alpha*255).astype(np.uint8)))
    TEX[name]=dict(a=im,n=Image.fromarray(normal(h)),r=Image.fromarray((180-h*90).astype(np.uint8)) if rough else None,tile=tile,alpha=alpha is not None)
y,x=np.mgrid[0:N,0:N]
g=np.clip(cells(110)/7,0,1); add('cobblestone',g*.7+pnoise(3)*.3,colorize(g*.65+pnoise(2)*.35,(58,60,46),(150,142,126)),2.0)
d=pnoise(5)*.6+pnoise(1.2)*.4; add('dirt_path',d,colorize(d,(62,48,34),(132,106,78)),2.0)
gr=pnoise(1)*.6+pnoise(12)*.4; add('dead_grass',gr,colorize(gr,(52,52,34),(122,112,72)),3.0)
w=pnoise(25)*.6+pnoise(4)*.4; add('marsh_water',w*.3,colorize(w,(34,50,44),(86,104,88)),4.0)
pl=np.clip(np.minimum(x%64,64-x%64)/3,0,1)*1.0; grain=np.abs(np.sin(y/N*2*np.pi*7+pnoise(30)*6))*.4+pnoise(2)*.3
add('plank_wall',pl*.6+grain*.4,colorize(pl*.4+grain*.6,(62,48,36),(140,112,84)),2.0)
s=np.clip(rows(64,128)/5,0,1); mo=pnoise(15)>.55; ms=colorize(s*.4+pnoise(4)*.6,(78,78,74),(158,154,144)); ms[mo]=(ms[mo]*.5+np.array([60,80,36])*.5).astype(np.uint8)
add('mossy_stone_wall',s*.7+pnoise(2)*.3,ms,2.0)
p=pnoise(6)*.6+pnoise(1.2)*.4; cr=(cells(40)<1.2)*.5; add('cracked_plaster',p-cr*.4,colorize(p-cr,(110,100,84),(196,184,160)),2.0)
sh=np.clip(rows(40,56)/4,0,1); add('shingle_roof',sh*.7+pnoise(2)*.3,colorize(sh*.5+pnoise(3)*.5,(48,42,38),(118,104,92)),2.0)
th=np.abs(np.sin(x/N*2*np.pi*90+pnoise(20)*8))*.5+pnoise(6)*.3+np.clip(rows(96,N,False)/6,0,1)*.2; add('thatch_roof',th,colorize(th,(80,66,40),(170,144,96)),2.0)
bk=pnoise(1.5)*.4+np.abs(np.sin(x/N*2*np.pi*14+pnoise(40)*5))*.6; add('tree_bark',bk,colorize(bk,(44,38,32),(118,104,90)),1.0)
hd=pnoise(1)*.5+pnoise(3)*.5; add('hedge',hd,colorize(hd,(34,44,26),(96,112,64)),1.5)
# door (not tiling; 1x2 m)
dh=np.clip(np.minimum(x%128,128-x%128)/3,0,1)*.6+np.abs(np.sin(y/N*2*np.pi*6+pnoise(30)*4))*.4
door=colorize(dh,(60,44,30),(138,104,72)); door[(abs(y-140)<10)|(abs(y-380)<10)]=[52,50,48]; door[(abs(y-260)<14)&(abs(x-420)<14)]=[150,130,80]
add('wood_door',dh,door,1.0)
# decals with alpha
def decal(name,lit):
    a=np.zeros((N,N),float); a[60:452,96:416]=1; frame=np.zeros((N,N),bool); frame[60:452,96:416]=True; frame[80:432,116:396]=False
    img=np.zeros((N,N,3),np.uint8)+np.array([70,54,40],np.uint8); h=np.zeros((N,N))
    inner=(~frame)&(a>0)
    if lit:
        gl=np.exp(-((x-256)**2+(y-280)**2)/(2*110**2)); img[inner]=colorize(gl,(70,40,18),(255,196,110))[inner]
        bar=inner&((abs(x-256)<6)|(abs(y-256)<6)); img[bar]=[50,38,28]
    else:
        img[inner]=[20,18,16]; 
        for k,yy in enumerate((120,230,340)):
            b=inner&(abs(y-yy-(x-256)*.15*(k-1))<34); img[b]=colorize(pnoise(2),(80,62,44),(140,112,80))[b]; h[b]=.8
    img[frame]=[84,66,48]; h[frame]=1; add(name,h,img,1.0,alpha=a)
decal('window_boarded',0); decal('window_candlelit',1)
# picket fence alpha (tiles horizontally, 2m wide x 1m)
fa=np.zeros((N,N)); 
for c in range(8):
    cx=c*64+32; fa[(abs(x-cx)<20)&(y>100)]=1; fa[(abs(x-cx)<20-(110-y)*.5)&(y<=110)&(y>60)]=1
fa[(abs(y-200)<14)|(abs(y-400)<14)]=1; add('picket_fence',pnoise(2),colorize(pnoise(1.5),(96,84,70),(170,156,136)),2.0,alpha=fa)
# tree silhouette cards
rng=np.random.default_rng(3)
for t in range(3):
    im=Image.new('L',(N,N),0); dr=ImageDraw.Draw(im)
    def br(x0,y0,ang,L,wd,dep):
        x1=x0+np.cos(ang)*L; y1=y0-np.sin(ang)*L; dr.line([x0,y0,x1,y1],fill=255,width=max(1,int(wd)))
        if dep: [br(x1,y1,ang+rng.uniform(-.7,.7),L*rng.uniform(.6,.8),wd*.65,dep-1) for _ in range(2+(rng.random()<.3))]
    br(256,510,np.pi/2+rng.uniform(-.1,.1),130+t*15,26,6); al=np.array(im.filter(ImageFilter.GaussianBlur(.8)))/255
    TEX[f'tree_card_{t+1}']=dict(a=Image.fromarray(np.dstack([colorize(pnoise(2),(40,36,32),(96,86,76)),(al*255).astype(np.uint8)]),'RGBA'),n=None,r=None,tile=6.0,alpha=True)
def save(d,name,t):
    os.makedirs(d,exist_ok=True); out={}
    for k,im in (('albedo',t['a']),('normal',t['n']),('roughness',t['r'])):
        if im is None: continue
        if t['alpha'] and k=='albedo': p=f'{d}/{name}_{k}.webp'; im.save(p,quality=82)
        else: p=f'{d}/{name}_{k}.jpg'; im.convert('RGB' if k!='roughness' else 'L').save(p,quality=84)
        out[k]=p
    return out
art_tex=['cobblestone','dirt_path','dead_grass','marsh_water','plank_wall','mossy_stone_wall','shingle_roof','thatch_roof','window_boarded','window_candlelit']
ART={'textures':{},'models':{},'hordes':{}}; MAP={}
for k in art_tex: ART['textures'][k]=save(OUT,k,TEX[k])|{'tile_m':TEX[k]['tile'],'px':N}
for k in TEX: MAP[k]=save(MP+'/textures',k,TEX[k])|{'tile_m':TEX[k]['tile'],'px':N}
# ---------- UV-textured models ----------
SMALL={k:v['a'].resize((256,256)) for k,v in TEX.items()}
def uvmesh(m,tex,tile=None):
    m=m.copy(); m.unmerge_vertices(); tile=tile or TEX[tex]['tile']
    n=np.abs(m.face_normals); ax=np.argmax(n,1); v=m.vertices; uv=np.zeros((len(v),2))
    for fi,f in enumerate(m.faces):
        a=ax[fi]; i,j=[(1,2),(0,2),(0,1)][a]; uv[f]=v[f][:,[i,j]]/tile
    mat=trimesh.visual.material.PBRMaterial(baseColorTexture=SMALL[tex],metallicFactor=0,roughnessFactor=.9,alphaMode='MASK' if TEX[tex]['alpha'] else None,name=tex)
    m.visual=trimesh.visual.TextureVisuals(uv=uv,material=mat); return m
def mv(m,x=0,y=0,z=0,rz=0,rx=0,ry=0):
    m=m.copy()
    for a,ax in ((rx,[1,0,0]),(ry,[0,1,0]),(rz,[0,0,1])):
        if a: m.apply_transform(tf.rotation_matrix(a,ax))
    m.apply_translation([x,y,z]); return m
def prism(w,d,h,z):  # gable roof, along x
    v=np.array([[-w,-d,z],[w,-d,z],[w,d,z],[-w,d,z],[-w,0,z+h],[w,0,z+h]]);f=[[0,1,5],[0,5,4],[2,3,4],[2,4,5],[1,2,5],[3,0,4],[0,3,2],[0,2,1]]
    return trimesh.Trimesh(v,f,process=False)
def tree(seed):
    r=np.random.default_rng(seed); P=[uvmesh(mv(cone(.28,4.5+seed,8),z=0),'tree_bark')]
    for i in range(5):
        a=r.uniform(0,6.28); L=r.uniform(1,2); b=cone(.08,L,6); b.apply_transform(tf.rotation_matrix(r.uniform(.6,1.1),[np.cos(a),np.sin(a),0]))
        P.append(uvmesh(mv(b,z=1.6+i*.5),'tree_bark'))
    return P
fence=lambda:[uvmesh(mv(box([.1,.1,1.1]),x=x,z=.55),'plank_wall') for x in(-1,1)]+[uvmesh(mv(box([2.1,.04,1]),z=.5),'picket_fence',2.0)]
hedge=lambda:[uvmesh(mv(box([2,.8,1.2]),z=.6),'hedge')]
lamp=lambda:[uvmesh(mv(cylinder(.06,3,8),z=1.5),'plank_wall'),uvmesh(mv(box([.6,.06,.06]),x=.3,z=2.95),'plank_wall'),uvmesh(mv(box([.25,.25,.35]),x=.55,z=2.7),'window_candlelit',.3)]
well=lambda:[uvmesh(trimesh.creation.annulus(.7,1.0,.8,sections=14).apply_translation([0,0,.4]),'mossy_stone_wall'),uvmesh(mv(box([.1,.1,2]),x=-.85,z=1),'plank_wall'),uvmesh(mv(box([.1,.1,2]),x=.85,z=1),'plank_wall'),uvmesh(prism(1.1,.8,.6,2),'shingle_roof')]
stall=lambda:[uvmesh(mv(box([2,1,.9]),z=.45),'plank_wall')]+[uvmesh(mv(box([.1,.1,2.3]),x=x,y=y,z=1.15),'plank_wall') for x in(-1,1) for y in(-.5,.5)]+[uvmesh(prism(1.2,.75,.5,2.3),'thatch_roof')]
chapel=lambda:[uvmesh(mv(box([8,5,5]),z=2.5),'mossy_stone_wall'),uvmesh(prism(4.3,2.8,3,5),'shingle_roof'),uvmesh(mv(box([1.6,1.6,9]),x=-4,z=4.5),'mossy_stone_wall'),uvmesh(mv(cone(1.2,3,4,),x=-4,z=9,rz=.785),'shingle_roof'),uvmesh(mv(box([1.2,.02,2.2]),x=0,y=-2.51,z=1.1),'window_candlelit',1.2)]
chest=lambda:[uvmesh(mv(box([1,.6,.5]),z=.25),'plank_wall',.5),uvmesh(mv(cylinder(.3,1,10).apply_transform(tf.rotation_matrix(np.pi/2,[0,1,0])),z=.5),'plank_wall',.5),uvmesh(mv(box([1.04,.64,.08]),z=.32),'mossy_stone_wall',.5)]
def camp():
    P=[uvmesh(mv(cone(1.4,2.4,6),x=-1.5),'thatch_roof'),uvmesh(mv(cone(1.1,2,6),x=1.6,y=.8),'thatch_roof'),uvmesh(trimesh.creation.annulus(.3,.55,.2,sections=10).apply_translation([0,-1,.1]),'mossy_stone_wall')]
    for a in range(5): P.append(uvmesh(mv(cylinder(.05,1,5),y=-1,z=.15,rx=np.pi/2,rz=a*1.25),'tree_bark'))
    P.append(uvmesh(mv(cylinder(.05,2.6,6),x=0,y=1.2,z=1.3),'tree_bark')); return P
def grave(): return [uvmesh(mv(box([.6,.15,.8]),z=.4),'mossy_stone_wall',1),uvmesh(mv(cylinder(.3,.15,10,).apply_transform(tf.rotation_matrix(np.pi/2,[1,0,0])),z=.8),'mossy_stone_wall',1)]
cart=lambda:[uvmesh(mv(box([1.8,1,.4]),z=.7),'plank_wall',1)]+[uvmesh(mv(cylinder(.4,.08,10).apply_transform(tf.rotation_matrix(np.pi/2,[1,0,0])),x=x,y=y,z=.4),'plank_wall',1) for x in(-.5,.5) for y in(-.55,.55)]+[uvmesh(mv(box([1.6,.06,.06]),x=1.6,z=.6),'plank_wall',1)]
barrel=lambda:[uvmesh(mv(cylinder(.32,.9,10),z=.45),'plank_wall',1),uvmesh(mv(cylinder(.34,.06,10),z=.2),'mossy_stone_wall',1),uvmesh(mv(cylinder(.34,.06,10),z=.7),'mossy_stone_wall',1)]
def body(skin,cloth,s=1,lean=0):
    P={'torso':uvmesh(mv(box([.5*s,.3*s,.7*s]),y=lean,z=1.25*s),cloth,1),'head':uvmesh(icosphere(1,.18*s).apply_translation([0,lean*1.3,1.8*s]),skin,1),
       'leg_l':uvmesh(mv(box([.18*s,.2*s,.85*s]),x=-.15*s,z=.43*s),cloth,1),'leg_r':uvmesh(mv(box([.18*s,.2*s,.85*s]),x=.15*s,z=.43*s),cloth,1),
       'arm_l':uvmesh(mv(box([.14*s,.14*s,.7*s]),x=-.35*s,y=lean,z=1.2*s),skin,1),'arm_r':uvmesh(mv(box([.14*s,.14*s,.7*s]),x=.35*s,y=lean,z=1.2*s),skin,1)}
    return P
H={}
H['horde_ash_walkers']=body('tree_bark','cracked_plaster',1,-.12)|{'ember':uvmesh(mv(box([.3,.02,.3]),y=-.28,z=1.3),'window_candlelit',.3)}
H['horde_bone_file']=body('cracked_plaster','cracked_plaster',.95)|{'spear':uvmesh(mv(cylinder(.03,2.2,6),x=.5,z=1.1),'tree_bark'),'shield':uvmesh(mv(cylinder(.3,.06,10),x=-.5,y=-.15,z=1.2,rx=np.pi/2),'plank_wall',1)}
H['horde_iron_shades']=body('mossy_stone_wall','shingle_roof',1.1)|{'blade':uvmesh(mv(box([.06,.06,1.3]),x=.5,y=-.2,z=.9),'mossy_stone_wall',1),'pauldrons':uvmesh(mv(box([.75,.36,.14]),z=1.8),'shingle_roof',1)}
H['horde_moss_court']=body('hedge','tree_bark',1.05)|{f'crown_{i}':uvmesh(mv(cone(.06,.35,5),x=x,z=1.98),'tree_bark') for i,x in enumerate((-.12,0,.12))}
def export(parts,path,anim=False):
    sc=trimesh.Scene()
    items=parts.items() if isinstance(parts,dict) else enumerate(parts)
    for k,g in items: sc.add_geometry(g,node_name=str(k),geom_name=str(k))
    sc.apply_transform(tf.rotation_matrix(-np.pi/2,[1,0,0]))  # Z-up -> Y-up
    sc.export(path)
    if anim: add_idle(path)
    return sc.bounds
def add_idle(path):
    import pygltflib as G
    g=G.GLTF2().load(path); s=g.scenes[g.scene or 0]; g.nodes.append(G.Node(name='rig',children=list(s.nodes))); ri=len(g.nodes)-1; s.nodes=[ri]
    t=np.linspace(0,2,9,dtype=np.float32); tr=np.stack([np.zeros_like(t),.04*np.sin(t*np.pi),np.zeros_like(t)],1).astype(np.float32)
    ang=.04*np.sin(t*np.pi+1); rot=np.stack([np.zeros_like(t),np.zeros_like(t),np.sin(ang/2),np.cos(ang/2)],1).astype(np.float32)
    blob=g.binary_blob(); base=len(blob); data=t.tobytes()+tr.tobytes()+rot.tobytes(); g.set_binary_blob(blob+data); g.buffers[0].byteLength=base+len(data)
    def acc(off,n,typ,mn=None,mx=None):
        g.bufferViews.append(G.BufferView(buffer=0,byteOffset=base+off,byteLength=n)); g.accessors.append(G.Accessor(bufferView=len(g.bufferViews)-1,componentType=G.FLOAT,count=len(t),type=typ,min=mn,max=mx)); return len(g.accessors)-1
    a0=acc(0,t.nbytes,'SCALAR',[0.],[2.]); a1=acc(t.nbytes,tr.nbytes,'VEC3'); a2=acc(t.nbytes+tr.nbytes,rot.nbytes,'VEC4')
    g.animations.append(G.Animation(name='idle',samplers=[G.AnimationSampler(input=a0,output=a1),G.AnimationSampler(input=a0,output=a2)],
        channels=[G.AnimationChannel(sampler=0,target=G.AnimationChannelTarget(node=ri,path='translation')),G.AnimationChannel(sampler=1,target=G.AnimationChannelTarget(node=ri,path='rotation'))]))
    g.save_binary(path)
MODELS={'dead_tree_1':tree(0),'dead_tree_2':tree(1),'dead_tree_3':tree(2),'fence_segment':fence(),'hedge':hedge(),'lamp_post':lamp(),'well':well(),'market_stall':stall(),'chapel':chapel(),'cache_chest':chest(),'horde_camp':camp()}
PROPS=lambda:{'gravestone':grave(),'lantern_post':lamp(),'well':well(),'cart':cart(),'barrel':barrel()}
def rec(path,b,kind,anim=False):
    sz=np.round(b[1]-b[0],2).tolist(); return {'file':path,'type':kind,'size_m':{'x':sz[0],'y_up':sz[1],'z':sz[2]},'kb':round(os.path.getsize(path)/1024,1),'animated':anim}
for k,p in MODELS.items(): ART['models'][k]=rec(f'models/{k}.glb',export(p,f'models/{k}.glb'),'glb model')
for k,p in H.items(): ART['hordes'][k]=rec(f'hordes/{k}.glb',export(p,f'hordes/{k}.glb',True),'glb horde (separate parts + idle anim)',True)
os.makedirs(MP+'/props',exist_ok=True); MPP={}
SMALL.update({k:v.resize((160,160)) for k,v in SMALL.items()}); PROPS=PROPS()
for k,p in PROPS.items(): MPP[k]=rec(f'{MP}/props/{k}.glb',export(p,f'{MP}/props/{k}.glb'),'glb prop')
for sec in ART['textures'].values(): sec['kb']={k:round(os.path.getsize(v)/1024,1) for k,v in sec.items() if isinstance(v,str)}
json.dump(ART,open('manifest.json','w'),indent=1)
json.dump({'textures':MAP,'props':MPP},open(MP+'/manifest.json','w'),indent=1)
# previews
def sheet(names,path,cols=5,src=TEX):
    W=220; im=Image.new('RGB',(cols*W,((len(names)+cols-1)//cols)*(W+20)),(40,36,32)); d=ImageDraw.Draw(im)
    for i,n in enumerate(names):
        a=src[n]['a'].resize((W-10,W-10)); bg=Image.new('RGBA',a.size,(70,62,54,255)); bg.alpha_composite(a.convert('RGBA'))
        im.paste(bg.convert('RGB'),((i%cols)*W+5,(i//cols)*(W+20)+5)); d.text(((i%cols)*W+8,(i//cols)*(W+20)+W-4),n,fill=(230,210,170))
    im.save(path)
sheet(art_tex,'previews/textures.png'); sheet(list(TEX),MP+'/preview.png',6)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from mpl_toolkits.mplot3d.art3d import Poly3DCollection
def render(d,path,cols):
    fig=plt.figure(figsize=(4*cols,4*((len(d)+cols-1)//cols)),facecolor='#2a2622')
    for i,(k,parts) in enumerate(d.items()):
        ax=fig.add_subplot((len(d)+cols-1)//cols,cols,i+1,projection='3d'); ax.set_facecolor('#2a2622')
        ps=list(parts.values()) if isinstance(parts,dict) else parts
        for m in ps:
            img=np.asarray(m.visual.material.baseColorTexture.convert('RGB'))/255; uv=m.visual.uv[m.faces].mean(1)%1
            col=img[((1-uv[:,1])*255).astype(int),(uv[:,0]*255).astype(int)]
            ax.add_collection3d(Poly3DCollection(m.triangles,facecolors=col,edgecolor=(0,0,0,.15),linewidth=.2))
        b=trimesh.util.concatenate(ps).bounds; c=b.mean(0); r=np.ptp(b,0).max()/2
        ax.set_xlim(c[0]-r,c[0]+r);ax.set_ylim(c[1]-r,c[1]+r);ax.set_zlim(c[2]-r,c[2]+r);ax.view_init(20,-60);ax.axis('off');ax.set_title(k,color='#e6d2aa')
    plt.savefig(path,dpi=70,facecolor='#2a2622'); plt.close()
render(MODELS,'previews/models.png',6); render(H,'previews/hordes.png',4)
