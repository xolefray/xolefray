# ================================================================ rig adapter (toon.py or avatar.py)
BONE = CORE
SOCKET = (8, 14, 40)
PART_KEYS = ('head', 'neck', 'torso', 'pelvis', 'upper_arm_l', 'fore_arm_l', 'hand_l', 'upper_arm_r', 'fore_arm_r',
             'hand_r', 'thigh_l', 'shin_l', 'foot_l', 'thigh_r', 'shin_r', 'foot_r')


def _rig(rig=None):
    """The character module: explicit rig, else toon.py if it exists (has part_matrices), else avatar.py."""
    if rig is not None:
        return rig
    try:
        import toon
        if hasattr(toon, 'part_matrices'):
            return toon
    except ImportError:
        pass
    return A


def _avatar_parts(style, pose):
    """avatar.py adapter -> the same dict toon.part_matrices returns: name -> (4x4 world at part centre, size).
    Limb parts: local +Y points back toward the parent joint, +Z = character forward."""
    st, p = A._resolve(style, pose)
    R = A._root(p)
    U = R @ A._upper(p)
    out = {'head': (U @ A._head_local(p), (2 * A.HEAD_R, A.HEAD_H, 2 * A.HEAD_R)),
           'neck': (U @ trans(0, 4.05, 0), (0.45, 0.22, 0.45)),
           'torso': (U @ trans(0, 3.18, 0), (2.0, 1.64, 1.0)),
           'pelvis': (R @ trans(0, 2.18, 0), (2.0, 0.36, 1.0))}
    for side in ('l', 'r'):
        ab = A._arm_base(p, side)
        lm = A._leg_m(p, side)
        out['upper_arm_' + side] = (ab @ trans(0, -0.5, 0), (1.0, 1.0, 1.0))
        out['fore_arm_' + side] = (ab @ trans(0, -1.25, 0), (1.0, 0.5, 1.0))
        out['hand_' + side] = (ab @ trans(0, -1.75, 0), (1.0, 0.5, 1.0))
        out['thigh_' + side] = (lm @ trans(0, -0.5, 0), (1.0, 1.0, 1.0))
        out['shin_' + side] = (lm @ trans(0, -1.25, 0), (1.0, 0.5, 1.0))
        out['foot_' + side] = (lm @ trans(0, -1.74, 0.2), (1.04, 0.48, 1.2))
    return out


def parts(style, pose, rig=None):
    """name -> (np 4x4, (sx,sy,sz)) for the active rig (see PART_KEYS)."""
    m = _rig(rig)
    if m is A:
        return _avatar_parts(style, pose)
    d = m.part_matrices(style, pose)
    return {k: (np.asarray(v[0], float).reshape(4, 4), tuple(float(x) for x in v[1])) for k, v in d.items()}


def _sm(M):
    """Rigid part matrix (strip any scale the rig left in)."""
    return A._rigid(M)


def _bone_box(M, size, pos, rot=(0, 0, 0), a=1.0):
    return _add({'kind': 'box', 'size': tuple(float(s) for s in size), 'color': BONE,
                 'm': M @ mat_trs(pos, rot)}, a)


def _bone_seg(a, b, w, a_=1.0):
    M, L = _seg_m(a, b)
    return _add({'kind': 'box', 'size': (w, L, w), 'color': BONE, 'm': M}, a_)


def _bone_ball(M, r, pos, a=1.0):
    return _add({'kind': 'sphere', 'radius': float(r), 'color': BONE, 'm': M @ trans(*pos)}, a)


def _limb_bone(M, size, a, kind='long'):
    """A cartoon 'dog bone' along the part's longest axis (double knobs at both ends)."""
    sx, sy, sz = size
    ax = int(np.argmax(size))
    L = size[ax]
    th = max(0.07, min(0.32, 0.3 * min(s for i, s in enumerate(size) if i != ax)))
    rot = {0: (0, 0, 90), 1: (0, 0, 0), 2: (0, 90, 0)}[ax]
    Mb = M @ mat_trs((0, 0, 0), rot)          # local Y = the long axis
    if ax == 2:
        Mb = M @ rot_x(90)
    if kind == 'hand':
        out = [_bone_box(Mb, (th * 1.7, L * 0.32, th * 1.3), (0, L * 0.12, 0), a=a)]
        for i in range(4):
            x = (-1.5 + i) * th * 0.45
            out.append(_bone_box(Mb, (th * 0.3, L * 0.42, th * 0.32), (x, -L * 0.22, th * 0.2), a=a))
        return out
    if kind == 'foot':
        return [_bone_box(Mb, (th * 1.3, L * 0.6, th * 0.6), (0, -L * 0.05, 0), a=a),
                _bone_box(Mb, (th * 1.5, L * 0.18, th * 0.5), (0, L * 0.32, 0), a=a)]
    y = L * 0.42
    out = [_bone_box(Mb, (th, 2 * y, th), (0, 0, 0), a=a)]
    kn = th * 0.62
    for yy in (-y, y):
        for dx in (-kn * 0.6, kn * 0.6):
            out.append(_bone_ball(Mb, kn, (dx, yy, 0), a))
    return out


