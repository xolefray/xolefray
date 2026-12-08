"""shots_c.py - ACT C, S07-S09: the year of shuffling (treadmill, cocoon, timelapse, house fire), the glass box
BOOM (substation, pinky, bolt, space beam) and the ending (exploding phones, floating Milo, the final freeze).
Owner: ANIMATOR C.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.
Every camera / placement is a module-level constant so the director can nudge a frame.
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from world import look, blend
from engine import project, trans, rot_x, rot_y, rot_z, mat_trs, scale_m
import toon as A
import props as P
import props_ss as PS
import fx_ss as FX
import set_ss as SS
import set_city as SC

F = 1.0 / FPS
LIV = SS.LIVING
SUB = SS.SUB
CITY = SC.CITY


# ================================================================== helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x * x * x


def lerp(a, b, k):
    if isinstance(a, (tuple, list, np.ndarray)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def scl(a, k):
    return tuple(float(x) * k for x in a)


def snap(t, dur=4 * F, amt=0.12):
    """0 -> 1 in `dur` with a small overshoot, then settles (pose snaps)."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return (1 + amt) * (1 - (1 - u) ** 2)
    u = t - dur
    return 1.0 + amt * math.exp(-u * 12.0) * math.cos(u * 30.0)


def punch(t, dur=4 * F, amt=0.2):
    """fov multiplier for a zoom punch at t=0 (fov * (1 - punch))."""
    return amt * snap(t, dur, 0.15) if t > 0 else 0.0


def cam(pos, target, fov):
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': float(fov)}


def zoom(c, k):
    d = dict(c)
    d['fov'] = c['fov'] * (1 - k)
    return d


def shake(c, t, amp=0.1, dur=0.3, freq=21.0, seed=0.0):
    """Decaying impact shake (world units of camera offset)."""
    if t < 0 or t > dur:
        return c
    k = (1 - t / dur) ** 2 * amp
    return jitter(c, t, k, freq, seed)


def jitter(c, t, k, freq=21.0, seed=0.0):
    """Continuous shake of amplitude k (rumble)."""
    if k <= 0:
        return c
    dx = k * (math.sin(2 * math.pi * freq * t + seed) * 0.7 + 0.3 * math.sin(2 * math.pi * freq * 2.3 * t + 2.1 + seed))
    dy = k * (math.sin(2 * math.pi * freq * 1.31 * t + 1.7 + seed) * 0.7 + 0.3 * math.sin(2 * math.pi * freq * 1.9 * t + seed))
    d = dict(c)
    d['pos'] = add(c['pos'], (dx, dy, 0))
    d['target'] = add(c['target'], (dx * 0.6, dy * 0.6, 0))
    return d


def blink_at(t, period=3.1, phase=0.0):
    u = (t + phase) % period
    return math.sin(math.pi * u / 0.16) if u < 0.16 else 0.0


def face_px(c, style, pose):
    """(x, y of the head centre, head height in px) - same measure as tools/probe.py."""
    M, size = A.part_matrices(style, pose)['head']
    hc = (float(M[0][3]), float(M[1][3]), float(M[2][3]))
    k = 0.5 * float(size[1])
    p = project(c, hc)
    a = project(c, (hc[0], hc[1] + k, hc[2]))
    b = project(c, (hc[0], hc[1] - k, hc[2]))
    return (round(p[0]), round(p[1]), round(abs(a[1] - b[1])))


def pt_px(c, xyz, size_units=0.0):
    p = project(c, xyz)
    if size_units:
        q = project(c, add(xyz, (0, size_units, 0)))
        return (round(p[0]), round(p[1]), round(abs(p[1] - q[1])))
    return (round(p[0]), round(p[1]))


def fx(name, t, **kw):
    d = {'kind': 'fx', 'name': name, 't': float(t)}
    d.update(kw)
    return d


def flash(t, color='white', alpha=0.85):
    return fx('flash', t, xy=(540, 960), color=color, alpha=alpha)


def head_only(style, pose, scale=1.0):
    """Only the head (+ neck, face, hair) of a toon person: items whose origin sits near the head centre,
    optionally scaled about the head centre (the slim toon head is small for the cocoon gap)."""
    hc = np.array(A.head_center(style, pose))
    S = trans(*hc) @ scale_m(scale) @ trans(*(-hc))
    out = []
    for it in A.avatar_items(style, pose):
        m = it.get('m')
        if m is None:
            continue
        o = np.asarray(m)[:3, 3]
        if np.linalg.norm(o - hc) < 0.75:
            it = dict(it)
            it['m'] = S @ np.asarray(m)
            out.append(it)
    return out


def pose_for_head(style, head_xyz, yaw, **kw):
    """A standing pose (pos solved) whose head centre lands on head_xyz."""
    p = dict(kw, pos=(0.0, 0.0, 0.0), yaw=yaw)
    hc = A.head_center(style, p)
    p['pos'] = (head_xyz[0] - hc[0], head_xyz[1] - hc[1], head_xyz[2] - hc[2])
    return p


def coc_px(c, p):
    x, y, h = face_px(c, 'milo', p)
    return (x, y, round(h * HEAD_SCALE))


def lookf(name, **kw):
    """world.look with a deeper blackout sky (more stars) for 'blackout'."""
    if name == 'blackout':
        d = look('night', **kw)
        d['sky'] = dict(d['sky'], top=(10, 16, 52), horizon=(34, 48, 110), bottom=(40, 54, 120), stars=1.0)
        return d
    return look(name, **kw)


# ================================================================== S07  the year of shuffling
TREAD = LIV['tread']
TYAW = LIV['yaw']['tread']
_FWD = np.array([math.sin(math.radians(TYAW)), 0.0, math.cos(math.radians(TYAW))])   # cocoon / Milo facing
_RGT = np.array([_FWD[2], 0.0, -_FWD[0]])                                              # his left -> camera right
HEAD_DY, HEAD_DZ, HEAD_SCALE = -0.05, 0.42, 1.32       # Milo's head pushed forward into the gap + scaled up to fill it
FACE0 = tuple((PS.cocoon_face_m(TREAD, TYAW) @ trans(0, HEAD_DY, HEAD_DZ))[:3, 3])   # static face centre


def _v3(x):
    return np.asarray(x, float)


