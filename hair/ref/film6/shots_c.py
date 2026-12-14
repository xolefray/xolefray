"""shots_c.py - ACT C animator: S09 rooftops/seagulls/storm/blimp (hidden Toothbrush Kid), S10 the sky turns
gold + Mythic Cloud Vault, S11 the town-wide lie launch, S12 lied too hard (orbit) + landing on the island.

Pure functions of g (global seconds). All sync from timing.CUT / timing.CUE.
Each frame dict also carries '_dbg' (ignored by the engine): measured pixel boxes for the setup's subject.
"""
import math

import numpy as np

import avatar as A
import creatures as C
import props as P
import set_sky as S
import set_town as T
import world as Wd
from engine import project, blob_shadow
from timing import CUT, CUE
from world import look, blend, W

# ----------------------------------------------------------------- maths helpers


def _cl(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def _sm(u):
    u = _cl(u)
    return u * u * (3 - 2 * u)


def _eo(u):
    u = _cl(u)
    return 1 - (1 - u) ** 2


def _ei(u):
    u = _cl(u)
    return u * u


def _back(u, s=1.70158):
    u = _cl(u)
    return 1 + (s + 1) * (u - 1) ** 3 + s * (u - 1) ** 2


def _lerp(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(x + (y - x) * k for x, y in zip(a, b))
    return a + (b - a) * k


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _mul(a, k):
    return tuple(x * k for x in a)


def _blink(t, period=3.0, off=0.0):
    u = (t + off) % period
    return math.sin(math.pi * u / 0.16) if u < 0.16 else 0.0


def _punch(tp, amt=0.2, dur=0.12):
    """fov multiplier for a zoom punch starting at tp=0: in over ~dur (3-4 frames) with an overshoot."""
    if tp < 0:
        return 1.0
    if tp < dur:
        return 1.0 - amt * 1.12 * _sm(tp / dur)
    return 1.0 - amt * (1.0 + 0.12 * math.exp(-(tp - dur) * 9) * math.cos((tp - dur) * 20))


def _shake(tp, amp=0.3, dur=0.35, freq=31.0):
    """deterministic decaying shake offset (dx, dy) in world units; tp = seconds since the hit."""
    if tp < 0 or tp > dur:
        return (0.0, 0.0)
    k = (1 - tp / dur) ** 2 * amp
    return (k * math.sin(tp * freq * 6.283 * 0.5 + 1.3), k * math.sin(tp * freq * 6.283 * 0.37 + 0.2))


def _cam(pos, target, fov=40.0, roll=0.0):
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': float(fov),
            'roll': float(roll)}


def _cam_shake(cam, d):
    dx, dy = d
    c = dict(cam)
    c['pos'] = _add(cam['pos'], (dx, dy, 0))
    c['target'] = _add(cam['target'], (dx, dy, 0))
    return c


def _face_box(cam, style, pose):
    """-> (head centre px x, y, face height px)."""
    hc = A.head_center(style, pose)
    a = project(cam, _add(hc, (0, 0.6, 0)))
    b = project(cam, _add(hc, (0, -0.6, 0)))
    c = project(cam, hc)
    return (round(c[0]), round(c[1]), round(abs(a[1] - b[1])))


def _body_box(cam, style, pose):
    """pixel box of the whole avatar (approx from head top and both feet): (x0, y0, x1, y1)."""
    pts = [A.head_top(style, pose), A.head_center(style, pose)]
    for s in ('l', 'r'):
        pts.append(tuple(A.foot_matrix(style, pose, s)[:3, 3]))
        pts.append(tuple(A.hand_matrix(style, pose, s)[:3, 3]))
    pp = [project(cam, p) for p in pts]
    xs = [p[0] for p in pp]
    ys = [p[1] for p in pp]
    return (round(min(xs) - 25), round(min(ys)), round(max(xs) + 25), round(max(ys) + 10))


def _kevin_pack(style, pose, **kw):
    M = A.pack_top(style, pose)
    return C.turtle_in_pack(M, **kw)


def _feathers(origin, tp, n=6, seed=0):
    """little white feathers drifting down from origin after a gull hit (tp = seconds since)."""
    if tp < 0 or tp > 1.4:
        return []
    out = []
    for i in range(n):
        a = (i * 2.399 + seed) % 6.283
        sp = 1.6 + 0.5 * ((i * 7 + seed) % 3)
        x = origin[0] + math.cos(a) * sp * min(tp, 0.35) + 0.25 * math.sin(tp * 6 + i)
        z = origin[2] + math.sin(a) * sp * min(tp, 0.35) * 0.6
        y = origin[1] + 1.2 * min(tp, 0.3) - 1.1 * max(0.0, tp - 0.3)
        rot = (i * 40 + tp * 260, 30 * math.sin(tp * 7 + i), 50 * math.sin(tp * 5 + i * 2))
        out.append({'kind': 'box', 'size': (0.34, 0.04, 0.16), 'pos': (x, y, z), 'rot': rot,
                    'color': (250, 250, 252), 'cast': False, 'alpha': _cl(1.6 - tp * 1.1)})
    return out


_GL = {}


def _gold_layer(i):
    """one of the two golden cloud layers (cached; cheaper than both when only one is in view)."""
    if i not in _GL:
        L = S.STANDARD_WORLD['cloud_layers_gold'][i]
        _GL[i] = Wd.nocast(S.cloud_layer(L['y'], L['seed'], L['area'], L['n'], tint=L['tint'], size=L['size']))
    return _GL[i]


# ================================================================= S09
S09_0 = CUT['S09'][0]
S09_BLIMP_END = CUE['s09_b3'] + 0.10          # blimp setup held 0.1 s into b3 so the hidden kid is >= 1.2 s
MILO_B1_X, MILO_B1_Z = 3.6, 1.0


def _milo_kevin_front(pose, t, **kw):
    """Kevin's head out of Milo's pack, seen from the front over his right shoulder, chewing gravel."""
    k = dict(face='front', offset=(0.6, 0.2, 0.25), lean=42, head_yaw=10, chew=t / 1.2, rock='gravel',
             blink=_blink(t, 3.3, 1.1))
    k.update(kw)
    return _kevin_pack('milo_pack', pose, **k)


def _s09_b1(g):
    t = g - S09_0
    y = 8.0 + 4.2 * t + 0.35 * t * t
    base = {'pos': (MILO_B1_X, y, MILO_B1_Z), 'yaw': 18, 'face': 'happy',
            'blink': _blink(t, 2.7, 0.9), 'look': (0.15, 0.1)}
    p = A.float_idle(base, t)
    sw = math.sin(t * 2.4)
    p['arm_l'] = (35 + 8 * sw, 62)
    p['arm_r'] = (35 - 8 * sw, 62)
    p['leg_l'] = (10 + 6 * sw, 6)
    p['leg_r'] = (-6 - 6 * sw, 6)
    p['head_pitch'] = -4
    items = list(T.town_items(time='day')) + Wd.town_sky(mansion=False, layers=(0, 1))
    items += A.avatar_items('milo_pack', p) + _milo_kevin_front(p, t)
    items.append(blob_shadow((MILO_B1_X, 0.03, MILO_B1_Z), 1.6, 0.22))
    cy = y - 0.35 * t
    cam = _cam((MILO_B1_X + 6.5, cy + 7.5, MILO_B1_Z + 17.5), (MILO_B1_X + 0.6, cy + 4.0, MILO_B1_Z), 44 - 3.5 * _sm(t / 2.0))
    fx, fy, _ = project(cam, (MILO_B1_X, y, MILO_B1_Z))
    ov = [{'kind': 'fx', 'name': 'speed', 'xy': (520, 1000), 't': t, 'dir': 'down', 'strength': 0.3 * (1 - _sm(t / 1.2))},
          {'kind': 'fx', 'name': 'lift', 'xy': (fx, fy + 30), 't': t, 'w': 240, 'strength': 0.4}]
    fr = {'cam': cam, 'items': items, **look('day', center=(MILO_B1_X, 0, MILO_B1_Z), radius=45), 'overlay': ov}
    fr['_dbg'] = {'milo_face': _face_box(cam, 'milo_pack', p), 'milo_body': _body_box(cam, 'milo_pack', p)}
    return fr


# --- seagulls
GULL_M = (0.0, 28.0, 0.0)                     # Milo's feet in the gull setup


def _gull_path(a, b, tc, tw, t, far=None, t_in=1.0):
    """gull flying a -> b, crossing the midpoint at tc, taking tw seconds end to end; -> pose or None.
    far: optional start point; the gull glides far -> a during the t_in seconds before reaching a."""
    u = (t - tc) / tw + 0.5
    if far is not None and u < 0:
        k = 1 + (t - tc + 0.5 * tw) / t_in
        if k < 0:
            return None
        k = _sm(k) * 0.3 + k * 0.7
        pos = _lerp(far, a, k)
        d = _sub(a, far)
        yaw = math.degrees(math.atan2(d[0], d[2]))
        return {'pos': pos, 'yaw': yaw, 'pitch': 10, 'roll': 15 * math.sin(t * 3), 'flap': t * 2.4,
                'angry': True, 'scale': 1.0}
    if u < -0.05 or u > 1.05:
        return None
    pos = _lerp(a, b, u)
    d = _sub(b, a)
    yaw = math.degrees(math.atan2(d[0], d[2]))
    pitch = math.degrees(math.atan2(-d[1], math.hypot(d[0], d[2])))
    return {'pos': pos, 'yaw': yaw, 'pitch': pitch, 'roll': 10 * math.sin(t * 9), 'flap': t * 3.2,
            'angry': True, 'scale': 1.0}


def _s09_gulls(g):
    t = g - CUE['s09_b2']
    tq = g - CUE['s09_squawk']
    y = GULL_M[1] + 0.9 * t
    mp = (GULL_M[0], y, GULL_M[2])
    duck = _back(_cl((tq + 0.14) / 0.14)) * (1 - 0.6 * _sm((tq - 0.45) / 0.3))
    face = 'happy' if tq < -0.45 else ('shocked' if tq < -0.12 else ('panic' if tq < 0.5 else 'nervous_smile'))
    base = {'pos': mp, 'yaw': 14, 'face': face, 'blink': _blink(t, 2.9, 0.3),
            'look': _lerp((0.0, 0.1), (-0.7, 0.7), _sm((tq + 0.6) / 0.25)) if tq < 0 else (0.5, 0.5),
            'sweat': 2 if tq > -0.1 else 0}
    p = A.float_idle(base, t)
    p['roll'] = p.get('roll', 0) + 25 * duck
    p['bend'] = 22 * duck
    p['lift'] = p.get('lift', 0) - 0.7 * duck
    p['head_pitch'] = 18 * duck - 6 * (1 - duck)
    p['arm_l'] = _lerp((25, 40), (165, -25), duck)
    p['arm_r'] = _lerp((25, 40), (160, -20), duck)
    items = list(T.town_items(time='day')) + Wd.town_sky(mansion=True, layers=(0, 1, 2))
    items += A.avatar_items('milo_pack', p) + _milo_kevin_front(p, t)
    items.append(blob_shadow((mp[0], 0.03, mp[2]), 2.2, 0.15))
    hc = A.head_center('milo_pack', p)
    # two angry gulls diving across, just over his ducked head
    tc1 = CUE['s09_squawk']
    g1 = _gull_path((-11.0, 38.5, 1.2), (10.0, 29.0, 1.6), 0.0, 0.62, g - tc1, far=(-16.0, 44.0, -40.0), t_in=0.9)
    g2 = _gull_path((11.0, 37.5, -1.0), (-10.0, 30.5, 0.0), 0.0, 0.66, g - (tc1 + 0.2), far=(14.0, 46.0, -44.0), t_in=1.1)
    for gp in (g1, g2):
        if gp:
            items += C.seagull_items(gp)
    items += _feathers(_add(hc, (0.0, 1.4, 1.8)), tq - 0.02, 7, 1)
    items += _feathers(_add(hc, (0.6, 1.0, 1.2)), tq - 0.22, 5, 3)
    cam = _cam((2.6, y + 4.6, 14.5), (0.0, y + 4.5, 0.0), 42)
    cam['fov'] *= _punch(tq, 0.16)
    cam = _cam_shake(cam, _shake(tq, 0.18, 0.3))
    ov = []
    fr = {'cam': cam, 'items': items, **look('day', center=(mp[0], 0, mp[2]), radius=45), 'overlay': ov}
    fr['_dbg'] = {'milo_face': _face_box(cam, 'milo_pack', p)}
    return fr


# --- storm
STORM = W['storm']                            # cloud base centre (-25, 60, -10); bolt tip ~14 below


def _s09_storm(g):
    t = g - CUE['s09_thunder']
    tz = g - CUE['s09_thunder_sfx']
    u = max(0.0, t - 0.25)
    x = -27.4 + 4.9 * _sm(t / 0.39) + 2.0 * max(0.0, t - 0.39) + 14.0 * max(0.0, t - 0.39) ** 1.4
    my = 44.2 + 0.6 * math.sin(t * 5) + 2.6 * _sm(max(0.0, t - 0.25) / 0.4)
    mz = STORM[2] + 1.2
    zip_k = _sm(u / 0.2)
    base = {'pos': (x, my, mz), 'yaw': 55, 'face': 'panic', 'sweat': 2, 'look': (-0.6, 0.6) if t < 0.2 else (-0.8, 0.2),
            'blink': 0.0}
    p = A.run(base, t * 1.6, speed=2.6)
    p['bend'] = 10 + 25 * zip_k
    p['roll'] = -12 * zip_k
    p['arm_l'] = _lerp(p['arm_l'], (-60, 20), zip_k)
    p['arm_r'] = _lerp(p['arm_r'], (-60, 20), zip_k)
    p['head_pitch'] = -14
    zap = 0.0
    if 0 <= tz < 0.5:
        zap = 1.0 if (tz < 0.12 or 0.2 < tz < 0.32) else 0.35
    items = S.storm_cloud_items(STORM, t=g, zap=zap) + Wd.town_sky(mansion=False, layers=(1, 2))
    items += list(T.town_items(time='day'))
    items += A.avatar_items('milo_pack', p) + _milo_kevin_front(p, t)
    items.append(blob_shadow((x, 0.03, mz), 2.0, 0.12))
    # speed streaks behind him once he zips
    if zip_k > 0.05:
        hc = A.head_center('milo_pack', p)
        for dy, w in ((-1.0, 0.5), (-2.6, 0.45), (-4.0, 0.4)):
            a = _add(hc, (-6.0 * zip_k - 2.0, dy, -0.3))
            b = _add(hc, (-1.2, dy, -0.3))
            items += P.trail(a, b, w, (255, 255, 255), alpha=0.8 * zip_k)
    cx = _lerp(-26.0, -23.4, _sm(t / 0.39)) + 0.8 * max(0.0, x - (-22.5)) * _sm((t - 0.39) / 0.25)
    cam = _cam((cx + 1.0, 46.0, STORM[2] + 16.0), (cx - 0.4, 51.8, STORM[2]), 56)
    cam = _cam_shake(cam, _shake(tz, 0.35, 0.4))
    ov = []
    if tz >= 0:
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 960), 't': tz, 'color': 'white', 'alpha': 0.55})
        if tz > 0.18:
            ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 960), 't': tz - 0.2, 'color': 'white',
                       'alpha': 0.35})
    if zip_k > 0.3:
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': (520, 1000), 't': t, 'dir': 'radial', 'strength': 0.5})
    lk = look('day', center=(x, 0, mz), radius=50)
    lk['post'] = dict(lk['post'], grade=(205, 210, 228))
    fr = {'cam': cam, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'milo_face': _face_box(cam, 'milo_pack', p), 'milo_x': round(x, 2)}
    return fr


