# v65 raven packer: per-frame npz (raven_render.py) -> per-view atlases (albedo/normal/emissive, PNG in _png + WebP),
# phone atlases at 50%, frames.json per view + root, thumb.  python3 raven_pack.py <render_dir> <sprite_dir>
import sys, os, json, numpy as np
from PIL import Image
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from raven_common import *
import raven_clips as RC
src,dst=sys.argv[1],sys.argv[2]; meta=json.load(open(f'{src}/meta.json'))
CELL=192; PH=96; COLS=8; RES=meta['res']; ORTHO=meta['ortho']; K=CELL/RES
VIEWS=['side','34','34s','front','back','below']; ORDER=[c for c in RC.ORDER if c in meta['clips']]
FACES={'side':'left','34':'left','34s':'left','front':'front','back':'back','below':'up'}
FACES_NOTE=('side/34/34s art faces image-LEFT (mirror x for the other side: mir = faces==="left" ? rel>0 : rel<0); front = bird flying/looking at the camera, '
  'back = tail to camera (no mirror); below = seen from directly beneath, head toward image-UP, the bird\'s left wing on image-LEFT... '
  'see view_rule')
VIEW_RULE=('flight: camera elevation >60deg below the bird -> below; else angle = camera direction relative to the raven heading: |a|<=30 front, 30-52 34, 52-70 34s '
  '(v65i: 34s = "3/4 near side", rendered from 62deg off the nose at 15deg elevation, every clip incl. perched; 34 stays at 45deg; old rule 30-70 34 still works), 70-115 side (v65c: side art is rendered from 22deg above the horizon and 12deg from behind the beam so the far wing and the tail plane read), 115-150 34 seen from behind is not rendered (use side), >150 back. Mirror x for the other side. Perched: same, below not used.')
PIVOT_RULE=(f'v65e-v65i: 192px cells, ortho camera, nothing cropped. Flight clips (flap, glide, bank_left, bank_right, takeoff, land) share one {ORTHO:.2f} m cell, '
  'pivot = BODY CENTRE (= cell centre). Perched clips (perch_idle, hop, caw) are framed TIGHTER so the bird fills the cell: each clip has its own '
  'clips[c].cell_m (= height_m, metres per cell edge; v65e: ONE value per clip, identical in every view/frames.json file, so the bird keeps its size when views blend) and scale_vs_flight = cell_m / flight cell_m - draw the cell at '
  'cell_m * pixels_per_metre so the raven keeps one world size across clips. v65h: perched clips (side/34/34s/front/back) are rendered from a LEVEL camera (clips[c].cam_elev_deg = 0) so the body+head reads the same height in every view (mask-measured within 1%); flight clips keep 15deg (side 22deg); takeoff/land ease the elevation per frame (cam_elev_deg list) so their perch frames match perch_idle exactly. No runtime change needed. Perched pivot = FEET (v65d: the MEASURED perch contact = centroid of toe/tarsus vertices within 6 mm of the lowest one in perch_idle frame 0, clips[c].pivot_px per view; the near foot can sit a few px below it in elevated views; '
  'hop leaves the feet pivot fixed and the bird rises in the sprite). takeoff/land are body-centred and carry root_offset_m[frame] = [forward, side, up] '
  'metres of the body centre relative to the perch contact point, so the runtime can move the sprite along the real flight path: '
  'takeoff starts on the perch (frame 0 == perch_idle frame 0) and its last frame chains into flap frame 0; land starts from glide frame 0 and ends on perch_idle frame 0.')
PERCH={'perch_idle','hop','caw'}
N=sum(meta['clips'][c]['count'] for c in ORDER); ROWS=(N+COLS-1)//COLS
def clipdict(scale):
    d={}; s=0
    for c in ORDER:
        m=meta['clips'][c]; d[c]={'start':s,'count':m['count'],'fps':m['fps'],'loop':m['loop']}; s+=m['count']
    return d
def save(im,path,lossless=False):
    os.makedirs(os.path.dirname(path),exist_ok=True); Image.fromarray(im).save(path,'WEBP',quality=92,method=6,lossless=lossless,exact=True)   # v65i: exact = keep the bled RGB under alpha 0