# b1 A: low side view of the carpet belt + walking feet ("carpet")
CAM_S07_FEET = cam(_v3(TREAD) + _RGT * 5.0 + _FWD * 3.6 + (0, 1.9, 0), _v3(TREAD) + (-0.23, -0.2, -0.37), 44)
# b1 B: medium on Milo walking on the treadmill ("treadmill")
CAM_S07_WALK = cam(_v3(TREAD) + _FWD * 9.0 + _RGT * 2.4 + (0, 4.6, 0), _v3(TREAD) + (0, 3.3, 0), 50)
# b2 A: close on the face in the cocoon gap; b2 B: the whole cocoon on the treadmill
CAM_S07_COC_CLOSE = cam(_v3(FACE0) + _FWD * 8.6 + _RGT * 0.8 + (0, 0.25, 0), _v3(FACE0) + (0, -1.1, 0), 40)
CAM_S07_COC_FULL = cam(_v3(FACE0) + _FWD * 9.5 - _RGT * 4.5 + (0, 0.9, 0), _v3(FACE0) + (0, -2.3, 0), 46)
# b3: timelapse, calendar (left) + cocoon (right)
CAM_S07_TIME = cam(_v3(FACE0) + _FWD * 10.0 - _RGT * 3.2 + (0, 0.6, 0),
                   _v3(FACE0) * 0.62 + _v3(SS.CAL_C) * 0.38 + (0, 3.7 - (FACE0[1] * 0.62 + SS.CAL_C[1] * 0.38), 0), 52)
# b4: Milo's home on fire (exterior, low, looking up so the windows sit above the caption band)
CAM_S07_HOME = cam((SC.HOME_X + 3.4, 1.6, 20.0), (SC.HOME_X - 0.4, 1.2, SC.HOME_FRONT), 58)
# b5: dead-still close on the deadpan face, fire glow + smoke behind
CAM_S07_DEAD = cam(_v3(FACE0) + _FWD * 10.0 + _RGT * -1.6 + (0, 0.6, 0), _v3(FACE0) + (0, -1.9, 0), 46)


def _milo_walk(g, face='deadpan'):
    p = A.walk({'pos': TREAD, 'yaw': TYAW, 'face': face, 'blink': blink_at(g, 2.7, 0.4)}, g, speed=1.7, amp=0.85)
    p['arm_l'] = (-18 + 30 * math.sin(2 * math.pi * 1.7 * g), 8)
    p['arm_r'] = (18 - 30 * math.sin(2 * math.pi * 1.7 * g), 8)
    p['elbow_l'] = p['elbow_r'] = 60
    return p


def _cocoon(g, face='deadpan', brow=None, look_=(0.0, 0.0), sparks=True, spark_k=1.0):
    """The blanket cocoon shuffling on the belt, Milo's head in the gap, crackling arcs + sparks."""
    items = PS.prop('cocoon', pos=TREAD, rot=(TYAW, 0, 0), shuffle=g)
    M = PS.cocoon_face_m(TREAD, TYAW, g) @ trans(0, HEAD_DY, HEAD_DZ)
    hc = tuple(M[:3, 3])
    dy, roll = PS.cocoon_wobble(g)
    p = pose_for_head('milo', hc, TYAW, face=face, blink=blink_at(g, 2.9, 1.1), look=look_,
                      head_yaw=0.0, head_pitch=-3.0)
    p['roll'] = roll * 0.6
    items = items + head_only('milo', p, HEAD_SCALE)
    if sparks:
        base = _v3(TREAD)
        pts = [(1.45, 1.6, 0.5), (-1.4, 2.6, 0.6), (1.3, 3.6, 0.3), (-1.2, 4.9, 0.2), (0.4, 0.5, 1.3), (0.0, 6.2, 0.0)]
        for i, (x, y, z) in enumerate(pts):
            q = base + _RGT * -x + _FWD * z + (0, y + dy, 0)
            items += FX.arcs(tuple(q), g + i * 0.37, seed=70 + i, n=3, radius=0.55, k=spark_k)
        for j in range(3):                       # spark bursts every 0.35 s at rotating spots
            per = 0.35
            ts = (g + j * per / 3) % per
            n = int(math.floor((g + j * per / 3) / per))
            x, y, z = pts[(n * 2 + j) % len(pts)]
            q = base + _RGT * -x + _FWD * z + (0, y + dy, 0)
            items += FX.sparks(tuple(q), ts, seed=n * 3 + j, n=9, speed=5.0, k=spark_k)
    return items, p


def _night_window(nk):
    """Navy night sky in the living-room windows (0..1) for the day/night timelapse."""
    if nk <= 0.01:
        return []
    wc = SS.WIN_C
    out = [{'kind': 'box', 'size': (SS.WIN_W + 2.6, SS.WIN_H + 2.2, 0.05), 'color': (18, 24, 66), 'unlit': True,
            'cast': False, 'alpha': 0.92 * nk, 'm': trans(wc[0], wc[1], SS.LZ0 - 1.2)},
           {'kind': 'box', 'size': (0.05, 4.4, 6.3), 'color': (18, 24, 66), 'unlit': True, 'cast': False,
            'alpha': 0.92 * nk, 'm': trans(SS.LX1 + 0.6, 5.3, -901.75)}]
    out.append(P.glow((wc[0] + 1.2, wc[1] + 1.1, SS.LZ0 - 1.0), 0.7, (240, 244, 255), 0.9 * nk))
    return out


def _s07_b1(g):
    if g < CUE['w_treadmill'] - 2 * F:
        # A: carpet belt close, his sneakers stepping on the scrolling shag
        tc = g - CUT['S07'][0]
        p = _milo_walk(g)
        c = CAM_S07_FEET
        c = cam(add(c['pos'], scl(_FWD, -0.5 * smooth(tc / 0.9))), c['target'], c['fov'])
        c = zoom(c, punch(g - CUE['w_carpet'], 4 * F, 0.12))
        items = SS.living_items(g) + A.avatar_items('milo', p)
        fr = {'cam': c, 'items': items, **SS.living_look(0.0, center=TREAD, radius=10)}
        fr['_dbg'] = {'foot_r': pt_px(c, A.foot_matrix('milo', p, 'r')[:3, 3]),
                      'foot_l': pt_px(c, A.foot_matrix('milo', p, 'l')[:3, 3]), 'knee': pt_px(c, add(TREAD, (0, 1.4, 0)))}
        return fr
    tb = g - (CUE['w_treadmill'] - 2 * F)
    p = _milo_walk(g)
    c = CAM_S07_WALK
    c = cam(lerp(c['pos'], _v3(c['pos']) - _FWD * 1.2, smooth(tb / 0.7)), c['target'], c['fov'])
    items = SS.living_items(g) + A.avatar_items('milo', p)
    fr = {'cam': c, 'items': items, **SS.living_look(0.0, center=TREAD, radius=14)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p)}
    return fr