# --- blimp raid + hidden Toothbrush Kid
BLIMP_LM = S.BLIMP(W['blimp'], 0)
BL_HATCH = BLIMP_LM['hatch']
BL_MILO = _add(BLIMP_LM['grab_stand'], (1.2, 0.3, 1.2))


def _blimp_cam(t):
    """3/4 from the nose side, below: the envelope fills the upper right, the far upper-left is clear sky."""
    d = (24.0, -15.0, 27.0)
    n = math.sqrt(sum(v * v for v in d))
    d = _mul(d, 1.0 / n)
    tgt = _add(BL_HATCH, (3.0, 0.6, 3.0))
    dist = 35.0 - 2.0 * _sm(t / 1.3)
    return _cam(_add(tgt, _mul(d, dist)), tgt, 50)


def _blimp_milo_pos(t, tc):
    """at the hatch until the grab, then he swings round and floats toward camera with his loot."""
    d = (24.0, -15.0, 27.0)
    n = math.sqrt(sum(v * v for v in d))
    d = _mul(d, 1.0 / n)
    k = _eo(_cl(tc / 0.55))
    return _add(_add(BL_MILO, _mul(d, 14.5 * k)), (0, 0.15 * math.sin(t * 3.0) + 1.6 * k, 0))


# The kid's world position is solved once from the setup's middle camera: he lands at ~x 225, y 330 px and
# ~95 px tall; he drifts slowly (+0.35 u/s) for the whole setup.
_KID_PX = (225.0, 335.0)
_KID_DIST = 100.0
KID_BLIMP = S.unproject(_blimp_cam(0.6), _KID_PX[0], _KID_PX[1], _KID_DIST)


