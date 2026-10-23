"""Map Bot r9: raven v65 shoot. Follows one raven of the flock around a legendary chest (crop tracks the bird, EMA-smoothed)
through flight, banking, landing, perch idle / hop / caw and takeoff; also a flock-wide crop, an MP4 and close-up stills.
Run (through the guard): python3 tools/diag/e2e_guard.py <web> --out r9-ravens --suite tools/perf/ravens_r9.py -- [probe|full] [frames]
Out: /workspace/lifecraft/shots/round9-ravens-runs/<stamp>-<mode>/ (gif / mp4 / png / json / sanity.json); a full run is copied
to /workspace/lifecraft/shots/round9-ravens.* only when its sanity check passes, so a bad run never overwrites a good one."""
import math, os, shutil, sys, json, time, io, subprocess, base64
from pathlib import Path
sys.path.insert(0, '/workspace/lifecraft/tools/geo-harness')
import harness
from harness import GeoGame, serve, SPOTS, ROOT
from PIL import Image, ImageDraw
harness.FIXTURE_DIRS.insert(0, ROOT / 'fixtures/mapbot')
WEB = Path(__file__).resolve().parents[2]
SHOTS = Path('/workspace/lifecraft/shots'); SHOTS.mkdir(exist_ok=True)
MODE = sys.argv[1] if len(sys.argv) > 1 else 'probe'; NF = int(sys.argv[2]) if len(sys.argv) > 2 else (24 if MODE == 'probe' else 300)
ZOOM = float(sys.argv[3]) if len(sys.argv) > 3 else 20.2
# chest 1.5 m E / 12 m N of the player: at (4.5, 12) it projected to ndc x 0.72 at zoom 20.2, so the circling loop left the
# in-game view; at 1.5 E it sits near the middle and the dead tree (flock perch) at ndc x -0.87 is still within perchR
CHEST = sys.argv[4] if len(sys.argv) > 4 else '1.5,12'
P = F = 0
def ok(name, cond, info=''):
    global P, F
    if cond: P += 1; print('PASS', name)
    else: F += 1; print('FAIL', name, json.dumps(info, default=str)[:900])
PROPS = """(()=>{const me=stand(),k=1/111320,kl=1/(111320*Math.cos(me.lat*Math.PI/180));
  const CHEST=[%s];const at=(dx,dy)=>({lat:me.lat+dy*k,lng:me.lng+dx*kl});
  window.__testProps={chests:[{id:'rv-leg',rarity:'legendary',...at(CHEST[0],CHEST[1])}], caches:[], hordes:[], ravens:[]};
  LifeCraftMap.mapProps=()=>window.__testProps; setZoom(%s)})()""" % (CHEST, ZOOM)
STREETS = "gl3d.full && gl3d.stats && (gl3d.stats.roads>=1 || gl3d.stats.prairie>0) && !geo.raf"
SAMPLE = """(async()=>{const m=await import('./realm3d.js'),R=m.api().R,T=m.api().THREE,C=__lcJuice.circ; if(!C||!C.flock) return null;
  const v=new T.Vector3(), W=innerWidth, H=innerHeight;
  const sp2=(w)=>{w.project(R.camera);return [(w.x+1)/2*W,(1-w.y)/2*H]};
  const birds=C.flock.birds.map(B=>{const c=B.b.clip, f=c?B.b.index()-c.start:-1; B.node.updateMatrixWorld(true); const a=sp2(B.node.localToWorld(new T.Vector3(0,0,0))), b=sp2(B.node.localToWorld(new T.Vector3(0,0,0.6)));
    return {sx:a, ppm:Math.hypot(a[0]-b[0],a[1]-b[1])/0.6, vis:B.node.visible, mode:B.mode, clip:B.b.curAnim, f, rate:+(B.b.rate||1).toFixed(2), view:B.b.view, mir:B.b.isMirrored?B.b.isMirrored():null,
      roll:+(B.roll||0).toFixed(3), bank:+B.bank.toFixed(3), vz:+B.vz.toFixed(2), v:+B.v.toFixed(2), pos:B.pos.map(x=>+x.toFixed(3)), head:+B.head.toFixed(3), sc:[+B.b.mesh.scale.x.toFixed(3),+B.b.mesh.scale.z.toFixed(3)], mp:[+B.b.mesh.position.x.toFixed(3),+B.b.mesh.position.z.toFixed(3)], perch:B.perch&&B.perch.kind}});
  return {t:performance.now(), birds, calls:gl3d.stats.calls, tex:(window.__lcGLStats?__lcGLStats().texMB:null), perches:C.flock.perches.length, kinds:[...new Set(C.flock.perches.map(p=>p.kind))]};})()"""

