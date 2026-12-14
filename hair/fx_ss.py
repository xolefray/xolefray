"""fx_ss.py - FX for the static-shock film: lightning, arcs, sparks, the x-ray skeleton flash, spiked hair,
aura, flames, house fire, cartoon smoke / explosions / shockwave and the Earth + moon space scene.
Owner: FX agent.  Everything is a pure function of its arguments (deterministic, no state between frames).

CONTRACT (names fixed by briefs/BRIEF.md)
    CYAN = (90, 230, 255); CORE = (235, 252, 255)
    bolt(a, b, t, seed=0, width=0.22, jag=1.0, branches=2, color=CYAN, k=1.0) -> items
        jagged chunky lightning from world a to b. Re-jags every 1/15 s (t is quantised), deterministic from
        (seed, step). width = white core thickness (cyan sheath 2.6x, glow ~10x). k 0..1 fades + thins it.
    arcs(pos, t, seed=0, n=5, radius=0.8, k=1.0) -> items         crackling mini arcs around a point
    sparks(pos, t, seed=0, n=14, speed=6.0, dir=None, k=1.0) -> items
        t = seconds since emission; cyan-white shards fly out under gravity, gone by ~0.6 s.
        dir = (x,y,z) aims them in a ~35 deg cone (None = all round).
    RIG: character fx take rig=None -> toon.py (part_matrices) if present, else avatar.py via an adapter.
    parts(style, pose, rig=None) -> {name: (4x4, size)} (toon.part_matrices or the avatar adapter).
    xray_items(style, pose, k=1.0, t=0.0, rig=None) -> items
        THE SKELETON FLASH. Use INSTEAD of toon.avatar_items(style, pose) (same style + pose): translucent
        electric-blue body shell + glowing white chunky skeleton (skull with dark sockets + grin, spine, ribs,
        sternum, clavicles, pelvis, limb bones with knobby ends, finger/foot bones) following every pose key
        (built per part from part_matrices: elbows/knees bend). Held props: add them yourself (toon rig).
        t drives two small crackling arcs on the body. Alternate xray / normal frames for the flicker.
    spike_hair(style, pose, k=1.0, rig=None) -> items   brown faceted spikes standing up, sized to the head
    spiked_style(style) -> style dict with hair removed (toon: hair=None).  Recipe:
        st = spiked_style('milo'); items = toon.avatar_items(st, pose) + spike_hair('milo', pose)
        (works with xray_items(st, pose) + spike_hair(...) too)
    aura(style, pose, t, k=1.0, color=CYAN, rig=None) -> items     pulsing halo behind the body + blue body sheen
        (torso/limbs only, never the face) + crawling arcs along the limbs + orbiting sparkles
    puff(pos, t, seed=0, size=1.0, color=(240,240,240)) -> items    bulbous faceted cartoon smoke, gone by 1.2 s
    flames(pos, size, t, seed=0) -> items        low-poly flame tongues (size = ~height), flickering, embers
    house_fire(t, k=1.0, windows=None, roof=None, lot_x=0.0, smoke=None) -> items   a building on fire:
        windows = [(centre xyz on the glass, (w, h)[, outward normal (default +Z)])], roof = (a, b) burning
        edge, smoke = column base. windows=None -> set_town's Milo house at lot_x. k 0..1 spread
        (0.3 = windows only, 1 = windows + roof + full smoke column).
    shockwave(pos, t, radius=8.0) -> items       flat ring + low wall racing out along the ground (0.7 s)
    explode(pos, t, seed=0, size=1.0) -> items   flash + spiky orange burst + debris + grey puff (1.3 s)
    space_items(t, beam=0.0, bounce=0.0) -> items
        Earth (faceted low-poly sphere, blocky continents, ice caps, night side + a few city lights), the
        moon, and the cyan BEAM: beam 0..1 = head travelling from the Earth's surface to the moon,
        bounce 0..1 = the ricochet travelling off the moon (impact flash + shockwave ring while it starts).
    SPACE  landmarks: 'earth' (centre), 'earth_r', 'moon', 'moon_r', 'src' (beam start on Earth),
           'hit' (moon impact point), 'out' (bounce direction)
    CAMS   'space_wide' (both bodies, 9:16), 'space_close' (the moon hit), 'space_earth' (beam leaving Earth)
    SPACE_LOOK  frame look dict for the space shots: {**SPACE_LOOK, 'cam': ..., 'items': ...}

NOTES
    The lightning look = white additive core + translucent cyan 'decal' sheath (keeps its colour on a bright
    day sky) + additive glow sprites; looks best with post bloom >= 0.25 (world.look 'night' has 0.25).
    xray: the shell is translucent and does not write depth; bones are additive, so they glow through it.
"""
import math
import random

import numpy as np

import avatar as A
import props as P
from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m

CYAN = (90, 230, 255)
CORE = (235, 252, 255)
SHELL = (36, 118, 255)
ORANGE = (255, 128, 24)
FLAME_Y = (255, 214, 64)
FLAME_R = (236, 66, 20)
SMOKE = (64, 60, 66)
STEP = 15.0            # lightning re-jag rate (steps per second)
G = 9.8


# ================================================================ small helpers
def _v(x):
    return np.asarray(x, float)


def _unit(x):
    x = _v(x)
    n = np.linalg.norm(x)
    return x / n if n > 1e-12 else np.array([0.0, 1.0, 0.0])


def _rng(*keys):
    s = 1469598103
    for k in keys:
        s = (s * 1000003 + (int(k) & 0xFFFFFFFF)) & 0xFFFFFFFFFFFF
    return random.Random(s)


def _step(t):
    return int(math.floor(float(t) * STEP + 1e-6))