def _kid_pose(t):
    pos = _add(KID_BLIMP, (0.35 * t, -2.6 + 0.12 * math.sin(t * 1.7), 0.0))
    p = A.float_idle({'pos': pos, 'yaw': 30, 'face': 'bored', 'arm_r': (40, -25),
                      'prop_r': {'name': 'toothbrush', 'rot': (0, 60, 0)}}, t + 2.0)
    p['arm_r'] = (40, -25)
    return p


def _kid_items(t):
    p = _kid_pose(t)
    items = A.avatar_items('tbkid', p)
    items += P.prop('nest', pos=A.head_top('tbkid', p), rot=(30, 0, 0))
    return items, p


def kid_pixel_box(g):
    """public helper for checks: pixel box (x0, y0, x1, y1) and height of the hidden kid at global time g."""
    t = g - CUE['s09_blimp']
    cam = _blimp_cam(t)
    p = _kid_pose(t)
    ht = project(cam, _add(A.head_top('tbkid', p), (0, 0.45, 0)))
    fl = project(cam, tuple(A.foot_matrix('tbkid', p, 'l')[:3, 3]))
    fr_ = project(cam, tuple(A.foot_matrix('tbkid', p, 'r')[:3, 3]))
    hl = project(cam, tuple(A.hand_matrix('tbkid', p, 'l')[:3, 3]))
    hr = project(cam, tuple(A.hand_matrix('tbkid', p, 'r')[:3, 3]))
    xs = [ht[0], fl[0], fr_[0], hl[0], hr[0]]
    ys = [ht[1], fl[1], fr_[1], hl[1], hr[1]]
    x0, x1 = min(xs) - 8, max(xs) + 8
    y0, y1 = min(ys), max(ys) + 4
    return (round(x0), round(y0), round(x1), round(y1)), round(y1 - y0)


def _cash_stack_items(p, k, t):
    """cash stacks piled in his hugging arms; k = 0..1 pop-in."""
    if k <= 0:
        return []
    hp = A.hug_point('milo_pack', p, size=1.4)
    yaw = p['yaw']
    out = []
    offs = [(-0.5, -0.75, 0.1, 0), (0.55, -0.7, 0.1, 12), (0.0, -0.25, 0.2, -8)]
    for i, (dx, dy, dz, r) in enumerate(offs):
        kk = _back(_cl(k * 4 - i * 0.7))
        if kk <= 0.01:
            continue
        c = math.cos(math.radians(yaw))
        s = math.sin(math.radians(yaw))
        pos = (hp[0] + dx * c + dz * s, hp[1] + dy, hp[2] - dx * s + dz * c)
        out += P.prop('cash', pos=pos, rot=(yaw + r, 0, 0), scale=1.05 * kk)
    return out


def _s09_blimp(g):
    t = g - CUE['s09_blimp']
    tc = g - CUE['s09_cash']
    turn = _back(_cl((tc + 0.06) / 0.2))
    yaw = _lerp(-150.0, 30.0, turn)
    base = {'pos': _blimp_milo_pos(t, tc), 'yaw': yaw,
            'face': 'determined' if tc < -0.05 else 'smile_big', 'blink': _blink(t, 3.1, 2.0)}
    p = A.float_idle(base, t)
    if tc < -0.05:
        reach = math.sin(_cl(t / 0.5) * math.pi * 2.0) * 10
        p['arm_l'] = (100 + reach, 6)
        p['arm_r'] = (95 - reach, 6)
        p['bend'] = 18
    else:
        p = A.hug_front(p)
        p['bend'] = 6 * (1 - turn) - 3
        p['head_pitch'] = -6
        p['look'] = (0.2, 0.0)
    items = S.blimp_items(W['blimp'], 0, t=g, hatch=1.0) + Wd.town_sky(mansion=False, layers=(1, 2))
    items += A.avatar_items('milo_pack', p) + _milo_kevin_front(p, t)
    if tc < -0.05:
        items += P.prop('cash', m=A.hand_matrix('milo_pack', p, 'r'), rot=(0, 90, 0))
    items += _cash_stack_items(p, _cl(tc / 0.25), t)
    # a couple of bills fluttering away after the grab
    for i, (vx, vy, sp) in enumerate(((-3.4, 1.6, 0.0), (3.0, 1.0, 0.12), (-2.0, -1.6, 0.2))):
        u = tc - sp
        if u > 0:
            hp = A.hug_point('milo_pack', p, size=1.4)
            pos = (hp[0] + vx * u + 0.3 * math.sin(u * 7 + i), hp[1] + 1.4 + vy * u - 0.9 * u * u,
                   hp[2] + 0.4 + 0.5 * u)
            items += P.prop('cash', pos=pos, rot=(u * 300 + i * 50, 40 * math.sin(u * 9 + i), u * 200),
                            scale=0.75)
    kid, kp = _kid_items(t)
    items += kid
    cam = _blimp_cam(t)
    cam['fov'] *= _punch(tc, 0.12)
    ov = []
    if tc >= 0:
        hp = project(cam, A.hug_point('milo_pack', p, size=1.4))
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': (hp[0] + 150, hp[1] + 40), 't': tc, 'size': 120})
    fr = {'cam': cam, 'items': items, **look('day', center=BL_MILO, radius=40, shadows=None), 'overlay': ov}
    fr['_dbg'] = {'milo_face': _face_box(cam, 'milo_pack', p), 'kid_box': kid_pixel_box(g)}
    return fr


