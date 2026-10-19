# Semantic colour + texture transfer from a painted concept crop onto a line-art model sheet (v8.1).
# regions: {name: {"concept":[l,t,r,b] in concept-crop px, "sheet":[[x,y],...] polygon in sheet px}}; painted order = dict order, later wins.
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
def _lin(c): c=c/255.; return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def _gam(c): c=np.clip(c,0,1); return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)*255
M=np.array([[.4124,.3576,.1805],[.2126,.7152,.0722],[.0193,.1192,.9505]]); Wp=np.array([.95047,1.,1.08883])
def rgb2lab(rgb):
    xyz=_lin(rgb.astype(float))@M.T/Wp; f=np.where(xyz>.008856,np.cbrt(xyz),7.787*xyz+16/116)
    return np.dstack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])])
def lab2rgb(lab):
    fy=(lab[...,0]+16)/116; fx=fy+lab[...,1]/500; fz=fy-lab[...,2]/200; f=np.dstack([fx,fy,fz])
    xyz=np.where(f**3>.008856,f**3,(f-16/116)/7.787)*Wp; return _gam(xyz@np.linalg.inv(M).T).astype(np.uint8)
def stats(lab,m): v=lab[m]; return np.r_[v.mean(0),v.std(0)] if len(v) else np.zeros(6)
def poly_mask(shape,poly):
    im=Image.new('L',(shape[1],shape[0]),0); ImageDraw.Draw(im).polygon([tuple(p) for p in poly],fill=1); return np.array(im).astype(bool)
