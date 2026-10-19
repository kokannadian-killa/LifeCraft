"""v55 view unifier: shared cell + stance.py pivot (feet for loco, torso for
collapsed clips / chain_lady, cross-view body-jump guard ≤0.15 m).
Every view of a billboard entity gets the SAME cell w×h and base-centre pivot.
"""
import sys, os, json, math, shutil, numpy as np
from PIL import Image
MARGIN = 8


def _load(d, fv):
    A = Image.open(f'{d}/{fv["maps"]["albedo"]}').convert('RGBA'); aw, ah = A.size
    aux = {}
    for k in ('normal', 'emissive'):
        p = f'{d}/{fv["maps"].get(k, "")}'
        if k in fv['maps'] and os.path.exists(p):
            im = Image.open(p); s = im.width / aw
            aux[k] = (im.convert('RGBA' if im.mode == 'RGBA' else 'RGB').resize((aw, ah), Image.BILINEAR)
                      if s != 1 else im.convert('RGBA' if im.mode == 'RGBA' else 'RGB'), s)
    return A, aux


def _nframes(fv):
    return max(c['start'] + c['count'] for c in fv['clips'].values())


def _rescale(fv, A, aux, s):
    cw, ch = fv['cell']; cols = fv['cols']; n = _nframes(fv); rows = math.ceil(n / cols)
    nw, nh = int(round(cw * s)), int(round(ch * s))

    def rt(im):
        o = Image.new(im.mode, (nw * cols, nh * rows),
                      (128, 128, 255, 0) if im.mode == 'RGBA' else (0, 0, 0))
        for i in range(n):
            o.paste(im.crop(((i % cols) * cw, (i // cols) * ch,
                             (i % cols + 1) * cw, (i // cols + 1) * ch)).resize((nw, nh), Image.LANCZOS),
                    ((i % cols) * nw, (i // cols) * nh))
        return o

    fv = dict(fv, cell=[nw, nh])
    return fv, rt(A), {k: (rt(im), sc) for k, (im, sc) in aux.items()}


def _idle_body_and_feet(A, fv):
    """Return (feet_stance_x, body_cx) for locomotion pivot choice."""
    from stance import stance_cx_view, body_cx_clip
    a = np.asarray(A)[..., 3]
    feet = stance_cx_view(a, fv, mode='auto')
    cn = 'idle' if 'idle' in fv.get('clips', {}) else next(iter(fv.get('clips', {})), None)
    body = body_cx_clip(a, fv, cn) if cn else feet
    if body is None:
        body = feet
    return float(feet), float(body)


def _measure_with_pivot(A, fv, px):
    """Extent around a chosen pivot; collapsed frames use body stance as ref."""
    from stance import stance_cx_frame, LOCOMOTION, is_collapsed_clip
    from scipy import ndimage as nd
    cw, ch = fv['cell']; cols = fv['cols']; a = np.asarray(A)[..., 3]; n = _nframes(fv)
    i0 = fv['clips'].get('idle', {'start': 0})['start']
    t = a[(i0 // cols) * ch:(i0 // cols + 1) * ch, (i0 % cols) * cw:(i0 % cols + 1) * cw] > 128
    rows = t.sum(1); thr = max(3, rows.max() * .02); ys = np.where(rows >= thr)[0]
    if not len(ys):
        return None
    yb = ys.max() + 1
    inj = set()
    for cn, c in fv['clips'].items():
        if cn not in LOCOMOTION and cn not in ('death', 'die'):
            inj |= set(range(c['start'], c['start'] + c['count']))
    skip = set()
    for cn, c in fv['clips'].items():
        if cn in ('death', 'die'):
            skip |= set(range(c['start'], c['start'] + c['count']))
    ext = [0, 0, 0, 0]
    for i in range(n):
        if i in skip:
            continue
        f = a[(i // cols) * ch:(i // cols + 1) * ch, (i % cols) * cw:(i % cols + 1) * cw] > 24
        if not f.any():
            continue
        lab, k = nd.label(f)
        if k > 1:
            sz = nd.sum(f, lab, range(1, k + 1)); f = np.isin(lab, 1 + np.where(sz >= 6)[0])
        yy, xx = np.nonzero(f)
        ref = px
        if i in inj:
            # v53: collapsed clips centre on torso
            sx = stance_cx_frame(
                a[(i // cols) * ch:(i // cols + 1) * ch, (i % cols) * cw:(i % cols + 1) * cw],
                mode='body')
            if sx is not None:
                ref = sx
        ext = [max(ext[0], ref - xx.min()), max(ext[1], xx.max() + 1 - ref),
               max(ext[2], yb - yy.min()), max(ext[3], yy.max() + 1 - yb)]
    return px, float(yb), ext


def _height_m_for(ent):
    """Best-effort metres-per-pixel from nearby manifest."""
    try:
        import json as _json
        # walk up for sprites/manifest.json
        cur = os.path.abspath(ent)
        for _ in range(6):
            cur = os.path.dirname(cur)
            mp = os.path.join(cur, 'sprites', 'manifest.json')
            if os.path.exists(mp):
                M = _json.load(open(mp))
                break
            mp = os.path.join(cur, 'manifest.json')
            if os.path.exists(mp):
                M = _json.load(open(mp))
                break
        else:
            return None
        base = os.path.basename(ent.rstrip('/'))
        parent = os.path.basename(os.path.dirname(ent.rstrip('/')))
        # lords / stalkers
        for g in ('lords', 'stalkers'):
            if g in M and base in M[g]:
                return M[g][base].get('height_m')
        # entries under hordes/player/npcs
        for key, e in M.get('entries', {}).items():
            d = (e.get('dir') or '').rstrip('/')
            if d.endswith(base) or key.endswith(base) or key.endswith(f'{parent}/{base}'):
                return e.get('height_m')
    except Exception:
        return None
    return None


def _make_iou_fn(data, cands, mpp, hm, n_steps=9):
    """Return pivots -> max |IoU body shift| incl. mirrored 34/side (qa_iou pairs)."""
    from PIL import Image as _Image
    from stance import MINIMAX_STEPS
    n_steps = n_steps or MINIMAX_STEPS
    CM = 0.04; R0 = 30
    # Prefer view-name keys: map dir -> view label (front/34/side/back)
    dir_to_views = {}
    # data keys are dirs; recover view names from frames root later via cands dirs only
    cache = {}  # dir -> {step_i: sil, 'm'+step: mirrored sil}
    meta = {}
    for d, (fv, A, aux) in data.items():
        if d not in cands:
            continue
        feet_x, body_x = cands[d][0], cands[d][1]
        a = np.asarray(A)[..., 3]
        cw, ch = fv['cell']; cols = fv['cols']
        cl = fv['clips'].get('idle') or next(iter(fv['clips'].values()))
        i = cl['start']
        t = a[(i // cols) * ch:(i // cols + 1) * ch, (i % cols) * cw:(i % cols + 1) * cw]
        sc = hm / ch / CM
        im0 = _Image.fromarray(t).resize((max(1, round(cw * sc)), max(1, round(ch * sc))), _Image.BILINEAR)
        m0 = np.asarray(im0) >= 102
        entry = {}
        for si in range(n_steps):
            tt = si / max(1, n_steps - 1)
            piv_x = feet_x * (1 - tt) + body_x * tt
            G = np.zeros((m0.shape[0], 600), bool)
            o = int(300 - piv_x * sc)
            x0, x1 = max(0, o), min(600, o + m0.shape[1])
            G[:, x0:x1] = m0[:, x0 - o:x1 - o]
            entry[si] = G
            entry[round(piv_x, 4)] = G
        cache[d] = entry
        meta[d] = (feet_x, body_x, sc, m0)

    def sil_at(d, piv_x, mirror=False):
        entry = cache[d]
        key = round(piv_x, 4)
        if key in entry:
            G = entry[key]
        else:
            best_k = min((k for k in entry if isinstance(k, float)), key=lambda k: abs(k - piv_x))
            G = entry[best_k]
        return G[:, ::-1] if mirror else G

    def best_shift(A, B):
        h = min(A.shape[0], B.shape[0]); A, B = A[-h:], B[-h:]
        best = 0; best_iou = -1.0
        for sh in range(-R0, R0 + 1):
            Bs = np.roll(B, sh, 1)
            iou = (A & Bs).sum() / max(1, (A | Bs).sum())
            if iou > best_iou:
                best_iou = iou; best = sh
        return abs(best) * CM

    # Label dirs by path suffix
    def label(d):
        d = d.rstrip('/')
        return d.split('/')[-1]  # front, 34, side, back

    L = {label(d): d for d in cache}
    # qa_iou pairs
    pair_specs = []  # (dir_a, mir_a, dir_b, mir_b)
    if 'front' in L and '34' in L:
        pair_specs += [(L['front'], False, L['34'], False), (L['front'], False, L['34'], True)]
        if 'side' in L:
            pair_specs.append((L['34'], False, L['side'], False))
        if 'back' in L:
            pair_specs += [(L['34'], False, L['back'], False), (L['34'], True, L['back'], False)]
    elif 'front' in L and 'side' in L:
        pair_specs += [(L['front'], False, L['side'], False), (L['front'], False, L['side'], True)]
    # fallback: all unordered pairs
    if not pair_specs:
        keys = list(cache)
        pair_specs = [(a, False, b, False) for i, a in enumerate(keys) for b in keys[i + 1:]]

    def iou_fn(piv):
        if len(cache) < 2:
            return 0.0
        return max(best_shift(sil_at(a, piv[a], ma), sil_at(b, piv[b], mb))
                   for a, ma, b, mb in pair_specs)

    return iou_fn



def _make_rendered_score_fn(ent, data, cands, hm):
    """pivots(dir->x) -> (max_body, max_em15) via rendered_metric (tasbot copy)."""
    import rendered_metric as _rm
    return _rm.make_pivot_scorer(ent, clips=('idle', 'walk'), hm=hm)



def unify_single(ent, quality=None, margin=MARGIN, verbose=True):
    return unify(ent, quality, margin, verbose, single=True)


def unify(ent, quality=None, margin=MARGIN, verbose=True, single=False):
    from stance import (LOCOMOTION, force_torso_entity, choose_view_pivots,
                        minimax_view_pivots, minimax_entity, em15_cx_clip,
                        stance_cx_frame, BODY_JUMP_M)
    rp = f'{ent}/frames.json'; root = json.load(open(rp)); V = root.get('views')
    if single:
        V = {'front': {'dir': '', 'cell': root['cell']}}
    if not isinstance(V, dict) or not V:
        return None
    own = {}
    for v, e in V.items():
        if isinstance(e, dict) and os.path.exists(f'{ent}/{e["dir"]}frames.json'):
            own.setdefault(e['dir'], []).append(v)
    data = {}
    fd = V.get('front', {}).get('dir', 'views/front/') if isinstance(V.get('front'), dict) else 'views/front/'
    refh = json.load(open(f'{ent}/{fd}frames.json'))['cell'][1] if os.path.exists(f'{ent}/{fd}frames.json') else None
    for d in own:
        fv = json.load(open(f'{ent}/{d}frames.json')); A, aux = _load(f'{ent}/{d}', fv)
        if refh and fv['cell'][1] != refh:
            fv, A, aux = _rescale(fv, A, aux, refh / fv['cell'][1])
        data[d] = (fv, A, aux)

    if not data:
        return None

    hm = _height_m_for(ent)
    # use front cell height for mpp estimate
    front_d = 'views/front/' if 'views/front/' in data else next(iter(data))
    ch0 = data[front_d][0]['cell'][1]
    mpp = (hm / ch0) if hm else (1.8 / ch0)  # fallback ~human

    # feet + body (+ em15 for bone_file minimax ents) per view dir
    use_mm = minimax_entity(ent)
    cands = {}
    for d, (fv, A, aux) in data.items():
        feet, body = _idle_body_and_feet(A, fv)
        if use_mm:
            a = np.asarray(A)[..., 3]
            cn = 'idle' if 'idle' in fv.get('clips', {}) else next(iter(fv.get('clips', {})), None)
            em = em15_cx_clip(a, fv, cn) if cn else None
            if em is None:
                em = feet
            cands[d] = (feet, body, float(em))
        else:
            cands[d] = (feet, body)

    force_body = force_torso_entity(ent)
    base = os.path.basename(ent.rstrip('/'))
    if force_body:
        pivots = choose_view_pivots(
            {k: (v[0], v[1]) for k, v in cands.items()}, mpp, force_body=True)
    elif use_mm:
        # tasbot rendered metric (offline copy of qa-tasbot.html + qa_rmask)
        score_fn = _make_rendered_score_fn(ent, data, cands, hm)
        pivots = minimax_view_pivots(
            cands, mpp, jump_max=BODY_JUMP_M, body_cap=0.20, score_fn=score_fn)
    else:
        jump = 0.10 if base == 'leviathan' else BODY_JUMP_M
        pivots = choose_view_pivots(cands, mpp, force_body=False, jump_max=jump)

    measured = {}
    for d, (fv, A, aux) in data.items():
        px = pivots[d]
        m = _measure_with_pivot(A, fv, px)
        if m:
            measured[d] = (fv, A, aux, m)

    if not measured:
        return None

    L = max(max(m[2][0], m[2][1]) for _, _, _, m in measured.values())
    T = max(m[2][2] for _, _, _, m in measured.values())
    B = max(m[2][3] for _, _, _, m in measured.values())
    half = int(math.ceil(L)) + margin; W = 2 * half; W += W % 4 and 4 - W % 4; half = W // 2
    top = int(math.ceil(T)) + margin; H = top + int(math.ceil(B)) + 2; H += H % 2
    q = quality or {}

    for d, (fv, A, aux, (px, py, ext)) in measured.items():
        cw, ch = fv['cell']; cols = fv['cols']; n = _nframes(fv); rows = math.ceil(n / cols)
        dx, dy = int(round(half - px)), int(round(top - py))
        inj = set()
        for cn, c in fv['clips'].items():
            if cn in LOCOMOTION or cn in ('death', 'die'):
                continue
            inj |= set(range(c['start'], c['start'] + c['count']))
        a_arr = np.asarray(A)[..., 3]
        xshift = [0] * n
        for i in inj:
            t = a_arr[(i // cols) * ch:(i // cols + 1) * ch, (i % cols) * cw:(i % cols + 1) * cw]
            if not (t > 24).any():
                continue
            # v53: re-centre collapsed clips by torso onto the loco pivot
            sx = stance_cx_frame(t, mode='body')
            if sx is not None:
                xshift[i] = int(round(px - sx))

        def pack(src, bg, mode):
            out = Image.new(mode, (W * cols, H * rows), bg)
            for i in range(n):
                tile = src.crop(((i % cols) * cw, (i // cols) * ch,
                                 (i % cols + 1) * cw, (i // cols + 1) * ch))
                fr = Image.new(mode, (W, H), bg)
                fr.paste(tile, (dx + xshift[i], dy))
                out.paste(fr, ((i % cols) * W, (i // cols) * H))
            return out

        dd = f'{ent}/{d}'
        A2 = pack(A, (0, 0, 0, 0), 'RGBA')
        A2.save(f'{dd}/{fv["maps"]["albedo"]}', quality=q.get('albedo', 74),
                alpha_quality=q.get('alpha', 62), method=6)
        for k, (im, s) in aux.items():
            bg = (128, 128, 255) if k == 'normal' else (0, 0, 0)
            if im.mode == 'RGBA':
                bg = bg + (0,)
            o = pack(im, bg, im.mode)
            if s != 1:
                o = o.resize((max(1, round(o.width * s)), max(1, round(o.height * s))), Image.LANCZOS)
            o.save(f'{dd}/{fv["maps"][k]}', quality=q.get(k, 72 if k == 'normal' else 60), method=6)
        fv.update(cell=[W, H], rows=rows, atlas=[W * cols, H * rows], pivot_px=[half, top],
                  pivot_rule=('v55 repack: shared cell; loco=feet (bone_file minimax, rendered body≤0.20) / '
                              'chain_lady torso; collapsed re-centred on torso; ≥8 px margin'))
        if any(v in ('34', 'side') for v in own[d]):
            fv['faces'] = 'left'
        json.dump(fv, open(f'{dd}/frames.json', 'w'), indent=1)
        if os.path.isdir(f'{dd}/phone'):
            shutil.rmtree(f'{dd}/phone')
        if verbose:
            which = 'body' if abs(px - cands[d][1]) <= abs(px - cands[d][0]) + 1e-6 else 'feet'
            print(f'  {os.path.basename(ent)}/{d} cell {cw}x{ch} -> {W}x{H} pivot {which} shift {dx:+d},{dy:+d}')

    if single:
        return [W, H]
    for v, e in V.items():
        if isinstance(e, dict):
            e['cell'] = [W, H]
    f0 = measured.get('views/front/', next(iter(measured.values())))[0]
    root.update(cell=[W, H], rows=f0['rows'], atlas=f0['atlas'], pivot_px=[half, top],
                pivot_rule=f0['pivot_rule'])
    if any(v in V for v in ('34', 'side')):
        root['faces'] = 'left'
        root['faces_note'] = ('34/side art faces image-LEFT: show un-mirrored when the camera sees '
                              'the character moving screen-left (mir = faces==="left" ? rel>0 : rel<0)')
    root.pop('phone', None)
    json.dump(root, open(rp, 'w'), indent=1)
    return [W, H]


if __name__ == '__main__':
    for e in sys.argv[1:]:
        print(e.rstrip('/'), unify(e.rstrip('/')))