def _s07_b2(g):
    if g < CUE['w_twelve']:
        tb = g - CUE['s07_b2']
        c = CAM_S07_COC_CLOSE
        c = cam(lerp(c['pos'], _v3(c['pos']) - _FWD * 0.5, smooth(tb / 0.6)), c['target'], c['fov'])
        c = shake(c, tb, 0.05, 0.2)
        items, p = _cocoon(g, face='deadpan')
        fr = {'cam': c, 'items': SS.living_items(g) + items, **SS.living_look(0.0, center=TREAD, radius=10),
              'overlay': [flash(tb, (140, 230, 255), 0.4)]}
        fr['_dbg'] = {'milo': coc_px(c, p)}
        return fr
    tb = g - CUE['w_twelve']
    c = CAM_S07_COC_FULL
    c = cam(lerp(c['pos'], _v3(c['pos']) - _FWD * 1.0, smooth(tb / 1.1)), c['target'], c['fov'])
    c = zoom(c, punch(g - CUE['w_blankets'], 4 * F, 0.16))
    items, p = _cocoon(g, face='deadpan')
    fr = {'cam': c, 'items': SS.living_items(g) + items, **SS.living_look(0.0, center=TREAD, radius=12)}
    fr['_dbg'] = {'milo': coc_px(c, p)}
    return fr


def _s07_b3(g):
    tf = g - CUE['fx_s07_flips']
    tb = g - CUE['s07_b3']
    # day/night cycle: ~2.6 cycles per second once the pages start flying
    ph = max(0.0, tf) * 2.6
    nk = clamp(0.5 - 0.5 * math.cos(2 * math.pi * ph) * 1.6) if tf > 0 else 0.0
    c = CAM_S07_TIME
    c = cam(lerp(c['pos'], _v3(c['pos']) - _FWD * 0.6, smooth(tb / 1.5)), c['target'], c['fov'])
    c = zoom(c, punch(g - CUE['w_year'], 4 * F, 0.14))
    items, p = _cocoon(g * 1.6, face='deadpan')
    items = SS.living_items(tf, 0.0, 12.0, 0) + items + _night_window(nk)
    lk = SS.living_look(0.0, center=TREAD, radius=14)
    lk['light'] = dict(lk['light'], ambient=lk['light']['ambient'] * (1 - 0.3 * nk), key=lk['light']['key'] * (1 - 0.5 * nk))
    lk['post'] = dict(lk['post'], grade=lerp((255, 252, 246), (196, 206, 255), nk))
    fr = {'cam': c, 'items': items, **lk}
    fr['_dbg'] = {'milo': coc_px(c, p), 'calendar': pt_px(c, SS.CAL_C, SS.CAL_H / 2)}
    return fr


def _home_fire_k(g):
    tf = g - CUE['fx_s07_fire']
    if tf < 0:
        return 0.0
    return clamp(0.38 * snap(tf, 4 * F, 0.1) + 0.62 * smooth((tf - 0.12) / 0.7))


def _s07_b4(g):
    tb = g - CUE['s07_b4']
    tf = g - CUE['fx_s07_fire']
    k = _home_fire_k(g)
    c = CAM_S07_HOME
    c = cam(lerp(c['pos'], add(c['pos'], (-0.4, 0.1, -1.4)), smooth(tb / 1.1)), c['target'], c['fov'])
    c = zoom(c, punch(g - CUE['w_fire'], 4 * F, 0.12))
    c = shake(c, tf, 0.22, 0.4)
    fire_w = [SC.HOME_WINDOWS[0], SC.HOME_WINDOWS[2]]           # lower-right + upper-right burn
    roof = ((SC.HOME_X - 4.2, SC.HOME_WALL + 0.2, SC.HOME_FRONT + 0.3), (SC.HOME_X + 4.2, SC.HOME_WALL + 0.2, SC.HOME_FRONT + 0.3))
    items = list(SC.city_items_near((SC.HOME_X, 0, 0), 70, 'day'))
    items += FX.house_fire(g, k, windows=fire_w, roof=roof,
                           smoke=(SC.HOME_X + 1.0, SC.HOME_WALL + 3.0, SC.HOME_FRONT - 3.0))
    # his room (upper-left window): blue static flashes, never stops
    wc, (ww, wh) = SC.HOME_WINDOWS[1]
    q = add(wc, (0, 0, 0.25))
    on = 0.5 + 0.5 * math.sin(g * 2 * math.pi * 4.3)
    items.append(P.glow(q, 1.8 + 0.8 * on, FX.CYAN, 0.55 + 0.4 * on, blend='add'))
    items.append({'kind': 'box', 'size': (ww * 0.92, wh * 0.92, 0.04), 'color': (120, 220, 255), 'unlit': True,
                  'cast': False, 'alpha': 0.35 + 0.45 * on, 'emit': 1.0, 'm': trans(*add(wc, (0, 0, 0.12)))})
    items += FX.arcs(q, g, seed=81, n=4, radius=0.9)
    ov = []
    if tf >= 0:
        ov.append(flash(tf, (255, 170, 60), 0.6))
    lk = look('day', center=(SC.HOME_X, 0, SC.HOME_FRONT), radius=30)
    if k > 0:
        lk['post'] = dict(lk['post'], grade=lerp(lk['post'].get('grade', (255, 255, 255)), (255, 214, 176), k))
    fr = {'cam': c, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'win_lo': pt_px(c, SC.HOME_WINDOWS[0][0], 1.2), 'win_blue': pt_px(c, wc, 1.1),
                  'roof': pt_px(c, CITY['home_roof'])}
    return fr