# --- Kevin close-up from behind Milo's shoulder
K_MILO = (12.0, 64.0, -6.0)


def _s09_kevin(g):
    t = g - CUE['s09_b3']
    tk = g - CUE['s09_crunch']
    p = A.float_idle({'pos': _add(K_MILO, (0, 0.6 * t, 0)), 'yaw': 180, 'face': 'happy'}, t)
    p['arm_l'] = (30, 50)
    p['arm_r'] = (30, 50)
    # chew phase aligned so a full closing lands on the crunch; jaw wide just before it
    ph = (g - CUE['s09_crunch']) / 0.75
    jaw_open = 0.75 * _sm((tk + 0.35) / 0.25) * (1 - _sm(tk / 0.06)) if tk < 0.06 else 0.0
    kw = dict(chew=ph, rock='gravel', jaw=jaw_open, blink=_blink(t, 3.0, 0.4), head_pitch=-6)
    M = A.pack_top('milo_pack', p)
    items = A.avatar_items('milo_pack', p) + C.turtle_in_pack(M, **kw)
    items += S.blimp_items(W['blimp'], 0, t=g, hatch=1.0) + Wd.town_sky(mansion=False, layers=(1, 2))
    mouth = C.turtle_in_pack_mouth(M, **kw)
    # gravel crumbs: a steady trickle + a burst on the crunch
    for i in range(10):
        per = 0.55
        u = ((t + i * per / 10 * 3.1) % per) * 2.2
        a = i * 2.399
        pos = (mouth[0] + math.cos(a) * 0.25 * u, mouth[1] - 0.1 - 4.9 * u * u * 0.4,
               mouth[2] + math.sin(a) * 0.18 * u - 0.1)
        items += P.prop('pebble', pos=pos, rot=(i * 47 + t * 200, i * 31, 0), scale=0.45 + 0.1 * (i % 3))
    if tk > 0:
        for i in range(9):
            a = i * 2.399 + 0.5
            sp = 1.2 + 0.4 * (i % 3)
            pos = (mouth[0] + math.cos(a) * sp * tk, mouth[1] + 1.0 * tk - 6.0 * tk * tk,
                   mouth[2] - abs(math.sin(a)) * sp * tk * 0.7)
            items += P.prop('pebble', pos=pos, rot=(i * 60 + tk * 400, i * 20, 0), scale=0.5)
    H = C.turtle_in_pack_head(M, **kw)
    cam = _cam(_add(H, (1.6, 1.5, 4.4)), _add(H, (-0.05, 0.05, 0.0)), 42)
    cam['pos'] = _add(cam['pos'], (0.0, 0.0, -0.3 * t))
    cam['fov'] *= _punch(tk, 0.15)
    lk = look('day', center=K_MILO, radius=20, shadows=None)
    fr = {'cam': cam, 'items': items, **lk, 'overlay': []}
    hp = project(cam, _add(H, (0, 0.45, 0)))
    hb = project(cam, _add(H, (0, -0.45, 0)))
    fr['_dbg'] = {'kevin_head': (round(project(cam, H)[0]), round(project(cam, H)[1]), round(abs(hp[1] - hb[1])))}
    return fr


def s09(t, g):
    if g < CUE['s09_b2']:
        return _s09_b1(g)
    if g < CUE['s09_thunder']:
        return _s09_gulls(g)
    if g < CUE['s09_blimp']:
        return _s09_storm(g)
    if g < S09_BLIMP_END:
        return _s09_blimp(g)
    return _s09_kevin(g)



# ================================================================= S10
S10_0 = CUT['S10'][0]
S10_REACT = CUT['S10'][1] - 0.70              # last 0.7 s: reaction cut to three crowd faces
CROWD10 = [  # (style, x, z, yaw, pupils dx)
    ('town3', -2.7, 5.0, 14, 0.15),
    ('town1', -1.35, 2.6, 8, 0.0),
    ('milo_pack', 0.0, 5.6, 0, 0.0),
    ('town7', 1.4, 2.6, -8, -0.1),
    ('town5', 2.7, 5.0, -14, -0.15),
]


def _night_gold(g):
    return _sm((g - CUE['s10_shimmer'] - 0.25) / 1.5)


def _crowd10_pose(style, x, z, yaw, dx, t, k, i):
    face = 'neutral' if k < 0.35 else ('stunned' if k < 0.8 else 'shocked')
    pitch_up = -22 * _sm((t - 0.1 - 0.12 * i) / 0.45)
    p = {'pos': (x, 0.0, z), 'yaw': yaw, 'face': face, 'head_pitch': pitch_up, 'look': (dx, 0.85),
         'blink': _blink(t, 2.8 + 0.3 * i, 0.5 * i), 'arm_l': (4, 8), 'arm_r': (4, 8), 'bend': -4,
         'lift': 0.04 * math.sin(t * 2.0 + i)}
    if style == 'town1':
        p = A.point_up(p, _back(_cl((t - 0.9) / 0.25)))
    if style == 'milo_pack':
        p['arm_l'] = (4, 8)
    return p