# Pixel visibility probe (replaces the raycast LOS, which missed: buildings are camera-facing shader billboard cards whose CPU
# geometry is not what is drawn, the depth-only footprint proxies are invisible to "visible mesh" filters, Points particles
# swamp the hit list, and the NDC test ignored the behind-camera sign flip). A small magenta sphere is drawn at the landed
# perch (the exact landTarget point, +0.2 m) with the real map camera into a render target; changed pixels / its expected
# projected area = the fraction of the bird spot actually visible in game.
VISDEF = """(async()=>{const m=await import('./realm3d.js'),R=m.api().R,T=m.api().THREE,C=__lcJuice.circ;
 window.__vis=(pts)=>{ const F=C.flock, par=F.birds[0].node.parent, W=270, H=480; let S=window.__visS; if(!S){ S=window.__visS={rt:new T.WebGLRenderTarget(W,H), a:new Uint8Array(W*H*4), b:new Uint8Array(W*H*4),
     m:new T.Mesh(new T.SphereGeometry(1,16,10), new T.MeshBasicMaterial({color:0xff00ff}))}; }
   const r=R.renderer, prev=r.getRenderTarget(), hid=F.birds.map(B=>[B.node,B.node.visible]); hid.forEach(([n])=>n.visible=false);
   R.camera.updateMatrixWorld(true); par.updateMatrixWorld(true); const cp=R.camera.getWorldPosition(new T.Vector3()), right=new T.Vector3().setFromMatrixColumn(R.camera.matrixWorld,0).normalize();
   const rd=(buf)=>{ r.setRenderTarget(S.rt); r.clear(); r.render(R.scene,R.camera); r.readRenderTargetPixels(S.rt,0,0,W,H,buf); };
   rd(S.a); par.add(S.m); S.m.scale.setScalar(0.2); const out=[];
   for(const q of pts){ S.m.position.set(q[0],q[1],q[2]+0.2); S.m.updateMatrixWorld(true); const w=S.m.getWorldPosition(new T.Vector3()), rw=par.localToWorld(new T.Vector3(q[0]+0.2,q[1],q[2]+0.2)).distanceTo(w);
     const vz=w.clone().applyMatrix4(R.camera.matrixWorldInverse).z, n=w.clone().project(R.camera), e=w.clone().addScaledVector(right,rw).project(R.camera);
     const rp=Math.hypot((e.x-n.x)*W/2,(e.y-n.y)*H/2), exp=Math.max(1,Math.PI*rp*rp); let dif=0;
     if(vz<0){ rd(S.b); for(let i=0;i<S.a.length;i+=4) if(Math.abs(S.a[i]-S.b[i])+Math.abs(S.a[i+1]-S.b[i+1])+Math.abs(S.a[i+2]-S.b[i+2])>40) dif++; }
     out.push({n:[+n.x.toFixed(3),+n.y.toFixed(3)], front:vz<0, frac:+Math.min(1,dif/exp).toFixed(3), px:dif, exp:Math.round(exp), dist:+cp.distanceTo(w).toFixed(2)}); }
   par.remove(S.m); hid.forEach(([n,v])=>n.visible=v); r.setRenderTarget(prev); return out; };
 return true;})()"""