def _s07_b5(g):
    # DEAD STILL: no camera move. Fire fully up outside, smoke under the ceiling.
    items, p = _cocoon(g, face='deadpan', look_=(0.0, 0.0), spark_k=0.8)
    p['blink'] = 0.0
    c = CAM_S07_DEAD
    fr = {'cam': c, 'items': SS.living_items(g, 1.0) + items, **SS.living_look(1.0, center=TREAD, radius=10)}
    fr['_dbg'] = {'milo': coc_px(c, p)}
    return fr


def s07(t, g):
    if g < CUE['s07_b2']:
        return _s07_b1(g)
    if g < CUE['s07_b3']:
        return _s07_b2(g)
    if g < CUE['s07_b4']:
        return _s07_b3(g)
    if g < CUE['s07_b5']:
        return _s07_b4(g)
    return _s07_b5(g)


# ================================================================== S08  the glass box BOOM
CAM_S08_CITY = cam((-66.0, 34.0, 10.0), (30.0, 9.0, 7.0), 56)
CAM_S08_CITY_END = cam((-60.0, 31.0, 8.6), (30.0, 9.5, 7.0), 54)
CART_STOP = SUB['cart_stop']
CART_START = SUB['cart_start']
CART_YAW = SUB['yaw']['cart_stop']
HOLE = PS.glass_hole(CART_STOP, (CART_YAW, 0, 0))
TAP = SUB['tap']
# b2: side-on tracking shot of the cart (box big, workers pushing on the left)
CAM_S08_CART_OFF = (0.3, 4.0, 15.5)            # camera offset from the cart origin
CAM_S08_CART_AIM = (0.3, 2.7, 0.0)
CAM_S08_CART_FOV = 50
# b3: close on the hole + the copper lug
CAM_S08_TAP = cam((HOLE[0] + 0.4, HOLE[1] + 0.1, HOLE[2] + 3.6), (HOLE[0] + 0.24, HOLE[1] - 0.45, HOLE[2]), 34)
# b4: low hero angle, bolt straight up
CAM_S08_BOOM = cam((CART_STOP[0] + 4.0, 1.0, CART_STOP[2] + 17.0), (CART_STOP[0] + 0.5, 6.5, CART_STOP[2]), 64)
# b5: space
SP = FX.SPACE
_E = np.array(SP['earth'])
CAM_S08_SPACE = cam(_E + (20.0, -120.0, 180.0), _E + (10.0, -17.0, 0.0), 46)
_EDIR = np.array((0.72, 0.12, 0.68)) / np.linalg.norm((0.72, 0.12, 0.68))
CAM_S08_EARTH = cam(_E + _EDIR * 150.0, _E + (0.0, -24.0, 0.0), 52)
PINK_SKIN = (255, 196, 160)
PINKY_L = TAP[0] - 0.05 - HOLE[0]               # touch length (tip on the lug face)


def _s08_b1(g):
    tb = g - CUT['S08'][0]
    u = smooth(tb / (CUE['s08_b2'] - CUT['S08'][0]))
    c = cam(lerp(CAM_S08_CITY['pos'], CAM_S08_CITY_END['pos'], u), CAM_S08_CITY['target'],
            lerp(CAM_S08_CITY['fov'], CAM_S08_CITY_END['fov'], u))
    tbo = g - CUE['fx_s08_blackout']
    if tbo < 0:
        items = SC.city_items('night')
        lk = look('night', center=(0, 0, 7), radius=60)
    else:
        k = 1 - ease_in(tbo / 0.35)               # lights die from the far ends in toward the middle
        items = SC.city_wave(k) if k > 0 else SC.city_items('blackout')
        lk = blend(look('night', center=(0, 0, 7), radius=60), lookf('blackout', center=(0, 0, 7), radius=60),
                   smooth(tbo / 0.3))
    fr = {'cam': c, 'items': items, **lk}
    fr['_dbg'] = {'office': pt_px(c, (0, 12, -2)), 'tower': pt_px(c, (30, 30, -10))}
    return fr


def _cart_s(g):
    """Distance of the cart from its stop (22 -> 0), arrives ~0.15 s before 'box'."""
    a, b = CUE['s08_b2'] - 0.25, CUE['w_box'] - 0.15
    u = clamp((g - a) / (b - a))
    e = 1 - (1 - u) ** 2.2
    return 22.0 * (1 - e), u


def _hazmats(g, cart_x, moving, push=True, recoil=0.0):
    items = []
    poses = []
    for i, st in enumerate(('hazmat1', 'hazmat2')):
        w = SUB['workers'][i]
        pos = (cart_x - (2.3 if i == 0 else 3.9), SUB['workers'][i][1], CART_STOP[2] + (1.0 if i == 0 else -0.4))
        if moving > 0:
            p = A.push_cart({'pos': pos, 'yaw': 90.0, 'face': 'neutral'}, g + i * 0.31, speed=1.3)
            p['head_yaw'] = 30 if i == 0 else -10
        else:
            p = {'pos': pos, 'yaw': 90.0 + (35 if i == 0 else -25), 'face': 'neutral',
                 'arm_l': (20, 6), 'arm_r': (20, 6), 'elbow_l': 30, 'elbow_r': 30, 'blink': blink_at(g, 2.3, i)}
        if recoil > 0:
            p = A.surrender(p, recoil)
            p['face'] = 'shocked'
            p['bend'] = -12 * recoil
        poses.append((st, p))
        items += A.avatar_items(st, p)
    return items, poses


def _s08_b2(g):
    tb = g - CUE['s08_b2']
    s, u = _cart_s(g)
    cx = CART_STOP[0] - s
    pos = (cx, CART_STOP[1], CART_STOP[2])
    vib = 0.04 + 0.02 * math.sin(g * 9)
    box = PS.prop('glass_box', pos=pos, rot=(CART_YAW, 0, 0), t=g, glow=1.0, shake=vib)
    box += FX.arcs(add(pos, (0.0, 6.9, 0.0)), g, seed=11, n=4, radius=1.0)
    box += [P.glow(add(pos, (0.0, 4.0, 0.0)), 4.5, (90, 200, 255), 0.55, blend='add')]
    hz, poses = _hazmats(g, cx, 1.0 if u < 1 else 0.0)
    c = cam(add(pos, CAM_S08_CART_OFF), add(pos, CAM_S08_CART_AIM), CAM_S08_CART_FOV)
    # stop: small settle bump on arrival
    ta = g - (CUE['w_box'] - 0.15)
    c = shake(c, ta, 0.08, 0.25)
    c = zoom(c, punch(g - CUE['w_glass'], 4 * F, 0.1))
    items = SS.substation_items(g) + box + hz
    fr = {'cam': c, 'items': items, **SS.sub_look(center=pos, radius=22)}
    fr['_dbg'] = {'box_top': pt_px(c, add(pos, (0, 6.8, 0))), 'box_bot': pt_px(c, add(pos, (0, 1.0, 0))),
                  'hz1': face_px(c, *poses[0]), 'hz2': face_px(c, *poses[1])}
    return fr