def _s10_b1(g):
    t = g - S10_0
    k = _night_gold(g)
    lk = blend(look('night', center=(0, 0, 8), radius=26), look('gold', center=(0, 0, 8), radius=26), k)
    items = list(T.town_items(time='night' if k < 0.5 else 'gold'))
    items += Wd.town_sky(mansion=False, layers=(0, 1)) if k < 0.5 else list(Wd.gold_sky_layers())
    poses = []
    for i, (st, x, z, yaw, dx) in enumerate(CROWD10):
        p = _crowd10_pose(st, x, z, yaw, dx, t, k, i)
        poses.append((st, p))
        items += A.avatar_items(st, p)
        if st == 'milo_pack':
            items += _milo_kevin_front(p, t, head_pitch=-10)
    cam = _cam((0.3, 6.4 - 0.2 * t, 20.0 - 1.0 * t), (0.0, 7.2, 4.0), 56)
    ov = []
    if k > 0.05:
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': (300, 300), 't': t, 'size': 160, 'alpha': k})
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': (820, 380), 't': t + 0.4, 'size': 130, 'alpha': k})
    if k > 0.6:
        ov.append({'kind': 'fx', 'name': 'vignette_gold', 'xy': (540, 960), 't': t, 'strength': 0.5 * (k - 0.6) / 0.4})
    fr = {'cam': cam, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {st: _face_box(cam, st, p) for st, p in poses}
    return fr


ISL = S.ISLAND(W['island'])
VAULT = ISL['vault_spot']


def _space_gold_sky(k_space=0.55, stars=0.75):
    """gold at and below the horizon fading quickly into starry black overhead (edge of space)."""
    sky = dict(S.SKY_GOLD)
    sky['top'] = _lerp((40, 20, 80), S.SKY_SPACE['top'], k_space)
    sky['horizon'] = _lerp((236, 120, 120), (150, 64, 160), k_space)
    sky['bottom'] = (255, 184, 80)
    sky['stars'] = stars
    return sky


def _island_set(t, ray_strength=1.0, halo=False, vault_k=1.0):
    items = S.island_items(W['island'], rays=True, t=t, ray_strength=ray_strength)
    if halo:
        items += S.island_halo(W['island'], alpha=0.32)
    items += P.prop('vault', pos=VAULT, rot=(0, 0, 0), rays=True, t=t, scale=vault_k)
    return items


_BC = []


def _below_clouds():
    """a few big gold clouds drifting below/in front of the island (S10 b2 hero view)."""
    if not _BC:
        for i, (p, sz) in enumerate((((-34, 372, 30), 3.2), ((30, 366, 22), 3.6), ((-8, 352, 50), 3.0),
                                     ((44, 378, -20), 2.6), ((-50, 380, -30), 2.8))):
            _BC.extend(Wd.nocast(S.cloud(p, size=sz, seed=20 + i, tint=(255, 200, 120))))
    return _BC


def _s10_b2(g):
    t = g - CUE['s10_b2']
    th = g - CUE['s10_horn']
    tch = g - CUE['s10_choir']
    dur = CUE['s10_b3'] - CUE['s10_b2']
    u = _sm(t / dur)
    # far hero view, a few degrees above the island's surface plane, slow zoom in (vault cheated x1.6)
    D = 100.0 - 24.0 * u
    el = math.radians(5.0)
    cam = _cam((0.0, 400.0 + D * math.sin(el), VAULT[2] + D * math.cos(el)), (0.0, 404.6 + 0.6 * u, VAULT[2]), 30)
    cam['fov'] *= _punch(th, 0.14, 0.14)
    cam = _cam_shake(cam, _shake(th, 0.5, 0.45, 18))
    items = S.island_items(W['island'], rays=True, t=g, ray_strength=2.5) + S.island_halo(W['island'], alpha=0.16)
    items += P.prop('vault', pos=VAULT, rays=True, t=g, scale=1.6) + list(Wd.gold_sky_layers())
    items += _below_clouds()
    items += P.sparkle(_add(VAULT, (-1.2, 3.6, 1.9)), 2.2, t)
    items += P.sparkle(_add(VAULT, (1.4, 2.4, 1.9)), 1.6, t + 0.45)
    if tch > 0:
        items += P.burst(_add(VAULT, (0, 2.0, 0)), tch % 1.2, 20, (255, 226, 120), 7.0)
    lk = look('gold', center=W['island'], radius=30)
    lk['sky'] = {'top': (6, 6, 30), 'horizon': (70, 34, 110), 'bottom': (255, 176, 70), 'stars': 1.0,
                 'twinkle_t': t, 'glow': {'dir': (0, -0.2, -1), 'color': (255, 170, 80), 'size': 14, 'strength': 0.45}}
    lk['post'] = dict(lk['post'], bloom=0.35)
    lk.pop('fog', None)
    ov = [{'kind': 'fx', 'name': 'vignette_gold', 'xy': (540, 960), 't': max(th, 0), 'strength': 0.55 * _cl(th / 0.3)}]
    if 0 <= th < 0.5:
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 960), 't': th, 'color': 'gold', 'alpha': 0.35})
    fr = {'cam': cam, 'items': items, **lk, 'overlay': ov}
    vl = project(cam, _add(VAULT, (-1.76, 1.9, 1.76)))
    vr = project(cam, _add(VAULT, (1.76, 1.9, 1.76)))
    isl = [round(project(cam, p)[1]) for p in ((0, 400, 13), (0, 396, 8), (0, 400, -16))]
    fr['_dbg'] = {'vault_w': round(vr[0] - vl[0]), 'vault_y': round(vl[1]), 'island_y': isl}
    return fr


def _s10_b3(g):
    t = g - CUE['s10_b3']
    tc = g - CUE['s10_chaching']
    dur = S10_REACT - CUE['s10_b3']
    u = _eo(t / dur)
    cam = _cam(_lerp((0.0, 403.6, 15.5), (0.0, 403.4, 13.2), u), _add(VAULT, (0, 1.75, 0)), 44)
    cam['fov'] *= _punch(tc, 0.12)
    items = _island_set(g, ray_strength=0.7) + list(Wd.gold_sky_layers())
    lk = look('gold', center=W['island'], radius=24)
    lk['sky'] = _space_gold_sky(1.0, 0.9)
    lk['post'] = dict(lk['post'], bloom=0.3)
    lk.pop('fog', None)
    ov = [{'kind': 'fx', 'name': 'vignette_gold', 'xy': (540, 960), 't': t, 'strength': 0.35}]
    vb = project(cam, VAULT)
    if tc >= 0:
        ov.append({'kind': 'label', 'xy': (530, 1450), 't': tc, 'title': 'MYTHIC CLOUD VAULT',
                   'value': '$10,000,000,000'})
        vtl = project(cam, _add(VAULT, (-1.1, 2.4, 1.1)))
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': (vtl[0], vtl[1]), 't': tc, 'size': 200})
    fr = {'cam': cam, 'items': items, **lk, 'overlay': ov}
    vt = project(cam, _add(VAULT, (0, 2.4, 0)))
    fr['_dbg'] = {'vault_top_px': (round(vt[0]), round(vt[1])), 'vault_base_px': (round(vb[0]), round(vb[1]))}
    return fr


REACT10 = [('town6', -1.6, -0.3, 16), ('milo_pack', 0.0, 0.6, 0), ('town2', 1.6, -0.3, -16)]


