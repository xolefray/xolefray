"""props_fz.py - faceted props, FX and creatures for the brain-freeze film (low-poly, flat-shaded).

Every function returns a list of engine items and is deterministic in its arguments (t in seconds).
World units: a toon person is ~5.3 tall, head ~0.95 tall. Unless noted, `m=` (a 4x4) overrides pos/rot.

DRINKS / PROPS
    slushie_cup(pos, rot=(0,0,0), level=1, scale=1, m=None, straw_to=None)    origin = cup centre (0.7 tall,
        top r 0.23); neon-blue cup, white band + snowflake, clear dome lid with blue slush lumps, red straw.
        straw_to = world point the straw tip reaches (e.g. toon.mouth_point), else straight up.
    slushie_in_hand(style, pose, side='r', level=1, scale=1)   cup in the mitt, straw aimed at the mouth when
        the hand is near it (use with toon.drink).
    slushie_jug(pos, rot=(0,0,0), level=1, scale=1, m=None)  oversized gallon jug (body 0.86 x 1.1 x 0.62, spout
        tip at local y = toon.JUG_SPOUT): milky translucent shell, neon-blue slush core (level), handle, label.
    chug_jug(style, pose, k, t=0, level=None)   the jug in toon.chug_frame + a pouring blue stream into the maw.
    iced_latte(pos, rot=(0,0,0), scale=1, m=None, straw_to=None, level=1)   clear cup, coffee, ice, green straw.
    latte_in_hand(style, pose, side='r', scale=1)
    blender(pos, rot=(0,0,0), spin_t=0, scale=1, m=None, frost=0, level=0.65)  origin = base bottom centre;
        ~1.35 tall. spin_t animates the blades + jar vibration (pass time).
    blender_on_tongue(style, pose, spin_t=0, pull=0, frost=1)  jar frozen to the tongue tip (toon face tongue_out),
        blender hanging in front of the chest; pull 0..1 pries it forward/off.
    crowbar(pos, rot=(0,0,0), scale=1, m=None)   red crowbar, 1.7 long along local Y (hook at +Y, claw at -Y).
    flashbang(pos, rot=(0,0,0), scale=1, m=None, pin=True)   silver canister (0.46 tall), origin = centre.
    flashbang_ice(pos, rot=(0,0,0), k=1, scale=1, clink=None, seed=0)   the canister frozen inside a translucent
        blue ice cube (k 0..1 grows the cube with a pop); clink = seconds since it hit the floor (sparkle + chips).
    harness(style, pose, cable_top=None)   chest harness straps + D-ring at toon.harness_point (+ cable up).
    ice_throne(pos, rot=(0,0,0), scale=1)   glossy faceted ice throne, seat top at y 1.45 (toon.sit_throne default).
FX
    icicle(pos, dir, length, radius, color=ICE_L, seed=0)   the ONE spiky faceted cone, used everywhere.
    halo(style, pose, t, size=1, rays=True)   stiff golden ring popping above the head (overshoot pop over 0.28 s,
        t = seconds since the pop) + god-rays + sparkles.
    frost_breath(style, pose, t, power=1, spread=0.3, length=None)   spiky white/cyan crystal-shard mist cone from
        the mouth along the face direction. frost_jet(origin, dir, t, ...) = the same from any point.
CREATURES
    polar_bear(pos, yaw=0, pose=None, dance=None, face=None, scale=1, phase=0, walk=None)
        chunky faceted white bear. Standing on hind legs by default (~4.6 tall at scale 1, head top); pose
        {'stand': 0} = on all fours. dance = time -> stiff alternating arm-flail dance (phase offsets bears).
        face 'happy' (open mouth, default when dancing) | 'neutral' | 'annoyed' (half-lids, \\ / brows, frown).
        pose keys: stand, arm_l/arm_r (fwd, side), elbow_l/r, leg_l/r, knee_l/r, head_yaw/pitch/roll, roll, lift.
        walk = time -> four-legged walk (with stand 0).
    woolly_mammoth(pos, yaw=0, walk_t=None, scale=1.5, trunk=0)  shaggy faceted mammoth, ~8.5 tall at 1.5;
        walk_t = time -> walk cycle (advance pos ~2.2 * scale units per second for no foot slide).
SHEETS: python3 tests/props/freeze_props_sheet.py [props|creatures]
"""
import math
import random

import numpy as np

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m
import toon as T
import props_sn as S
import fx_ss as FX

NEON = (30, 140, 255)
NEON_HI = (90, 200, 255)
SLUSH = (60, 170, 255)
WHITE = (248, 248, 250)
STRAW = (240, 50, 70)
ICE = (150, 214, 248)
ICE_L = (214, 246, 255)
ICE_W = (245, 252, 255)
GOLD = (255, 200, 50)
STEEL = (196, 202, 210)
STEEL_D = (90, 96, 106)
BEAR = (246, 246, 240)
BEAR_SH = (226, 224, 212)
BEAR_PAD = (60, 58, 62)
MAM = (124, 74, 40)
MAM_D = (92, 52, 28)
MAM_L = (156, 98, 56)
IVORY = (242, 232, 204)
INK = (30, 26, 28)


# ----------------------------------------------------------------- helpers
def _rng(*k):
    return random.Random(hash(('fz',) + tuple(int(v) for v in k)) & 0xFFFFFFFF)


def _v(x):
    return np.asarray(x, float)