def _pinky_len(g):
    """Pinky length out of the hole: peeks, wiggles, creeps, touches ON fx_s08_tap."""
    a = CUE['s08_b3'] + 0.25
    peek = 0.16 * ease_out((g - a) / 0.25)
    creep_a = CUE['w_pinky'] - 0.3
    creep = (PINKY_L - 0.16) * ease_in(clamp((g - creep_a) / (CUE['fx_s08_tap'] - creep_a)) ** 0.8)
    return peek + creep


def _pinky_items(g, L):
    if L <= 0.005:
        return []
    out = []
    h = np.array(HOLE)
    wig = 0.012 * math.sin(g * 23) if g < CUE['fx_s08_tap'] else 0.0
    curl = 12 * math.sin(g * 5.0) * clamp((CUE['fx_s08_tap'] - g) / 0.6)
    M = trans(h[0], h[1] - 0.02 + wig, h[2]) @ rot_z(curl * 0.3)
    # two phalanges along +X out of the hole (low-poly skin boxes) + a pale nail
    l1 = min(L, 0.26)
    out.append({'kind': 'box', 'size': (l1 + 0.04, 0.15, 0.15), 'color': PINK_SKIN, 'bevel': True, 'emit': 0.35,
                'm': M @ trans(l1 / 2 - 0.02, 0, 0)})
    if L > 0.26:
        l2 = L - 0.26
        M2 = M @ trans(0.26, 0, 0) @ rot_z(-curl)
        out.append({'kind': 'box', 'size': (l2 + 0.02, 0.14, 0.14), 'color': PINK_SKIN, 'bevel': True, 'emit': 0.35,
                    'm': M2 @ trans(l2 / 2, 0, 0)})
        tipM = M2 @ trans(l2, 0, 0)
    else:
        tipM = M @ trans(l1, 0, 0)
    out.append({'kind': 'box', 'size': (0.07, 0.025, 0.08), 'color': (255, 232, 222), 'emit': 0.4, 'm': tipM @ trans(-0.04, 0.072, 0)})
    out.append({'kind': 'box', 'size': (0.02, 0.1, 0.1), 'color': (226, 186, 150), 'm': M @ trans(0.14, 0, 0)})
    out.append({'kind': 'sphere', 'radius': 0.072, 'color': PINK_SKIN, 'emit': 0.35, 'm': tipM @ scale_m(1.0, 0.95, 0.95)})
    return out, tuple(tipM[:3, 3])


def _s08_b3(g):
    tb = g - CUE['s08_b3']
    tt = g - CUE['fx_s08_tap']
    rumble = 0.006 + 0.05 * ease_in(clamp(tb / (CUE['fx_s08_boom'] - CUE['s08_b3'])))
    pos = CART_STOP
    box = PS.prop('glass_box', pos=pos, rot=(CART_YAW, 0, 0), t=g, glow=1.0, shake=0.015 + rumble * 0.4)
    L = _pinky_len(g)
    pk = _pinky_items(g, L)
    items = SS.substation_items(g) + box
    tip = HOLE
    if pk:
        items += pk[0]
        tip = pk[1]
    gap = TAP[0] - tip[0]
    if gap < 0.25:
        items += FX.arcs(lerp(tip, TAP, 0.5), g, seed=21, n=3, radius=0.12 + gap * 0.3, k=clamp(1.4 - gap * 4))
    if tt >= 0:
        items += FX.sparks(TAP, tt, seed=5, n=16, speed=5.0)
        items.append(P.glow(TAP, 0.8, FX.CORE, 1.0 - clamp(tt / 0.1) * 0.3, blend='add'))
    items.append(P.glow(HOLE, 0.5, (120, 210, 255), 0.6, blend='add'))
    # the hole reads as a dark round opening with a bright rim in the glowing pane
    items.append({'kind': 'cyl', 'radius': 0.3, 'height': 0.03, 'segments': 14, 'color': (18, 30, 70), 'cast': False,
                  'm': trans(HOLE[0] + 0.02, HOLE[1], HOLE[2]) @ rot_z(90)})
    items.append({'kind': 'cyl', 'radius': 0.36, 'height': 0.02, 'segments': 14, 'color': (235, 250, 255), 'emit': 1.0,
                  'unlit': True, 'cast': False, 'm': trans(HOLE[0] + 0.005, HOLE[1], HOLE[2]) @ rot_z(90)})
    c = CAM_S08_TAP
    c = cam(lerp(c['pos'], add(c['pos'], (0.0, 0.0, -0.6)), smooth(tb / 1.4)), c['target'], c['fov'])
    c = jitter(c, g, rumble, 23.0)
    fr = {'cam': c, 'items': items, **SS.sub_look(center=pos, radius=12)}
    fr['_dbg'] = {'hole': pt_px(c, HOLE, 0.36), 'tap': pt_px(c, TAP), 'tip': pt_px(c, tip)}
    return fr