def _s10_react(g):
    t = g - S10_REACT
    items = list(T.town_items(time='gold'))
    poses = []
    for i, (st, x, z, yaw) in enumerate(REACT10):
        jaw = _back(_cl((t - 0.04 * i) / 0.16))
        p = {'pos': (x, 0.0, 7.0 + z), 'yaw': yaw, 'face': 'shocked', 'head_pitch': -16 - 4 * jaw,
             'look': (0.0, 0.8), 'arm_l': (4, 8), 'arm_r': (4, 8), 'lift': 0.12 * jaw, 'bend': -6 * jaw}
        if st == 'town6':
            p['arm_l'] = (150 * jaw, -30)
        if st == 'town2':
            p['arm_r'] = (140 * jaw, -35)
        items += A.avatar_items(st, p)
        poses.append((st, p))
        if st == 'milo_pack':
            items += _milo_kevin_front(p, t, head_pitch=-10)
    cam = _cam((0.0, 3.4, 19.5 - 0.5 * t), (0.0, 5.3, 7.0), 36)
    lk = look('gold', center=(0, 0, 7), radius=18)
    ov = []
    fr = {'cam': cam, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {st: _face_box(cam, st, p) for st, p in poses}
    return fr


def s10(t, g):
    if g < CUE['s10_b2']:
        return _s10_b1(g)
    if g < CUE['s10_b3']:
        return _s10_b2(g)
    if g < S10_REACT:
        return _s10_b3(g)
    return _s10_react(g)


# ================================================================= S11
S11_0 = CUT['S11'][0]
LAUNCH = CUE['s11_launches']
CROWD11_STYLES = ['town1', 'town2', 'town3', 'town4', 'town5', 'town6', 'town7', 'town8', 'town2', 'town4', 'grandma',
                  'town3']
CROWD11_SPOTS = [(x + (1.5 if r % 2 else 0.0), 0.0, z) for r, z in enumerate((1.6, 4.6, 7.6, 10.6))
                 for x in (-3.4, 0.0, 3.4)][::-1]   # 4 staggered rows of 3, front row first
CROWD11_ORDER = [5, 1, 9, 3, 7, 0, 10, 2, 6, 11, 4, 8]     # launch order (index into spots)
ROPE11 = {11: 2}                                       # spot index -> mailbox index (anchor ropes)


def _crowd11(i, g):
    st = CROWD11_STYLES[i]
    x, y0, z = CROWD11_SPOTS[i]
    t = g - S11_0
    yaw = 8 * math.sin(i * 1.7) + (-1) ** i * 6
    order = CROWD11_ORDER.index(i)
    tl = g - (LAUNCH + 0.065 * order)
    tk = 0.05 + 0.06 * ((i * 5) % 7)                            # kick-off time (s into shot)
    mouth = 0.35 + 0.45 * abs(math.sin((t + i * 0.37) * 11))
    p = {'pos': (x, 0.0, z), 'yaw': yaw, 'face': 'yell' if i % 3 else 'talk', 'mouth': mouth,
         'blink': 0.0, 'boots': 'iron' if t < tk + 0.25 else None, 'glow': 0.0}
    if st == 'grandma':
        p['boots'] = None
        p = A.wave(p, t, 'r', 2.6)
    elif tl < -0.1:
        p = A.kick_boots(p, t - tk + 0.12 * i, speed=2.4)
        p['arm_l'] = (150, 25) if i % 2 else p['arm_l']
    if tl >= -0.1:
        k = _cl((tl + 0.1) / 0.1)
        if tl < 0:
            p['squash'] = 1.0 - 0.14 * k          # anticipation crouch
            p['arm_l'] = (-30, 20)
            p['arm_r'] = (-30, 20)
        else:
            p = A.rocket_up(p, tl)
            p['squash'] = 1.0 + 0.08 * math.exp(-tl * 10)
            p['lift'] = 1.5 * tl + 26.0 * tl * tl
            p['face'] = 'laugh' if i % 2 else 'yell'
            p['glow'] = 0.5
    return st, p, tl, tk


def _s11_b1(g):
    t = g - S11_0
    items = list(T.town_items(time='gold')) + list(_gold_layer(0))
    ov = []
    tilt = _sm((g - LAUNCH - 0.15) / 0.8)
    cam = _cam((1.2, 10.5 - 0.3 * t + 1.0 * tilt, 23.5 - 0.6 * t), (0.6, 2.6 + 13.0 * tilt, 4.5), 52)
    dbg = {}
    for i in range(12):
        st, p, tl, tk = _crowd11(i, g)
        items += A.avatar_items(st, p)
        x, _, z = CROWD11_SPOTS[i]
        lift = p.get('lift', 0.0)
        items.append(blob_shadow((x, 0.02, z), 1.2 * max(0.3, 1 - lift / 20), 0.25 * max(0.2, 1 - lift / 20)))
        if tl > 0:
            feet = (x, lift - 0.2, z)
            items += P.trail(_add(feet, (0, -min(9.0, 4 + 14 * tl), 0)), feet, 0.9, (255, 255, 255))
        # loose iron boots tumbling away after the kick
        if st != 'grandma':
            tb = t - (tk + 0.25)
            if 0 <= tb < 1.6:
                for side, sx in (('l', -1), ('r', 1)):
                    vx = sx * (2.5 + (i % 3)) + 0.6 * math.sin(i)
                    vz = 3.0 + (i % 2) * 1.5
                    bp = (x + sx * 0.5 + vx * tb, max(0.0, 0.3 + 6.0 * tb - 14.0 * tb * tb), z + vz * tb)
                    items += P.prop('iron_boot', pos=bp, rot=(i * 40 + sx * 30, tb * 600 * sx, tb * 300),
                                    scale=0.9)
        dbg[f'{st}{i}'] = _face_box(cam, st, p)
    # anchor ropes: untied at ~0.45 s, the free end drops to the ground
    for si, mi in ROPE11.items():
        ring = T.TOWN['rings'][mi]
        x, _, z = CROWD11_SPOTS[si]
        td = t - 0.45
        if td < 0:
            st, p, _, _ = _crowd11(si, g)
            end = A.ring_point(st, p, 'l') if p.get('boots') else (x - 0.5, 0.6, z)
            items += P.rope(ring, end, sag=0.25)
        else:
            k = _eo(td / 0.35)
            end = _lerp((x - 0.5, 0.6, z), _lerp(ring, (x, 0, z), 0.55), k)
            end = (end[0], max(0.08, end[1] * (1 - k)), end[2])
            items += P.rope(ring, end, sag=0.4 * (1 - k), floor=0.06)
    if g >= LAUNCH:
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': (540, 1000), 't': g - LAUNCH, 'dir': 'up',
                   'strength': 0.8})
    fr = {'cam': cam, 'items': items, **look('gold', center=(0, 0, 7), radius=26), 'overlay': ov}
    fr['_dbg'] = dbg
    return fr


V11 = (1.0, 0.0, 9.0)            # Vince's flight line x, z (y animated)


def _vince11_y(tv):
    """height on the race line; tv = seconds since the whoosh cue (he crosses the lens on it)."""
    if tv < 0:
        return 62.5 + 45.0 * tv                       # coming up fast from below
    if tv < 0.55:
        return 62.5 + 1.0 * _eo(tv / 0.3) + 0.6 * tv  # brakes: a smug beat right in front of camera
    u = tv - 0.55
    return 63.83 + 8 * u + 90.0 * u * u


