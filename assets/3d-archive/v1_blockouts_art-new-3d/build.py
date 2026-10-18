import numpy as np, trimesh, json, os
from PIL import Image
from trimesh.creation import box, cylinder, cone, icosphere
R=np.random.default_rng(7); N=512
def pnoise(scale,n=N):  # periodic noise via FFT filter -> seamless
    f=np.fft.fftfreq(n)[:,None]**2+np.fft.fftfreq(n)[None,:]**2
    s=np.fft.ifft2(np.fft.fft2(R.standard_normal((n,n)))*np.exp(-f*(scale**2))).real
    return (s-s.min())/(np.ptp(s)+1e-9)
def cells(k,n=N):  # periodic voronoi distance -> stones
    pts=R.random((k,2))*n; y,x=np.mgrid[0:n,0:n]; d1=np.full((n,n),1e9); d2=d1.copy()
    for px,py in pts:
        for ox in(-n,0,n):
            for oy in(-n,0,n):
                d=np.hypot(x-px-ox,y-py-oy); m=d<d1; d2=np.where(m,d1,np.minimum(d2,d)); d1=np.where(m,d,d1)
    return d2-d1
def rows(h,brick,off=True,n=N):
    y,x=np.mgrid[0:n,0:n]; r=y//h; xs=(x+(r%2)*brick//2*off)%brick; return np.minimum(np.minimum(y%h,h-y%h),np.minimum(xs,brick-xs))
def colorize(h,c0,c1):
    c0,c1=np.array(c0),np.array(c1); return (c0+(c1-c0)*h[...,None]).clip(0,255).astype(np.uint8)
def normal(h,s=4):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*s
    v=np.dstack([-dx,-dy,np.ones_like(h)]); v/=np.linalg.norm(v,axis=2,keepdims=True); return ((v*.5+.5)*255).astype(np.uint8)
T={}
g=cells(90); st=np.clip(g/8,0,1); T['cobble']=(st*.7+pnoise(3)*.3, colorize(st*.6+pnoise(2)*.4,(35,40,25),(115,108,96)))
p=pnoise(6)*.6+pnoise(1.5)*.4; T['wall']=(p, colorize(p,(120,110,92),(200,190,165)))
r=np.clip(rows(32,48)/4,0,1); T['roof']=(r*.7+pnoise(2)*.3, colorize(r*.5+pnoise(3)*.5,(25,22,18),(80,70,58)))
l=pnoise(4); T['deadwoods']=(l, colorize(l*.6+pnoise(1)*.4,(25,18,12),(95,70,45)))
m=pnoise(10)*.5+pnoise(1.2)*.5; T['moss']=(m, colorize(m,(28,32,16),(85,100,40)))
w=pnoise(20)*.7+pnoise(5)*.3; T['water']=(w*.3, colorize(w,(10,20,16),(45,65,50)))
s=np.clip(rows(64,128)/5,0,1); T['stone']=(s*.7+pnoise(2)*.3, colorize(s*.4+pnoise(4)*.6,(55,55,55),(140,138,130)))
pl=np.clip(np.minimum(np.arange(N)%64,64-np.arange(N)%64)/3,0,1)[:,None]*np.ones((1,N)); gr=pnoise(1)*.3+np.abs(np.sin(np.arange(N)[None,:]/N*2*np.pi*9+pnoise(30)*6))*.3
T['wood']=(pl*.7+gr*.3, colorize(pl*.5+gr*.5,(30,22,16),(95,72,50)))
for k,(h,a) in T.items():
    Image.fromarray(a).save(f'textures/{k}_albedo.png'); Image.fromarray(normal(h)).save(f'textures/{k}_normal.png')
# ---- models
C=lambda m,c:(setattr(m.visual,'face_colors',c+[255]),m)[1]
def mv(m,x=0,y=0,z=0,rz=0):
    if rz: m.apply_transform(trimesh.transformations.rotation_matrix(rz,[0,0,1]))
    m.apply_translation([x,y,z]); return m