info={}
for v in VIEWS:
    if not os.path.isdir(f'{src}/{v}'): continue
    A=[np.zeros((ROWS*sz,COLS*sz,4),np.uint8) for sz in (CELL,CELL,CELL,PH,PH,PH)]
    k=0
    for c in ORDER:
        for i in range(meta['clips'][c]['count']):
            d=np.load(f'{src}/{v}/{c}_{i:02d}.npz'); img=bleed(tone(rim_sheen(d['img'],d['nrm'],k=rim_k(v)),exposure_for(v,c))); a=img[...,3:4]   # v65h: + silhouette rim sheen; v65i: halved/top-only rim + RGB bleed
            nrm=normal_rgba(d['nrm'],a); emi=emissive(eye_emit(d['emi']))   # v65h: stronger ember eye (gain .9 + soft halo)
            r,cc=divmod(k,COLS)
            for j,(m,sz) in enumerate([(img,CELL),(nrm,CELL),(emi,CELL),(img,PH),(nrm,PH),(emi,PH)]):
                t=bleed(resize_premul(m,(sz,sz))) if j in (0,3) else np.array([np.array(Image.fromarray(m[...,q].astype(np.float32),'F').resize((sz,sz),Image.LANCZOS)) for q in range(4)]).transpose(1,2,0)
                if j in (1,4): t[...,3]=resize_premul(img,(sz,sz))[...,3]
                A[j][r*sz:(r+1)*sz,cc*sz:(cc+1)*sz]=to8(t)
            k+=1
    vd=f'{dst}/views/{v}'
    feet=[x*K for x in meta['views'][v]['feet_px']]; cen=[x*K for x in meta['views'][v]['centre_px']]
    for sub,sz,ims in (('',CELL,A[:3]),('phone/',PH,A[3:])):
        f=sz/CELL; os.makedirs(f'{vd}/{sub}',exist_ok=True)
        if sub=='': 
            os.makedirs(f'{dst}/_png/{v}',exist_ok=True)
            for n,im in zip(('albedo','normal','emissive'),ims): Image.fromarray(im).save(f'{dst}/_png/{v}/atlas_{n}.png',optimize=True)
        for n,im in zip(('albedo','normal','emissive'),ims): save(im,f'{vd}/{sub}atlas_{n}.webp')
        cl=clipdict(f)
        for c in ORDER:
            m=meta['clips'][c]
            cl[c]['pivot']='feet' if c in PERCH else 'body'
            cm=m.get('ortho',ORTHO); cm=cm[v] if isinstance(cm,dict) else cm; cl[c]['cell_m']=cm; cl[c]['height_m']=cm; cl[c]['scale_vs_flight']=round(cm/ORTHO,4)
            cl[c]['pivot_px']=[round(x*K*f,2) for x in m['feet_px'][v]] if c in PERCH and 'feet_px' in m else [round(x*f,2) for x in (feet if c in PERCH else cen)]
            if not m['loop'] and m['root_offset_m'][0] is not None: cl[c]['root_offset_m']=m['root_offset_m']
            ev=m.get('elev_deg',{}).get(v)   # v65h: informational - camera elevation the cell was rendered from (perched: 0 = level; takeoff/land: per frame)
            if ev and ev[0] is not None: cl[c]['cam_elev_deg']=ev[0] if c in PERCH else ev
            tl=m.get('tail_lift_deg',{}).get(v)   # v65i: informational - perched tail lift in this view (back only)
            if tl: cl[c]['tail_lift_deg']=tl   # only written when a lift is used (default off)
            rd=m.get('roll_deg',{}).get(v)   # v65i: per-view physical bank roll (deg) that gives the symmetric on-screen wing-line tilt
            if rd is not None: cl[c]['bank_roll_deg']=rd
        fj={'cell':[sz,sz],'cols':COLS,'rows':ROWS,'atlas':[COLS*sz,ROWS*sz],'pivot_px':[round(x*f,2) for x in cen],'clips':cl,
            'maps':{'albedo':'atlas_albedo.webp','normal':'atlas_normal.webp','emissive':'atlas_emissive.webp'},
            'notes':'normal is camera-space +Y up (OpenGL); alpha is in albedo; emissive = ember eye glint only',
            'pivot_rule':PIVOT_RULE,'faces':FACES[v],'faces_note':FACES_NOTE,'view':v,'view_rule':VIEW_RULE,'cell_m':ORTHO,'height_m':ORTHO,
            'cell_m_note':'top-level cell_m/height_m = flight clips; perched clips override with clips[c].cell_m'}
        json.dump(fj,open(f'{vd}/{sub}frames.json','w'),indent=1)
    pm=meta['clips'].get('perch_idle',{}); info[v]={'feet_px':[x*K for x in pm['feet_px'][v]] if 'feet_px' in pm else feet,'centre_px':cen}