def _s08_b4(g):
    tb = g - CUE['fx_s08_boom']
    pos = CART_STOP
    box = PS.prop('glass_box', pos=pos, rot=(CART_YAW, 0, 0), t=g, glow=1.0, shake=0.06)
    top = add(pos, (0.0, 6.9, 0.0))
    sky = add(pos, (0.6, 90.0, -6.0))
    k = clamp(1.0 - (tb - 0.45) / 0.2) if tb > 0.45 else 1.0
    items = SS.substation_items(g) + box
    items += FX.bolt(TAP, top, g, seed=31, width=0.3, branches=2)
    items += FX.bolt(top, sky, g, seed=32, width=0.5, branches=4, k=k)
    items += FX.bolt(add(top, (0, 2, 0)), add(sky, (8.0, -10, 4.0)), g + 0.03, seed=33, width=0.22, branches=2, k=k * 0.7)
    items += FX.shockwave((pos[0], 0.2, pos[2]), tb, 16.0)
    items.append(P.glow(add(pos, (0, 4.0, 0)), 9.0, (130, 220, 255), 0.9, blend='add'))
    items += FX.sparks(top, tb % 0.6, seed=41, n=22, speed=9.0)
    c = CAM_S08_BOOM
    c = cam(c['pos'], c['target'], c['fov'] * (1 + 0.06 * ease_out(tb / 0.5)))
    c = shake(c, tb, 0.45, 0.55, 17.0)
    lk = SS.sub_look(center=pos, radius=24)
    lk = blend(lk, dict(lk, post=dict(lk['post'], bloom=0.9, grade=(210, 240, 255))), clamp(1 - tb / 0.5))
    ov = [flash(tb, 'white', 1.0), flash(tb - 0.12, (140, 230, 255), 0.7)]
    fr = {'cam': c, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'box_top': pt_px(c, top), 'sky': pt_px(c, sky)}
    return fr


# Earth night-side city lights that switch on (S08 b5 "powers Earth")
def _earth_light_pts():
    rng = np.random.default_rng([2026, 8, 5])
    sun = np.array(FX.SUN_DIR)
    out = []
    src = np.array(SP['src']) - _E
    src = src / np.linalg.norm(src)
    v = rng.normal(size=(900, 3))
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    for n in v:
        if np.dot(n, sun) < -0.05 and np.dot(n, _EDIR) > 0.1:
            out.append((n, math.acos(clamp(float(np.dot(n, src)), -1, 1))))
    return out


_ELIGHTS = _earth_light_pts()


def _earth_lights(k, t):
    if k <= 0:
        return []
    out = []
    R = SP['earth_r'] + 0.35
    for i, (n, ang) in enumerate(_ELIGHTS):
        on = clamp((k * 3.3 - ang) / 0.3)
        if on <= 0:
            continue
        tw = 0.85 + 0.15 * math.sin(t * 9 + i)
        out.append(P.glow(tuple(_E + n * R), 0.55 + 0.25 * (i % 3 == 0), (255, 214, 120), on * tw, blend='add'))
    if k > 0.2:
        night = -np.array(FX.SUN_DIR)
        out.append(P.glow(tuple(_E + night * (SP['earth_r'] * 0.6) + (0, 0, 20)), 40.0, (255, 190, 90), 0.25 * k, blend='add'))
    return out


def _s08_b5(g):
    tb = g - CUE['s08_b5']
    beam = clamp((g - CUE['fx_s08_beam']) / (CUE['fx_s08_moon'] - CUE['fx_s08_beam']))
    beam = beam ** 1.4
    bounce = clamp((g - CUE['fx_s08_moon']) / 0.7)
    lk_k = clamp((g - CUE['w_earth']) / (CUE['w_thousand'] - CUE['w_earth'] + 0.05))
    items = FX.space_items(g, beam, ease_out(bounce))
    ov = []
    tm = g - CUE['fx_s08_moon']
    if g < CUE['w_earth']:
        c = CAM_S08_SPACE
        c = cam(lerp(c['pos'], lerp(c['pos'], c['target'], 0.02), smooth(tb / 1.2)), c['target'], c['fov'])
        c = shake(c, tm, 3.0, 0.35)
        c = zoom(c, punch(tm, 3 * F, 0.1))
        if tm >= 0:
            ov.append(flash(tm, (170, 235, 255), 0.6))
    else:
        tp = g - CUE['w_earth']
        c = CAM_S08_EARTH
        c = cam(lerp(c['pos'], lerp(c['pos'], c['target'], 0.05), smooth(tp / 1.4)), c['target'], c['fov'])
        items += _earth_lights(lk_k, g)
        tl = g - CUE['w_thousand']
        if tl >= 0:
            ov.append(fx('sparkle', tl, xy=(700, 520), size=120, n=3))
    lk = dict(FX.SPACE_LOOK)
    fr = {'cam': c, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'earth': pt_px(c, tuple(_E), SP['earth_r']), 'moon': pt_px(c, SP['moon'], SP['moon_r']),
                  'src': pt_px(c, SP['src'])}
    return fr


def s08(t, g):
    if g < CUE['s08_b2']:
        return _s08_b1(g)
    if g < CUE['s08_b3']:
        return _s08_b2(g)
    if g < CUE['s08_b4']:
        return _s08_b3(g)
    if g < CUE['s08_b5']:
        return _s08_b4(g)
    return _s08_b5(g)


# ================================================================== S09  phones, floating, the final freeze
POPS = [CUE['fx_s09_pop%d' % i] for i in range(1, 11)]
# montage setups: (start, end, camera, [(style, pos, yaw, pop index, phone hand)])
MONT = [
    (CUT['S09'][0], POPS[1] - 0.12,
     cam((-2.6, 4.6, 9.2), (-2.6, 3.7, 1.0), 40),
     [('p1', (-2.6, 0.08, 1.2), 0.0, 0, 'r')]),
    (POPS[1] - 0.12, POPS[3] - 0.12,
     cam((-53.1, 2.9, 10.4), (-53.1, 3.5, 1.0), 46),
     [('p4', (-54.4, 0.08, 0.4), 16.0, 1, 'r'), ('p5', (-52.5, 0.08, 2.6), -16.0, 2, 'l')]),
    (POPS[3] - 0.12, POPS[6] - 0.12,
     cam((12.1, 4.6, 10.6), (12.1, 3.7, 1.0), 46),
     [('cop', (11.3, 0.08, 1.8), 16.0, 3, 'r'), ('p3', (13.1, 0.08, 0.0), -16.0, 4, 'r')]),
    (POPS[6] - 0.12, CUE['s09_b2'],
     cam((-23.6, 4.9, 20.0), (-23.6, 3.6, 7.0), 46),
     [('p7', (-24.9, 0.0, 9.6), 16.0, 6, 'r'), ('swat1', (-22.4, 0.0, 8.4), -14.0, 7, 'l'),
      ('p2', (-23.6, 0.0, 5.6), 4.0, 8, 'r'), ('p6', (-21.8, 0.0, 3.0), -20.0, 9, 'r')]),
]
MONT_CAM_PUSH = (0.0, -0.1, -0.9)


