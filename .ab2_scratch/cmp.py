import sys
from PIL import Image
D='/workspace/lifecraft/art-drop/_artbot2/v12'
ns=sys.argv[1:]; s=Image.new('RGB',(560,200*len(ns)),(60,60,60))
for i,n in enumerate(ns):
    s.paste(Image.open(f'{D}/ref_{n}.png').resize((200,200)),(0,i*200)); s.paste(Image.open(f'{D}/gen_{n}.jpg').resize((356,200)),(204,i*200))
import time;p=D+f'/_chk/cmp_{int(time.time())}.png';s.save(p);print(p)
