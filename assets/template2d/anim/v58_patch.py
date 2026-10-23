"""v58 small key patch: fill a hole/notch polygon in a key png with texture cloned from a fixed offset (same cloth), alpha opaque.
usage: v58_patch.py <png> <dx> <dy> x0,y0 x1,y1 ...   (polygon in key coords; source pixel = (x+dx, y+dy))"""
import sys, numpy as np
from PIL import Image, ImageDraw
p=sys.argv[1]; dx,dy=int(sys.argv[2]),int(sys.argv[3]); poly=[tuple(map(float,s.split(','))) for s in sys.argv[4:]]
im=np.array(Image.open(p).convert('RGBA')); m=Image.new('L',(im.shape[1],im.shape[0]),0); ImageDraw.Draw(m).polygon(poly,fill=255); M=np.array(m)>0
ys,xs=np.nonzero(M); src=im[np.clip(ys+dy,0,im.shape[0]-1),np.clip(xs+dx,0,im.shape[1]-1)]
im[ys,xs,:3]=src[:,:3]; im[ys,xs,3]=np.maximum(im[ys,xs,3],src[:,3]); Image.fromarray(im).save(p); print('patched',M.sum(),'px')
