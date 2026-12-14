"""props_sn.py - faceted props + FX for the sneeze film (low-poly, flat-shaded; built on toon's mesh helpers).

Every function returns a list of engine items and is deterministic in its arguments (t in seconds).
World units: a toon person is ~5.3 tall, head ~0.95 tall at head_scale 1.

PROPS
    duct_tape(pos, rot=(0,0,0), k=0.0, scale=1.0)
        k=0: grey tape roll (axis = local X) with a short tail; 0<k<0.5: tail pulled out to ~0.9 long;
        k>=0.5: a loose flat torn strip (0.62 x 0.17, jagged ends), facing +Z. origin = roll/strip centre.
    tape_on_mouth(style, pose, k=1.0)
        strip wrapped over the mouth on the head (follows head_scale/yaw/pitch). k 0..1 = slap in: starts
        flat ~0.45 head-units in front of the mouth, lands wrapped round the face at k=1.
    vise_clamp(pos=None, rot=(0,0,0), open=0.0, valve_angle=0.0, scale=1.0, m=None)
        giant RED C-clamp with a steel screw and a valve hand-wheel. origin = centre between the jaws,
        jaws squeeze along X, frame + wheel stick out along +Z (toward camera when on a face). Footprint
        ~0.75 (X) x 0.5 (Y) x 0.55 (Z) at scale 1. open 0..1 opens the jaw gap; valve_angle deg spins the wheel.
    clamp_on_nose(style, pose, open=0.0, valve_angle=0.0, size=1.0)
        the clamp sized to the head, gripping a squashed skin-coloured nose (tinted with head_tint).
    pepper_pile(pos, k=0.0, target=None, seed=3, n=70, plate=True, scale=1.0)
        heap of small black faceted cubes on a white plate (heap ~1.1 wide, 0.4 tall). k 0..1: cubes stream
        (top first, swirling, shrinking) into target (use toon.nose_point); gone by k=1. pos = plate centre.
    pollen_clouds(t, region=((-6, 6), (1, 7), (-1, 1)), n=24, seed=11, scale=1.0)
        thick swirling yellow faceted puffs drifting +X (wrapping inside region) + small specks.
    ice_cube(pos, size=(2.7, 6.3, 2.3), crack=0.0, seed=0, yaw=0.0)
        translucent pale-cyan block (alpha slabs) with opaque bright faceted edge bars, frost lumps at the base,
        highlight streaks and an optional jagged crack (crack 0..1 grows it). pos = bottom centre.
        Put the character inside with pose 'frost': 1 (toon tints it icy). Face reads through the front.
    ice_cube_for(style, pose, pad=0.35) -> (pos, size)   a cube that fits a standing character
    ice_sheet(center, size=(40, 40), seed=0, n=14)        faceted icy ground plane (top at center y)
FX
    ear_jets(style, pose, t, power=1.0, length=None, seed=0)
        twin cones of bulbous white faceted smoke puffs blasting sideways out of both ears (streaming outward,
        growing, fading). length default 3.4 * head size * power.
    jet(origin, direction, t, power=1.0, length=4.0, size=0.5, seed=0, n=14)   generic puff stream
    nostril_blast(style, pose, t, power=1.0, length=8.0, seed=0)   forward jet from the nose + rings
    shockwave_ring(center, normal, t, radius_max=12.0, life=0.8, seed=0)
        massive flat white faceted ring expanding in the plane normal to `normal` (t since release).

SHEET: python3 tests/props/sneeze_props_sheet.py -> tests/props/sneeze_props.png
"""
import math
import random

import numpy as np

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m
import toon as T
import fx_ss as FX

TAPE = (150, 152, 158)
TAPE_HI = (176, 178, 184)
TAPE_CORE = (196, 170, 120)
RED = (214, 34, 30)
RED_D = (150, 22, 22)
STEEL = (170, 176, 186)
STEEL_D = (96, 100, 110)
SMOKE = (250, 250, 252)
SMOKE_SH = (214, 220, 228)
PEPPER = [(22, 22, 24), (40, 38, 36), (58, 54, 50), (30, 28, 30)]
POLLEN = [(252, 214, 56), (240, 190, 36), (255, 232, 120), (246, 204, 70)]
ICE = (182, 228, 250)
ICE_EDGE = (226, 246, 255)
ICE_DEEP = (130, 196, 232)