PHONE_OFF, PHONE_TILT, PHONE_SCALE = (-0.12, 0.05), -70.0, 0.38


def _phone_m(style, pose, side):
    H = A.hand_matrix(style, pose, side)
    return H @ trans(0.0, PHONE_OFF[0], PHONE_OFF[1]) @ rot_x(PHONE_TILT) @ scale_m(PHONE_SCALE)


def _phone_person(g, st, pos, yaw, pop, side, seed):
    tp = g - POPS[pop]
    base = {'pos': pos, 'yaw': yaw, 'face': 'neutral', 'blink': blink_at(g, 2.6, seed * 0.7)}
    p = A.hold_phone(base, side, prop=False)
    p['head_pitch'] = 20
    out = []
    if tp >= 0:
        k = snap(tp, 3 * F, 0.15)
        p['face'] = 'shocked' if tp < 0.9 else 'scream'
        p['head_pitch'] = 20 - 34 * k
        p['bend'] = -8 * k
        p['arm_' + side] = (lerp(40, 110, k), lerp(-10, 30, k))
        p['elbow_' + side] = lerp(85, 40, k)
        oth = 'l' if side == 'r' else 'r'
        p['arm_' + oth] = (lerp(0, 60, k), lerp(0, 40, k))
        p['elbow_' + oth] = lerp(0, 70, k)
        p['blink'] = 0.0
    out += A.avatar_items(st, p)
    # the phone: glows/swells in the last 4 frames, pops ON the cue, pieces fly
    hold = A.hold_phone({'pos': pos, 'yaw': yaw}, side, prop=False)
    Mph = _phone_m(st, hold, side)
    if tp < 0:
        kk = clamp(0.6 + tp / 0.13 * 0.6) if tp > -0.13 else 0.05 * (0.5 + 0.5 * math.sin(g * 30))
        out += PS.prop('phone_boom', m=Mph, k=kk)
    else:
        out += PS.prop('phone_boom', m=Mph, k=clamp(0.6 + tp / 0.45 * 0.4))
        c = tuple(Mph[:3, 3])
        out += FX.explode(c, tp, seed=seed, size=0.7)
        out += FX.sparks(c, tp, seed=seed + 50, n=10, speed=5.0)
    return out, p, tuple(Mph[:3, 3])


def _s09_b1(g):
    for i, (a, b, c0, people) in enumerate(MONT):
        if g < b or i == len(MONT) - 1:
            break
    tl = g - a
    c = cam(lerp(c0['pos'], add(c0['pos'], MONT_CAM_PUSH), smooth(tl / (b - a))), c0['target'], c0['fov'])
    items = list(SC.city_items_near(c0['target'], 60, 'day'))
    dbg = {}
    ov = []
    for j, (st, pos, yaw, pop, side) in enumerate(people):
        it, p, ph = _phone_person(g, st, pos, yaw, pop, side, 10 * i + j)
        items += it
        dbg[st] = face_px(c, st, p)
        dbg[st + '_ph'] = pt_px(c, ph)
        tp = g - POPS[pop]
        c = shake(c, tp, 0.12, 0.22, 20.0, seed=j)
        if 0 <= tp < 0.2:
            xy = pt_px(c, ph)
            ov.append(fx('pop', tp, xy=xy, size=170))
    fr = {'cam': c, 'items': items, **look('day', center=c0['target'], radius=24), 'overlay': ov}
    fr['_dbg'] = dbg
    return fr


MILO_FLOAT = (4.0, 0.0, 7.0)
FLOAT_H = 1.8
CAM_S09_FLOAT = cam((4.5, 1.3, 18.8), (4.0, 2.6, 7.0), 60)
CAM_S09_FLOAT_PUSH = (-0.2, 0.0, -1.0)
CAM_S09_FLOAT_TPUSH = (0.0, 0.8, 0.0)
CROWD = [('p2', (2.0, 0.0, 7.8), 24.0), ('p7', (6.0, 0.0, 7.6), -26.0), ('p4', (-1.6, 0.0, 5.0), 34.0),
         ('p6', (9.6, 0.0, 5.2), -38.0)]
_SPIKED = FX.spiked_style('milo')


def _milo_float(g, face='deadpan', rise=1.0):
    p = A.float_pose({'pos': MILO_FLOAT, 'yaw': 0.0, 'face': face, 'lift': FLOAT_H * rise}, g)
    p['arm_l'] = (2, 6 + 1.5 * math.sin(g * 3.1))
    p['arm_r'] = (2, 6 + 1.5 * math.sin(g * 3.1 + 1.2))
    p['elbow_l'] = p['elbow_r'] = 0
    p['roll'] = 0.8 * math.sin(g * 1.9)
    return p


def _float_time(g):
    """Float animation clock: runs normally, then eases to a stop exactly at the freeze (no pop)."""
    a = CUE['freeze'] - 0.8
    if g <= a:
        return g
    u = clamp((g - a) / 0.8)
    return a + 0.4 * (1 - (1 - u) ** 2)


def _final_cam():
    """Medium-close for the final freeze: head block ~FINAL_FACE px with its centre at y ~FINAL_Y."""
    p = _milo_float(_float_time(CUE['freeze']), 'smug', 1.06)
    hc = np.array(A.head_center('milo', p))
    ppu = FINAL_FACE / 0.95
    d = (1920.0 / ppu) / (2 * math.tan(math.radians(FINAL_FOV / 2)))
    off = (960 - FINAL_Y) / ppu
    up = math.tan(math.radians(FINAL_LOW)) * d                 # camera below the head, looking up (sky behind him)
    return cam(hc + np.array([0.0, -up, d]), hc - np.array([0.0, off, 0.0]), FINAL_FOV)


FINAL_FACE, FINAL_Y, FINAL_FOV, FINAL_LOW = 436.0, 868.0, 40.0, 14.0


