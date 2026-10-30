import ast,sys,numpy as np
from PIL import Image
src=open('/workspace/lifecraft/web-artbot2/assets/sprites/src/paintover_v11.py').read(); t=ast.parse(src)
ns={}; exec("import numpy as np\nfrom PIL import Image\nfrom scipy import ndimage\n"+"\n".join(ast.get_source_segment(src,n) for n in t.body if isinstance(n,ast.FunctionDef) and n.name in('key','fit')),ns)
D='/workspace/lifecraft/art-drop'
for v in 'nmw':
    ref=np.asarray(Image.open(f'{D}/building-backs/longhouse_ruined_{v}_back.png'))[...,3]>100
    p=ns['key'](f'{D}/_artbot2/v14/gen_longhouse_ruined_{v}_back.jpg'); o=ns['fit'](p,ref,384)
    o.save(f'{D}/_artbot2/v14/longhouse_ruined_{v}_back_thatch.png')
    a=np.asarray(o)[...,3]>100; print(v,'IoU vs v1 back',round((a&ref).sum()/(a|ref).sum(),3))