# perch choice: every flock perch (and, if allowed, any roof within 24 m of the chest as a shoot-only placed perch) is probed at
# its landed point; usable = in front of the camera, |ndc x| < 0.9, |ndc y| < 0.85, >= 60 % of the probe visible. Bird 0 takes the best one,
# the others only land on usable perches.
PICK = """(async (args)=>{const [allowPlaced]=args; const m=await import('./realm3d.js'),R=m.api().R,T=m.api().THREE,rv=await import('./ravens3d.js'),C=__lcJuice.circ; if(!C||!C.flock) return null;
 const F=C.flock, par=F.birds[0].node.parent; par.updateMatrixWorld(true); R.camera.updateMatrixWorld(true);
 const cw=par.worldToLocal(R.camera.getWorldPosition(new T.Vector3()));
 const land=(p)=>rv.perchContact(p,cw); // the game's own landTarget (camera offset + perch_px anchor when the art has one)
 const cands=F.perches.map(p=>({p,placed:false}));
 // shoot-only placed perches: every real perch (roof / fence / dead tree) within 40 m of the chest that the flock does not have
 // (the flock's own list is built once at spawn and can miss trees whose sprite was not loaded yet); ground spots by the chest last
 if(allowPlaced){ for(const p of rv.perchesNear(R,F.centre.x,F.centre.y,40)) if(!F.perches.some(q=>Math.hypot(q.x-p.x,q.y-p.y)<0.5)) cands.push({p:{...p,shot:true},placed:true});
   for(const rr of [2.2,3.2,4.4]) for(let k=0;k<16;k++){ const a=k*Math.PI/8; cands.push({p:{x:F.centre.x+Math.cos(a)*rr,y:F.centre.y+Math.sin(a)*rr,z:0,kind:'ground',hop:0.6,shot:true},placed:true,pen:3}); } }
 const v=window.__vis(cands.map(c=>land(c.p))); const good=[];
 cands.forEach((c,i)=>{ c.v=v[i]; c.ok=v[i].front&&Math.abs(v[i].n[0])<0.9&&Math.abs(v[i].n[1])<0.85&&v[i].frac>=0.6; c.sc=Math.hypot(...v[i].n)+(c.placed?1:0)+(c.pen||0)+Math.hypot(c.p.x-F.centre.x,c.p.y-F.centre.y)/30; if(c.ok) good.push(c); });
 good.sort((a,b)=>a.sc-b.sc); const info=cands.map(c=>[c.p.kind,c.placed?'placed':'flock',+c.p.x.toFixed(1),+c.p.y.toFixed(1),+c.p.z.toFixed(1),c.v.n,c.v.front,c.v.frac,c.ok]);
 window.__pickInfo=info; if(!good.length) return {chosen:null, n:cands.length, info, centreNdc:(()=>{const cn=par.localToWorld(new T.Vector3(F.centre.x,F.centre.y,1.5)).project(R.camera);return [+cn.x.toFixed(2),+cn.y.toFixed(2)]})()};
 const ch=good[0].p; if(good[0].placed) F.perches.push(ch); const okSet=new Set(good.filter(c=>!c.placed||c.p===ch).map(c=>c.p));
 // only commit to a perch that is roughly ahead (|bearing| < 50 deg): a perch behind the bird forces a wide U-turn that left the
 // in-game view and swept past the camera; the timer is short in the shoot so the next ahead moment comes within ~0.5 s
 const ahead=(p,B)=>Math.abs(Math.atan2(Math.sin(Math.atan2(p.y-B.pos[1],p.x-B.pos[0])-B.head),Math.cos(Math.atan2(p.y-B.pos[1],p.x-B.pos[0])-B.head)))<0.87;
 rv.RCFG.perchPick=(free,B)=>{ if(B===F.birds[0]) return free.includes(ch)&&ahead(ch,B)?ch:false; const o=free.filter(p=>okSet.has(p)&&p!==ch&&ahead(p,B)); return o.length?o[Math.floor(B.r()*o.length)]:false; };
 const cn=par.localToWorld(new T.Vector3(F.centre.x,F.centre.y,1.5)).project(R.camera);
 return {centreNdc:[+cn.x.toFixed(2),+cn.y.toFixed(2)], chosen:[ch.kind,good[0].placed?'placed':'flock',+ch.x.toFixed(2),+ch.y.toFixed(2),+ch.z.toFixed(2),good[0].v], usable:okSet.size, n:cands.length, info};})"""