def quilt(src_lab,src_m,shape,mask,patch=40,ov=10,rng=None):
    """patch-based texture transfer: random concept-surface patches pasted with feathered overlap over the target mask."""
    rng=rng or np.random.default_rng(1); h,w=shape; out=np.zeros((h,w,3)); wt=np.zeros((h,w))
    ys,xs=np.nonzero(nd.binary_erosion(src_m,iterations=patch//2))
    if len(ys)==0: ys,xs=np.nonzero(src_m)
    win=np.outer(np.hanning(patch+2)[1:-1],np.hanning(patch+2)[1:-1])+1e-3; step=patch-ov
    for y in range(-ov,h,step):
        for x in range(-ov,w,step):
            y0,x0=max(y,0),max(x,0); y1,x1=min(y+patch,h),min(x+patch,w)
            if y1<=y0 or x1<=x0 or not mask[y0:y1,x0:x1].any(): continue
            i=rng.integers(len(ys)); cy,cx=ys[i]-patch//2,xs[i]-patch//2
            P=src_lab[max(cy,0):max(cy,0)+patch,max(cx,0):max(cx,0)+patch]
            if P.shape[0]<patch or P.shape[1]<patch: continue
            P=P[y0-y:y1-y,x0-x:x1-x]; ww=win[y0-y:y1-y,x0-x:x1-x]
            out[y0:y1,x0:x1]+=P*ww[...,None]; wt[y0:y1,x0:x1]+=ww
    return out/np.maximum(wt,1e-6)[...,None]
def match(v,ref,mask_v,mask_r,ch):   # quantile (histogram) match one channel
    q=np.linspace(0,1,201); a=np.quantile(v[mask_v][...,ch],q); b=np.quantile(ref[mask_r][...,ch],q)
    o=v[...,ch].copy(); o[mask_v]=np.interp(v[mask_v][...,ch],a,b); return o
def transfer(sheet_rgb,A,concept_rgb,cA,regions,line_w=.75,ao_w=.6,tex_w=.7,seed=1,surf_L=10):
    """per region: sample the concept's lit SURFACE (no black void, no red eyes), quilt it over the region, match the
    concept surface's L histogram and a/b mean/std, then multiply ink lines + AO so crevices go deep black like the concept."""
    S=rgb2lab(sheet_rgb); C=rgb2lab(concept_rgb); h,w=A.shape; rng=np.random.default_rng(seed)
    cr,cg,cb=[concept_rgb[...,i].astype(int) for i in range(3)]; cred=(cr>110)&(cr>cg*1.7)&(cr>cb*1.7); cred=nd.binary_dilation(cred,iterations=6)
    lineL=np.clip(S[...,0]/100,0,1)
    lineL=(lineL-np.quantile(lineL[A>.5],.02))/(np.quantile(lineL[A>.5],.9)-np.quantile(lineL[A>.5],.02)+1e-6); lineL=np.clip(lineL,0,1)
    dt=nd.distance_transform_edt(A>.5); vol=np.clip(dt/18,0,1)
    cav=np.clip((nd.gaussian_filter(lineL,5)-lineL)*2.2,0,1)
    ao=(1-cav)*(.45+.55*vol)
    # form light from the silhouette volume (upper-left key) so the figure has mass, like the concept's rim-lit forms
    hv=nd.gaussian_filter(np.sqrt(dt),6); gy,gx=np.gradient(hv); n=np.dstack([-gx,-gy,np.full_like(hv,.35)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    lv=np.array([-.55,-.6,.58]); lv/=np.linalg.norm(lv); form=np.clip((n*lv).sum(2),0,1)
    shade=(1-line_w+line_w*lineL**1.4)*(1-ao_w+ao_w*ao)*(.35+.9*form)
    out=np.zeros_like(S); assigned=np.zeros((h,w),bool); report={}
    for name,r in regions.items():
        l,t,rr,b=r['concept']; cm=np.zeros_like(cA,bool); cm[t:b,l:rr]=cA[t:b,l:rr]>.6
        cm&=(C[...,0]>r.get('concept_min_L',surf_L))&~cred
        sm=poly_mask((h,w),r['sheet'])&(A>.3)&~assigned
        if sm.sum()<50 or cm.sum()<50: report[name]={'skipped':int(sm.sum()),'concept_px':int(cm.sum())}; continue
        T=quilt(C,cm,(h,w),sm,patch=r.get('patch',40),rng=rng)
        R=T.copy(); R[...,0]=match(T,C,sm,cm,0)                                   # concept surface L curve
        mL=R[...,0][sm].mean(); R[...,0]=mL+(R[...,0]-mL)*tex_w                    # texture as overlay, form from the line art
        for ch in (1,2):                                                          # concept a/b mean+std (saturation)
            v=R[...,ch]; mu,sd=v[sm].mean(),v[sm].std()+1e-6; cmu,csd=C[cm][...,ch].mean(),C[cm][...,ch].std()
            R[...,ch]=(v-mu)/sd*csd*r.get('sat',1.0)+cmu
        R[...,0]=R[...,0]*(tex_w+(1-tex_w)*shade)*shade**(1-tex_w) if False else R[...,0]*shade
        # final tone curve: monotone remap of the SHADED result onto a blend of the concept's full region (deep blacks + highlights)
        # and its lit surface quantiles, so contrast/std match the concept while the line-art form is kept
        reg=np.zeros_like(cm); reg[t:b,l:rr]=cA[t:b,l:rr]>.6; reg&=~cred
        q=np.linspace(0,1,201); a_=np.quantile(R[...,0][sm],q); bq=r.get('dark_mix',.5)*np.quantile(C[...,0][reg],q)+(1-r.get('dark_mix',.5))*np.quantile(C[...,0][cm],q)
        R[...,0][sm]=np.interp(R[...,0][sm],a_,bq)
        out[sm]=R[sm]; assigned|=sm
        cs=stats(C,(cm|((C[...,0]<=surf_L)&(cA>.6)&np.pad(np.ones((b-t,rr-l),bool),((t,cA.shape[0]-b),(l,cA.shape[1]-rr)))))&~cred)  # whole concept region incl. its black crevices
        report[name]={'concept_region':cs.round(1).tolist(),'sprite_region':stats(R,sm).round(1).tolist(),
                      'concept_surface':stats(C,cm).round(1).tolist(),'sprite_surface':stats(R,sm&(shade>.6)).round(1).tolist()}
    rest=~assigned&(A>.3)
    if rest.any():
        cm=(cA>.6)&(C[...,0]>surf_L)&~cred; R=np.zeros_like(S); R[...,0]=C[cm][...,0].mean()*shade
        for ch in (1,2): R[...,ch]=C[cm][...,ch].mean()
        out[rest]=R[rest]
    rgb=lab2rgb(out)
    r_,g_,b_=[sheet_rgb[...,i].astype(int) for i in range(3)]; red=(r_>120)&(r_>g_*1.8)&(r_>b_*1.8); rgb[red]=sheet_rgb[red]
    return rgb,report