def _milo_float_items(g, p, aura_k=1.0):
    items = A.avatar_items(_SPIKED, p) + FX.spike_hair('milo', p, 0.92) + FX.aura('milo', p, g, aura_k)
    # extra electric halo so the aura reads on the bright day street: tinted (not additive) cyan glow behind
    # the head and body + small arcs crackling at the spike tips
    hc = np.array(A.head_center('milo', p))
    items.append(P.glow(tuple(hc + (0, 0.4, -0.8)), 1.6, (60, 190, 255), 0.35, blend='add'))
    for i, (dx, dy) in enumerate(((-0.45, 1.3), (0.5, 1.25), (0.0, 1.65))):
        items += FX.arcs(tuple(hc + (dx, dy, 0.0)), g + 0.3 * i, seed=90 + i, n=2, radius=0.3, k=0.9)
    # soft contact shadow on the street below him
    k = 0.55 - 0.1 * (p.get('lift', FLOAT_H) - FLOAT_H)
    items.append({'kind': 'cyl', 'radius': 1.1, 'height': 0.02, 'segments': 16, 'color': (40, 44, 70), 'alpha': k,
                  'unlit': True, 'cast': False, 'm': trans(MILO_FLOAT[0], 0.03, MILO_FLOAT[2])})
    items.append({'kind': 'cyl', 'radius': 1.6, 'height': 0.02, 'segments': 16, 'color': (80, 200, 255), 'alpha': 0.3,
                  'unlit': True, 'cast': False, 'emit': 1.0, 'm': trans(MILO_FLOAT[0], 0.02, MILO_FLOAT[2])})
    return items


def _crowd(g, cheer):
    items = []
    for i, (st, pos, yaw) in enumerate(CROWD):
        p = {'pos': pos, 'yaw': yaw, 'face': 'shocked', 'head_pitch': -16, 'blink': blink_at(g, 2.4 + 0.3 * i, i)}
        tc = g - (CUE['fx_s09_crowd'] + 0.07 * i)
        if tc >= 0:
            k = snap(tc, 4 * F, 0.12) * (1 - smooth((g - CUE['s09_b3'] - 0.3) / 0.5))   # arms come down as we push in
            p['face'] = 'excited'
            ph = 2 * math.pi * (2.2 + 0.2 * i) * tc + i
            if i % 2 == 0:
                p['arm_l'] = (lerp(0, 165, k), 18 + 6 * math.sin(ph))
                p['arm_r'] = (lerp(0, 165, k), 18 + 6 * math.sin(ph + 1))
                p['elbow_l'] = p['elbow_r'] = 12
            else:
                p = A.clap(p, tc, 2.4)
            p['lift'] = 0.18 * abs(math.sin(ph * 0.5)) * k
        items += A.avatar_items(st, p)
    return items


def _s09_b2(g):
    tb = g - CUE['s09_b2']
    rise = 1.0 + 0.06 * snap(g - CUE['w_six'], 4 * F, 0.3)
    p = _milo_float(_float_time(g), 'deadpan', rise)
    c = CAM_S09_FLOAT
    u2 = smooth(tb / 1.8)
    c = cam(lerp(c['pos'], add(c['pos'], CAM_S09_FLOAT_PUSH), u2), lerp(c['target'], add(c['target'], CAM_S09_FLOAT_TPUSH), u2), c['fov'])
    c = zoom(c, punch(g - CUE['w_six'], 4 * F, 0.1))
    items = list(SC.city_items_near(MILO_FLOAT, 70, 'day')) + _milo_float_items(_float_time(g), p) + _crowd(g, 1.0)
    fr = {'cam': c, 'items': items, **look('day', center=MILO_FLOAT, radius=22)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'spike_top': pt_px(c, add(A.head_center('milo', p), (0, 1.58, 0))),
                  'shadow': pt_px(c, (MILO_FLOAT[0], 0.0, MILO_FLOAT[2])),
                  'feet': pt_px(c, A.foot_matrix('milo', p, 'r')[:3, 3])}
    for i, (st, pos, yaw) in enumerate(CROWD[:2]):
        fr['_dbg'][st] = face_px(c, st, {'pos': pos, 'yaw': yaw})
    return fr


def _s09_b3(g):
    tb = g - CUE['s09_b3']
    fz = CUE['freeze']
    u = smooth(clamp(tb / (fz - CUE['s09_b3'] - 0.55)))
    tg = g - CUE['w_genius9']
    face = 'deadpan' if tg < 0.2 else 'smug'
    gf = _float_time(min(g, fz))
    p = _milo_float(gf, face, 1.0 + 0.06 * snap(g - CUE['w_six'], 4 * F, 0.3))
    # the push: from the b2 framing into the medium-close; it settles ~0.5 s before the freeze
    u2 = smooth(tb / 1.8 + (CUE['s09_b3'] - CUE['s09_b2']) / 1.8)
    c0 = cam(lerp(CAM_S09_FLOAT['pos'], add(CAM_S09_FLOAT['pos'], CAM_S09_FLOAT_PUSH), u2),
             lerp(CAM_S09_FLOAT['target'], add(CAM_S09_FLOAT['target'], CAM_S09_FLOAT_TPUSH), u2),
             CAM_S09_FLOAT['fov'] * (1 - punch(g - CUE['w_six'], 4 * F, 0.1)))
    c1 = _final_cam()
    c = cam(lerp(c0['pos'], c1['pos'], u), lerp(c0['target'], c1['target'], u), lerp(c0['fov'], c1['fov'], u))
    items = list(SC.city_items_near(MILO_FLOAT, 70, 'day')) + _milo_float_items(gf, p, 1.0 - 0.35 * u) + _crowd(g, 1.0)
    hc = A.head_center('milo', p)
    ov = []
    if tg >= 0.2:
        x, y = pt_px(c, hc)
        ov.append(fx('sparkle', tg - 0.2, xy=(x + 150, y - 40), size=80, n=3))
    fr = {'cam': c, 'items': items, **look('day', center=MILO_FLOAT, radius=22), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'spike_top': pt_px(c, add(hc, (0, 1.58, 0)))}
    return fr


def s09(t, g):
    if g < CUE['s09_b2']:
        return _s09_b1(g)
    if g < CUE['s09_b3']:
        return _s09_b2(g)
    return _s09_b3(g)


SHOTS = {'S07': s07, 'S08': s08, 'S09': s09}