# ----------------------------------------------------------------- helpers
def _rng(*k):
    return random.Random(hash(('sn',) + tuple(int(v) for v in k)) & 0xFFFFFFFF)


def _v(x):
    return np.asarray(x, float)


def _unit(x):
    x = _v(x)
    n = np.linalg.norm(x)
    return x / n if n > 1e-12 else np.array([0.0, 1.0, 0.0])


def _clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def _ease(x):
    x = _clamp(x)
    return x * x * (3 - 2 * x)


def _basis(y, ref=None):
    """3x3 with column Y = y (unit), X/Z perpendicular."""
    y = _unit(y)
    r = _v(ref) if ref is not None else (np.array([0.0, 0.0, 1.0]) if abs(y[2]) < 0.9 else np.array([1.0, 0.0, 0.0]))
    x = _unit(np.cross(y, r))
    z = np.cross(x, y)
    return np.stack([x, y, z], axis=1)


def _seg(a, b, ref=None):
    """4x4 at the midpoint of a->b with +Y along it; returns (M, length)."""
    a, b = _v(a), _v(b)
    M = np.eye(4)
    M[:3, :3] = _basis(b - a, ref)
    M[:3, 3] = (a + b) / 2
    return M, float(np.linalg.norm(b - a))


def _prism(key, n=8):
    """Unit faceted prism: radius 1, y -0.5..0.5."""
    return T._loft(('sn_prism', key, n), [(-0.5, 1.0, 1.0), (0.5, 1.0, 1.0)], shape=('ngon', n))


def _bar(M, a, b, r, color, n=8, **kw):
    """Faceted n-gon bar from local a to local b (in frame M)."""
    S, L = _seg(a, b)
    return T._mesh(_prism('bar', n), M @ S @ scale_m(r, L, r), color, **kw)


def _box(M, size, color, **kw):
    it = {'kind': 'box', 'size': tuple(float(s) for s in size), 'color': tuple(int(c) for c in color),
          'bevel': True, 'm': M}
    it.update(kw)
    return it


def _gem(M, r, color, key='ico', **kw):
    return T._mesh(T._ico(), M @ scale_m(*(r if isinstance(r, (tuple, list)) else (r, r, r))), color, **kw)


# ----------------------------------------------------------------- duct tape
def _annulus_geo(n=12, ri=0.62):
    """Faceted tube ring around the local X axis, outer radius 1, inner ri, width 1 (x -0.5..0.5)."""
    key = ('sn_annulus', n, ri)
    g = T._GEO.get(key)
    if g is not None:
        return g
    V, F = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        for x in (-0.5, 0.5):
            V.append((x, c, s))
            V.append((x, c * ri, s * ri))
    # vertex index: i*4 + (x0 outer, x0 inner, x1 outer, x1 inner)
    for i in range(n):
        j = (i + 1) % n
        o0, i0, o1, i1 = i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 3
        p0, q0, p1, q1 = j * 4, j * 4 + 1, j * 4 + 2, j * 4 + 3
        F += [[o0, p0, p1, o1], [i0, i1, q1, q0], [o0, i0, q0, p0], [o1, p1, q1, i1]]
    V = np.asarray(V, float)
    # orient: outer faces away from axis, inner toward axis, side faces along +-X
    out = []
    for f in F:
        P = V[f]
        nrm = np.cross(P[1] - P[0], P[2] - P[0])
        c = P.mean(axis=0)
        radial = np.array([0.0, c[1], c[2]])
        rr = np.linalg.norm(radial)
        if np.ptp(P[:, 0]) < 1e-6:                    # side face (constant x)
            want = np.array([np.sign(c[0]), 0.0, 0.0])
        elif np.allclose(np.linalg.norm(P[:, 1:], axis=1), 1.0):
            want = radial / rr
        else:
            want = -radial / rr
        out.append(list(f) if np.dot(nrm, want) > 0 else list(f[::-1]))
    g = (key, V, out)
    T._GEO[key] = g
    return g


