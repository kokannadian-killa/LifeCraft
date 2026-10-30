import sys,time
from PIL import Image
D='/workspace/lifecraft/art-drop/_artbot2'
ns=sys.argv[1:]; s=Image.new('RGB',(720,200*len(ns)),(60,60,60))
for i,n in enumerate(ns):
    s.paste(Image.open(f'{D}/v12/gen_{n}.jpg').resize((356,200)),(0,i*200)); s.paste(Image.open(f'{D}/v13/gen_{n}.jpg').resize((356,200)),(362,i*200))
p=f'/workspace/lifecraft/.ab2_scratch/cmp13_{int(time.time()*1000)}.png';s.save(p);print(p)