# root frames.json (player/horde style: maps point at the 34 view, views{} lists every view)
root=json.load(open(f'{dst}/views/34/frames.json'))
root['maps']={k:'views/34/'+x for k,x in root['maps'].items()}
_old=json.load(open(f'{dst}/frames.json')).get('views',{}) if os.path.exists(f'{dst}/frames.json') else {}   # v65i2: subset pack (render dir has only some views) keeps the other views' entries
root['views']={**_old,**{v:{'dir':f'views/{v}/','cell':[CELL,CELL],'mirror_of':None,'faces':FACES[v],'pivot_feet_px':[round(x,2) for x in info[v]['feet_px']]} for v in info}}
root['views']={v:root['views'][v] for v in VIEWS if v in root['views']}
root['phone']={'note':'views/<v>/phone/ has the same frames.json/maps with 96 px cells (50%); load dir+view.dir+"phone/"'}
root['thumb_clip']='perch_idle'; root['figure_height_m']=0.62; root['wingspan_m']=1.2
root['anim']={'v65i':'v65i: new view 34s (3/4 near side, 62deg off the nose, 15deg up; every clip, own atlases/phone/pivots); 34 and 34s banks use per-view physical rolls (34 -48/+27, 34s -58/+29.6, lights roll with them) so the drawn tilt is symmetric: 34 +47/-47, 34s +56/-56 deg (artroll metric; v65h 34 was +32/-53); rim sheen halved + top edges only (per-view k, 2 px edge luma <=1.25x interior in every view) and straight-alpha RGB bleed into semi/zero-alpha texels (no light fringe on night backgrounds or mip/bilinear downscale; WebP exact); back perched clips keep the v65h poses (a back-only tail lift to show the toes was tested and not shipped: jagged flat tail fan at toe level, more back caw/hop flicker); caw anticipation tested and left off (flicker); all other frames re-packed only (same renders as v65h)','v65h':'v65h: perched clips (perch_idle, hop, caw) rendered from a level camera so the bird keeps one body+head height in every view (v65g: front 0.31 m / side 0.43 / back 0.53 visible height at one cell_m; now equal within 1%); takeoff/land ease the camera elevation between perched and flight; thin up-biased blue-black silhouette rim sheen baked into the albedo + stronger ember eye (soft halo) for night readability; flight loops re-packed only (same renders)','v65g':'v65g: hop half-open wings - upper covert rows (primary, greater, median, tertial coverts) become overlapping, round-tipped, staggered scalloped rows that curve with the wing (hop-only hopcov shape key); no flat covert slabs in the back view; all other clips bit-identical to v65f','v65f':'v65f: perched polish - perch_idle primaries move less during the ruffle + perched-only gloss damping on the folded wing/tail feathers (flicker64 back/side down to v65d levels), shoulder covert tips pressed flush onto the folded wing, hop half-open wings cambered with fanned, separated primaries, QA2 feet check reports the bottom-edge gap to the pivot; flight frames unchanged','v65e':'v65e: perched body slimmed (front width ~0.6 of height, pear taper, folded wings tucked flush - perched-only slim shape key + wing tuck), more upright perch (48deg), flatter crown, head narrower than shoulders, broad deep wedge bill held forward (short wedge from the front) with a nasal-bristle tuft, eyes flush on the head sides, longer shaggy hackle beard, feathered thighs over a shorter visible tarsus, thicker legs/toes; one cell_m per perched clip across all views; flight frames unchanged','v65d':'v65d: folded wing outer edge covered by stepped covert-tip cards (no smooth panel in back view), damped mantle gloss (rougher, less anisotropic coat, less card tilt on the back), eased perch_idle ruffle/look, perched clips framed per view (front tightest), feet pivot = measured perch contact, bank lights lifted in back/below to within 15% of glide','v65c':'v65c: folded wings hug the body (fold shape keys; no squared shoulders), primaries cross over the tail, rounded side-pocket shoulder cover, scalloped scapular rows, shaggy throat + breast, small anisotropic gloss streaks instead of a broad chest sheen; side view 22deg up / 12deg behind (both wings read through the flap); bank light rig rolls with the bank (left/right within ~11% luma); takeoff 27 frames','v65b':'v65b: near-black glossy plumage (blue/violet only in the specular), feathered underwing with coverts, slotted primaries, rounder head + heavy bill, wedge tail fanned in flight, upright perch (~40deg) in tight per-clip framing, smoother takeoff (22 frames)','v65':'v65 full 3D redo: Blender 4.2 Cycles, 88-bone rig, rigid feather cards (10 fingered primaries, 10 secondaries, 3 tertials, 12 tail), '
  'IK legs; loops are pure periodic functions of phase (seamless); see assets/template3d/raven/'}
root.pop('view',None)
json.dump(root,open(f'{dst}/frames.json','w'),indent=1)
# thumb: perch_idle frame 0, 34 view, cropped to the bird (v65i2: kept as is when the 34 view is not in this render dir)
if os.path.exists(f'{src}/34/perch_idle_00.npz'):
  d=np.load(f'{src}/34/perch_idle_00.npz'); t=bleed(tone(rim_sheen(d['img'],d['nrm'],k=rim_k('34')))); ys,xs=np.where(t[...,3]>.02)
  cy,cx=(ys.min()+ys.max())//2,(xs.min()+xs.max())//2; h=int(max(ys.max()-ys.min(),xs.max()-xs.min())*1.15)//2
  p=np.pad(t,((h,h),(h,h),(0,0))); cr=p[cy:cy+2*h,cx:cx+2*h]
  save(to8(resize_premul(cr,(128,128))),f'{dst}/thumb.webp')
print('PACKED',dst,'frames',N,'rows',ROWS)