CHASE = """(async (args)=>{const m=await import('./realm3d.js'),R=m.api().R,T=m.api().THREE,C=__lcJuice.circ; if(!C||!C.flock) return null;
 const [bi, W, H, sm] = args; const B=C.flock.birds[bi]; if(!B) return null;
 let S=window.__chase; if(!S){ const rt=new T.WebGLRenderTarget(W,H,{samples:4}); rt.texture.colorSpace=T.SRGBColorSpace;
   const cv=document.createElement('canvas'); cv.width=W; cv.height=H; S=window.__chase={rt,cv,cx:cv.getContext('2d'),cam:new T.PerspectiveCamera(10,W/H,1,10),buf:new Uint8Array(W*H*4),aim:null,fov:null}; }
 const perched=B.mode==='perched'||B.mode==='land', lift=perched?0.18:0.0, span=3.0; // one framing for flight and perch: a mode-based zoom read as a fake size jump on land / takeoff
 B.node.updateMatrixWorld(true); const tgt=B.node.localToWorld(new T.Vector3(0,0,lift)), up1=B.node.localToWorld(new T.Vector3(0,0,lift+1));
 R.camera.updateMatrixWorld(true); const cp=new T.Vector3(); R.camera.getWorldPosition(cp); const d=cp.distanceTo(tgt), u=tgt.distanceTo(up1);
 const fov=2*Math.atan(span*u/2/d)*180/Math.PI;
 S.aim=(!S.aim||sm>=1)?tgt.clone():S.aim.lerp(tgt,sm); S.fov=(S.fov==null||sm>=1)?fov:S.fov+(fov-S.fov)*sm*0.6;
 // parallel lens: the map camera's own orientation + projection, cropped (view offset) around the raven, so the close-up is
 // exactly the in-game image magnified (no lookAt re-aim: an off-axis lookAt leans vertical sprites by up to ~15 deg)
 const cam=S.cam; cam.fov=R.camera.fov; cam.zoom=R.camera.zoom||1; cam.aspect=W/H; cam.near=R.camera.near; cam.far=R.camera.far; R.camera.updateMatrixWorld(true); cam.position.copy(cp);
 cam.quaternion.copy(R.camera.getWorldQuaternion(new T.Quaternion())); cam.clearViewOffset(); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
 const fullH=H*Math.tan(R.camera.fov*Math.PI/360)/cam.zoom/Math.tan(S.fov*Math.PI/360), fullW=fullH*W/H, nd=S.aim.clone().project(cam);
 cam.setViewOffset(fullW, fullH, (nd.x+1)/2*fullW-W/2, (1-nd.y)/2*fullH-H/2, W, H); cam.updateProjectionMatrix();
 const av=window.__lcMapSprites&&__lcMapSprites.avatar&&__lcMapSprites.avatar.node, avv=av&&av.visible; if(av) av.visible=false;
 const r=R.renderer, prev=r.getRenderTarget(), rd=(buf)=>{ r.setRenderTarget(S.rt); r.clear(); r.render(R.scene,cam); r.readRenderTargetPixels(S.rt,0,0,W,H,buf); };
 rd(S.buf); let vis=null;
 if(args[4]){ // occlusion: visible bird pixels (scene vs scene without the bird) / its silhouette drawn over everything
   S.b2=S.b2||new Uint8Array(W*H*4); S.b3=S.b3||new Uint8Array(W*H*4); const mt=B.b.mesh.material, dt=mt.depthTest, ro=B.b.mesh.renderOrder;
   S.b1=S.b1||new Uint8Array(W*H*4); const oth=C.flock.birds.filter(o=>o!==B).map(o=>[o.node,o.node.visible]); oth.forEach(([n])=>n.visible=false); // other ravens may share the material
   rd(S.b1); B.node.visible=false; rd(S.b2); B.node.visible=true; mt.depthTest=false; B.b.mesh.renderOrder=9999; rd(S.b3); mt.depthTest=dt; B.b.mesh.renderOrder=ro; oth.forEach(([n,v])=>n.visible=v);
   let sv=0, sa=0; const df=(x,y,i)=>Math.abs(x[i]-y[i])+Math.abs(x[i+1]-y[i+1])+Math.abs(x[i+2]-y[i+2])>30;
   for(let i=0;i<S.buf.length;i+=4){ if(df(S.b1,S.b2,i)) sv++; if(df(S.b3,S.b2,i)) sa++; } vis={vis:sv, all:sa}; }
 r.setRenderTarget(prev); if(av) av.visible=avv;
 const id=S.cx.createImageData(W,H); for(let y=0;y<H;y++) id.data.set(S.buf.subarray((H-1-y)*W*4,(H-y)*W*4), y*W*4);
 S.cx.putImageData(id,0,0); return {url:S.cv.toDataURL('image/png'), vis};})"""