WALL=[150,138,115];ROOF=[55,45,38];WOOD=[80,60,42];STONE=[105,103,98];DARK=[30,28,26]
def roof(w,d,h,z):
    v=np.array([[-w,-d,z],[w,-d,z],[w,d,z],[-w,d,z],[-w,0,z+h],[w,0,z+h]]);f=[[0,1,5],[0,5,4],[2,3,4],[2,4,5],[1,2,5],[3,0,4],[0,3,2],[0,2,1]]
    return C(trimesh.Trimesh(v,f),ROOF)
def cottage(w,d,h,sag):
    p=[C(mv(box([2*w,2*d,h]),z=h/2),WALL),roof(w*1.15,d*1.2,h*.8,h),C(mv(box([.5,.05,.9]),y=-d-.01,z=.45),DARK),C(mv(box([.4,.05,.4]),x=w*.5,y=-d-.01,z=h*.6),DARK),C(mv(box([.3,.3,h*.6]),x=-w*.5,z=h*1.5),STONE)]
    for b in p[:2]:
        b.vertices[:,0]+=np.sin(b.vertices[:,2]*3)*sag
    return p
def tree():
    p=[C(cylinder(.15,3,8),WOOD)];p[0].apply_translation([0,0,1.5])
    for i,a in enumerate([.6,2.2,3.8,5]):
        b=C(cylinder(.05,1.4,6),WOOD); b.apply_transform(trimesh.transformations.rotation_matrix(.8,[np.cos(a),np.sin(a),0])); mv(b,z=1.8+i*.3); p.append(b)
    return p
fence=lambda:[C(mv(box([.1,.1,1]),x=x,z=.5),WOOD) for x in(-1,0,1)]+[C(mv(box([2.2,.05,.1]),z=z),WOOD) for z in(.4,.8)]
chest=lambda:[C(mv(box([1,.6,.5]),z=.25),WOOD),C(mv(cylinder(.3,1,12,).apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[0,1,0])),z=.5),WOOD),C(mv(box([1.02,.62,.08]),z=.3),[160,130,60]),C(mv(box([.15,.05,.2]),y=-.32,z=.45),[200,170,70])]
stall=lambda:[C(mv(box([2,1,.8]),z=.4),WOOD)]+[C(mv(box([.1,.1,2.2]),x=x,y=y,z=1.1),WOOD) for x in(-1,1) for y in(-.5,.5)]+[roof(1.2,.7,.4,2.2).apply_transform(np.eye(4)) or roof(1.2,.7,.4,2.2)]
def banner(): 
    p=[C(mv(cylinder(.05,3,8),z=1.5),WOOD),C(mv(box([1.2,.05,.06]),z=2.9),WOOD),C(mv(box([1,.02,1.6]),y=.04,z=2),[110,20,20])]
    v=p[2].vertices; v[:,1]+=np.sin(v[:,0]*4)*.05; return p
potion=lambda:[C(icosphere(2,.25).apply_translation([0,0,.25]),[150,25,40]),C(mv(cylinder(.08,.25,10),z=.55),[150,25,40]),C(mv(cylinder(.09,.08,10),z=.7),WOOD)]
disc=lambda:[C(cylinder(6,.3,48).apply_translation([0,0,-.15]),STONE),C(cylinder(5,.32,48).apply_translation([0,0,-.15]),[70,66,58])]
ruins=lambda:[C(mv(box([.6,.6,h]),x=x,z=h/2),STONE) for x,h in((-2,3),(-.7,1.6),(.7,2.4),(2,.9))]+[C(mv(box([2.2,.6,.4]),x=-1.35,z=3.2),STONE)]
def rocks():
    p=[]
    for i in range(4):
        r=icosphere(1,.5+R.random()*.4); r.vertices*=1+R.random(r.vertices.shape)*.25; p.append(C(mv(r,x=i*1.2-1.8,z=.2),[85+i*8,82+i*8,78]))
    return p