def _skull(hm, a):
    """Skull built for a 1.24 x 1.2 head; hm may carry the scale to the actual head size."""
    out = []
    out.append(_add({'kind': 'sphere', 'radius': 0.5, 'color': BONE, 'm': hm @ trans(0, 0.1, -0.02)
                     @ scale_m(1.0, 0.92, 1.0)}, a))
    out.append(_bone_box(hm, (0.64, 0.34, 0.6), (0, -0.33, 0.12), a=a))       # jaw
    out.append(_bone_box(hm, (0.86, 0.26, 0.5), (0, -0.08, 0.06), a=a))       # cheekbones
    dark = {'unlit': True, 'cast': False}
    for sx in (-1, 1):                                                         # eye sockets (opaque: block bone)
        out.append(dict({'kind': 'box', 'size': (0.27, 0.29, 0.1), 'color': SOCKET,
                         'm': hm @ mat_trs((sx * 0.2, 0.07, 0.505), (0, 0, sx * 8))}, **dark))
    out.append(dict({'kind': 'box', 'size': (0.11, 0.12, 0.08), 'color': SOCKET,
                     'm': hm @ mat_trs((0, -0.13, 0.52), (0, 0, 45))}, **dark))   # nose hole
    out.append(dict({'kind': 'box', 'size': (0.56, 0.2, 0.06), 'color': SOCKET,
                     'm': hm @ trans(0, -0.33, 0.47)}, **dark))                   # grin slot
    for i in range(6):                                                         # teeth
        out.append(_bone_box(hm, (0.068, 0.15, 0.05), (-0.225 + 0.09 * i, -0.33, 0.515), a=a))
    return out


def _ribcage(T, a, s):
    """T = torso frame scaled so the torso is 2 x 2 x 1 centred at local (0, 3, 0)."""
    out = []
    for j, y in enumerate((3.74, 3.44, 3.14, 2.86)):
        f = (1.0, 0.98, 0.93, 0.84)[j]
        for sx in (-1, 1):
            pts = [(sx * 0.14, y, -0.3), (sx * 0.56 * f, y + 0.03, -0.26), (sx * 0.8 * f, y - 0.06, 0.0),
                   (sx * 0.62 * f, y - 0.15, 0.26), (sx * 0.17, y - 0.2, 0.34)]
            P_ = [_pt(T, *q) for q in pts]
            for p, q in zip(P_[:-1], P_[1:]):
                M, L = _seg_m(p, q)
                out.append(_add({'kind': 'box', 'size': (0.14 * s, L + 0.1 * s, 0.1 * s), 'color': BONE, 'm': M}, a))
    out.append(_bone_box(T, (0.2, 0.98, 0.1), (0, 3.28, 0.36), a=a))            # sternum
    for i in range(9):                                                          # spine
        out.append(_bone_box(T, (0.28, 0.15, 0.24), (0, 2.2 + 0.215 * i, -0.22), a=a))
    for sx in (-1, 1):                                                          # clavicles
        out.append(_bone_seg(_pt(T, sx * 0.14, 3.94, 0.24), _pt(T, sx * 0.9, 3.98, 0.0), 0.13 * s, a))
    return out


