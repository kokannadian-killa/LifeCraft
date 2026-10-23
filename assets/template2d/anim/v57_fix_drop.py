# v57 one-off: drop a stray detached fragment (neighbour's dagger tip from a cut) from a key cut-out. usage: fix_drop.py <png> x0 y0 x1 y1
import sys,numpy as np
from PIL import Image
from scipy import ndimage as nd
p=sys.argv[1]; x0,y0,x1,y1=map(int,sys.argv[2:6]); a=np.array(Image.open(p)); m=a[...,3]>10; lb,k=nd.label(m)
for i,s in enumerate(nd.find_objects(lb)):
    if s[1].start>=x0 and s[1].stop<=x1 and s[0].start>=y0 and s[0].stop<=y1: a[...,3][lb==i+1]=0; print('dropped',i+1,s)
Image.fromarray(a).save(p)