def _strip(M, pts, h, color, th=0.012, jag=True, seed=0, hi=None):
    """Tape strip through local polyline pts [(x, z)] (in frame M, plane y=0), height h. Each segment is a thin
    slab (so curves facet); jagged torn teeth on both ends."""
    out = []
    pts = [_v((p[0], 0.0, p[1])) for p in pts]
    r = _rng(seed, 5)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        d = b - a
        L = float(np.linalg.norm(d))
        ang = math.degrees(math.atan2(-d[2], d[0]))
        S = M @ trans(*((a + b) / 2)) @ rot_y(ang) @ rot_z(r.uniform(-1.5, 1.5))
        out.append(T._flat(S, (L + 0.01, h, th), color if i % 2 == 0 else _mix(color, hi or color, 0.35)))
    if jag:
        for end, nb in ((pts[0], pts[1]), (pts[-1], pts[-2])):
            d = _unit(end - nb)
            ang = math.degrees(math.atan2(-d[2], d[0]))
            for k in range(4):
                y = -h / 2 + h * (k + 0.5) / 4
                tooth = h / 4 * 0.72
                out.append(T._flat(M @ trans(*end) @ rot_y(ang) @ trans(0.0, y, 0.0) @ rot_z(45 + r.uniform(-8, 8)),
                                   (tooth, tooth, th), color))
    return out