def _pelvis(Pm, a):
    """Pm = pelvis frame scaled to a 2-wide pelvis centred at local (0, 2.2, 0)."""
    out = []
    for sx in (-1, 1):
        out.append(_bone_box(Pm, (0.62, 0.44, 0.26), (sx * 0.42, 2.26, 0.0), (0, 0, -sx * 28), a=a))
        out.append(_bone_ball(Pm, 0.16, (sx * 0.5, 2.02, 0.0), a))
    out.append(_bone_box(Pm, (0.3, 0.36, 0.22), (0, 2.18, -0.14), a=a))       # sacrum
    out.append(_bone_box(Pm, (0.56, 0.11, 0.12), (0, 1.98, 0.2), a=a))        # pubic bar
    return out


def _shell(M, size, a, col=SHELL):
    return {'kind': 'box', 'size': tuple(float(s) for s in size), 'color': col, 'm': M, 'alpha': a,
            'decal': True, 'cast': False, 'emit': 0.55, 'bevel': True}


def xray_items(style, pose, k=1.0, t=0.0, rig=None):
    """Skeleton flash: draw INSTEAD of the character (rig.avatar_items(style, pose))."""
    k = _clamp(float(k))
    pp = parts(style, pose, rig)
    sa = 0.36 + 0.2 * k          # shell alpha per layer (front + back faces both draw)
    ba = 0.55 + 0.45 * k         # bone strength
    out = []
    hm, hs = pp['head']
    hm = _sm(hm)
    tm, ts = pp['torso']
    tm = _sm(tm)
    s = ts[0] / 2.0 if ts[0] < 1.6 else 1.0
    s = max(0.45, min(1.0, (ts[0] / 2.0 + ts[2]) / 2.0))
    # ---- shell
    for name in PART_KEYS:
        if name not in pp or name == 'head':
            continue
        M, sz = pp[name]
        out.append(_shell(_sm(M), sz, sa * (0.85 if name in ('neck', 'pelvis') else 1.0)))
    out.append({'kind': 'sphere', 'radius': 0.5, 'color': SHELL, 'm': hm @ scale_m(hs[0] * 1.02, hs[1], hs[2] * 1.02),
                'alpha': sa, 'decal': True, 'cast': False, 'emit': 0.55})
    # ---- skeleton
    out += _skull(hm @ scale_m(hs[0] / 1.24, hs[1] / 1.2, hs[2] / 1.24), ba)
    if 'neck' in pp:
        nm, ns = pp['neck']
        nm = _sm(nm)
        for yy in (-0.25, 0.25):
            out.append(_bone_box(nm, (ns[0] * 0.55, max(0.06, ns[1] * 0.35), ns[2] * 0.55), (0, yy * ns[1], -0.05 * ns[2]), a=ba))
    T = tm @ scale_m(ts[0] / 2.0, ts[1] / 1.64, ts[2]) @ trans(0, -3.18, 0)
    out += _ribcage(T, ba, s)
    if 'pelvis' in pp:
        pm, ps = pp['pelvis']
        out += _pelvis(_sm(pm) @ scale_m(ps[0] / 2.0, max(0.3, ps[1]) / 0.36, ps[2]) @ trans(0, -2.18, 0), ba)
    for side in ('l', 'r'):
        for nm_, kind in (('upper_arm_', 'long'), ('fore_arm_', 'long'), ('hand_', 'hand'),
                          ('thigh_', 'long'), ('shin_', 'long'), ('foot_', 'foot')):
            if nm_ + side in pp:
                M, sz = pp[nm_ + side]
                out += _limb_bone(_sm(M), sz, ba, kind)
    if _rig(rig) is A:
        st, p = A._resolve(style, pose)
        for side in ('l', 'r'):
            prop = p.get('prop_' + side)
            if prop:
                out += A._held_prop(prop, A.hand_matrix(st, p, side))
    # ---- glow + crackle
    out.append(_sprite(_pt(tm, 0, 0, -ts[2] - 0.4), 4.5 * ts[1] + 2.0, CYAN, 0.55 * k))
    out.append(_sprite(_pt(hm, 0, 0.1 * hs[1], -hs[2] * 0.65), hs[1] * 3.0, CYAN, 0.5 * k))
    st_ = _step(t)
    for i in range(2):
        r = _rng(st_, 41 + i)
        side = 'l' if r.random() < 0.5 else 'r'
        nm_ = ('upper_arm_', 'fore_arm_', 'thigh_')[int(r.random() * 3)] + side
        if nm_ not in pp:
            continue
        M, sz = pp[nm_]
        M = _sm(M)
        sg = -1.0 if side == 'l' else 1.0
        a0 = _pt(M, sg * sz[0] * 0.62, sz[1] * r.uniform(0.1, 0.45), r.uniform(-0.4, 0.4) * sz[2])
        a1 = _pt(M, sg * sz[0] * 0.62, -sz[1] * r.uniform(0.1, 0.45), r.uniform(-0.4, 0.4) * sz[2])
        out += _strand(_jag_path(a0, a1, r, 1.5, seg_len=0.2, max_depth=3), 0.05, k, CYAN, glow_size=7)
    return out