def _s11_b2(g):
    t = g - CUE['s11_b2']
    tv = g - CUE['s11_vince']
    vy = _vince11_y(tv)
    vpos = (V11[0], vy, V11[2])
    p = {'pos': vpos, 'yaw': -8, 'pitch': 14, 'face': 'smug', 'glow': 0.6, 'look': (0.0, -0.5),
         'blink': 0.0, 'head_pitch': 14}
    p = A.rocket_up(p, t)
    p['pitch'] = 12
    if 0.0 <= tv < 0.6:
        p['arm_l'] = (35, 35)          # loose cocky arm while braking
    items = A.avatar_items('vince', p)
    feet = _add(vpos, (0, -0.3, 0))
    items += P.trail(_add(feet, (0, -16, 0)), feet, 1.6, (255, 205, 70))
    items.append(P.glow(_add(vpos, (0, 2.6, 0)), 4.5, (255, 210, 90), 0.6))
    # other racers far above (tiny, with white trails)
    for i, (x, z, y0, sp) in enumerate(((-9, -14, 92, 30), (7, -18, 104, 34), (-3, -24, 120, 28), (12, -10, 86, 38))):
        y = y0 + sp * t
        q = A.rocket_up({'pos': (x, y, z), 'yaw': 20 * i, 'face': 'yell'}, t + i)
        items += A.avatar_items(CROWD11_STYLES[i * 2], q)
        items += P.trail((x, y - 12, z), (x, y - 0.2, z), 0.8, (255, 255, 255))
    items += list(Wd.gold_sky_layers())
    cam = _cam((0.2, 58.5, 17.0), (0.6, 82.0, -3.0), 58)
    cam = _cam_shake(cam, _shake(tv, 0.25, 0.3))
    lk = look('gold', center=(0, 0, 0), radius=30, shadows=None)
    lk['sky'] = S.sky_for_height(110, 'gold')
    ov = []
    if tv > -0.1:
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': (540, 1000), 't': t, 'dir': 'up', 'strength': 0.9})
    fr = {'cam': cam, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'vince': _face_box(cam, 'vince', p)}
    return fr


M11 = (0.0, 36.0, 0.0)


def _s11_b3(g):
    t = g - CUE['s11_b3']
    tc = g - CUE['s11_creak']
    sag = 2.0 + 0.9 * _back(_cl(tc / 0.3), 2.5) if tc >= 0 else 2.0 + 0.05 * math.sin(t * 5)
    dip = -0.7 * math.exp(-max(tc, 0) * 4) * math.sin(max(tc, 0) * 14) if tc >= 0 else 0.0
    mpos = (M11[0], M11[1] + 0.35 * t + dip, M11[2])
    p = {'pos': mpos, 'yaw': 2, 'face': 'strain', 'sweat': 3, 'pack_sag': sag, 'head_pitch': -8, 'head_yaw': 14,
         'look': (0.3, 0.6), 'blink': 0.0}
    p = A.rocket_up(p, t * 1.3)
    p['arm_l'] = (165 + 8 * math.sin(t * 9), 20)
    p['arm_r'] = (172 + 8 * math.sin(t * 9 + 1.5), 10)
    p['leg_l'] = (-10 + 25 * math.sin(t * 7), 8)
    p['leg_r'] = (-10 - 25 * math.sin(t * 7), 8)
    items = A.avatar_items('milo_pack', p)
    M = A.pack_top('milo_pack', p)
    kw = dict(face='left', chew=t / 1.2, rock='gravel', blink=_blink(t, 2.6, 0.8), head_yaw=-20)
    items += C.turtle_in_pack(M, **kw)
    items += list(Wd.town_sky(mansion=False, layers=(1, 2)))
    items.append(blob_shadow((mpos[0], 0.03, mpos[2]), 2.0, 0.12))
    # racers zipping past upward
    for i, (tz, px, d, st) in enumerate(((0.35, 230, 15.0, 'town3'), (1.45, 860, 13.0, 'town8'),
                                        (2.2, 300, 20.0, 'town5'))):
        u = g - (CUE['s11_b3'] + tz)
        if -0.3 < u < 0.4:
            ref = S.unproject(_cam((8.2, M11[1] - 3.4, 8.8), (-0.4, M11[1] + 3.9, -1.2), 56), px, 1000, d)
            x, z = ref[0], ref[2]
            y = ref[1] - 2.5 + 55 * u
            q = A.rocket_up({'pos': (x, y, z), 'yaw': -20 + 30 * i, 'face': 'laugh', 'glow': 0.4}, u)
            items += A.avatar_items(st, q)
            items += P.trail((x, y - 14, z), (x, y - 0.2, z), 1.0, (255, 255, 255))
    cam = _cam((8.2 - 0.5 * t, mpos[1] - 3.4, 8.8 - 0.5 * t), (-0.4, mpos[1] + 3.9, -1.2), 56)
    cam['fov'] *= _punch(tc, 0.12)
    # the rest of the race, far above (the gap): tiny glowing racers placed in screen space, drifting up
    for i, (px, py, d, st) in enumerate(((240, 330, 70, 'town2'), (720, 250, 85, 'town4'), (470, 420, 95, 'town7'),
                                         (880, 380, 75, 'town1'))):
        q_ = S.unproject(cam, px + 10 * math.sin(t * 2 + i), py - 40 * t, d)
        q = A.rocket_up({'pos': q_, 'yaw': 30 * i, 'face': 'laugh', 'glow': 0.5}, t + i)
        items += A.avatar_items(st, q)
        items += P.trail(_add(q_, (0, -12, 0)), _add(q_, (0, -0.2, 0)), 1.2, (255, 255, 255))
    cam = _cam_shake(cam, _shake(tc, 0.12, 0.35))
    lk = look('gold', center=(mpos[0], 0, mpos[2]), radius=30, shadows=None)
    lk['sky'] = S.sky_for_height(140, 'gold')
    hc = A.head_center('milo_pack', p)
    ov = [{'kind': 'fx', 'name': 'sweatdrops', 'xy': project(cam, hc)[:2], 't': t % 0.7, 'size': 90, 'loop': True}]
    if tc >= 0:
        ov.append({'kind': 'fx', 'name': 'sweatdrops', 'xy': project(cam, hc)[:2], 't': tc, 'size': 130, 'n': 3})
    fr = {'cam': cam, 'items': items, **lk, 'overlay': ov}
    kh = C.turtle_in_pack_head(M, **kw)
    fr['_dbg'] = {'milo': _face_box(cam, 'milo_pack', p), 'kevin_px': tuple(round(v) for v in project(cam, kh)[:2])}
    return fr


def s11(t, g):
    if g < CUE['s11_b2']:
        return _s11_b1(g)
    if g < CUE['s11_b3']:
        return _s11_b2(g)
    return _s11_b3(g)


# ================================================================= S12
ZOOMS = ['s12_zoom1', 's12_zoom2', 's12_zoom3']
ZOOMERS = [('town4', -1.2, 20.0), ('town1', 1.7, 19.0), ('town6', -0.1, 19.5)]
Z12_Y0 = 397.7


