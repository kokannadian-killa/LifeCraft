#!/usr/bin/env python3
"""Artbot2: set "faces" on every Artbot2 frames.json (root, views/<v>/ and phone/).
Derivation for build25d_props.py renders (spritekit.camera yaw=45, ortho): the camera sits at +x/-y, so camera-right = (+0.71,+0.71,0).
The model's front faces -Y (front view = root yaw 45 shows it to the camera). The side view (root yaw 135) turns the front to (+0.71,+0.71),
which is camera-right, and the 34 view (yaw 90) turns it to (+1,0), which is right and toward the camera. So 34/side art faces image-RIGHT.
The painted-over v11+ sheets keep that orientation. Single-view sprites (trees, radial props, additive haunts) get "front",
except haunts_ab2/ghost_wagon, which is drawn side-on with the horse at image-right: "right"."""
import json,glob,os
SP=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','assets','sprites')
NOTE='Artbot2 build25d camera: 34/side art faces image-RIGHT (model front -Y; side view turns it to camera-right). Show un-mirrored when the camera sees the object moving/facing screen-right.'
n=0; ch=0
for rf in sorted(glob.glob(f'{SP}/*/*/frames.json')):
    d=os.path.dirname(rf); r=json.load(open(rf))
    if r.get('author')!='Artbot2': continue
    views=r.get('views'); vl=list(views) if isinstance(views,dict) else (views or ['front'])
    rel=os.path.relpath(d,SP)
    face='right' if (len(vl)>1 or rel=='haunts_ab2/ghost_wagon') else 'front'
    for f in [rf]+glob.glob(f'{d}/views/*/frames.json')+glob.glob(f'{d}/views/*/phone/frames.json')+glob.glob(f'{d}/phone/frames.json'):
        j=json.load(open(f)); n+=1
        if j.get('faces')!=face or (face=='right' and j.get('faces_note')!=NOTE):
            j['faces']=face
            if face=='right': j['faces_note']=NOTE
            json.dump(j,open(f,'w'),indent=1); ch+=1
print('checked',n,'updated',ch)