def _clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def _mix(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def _perp(d):
    d = _unit(d)
    ref = np.array([0.0, 1.0, 0.0]) if abs(d[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = _unit(np.cross(d, ref))
    e2 = np.cross(d, e1)
    return e1, e2


def _seg_m(a, b, roll=0.0):
    M, L = A._seg_m(a, b)
    if roll:
        M = M @ rot_y(roll)
    return M, L


def _add(it, alpha=1.0):
    it.update({'blend': 'add', 'unlit': True, 'emit': 1.0, 'cast': False, 'alpha': float(_clamp(alpha))})
    return it


def _sprite(pos, size, color, alpha, kind='glow', roll=0.0, blend='add'):
    col = tuple(int(c) for c in color)
    it = {'kind': 'quad', 'billboard': True, 'pos': tuple(float(x) for x in pos), 'size': (float(size), float(size)),
          'img': P._radial(kind, col), 'tex_key': ('fxss_' + kind, col), 'unlit': True, 'cast': False,
          'emit': 1.0, 'alpha': float(_clamp(alpha)), 'roll': float(roll)}
    if blend:
        it['blend'] = blend
    return it


def _pt(M, x, y, z):
    v = M @ np.array([x, y, z, 1.0])
    return v[:3]


# ================================================================ lightning core
def _jag_path(a, b, rng, jag, seg_len=None, max_depth=5, decay=0.56):
    a, b = _v(a), _v(b)
    d = b - a
    L = float(np.linalg.norm(d))
    e1, e2 = _perp(d)
    if seg_len is None:
        seg_len = max(0.9, L / 11.0)
    depth = int(round(math.log2(max(L / seg_len, 1.0))))
    depth = max(1, min(max_depth, depth))
    pts = [a, b]
    amp = jag * L * 0.17
    for _ in range(depth):
        new = [pts[0]]
        for p, q in zip(pts[:-1], pts[1:]):
            u, w = rng.uniform(-1, 1), rng.uniform(-1, 1)
            new += [(p + q) / 2 + e1 * u * amp + e2 * w * amp * 0.75, q]
        pts = new
        amp *= decay
    return pts


def _strand(pts, w, k, color, taper=0.35, glow=True, glow_size=11.0, glow_alpha=0.4):
    """Render a polyline as chunky lightning: additive white core, translucent cyan sheath, glow sprites."""
    out = []
    n = len(pts) - 1
    if n < 1 or k <= 0.0:
        return out
    kw = 0.55 + 0.45 * k
    for i in range(n):
        p, q = pts[i], pts[i + 1]
        u = (i + 0.5) / n
        ww = w * kw * (1.0 - taper * u)
        M, L = _seg_m(p, q, roll=37.0 * i)
        sh = ww * 3.0
        out.append({'kind': 'box', 'size': (sh, L + sh * 0.55, sh), 'color': color, 'm': M, 'unlit': True,
                    'emit': 1.0, 'alpha': _clamp(0.78 * k + 0.1), 'decal': True, 'cast': False})
        out.append(_add({'kind': 'box', 'size': (ww, L + ww * 0.9, ww), 'color': CORE, 'm': M}, k))
        if glow and i % 2 == 0:
            out.append(_sprite((p + q) / 2, ww * glow_size, color, glow_alpha * k))
    return out


def _bolt_pts(a, b, seed, step, jag, branches):
    rng = _rng(seed, step, 77)
    main = _jag_path(a, b, rng, jag)
    br = []
    d = _v(b) - _v(a)
    L = float(np.linalg.norm(d))
    e1, e2 = _perp(d)
    for j in range(int(branches)):
        r = _rng(seed, step, 1000 + j)
        i0 = int(r.uniform(0.15, 0.75) * (len(main) - 1))
        p0 = main[i0]
        side = e1 * r.uniform(-1, 1) + e2 * r.uniform(-1, 1)
        dirn = _unit(_unit(d) * r.uniform(0.6, 1.1) + _unit(side) * r.uniform(0.6, 1.0))
        bl = L * r.uniform(0.14, 0.3)
        br.append(_jag_path(p0, p0 + dirn * bl, r, jag * 1.3, seg_len=max(0.5, bl / 5), max_depth=3))
    return main, br


def bolt(a, b, t, seed=0, width=0.22, jag=1.0, branches=2, color=CYAN, k=1.0):
    """Jagged chunky lightning a -> b; re-jags on a 1/15 s step. k 0..1 intensity."""
    k = _clamp(float(k))
    if k <= 0.0:
        return []
    color = tuple(int(c) for c in color)
    main, brs = _bolt_pts(a, b, seed, _step(t), jag, branches)
    out = _strand(main, width, k, color)
    for bp in brs:
        out += _strand(bp, width * 0.55, k * 0.9, color, taper=0.6, glow_alpha=0.22)
    out.append(_sprite(a, width * 16, color, 0.7 * k))
    out.append(_sprite(a, width * 6, CORE, 0.8 * k))
    out.append(_sprite(b, width * 20, color, 0.75 * k))
    out.append(_sprite(b, width * 7, CORE, 0.9 * k))
    return out


def arcs(pos, t, seed=0, n=5, radius=0.8, k=1.0):
    """Small crackling arcs around pos (doorknob, fingertips, cocoon, glass box). Re-jags every 1/15 s."""
    k = _clamp(float(k))
    if k <= 0.0:
        return []
    c = _v(pos)
    st = _step(t)
    w = 0.075 * radius / 0.8
    out = []
    for i in range(int(n)):
        r = _rng(seed, st, 300 + i)
        on = r.random()
        d0 = _unit((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))
        d1 = _unit(d0 + _unit((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))) * 1.1)
        f0, f1 = r.uniform(0.15, 0.5), r.uniform(0.75, 1.1)
        if on < 0.18:
            continue
        a = c + d0 * radius * f0
        b = c + d1 * radius * f1
        pts = _jag_path(a, b, r, 1.6, seg_len=max(0.12, radius * 0.22), max_depth=3)
        out += _strand(pts, w, k, CYAN, taper=0.5, glow_size=8, glow_alpha=0.3)
        out.append(_sprite(b, w * 8, CORE, 0.6 * k))
    fl = 0.6 + 0.4 * _rng(seed, st, 5).random()
    out.append(_sprite(c, radius * 2.4, CYAN, 0.55 * k * fl))
    out.append(_sprite(c, radius * 0.7, CORE, 0.8 * k * fl))
    return out


def sparks(pos, t, seed=0, n=14, speed=6.0, dir=None, k=1.0):
    """Shards flying out under gravity; t = seconds since emission; gone by ~0.6 s."""
    t = float(t)
    if t < 0 or k <= 0:
        return []
    p0 = _v(pos)
    aim = None if dir is None else _unit(dir)
    out = []
    for i in range(int(n)):
        r = _rng(seed, 500 + i)
        g = _unit((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))
        sp = speed * r.uniform(0.55, 1.25)
        life = r.uniform(0.38, 0.62)
        delay = r.uniform(0.0, 0.06)
        if aim is not None:
            g = _unit(aim + g * 0.62)
        tl = t - delay
        if tl < 0 or tl > life:
            continue
        u = tl / life
        v0 = g * sp
        p = p0 + v0 * tl + np.array([0.0, -0.5 * G * 0.7 * tl * tl, 0.0])
        vel = v0 + np.array([0.0, -G * 0.7 * tl, 0.0])
        vs = float(np.linalg.norm(vel))
        ln = max(0.12, min(0.9, vs * 0.05)) * (1.0 - 0.6 * u) * (0.6 + 0.4 * k)
        tail = p - _unit(vel) * ln
        M, L = _seg_m(tail, p)
        col = _mix(CORE, CYAN, u)
        wd = 0.11 * (1.0 - 0.5 * u)
        out.append({'kind': 'box', 'size': (wd, L, wd), 'color': col, 'm': M, 'unlit': True, 'emit': 1.0,
                    'cast': False})
        out.append(_sprite(p, 0.7 * (1 - u) + 0.2, CYAN, 0.7 * (1 - u) * k))
    if t < 0.12:
        out.append(_sprite(p0, speed * 0.22, CYAN, (1 - t / 0.12) * 0.9 * k))
        out.append(_sprite(p0, speed * 0.08, CORE, (1 - t / 0.12) * k))
    return out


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
        out['upper_arm_' + side] = (ab @ trans(0, -0.52, 0), (1.0, 1.04, 1.0))
        out['fore_arm_' + side] = (ab @ trans(0, -1.39, 0), (1.0, 0.7, 1.0))
        out['hand_' + side] = (ab @ trans(0, -1.87, 0), (1.0, 0.26, 1.0))
        out['thigh_' + side] = (lm @ trans(0, -0.55, 0), (1.0, 1.1, 1.0))
        out['shin_' + side] = (lm @ trans(0, -1.3, 0), (1.0, 0.6, 1.0))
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
    ax = 2 if kind == 'foot' else 1          # limbs/hands: local Y (toward the parent joint); feet: Z (toes)
    L = size[ax]
    th = max(0.07, min(0.32, 0.48 * min(s for i, s in enumerate(size) if i != ax)))
    Mb = M @ rot_x(90) if ax == 2 else M      # local Y = the long axis
    if kind == 'hand':
        L = max(L, th * 1.8)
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
    s = max(0.72, min(1.0, (ts[0] / 2.0 + ts[2]) / 2.0))
    # ---- shell
    for name in PART_KEYS:
        if name not in pp or name == 'head':
            continue
        M, sz = pp[name]
        out.append(_shell(_sm(M), tuple(v * 1.06 + 0.04 for v in sz), sa * (0.85 if name in ('neck', 'pelvis') else 1.0)))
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
    out.append(_sprite(_pt(hm, 0, 0.0, 0.0), hs[1] * 2.6, CYAN, 0.35 * k))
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
        if isinstance(h, (tuple, list)) and len(h) == 2 and isinstance(h[1], (tuple, list)):
            return tuple(h[1])          # toon: (kind, colour)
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
    out = [{'kind': 'box', 'size': (hs[0] * 0.86, 0.26 * f, hs[2] * 0.86), 'color': col, 'bevel': True,
            'm': hm @ trans(0, top - 0.1 * f, -0.02 * f)}]
    for i in range(5):                      # low ring of short spikes round the back + sides (hides the scalp)
        a = math.radians(-150 + 75 * i)
        x, z = math.sin(a) * hs[0] * 0.44, math.cos(a) * hs[2] * 0.44
        H = (0.55 + 0.25 * k) * f
        M = (hm @ trans(x, top - 0.28 * f, z) @ rot_y(math.degrees(a)) @ rot_x(55) @ rot_y(45)
             @ trans(0, H / 2 - 0.05, 0))
        out.append({'kind': 'cone', 'radius': 0.26 * f, 'height': H, 'segments': 4, 'color': col if i % 2 else hi,
                    'm': M})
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
    out = [_sprite(back, (9.5 + 2.0 * pulse) * s, color, (0.65 + 0.3 * pulse) * k),
           _sprite(_pt(tm, 0, -0.2 * ts[1], -ts[2] - 0.8), (15.0 + 3.0 * pulse) * s, color, (0.18 + 0.1 * pulse) * k),
           _sprite(_pt(hm, 0, 0.15 * hs[1], -hs[2] * 0.75), hs[1] * 3.4, color, (0.45 + 0.2 * pulse) * k)]
    sheen = (0.13 + 0.1 * pulse) * k
    for name in PART_KEYS:
        if name in ('head', 'neck') or name not in pp:
            continue
        M, sz = pp[name]
        out.append(_add({'kind': 'box', 'size': tuple(v * 1.08 + 0.06 for v in sz), 'color': color, 'm': _sm(M)}, sheen * 0.6))
        out.append(_shell(_sm(M), tuple(v * 1.04 + 0.03 for v in sz), (0.2 + 0.12 * pulse) * k, col=(40, 130, 255)))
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

# ================================================================ smoke / explosions / shockwave
def _blob(pos, r, color, alpha=1.0, seg=7, squash=0.86, roll=0.0, emit=0.0, unlit=False):
    """Faceted low-poly smoke ball: a 7-sided band capped by two flat-shaded pyramids -> list of 3 items."""
    r = float(r)
    col = tuple(int(c) for c in color)
    M = mat_trs(tuple(float(x) for x in pos), (roll, (roll * 1.7) % 360.0, (roll * 2.3) % 360.0)) @ scale_m(1.0, squash, 1.0)
    hb = r * 0.72
    hc = r * 0.62
    lo = tuple(int(c * 0.84) for c in col)
    out = [{'kind': 'cyl', 'radius': r, 'height': hb, 'segments': seg, 'color': col, 'm': M},
           {'kind': 'cone', 'radius': r, 'height': hc, 'segments': seg, 'color': col, 'm': M @ trans(0, hb / 2 + hc / 2, 0)},
           {'kind': 'cone', 'radius': r, 'height': hc, 'segments': seg, 'color': lo,
            'm': M @ trans(0, -hb / 2 - hc / 2, 0) @ rot_x(180)}]
    for it in out:
        it['cast'] = False
        if alpha < 0.999:
            it['alpha'] = float(alpha)
        if emit:
            it['emit'] = emit
        if unlit:
            it['unlit'] = True
    return out


def puff(pos, t, seed=0, size=1.0, color=(240, 240, 240)):
    """Bulbous faceted cartoon smoke cloud; t since spawn: pops out, drifts up, shrinks away by ~1.2 s."""
    t = float(t)
    life = 1.2
    if t < 0 or t >= life:
        return []
    u = t / life
    grow = 1 - (1 - min(1.0, t / 0.35)) ** 3
    shrink = 1.0 if u < 0.55 else max(0.0, 1 - ((u - 0.55) / 0.45) ** 1.6)
    alpha = 1.0 if u < 0.7 else max(0.0, 1 - (u - 0.7) / 0.3)
    c0 = _v(pos) + np.array([0.0, 0.55 * size * u, 0.0])
    col = tuple(int(c) for c in color)
    sh = tuple(int(c * 0.8) for c in col)
    out = []
    for i in range(7):
        r = _rng(seed, 700 + i)
        a = 2 * math.pi * i / 7 + r.uniform(-0.3, 0.3)
        el = r.uniform(-0.2, 0.7)
        d = np.array([math.cos(a) * math.cos(el), math.sin(el) * 0.8, math.sin(a) * math.cos(el)])
        rad = size * r.uniform(0.32, 0.5) * grow * shrink
        q = c0 + d * size * (0.2 + 0.45 * grow)
        if rad > 0.01:
            out += _blob(q, rad, col if el > 0.15 else sh, alpha, roll=r.uniform(0, 90), emit=0.3)
    rc = size * 0.55 * grow * shrink
    if rc > 0.01:
        out += _blob(c0 + np.array([0.0, 0.15 * size, 0.0]), rc, col, alpha, roll=_rng(seed, 1).uniform(0, 90), emit=0.3)
    return out


def shockwave(pos, t, radius=8.0):
    """Flat ring racing out along the ground from pos (y = ground), t since impact, gone by 0.7 s."""
    t = float(t)
    life = 0.7
    if t < 0 or t >= life:
        return []
    u = t / life
    e = 1 - (1 - u) ** 2.4
    Rr = max(0.05, radius * e)
    a = (1 - u) ** 1.3
    p = _v(pos)
    out = []
    for sc, al in ((1.0, 1.0), (0.72, 0.5)):
        out.append({'kind': 'quad', 'size': (2.5 * Rr * sc, 2.5 * Rr * sc), 'img': P._radial('ring', CYAN),
                    'tex_key': ('fxss_ring', CYAN), 'm': trans(p[0], p[1] + 0.06, p[2]) @ rot_x(-90),
                    'blend': 'add', 'unlit': True, 'emit': 1.0, 'cast': False, 'alpha': a * al})
    n = 28
    h = 0.6 * (1 - u) + 0.1
    for i in range(n):
        ang = 2 * math.pi * i / n
        seg = 2 * math.pi * Rr / n * 1.05
        M = trans(p[0] + math.cos(ang) * Rr, p[1] + h / 2, p[2] + math.sin(ang) * Rr) @ rot_y(-math.degrees(ang))
        out.append(_add({'kind': 'box', 'size': (0.12, h, seg), 'color': CYAN, 'm': M}, 0.55 * a))
    if t < 0.15:
        out.append(_sprite(p + np.array([0.0, 0.4, 0.0]), radius * 0.5, CORE, 1 - t / 0.15))
    return out


def explode(pos, t, seed=0, size=1.0):
    """Small cartoon explosion (phones): white flash, spiky orange/yellow burst, debris, grey puff."""
    t = float(t)
    if t < 0 or t > 1.6:
        return []
    p0 = _v(pos)
    out = []
    if t < 0.12:
        out.append(_sprite(p0, 3.2 * size, (255, 250, 220), 1 - t / 0.12))
    if t < 0.42:
        u = t / 0.42
        sc = size * (0.35 + 0.9 * (1 - (1 - min(1, u * 2.2)) ** 2)) * (1 - max(0.0, u - 0.6) / 0.4 * 0.9)
        for i in range(10):
            r = _rng(seed, 800 + i)
            d = _unit((r.gauss(0, 1), abs(r.gauss(0, 1)) * 0.8 + 0.1, r.gauss(0, 1)))
            ln = sc * r.uniform(0.9, 1.4)
            M, _L = _seg_m(p0, p0 + d * ln)
            col = FLAME_Y if i % 3 == 0 else (ORANGE if i % 3 == 1 else FLAME_R)
            out.append({'kind': 'cone', 'radius': ln * 0.3, 'height': ln, 'segments': 5, 'color': col,
                        'm': M, 'emit': 0.9, 'unlit': True, 'cast': False})
        if u < 0.5:
            out += _blob(p0, sc * 0.55 * (1 - u * 1.6), FLAME_Y, emit=1.0, unlit=True)
        out.append(_sprite(p0, sc * 4.0, ORANGE, 0.7 * (1 - u)))
    for i in range(8):                                                           # debris
        r = _rng(seed, 850 + i)
        d = _unit((r.gauss(0, 1), abs(r.gauss(0, 1)) + 0.3, r.gauss(0, 1)))
        sp = size * r.uniform(4, 7)
        if t > 0.9:
            continue
        q = p0 + d * sp * t + np.array([0.0, -0.5 * G * t * t, 0.0])
        bs = size * r.uniform(0.08, 0.16)
        out.append({'kind': 'box', 'size': (bs, bs * 0.4, bs * 1.3), 'color': (40, 42, 50) if i % 2 else (90, 96, 110),
                    'm': mat_trs(tuple(q), (r.uniform(0, 360) + 700 * t, 500 * t, 0)), 'cast': False})
    if t > 0.12:
        out += puff(p0 + np.array([0.0, 0.25 * size, 0.0]), t - 0.12, seed, size * 0.95, (110, 108, 114))
    return out


# ================================================================ flames
def _flames(pos, size, t, seed=0, lean=(0.0, 0.0), n=7, embers=True, glow=True):
    """lean = (dx, dz) world tilt of the tongues (e.g. out of a window)."""
    t = float(t)
    p0 = _v(pos)
    out = []
    lx, lz = lean
    for i in range(n):
        r = _rng(seed, 600 + i)
        a = r.uniform(0, 2 * math.pi)
        rad = size * (0.0 if i == 0 else r.uniform(0.18, 0.42))
        x, z = math.cos(a) * rad, math.sin(a) * rad
        core = i == 0
        base_h = size * ((1.35 if core else r.uniform(0.8, 1.2)) - rad / size * 0.6)
        f1, f2 = r.uniform(3.0, 4.6), r.uniform(6.5, 9.0)
        ph1, ph2 = r.uniform(0, 6.28), r.uniform(0, 6.28)
        fl = 1.0 + 0.16 * math.sin(t * f1 + ph1) + 0.08 * math.sin(t * f2 + ph2)
        h = base_h * fl
        rr = size * (0.27 if core else r.uniform(0.19, 0.27))
        sw = 7 * math.sin(t * f1 * 0.7 + ph2)
        col = FLAME_Y if core else (ORANGE if i % 3 else FLAME_R)
        rr *= 1.25
        B = (trans(p0[0] + x, p0[1], p0[2] + z) @ rot_z(-lx * 40 + sw + x / size * -12) @ rot_x(lz * 40 + z / size * 12)
             @ rot_y(r.uniform(0, 90) + 20 * math.sin(t * 2 + ph1)))
        hb = rr * 0.9
        out.append({'kind': 'cyl', 'radius': rr, 'height': hb, 'segments': 6, 'color': col, 'm': B @ trans(0, rr * 0.55, 0),
                    'emit': 0.85, 'cast': False})
        out.append({'kind': 'cone', 'radius': rr * 0.9, 'height': rr * 0.6, 'segments': 6, 'color': col,
                    'm': B @ trans(0, rr * 0.1 - rr * 0.3 + 0.0, 0) @ rot_x(180), 'emit': 0.85, 'cast': False})
        th = max(rr, h - rr)
        M = B @ trans(0, rr * 0.55 + hb / 2, 0) @ rot_z(sw * 0.8) @ trans(0, th / 2, 0)
        out.append({'kind': 'cone', 'radius': rr, 'height': th, 'segments': 6, 'color': col, 'm': M, 'emit': 0.85,
                    'cast': False})
        if core:   # inner white-yellow lick so the core reads hotter
            out.append({'kind': 'cone', 'radius': rr * 0.6, 'height': th * 0.75, 'segments': 6,
                        'color': (255, 248, 190), 'm': M @ trans(0, -th * 0.1, rr * 0.5), 'emit': 1.0,
                        'unlit': True, 'cast': False})
    for j in range(3):                       # detached licks rising off the tips
        r = _rng(seed, 650 + j)
        ph = (t * r.uniform(1.6, 2.2) + r.random()) % 1.0
        x = r.uniform(-0.3, 0.3) * size + lx * size * (0.8 + ph)
        z = r.uniform(-0.3, 0.3) * size + lz * size * (0.8 + ph)
        y = size * (1.0 + 0.9 * ph)
        sz = size * 0.24 * (1 - ph)
        if sz > 0.02:
            out.append({'kind': 'cone', 'radius': sz, 'height': sz * 2.4, 'segments': 4,
                        'color': ORANGE if j % 2 else FLAME_Y, 'm': trans(p0[0] + x, p0[1] + y, p0[2] + z) @ rot_y(45 + 90 * ph),
                        'emit': 0.9, 'cast': False})
    if embers:
        for j in range(3):
            r = _rng(seed, 680 + j)
            ph = (t * r.uniform(0.7, 1.0) + r.random()) % 1.0
            q = p0 + np.array([r.uniform(-0.5, 0.5) * size + lx * size * 2 * ph + 0.3 * math.sin(t * 3 + j) * size,
                               size * (0.8 + 2.4 * ph), r.uniform(-0.5, 0.5) * size + lz * size * 2 * ph])
            out.append({'kind': 'box', 'size': (0.09 * size, 0.09 * size, 0.09 * size), 'color': (255, 200, 90),
                        'm': trans(*q) @ rot_y(200 * t + j * 40) @ rot_x(45), 'unlit': True, 'emit': 1.0, 'cast': False})
    if glow:
        out.append(_sprite(p0 + np.array([lx * size * 0.5, size * 0.7, lz * size * 0.5]), size * 3.2, ORANGE, 0.42))
    return out


def flames(pos, size, t, seed=0):
    """Cluster of low-poly flame tongues standing on pos (size ~ height), flickering deterministically."""
    return _flames(pos, size, t, seed)


# ================================================================ house fire
_HOUSE0 = {'front': -12.0, 'W': 16.0, 'D': 11.0, 'wall_h': 13.6, 'k': 0.8, 'chimney': 5.0,
           'windows': [(3.6, 3.7, 3.4, 2.8), (-3.4, 9.6, 2.8, 2.6), (3.6, 9.6, 2.8, 2.6)]}


def _smoke_column(base, t, k, seed=5, n=24, height=34.0, drift=(7.0, -2.0), r0=2.3, r1=5.8):
    out = []
    b = _v(base)
    for i in range(n):
        r = _rng(seed, 1200 + i)
        ph = (t * 0.085 + i / n + r.uniform(-0.02, 0.02)) % 1.0
        y = b[1] + ph * height * (0.55 + 0.45 * k)
        x = b[0] + drift[0] * ph ** 1.4 + r.uniform(-1.0, 1.0) * (0.25 + ph) + 0.5 * math.sin(t * 0.8 + i) * ph
        z = b[2] + drift[1] * ph + r.uniform(-1.0, 1.0) * (0.25 + ph)
        rad = (r0 + (r1 - r0) * ph ** 0.8) * r.uniform(0.85, 1.15) * (0.5 + 0.5 * k)
        rad *= min(1.0, 0.35 + ph / 0.06)
        g = int(60 + 80 * ph)
        col = (g, g - 2, g + 6)
        al = 1.0 if ph < 0.72 else max(0.0, 1 - (ph - 0.72) / 0.28)
        if rad > 0.05 and al > 0.02:
            out += _blob((x, y, z), rad, col, al, squash=1.0, roll=r.uniform(0, 360) + 40 * ph)
    return out


def _lot_windows(lot_x=0.0):
    H = _HOUSE0
    return [((lot_x + x, y, H['front'] + 0.2), (w, h)) for (x, y, w, h) in H['windows']]


def _lot_roof(lot_x=0.0):
    H = _HOUSE0
    y, z = H['wall_h'] - 0.15, H['front'] + 0.75
    return ((lot_x - H['W'] / 2 + 0.8, y, z), (lot_x + H['W'] / 2 - 0.8, y, z))


def _wbasis(c, n):
    """Frame at window centre c with +Z = outward normal n (horizontal), +Y up."""
    n = _unit((n[0], 0.0, n[2]))
    x = np.cross((0.0, 1.0, 0.0), n)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, (0, 1, 0), n, _v(c)
    return M


def house_fire(t, k=1.0, windows=None, roof=None, lot_x=0.0, smoke=None):
    """A building on fire. windows = [(centre xyz, (w, h)) or (centre, (w, h), outward normal)] - centre on the
    glass surface; normal default (0,0,1). roof = (a, b) world points of the burning roof edge (or None for
    none when windows are given). smoke = xyz base of the smoke column (default: above roof / top window).
    No windows -> set_town's Milo house at lot_x (windows + front eave + roof slope + chimney).
    k 0..1 = spread: 0-0.3 windows ignite, 0.25-0.75 roof, smoke from 0.1."""
    t = float(t)
    k = _clamp(float(k))
    if k <= 0:
        return []
    town = windows is None
    if town:
        windows = _lot_windows(lot_x)
        roof = _lot_roof(lot_x)
    out = []
    kw = _clamp(k / 0.3)
    kr = _clamp((k - 0.25) / 0.5)
    tops = []
    for wi, win in enumerate(windows):
        c, (w, h) = win[0], win[1]
        n = win[2] if len(win) > 2 else (0.0, 0.0, 1.0)
        Mw = _wbasis(c, n)
        nn = Mw[:3, 2]
        fl = 0.85 + 0.15 * math.sin(t * 11 + wi * 2) * math.sin(t * 7.3 + wi)
        top = _mix((255, 120, 30), (255, 180, 60), fl - 0.7)
        out.append({'kind': 'box', 'size': (w, h * 0.55, 0.06), 'color': (255, 226, 110), 'm': Mw @ trans(0, -h * 0.22, 0.05),
                    'unlit': True, 'emit': 1.0, 'cast': False})
        out.append({'kind': 'box', 'size': (w, h * 0.47, 0.06), 'color': top, 'm': Mw @ trans(0, h * 0.26, 0.05),
                    'unlit': True, 'emit': 1.0, 'cast': False})
        out.append({'kind': 'box', 'size': (w + 0.7, 2.4, 0.05), 'color': (40, 34, 40), 'alpha': 0.55 * kw,
                    'm': Mw @ trans(0, h / 2 + 1.45, -0.16), 'decal': True, 'cast': False})
        sz = (1.5 + 0.4 * (wi == 0)) * (0.4 + 0.6 * kw) * min(1.0, w / 2.8 + 0.2)
        lean = (nn[0] * 0.55, nn[2] * 0.55)
        for j, dx in enumerate((-w * 0.3, 0.0, w * 0.3)):
            out += _flames(_pt(Mw, dx, h * 0.18, 0.55), sz * (1.15 if j == 1 else 0.9), t, seed=40 + wi * 3 + j,
                           lean=lean, n=5 if j != 1 else 7, embers=(j == 1), glow=(j == 1))
        out.append(_sprite(_pt(Mw, 0, 1.0, 1.4), 7.5, ORANGE, 0.45 * kw))
        tops.append(_pt(Mw, 0, h / 2, 0.5))
    if roof is not None and kr > 0:
        a, b = _v(roof[0]), _v(roof[1])
        L = float(np.linalg.norm(b - a))
        nx = max(2, int(round(L / 2.3)) + 1)
        for i in range(nx):
            q = a + (b - a) * (i / (nx - 1))
            out += _flames(q, (1.6 + 0.5 * (i % 2)) * (0.4 + 0.6 * kr), t + i * 0.37,
                           seed=90 + i, lean=(0.0, 0.25 if town else 0.0), n=5, embers=(i % 3 == 0), glow=(i % 2 == 0))
        out.append(_sprite((a + b) / 2 + np.array([0.0, 1.5, 2.5]), max(14.0, L * 1.3), ORANGE, 0.3 * kr))
    if town and kr > 0:
        H = _HOUSE0
        fz = H['front']
        rise = H['D'] / 2 * H['k']
        for i in range(4):     # flames on the slope
            x = lot_x - 5.5 + 3.7 * i
            out += _flames((x, H['wall_h'] + rise * 0.55, fz - H['D'] * 0.25), 2.0 * kr, t + i * 0.23,
                           seed=120 + i, n=5, embers=False, glow=(i % 2 == 0))
        out += _flames((lot_x + H['chimney'], H['wall_h'] + rise + 1.4, fz - H['D'] * 0.62), 1.6 * kr, t, seed=140, n=5)
    ks = _clamp((k - 0.1) / 0.6)
    if ks > 0:
        if smoke is not None:
            base = _v(smoke)
        elif town:
            H = _HOUSE0
            base = _v((lot_x + 0.5, H['wall_h'] + 4.0, H['front'] - 4.0))
        elif roof is not None:
            base = (_v(roof[0]) + _v(roof[1])) / 2 + np.array([0.0, 2.5, -2.0])
        else:
            base = max(tops, key=lambda p: p[1]) + np.array([0.0, 2.0, 0.0])
        out += _smoke_column(base, t, ks)
    cen = np.mean([_v(w[0]) for w in windows], axis=0)
    out.append(_sprite(cen + np.array([0.0, 0.0, 6.0]), 26.0, (255, 140, 50), 0.22 * k))
    return out

# ================================================================ space
SPACE_C = (0.0, 1000.0, 0.0)
EARTH_R = 30.0
MOON_R = 12.5
_E = _v(SPACE_C)
_M = _E + _v((20.0, 90.0, -22.0))
SUN_DIR = _unit((-0.85, 0.3, 0.42))     # toward the sun (Earth: day on the left, night on the right)
_SRC_N = _unit((0.45, 0.88, 0.05))      # beam leaves Earth here (dusk side, top right)
_SRC = _E + _SRC_N * EARTH_R
_toM = _unit(_M - _SRC)
_HIT_N = _unit(-_toM + _unit(np.cross(_toM, (0, 0, 1))) * 0.5)    # struck off-centre -> ricochet
_HIT = _M + _HIT_N * MOON_R
_IN = _unit(_HIT - _SRC)
_OUT = _unit(_IN - 2 * np.dot(_IN, _HIT_N) * _HIT_N)

SPACE = {'earth': tuple(_E), 'earth_r': EARTH_R, 'moon': tuple(_M), 'moon_r': MOON_R,
         'src': tuple(_SRC), 'hit': tuple(_HIT), 'out': tuple(_OUT)}
CAMS = {
    'space_wide': {'pos': tuple(_E + _v((6.0, 42.0, 178.0))), 'target': tuple(_E + _v((6.0, 42.0, -10.0))), 'fov': 50},
    'space_close': {'pos': tuple(_HIT + _v((16.0, -30.0, 40.0))), 'target': tuple(_HIT + _v((-2.0, 3.0, 0.0))), 'fov': 50},
    'space_earth': {'pos': tuple(_SRC + _v((12.0, 4.0, 46.0))), 'target': tuple(_SRC + _v((-3.0, 16.0, 0.0))), 'fov': 52},
}
SPACE_LOOK = {
    'sky': {'top': (6, 6, 26), 'horizon': (18, 14, 52), 'bottom': (10, 8, 34), 'stars': 1.0},
    'light': {'dir': tuple(float(x) for x in -SUN_DIR), 'ambient': 0.5, 'key': 0.6, 'color': (255, 246, 230),
              'ambient_color': (190, 200, 255)},
    'post': {'bloom': 0.55, 'vignette': 0.22, 'grade': (250, 250, 255), 'saturation': 1.12},
}

_SPACE_CACHE = {}


def _icosphere(n_sub):
    t_ = (1 + math.sqrt(5)) / 2
    V = [(-1, t_, 0), (1, t_, 0), (-1, -t_, 0), (1, -t_, 0), (0, -1, t_), (0, 1, t_), (0, -1, -t_), (0, 1, -t_),
         (t_, 0, -1), (t_, 0, 1), (-t_, 0, -1), (-t_, 0, 1)]
    V = [_unit(v) for v in V]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
         (8, 6, 7), (9, 8, 1)]
    for _ in range(n_sub):
        cache = {}
        NF = []

        def mid(i, j):
            key = (min(i, j), max(i, j))
            if key not in cache:
                V.append(_unit(V[i] + V[j]))
                cache[key] = len(V) - 1
            return cache[key]
        for (a, b, c) in F:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            NF += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        F = NF
    return V, F


_CONTINENTS = [  # (direction, angular radius deg, kind)
    ((-0.75, 0.35, 0.55), 30, 'g'), ((-0.35, -0.2, 0.9), 22, 'g'), ((-0.95, -0.25, 0.1), 18, 'd'),
    ((0.25, 0.45, 0.85), 24, 'g'), ((0.6, -0.35, 0.7), 20, 'g'), ((0.85, 0.3, 0.3), 24, 'g'),
    ((0.05, 0.75, 0.6), 13, 'd'), ((-0.4, 0.85, -0.2), 18, 'g'), ((0.5, 0.1, -0.85), 25, 'g'),
    ((-0.6, -0.6, -0.5), 20, 'g'), ((0.75, 0.62, 0.15), 16, 'g'),
]


def _land(n):
    best, kind = -1.0, None
    for d, deg, kd in _CONTINENTS:
        dd = float(np.dot(n, _unit(d)))
        wob = 0.045 * math.sin(n[0] * 9.1 + n[1] * 4.3) + 0.035 * math.sin(n[2] * 11.7 - n[0] * 6.1)
        m = dd - math.cos(math.radians(deg)) + wob
        if m > best:
            best, kind = m, kd
    return best > 0, kind


def _q(c, step=12):
    return tuple(int(min(255, max(0, round(v / step) * step))) for v in c)


def _tri_item(A_, B_, C_, col, c0, grow=1.12):
    """One flat facet: a 3-sided cone whose triangular base faces outward (apex sinks into the sphere).
    Untextured + opaque -> instanced and seam-free (neighbours overlap a little)."""
    cen = (A_ + B_ + C_) / 3.0
    n = _unit(np.cross(B_ - A_, C_ - A_))
    if np.dot(n, cen - _v(c0)) < 0:
        n = -n
    R = float(np.mean([np.linalg.norm(q - cen) for q in (A_, B_, C_)])) * grow
    H = R * 0.5
    y = -n
    x = _unit(A_ - cen)
    z = np.cross(x, y)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x * R, y * H, z * R, cen + y * (H / 2)
    return {'kind': 'cone', 'radius': 1.0, 'height': 1.0, 'segments': 3,
            'color': tuple(int(c) for c in col), 'unlit': True, 'cast': False, 'm': M}


def _bake(day, night, n, amb=0.5, term=0.14):
    l = float(np.dot(n, SUN_DIR))
    lit = amb + 0.6 * max(0.0, l)
    dcol = tuple(min(255, v * lit) for v in day)
    kmix = _clamp((l + term) / (2 * term))
    return _q(tuple(night[i] + (dcol[i] - night[i]) * kmix for i in range(3))), l


def _earth_static():
    if 'earth' in _SPACE_CACHE:
        return _SPACE_CACHE['earth']
    V, F = _icosphere(3)
    out = [{'kind': 'sphere', 'radius': EARTH_R * 0.99, 'color': (30, 90, 170), 'm': trans(*_E), 'unlit': True,
            'cast': False}]
    lights = []
    for fi, (a, b, c) in enumerate(F):
        n = _unit(V[a] + V[b] + V[c])
        land, kind = _land(n)
        r = _rng(17, fi)
        ice = abs(n[1]) > 0.93 + 0.03 * math.sin(n[0] * 7)
        if ice:
            day = (240, 248, 255)
        elif land:
            day = (230, 198, 116) if kind == 'd' else ((100, 204, 84) if r.random() < 0.6 else (70, 176, 76))
        else:
            day = (36, 128, 236) if r.random() < 0.7 else (50, 146, 246)
        night = (22, 34, 40) if (land and not ice) else ((60, 66, 96) if ice else (12, 24, 70))
        col, l = _bake(day, night, n)
        P0, P1, P2 = (_E + _v(V[i]) * EARTH_R for i in (a, b, c))
        it = _tri_item(P0, P1, P2, col, _E)
        if it:
            out.append(it)
        if land and not ice and l < -0.12 and r.random() < 0.35:
            lights.append(n)
    for i, n in enumerate(lights):
        r = _rng(23, i)
        e1, e2 = _perp(n)
        for j in range(2):
            q = _E + n * EARTH_R * 1.005 + (e1 * r.uniform(-1, 1) + e2 * r.uniform(-1, 1)) * 0.9
            M, _L = _seg_m(q - n * 0.15, q + n * 0.15)
            out.append({'kind': 'box', 'size': (0.5, 0.3, 0.5), 'color': (255, 214, 120), 'm': M, 'unlit': True,
                        'emit': 1.0, 'cast': False})
    for i in range(12):                     # chunky faceted cloud puffs over the day side
        r = _rng(31, i)
        n = _unit((r.uniform(-1, 0.4), r.uniform(-0.8, 0.8), r.uniform(0.0, 1)))
        col, l = _bake((250, 252, 255), (60, 66, 96), n, amb=0.62)
        e1, e2 = _perp(n)
        for j in range(3):
            q = _E + n * EARTH_R * 1.025 + (e1 * (j - 1) * 1.6 + e2 * r.uniform(-0.6, 0.6))
            M = _seg_m(q - n, q + n)[0]
            for it in _blob((0, 0, 0), r.uniform(1.0, 1.6) * (1.2 if j == 1 else 0.9), col, squash=0.4, unlit=True):
                it['m'] = M @ it['m']
                out.append(it)
    out.append(_sprite(_E, EARTH_R * 2.7, (80, 160, 255), 0.6))           # atmosphere rim
    out.append(_sprite(_E + SUN_DIR * EARTH_R * 0.5, EARTH_R * 2.3, (150, 210, 255), 0.22))
    _SPACE_CACHE['earth'] = out
    return out


_CRATERS = [((-0.3, 0.4, 0.86), 16), ((0.45, -0.2, 0.87), 12), ((-0.1, -0.55, 0.83), 14), ((0.55, 0.5, 0.67), 9),
            ((-0.7, -0.1, 0.7), 11), ((0.1, 0.1, 1.0), 7), ((-0.4, 0.8, -0.4), 15), ((0.8, -0.5, -0.3), 14),
            ((0.0, -0.9, 0.3), 10), ((0.2, 0.6, -0.8), 12)]


def _moon_static():
    if 'moon' in _SPACE_CACHE:
        return _SPACE_CACHE['moon']
    V, F = _icosphere(3)
    cam = _unit(_v(CAMS['space_wide']['pos']) - _M)
    ref = np.array([0, 1.0, 0])
    e1 = _unit(np.cross(ref, cam))
    e2 = np.cross(cam, e1)
    out = [{'kind': 'sphere', 'radius': MOON_R * 0.985, 'color': (150, 154, 176), 'm': trans(*_M), 'unlit': True,
            'cast': False}]
    for fi, (a, b, c) in enumerate(F):
        n = _unit(V[a] + V[b] + V[c])
        nl = (float(np.dot(n, e1)), float(np.dot(n, e2)), float(np.dot(n, cam)))   # camera-facing frame
        cr = 0.0
        for d, deg in _CRATERS:
            dd = float(np.dot(nl, _unit(d)))
            cr = max(cr, _clamp((dd - math.cos(math.radians(deg * 1.1))) / 0.015))
        r = _rng(19, fi)
        base = (214, 216, 228) if r.random() < 0.6 else (200, 204, 218)
        day = _mix(base, (120, 124, 156), cr)
        col, _l = _bake(day, _mix(day, (90, 98, 140), 0.55), n, amb=0.7, term=0.35)
        P0, P1, P2 = (_M + _v(V[i]) * MOON_R for i in (a, b, c))
        it = _tri_item(P0, P1, P2, col, _M, grow=1.1)
        if it:
            out.append(it)
    out.append(_sprite(_M, MOON_R * 2.8, (190, 210, 255), 0.35))
    _SPACE_CACHE['moon'] = out
    return out


def _beam(a, b, t, seed, w, k=1.0):
    a, b = _v(a), _v(b)
    out = bolt(a, b, t, seed=seed, width=w, jag=0.5, branches=3, k=k)
    L = float(np.linalg.norm(b - a))
    n = max(2, int(L / (w * 4.0)))
    for i in range(n + 1):
        q = a + (b - a) * (i / n)
        out.append(_sprite(q, w * 11.0, (60, 170, 255), 0.22 * k))
    return out


def space_items(t, beam=0.0, bounce=0.0):
    """Earth + moon + the lightning beam (beam 0..1 travelling, bounce 0..1 ricochet off the moon)."""
    t = float(t)
    beam = _clamp(float(beam))
    bounce = _clamp(float(bounce))
    out = list(_earth_static()) + list(_moon_static())
    w = 1.1
    if beam > 0:
        head = _SRC + (_HIT - _SRC) * beam
        out += _beam(_SRC, head, t, 61, w)
        out.append(_sprite(_SRC, 18.0, CYAN, 0.9))
        out.append(_sprite(_SRC, 6.0, CORE, 1.0))
        out += shockwave_space(_SRC, _SRC_N, t, 1.0)
        if beam < 1.0:
            out.append(_sprite(head, 14.0, CYAN, 0.9))
            out.append(_sprite(head, 5.0, CORE, 1.0))
    if beam >= 1.0 and bounce > 0:
        far = 150.0
        tip = _HIT + _OUT * far * bounce
        out += _beam(_HIT, tip, t, 62, w * 0.9)
        fl = _clamp(1 - bounce * 1.4)
        out.append(_sprite(_HIT, 24.0 + 14 * fl, CYAN, 0.6 + 0.4 * fl))
        out.append(_sprite(_HIT, 8.0 + 6 * fl, CORE, 1.0))
        rr = MOON_R * (0.3 + 1.2 * bounce)
        out.append({'kind': 'quad', 'size': (2.5 * rr, 2.5 * rr), 'img': P._radial('ring', CYAN),
                    'tex_key': ('fxss_ring', CYAN), 'm': _seg_m(_HIT, _HIT + _HIT_N)[0] @ rot_x(-90),
                    'blend': 'add', 'unlit': True, 'emit': 1.0, 'cast': False, 'alpha': _clamp(1.0 - bounce)})
        out += sparks(_HIT, (bounce * 0.9) % 0.6, seed=63, n=22, speed=26.0, dir=tuple(_HIT_N))
        if bounce < 1.0:
            out.append(_sprite(tip, 14.0, CYAN, 0.9))
            out.append(_sprite(tip, 5.0, CORE, 1.0))
    return out


def shockwave_space(pos, normal, t, k=1.0):
    """Looping energy rings hugging a surface at pos (used at the beam origin)."""
    out = []
    for j in range(2):
        u = (t * 1.6 + j * 0.5) % 1.0
        rr = 2.0 + 9.0 * u
        out.append({'kind': 'quad', 'size': (2.5 * rr, 2.5 * rr), 'img': P._radial('ring', CYAN),
                    'tex_key': ('fxss_ring', CYAN), 'm': _seg_m(_v(pos), _v(pos) + _v(normal))[0] @ rot_x(-90),
                    'blend': 'add', 'unlit': True, 'emit': 1.0, 'cast': False, 'alpha': (1 - u) * 0.8 * k})
    return out