def _s12_b1(g):
    t = g - CUT['S12'][0]
    cam = _cam((1.0 - 0.2 * t, 401.0, 36.5 - 0.5 * t), (0.0, 403.6, 0.0), 30)
    sh = (0.0, 0.0)
    items = _island_set(g, ray_strength=1.0)
    dbg = {}
    # distant racers streaking up behind the island between the hero crossings (screen-placed, far away)
    for j, (tj, px) in enumerate(((0.15, 300), (0.55, 760), (1.25, 520), (1.6, 860), (2.35, 210),
                                  (2.75, 640), (3.6, 380), (4.1, 820))):
        u = t - tj
        if 0 <= u < 0.9:
            py = 1150 - 1500 * u
            d = 230.0 + 15 * (j % 3)
            rp = S.unproject(cam, px + 30 * math.sin(j), py, d)
            q = A.rocket_up({'pos': rp, 'yaw': 40 * j, 'face': 'yell', 'glow': 0.4, 'boots': None}, u + j)
            items += A.avatar_items('town%d' % (1 + j % 8), q)
            items += P.trail(_add(rp, (0, -26, 0)), _add(rp, (0, -0.3, 0)), 2.4, (255, 255, 255))
    for i, (cue, (st, x, z)) in enumerate(zip(ZOOMS, ZOOMERS)):
        u = g - CUE[cue]
        s_ = _shake(u, 0.35, 0.3)
        sh = (sh[0] + s_[0], sh[1] + s_[1])
        if -0.3 < u < 0.3:
            y = Z12_Y0 + 55.0 * u
            if i == 2:
                q = A.wave({'pos': (x, y, z), 'yaw': 25, 'face': 'wave_smile', 'pitch': -8, 'boots': None}, u, 'r', 3.0)
                q['arm_l'] = (-20, 20)
                q['leg_l'] = (-10, 5)
                q['leg_r'] = (-20, 5)
            else:
                q = A.flail({'pos': (x, y, z), 'yaw': 20 - 30 * i, 'face': 'scream', 'pitch': -6, 'boots': None}, u * 2, 2.2)
            items += A.avatar_items(st, q)
            items += P.trail((x, y - 18, z), (x, y - 0.3, z), 1.4, (255, 255, 255))
            dbg[f'z{i + 1}'] = _face_box(cam, st, q)
    cam = _cam_shake(cam, sh)
    lk = look('space', center=W['island'], radius=26)
    ov = []
    for cue in ZOOMS:
        u = g - CUE[cue]
        if 0 <= u < 0.4:
            ov.append({'kind': 'fx', 'name': 'speed', 'xy': (540, 1000), 't': u, 'dir': 'up', 'strength': 0.9})
    fr = {'cam': cam, 'items': items, **lk, 'overlay': ov}
    vl = project(cam, _add(VAULT, (-1.1, 1.2, 1.1)))
    vr = project(cam, _add(VAULT, (1.1, 1.2, 1.1)))
    dbg['vault'] = (round(vr[0] - vl[0]), round(vl[1]), round(project(cam, (0, 400, 13))[1]))
    fr['_dbg'] = dbg
    return fr


V_LAND = (-2.75, 400.0, 1.5)     # cheated in from ISL['vince_land'] (-5.8) for a tighter two-shot (director)
M_LAND = (2.75, 400.0, 1.5)      # cheated in from ISL['milo_land'] (5.8)


def _s12_b2(g):
    t = g - CUE['s12_b2']
    tt = g - CUE['s12_thunk']
    tf = g - CUE['s12_flop']
    # Vince: lands ON the cue (impact frame = first frame of the setup), squash, then settles into arms crossed
    sq = 1.0 - 0.22 * math.exp(-tt * 9) * math.cos(tt * 22) if tt >= 0 else 1.0
    vp = {'pos': V_LAND, 'yaw': 50, 'face': 'determined' if tt < 0.25 else 'smug', 'squash': sq,
          'blink': _blink(t, 3.0, 2.5), 'glow': 0.25}
    if tt < 0.25:
        vp['arm_l'] = (40, 50)
        vp['arm_r'] = (40, 50)
        vp['bend'] = 14 * math.exp(-tt * 6)
    else:
        vp = A.arms_crossed(vp)
        vp['head_pitch'] = -6
    items = _island_set(g) + A.avatar_items('vince', vp)
    # Milo: arcs up from below the right rim and belly-flops on the flop cue, pants, pushes up to standing
    if tf < 0:
        u = _cl((tf + 0.42) / 0.42)
        pos = (M_LAND[0] + 4.5 * (1 - u), M_LAND[1] - 7 + 9.5 * math.sin(u * 2.4) / math.sin(2.4) * 0 +
               (-7 * (1 - u) ** 2 + 2.2 * math.sin(math.pi * u)), M_LAND[2] + 1.0 * (1 - u))
        mp = A.flail({'pos': pos, 'yaw': -20, 'face': 'panic', 'pitch': 50 * u, 'pack_sag': 0.0}, tf)
    elif tf < 0.32:
        mp = A.belly_flop({'pos': _add(M_LAND, (0.3, 0, -2.6)), 'yaw': -20, 'face': 'eyes_shut' if tf < 0.12 else 'strain', 'sweat': 2})
        mp['squash'] = 1.0 - 0.25 * math.exp(-tf * 12)
        mp['head_pitch'] = -30 - 15 * _sm(tf / 0.2) + 6 * math.sin(tf * 25)
    else:
        u = _back(_cl((tf - 0.30) / 0.24), 1.2)
        mp = {'pos': M_LAND, 'yaw': _lerp(-35, -20, u), 'head_yaw': -12 * u, 'look': (-0.4, 0.0), 'face': 'strain' if u < 0.8 else 'relieved', 'sweat': 2,
              'pitch': 90 * (1 - u), 'lift': 0.55 * math.sin(math.radians(90 * (1 - u))),
              'arm_l': _lerp((150, 30), (10, 12), u), 'arm_r': _lerp((150, 30), (10, 12), u),
              'head_pitch': _lerp(-45, 0, u), 'blink': 0.0}
    items += A.avatar_items('milo_pack', mp)
    kw = dict(chew=t / 1.2, rock='gravel', blink=_blink(t, 2.5, 1.0))
    items += C.turtle_in_pack(A.pack_top('milo_pack', mp), face='front', offset=(0.6, 0.2, 0.25), lean=42,
                              head_yaw=10, **kw)
    cam = _cam((4.17 - 0.08 * t, 406.0, 25.14 - 0.4 * t), (0.85, 405.0, -0.5), 42)
    cam = _cam_shake(cam, _shake(tt, 0.3, 0.3))
    cam = _cam_shake(cam, _shake(tf, 0.15, 0.25))
    lk = look('space', center=W['island'], radius=20)
    ov = []
    if 0 <= tt < 0.6:
        ov.append({'kind': 'fx', 'name': 'dust', 'xy': project(cam, V_LAND)[:2], 't': tt, 'size': 130})
        ov.append({'kind': 'fx', 'name': 'shock', 'xy': project(cam, V_LAND)[:2], 't': tt, 'size': 150, 'flat': 0.3})
    if 0 <= tf < 0.6:
        ov.append({'kind': 'fx', 'name': 'dust', 'xy': project(cam, _add(M_LAND, (0, 0, 0.6)))[:2], 't': tf, 'size': 130})
    if tf > 0.2:
        ov.append({'kind': 'fx', 'name': 'sweatdrops', 'xy': project(cam, A.head_center('milo_pack', mp))[:2],
                   't': (tf - 0.2) % 0.7, 'size': 70, 'loop': True})
    fr = {'cam': cam, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'vince': _face_box(cam, 'vince', vp), 'milo': _face_box(cam, 'milo_pack', mp),
                  'vince_box': _body_box(cam, 'vince', vp), 'milo_box': _body_box(cam, 'milo_pack', mp)}
    return fr


def s12(t, g):
    if g < CUE['s12_b2']:
        return _s12_b1(g)
    return _s12_b2(g)


SHOTS = {'S09': s09, 'S10': s10, 'S11': s11, 'S12': s12}