# ================================================================ spiked hair
_SPIKES = [  # (x, z, height, tilt_x(deg, + leans toward +X), tilt_z(+ leans toward +Z), radius, hi)  [1.24 head]
    (0.0, 0.0, 1.55, 0, 0, 0.3, 1), (-0.36, 0.05, 1.35, -9, 2, 0.28, 0), (0.36, 0.0, 1.4, 10, -2, 0.28, 0),
    (0.0, 0.38, 1.25, 0, 12, 0.27, 0), (0.0, -0.38, 1.3, 0, -12, 0.28, 1), (-0.36, 0.38, 1.1, -14, 14, 0.25, 1),
    (0.36, 0.36, 1.12, 14, 13, 0.25, 0), (-0.36, -0.36, 1.15, -13, -13, 0.26, 0), (0.36, -0.36, 1.2, 14, -12, 0.26, 1),
    (-0.6, 0.0, 0.95, -32, 0, 0.24, 0), (0.6, 0.0, 0.95, 32, 0, 0.24, 1), (-0.58, -0.4, 0.85, -30, -18, 0.22, 1),
    (0.58, -0.4, 0.88, 30, -18, 0.22, 0), (0.0, -0.6, 0.95, 0, -30, 0.24, 0), (-0.2, 0.55, 0.8, -8, 26, 0.22, 0),
    (0.24, 0.55, 0.78, 10, 26, 0.22, 1),
]
HAIR_BROWN = (122, 78, 44)


def spiked_style(style):
    """Style dict without its hair (pair with spike_hair). Hair colour kept in 'hair' when it is a dict."""
    if isinstance(style, str):
        m = _rig()
        try:
            st = dict(m.STYLES[style]) if hasattr(m, 'STYLES') else dict(A._style(style))
        except Exception:
            st = dict(A._style(style))
    else:
        st = dict(style or {})
    hair = st.get('hair')
    if isinstance(hair, dict):
        h = dict(hair)
        h['blocks'] = []
        h['kind'] = 'none'
        st['hair'] = h
    else:
        st['hair'] = None
    st['name'] = str(st.get('name', 'x')) + '_spiked'
    return st


def _hair_color(style):
    try:
        st = style if isinstance(style, dict) else None
        if st is None:
            m = _rig()
            st = m.STYLES[style] if hasattr(m, 'STYLES') else A._style(style)
        h = st.get('hair')
        if isinstance(h, dict) and h.get('color'):
            return tuple(h['color'])
        if isinstance(st.get('hair_color'), (tuple, list)):
            return tuple(st['hair_color'])
    except Exception:
        pass
    return HAIR_BROWN


def spike_hair(style, pose, k=1.0, rig=None):
    """Electrocuted hair standing straight up: faceted 4-sided spikes on a cap, sized to the head.
    k 0..1 spike height."""
    hm, hs = parts(style, pose, rig)['head']
    hm = _sm(hm)
    f = hs[0] / 1.24                       # 1.0 on the blocky head, ~0.65 on the slim toon head
    fz = hs[2] / 1.24
    top = hs[1] / 2.0
    col = _hair_color(style)
    hi = tuple(min(255, int(c * 1.25 + 16)) for c in col)
    k = _clamp(float(k))
    out = [{'kind': 'box', 'size': (hs[0] * 1.08, 0.3 * f, hs[2] * 1.08), 'color': col, 'bevel': True,
            'm': hm @ trans(0, top - 0.06 * f, -0.02 * f)},
           {'kind': 'box', 'size': (hs[0] * 1.04, hs[1] * 0.5, 0.3 * fz), 'color': col, 'bevel': True,
            'm': hm @ trans(0, top - hs[1] * 0.25, -hs[2] / 2 + 0.1 * fz)},
           {'kind': 'box', 'size': (hs[0] * 1.0, 0.18 * f, 0.26 * fz), 'color': hi, 'bevel': True,
            'm': hm @ mat_trs((0, top + 0.02, hs[2] / 2 - 0.12 * fz), (0, -10, 0))}]
    for (x, z, h, tx, tz, r, h_i) in _SPIKES:
        H = h * (0.3 + 0.7 * k) * (0.55 + 0.45 * f)
        M = hm @ trans(x * f, top, z * fz) @ rot_z(-tx) @ rot_x(tz) @ rot_y(45) @ trans(0, H / 2 - 0.05, 0)
        out.append({'kind': 'cone', 'radius': r * 1.15 * f, 'height': H, 'segments': 4, 'color': hi if h_i else col,
                    'm': M})
    return out