def humanoid(col,scale=1,lean=0,extra=()):
    s=scale;p=[C(mv(box([.5*s,.3*s,.7*s]),z=1.25*s),col),C(icosphere(1,.18*s).apply_translation([0,lean,1.8*s]),col)]
    for x in(-.15,.15): p.append(C(mv(box([.18*s,.2*s,.8*s]),x=x*s,z=.4*s),col))
    for x in(-.35,.35): p.append(C(mv(box([.14*s,.14*s,.65*s]),x=x*s,y=lean*.5,z=1.25*s),col))
    return p+list(extra)
hordes={'horde_ash_walker':humanoid([60,45,40],1,.15,[C(mv(box([.3,.02,.3]),y=-.16,z=1.3),[220,90,20])]),
 'horde_bone_file':humanoid([210,200,175],.95,0,[C(mv(cylinder(.03,2.2,6),x=.45,z=1.1),WOOD),C(mv(cylinder(.3,.06,12).apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0])),x=-.45,y=-.15,z=1.2),[190,180,150])]),
 'horde_iron_shade':humanoid([40,40,46],1.1,0,[C(mv(box([.06,.06,1.3]),x=.45,y=-.2,z=.9),[150,150,160]),C(mv(box([.7,.35,.12]),z=1.65*1.1),[55,55,62])]),
 'horde_moss_court':humanoid([50,70,30],1.05,0,[C(mv(cone(.12,.35,6),x=x,z=2.0),WOOD) for x in(-.12,0,.12)])}
M={'cottage_a':cottage(1.5,1.1,1.8,0),'cottage_b':cottage(2,1.2,2.2,.06),'cottage_c':cottage(1.2,1.2,1.5,.12),'dead_tree':tree(),'fence':fence(),'cache_chest':chest(),'market_stall':stall(),'guild_banner':banner(),'potion':potion(),'arena_ground_disc':disc(),'arena_ruins':ruins(),'arena_rocks':rocks(),'hero_base':humanoid([120,110,100]),**hordes}
for k,parts in M.items():
    sc=trimesh.Scene(); [sc.add_geometry(g,node_name=f'{k}_{i}') for i,g in enumerate(parts)]; sc.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0])); sc.export(f'models/{k}.glb')
# preview
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from mpl_toolkits.mplot3d.art3d import Poly3DCollection
fig=plt.figure(figsize=(20,12),facecolor='#151310')
for i,(k,parts) in enumerate(M.items()):
    ax=fig.add_subplot(3,6,i+1,projection='3d'); ax.set_facecolor('#151310')
    m=trimesh.util.concatenate(parts); ax.add_collection3d(Poly3DCollection(m.triangles,facecolors=m.visual.face_colors/255,edgecolor=(0,0,0,.2),linewidth=.2))
    b=m.bounds; c=b.mean(0); r=np.ptp(b,0).max()/2; ax.set_xlim(c[0]-r,c[0]+r);ax.set_ylim(c[1]-r,c[1]+r);ax.set_zlim(c[2]-r,c[2]+r); ax.view_init(22,-60); ax.axis('off'); ax.set_title(k,color='#d8c9a8',fontsize=9)
ax=fig.add_subplot(3,6,18); ax.imshow(np.vstack([np.hstack([T[k][1][:128,:128] for k in list(T)[j:j+4]]) for j in(0,4)])); ax.axis('off'); ax.set_title('textures',color='#d8c9a8')
plt.savefig('preview.png',dpi=80,facecolor='#151310')
man={'textures':{k:{'albedo':f'textures/{k}_albedo.png','normal':f'textures/{k}_normal.png','size':N,'tileable':True,'hook':'realm3d.js makeTextures() T.'+{'cobble':'cobble','wall':'wall','roof':'roof','deadwoods':'ground','moss':'grass','water':'marsh','stone':'stone','wood':'fence'}[k]} for k in T},
 'models':{k:{'file':f'models/{k}.glb','units':'metres, Y-up, origin at ground centre','tris':int(sum(len(p.faces) for p in v)),'hook':('battle scene (battle.js) via GLTFLoader' if k.startswith(('arena','horde','hero')) else 'realm3d.js world instancing')} for k,v in M.items()}}
json.dump(man,open('manifest.json','w'),indent=1); print(len(T),len(M))
