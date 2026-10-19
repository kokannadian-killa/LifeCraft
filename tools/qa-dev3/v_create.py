from localsess import *
R = "(s)=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();return [Math.round(b.left),Math.round(b.top),Math.round(b.right),Math.round(b.bottom)]}"
def pre(s):
    s.mark('create rects', form=s.ev(R,'form.create'), eyebrow=s.ev(R,'form.create .eyebrow'), h2=s.ev(R,'form.create h2'), note=s.ev(R,'form.create .note'), pad=s.ev("getComputedStyle(document.querySelector('form.create')).padding"))
    s.shot('v4-create-sheet')
with local('v-create', pre=pre) as s: pass
