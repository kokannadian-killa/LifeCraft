from lc import *
with Session('01-intro', profile='/tmp/dev3-intro-profile', fresh=True) as s:
    p = s.page
    s.timed('goto ?intro=1 domcontentloaded', lambda: p.goto(BASE + '?intro=1', wait_until='domcontentloaded'))
    s.timed('intro root present', lambda: p.wait_for_selector('#intro', state='attached', timeout=10000))
    p.wait_for_timeout(2500)
    st = s.ev("(()=>{const r=document.getElementById('intro');if(!r)return null;const v=r.querySelector('video');return {state:r.dataset.state,end:r.dataset.end,paused:v&&v.paused,ct:v&&v.currentTime,dur:v&&v.duration,rs:v&&v.readyState,err:v&&v.error&&v.error.code,canH264:v&&v.canPlayType('video/mp4; codecs=\"avc1.42E01E\"'),begin:!r.querySelector('.intro-begin').hidden,skip:!!r.querySelector('.intro-skip')}})()")
    s.mark('intro state @2.5s', st=st); s.shot('01-intro-2s')
    p.wait_for_timeout(5000)
    st2 = s.ev("(()=>{const r=document.getElementById('intro');if(!r)return 'gone';const v=r.querySelector('video');return {state:r.dataset.state,end:r.dataset.end,ct:v.currentTime,dur:v.duration}})()")
    s.mark('intro state @7.5s', st=st2); s.shot('01-intro-7s')
    if st2 != 'gone':
        b = p.query_selector('#intro .intro-begin:not([hidden])')
        if b: s.timed('tap to begin', lambda: b.click()); p.wait_for_timeout(3000); s.mark('after tap', st=s.ev("(()=>{const r=document.getElementById('intro');if(!r)return 'gone';const v=r.querySelector('video');return {state:r.dataset.state,ct:v.currentTime,dur:v.duration}})()")); s.shot('01-intro-after-tap')
        # wait for it to end, up to 90 s
        t = time.time()
        try: p.wait_for_selector('#intro', state='detached', timeout=90000)
        except Exception as e: s.mark('intro not finished after 90s')
        s.mark('intro done wait', ms=int((time.time()-t)*1000), end=s.ev("document.getElementById('intro')?document.getElementById('intro').dataset.end:'removed'"))
    p.wait_for_timeout(1500)
    s.shot('01-after-intro'); s.mark('broken', imgs=s.broken_images(), art_ok=s.ev("document.documentElement.classList.contains('art-ok')"), create=s.ev("!!document.querySelector('form.create')"))