def _mix(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def duct_tape(pos=(0, 0, 0), rot=(0, 0, 0), k=0.0, scale=1.0, m=None):
    M = (np.asarray(m, float) if m is not None else mat_trs(pos, rot)) @ scale_m(scale)
    k = float(k)
    out = []
    if k < 0.5:
        R = 0.24
        out.append(T._mesh(_annulus_geo(12, 0.64), M @ scale_m(0.17, R, R), TAPE))
        out.append(T._mesh(_annulus_geo(12, 0.8), M @ scale_m(0.172, R * 0.64, R * 0.64), TAPE_CORE))
        # tail peeling off the bottom of the roll toward +Z then hanging/pulled
        L = 0.12 + 1.6 * k
        pts = [(0.0, 0.0)]
        segs = 4
        for i in range(1, segs + 1):
            u = i / segs
            pts.append((0.0, u * L))
        Mt = M @ trans(0, -R + 0.01, 0) @ rot_x(-15 - 75 * (2 * k)) @ rot_z(90)
        out += _strip(Mt, [(-p[1], 0.0) for p in pts], 0.17, TAPE, jag=True, hi=TAPE_HI)
    else:
        pts = [(-0.31, 0.0), (-0.1, 0.012), (0.1, 0.012), (0.31, 0.0)]
        out += _strip(M, pts, 0.17, TAPE, hi=TAPE_HI)
    return out


def tape_on_mouth(style, pose, k=1.0, seed=0):
    """Tape strip slapped across the mouth (in the head frame: follows head_scale / tint-free)."""
    hm = T.head_matrix(style, pose)
    y = T.MOUTH_Y + 0.005
    rz = T._front_z(y)
    rx = float(np.interp(y, [r[0] for r in T.HEAD_RINGS], [r[1] for r in T.HEAD_RINGS]))
    o = 0.018
    wrap = [(-rx - o * 0.6, 0.55 * rz - 0.01), (-0.5 * rx - o * 0.5, rz + o * 0.7), (0.0, rz + o + 0.004),
            (0.5 * rx + o * 0.5, rz + o * 0.7), (rx + o * 0.6, 0.55 * rz - 0.01)]
    k = _ease(k)
    flat = [(x * 1.05, rz + 0.45) for x, _ in wrap]
    pts = [(fx + (wx - fx) * k, fz + (wz - fz) * k) for (fx, fz), (wx, wz) in zip(flat, wrap)]
    # _strip polyline lives in the local XZ plane at y=0; tape height runs along Y (vertical on the face)
    return _strip(hm @ trans(0, y, 0), pts, 0.15, TAPE, th=0.014, seed=seed, hi=TAPE_HI)


# ----------------------------------------------------------------- vise clamp
def vise_clamp(pos=None, rot=(0, 0, 0), open=0.0, valve_angle=0.0, scale=1.0, m=None):
    M = (np.asarray(m, float) if m is not None else mat_trs(pos or (0, 0, 0), rot)) @ scale_m(scale)
    g = 0.1 + 0.3 * _clamp(open)               # jaw gap
    xl, xr = -g / 2 - 0.05, g / 2 + 0.05       # pad centres
    out = []
    # fixed jaw pad (left) + moving swivel pad (right)
    out.append(_box(M @ trans(xl, 0, 0.02), (0.1, 0.24, 0.2), RED_D))
    out.append(_box(M @ trans(xr, 0, 0.02), (0.1, 0.24, 0.2), STEEL))
    # C frame: arms run forward + down from the pads to a beam across at mouth level, screw on the right
    zf, yb = 0.36, -0.24
    xL, xR = xl - 0.08, xr + 0.2
    out.append(_bar(M, (xL, 0.04, -0.02), (xL, yb, zf), 0.07, RED, n=6))
    out.append(_bar(M, (xL - 0.06, yb, zf), (xR + 0.08, yb, zf), 0.08, RED, n=6))
    out.append(_bar(M, (xR, yb, zf), (xR, 0.0, 0.08), 0.07, RED, n=6))
    for x in (xL, xR):
        out.append(_box(M @ trans(x, yb, zf) @ rot_y(45), (0.15, 0.17, 0.15), RED_D))
    # screw boss + threaded screw to the moving pad, T-handle outside
    out.append(_bar(M, (xR - 0.04, 0.0, 0.04), (xR + 0.08, 0.0, 0.04), 0.09, RED_D, n=8))
    out.append(_bar(M, (xr + 0.05, 0, 0.04), (xR + 0.2, 0, 0.04), 0.03, STEEL, n=6))
    for i in range(4):
        x = xr + 0.08 + i * (xR - xr - 0.12) / 4
        out.append(_bar(M, (x - 0.012, 0, 0.04), (x + 0.012, 0, 0.04), 0.042, STEEL_D, n=6))
    a = math.radians(valve_angle * 0.5)
    out.append(_bar(M, (xR + 0.2, -0.13 * math.cos(a), 0.04 - 0.13 * math.sin(a)),
                    (xR + 0.2, 0.13 * math.cos(a), 0.04 + 0.13 * math.sin(a)), 0.025, STEEL, n=6))
    # valve hand-wheel on a stem out of the beam's centre, facing +Z, spun by valve_angle
    xc = (xL + xR) / 2
    out.append(_bar(M, (xc, yb, zf), (xc, yb, zf + 0.16), 0.035, STEEL, n=6))
    W = M @ trans(xc, yb, zf + 0.17) @ rot_z(valve_angle)
    rr, nseg = 0.17, 10
    for i in range(nseg):
        a0, a1 = 2 * math.pi * i / nseg, 2 * math.pi * (i + 1) / nseg
        out.append(_bar(W, (rr * math.cos(a0), rr * math.sin(a0), 0), (rr * math.cos(a1), rr * math.sin(a1), 0),
                        0.03, RED if i % 2 else RED_D, n=6))
    for i in range(4):
        a0 = math.pi / 2 * i + math.pi / 4
        out.append(_bar(W, (0, 0, 0), (rr * math.cos(a0), rr * math.sin(a0), 0), 0.018, STEEL, n=6))
    out.append(_gem(W, 0.045, STEEL_D))
    out.append(_gem(W @ trans(rr * math.cos(math.pi / 4), rr * math.sin(math.pi / 4), 0.035), 0.032, (250, 230, 60)))
    return out


def clamp_on_nose(style, pose, open=0.0, valve_angle=0.0, size=1.0):
    """Clamp gripping a pinched nose; frame sized in head units (follows head_scale)."""
    st, p = T._resolve(style, pose)
    hm = T.head_matrix(style, pose)
    z = T._front_z(T.NOSE_Y)
    Mn = hm @ trans(0, T.NOSE_Y, z)
    skin = st.get('skin', T.SKIN)
    ht = _clamp(float(p.get('head_tint', 0.0) or 0.0))
    skin = _mix(skin, T.HEAD_RED, ht)
    g = 0.1 + 0.3 * _clamp(open)
    out = [T._mesh(T._loft(('sn_nose',), [(0.0, 0.07, 0.06), (0.13, 0.045, 0.05)], shape=('ngon', 6)),
                   Mn @ rot_x(90) @ scale_m(g / 0.16, 1.0, 1.0), skin)]
    out += vise_clamp(m=Mn @ trans(0, 0, 0.07), open=open, valve_angle=valve_angle, scale=0.55 * size)
    return out


# ----------------------------------------------------------------- smoke jets / blasts
def jet(origin, direction, t, power=1.0, length=4.0, size=0.5, seed=0, n=14, spread=0.32, rate=1.7,
        color=SMOKE):
    """Stream of faceted white puffs leaving origin along direction: each puff travels out over its life,
    growing (size*0.25 -> size*1.0) and widening into a cone; fades in the last 20 %."""
    o, d = _v(origin), _unit(direction)
    B = _basis(d)
    e1, e2 = B[:, 0], B[:, 2]
    out = []
    for i in range(n):
        r = _rng(seed, i)
        u = (t * rate * power + i / n + r.uniform(0, 0.03)) % 1.0
        ue = 1 - (1 - u) ** 1.6
        ang = r.uniform(0, 2 * math.pi)
        rad = spread * length * ue * r.uniform(0.25, 1.0)
        q = o + d * (0.1 * size + length * ue) + (e1 * math.cos(ang) + e2 * math.sin(ang)) * rad
        q = q + np.array([0.0, 0.25 * size * ue * ue, 0.0])
        rr = size * power ** 0.5 * (0.25 + 0.75 * ue) * r.uniform(0.8, 1.15)
        a = 1.0 if u < 0.8 else max(0.0, 1 - (u - 0.8) / 0.2)
        col = color if r.random() < 0.65 else SMOKE_SH
        out += FX._blob(q, rr, col, alpha=a, roll=r.uniform(0, 90) + 40 * t, emit=0.35)
    # tight core cone at the source
    S, L = _seg(o + d * 1.5 * size, o)
    out.append({'kind': 'cone', 'radius': 0.42 * size * power ** 0.5, 'height': L, 'segments': 7,
                'color': color, 'm': S, 'emit': 0.4, 'cast': False})
    return out


def ear_jets(style, pose, t, power=1.0, length=None, seed=0, n=18):
    hsz = T.head_size(style, pose)
    L = (3.4 * hsz * power) if length is None else float(length)
    out = []
    for j, (p, d) in enumerate(T.ear_points(style, pose)):
        out += jet(p, d, t, power=power, length=L, size=0.62 * hsz, seed=seed * 7 + j, n=n, spread=0.26)
    return out


def nostril_blast(style, pose, t, power=1.0, length=8.0, seed=0):
    p = T.nose_point(style, pose, out=0.05)
    d = T.face_forward(style, pose)
    hsz = T.head_size(style, pose)
    out = jet(p, d, t, power=power, length=length, size=0.55 * hsz * power, seed=seed + 50, n=16, spread=0.22,
              rate=2.4)
    for j in range(2):
        u = (t * 2.0 + j * 0.5) % 1.0
        out += shockwave_ring(_v(p) + _v(d) * (0.4 + length * 0.5 * u), d, u * 0.6, radius_max=1.6 * hsz + length * 0.3,
                              life=0.6, seed=seed + j)
    return out


def _ring_geo(n=28, ri=0.82):
    """Flat faceted annulus in the XZ plane (normal +Y), outer radius 1, inner ri, thickness 1."""
    key = ('sn_flatring', n, ri)
    g = T._GEO.get(key)
    if g is not None:
        return g
    V, F = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        for y in (-0.5, 0.5):
            V += [(c, y, s), (c * ri, y, s * ri)]
    for i in range(n):
        j = (i + 1) % n
        a0, a1, a2, a3 = i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 3      # bottom outer, bottom inner, top outer, top inner
        b0, b1, b2, b3 = j * 4, j * 4 + 1, j * 4 + 2, j * 4 + 3
        F += [[a2, b2, b3, a3], [a0, a1, b1, b0], [a0, b0, b2, a2], [a1, a3, b3, b1]]
    V = np.asarray(V, float)
    out = []
    for f in F:
        P = V[f]
        nrm = np.cross(P[1] - P[0], P[2] - P[0])
        c = P.mean(axis=0)
        if np.ptp(P[:, 1]) < 1e-6:
            want = np.array([0.0, np.sign(c[1]), 0.0])
        else:
            rad = np.array([c[0], 0.0, c[2]])
            outer = np.linalg.norm(P[:, [0, 2]], axis=1).mean() > (1 + ri) / 2
            want = rad if outer else -rad
        out.append(list(f) if np.dot(nrm, want) > 0 else list(f[::-1]))
    g = (key, V, out)
    T._GEO[key] = g
    return g


def shockwave_ring(center, normal, t, radius_max=12.0, life=0.8, seed=0):
    t = float(t)
    if t < 0 or t >= life:
        return []
    u = t / life
    e = 1 - (1 - u) ** 2.6
    R = max(0.05, radius_max * e)
    a = (1 - u) ** 1.1
    th = max(0.04, 0.05 * radius_max * (1 - u) + 0.03)
    M = np.eye(4)
    M[:3, :3] = _basis(normal)
    M[:3, 3] = _v(center)
    M = M @ rot_y(seed * 7.0)
    out = [T._mesh(_ring_geo(28, 0.74), M @ scale_m(R, th, R), (255, 255, 255), cast=False,
                   alpha=float(_clamp(1.4 * a)), emit=0.7),
           T._mesh(_ring_geo(28, 0.86), M @ scale_m(R * 0.74, th * 0.7, R * 0.74), (200, 226, 250), cast=False,
                   alpha=float(_clamp(0.7 * a)), emit=0.5)]
    if t < 0.12:
        out.append(FX._sprite(_v(center), radius_max * 0.4, (255, 255, 255), 1 - t / 0.12))
    return out


# ----------------------------------------------------------------- pepper
def pepper_pile(pos=(0, 0, 0), k=0.0, target=None, seed=3, n=120, plate=True, scale=1.0):
    P0 = _v(pos)
    out = []
    s = float(scale)
    base_y = 0.06 * s if plate else 0.0
    if plate:
        out.append({'kind': 'cyl', 'radius': 0.72 * s, 'height': 0.05 * s, 'segments': 10, 'color': (242, 242, 238),
                    'm': trans(P0[0], P0[1] + 0.025 * s, P0[2])})
        out.append({'kind': 'cyl', 'radius': 0.82 * s, 'height': 0.03 * s, 'segments': 10, 'color': (226, 228, 224),
                    'm': trans(P0[0], P0[1] + 0.06 * s, P0[2])})
        base_y = 0.075 * s
    r = _rng(seed)
    cubes = []
    for i in range(n):
        rad = 0.5 * r.random() ** 0.8
        a = r.uniform(0, 2 * math.pi)
        h = 0.42 * (1 - rad / 0.52) * r.uniform(0.6, 1.0)
        cubes.append((rad * math.cos(a), h, rad * math.sin(a), r.uniform(0.045, 0.07), r.uniform(0, 90),
                      r.uniform(0, 90), r.choice(PEPPER)))
    order = sorted(range(n), key=lambda j: -cubes[j][1])
    rank = {j: i for i, j in enumerate(order)}
    tgt = _v(target) if target is not None else None
    for j, (x, y, z, sz, ra, rb, col) in enumerate(cubes):
        p = P0 + np.array([x * s, base_y + y * s, z * s])
        f = 0.0
        if tgt is not None and k > 0:
            d0 = 0.72 * rank[j] / n
            f = _clamp((float(k) - d0) / 0.28)
        if f >= 0.999:
            continue
        if f > 0:
            fe = f ** 1.5
            q = p + (tgt - p) * fe
            side = _unit(np.cross(tgt - p, [0.0, 1.0, 0.0]))
            q = q + side * math.sin(math.pi * f) * 0.35 * s * (1 if j % 2 else -1) \
                + np.array([0, 1, 0]) * math.sin(math.pi * f) * 0.25 * s
            sz2 = sz * (1 - 0.65 * f)
            spin = 600 * f
        else:
            q, sz2, spin = p, sz, 0.0
        out.append(_box(mat_trs(tuple(q), (ra + spin, rb, spin * 0.7)), (sz2 * s,) * 3, col, cast=f == 0))
    return out


# ----------------------------------------------------------------- pollen
def pollen_clouds(t, region=((-6.0, 6.0), (1.0, 7.0), (-1.0, 1.0)), n=24, seed=11, scale=1.0):
    (x0, x1), (y0, y1), (z0, z1) = region
    W = x1 - x0
    out = []
    for i in range(n):
        r = _rng(seed, i)
        bx, by, bz = r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(z0, z1)
        v = r.uniform(0.6, 1.4)
        w = r.uniform(0.7, 1.3) * (1 if r.random() < 0.7 else -1)
        ph = r.uniform(0, 2 * math.pi)
        x = x0 + ((bx - x0 + v * t) % W)
        c = np.array([x + 0.45 * math.cos(w * t + ph), by + 0.45 * math.sin(w * t + ph), bz])
        size = r.uniform(0.45, 0.9) * scale
        edge = min(x - x0, x1 - x) / max(0.6, 0.12 * W)
        k = _clamp(edge) * (0.9 + 0.1 * math.sin(t * 3 + ph))
        if k <= 0.02:
            continue
        for b in range(4):
            a = ph + b * 1.7 + 0.6 * t * w
            q = c + np.array([math.cos(a), 0.6 * math.sin(a * 1.3), math.sin(a)]) * size * 0.55
            out += FX._blob(q, size * r.uniform(0.45, 0.7) * k, POLLEN[(i + b) % 4], roll=r.uniform(0, 90) + 30 * t * w,
                            emit=0.25)
        for sp in range(3):
            a = ph * 3 + sp * 2.1 + 2.0 * t
            q = c + np.array([math.cos(a) * 1.1, math.sin(a * 0.7) * 0.8, math.sin(a) * 0.6]) * size * 1.4
            out.append(_gem(mat_trs(tuple(q), (40 * t + sp * 30, 20 * sp, 0)), 0.06 * scale, POLLEN[sp], emit=0.3,
                            cast=False))
    return out


# ----------------------------------------------------------------- ice
def ice_cube_for(style, pose, pad=0.35):
    """(pos, size) of an ice block that encases a standing character (feet at pose pos)."""
    st, p = T._resolve(style, pose)
    top = T.head_peak(style, pose)[1]
    px, py, pz = p['pos']
    s = p['_s']
    return (float(px), float(py), float(pz)), (2.0 * s + 2 * pad, top - py + pad + 0.3, 1.2 * s + 2 * pad)


def ice_cube(pos=(0, 0, 0), size=(2.7, 6.3, 2.3), crack=0.0, seed=0, yaw=0.0):
    w, h, d = size
    M = mat_trs(pos, (yaw, 0, 0)) @ trans(0, h / 2, 0)
    r = _rng(seed, 9)
    out = []
    th = 0.06
    slab = dict(cast=False, emit=0.18)
    # translucent faces (front kept clear so the face reads)
    out.append(_box(M @ trans(0, 0, d / 2), (w, h, th), ICE, alpha=0.26, bevel=False, **slab))
    out.append(_box(M @ trans(0, 0, -d / 2), (w, h, th), ICE_DEEP, alpha=0.5, bevel=False, **slab))
    for sx in (-1, 1):
        out.append(_box(M @ trans(sx * w / 2, 0, 0), (th, h, d), ICE_DEEP, alpha=0.42, bevel=False, **slab))
    out.append(_box(M @ trans(0, h / 2, 0), (w, th, d), ICE_EDGE, alpha=0.6, bevel=False, **slab))
    # chunky bright edge bars, slightly irregular -> faceted block silhouette
    cs = [(sx * w / 2, sy * h / 2, sz * d / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    edges = [(a, b) for a in range(8) for b in range(a + 1, 8)
             if sum(1 for i in range(3) if abs(cs[a][i] - cs[b][i]) > 1e-6) == 1]
    for a, b in edges:
        A = _v(cs[a]) + np.array([r.uniform(-0.04, 0.04) for _ in range(3)])
        B = _v(cs[b]) + np.array([r.uniform(-0.04, 0.04) for _ in range(3)])
        out.append(_bar(M, A, B, 0.09 + r.uniform(-0.015, 0.02), ICE_EDGE, n=5, alpha=0.9, emit=0.2))
    # faceted chunks on the top edge and frost lumps round the base
    for i in range(7):
        x, z = r.uniform(-w / 2, w / 2), r.choice((-1, 1)) * d / 2 * r.uniform(0.5, 1.0)
        out.append(_gem(M @ trans(x, h / 2 + 0.02, z) @ rot_y(r.uniform(0, 90)),
                        (r.uniform(0.15, 0.3), r.uniform(0.1, 0.2), r.uniform(0.15, 0.3)), ICE_EDGE, alpha=0.85))
    for i in range(12):
        a = 2 * math.pi * i / 12 + r.uniform(-0.2, 0.2)
        x, z = math.cos(a) * (w / 2 + 0.1), math.sin(a) * (d / 2 + 0.1)
        out.append(_gem(M @ trans(x, -h / 2 + 0.05, z) @ rot_y(r.uniform(0, 90)),
                        (r.uniform(0.2, 0.42), r.uniform(0.12, 0.3), r.uniform(0.2, 0.42)),
                        (236, 248, 255) if i % 2 else ICE_EDGE))
    # highlight streaks on the front pane (away from the face, which sits ~0.8 h)
    fz = d / 2 + th / 2 + 0.01
    for (x, y, L) in ((-w * 0.3, -h * 0.18, h * 0.22), (-w * 0.18, -h * 0.25, h * 0.12), (w * 0.33, h * 0.05, h * 0.16)):
        out.append(T._flat(M @ trans(x, y, fz) @ rot_z(-28), (0.07, L, 0.01), (255, 255, 255), unlit=True,
                           alpha=0.75, cast=False))
    # crack
    if crack > 0:
        rc = _rng(seed, 77)
        p = np.array([w * 0.28, -h * 0.05])
        segs = int(2 + 7 * _clamp(crack))
        for i in range(segs):
            q = p + np.array([rc.uniform(-0.55, 0.15), rc.uniform(-0.45, 0.55)]) * 0.8
            S, L = _seg((p[0], p[1], fz + 0.01), (q[0], q[1], fz + 0.01))
            out.append(T._flat(M @ S, (0.035, L + 0.02, 0.01), (255, 255, 255), unlit=True, cast=False))
            if i % 2 == 1:
                b = q + np.array([rc.uniform(0.1, 0.4), rc.uniform(-0.3, 0.3)])
                S, L = _seg((q[0], q[1], fz + 0.01), (b[0], b[1], fz + 0.01))
                out.append(T._flat(M @ S, (0.025, L, 0.01), (255, 255, 255), unlit=True, cast=False))
            p = q
    return out


def ice_sheet(center=(0, 0, 0), size=(40.0, 40.0), seed=0, n=14):
    """Faceted icy ground: a jittered triangle grid, flat-shaded (top surface at center y)."""
    key = ('sn_icesheet', seed, n)
    g = T._GEO.get(key)
    if g is None:
        r = _rng(seed, 3)
        V = []
        for j in range(n + 1):
            for i in range(n + 1):
                jit = 0.0 if i in (0, n) or j in (0, n) else 0.28
                V.append((i / n - 0.5 + r.uniform(-jit, jit) / n, r.uniform(-0.012, 0.0) if jit else 0.0,
                          j / n - 0.5 + r.uniform(-jit, jit) / n))
        F = []
        for j in range(n):
            for i in range(n):
                a, b, c, e = j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i
                F += [[a, e, c], [a, c, b]] if (i + j) % 2 else [[a, e, b], [b, e, c]]
        g = (key, np.asarray(V, float), F)
        T._GEO[key] = g
    sx, sz = size
    return [T._mesh(g, trans(*center) @ scale_m(sx, 3.0, sz), (226, 240, 250))]