def _clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def _mix(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def _M(pos, rot, scale, m):
    return (np.asarray(m, float) if m is not None else mat_trs(pos or (0, 0, 0), rot)) @ scale_m(scale)


def _loft(key, rings, shape=('ngon', 8), caps=(True, True)):
    return T._loft(('fz',) + (key if isinstance(key, tuple) else (key,)), rings, shape=shape, caps=caps)


def _mesh(geo, M, color, **kw):
    return T._mesh(geo, M, color, **kw)


def _limb(M, length, r0, r1, color, n=7, top=0.0, **kw):
    return T._mesh(T._limb_geo('fzlimb', round(length, 3), round(r0, 3), round(r1, 3), n=n, top=top), M, color, **kw)


def _gem(M, r, color, **kw):
    return T._mesh(T._ico(), M @ scale_m(*(r if isinstance(r, (tuple, list)) else (r, r, r))), color, **kw)


def _bar(M, a, b, r, color, n=6, **kw):
    return S._bar(M, a, b, r, color, n=n, **kw)


def _box(M, size, color, **kw):
    return S._box(M, size, color, **kw)


def _disc(M, rx, ry, color, **kw):
    return T._mesh(T._disc_geo(), M @ scale_m(rx, ry, 0.01), color, **kw)


def _ease_back(k, s=2.2):
    return T._ease_back(k, s)


def _upright_at(p, fwd):
    """4x4 at p with +Y world up and +Z = horizontal part of fwd."""
    f = _v(fwd).copy()
    f[1] = 0
    if np.linalg.norm(f) < 1e-6:
        f = np.array([0, 0, 1.0])
    yaw = math.degrees(math.atan2(f[0], f[2]))
    return trans(*p) @ rot_y(yaw)


# ----------------------------------------------------------------- icicle
def icicle(pos, dir=(0, -1, 0), length=1.0, radius=0.15, color=ICE_L, seed=0, **kw):
    """The one spiky faceted icicle cone: base at pos, tip at pos + dir*length."""
    return [T._icicle_dir(np.eye(4), tuple(pos), dir, length, radius, color, seed, **kw)]


# ----------------------------------------------------------------- slushie cup
def _snowflake(M, r, color, **kw):
    out = []
    for i in range(3):
        out.append(T._flat(M @ rot_z(60 * i), (r * 2, r * 0.22, 0.01), color, **kw))
    return out


def slushie_cup(pos=None, rot=(0, 0, 0), level=1.0, scale=1.0, m=None, straw_to=None, lid=True):
    M = _M(pos, rot, scale, m)
    out = [_mesh(_loft('cup', [(-0.35, 0.17, 0.17), (0.35, 0.235, 0.235)], ('ngon', 8)), M, NEON, emit=0.25),
           _mesh(_loft('cupband', [(-0.06, 0.207, 0.207), (0.12, 0.222, 0.222)], ('ngon', 8)), M, WHITE),
           _mesh(_loft('cuprim', [(0.33, 0.243, 0.243), (0.38, 0.245, 0.245)], ('ngon', 8)), M, NEON_HI, emit=0.3)]
    out += _snowflake(M @ trans(0, 0.03, 0.222) @ rot_x(-5), 0.06, NEON, emit=0.3)
    top = 0.38
    if lid:
        out.append(_mesh(_loft('dome', [(0.0, 0.24, 0.24), (0.1, 0.225, 0.225), (0.18, 0.15, 0.15), (0.22, 0.06, 0.06)],
                               ('ngon', 8)), M @ trans(0, top, 0), (226, 242, 255), alpha=0.42, cast=False))
        if level > 0.9:
            for i, (x, z, r) in enumerate(((-0.08, 0.02, 0.12), (0.08, -0.04, 0.11), (0.0, 0.09, 0.1), (0.02, -0.02, 0.13))):
                out.append(_gem(M @ trans(x, top + 0.05, z) @ rot_y(40 * i), (r, r * 0.7, r), SLUSH if i % 2 else NEON_HI,
                                emit=0.35))
    # straw
    a = _v((M @ np.array([0.04, top + 0.12, 0.0, 1]))[:3])
    if straw_to is not None:
        b = _v(straw_to)
        d = b - a
        if np.linalg.norm(d) > 1.6 * scale:
            b = a + d / np.linalg.norm(d) * 1.6 * scale
    else:
        b = _v((M @ np.array([0.1, top + 0.62, 0.02, 1]))[:3])
    out.append(_bar(np.eye(4), a - (b - a) * 0.6, b, 0.032 * scale, STRAW, n=6))
    return out


def slushie_in_hand(style, pose, side='r', level=1.0, scale=1.0, straw=True):
    H = T.hand_upright(style, pose, side)
    M = H @ trans(0, 0.05, 0.1) @ scale_m(scale)
    mouth = T.mouth_point(style, pose, out=0.03)
    tip = _v((M @ np.array([0, 0.5, 0, 1]))[:3])
    near = np.linalg.norm(tip - _v(mouth)) < 1.0
    return slushie_cup(m=M, level=level, straw_to=mouth if (near and straw) else None)


# ----------------------------------------------------------------- gallon jug
def slushie_jug(pos=None, rot=(0, 0, 0), level=1.0, scale=1.0, m=None):
    M = _M(pos, rot, scale, m)
    shell = (232, 244, 252)
    out = []
    body = [(-0.55, 0.4, 0.29), (0.3, 0.43, 0.31), (0.48, 0.38, 0.27), (0.6, 0.2, 0.16), (0.66, 0.14, 0.12)]
    out.append(_mesh(_loft('jug', body, ('oct', 0.75, 0.75)), M, shell, alpha=0.36, cast=False))
    lv = _clamp(level)
    if lv > 0.02:
        ytop = -0.52 + 0.95 * lv
        out.append(_mesh(_loft(('jugcore', round(lv, 2)), [(-0.52, 0.37, 0.26), (ytop, 0.39, 0.27)], ('oct', 0.75, 0.75)),
                         M, NEON, emit=0.3))
        out.append(_mesh(_loft(('jugtop', round(lv, 2)), [(ytop - 0.01, 0.39, 0.27), (ytop + 0.04, 0.3, 0.2)],
                               ('oct', 0.75, 0.75)), M, NEON_HI, emit=0.35))
    # neck + open spout rim
    out.append(_mesh(_loft('jugneck', [(0.64, 0.13, 0.13), (T.JUG_SPOUT - 0.02, 0.12, 0.12)], ('ngon', 8)), M, shell,
                     alpha=0.6, cast=False))
    out.append(_mesh(_loft('jugrim', [(T.JUG_SPOUT - 0.07, 0.15, 0.15), (T.JUG_SPOUT, 0.15, 0.15)], ('ngon', 8)), M,
                     (40, 120, 230)))
    out.append(_disc(M @ trans(0, T.JUG_SPOUT + 0.005, 0) @ rot_x(-90), 0.1, 0.1, (20, 60, 140), unlit=True))
    # handle loop on the shoulder (+X side)
    pts = [(0.3, 0.42, 0), (0.55, 0.42, 0), (0.62, 0.2, 0), (0.6, -0.05, 0), (0.4, -0.12, 0)]
    for a, b in zip(pts[:-1], pts[1:]):
        out.append(_bar(M, a, b, 0.055, shell, alpha=0.75, cast=False))
    # label: white band + big snowflake + red stripe
    out.append(_mesh(_loft('juglab', [(-0.3, 0.44, 0.32), (0.12, 0.445, 0.322)], ('oct', 0.75, 0.75)), M, WHITE))
    out.append(T._flat(M @ trans(0, -0.24, 0.33), (0.62, 0.05, 0.01), STRAW))
    out += _snowflake(M @ trans(0, -0.06, 0.335), 0.13, NEON, emit=0.3)
    return out


def chug_jug(style, pose, k=1.0, t=0.0, level=None):
    M = T.chug_frame(style, pose, k)
    lv = (1.0 - 0.45 * _clamp(k)) if level is None else level
    out = slushie_jug(m=M, level=lv)
    if k > 0.45:                                                # pouring stream spout -> maw
        s = float(np.linalg.norm(M[:3, 0]))
        a = _v((M @ np.array([0, T.JUG_SPOUT, 0, 1]))[:3])
        b = _v(T.mouth_point(style, pose, out=-0.05))
        out.append(_bar(np.eye(4), a, b, 0.09 * s, SLUSH, n=6, emit=0.4))
        for i in range(5):
            u = (t * 3.0 + i / 5) % 1.0
            q = a + (b - a) * u
            out.append(_gem(trans(*q) @ rot_y(77 * i + 300 * t), 0.08 * s * (1.2 - 0.4 * u), NEON_HI, emit=0.4))
    return out


# ----------------------------------------------------------------- iced latte
def iced_latte(pos=None, rot=(0, 0, 0), scale=1.0, m=None, straw_to=None, level=1.0):
    M = _M(pos, rot, scale, m)
    out = []
    lv = _clamp(level)
    yt = -0.38 + 0.7 * lv
    out.append(_mesh(_loft(('lat', round(lv, 2)), [(-0.38, 0.15, 0.15), (yt - 0.12, 0.19, 0.19)], ('ngon', 8)), M,
                     (132, 84, 50)))
    out.append(_mesh(_loft(('latm', round(lv, 2)), [(yt - 0.13, 0.19, 0.19), (yt, 0.2, 0.2)], ('ngon', 8)), M,
                     (226, 196, 158)))
    for i, (x, y, z) in enumerate(((-0.07, yt - 0.03, 0.05), (0.08, yt - 0.06, -0.03), (0.0, yt - 0.02, -0.08))):
        out.append(_box(M @ trans(x, y, z) @ rot_y(30 * i) @ rot_x(20 * i), (0.11, 0.11, 0.11), ICE_W, alpha=0.7,
                        cast=False))
    out.append(_mesh(_loft('latcup', [(-0.4, 0.17, 0.17), (0.4, 0.225, 0.225)], ('ngon', 8)), M, (236, 246, 255),
                     alpha=0.3, cast=False))
    out.append(_mesh(_loft('latlid', [(0.38, 0.235, 0.235), (0.44, 0.22, 0.22)], ('ngon', 8)), M, (240, 248, 255),
                     alpha=0.55, cast=False))
    out.append(_mesh(_loft('latsleeve', [(-0.15, 0.19, 0.19), (0.12, 0.205, 0.205)], ('ngon', 8)), M, (180, 130, 80)))
    a = _v((M @ np.array([0.03, 0.44, 0, 1]))[:3])
    if straw_to is not None:
        b = _v(straw_to)
    else:
        b = _v((M @ np.array([0.1, 0.9, 0.02, 1]))[:3])
    out.append(_bar(np.eye(4), a - (b - a) * 0.6, b, 0.03 * scale, (40, 170, 90), n=6))
    return out


def latte_in_hand(style, pose, side='r', scale=1.0):
    H = T.hand_upright(style, pose, side)
    M = H @ trans(0, 0.05, 0.1) @ scale_m(scale)
    mouth = T.mouth_point(style, pose, out=0.03)
    tip = _v((M @ np.array([0, 0.5, 0, 1]))[:3])
    return iced_latte(m=M, straw_to=mouth if np.linalg.norm(tip - _v(mouth)) < 1.0 else None)


# ----------------------------------------------------------------- blender
def blender(pos=None, rot=(0, 0, 0), spin_t=0.0, scale=1.0, m=None, frost=0.0, level=0.65, vibrate=1.0):
    M = _M(pos, rot, scale, m)
    fr = _clamp(frost)
    body = _mix((70, 72, 84), (170, 214, 240), fr * 0.6)
    out = [_mesh(_loft('blbase', [(0.0, 0.32, 0.3), (0.06, 0.33, 0.31), (0.36, 0.27, 0.26), (0.46, 0.2, 0.2)],
                       ('oct', 0.7, 0.7)), M, body)]
    out.append(_box(M @ trans(0, 0.2, 0.27) @ rot_x(-8), (0.36, 0.2, 0.05), (34, 34, 40)))
    out.append({'kind': 'cyl', 'radius': 0.06, 'height': 0.05, 'segments': 8, 'color': STEEL,
                'm': M @ trans(-0.08, 0.2, 0.3) @ rot_x(82)})
    for i, c in enumerate(((240, 60, 60), (60, 220, 100), (250, 200, 40))):
        out.append(_box(M @ trans(0.05 + i * 0.055, 0.2, 0.3) @ rot_x(-8), (0.04, 0.04, 0.03), c, emit=0.6))
    s = float(spin_t)
    vb = float(vibrate)
    J = M @ trans(0.018 * vb * math.sin(s * 97), 0.46, 0.018 * vb * math.cos(s * 83)) @ rot_z(2.0 * vb * math.sin(s * 71))
    out.append(_mesh(_loft('blcollar', [(0.0, 0.2, 0.2), (0.08, 0.19, 0.19)], ('ngon', 8)), J, (40, 40, 46)))
    # contents (frosty slush) + spinning blades
    out.append(_mesh(_loft(('blfill', round(level, 2)), [(0.08, 0.15, 0.15), (0.08 + 0.78 * level, 0.2, 0.2)],
                           ('ngon', 4)), J @ rot_y(45), (140, 206, 250), emit=0.25))
    for i in range(2):
        out.append(T._flat(J @ trans(0, 0.13, 0) @ rot_y(s * 900 + 90 * i) @ rot_z(12), (0.26, 0.015, 0.05), STEEL))
    jar = _mix((210, 236, 255), (236, 250, 255), fr)
    out.append(_mesh(_loft('bljar', [(0.08, 0.17, 0.17), (0.92, 0.25, 0.25)], ('ngon', 4)), J @ rot_y(45), jar,
                     alpha=0.38 + 0.25 * fr, cast=False))
    out.append(_mesh(_loft('bllid', [(0.9, 0.26, 0.26), (1.0, 0.25, 0.25)], ('ngon', 4)), J @ rot_y(45), (34, 34, 40)))
    out.append(_mesh(_loft('blcap', [(1.0, 0.08, 0.08), (1.07, 0.07, 0.07)], ('ngon', 8)), J, (34, 34, 40)))
    for a, b in (((0.24, 0.8, 0), (0.42, 0.78, 0)), ((0.42, 0.78, 0), (0.4, 0.28, 0)), ((0.4, 0.28, 0), (0.22, 0.25, 0))):
        out.append(_bar(J, a, b, 0.045, (40, 40, 46)))
    if fr > 0.05:                                              # frost crust patches on the jar
        r = _rng(5)
        for i in range(6):
            a = r.uniform(0, 360)
            y = r.uniform(0.2, 0.85)
            rr = 0.2 + 0.075 * y
            out.append(_gem(J @ rot_y(a) @ trans(0, y, rr) , (0.07 * fr, 0.06 * fr, 0.03), ICE_W, emit=0.3))
    return out


def blender_on_tongue(style, pose, spin_t=0.0, pull=0.0, frost=1.0):
    tip = _v(T.tongue_tip(style, pose))
    d = _v(T.face_forward(style, pose))
    d[1] = 0
    d = d / (np.linalg.norm(d) + 1e-9)
    base = tip + d * (0.22 + 0.9 * _clamp(pull)) - np.array([0, 0.98, 0])
    M = _upright_at(base, -d)          # blender front faces the character (we see its back + the tongue stuck on)
    out = blender(m=M @ rot_y(90), spin_t=spin_t, frost=frost)
    if frost > 0.3:                                            # frost weld where the tongue meets the jar
        out.append(_gem(trans(*(tip + d * 0.03)), (0.08, 0.07, 0.05), ICE_W, emit=0.4))
    return out


# ----------------------------------------------------------------- crowbar
def crowbar(pos=None, rot=(0, 0, 0), scale=1.0, m=None):
    M = _M(pos, rot, scale, m)
    red = (206, 32, 30)
    out = [_bar(M, (0, -0.72, 0), (0, 0.62, 0), 0.05, red, n=6)]
    pts = [(0, 0.62, 0)]
    for i in range(1, 8):
        a = math.radians(180 * i / 7)
        pts.append((0, 0.62 + 0.17 * math.sin(a), -0.17 + 0.17 * math.cos(a)))
    for a, b in zip(pts[:-1], pts[1:]):
        out.append(_bar(M, a, b, 0.05, red, n=6))
    out.append(_bar(M, pts[-1], (0, 0.52, -0.36), 0.045, STEEL, n=6))
    out.append(_bar(M, (0, -0.72, 0), (0, -0.86, 0.1), 0.045, STEEL, n=6))
    for sx in (-1, 1):
        out.append(T._flat(M @ trans(sx * 0.025, -0.9, 0.16) @ rot_x(55), (0.035, 0.14, 0.02), STEEL))
    return out


# ----------------------------------------------------------------- flashbang
def flashbang(pos=None, rot=(0, 0, 0), scale=1.0, m=None, pin=True, tint=0.0):
    M = _M(pos, rot, scale, m)
    c = lambda col: _mix(col, ICE, tint)
    out = [_mesh(_loft('fbbody', [(-0.2, 0.12, 0.12), (0.2, 0.12, 0.12)], ('ngon', 8)), M, c(STEEL))]
    for y in (-0.19, 0.19):
        out.append(_mesh(_loft('fbband', [(-0.03, 0.128, 0.128), (0.03, 0.128, 0.128)], ('ngon', 8)), M @ trans(0, y, 0),
                         c(STEEL_D)))
    for i in range(4):
        out.append(_disc(M @ rot_y(90 * i + 45) @ trans(0, 0.0, 0.121), 0.022, 0.022, c((70, 74, 82))))
    out.append(_mesh(_loft('fbfuse', [(0.0, 0.06, 0.06), (0.1, 0.05, 0.05)], ('ngon', 6)), M @ trans(0, 0.2, 0), c(STEEL_D)))
    out.append(_bar(M, (0, 0.28, 0.05), (0, 0.25, 0.14), 0.02, c((150, 156, 166))))
    out.append(_bar(M, (0, 0.25, 0.14), (0, -0.05, 0.145), 0.022, c((150, 156, 166))))
    if pin:
        R = M @ trans(0.11, 0.27, 0) @ rot_z(90)
        for i in range(8):
            a0, a1 = 2 * math.pi * i / 8, 2 * math.pi * (i + 1) / 8
            out.append(_bar(R, (0.07 * math.cos(a0), 0, 0.07 * math.sin(a0)), (0.07 * math.cos(a1), 0, 0.07 * math.sin(a1)),
                            0.013, c((230, 200, 80))))
    return out


def flashbang_ice(pos=None, rot=(0, 0, 0), k=1.0, scale=1.0, clink=None, seed=0):
    k = _clamp(k)
    M = _M(pos, rot, scale, None)
    out = flashbang(m=M @ rot_z(18), pin=False, tint=k * 0.7)
    if k > 0:
        e = max(0.0, _ease_back(k))
        w = 0.66 * e
        out.append(_box(M, (w, w, w), (140, 206, 246), alpha=0.5, cast=False, emit=0.25))
        h = w / 2
        cs = [(sx * h, sy * h, sz * h) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        for a in range(8):
            for b in range(a + 1, 8):
                if sum(1 for i in range(3) if abs(cs[a][i] - cs[b][i]) > 1e-6) == 1:
                    out.append(_bar(M, cs[a], cs[b], 0.014 * e, ICE_W, n=5, alpha=0.95, emit=0.4, cast=False))
        r = _rng(seed, 3)
        for i in range(4):
            out.append(_gem(M @ trans(r.uniform(-h, h), h, r.uniform(-h, h)) @ rot_y(r.uniform(0, 90)),
                            (0.045 * e, 0.03 * e, 0.045 * e), ICE_W, alpha=0.9, cast=False))
        out.append(T._flat(M @ trans(-h * 0.4, h * 0.2, h + 0.01) @ rot_z(-30), (0.03, w * 0.45, 0.006), (255, 255, 255),
                           unlit=True, alpha=0.85, cast=False))
    if clink is not None and 0 <= clink < 0.5:
        u = clink / 0.5
        p = _v((M @ np.array([0, -0.3, 0, 1]))[:3])
        out.append(FX._sprite(p + np.array([0.2, 0.25, 0.3]), 1.2 * (1 - u) + 0.2, (200, 240, 255), 1 - u,
                              kind='sparkle', roll=40 * u))
        r = _rng(seed, 9)
        for i in range(5):
            v = np.array([r.uniform(-1, 1), r.uniform(1.2, 2.2), r.uniform(-1, 1)])
            q = p + v * clink * 1.2 - np.array([0, 4.9 * clink * clink, 0])
            if q[1] > p[1] - 0.05:
                out.append(_gem(trans(*q) @ rot_y(200 * clink + i * 40), 0.04, ICE_W, emit=0.4, cast=False))
    return out


# ----------------------------------------------------------------- harness / throne
def harness(style, pose, cable_top=None):
    st, p = T._resolve(style, pose)
    U = T._root(p) @ T._upper(p)
    pf = float(st.get('puff', 1.0))
    web = (30, 30, 34)
    out = [_mesh(_loft(('harn', round(pf, 2)), [(3.42, 0.5 * pf + 0.03, 0.27 * pf + 0.03), (3.54, 0.5 * pf + 0.03, 0.27 * pf + 0.03)],
                       ('oct', 0.62, 0.6)), U, web)]
    for sx in (-1, 1):
        out.append(_bar(U, (sx * 0.28, 3.5, 0.3 * pf), (sx * 0.3, 4.02, 0.12), 0.05, web))
        out.append(_bar(U, (sx * 0.3, 4.02, 0.12), (sx * 0.1, 4.04, -0.3 * pf), 0.05, web))
    out.append(_box(U @ trans(0, 3.5, 0.3 * pf + 0.04), (0.18, 0.14, 0.05), (250, 170, 30)))
    hp = _v(T.harness_point(style, pose))
    out.append(_gem(trans(*hp), (0.08, 0.1, 0.05), STEEL))
    if cable_top is not None:
        out.append(_bar(np.eye(4), hp, _v(cable_top), 0.035, (40, 40, 44)))
    return out


def ice_throne(pos=(0, 0, 0), rot=(0, 0, 0), scale=1.0, seed=0):
    M = _M(pos, rot, scale, None)
    gl = dict(emit=0.18)
    out = [_box(M @ trans(0, 0.66, 0), (2.4, 1.32, 1.9), ICE, **gl),
           _box(M @ trans(0, 1.38, 0.05), (2.1, 0.12, 1.7), ICE_L, **gl),
           _box(M @ trans(0, 2.9, -0.82), (2.4, 3.2, 0.42), ICE, **gl),
           _box(M @ trans(0, 2.9, -0.6), (1.6, 2.6, 0.06), ICE_L, **gl)]
    for sx in (-1, 1):
        out.append(_box(M @ trans(sx * 1.08, 1.9, 0.05), (0.36, 0.22, 1.8), ICE_L, **gl))
        out.append(_box(M @ trans(sx * 1.08, 1.6, 0.05), (0.3, 0.5, 1.6), ICE, **gl))
        out.append(T._icicle_dir(M, (sx * 1.08, 1.79, 0.85), (0, -1, 0.1), 0.35, 0.07))
    r = _rng(seed, 21)
    for i in range(7):
        x = -1.0 + 2.0 * i / 6
        L = 0.9 + 1.1 * (1 - abs(x)) + r.uniform(-0.2, 0.2)
        out.append(T._icicle_dir(M, (x, 4.45, -0.82), (x * 0.25, 1, 0), L, 0.24, ICE_L, seed=i))
    for i in range(9):
        x = -1.1 + 2.2 * i / 8
        out.append(T._icicle_dir(M, (x, 1.32, 0.96), (0, -1, 0.15), r.uniform(0.25, 0.5), 0.09, ICE_L, seed=i))
    for i in range(10):
        a = 2 * math.pi * i / 10
        out.append(_gem(M @ trans(1.4 * math.cos(a), 0.08, 1.15 * math.sin(a)) @ rot_y(r.uniform(0, 90)),
                        (r.uniform(0.25, 0.4), r.uniform(0.15, 0.25), r.uniform(0.25, 0.4)), ICE_W))
    for (x, y, L) in ((-0.7, 3.0, 1.2), (-0.5, 2.6, 0.6)):
        out.append(T._flat(M @ trans(x, y, -0.56) @ rot_z(-25), (0.06, L, 0.01), (255, 255, 255), unlit=True, alpha=0.8,
                           cast=False))
    return out


# ----------------------------------------------------------------- halo
def halo(style, pose, t, size=1.0, rays=True):
    t = float(t)
    if t < 0:
        return []
    pop = max(0.0, _ease_back(min(1.0, t / 0.28), 2.6))
    hs = T.head_size(style, pose)
    top = _v(T.head_peak(style, pose))
    c = top + np.array([0, 0.32 * hs + 0.03 * hs * math.sin(t * 5), 0])
    R = 0.46 * hs * size * pop
    out = []
    if R > 0.01:
        M = trans(*c) @ rot_x(-12)
        out.append(T._mesh(S._ring_geo(14, 0.7), M @ scale_m(R, 0.09 * hs, R), GOLD, emit=0.8, cast=False))
        out.append(FX._sprite(c, 2.6 * R, (255, 210, 90), 0.55))
    if rays and t > 0.05:
        a = min(1.0, (t - 0.05) / 0.25)
        for i in range(5):
            ang = -32 + 16 * i
            L = 16.0
            d = np.array([math.sin(math.radians(ang)) * 0.45, 1.0, -0.25])
            d /= np.linalg.norm(d)
            Mb, _ = S._seg(c + d * L, c - d * 1.5)
            Mc = Mb.copy()
            Mc[:3, 3] = c + d * (L - 1.5) / 2
            out.append({'kind': 'cone', 'radius': (0.45 + 0.15 * (i % 2)) * hs, 'height': L + 1.5, 'segments': 5,
                        'color': (255, 226, 130), 'm': Mc @ rot_x(180), 'blend': 'add', 'alpha': 0.07 * a,
                        'cast': False, 'unlit': True})
        for i in range(4):
            ph = t * 2.0 + i * 1.57
            q = c + np.array([math.cos(ph) * R * 1.6, 0.2 * hs * math.sin(ph * 2.0), math.sin(ph) * R * 1.6])
            out.append(FX._sprite(q, 0.5 * hs * (0.6 + 0.4 * abs(math.sin(t * 6 + i))), (255, 240, 170), 0.9 * a,
                                  kind='sparkle', roll=30 * t))
    return out


# ----------------------------------------------------------------- frost breath
def frost_jet(origin, direction, t, power=1.0, length=4.0, size=0.5, spread=0.3, seed=0, n=16, rate=1.6):
    o = _v(origin)
    d = _v(direction)
    d = d / (np.linalg.norm(d) + 1e-12)
    B = S._basis(d)
    e1, e2 = B[:, 0], B[:, 2]
    out = []
    for i in range(n):
        r = _rng(seed, i)
        u = (t * rate * power + i / n + r.uniform(0, 0.03)) % 1.0
        ue = 1 - (1 - u) ** 1.5
        ang = r.uniform(0, 2 * math.pi)
        rad = spread * length * ue * r.uniform(0.2, 1.0)
        q = o + d * (0.15 * size + length * ue) + (e1 * math.cos(ang) + e2 * math.sin(ang)) * rad
        sz = size * power ** 0.5 * (0.3 + 0.7 * ue) * r.uniform(0.8, 1.2)
        a = 1.0 if u < 0.75 else max(0.0, 1 - (u - 0.75) / 0.25)
        kw = dict(cast=False, emit=0.5)
        if a < 0.999:
            kw['alpha'] = a
        out += FX._blob(q, sz * 0.5, ICE_W if i % 3 else ICE_L, alpha=a, roll=r.uniform(0, 90) + 60 * t, emit=0.5)
        for j in range(4):                                           # crystal shards radiating from the puff
            v = np.array([r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)]) + d * 0.8
            v /= np.linalg.norm(v) + 1e-9
            out.append(T._icicle_dir(np.eye(4), tuple(q), v, sz * r.uniform(0.8, 1.3), sz * 0.16,
                                     ICE_W if (i + j) % 2 else (180, 236, 255), seed=j, **kw))
    # spiky core cone at the mouth
    for j in range(6):
        r = _rng(seed, 100 + j)
        v = d + (e1 * math.cos(j * 1.05) + e2 * math.sin(j * 1.05)) * spread * 0.7
        out.append(T._icicle_dir(np.eye(4), tuple(o + d * length * 0.22 * power ** 0.3), -v,
                                 length * 0.2 * r.uniform(0.8, 1.1), 0.18 * size, ICE_W, seed=j, cast=False, emit=0.6))
    return out


def frost_breath(style, pose, t, power=1.0, spread=0.3, length=None, seed=0, n=22):
    hs = T.head_size(style, pose)
    L = (4.0 * hs * power) if length is None else float(length)
    o = T.mouth_point(style, pose, out=0.12)
    d = T.face_forward(style, pose)
    return frost_jet(o, d, t, power=power, length=L, size=0.6 * hs, spread=spread, seed=seed, n=n)


# =================================================================== POLAR BEAR
B_HIP = 1.77


def _bear_pose(pose, dance, phase, walk, face):
    P = {'stand': 1.0, 'arm_l': (20.0, 12.0), 'arm_r': (20.0, 12.0), 'elbow_l': 25.0, 'elbow_r': 25.0,
         'leg_l': 0.0, 'leg_r': 0.0, 'knee_l': 0.0, 'knee_r': 0.0, 'head_yaw': 0.0, 'head_pitch': 0.0,
         'head_roll': 0.0, 'roll': 0.0, 'lift': 0.0, 'mouth': 0.0, 'face': 'neutral'}
    if dance is not None:
        w = 2 * math.pi * 1.5 * (float(dance) + phase)
        sq = math.tanh(2.6 * math.sin(w))
        cq = math.tanh(2.6 * math.cos(w))
        P.update(arm_l=(95 + 70 * sq, 30 + 18 * cq), arm_r=(95 - 70 * sq, 30 - 18 * cq), elbow_l=8, elbow_r=8,
                 roll=6 * sq, head_roll=-12 * sq, head_pitch=-6, lift=0.1 * abs(sq),
                 leg_l=14 * max(0, sq), knee_l=24 * max(0, sq), leg_r=14 * max(0, -sq), knee_r=24 * max(0, -sq),
                 mouth=1.0, face='happy')
    if pose:
        P.update(pose)
    if walk is not None and P['stand'] < 0.5:
        for leg, off in (('leg_l', 0.0), ('leg_r', 0.5)):
            u = 2 * math.pi * (float(walk) * 0.9 + off)
            P[leg] = 18 * math.sin(u)
            P['knee_' + leg[-1]] = 20 * max(0.0, math.cos(u))
        for arm, off in (('arm_l', 0.5), ('arm_r', 0.0)):
            u = 2 * math.pi * (float(walk) * 0.9 + off)
            P[arm] = (18 * math.sin(u), 4)
            P['elbow_' + arm[-1]] = -16 * max(0.0, math.cos(u))
        P['head_pitch'] = P.get('head_pitch', 0) + 4 * math.sin(4 * math.pi * float(walk) * 0.9)
    if face:
        P['face'] = face
    return P


def _bear_paw(F, color=BEAR, claws=True):
    out = [_gem(F @ trans(0, -0.08, 0.02), (0.27, 0.2, 0.3), color)]
    if claws:
        for i in (-1, 0, 1):
            out.append(T._icicle_dir(F, (i * 0.1, -0.22, 0.14), (0, -0.6, 1.0), 0.12, 0.035, BEAR_PAD, seed=i + 1))
    return out


def polar_bear(pos=(0, 0, 0), yaw=0.0, pose=None, dance=None, face=None, scale=1.0, phase=0.0, walk=None):
    P = _bear_pose(pose, dance, phase, walk, face)
    st = _clamp(float(P['stand']))
    pitch = 90.0 * (1 - st)
    R = trans(*pos) @ rot_y(yaw) @ scale_m(scale) @ trans(0, float(P['lift']), 0) @ rot_z(float(P['roll']))
    H = R @ trans(0, B_HIP, 0)
    T0 = H @ rot_x(pitch)
    out = []
    # torso + belly patch + tail
    out.append(_mesh(_loft('btorso', [(-0.3, 0.6, 0.52), (0.25, 0.78, 0.68), (0.95, 0.8, 0.7), (1.5, 0.7, 0.6),
                                      (1.9, 0.5, 0.46), (2.12, 0.32, 0.32)], ('oct', 0.6, 0.6)), T0, BEAR))
    out.append(_gem(H @ trans(0, 0.05, -0.6), 0.15, BEAR))
    # hind legs
    for sd, sx in (('l', -1), ('r', 1)):
        Lf = H @ trans(sx * 0.42, 0.0, 0.0) @ rot_x(-float(P['leg_' + sd])) @ rot_z(sx * 4)
        out.append(_limb(Lf, 0.88, 0.4, 0.3, BEAR, top=0.15))
        Kn = Lf @ trans(0, -0.85, 0) @ rot_x(float(P['knee_' + sd]))
        out.append(_limb(Kn, 0.74, 0.29, 0.25, BEAR, top=0.05))
        Ft = Kn @ trans(0, -0.72, 0) @ rot_x(-float(P['knee_' + sd]) * 0.6)
        out.append(_box(Ft @ trans(0, -0.08, 0.14), (0.5, 0.2, 0.74), BEAR_SH))
        for i in (-1, 0, 1):
            out.append(T._icicle_dir(Ft, (i * 0.13, -0.08, 0.5), (0, -0.4, 1), 0.12, 0.04, BEAR_PAD, seed=i + 1))
        if st > 0.5:
            out.append(_box(Ft @ trans(0, -0.19, 0.14), (0.34, 0.02, 0.5), BEAR_PAD))
    # front legs / arms
    for sd, sx in (('l', -1), ('r', 1)):
        fwd, side = P['arm_' + sd] if isinstance(P['arm_' + sd], (tuple, list)) else (P['arm_' + sd], 0.0)
        A = T0 @ trans(sx * 0.66, 1.55, 0.05) @ rot_x(-(float(fwd) + pitch)) @ rot_z(sx * float(side))
        out.append(_gem(A @ trans(0, -0.05, 0), (0.34, 0.36, 0.34), BEAR))
        out.append(_limb(A, 0.82, 0.31, 0.26, BEAR, top=0.05))
        E = A @ trans(0, -0.8, 0) @ rot_x(-float(P['elbow_' + sd]))
        out.append(_limb(E, 0.74, 0.26, 0.23, BEAR, top=0.05))
        out += _bear_paw(E @ trans(0, -0.72, 0))
    # head
    Hd = (T0 @ trans(0, 2.0, 0.14) @ rot_x(-pitch) @ rot_y(float(P['head_yaw'])) @ rot_x(float(P['head_pitch']))
          @ rot_z(float(P['head_roll'])) @ trans(0, 0.36, 0.08))
    out += _bear_head(Hd, P)
    return out


def _bear_head(Hd, P):
    out = []
    G = Hd @ rot_x(90)                   # loft along +Z (snout forward); loft cz>0 -> down
    out.append(_mesh(_loft('bhead', [(-0.42, 0.3, 0.3), (-0.2, 0.46, 0.42), (0.12, 0.45, 0.41), (0.34, 0.31, 0.27, 0, 0.04),
                                     (0.56, 0.21, 0.17, 0, 0.11), (0.8, 0.17, 0.13, 0, 0.12)], ('oct', 0.6, 0.6)), G, BEAR))
    out.append(_gem(Hd @ trans(0, -0.1, 0.83) @ rot_x(10), (0.11, 0.08, 0.06), (22, 22, 26)))
    out.append(T._flat(Hd @ trans(-0.03, -0.06, 0.86), (0.03, 0.02, 0.01), (200, 200, 210), unlit=True))
    for sx in (-1, 1):                                                # ears
        E = Hd @ trans(sx * 0.3, 0.38, -0.08) @ rot_z(-sx * 20)
        out.append(_gem(E, (0.13, 0.12, 0.075), BEAR))
        out.append(_disc(E @ trans(0, 0, 0.06), 0.065, 0.06, (120, 110, 110)))
    face = P['face']
    for sx in (-1, 1):                                                # eyes
        Ey = Hd @ trans(sx * 0.18, 0.12, 0.43) @ rot_y(sx * 28)
        out.append(_gem(Ey, (0.065, 0.08, 0.07), (20, 20, 24)))
        out.append(_gem(Ey @ trans(-0.018, 0.03, 0.05), 0.016, (255, 255, 255), unlit=True))
        if face == 'annoyed':
            out.append(_box(Ey @ trans(0, 0.05, 0.03) @ rot_z(sx * 10), (0.16, 0.07, 0.07), BEAR))
            out.append(T._flat(Ey @ trans(0, 0.11, 0.06) @ rot_z(sx * 24), (0.17, 0.035, 0.03), INK))
    # mouth
    if face == 'happy' or float(P.get('mouth', 0) or 0) > 0.3:
        Mo = Hd @ trans(0, -0.24, 0.62) @ rot_x(30)
        out.append(_disc(Mo, 0.12, 0.08, (60, 20, 26), unlit=True))
        out.append(_disc(Mo @ trans(0, -0.03, 0.01), 0.08, 0.04, (236, 110, 130)))
    elif face == 'annoyed':
        for sx in (-1, 1):
            out.append(T._flat(Hd @ trans(sx * 0.07, -0.25, 0.63) @ rot_x(30) @ rot_z(sx * 18), (0.13, 0.025, 0.02), INK))
    else:
        out.append(T._flat(Hd @ trans(0, -0.24, 0.63) @ rot_x(30), (0.16, 0.022, 0.02), INK))
    return out


# =================================================================== WOOLLY MAMMOTH
M_LEGS = (('fl', -0.85, 1.35, 0.25), ('fr', 0.85, 1.35, 0.75), ('bl', -0.85, -1.35, 0.0), ('br', 0.85, -1.35, 0.5))


def woolly_mammoth(pos=(0, 0, 0), yaw=0.0, walk_t=None, scale=1.5, trunk=0.0, seed=0):
    w = 0.0 if walk_t is None else float(walk_t)
    u0 = 2 * math.pi * 0.8 * w
    moving = walk_t is not None
    bob = 0.07 * math.sin(2 * u0) if moving else 0.0
    R = trans(*pos) @ rot_y(yaw) @ scale_m(scale)
    B = R @ trans(0, 3.5 + bob, 0) @ rot_z(2.0 * math.sin(u0) if moving else 0.0)
    out = []
    G = B @ rot_x(90)
    out.append(_mesh(_loft('mbody', [(-2.0, 0.9, 0.95, 0, 0.0), (-1.6, 1.35, 1.35, 0, -0.05), (-0.4, 1.5, 1.55, 0, -0.1),
                                     (0.8, 1.5, 1.7, 0, -0.25), (1.6, 1.32, 1.6, 0, -0.35), (2.15, 0.9, 1.1, 0, -0.4)],
                           ('oct', 0.6, 0.6)), G, MAM))
    out.append(_gem(B @ trans(0, 1.55, 0.9) @ rot_x(-10), (0.95, 0.65, 1.1), MAM_D))
    # tail
    out.append(_bar(B, (0, 0.4, -1.95), (0, -0.7, -2.15), 0.09, MAM_D))
    out.append(T._icicle_dir(B, (0, -0.65, -2.15), (0, -1, -0.2), 0.45, 0.14, MAM_D))
    # legs
    for name, x, z, off in M_LEGS:
        u = 2 * math.pi * (0.8 * w + off)
        sw = 16 * math.sin(u) if moving else 0.0
        kn = 24 * max(0.0, math.cos(u)) if moving else 0.0
        L = B @ trans(x, -0.55, z) @ rot_x(-sw)
        out.append(_limb(L, 1.45, 0.52, 0.45, MAM, n=8, top=0.2))
        K = L @ trans(0, -1.4, 0) @ rot_x(kn if name[0] == 'b' else -kn * 0.6)
        out.append(_limb(K, 1.32, 0.45, 0.47, MAM_L, n=8, top=0.05))
        F = K @ trans(0, -1.3, 0) @ rot_x((-kn if name[0] == 'b' else kn * 0.6) + sw)
        out.append(_mesh(_loft('mfoot', [(-0.2, 0.52, 0.52), (0.02, 0.5, 0.5)], ('ngon', 8)), F, (110, 92, 80)))
        for i in (-1, 0, 1):
            out.append(T._flat(F @ trans(i * 0.2, -0.1, 0.46) @ rot_y(i * 20), (0.13, 0.12, 0.05), IVORY))
        for i in range(7):                                        # shaggy fur skirt round the upper leg
            a = 2 * math.pi * i / 7 + 0.3
            out.append(T._icicle_dir(L, (0.5 * math.cos(a), -0.75, 0.5 * math.sin(a)), (0.25 * math.cos(a), -1, 0.25 * math.sin(a)),
                                     0.7, 0.2, MAM_D if i % 2 else MAM, seed=i, emit=0.0))
    # shaggy fringe hanging from the belly and flanks (the icicle cone, in brown)
    r = _rng(seed, 7)
    for i in range(13):
        z = -1.75 + 3.6 * i / 12
        for sx in (-1, 0, 1):
            x = sx * 1.22
            y = -0.95 if sx else -1.45
            ln = r.uniform(0.75, 1.1) * (0.8 if sx == 0 else 1.0)
            sway = 0.15 * math.sin(u0 + z) if moving else 0.0
            out.append(T._icicle_dir(B, (x, y, z), (sx * 0.25 + sway, -1, -0.1), ln, 0.3, MAM_D if (i + sx) % 2 else MAM,
                                     seed=i + sx, emit=0.0))
    for i in range(6):                                              # mane on the neck / hump
        z = 0.3 + 0.35 * i
        for sx in (-1, 1):
            out.append(T._icicle_dir(B, (sx * 1.05, 0.6, z), (sx * 0.8, -1, -0.2), 0.8, 0.28, MAM_L if i % 2 else MAM_D,
                                     seed=i, emit=0.0))
    # head
    nod = 4 * math.sin(2 * u0) if moving else 0.0
    Hm = B @ trans(0, 0.25, 2.55) @ rot_x(14 + nod)
    out.append(_mesh(_loft('mhead', [(-0.8, 0.62, 0.62), (-0.2, 0.86, 0.85), (0.5, 0.75, 0.72), (1.05, 0.4, 0.42)],
                           ('oct', 0.6, 0.6)), Hm, MAM))
    out.append(_gem(Hm @ trans(0, 0.9, -0.1), (0.5, 0.35, 0.5), MAM_D))
    for sx in (-1, 1):
        out.append(_gem(Hm @ trans(sx * 0.82, 0.05, -0.2) @ rot_z(sx * 20), (0.16, 0.34, 0.26), MAM_D))
        Ey = Hm @ trans(sx * 0.52, 0.2, 0.68) @ rot_y(sx * 40)
        out.append(_gem(Ey, (0.11, 0.12, 0.08), (20, 16, 14)))
        out.append(_gem(Ey @ trans(-0.02, 0.03, 0.05), 0.022, (255, 255, 255), unlit=True))
        out.append(T._flat(Ey @ trans(0, 0.12, 0.02) @ rot_z(sx * 10), (0.2, 0.05, 0.03), MAM_D))
        # tusk: arc down, forward, curling up and in
        base = np.array([sx * 0.38, -0.45, 0.6])
        Rt = 0.85
        pts = []
        for i in range(10):
            s = i / 9
            th = math.radians(200 + 210 * s)
            pts.append(base + np.array([sx * (0.5 * s - 0.35 * s ** 3), Rt * (math.sin(th) - math.sin(math.radians(200))),
                                        Rt * (math.cos(th) - math.cos(math.radians(200)))]))
        for i in range(9):
            rr = 0.15 * (1 - i / 9) + 0.03
            out.append(_bar(Hm, pts[i], pts[i + 1], rr, IVORY, n=7))
    # trunk
    sway = 10 * math.sin(u0) if moving else 0.0
    F = Hm @ trans(0, -0.35, 0.85) @ rot_x(-25)
    for i in range(8):
        L = 0.31
        r0, r1 = 0.3 - 0.022 * i, 0.3 - 0.022 * (i + 1)
        out.append(_limb(F, L + 0.04, r0, r1, MAM if i % 2 else MAM_L, n=8, top=0.02))
        curl = 6 + (26 + 20 * trunk) * max(0, i - 3) / 3
        F = F @ trans(0, -L, 0) @ rot_x(-curl) @ rot_z(sway / 8 * (i / 4))
    out.append(_gem(F @ trans(0, -0.05, 0), (0.13, 0.08, 0.13), MAM_D))
    return out
