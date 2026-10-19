"""The Long Man: vertical 1.35x stretch about the feet (sheets read tall-gaunt, not impossibly tall) -> sources/stalkers/the_long_man_<v>.png"""
from PIL import Image
S='/workspace/lifecraft/art-drop/modelsheets/stalkers/the_long_man'; O='/workspace/lifecraft/art/template2d/sources/stalkers'
for v in ('front','34','back'):
    im=Image.open(f'{S}/{v}.png').convert('RGB'); W,H=im.size; k=1.35
    st=im.resize((W,int(H*k)),Image.LANCZOS); feet=int(1460*k)
    bg=Image.new('RGB',(W,int(H*k)),im.getpixel((8,8))); bg.paste(st,(0,0)); bg.crop((0,0,W,feet+int(76*k))).save(f'{O}/the_long_man_{v}.png')
