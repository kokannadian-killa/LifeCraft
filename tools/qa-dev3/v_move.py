from localsess import *
R = "(s)=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();return [Math.round(b.left),Math.round(b.top),Math.round(b.right),Math.round(b.bottom),getComputedStyle(e).display]}"
with local('v-move', dev=False) as s:
    p = s.page
    s.ev("HORDE_CONFIG.triggerRange = -1")  # movement only: no battle gates
    p.wait_for_timeout(1500)
    info = s.ev("({dev:DEV, body:document.body.classList.contains('dev'), mode:geoMode(), note:document.querySelector('[data-geo-note]').textContent, skip:!!document.querySelector('[data-act=skip-intro], .intro .skip')})")
    chip, pad = s.ev(R, '#lc-satchel'), s.ev(R, '#world .dev-pad')
    s0 = s.ev('stand()'); p.tap('#world .dev-pad [data-id=n]'); p.wait_for_timeout(800); s1 = s.ev('stand()')
    p.keyboard.down('ArrowRight'); p.wait_for_timeout(500); p.keyboard.up('ArrowRight'); p.wait_for_timeout(300); s2 = s.ev('stand()')
    p.touchscreen.tap(300, 300); p.wait_for_timeout(2500); s3 = s.ev('stand()')
    s.mark('no-dev top-down', **info, chip=chip, pad=pad, chipClear=bool(chip and pad and chip[3] <= pad[1]), padN=s1['lat'] > s0['lat'], keyE=s2['lng'] > s1['lng'], tapMoved=abs(s3['lat']-s2['lat'])+abs(s3['lng']-s2['lng']) > 1e-5)
    s.shot('v-move-nodev-topdown')
    s.ev("setZoom(19.5)")
    try: p.wait_for_function("gl3d.stats && gl3d.stats.avatar3d", timeout=90000, polling=500)
    except Exception as e: s.mark('3d not ready', err=str(e)[:80])
    p.wait_for_timeout(1500)
    s.mark('pad state', st=s.ev("(()=>{const p=document.querySelector('#world .dev-pad');let e=p,out=[];while(e&&e!==document.body){const c=getComputedStyle(e);out.push((e.id||e.className).toString().slice(0,30)+':'+c.display+'/'+c.visibility+'/'+c.opacity);e=e.parentElement}return out})()"))
    s.shot('v-move-nodev-third'); s4 = s.ev('stand()'); p.tap('#world .dev-pad [data-id=n]', force=True); p.wait_for_timeout(800); s5 = s.ev('stand()')
    s.mark('no-dev third-person', pad=s.ev(R, '#world .dev-pad'), chip=s.ev(R, '#lc-satchel'), padMoved=abs(s5['lat']-s4['lat'])+abs(s5['lng']-s4['lng']) > 5e-5)
    s.shot('v-move-nodev-third')