CW, CH = 960, 720

def run(port):
    s = dict(SPOTS['lee_ridge'])
    # RAVENS_SPOT=lat,lng moves the player (= the map camera) for the shoot only; ravens_spotprobe.py ranks candidate spots
    # default (r9g spot probe 13:54 MDT): the player 8 m west of the lee_ridge spot puts the dead tree perch at ndc (-0.07, 0.33)
    # at zoom 19.6, 100 % pixel-visible (was ndc x -0.81 from the spot itself); RAVENS_SPOT=orig keeps the old spot
    sp = os.environ.get('RAVENS_SPOT', '53.46739,-113.4417107')
    if sp != 'orig': s['lat'], s['lng'] = (float(v) for v in sp.split(','))
    print('spot', s['lat'], s['lng'], 'zoom', ZOOM, 'chest', CHEST, flush=True)
    with GeoGame(port, s['lat'], s['lng'], web_root=WEB, viewport=(540, 960)) as g:
        pg = g.page
        pg.goto(f'http://127.0.0.1:{port}/'); pg.wait_for_timeout(300)
        pg.fill('form.create input[name=name]', 'Ko'); pg.click('.class-card[data-id=Sorcerer]', force=True)
        pg.click('form.create button[type=submit]', force=True); pg.wait_for_timeout(300)
        pg.evaluate("state.toured=true;save();document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true;sheetOpen(false)")
        pg.reload(); pg.wait_for_timeout(500)
        pg.evaluate("document.getElementById('modal').hidden=true;const k=document.getElementById('coach');if(k)k.hidden=true; if (typeof startGps==='function') startGps(); if (typeof HORDE_CONFIG!=='undefined') HORDE_CONFIG.triggerRange=-1")
        g.wait_data(120000)
        # bird 0: perches early and runs a short fixed act list (caw, hop; a settle hop first if it lands facing into / out of the
        # view) and leaves after ~3.4 s, so ONE continuous ~10 s take (ravens_highlight.py take) holds bank, landing, caw, takeoff
        pg.evaluate("import('./ravens3d.js').then(m=>{m.RCFG.perchAfter=[999,999];m.RCFG.perchFor=[3.2,3.6];m.RCFG.actPlan={0:['caw','hop'],1:['hop','caw'],2:['caw','hop']}})")
        pg.evaluate(PROPS)
        pg.wait_for_function(STREETS + " && gl3d.stats.fx && gl3d.stats.fx.chests>=1", timeout=150000, polling=500)
        try: pg.wait_for_function("gl3d.stats.juice.live.circling>=1 && __lcJuice.circ.flock", timeout=60000, polling=400)
        except Exception: pass
        pg.evaluate("geo.bearing=0; applyCamera()"); time.sleep(1.0)
        # shot framing: perch on the map's visible part, nearest the centre, with nothing between the map camera and the perch
        pg.evaluate(VISDEF); pk = None
        # 1) a flock perch visible at this camera spot: try a few zooms and keep the one whose chosen perch sits nearest the screen
        #    centre (|ndc| + 0.25 per zoom step out) - the first zoom with any pick left the perched raven near the edge / under the
        #    HUD (full 115130: ingame_off 14); 2) else a placed shoot-only one at ZOOM
        def pick(zz, placed, br=0):
            pg.evaluate('geo.bearing=%s; applyCamera(); setZoom(%s)' % (br, zz)); time.sleep(2.0)
            r = pg.evaluate(PICK, [placed])
            print('perchPick zoom', zz, 'bearing', br, 'chest ndc', r and r.get('centreNdc'), 'chosen', r and r['chosen'], 'usable', r and r.get('usable'), 'of', r and r['n'], 'onscreen', r and [i for i in r['info'] if i[6] and abs(i[5][0]) < 1 and abs(i[5][1]) < 1][:12], flush=True)
            return r
        zs = []  # bearing stays 0: app.js eases geo.bearing back to the chase heading every frame, so it is not a free shot knob
        for zi, zz in enumerate([ZOOM, ZOOM - 0.6, ZOOM - 1.2]):
            for br in (0,):
                pk = pick(zz, False, br)
                if pk and pk['chosen']: zs.append((math.hypot(*pk['chosen'][5]['n']) + 0.25 * zi + (0.1 if br else 0), zz, br))
        if zs:
            sc, zb, bb = min(zs); print('perchPick best zoom', zb, 'bearing', bb, 'score %.2f' % sc, 'of', zs, flush=True)
            pk = pick(zb, False, bb)  # re-pick at the best spot: installs its perchPick hook
            if sc > 0.75:  # still near the edge: allow the real map perches the flock's spawn-time list missed (roof / fence / dead tree)
                pp = pick(zb, True, bb)
                if pp and pp['chosen'] and pp['chosen'][0] != 'ground' and pp['chosen'][5]['frac'] >= 0.8: pk = pp  # a branch / roof, fully visible
                else:  # keep the flock perch: drop the shoot-only perch PICK pushed, re-install the flock hook (full 123x picked a half-hidden ground spot)
                    pg.evaluate("(()=>{const P=__lcJuice.circ.flock.perches; for(let i=P.length-1;i>=0;i--) if(P[i].shot) P.splice(i,1);})()")
                    pk = pick(zb, False, bb)
        if not (pk and pk['chosen']): pk = pick(ZOOM, True, 0)
        # release the held perch timers now that the pick hook is in: bird 0's first landing is already on the chosen perch
        pg.evaluate("import('./ravens3d.js').then(m=>{m.RCFG.perchAfter=[0.4,0.6]; __lcJuice.circ.flock.birds.forEach((B,i)=>{ if(B.mode==='loop') B.perchAt=1.0+i*2.5; })})")
        ok('a pixel-visible perch exists for the shoot', bool(pk and pk['chosen']), pk and pk['info'][:20])
        s0 = pg.evaluate(SAMPLE)
        ok('raven v65 flock is flying', bool(s0 and s0['birds']), s0 or pg.evaluate("(async()=>{const s=await import('./sprites25d.js');const d=s.peek('ravens','raven_v65');return {d:d===null?'null':d?'ok':'undef', j:gl3d.stats.juice}})()"))
        if not s0: return
        print('perches:', s0['perches'], s0['kinds'], 'calls', s0['calls'], 'texMB', s0['tex'])
        STEP = 1000 / 12
        pg.evaluate("(()=>{const rn=performance.now.bind(performance); window.__vt=rn(); performance.now=()=>(window.__vt+=0.02);})()")
        follow, flock, log = [], [], []; fc = None; gc = None; t0 = time.time()
        best_perch = None; last_im = None
        crashed = None; seen_land = False; tko_end = None
        while len(log) < NF and time.time() - t0 < 3300:
          # r9b: a renderer crash (box OOM under other agents' renders) keeps the frames shot so far (run dir '-partial', never published);
          # a full run stops 40 samples after the first takeoff that follows a landing (all take beats shot, less time exposed to OOM)
          if tko_end is not None and len(log) - tko_end >= 40 and os.environ.get('RAVENS_FULLLEN') != '1': print('take beats complete at', len(log), flush=True); break
          try:
              pg.evaluate("new Promise(r=>{__vt+=%f; requestAnimationFrame(()=>requestAnimationFrame(()=>r()))})" % STEP)
              smp = pg.evaluate(SAMPLE)
              if not smp: break
              png = None
              if last_im is None or len(log) % 3 == 0 or smp['birds'][0]['mode'] == 'perched' and smp['birds'][0]['clip'] == 'perch_idle':
                  for _try in range(2):  # the compositor stalls screenshots under the chase render; in-game view is sampled every 3rd frame
                      try: png = pg.screenshot(type='png', animations='allow', timeout=45000); break
                      except Exception as e: print('screenshot retry', len(log), repr(e)[:60], flush=True)
              if png is None and last_im is None: print('screenshot gave up at frame', len(log), flush=True); break
              im = Image.open(io.BytesIO(png)).convert('RGB') if png else last_im; last_im = im; W, H = im.size
              b0 = smp['birds'][0]; x, y = b0['sx']
              du = pg.evaluate(CHASE, [0, CW, CH, 1 if not follow else 0.6, 1])
              follow.append(Image.open(io.BytesIO(base64.b64decode(du['url'].split(',')[1]))).convert('RGB')); smp['chaseVis'] = du['vis']
              fc = [x, y] if fc is None else [fc[0] * 0.75 + x * 0.25, fc[1] * 0.75 + y * 0.25]
              pts = [b['sx'] for b in smp['birds'] if b['vis'] and 0 <= b['sx'][0] < W and 0 <= b['sx'][1] < H] or [[x, y]]
              mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
              gc = [mx, my] if gc is None else [gc[0] * 0.85 + mx * 0.15, gc[1] * 0.85 + my * 0.15]
              gw, gh = 400, 300; gx = int(max(0, min(W - gw, gc[0] - gw / 2))); gy = int(max(0, min(H - gh, gc[1] - gh / 2)))
              flock.append(im.crop((gx, gy, gx + gw, gy + gh)).resize((640, 480), Image.LANCZOS))
              if b0['mode'] == 'perched' and b0['clip'] == 'perch_idle' and b0['f'] in (0, 1, 6, 7): best_perch = (follow[-1].copy(), im.copy(), x, y, b0)
              log.append(smp)
              if MODE == 'probe' or len(log) % 30 == 0:
                  print(len(log), 'b0', b0['mode'], b0['clip'], b0['f'], b0['view'], 'mir', b0['mir'], 'roll', b0['roll'], 'bank', b0['bank'], 'ppm %.0f' % b0['ppm'], 'calls', smp['calls'], 'real s', int(time.time() - t0), flush=True)
              if b0['mode'] == 'land': seen_land = True
              if seen_land and tko_end is None and len(log) > 1 and log[-2]['birds'][0]['mode'] == 'takeoff' and b0['mode'] != 'takeoff': tko_end = len(log)
          except Exception as e:
              crashed = repr(e)[:120]; print('shoot loop stopped at', len(log), crashed, flush=True); break
        follow, flock = follow[:len(log)], flock[:len(log)]  # a crash between the appends leaves them one longer than log
        if not log: ok('shoot produced frames', False, crashed); return
        RUN = SHOTS / 'round9-ravens-runs' / (time.strftime('%Y%m%d-%H%M%S') + '-' + MODE + ('-partial' if crashed else '')); RUN.mkdir(parents=True, exist_ok=True); pre = 'round9-ravens'
        d = [int(STEP)] * len(follow)
        gf = [f.resize((640, 480), Image.LANCZOS) for f in follow]; gf[0].save(RUN / f'{pre}-follow.gif', save_all=True, append_images=gf[1:], duration=d, loop=0, optimize=True)
        flock[0].save(RUN / f'{pre}-ingame.gif', save_all=True, append_images=flock[1:], duration=d, loop=0, optimize=True)
        shutil.copyfile(RUN / f'{pre}-follow.gif', RUN / f'{pre}.gif')  # the headline gif = the chase-lens follow
        fd = RUN / f'{pre}-frames'; fd.mkdir(exist_ok=True)
        for i, f in enumerate(follow): f.save(fd / f'{i:04d}.png')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '12', '-i', str(fd / '%04d.png'), '-vf', 'scale=960:720,format=yuv420p', '-c:v', 'libx264', '-crf', '17', '-r', '24', str(RUN / f'{pre}.mp4')], check=False)
        if best_perch:
            ch_, im, x, y, b = best_perch; ch_.save(RUN / f'{pre}-perched-closeup.png')
            if 0 <= x < im.size[0] and 0 <= y < im.size[1]: im.crop((int(max(0, x - 110)), int(max(0, y - 110)), int(max(0, x - 110)) + 220, int(max(0, y - 110)) + 165)).resize((880, 660), Image.LANCZOS).save(RUN / f'{pre}-perched-ingame.png')
        (RUN / f'{pre}.json').write_text(json.dumps(log))
        # sanity: every chase frame shows the bird (silhouette >= 300 px) and none is mostly occluded (< 50 % of it visible);
        # bird 0 inside the in-game viewport in >= 85 % of frames and in all perched frames; no near-camera pass (ppm <= 3x median)
        Wv, Hv = 540, 960; bad_occ, bad_off, ingame_off, perch_off = [], [], 0, 0
        for i, l in enumerate(log):
            cv = l.get('chaseVis') or {}; b0 = l['birds'][0]; on = 0 <= b0['sx'][0] < Wv and 0 <= b0['sx'][1] < Hv
            if cv.get('all', 0) < 300: bad_off.append(i)
            elif cv['vis'] < 0.5 * cv['all']: bad_occ.append(i)
            if not on: ingame_off += 1; perch_off += b0['mode'] == 'perched'
        ppms = sorted(l['birds'][0]['ppm'] for l in log); med = ppms[len(ppms) // 2] if ppms else 0; near = [i for i, l in enumerate(log) if med and l['birds'][0]['ppm'] > 3 * med]
        san = {'frames': len(log), 'occluded': bad_occ[:40], 'bird_missing': bad_off[:40], 'ingame_off': ingame_off, 'perched_off': perch_off, 'near_cam': near[:40], 'ppm_med': round(med, 1), 'ppm_max': round(ppms[-1], 1) if ppms else 0}
        sane = bool(log) and not bad_occ and not bad_off and ingame_off <= 0.15 * len(log) and perch_off == 0 and not near
        (RUN / 'sanity.json').write_text(json.dumps({'pass': sane, 'crashed': crashed, **san, 'pick': pk and pk['chosen']}))
        print('SANITY', 'PASS' if sane else 'FAIL', json.dumps(san), 'run dir', RUN, flush=True)
        if MODE == 'full' and sane and not crashed:  # only a sane full run replaces the published round9-ravens.* set
            for f in RUN.iterdir():
                if f.is_dir(): shutil.rmtree(SHOTS / f.name, ignore_errors=True); shutil.copytree(f, SHOTS / f.name)
                elif f.name.startswith(pre): shutil.copyfile(f, SHOTS / f.name)
            print('published to', SHOTS / f'{pre}.*', flush=True)
        else: print('NOT published (', 'probe mode' if MODE != 'full' else 'renderer crashed' if crashed else 'sanity failed', '); previous round9-ravens.* left untouched', flush=True)
        ok('shoot sanity (bird on screen, never mostly occluded, no near-camera pass)', sane or MODE != 'full', san)
        modes = {b['mode'] for l in log for b in l['birds']}; clips = {b['clip'] for l in log for b in l['birds']}; views = {b['view'] for l in log for b in l['birds']}
        if crashed: ok('shoot ran without a renderer crash', False, crashed); return
        print('pickInfo', pg.evaluate('window.__pickInfo||null'))
        print('modes', sorted(modes), 'clips', sorted(clips), 'views', sorted(views))
        mx = max(l['calls'] for l in log); ok(f'draw calls with flock <= 60 ({mx})', mx <= 60, mx)
        ok('no page errors', not g.errors, g.errors[:5])
with serve(WEB) as port:
    try: run(port)
    except Exception as e: import traceback; traceback.print_exc(); ok('ravens ran', False, repr(e)[:500])
print(f'RAVENS9 SUMMARY {P} / {P + F}')
sys.exit(1 if F else 0)