# ================================================================ aura
def aura(style, pose, t, k=1.0, color=CYAN, rig=None):
    """Pulsing electric glow + crawling arcs around a body (face left clear)."""
    k = _clamp(float(k))
    if k <= 0:
        return []
    pp = parts(style, pose, rig)
    color = tuple(int(c) for c in color)
    tm, ts = pp['torso']
    tm = _sm(tm)
    hm, hs = pp['head']
    hm = _sm(hm)
    t = float(t)
    s = max(0.5, ts[1] / 1.64)
    pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 1.4)
    back = _pt(tm, 0, -0.2 * ts[1], -ts[2] - 0.6)
    out = [_sprite(back, (9.5 + 2.0 * pulse) * s, color, (0.5 + 0.3 * pulse) * k),
           _sprite(_pt(tm, 0, -0.2 * ts[1], -ts[2] - 0.8), (15.0 + 3.0 * pulse) * s, color, (0.18 + 0.1 * pulse) * k),
           _sprite(_pt(hm, 0, 0.15 * hs[1], -hs[2] * 0.75), hs[1] * 3.4, color, (0.45 + 0.2 * pulse) * k)]
    sheen = (0.13 + 0.1 * pulse) * k
    for name in PART_KEYS:
        if name in ('head', 'neck') or name not in pp:
            continue
        M, sz = pp[name]
        out.append(_add({'kind': 'box', 'size': tuple(v * 1.08 + 0.06 for v in sz), 'color': color, 'm': _sm(M)}, sheen))
    # crawling arcs along limbs / torso edges
    st_ = _step(t)
    paths = []
    for side in ('l', 'r'):
        sg = -1.0 if side == 'l' else 1.0
        for nm in ('upper_arm_', 'fore_arm_', 'thigh_', 'shin_'):
            if nm + side in pp:
                M, sz = pp[nm + side]
                paths.append((_sm(M), (sg * sz[0] * 0.62, sz[1] * 0.5, sz[2] * 0.3), (sg * sz[0] * 0.62, -sz[1] * 0.5, -sz[2] * 0.3)))
        paths.append((tm, (sg * ts[0] * 0.56, -ts[1] * 0.5, ts[2] * 0.3), (sg * ts[0] * 0.56, ts[1] * 0.5, -ts[2] * 0.3)))
    rr = _rng(st_, 901)
    pick = sorted(range(len(paths)), key=lambda i: rr.random())[:5]
    for j, i in enumerate(pick):
        M, a, b = paths[i]
        r = _rng(st_, 950 + j)
        u0 = r.uniform(0.0, 0.3)
        u1 = min(1.0, u0 + r.uniform(0.5, 0.8))
        pa = _v(a) + (_v(b) - _v(a)) * u0
        pb = _v(a) + (_v(b) - _v(a)) * u1
        pts = _jag_path(_pt(M, *pa), _pt(M, *pb), r, 1.6, seg_len=0.2, max_depth=3)
        out += _strand(pts, 0.065 * s, k, color, glow_size=7, glow_alpha=0.3)
    c = _pt(tm, 0, -ts[1] * 0.3, 0)
    for i in range(5):
        a = t * 1.3 + i * 2 * math.pi / 5
        y = -2.4 * s + 4.6 * s * ((i * 0.37 + t * 0.25) % 1.0)
        q = c + np.array([math.cos(a) * 1.9 * s, y, math.sin(a) * 1.4 * s])
        tw = 0.5 + 0.5 * math.sin(t * 7 + i * 1.7)
        out.append(_sprite(q, (0.5 + 0.5 * tw) * s, CORE, (0.4 + 0.6 * tw) * k, kind='sparkle', roll=40 * t + i * 30))
    return out


