import json,re
w=json.load(open('/workspace/artbot_tmp/v65/fold.json')); w={k:round(v,1) for k,v in w.items()}
p='/workspace/lifecraft/web-raven/assets/template3d/raven/raven_clips.py'; s=open(p).read()
s=re.sub(r"return dict\(flap=[-\d.]+,twist=.*?# fitted by fold_opt.py",
 "return dict(flap=%(flap)s,twist=%(twist)s,sweep=%(sweep)s,elbow=%(elbow)s,el_bend=%(el_bend)s,fa_twist=%(fa_twist)s,wrist=%(wrist)s,hd_bend=%(hd_bend)s,hd_twist=%(hd_twist)s,fan=0.,curl=0,ftwist=0,fold=1.,sec_curl=0,flutter=[0]*10)  # fitted by fold_opt.py"%w,s,flags=re.S)
open(p,'w').write(s); print(w)
