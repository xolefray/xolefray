"""shots_b.py - ACT B "life with a battery": S05 (the flashlight lot), S06 (Low Power Mode cafe), S07 (Grandma
yells the brightness back up), S08 (Airplane Mode: the birds drop; the mayor's helmets).  Owner: ANIMATOR B.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  Each frame dict carries a '_dbg' entry
(ignored by the renderer) with measured face sizes / sun boxes for tests/anim_b/ measuring scripts.
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, mat_trs
import avatar as A
import props as P
import props2 as P2
import critters as C
import set_phone as SP
import set_extra as X
import set_town as T
import world
import cast

F = 1.0 / FPS
YELLOW = (255, 206, 30)
ORANGE = (255, 150, 20)


# ------------------------------------------------------------------ small helpers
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
    if isinstance(a, (tuple, list)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def overshoot(x):
    """0 -> 1 with a little overshoot and settle (snappy pose changes / zoom punches)."""
    x = clamp(x)
    if x >= 1:
        return 1.0
    return 1 - math.exp(-6 * x) * math.cos(9 * x) * (1 - x)


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def blink_at(t, period=3.1, phase=0.0):
    u = (t + phase) % period
    if u < 0.16:
        return math.sin(math.pi * u / 0.16)
    return 0.0


def punch(cam, tb, amt=0.18, dur=0.13):
    """Zoom punch: fov down by amt over ~4 frames with a little overshoot, then held."""
    if tb < 0:
        return cam
    c = dict(cam)
    c['fov'] = cam['fov'] * (1 - amt * overshoot(tb / dur))
    return c


def shake(cam, t, amp=0.15, dur=0.25, freq=22.0, seed=0.0):
    if t < 0 or t > dur:
        return cam
    k = (1 - t / dur) ** 2 * amp
    dx = k * math.sin(2 * math.pi * freq * t + seed)
    dy = k * math.sin(2 * math.pi * freq * 1.3 * t + 1.7 + seed)
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx, dy, 0))
    return c


def cam_lerp(a, b, k):
    return {'pos': lerp(a['pos'], b['pos'], k), 'target': lerp(a['target'], b['target'], k),
            'fov': lerp(a['fov'], b['fov'], k)}


def face_px(cam, style, pose):
    """-> (x, y, face height px) of an avatar's head in this camera."""
    a = project(cam, A.head_center(style, pose))
    b = project(cam, A.head_top(style, pose))
    return round(a[0]), round(a[1]), round(abs(a[1] - b[1]) * 2)


def sun_dir(cam, at=(540, 320)):
    return SP.aim_dir(cam, *at)


def sun_size(cam, d, pct, px):
    return px / max(1.0, SP.sun_px(cam, d, 1.0, pct)[2])


def sun_box(cam, d, size, pct):
    cx, cy, w, h = SP.sun_px(cam, d, size, pct)
    return (round(cx - w / 2), round(cy - h / 2), round(cx + w / 2), round(cy + h / 2))


def town(time_='day'):
    return list(T.town_items(time=time_)) + list(world.town_sky(mansion=False))


def dbg(**kw):
    return kw


# =================================================================================================== S05
# "My neighbor bought four hundred flashlights. Now he has no walls."
# b1 medium in the fortress: torches click on in a wave on the 7 clicks (sfx flash_clicks: 7 clicks 0.075 s
#    apart from sfx_s05_click); b2 hard cut WIDE: the bare slab, dead still, silent.
N_CLICKS, CLICK_DT = 7, 0.075
NB_POSE = {'pos': X.FLASH['neighbor_stand'], 'yaw': 0, 'face': 'smug', 'arm_l': (-20, 14), 'arm_r': (-20, 14),
           'head_pitch': -6}


def _s05_on(g):
    """Torch wave: on steps up by 1/7 on every click (ramped over 2 frames so the wave sweeps L -> R)."""
    on = 0.0
    for j in range(N_CLICKS):
        tc = CUE['sfx_s05_click'] + j * CLICK_DT
        on += clamp((g - tc) / 0.06) / N_CLICKS
    return on


def _s05_neighbor(g, still=False):
    p = dict(NB_POSE)
    tc = g - CUE['sfx_s05_click']
    t_end = N_CLICKS * CLICK_DT
    # proud chest-out on the last click: lean back, chin up (overshoot + settle)
    k = overshoot((tc - t_end + 0.02) / 0.22) if tc > t_end - 0.02 else 0.0
    if still:
        k = 1.0
    p['bend'] = -5.0 * k
    p['head_pitch'] = -6.0 - 8.0 * k
    if not still:
        tb = g - CUT['S05'][0]
        # breathing bob, a blink before the clicks
        p['lift'] = 0.03 * math.sin(2 * math.pi * 0.6 * tb)
        p['blink'] = blink_at(tb, period=9.0, phase=8.6)
        # eyes follow the wave L -> R across the clicks, then back to the lens
        if 0 <= tc < t_end + 0.25:
            u = clamp(tc / t_end)
            back = smooth((tc - t_end) / 0.2)
            p['look'] = (lerp(-0.7, 0.7, u) * (1 - back), 0.15 * (1 - back))
    return p


def _s05_b1(t, g):
    base = X.FLASH_CAMS['medium']
    d = sun_dir(base, (540, 392))
    size = sun_size(base, d, 20, 340)
    tb = g - CUE['s05_b1']
    cam = dict(base)
    cam['fov'] = base['fov'] * (1 - 0.05 * smooth((g - CUT['S05'][0]) / (CUE['s05_b2'] - CUT['S05'][0])))
    # tiny bump on each click
    tc = g - CUE['sfx_s05_click']
    if 0 <= tc < N_CLICKS * CLICK_DT + 0.1:
        ph = (tc % CLICK_DT) / CLICK_DT
        cam['fov'] *= 1 - 0.006 * math.exp(-ph * 4)
    cam = punch(cam, tc - N_CLICKS * CLICK_DT + 0.02, amt=0.08, dur=0.14)
    on = _s05_on(g)
    npz = _s05_neighbor(g)
    lk = X.flash_look(center=X.FLASH['neighbor_stand'], t=t)
    lk['post'] = dict(lk['post'], bloom=0.35)
    items = X.flash_lot_items(t, on=on) + A.avatar_items('neighbor', npz)
    items += SP.battery_sun(cam, 20, g, dir=d, size=size)
    return {'cam': cam, 'items': items, **lk,
            '_dbg': dbg(face=face_px(cam, 'neighbor', npz), sun=sun_box(cam, d, size, 20), on=on)}


def _s05_b2(t, g):
    # DEAD STILL: constant time for every animated input (no shimmer, no ray spin, no blink, no drift).
    t0 = CUE['s05_b2'] - CUT['S05'][0]
    g0 = CUE['s05_b2']
    cam = dict(X.FLASH_CAMS['wide'])
    d = sun_dir(cam, (540, 320))
    size = sun_size(cam, d, 20, 420)
    npz = _s05_neighbor(g0, still=True)
    lk = X.flash_look(center=X.FLASH['slab'], t=t0)
    items = X.flash_lot_items(t0, on=1.0) + A.avatar_items('neighbor', npz)
    items += SP.battery_sun(cam, 20, g0, dir=d, size=size, rays=0.0)
    return {'cam': cam, 'items': items, **lk,
            '_dbg': dbg(face=face_px(cam, 'neighbor', npz), sun=sun_box(cam, d, size, 20))}


def s05(t, g):
    if g < CUE['s05_b2']:
        return _s05_b1(t, g)
    return _s05_b2(t, g)


# =================================================================================================== S06
# "See that guy moving in slow motion? Somebody turned on Low Power Mode. He's been pouring that coffee since lunch."
S06_A, S06_B = CUT['S06']
S06_CLOCK_CUT = CUE['s06_b3'] + 0.67          # stream close -> clock + him (on "coffee")
S06_CLOCK_CUT = round(S06_CLOCK_CUT * FPS) / FPS


def _pour_pose(g):
    """The frozen pour: 2 degrees of arm over the whole shot, eyelids creeping shut."""
    k = clamp((g - S06_A) / (S06_B - S06_A))
    p = dict(X.POUR_POSE)
    p['arm_r'] = (128.0 + 2.0 * k, 28.0)
    p['blink'] = 0.5 + 0.12 * k
    return p


_H0 = None


def _pot_and_stream(g, pp):
    """Pot glued to the moving fist (relative to the reference pour pose), stream from the moving spout."""
    global _H0
    if _H0 is None:
        H0 = np.asarray(A.hand_matrix('suit', X.POUR_POSE, 'r'), float)
        pot0 = np.asarray(mat_trs(X.CAFE['pot_hold'], X.CAFE['pot_rot']), float)
        sp0 = np.array(list(X.CAFE['spout']) + [1.0])
        Hi = np.linalg.inv(H0)
        _H0 = (Hi @ pot0, Hi @ sp0)
    rel_pot, rel_sp = _H0
    H = np.asarray(A.hand_matrix('suit', pp, 'r'), float)
    potm = H @ rel_pot
    spout = tuple(float(v) for v in (H @ rel_sp)[:3])
    items = P2.prop2('coffee_pot', m=potm, fill=0.5)
    items += P2.prop2('mug', pos=X.CAFE['mug'], fill=0.3)
    items += P2.stream(spout, X.CAFE['mug_rim'])
    return items, spout


def _s06_lp(g):
    """Low Power Mode ramp 0 -> 1 from s06_lpm."""
    return smooth((g - CUE['s06_lpm']) / 0.3)


def _s06_overlay(g):
    tl = g - CUE['s06_lpm']
    if tl < 0:
        return []
    return [{'kind': 'tint', 'color': (255, 214, 60), 'alpha': 0.12 * smooth(tl / 0.3)},
            {'kind': 'pill', 'xy': (540, 222), 't': tl, 'text': 'LOW POWER MODE', 'icon': 'battery',
             'color': YELLOW, 'scale': 0.82}]


def _s06_window_sun(cam, name, g, base=None):
    px_ = X.CAFE['sun_px'][name]
    if name == 'pour_medium':
        px_ = (500, 400)          # the (small) push-in + punch carry it up to ~355, clear of the pill
    elif name == 'stream_close':
        px_ = (430, 350)
    d = SP.aim_dir(base or cam, *px_)
    tl = g - CUE['s06_lpm']
    sz = 0.42 if name == 'stream_close' else 0.5
    if tl < 0:
        return SP.battery_sun(cam, 34, g, dir=d, size=sz)
    return SP.battery_sun(cam, 34, g, dir=d, size=sz, state='lowpower', prev=34, since=tl)


WALK_X0 = 1.7


def _walker(g):
    """Citizen behind him (in front of the window), left -> right, in the SAME slow motion as the pourer:
    Low Power Mode slows the whole town (Brian's note: a normal-speed walker broke the rule).  Caught
    mid-stride, creeping 0.3 units/s, one stride takes ~9 s, eyes half shut mid-blink."""
    tw = g - S06_A
    x = WALK_X0 + 0.3 * tw
    pz = A.walk({'pos': (x, 0.0, -8.4), 'yaw': 68, 'face': 'happy', 'blink': 0.5}, t=1.9 + tw, speed=0.11)
    return A.avatar_items('cit3', pz)


S06_POUR_CAM = dict(X.CAFE_CAMS['pour_medium'])


S06_HIGH_CAM = {'pos': (2.4, 11.6, 9.0), 'target': (1.7, 5.6, -3.4), 'fov': 46}


def _s06_high(t, g):
    """b1: high angle so the slow-motion walker behind him reads ABOVE his head and the raised pot."""
    base = S06_HIGH_CAM
    cam = dict(base)
    k = smooth((g - S06_A) / (CUE['s06_b2'] - S06_A))
    cam['pos'] = lerp(base['pos'], base['target'], 0.06 * k)
    pp = _pour_pose(g)
    items = X.cafe_items(t) + A.avatar_items('suit', pp)
    pi, _ = _pot_and_stream(g, pp)
    items += pi + _walker(g)
    return {'cam': cam, 'items': items, **X.cafe_look(lowpower=0.0, center=X.CAFE['pour_stand']),
            '_dbg': dbg(face=face_px(cam, 'suit', pp))}


def _s06_pour(t, g):
    """b2: the pour medium, window sun; LOW POWER MODE pops on s06_lpm."""
    base = S06_POUR_CAM
    cam = dict(base)
    k = smooth((g - CUE['s06_b2']) / (CUE['s06_b3'] - CUE['s06_b2']))
    cam['fov'] = base['fov'] * (1 - 0.04 * k)
    cam = punch(cam, g - CUE['s06_lpm'], amt=0.04, dur=0.14)
    pp = _pour_pose(g)
    lp = _s06_lp(g)
    items = X.cafe_items(t) + A.avatar_items('suit', pp)
    pi, _ = _pot_and_stream(g, pp)
    items += pi         # no walker here: from this angle he is a headless orange torso behind the pouring arm
    items += _s06_window_sun(cam, 'pour_medium', g, base)
    return {'cam': cam, 'items': items, **X.cafe_look(lowpower=0.6 * lp, center=X.CAFE['pour_stand']),
            'overlay': _s06_overlay(g), '_dbg': dbg(face=face_px(cam, 'suit', pp))}


COFFEE = (92, 52, 28)


def _s06_stream(t, g):
    base = X.CAFE_CAMS['stream_close']
    tb = g - CUE['s06_b3']
    cam = dict(base)
    cam['fov'] = base['fov'] * (1 - 0.06 * smooth(tb / 0.8))
    pp = _pour_pose(g)
    items = X.cafe_items(t) + A.avatar_items('suit', pp)
    pi, spout = _pot_and_stream(g, pp)
    items += pi
    # the one droplet creeping down the frozen stream
    s = 0.40 + 0.05 * clamp(tb / 0.7)
    a, b = np.array(spout), np.array(X.CAFE['mug_rim'])
    c = a + (b - a) * s
    items.append({'kind': 'sphere', 'radius': 0.13, 'color': COFFEE,
                  'm': mat_trs(tuple(float(v) for v in c), (0, 0, 0), (1.0, 1.35, 1.0))})
    items += _s06_window_sun(cam, 'stream_close', g, base)
    return {'cam': cam, 'items': items, **X.cafe_look(lowpower=0.6, center=X.CAFE['pour_stand']),
            'overlay': _s06_overlay(g)}


S06_CLOCK_CAM = {'pos': (-10.0, 4.4, 12.0), 'target': (3.6, 7.4, -6.4), 'fov': 48}


def _fly_items(pos, t, wing=True, s=2.2):
    """A cartoon fly (oversized so it reads): dark body + head, two buzzing translucent wings."""
    it = [{'kind': 'sphere', 'radius': 0.11 * s, 'color': (30, 30, 36),
           'm': mat_trs(pos, (0, 0, 0), (1.0, 0.8, 1.3))},
          {'kind': 'sphere', 'radius': 0.07 * s, 'color': (40, 40, 46), 'm': mat_trs(add(pos, (0, 0.02 * s, 0.13 * s)))}]
    for sx in (-1, 1):
        it.append({'kind': 'sphere', 'radius': 0.035 * s, 'color': (200, 40, 40), 'emit': 0.3,
                   'm': mat_trs(add(pos, (sx * 0.045 * s, 0.05 * s, 0.17 * s)))})
        a = 35 * math.sin(2 * math.pi * 30 * t) if wing else 10
        it.append({'kind': 'box', 'size': (0.22 * s, 0.01, 0.12 * s), 'color': (230, 240, 255), 'alpha': 0.6,
                   'bevel': False, 'cast': False,
                   'm': mat_trs(add(pos, (sx * 0.12 * s, 0.08 * s, -0.02 * s)), (0, 0, sx * (15 + a)))})
    return it


def _s06_clock(t, g):
    cam = dict(S06_CLOCK_CAM)
    tb = g - S06_CLOCK_CUT
    cam['fov'] = S06_CLOCK_CAM['fov'] * (1 - 0.04 * smooth(tb / 1.0))
    tl = g - CUE['s06_lunch']
    cam = punch(cam, tl, amt=0.10, dur=0.14)
    w = ease_out(tl / 0.45) if tl > 0 else 0.0
    hours = 12.5 + 6.0 * w
    pp = _pour_pose(g)
    items = X.cafe_items(t, hours=hours) + A.avatar_items('suit', pp)
    pi, _ = _pot_and_stream(g, pp)
    items += pi + _walker(g)
    # the fly: buzzes in at normal speed and lands on his nose
    nose = X.CAFE['nose']
    tf = g - (CUE['s06_lunch'] + 0.05)
    fa = X.CAFE['fly']
    if tf > -0.55:
        u = clamp((tf + 0.55) / 0.55)
        e = smooth(u)
        p = lerp(fa, add(nose, (0.0, 0.26, 0.1)), e)
        wob = (1 - e) * 0.35
        p = add(p, (wob * math.sin(2 * math.pi * 3.1 * tf), wob * math.sin(2 * math.pi * 4.3 * tf + 1), 0))
        items += _fly_items(p, g, wing=u < 1)
    look = X.cafe_look(lowpower=0.6, dusk=w, center=X.CAFE['pour_stand'])
    ov = [{'kind': 'tint', 'color': (255, 120, 60), 'alpha': 0.10 * w}] + _s06_overlay(g)
    return {'cam': cam, 'items': items, **look, 'overlay': ov,
            '_dbg': dbg(face=face_px(cam, 'suit', pp), clock=project(cam, X.CAFE['clock']))}


def s06(t, g):
    if g < CUE['s06_b2']:
        return _s06_high(t, g)
    if g < CUE['s06_b3']:
        return _s06_pour(t, g)
    if g < S06_CLOCK_CUT:
        return _s06_stream(t, g)
    return _s06_clock(t, g)


# =================================================================================================== S07
# "And my grandma? She doesn't even care. When the sky dims at five percent, she just yells at it until the
#  brightness goes back up."
GS = T.TOWN['grandma_stand']
S07_B1_CAM = {'pos': (-19.3, 4.6, -22.6), 'target': (-20.0, 5.2, -30.0), 'fov': 50}
S07_B2_CAM = {'pos': (-17.0, 3.0, -23.0), 'target': (-19.8, 6.0, -30.0), 'fov': 52}
S07_B3_CAM = dict(T.CAMS['grandma_low'], target=(-19.6, 5.0, -30.0))


def _s07_look(g, d):
    """dusk 6% -> 'dim' 5% on s07_dim (0.25 s) -> snapped bright on s07_up."""
    dusk = SP.phone_look(6, g, center=GS, sun_dir=d)
    dim = SP.phone_look(5, g, 'dim', center=GS, sun_dir=d)
    k = smooth((g - CUE['s07_dim']) / 0.25)
    lk = SP.look_mix(dusk, dim, k) if k < 1 else dim
    # keep a little fill on her face in the dim beat
    if k > 0:
        lk = SP.look_mix(lk, dusk, 0.18 * k)
    ku = g - CUE['s07_up']
    if ku >= 0:
        lk = SP.phone_look(100, g, center=GS, sun_dir=d)
    return lk


def _s07_sun(cam, g, d, size):
    pct, prev, since = (6, None, None) if g < CUE['s07_dim'] else (5, 6, g - CUE['s07_dim'])
    nervous = g >= CUE['s07_yell']
    return SP.battery_sun(cam, pct, g, dir=d, size=size, prev=prev, since=since,
                          face='nervous' if nervous else None, sweat=1.0 if nervous else 0.0)


def _s07_b1(t, g):
    base = S07_B1_CAM
    d = sun_dir(base, (540, 300))
    size = sun_size(base, d, 6, 400)
    tb = g - CUT['S07'][0]
    cam = dict(base)
    cam['pos'] = lerp(base['pos'], base['target'], 0.07 * smooth(tb / 1.9))
    gp = A.arms_crossed({'pos': GS, 'yaw': 0, 'face': 'deadpan', 'head_pitch': -4})
    gp['blink'] = blink_at(tb, period=3.4, phase=2.2)
    gp['lift'] = 0.025 * math.sin(2 * math.pi * 0.5 * tb)
    items = town() + A.avatar_items('grandma', gp) + _s07_sun(cam, g, d, size)
    return {'cam': cam, 'items': items, **_s07_look(g, d),
            '_dbg': dbg(face=face_px(cam, 'grandma', gp), sun=sun_box(cam, d, size, 6))}


def _s07_b2(t, g):
    base = S07_B2_CAM
    d = sun_dir(base, (470, 320))
    size = sun_size(base, d, 5, 400)
    tb = g - CUE['s07_b2']
    cam = dict(base)
    cam['fov'] = base['fov'] * (1 - 0.05 * smooth(tb / 1.5))
    cam = shake(cam, g - CUE['s07_dim'], amp=0.06, dur=0.3)
    tu = g - (CUE['s07_dim'] + 0.3)
    up = smooth(tu / 0.7)
    gp = A.arms_crossed({'pos': GS, 'yaw': 12, 'face': 'deadpan' if tu < 0.25 else 'stern'})
    gp['head_pitch'] = -26 * up
    gp['head_yaw'] = -8 * up
    gp['blink'] = blink_at(tb, period=5.0, phase=4.6)
    items = town() + A.avatar_items('grandma', gp) + _s07_sun(cam, g, d, size)
    return {'cam': cam, 'items': items, **_s07_look(g, d),
            '_dbg': dbg(face=face_px(cam, 'grandma', gp), sun=sun_box(cam, d, size, 5))}


def _slider_value(g):
    ty = g - CUE['s07_yell']
    rise0 = CUE['sfx_s07_up']
    tu = CUE['s07_up']
    if g < rise0:
        return 0.05
    if g >= tu:
        return 1.0
    u = (g - rise0) / (tu - rise0)
    v = 0.05 + 0.95 * u ** 1.4
    # nervous: tiny hesitations
    v -= 0.025 * math.sin(2 * math.pi * 2.6 * (g - rise0)) ** 2 * (1 - u)
    return clamp(v, 0.04, 1.0)


def _s07_b3(t, g):
    base = S07_B3_CAM
    d = sun_dir(base, (250, 320))
    size = sun_size(base, d, 5, 300)
    ty = g - CUE['s07_yell']
    tu = g - CUE['s07_up']
    cam = dict(base)
    cam = shake(cam, ty, amp=0.10, dur=0.3)
    cam = shake(cam, tu, amp=0.12, dur=0.25, seed=2.0)
    if ty < 0:          # anticipation: she draws breath, arms still crossed
        k = smooth((g - CUE['s07_b3']) / 0.25)
        gp = A.arms_crossed({'pos': GS, 'yaw': 40, 'face': 'stern', 'head_pitch': -18 - 4 * k, 'bend': -4 * k})
    elif tu < 0:        # rigid fist shaking at the sky
        gp = {'pos': GS, 'yaw': 40, 'face': 'yell', 'arm_l': (10, 8), 'head_pitch': -18, 'bend': -4}
        k = overshoot(ty / 0.12)
        sh = 9 * math.sin(2 * math.pi * 7 * ty)
        gp['arm_r'] = (lerp(54, 165, k) + sh, lerp(-40, 10, k))
        gp['mouth'] = 0.8
    else:               # snapped bright: arms crossed again, one nod
        k = overshoot(tu / 0.14)
        gp = A.arms_crossed({'pos': GS, 'yaw': 40, 'face': 'deadpan', 'bend': 0})
        nod = math.sin(math.pi * clamp((tu - 0.15) / 0.3)) * 12
        gp['head_pitch'] = lerp(-18, -4, k) + nod
    items = town() + A.avatar_items('grandma', gp) + _s07_sun(cam, g, d, size)
    ov = []
    if ty >= 0:
        ov.append({'kind': 'slider', 'xy': (700, 320), 't': ty, 'value': _slider_value(g), 'width': 470,
                   'shake': 1.0 if tu < 0 else max(0.0, 1.0 - tu / 0.3)})
        if tu < 0:
            fist = project(cam, tuple(float(v) for v in np.asarray(A.hand_matrix('grandma', gp, 'r'))[:3, 3]))
            for j in range(4):
                tj = ty - 0.2 * j
                if 0 <= tj < 0.4:
                    ov.append({'kind': 'fx', 'name': 'shock', 'xy': (fist[0], fist[1]), 't': tj, 'size': 150 + 30 * j})
    if 0 <= tu < 2 * F + 1e-6:
        ov.append({'kind': 'fx', 'name': 'flash', 'color': 'white', 't': tu})
    return {'cam': cam, 'items': items, **_s07_look(g, d), 'overlay': ov,
            '_dbg': dbg(face=face_px(cam, 'grandma', gp), sun=sun_box(cam, d, size, 5))}


def s07(t, g):
    if g < CUE['s07_b2']:
        return _s07_b1(t, g)
    if g < CUE['s07_b3']:
        return _s07_b2(t, g)
    return _s07_b3(t, g)


# =================================================================================================== S08
# "The worst part is Airplane Mode. Whenever that little plane icon shows up, every bird drops straight out of the
#  sky. Our mayor had to buy them tiny helmets."
BIRD_SCALE = 3.0
GY = 0.08
BIRD_COLS = [None, (120, 200, 255), (110, 190, 255), (150, 230, 120), (255, 140, 170), (255, 170, 60)]


def _fall_h(T_):
    """Start height above the ground so a bird dropped at s08_drop bonks T_ seconds later."""
    return 0.5 * C.G_DROP * (T_ - C.STALL) ** 2


def _flock():
    """6 birds in 3 height tiers (2 per tier); tier k bonks exactly on s08_bonk<k>."""
    out = []
    xs = [(-2.5, 1.3), (-0.9, 2.8), (0.3, -3.7)]
    for k in range(3):
        T_ = CUE['s08_bonk%d' % (k + 1)] - CUE['s08_drop']
        h = _fall_h(T_) + GY
        for j, x in enumerate(xs[k]):
            i = 2 * k + j
            out.append({'start': (x, h, 1.4 + 0.5 * j), 'seed': i, 'vel': (0.9 + 0.2 * j, 0.0, 0.0),
                        'color': BIRD_COLS[i]})
    return out


FLOCK = _flock()
# b1 (its own setup): the same flock lower in the sky and a little to the right, all inside the subject zone
B1_FLOCK = [dict(b, vel=(2.2 * b['vel'][0], 0.0, 0.0), start=(b['start'][0] + 1.4, {5: 6.0, 10: 8.7, 17: 11.4}[int(b['start'][1])], b['start'][2]))
            for b in FLOCK]


def _bird_items(tr, b, helmet=False, scale=BIRD_SCALE):
    bd = C.bird_drop(tr, b['start'], ground_y=GY, seed=b['seed'], helmet=helmet, yaw=90, vel=b['vel'], scale=scale)
    kw = dict(bd['kw'])
    if b.get('color'):
        kw['color'] = b['color']
    return C.helmet_bird(bd['pos'], bd['rot'], tr, flap=bd['flap'], helmet=helmet, scale=scale,
                         squash=bd['squash'], dizzy=bd['dizzy'], **kw), bd


S08_B1_CAM = {'pos': (1.0, 2.2, 19.0), 'target': (0.3, 11.0, 0.0), 'fov': 52}
S08_B2_UP = {'pos': (-0.2, 4.5, 17.0), 'target': (-0.2, 9.2, 1.6), 'fov': 52}
S08_B2_DOWN = {'pos': (-0.2, 3.8, 19.0), 'target': (-0.2, 4.4, 1.6), 'fov': 46}


def _s08_plane(cam, g, d_plane=None, at=(790, 320)):
    tp = g - CUE['s08_plane']
    if tp < 0:
        return []
    return SP.status_icon(cam, 'plane', g, at=at, size=0.6, pop=ease_out(tp / 0.25),
                          pulse=0.4) if d_plane is None else SP.status_icon(
        cam, 'plane', g, dir=d_plane, size=0.6, pop=ease_out(tp / 0.25), pulse=0.4)


def _s08_pill(g, y=212):
    tp = g - CUE['s08_plane']
    if tp < 0:
        return []
    return [{'kind': 'pill', 'xy': (540, y), 't': tp, 'text': 'AIRPLANE MODE', 'icon': 'plane',
             'color': ORANGE, 'scale': 0.72}]


def _walker8(g, x0, speed, z=1.9, style='cit5', yaw=90):
    x = x0 + speed * g
    pz = A.walk({'pos': (x, GY, z), 'yaw': yaw, 'face': 'bored'}, t=g, speed=1.5)
    return pz


def _s08_b1(t, g):
    base = S08_B1_CAM
    d = sun_dir(base, (330, 370))
    size = sun_size(base, d, 77, 300)
    tb = g - CUT['S08'][0]
    cam = dict(base)
    cam['pos'] = add(base['pos'], (0.5 * smooth(tb / 1.7), 0, -0.8 * smooth(tb / 1.7)))
    cam = punch(cam, g - CUE['s08_plane'], amt=0.05, dur=0.14)
    items = town()
    tr = min(g - CUE['s08_drop'] + 2.2, -0.05)      # the flock a little further along its path than in b2
    for b in B1_FLOCK:
        it, _ = _bird_items(tr, b)
        items += it
    items += SP.battery_sun(cam, 77, g, dir=d, size=size)
    items += _plane_dir_items(cam, base, g, (780, 370))
    return {'cam': cam, 'items': items, **SP.phone_look(77, g, center=(0, 0, 3), sun_dir=d),
            'overlay': _s08_pill(g), '_dbg': dbg(sun=sun_box(cam, d, size, 77),
                                                 birds=[tuple(round(float(v)) for v in project(cam, add(b['start'], (b['vel'][0] * tr, 0, 0)))[:2]) for b in B1_FLOCK])}


def _plane_dir_items(cam, base, g, at):
    tp = g - CUE['s08_plane']
    if tp < 0:
        return []
    dp = SP.aim_dir(base, *at)
    return SP.status_icon(cam, 'plane', g, dir=dp, size=0.6, pop=ease_out(tp / 0.25), pulse=0.3)


def _s08_b2(t, g):
    tr = g - CUE['s08_drop']
    # camera: looking up at the flock, then follows the highest bird down to the sidewalk
    k = smooth((tr - 0.12) / 0.75)
    cam = cam_lerp(S08_B2_UP, S08_B2_DOWN, k)
    tb = g - CUE['s08_b2']
    dr = smooth(tb / 2.2) * (1 - k)          # slow drift + push on the flock, handed over smoothly to the tilt
    cam['pos'] = add(cam['pos'], (0.5 * dr, 0, 0))
    cam['target'] = add(cam['target'], (0.5 * dr, 0, 0))
    cam['fov'] = cam['fov'] * (1 - 0.06 * dr)
    for j in range(3):
        cam = shake(cam, g - CUE['s08_bonk%d' % (j + 1)], amp=0.05, dur=0.15, seed=j)
    d = sun_dir(S08_B2_UP, (330, 370))
    size = sun_size(S08_B2_UP, d, 77, 300)
    items = town()
    dbgb = []
    for b in FLOCK:
        it, bd = _bird_items(tr, b)
        items += it
        dbgb.append(bd['phase'])
    # a citizen walks on through the fallen birds without looking
    pz = _walker8(g - CUE['s08_drop'], -4.6, 1.9, z=0.6, style='cit6')
    pz['head_pitch'] = 0
    items += A.avatar_items('cit6', pz)
    items += SP.battery_sun(cam, 77, g, dir=d, size=size)
    items += _plane_dir_items(cam, S08_B2_UP, g, (780, 370))
    ov = [] if tr > 0.3 else _s08_pill(g)
    for j in range(3):
        tj = g - CUE['s08_bonk%d' % (j + 1)]
        if 0 <= tj < 0.5:
            for b in FLOCK[2 * j:2 * j + 2]:
                x, y, _ = project(cam, (b['start'][0], GY + 0.3, b['start'][2]))
                ov.append({'kind': 'fx', 'name': 'stars', 'xy': (x, y - 60), 't': tj, 'size': 110})
    return {'cam': cam, 'items': items, **SP.phone_look(77, g, center=(0, 0, 3), sun_dir=d), 'overlay': ov,
            '_dbg': dbg(sun=sun_box(cam, d, size, 77), birds=dbgb)}


OX = -10.0                          # b3 sits in front of the gap between two houses: open sky for the sun
MAYOR = (-0.6 + OX, GY, 3.0)
MAYOR_YAW = 30.0
PERCH = (2.06 + OX, GY, 3.56)            # the bird the mayor helmets (stands under his reaching fist)
CRATE = (3.5 + OX, GY, 2.2)
S08_B3_CAM = {'pos': (-0.7 + OX, 2.0, 19.0), 'target': (-0.3 + OX, 4.8, 3.4), 'fov': 48}
HB_START = (-2.3 + OX, 9.5, 4.8)         # the helmeted bird dropping in beside him (lands on s08_helmet)
_BIRD_HELMET_OFS = tuple(v * BIRD_SCALE / 2.7 for v in (-0.074, 1.545, 0.128))   # helmet on a perched bird (yaw -30)


def _mayor_pose(tb, th):
    """Reach down with the helmet (anticipation up, fit, settle), then turn to the bird that bounced in."""
    up = smooth(tb / 0.25)                       # lifts the helmet a touch (anticipation)
    fit = smooth((tb - 0.25) / 0.4)              # reaches down onto the bird's head
    back = smooth((tb - 0.85) / 0.25)            # straightens, proud
    mp = {'pos': MAYOR, 'yaw': MAYOR_YAW, 'face': 'nervous_smile', 'head_pitch': 14, 'head_yaw': -10,
          'arm_l': (8, 6)}
    mp['bend'] = 16 * fit * (1 - back)
    mp['arm_r'] = (lerp(lerp(60, 72, up), 50, fit) * (1 - back) + 8 * back, 8.0)
    mp['head_pitch'] = lerp(10, 12, fit) * (1 - back) + 4 * back
    mp['blink'] = blink_at(tb, 2.9, 1.0)
    if th > 0.12:                                # looks at the helmeted bird that just bounced in
        k = overshoot((th - 0.12) / 0.2)
        mp['head_yaw'] = lerp(-10, -62, k)
        mp['face'] = 'stunned' if th < 0.35 else 'relieved'
    return mp, fit


def _s08_b3(t, g):
    base = S08_B3_CAM
    d = sun_dir(base, (450, 275))
    size = sun_size(base, d, 77, 270)
    tb = g - CUE['s08_b3']
    th = g - CUE['s08_helmet']
    cam = dict(base)
    cam['pos'] = add(base['pos'], (0, 0, -1.0 * smooth(tb / 2.2)))
    cam = shake(cam, th, amp=0.06, dur=0.2)
    items = town() + C.helmet_crate(CRATE, yaw=-15)
    mp, fit = _mayor_pose(tb, th)
    items += A.avatar_items('mayor', mp)
    placed = fit >= 1.0
    if not placed:
        H = np.asarray(A.hand_matrix('mayor', mp, 'r'), float)
        hm = np.asarray(P.held_m(H, (0, 0, 0), (0, -0.55, 0)), float)
        tgt = np.array(add(PERCH, _BIRD_HELMET_OFS))
        k = smooth((fit - 0.6) / 0.4)
        hm[:3, 3] = hm[:3, 3] * (1 - k) + tgt * k
        items += C.helmet(m=hm, scale=BIRD_SCALE)
    if placed:
        tp = tb - 0.65
        bird_kw = {'tilt': -12.0 * overshoot(tp / 0.25), 'look': -20.0}
    else:
        bird_kw = {'tilt': 14.0 * math.sin(2 * math.pi * 0.8 * tb)}
    items += C.helmet_bird(PERCH, (-30, 0, 0), g, flap=None, helmet=placed, scale=BIRD_SCALE,
                           dizzy=0.0 if placed else 0.9, **bird_kw)
    # the helmeted bird drops in on s08_helmet: bonk, bounce, sits up pleased
    ft = C.bird_drop_time(HB_START, GY)
    tr = g - (CUE['s08_helmet'] - ft)
    if tr > -0.05:
        bd = C.bird_drop(tr, HB_START, ground_y=GY, seed=11, helmet=True, yaw=20, scale=BIRD_SCALE)
        items += C.helmet_bird(bd['pos'], bd['rot'], g, flap=bd['flap'], helmet=True, scale=BIRD_SCALE,
                               squash=bd['squash'], dizzy=0.0, accent=(255, 80, 90), color=(120, 200, 255),
                               **bd['kw'])
    items += SP.battery_sun(cam, 77, g, dir=d, size=size)
    items += _plane_dir_items(cam, base, g, (790, 250))
    ov = []
    if 0 <= th < 0.5:
        x, y, _ = project(cam, (HB_START[0], GY, HB_START[2]))
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': (x, y - 20), 't': th, 'size': 130})
    return {'cam': cam, 'items': items, **SP.phone_look(77, g, center=MAYOR, sun_dir=d), 'overlay': ov,
            '_dbg': dbg(face=face_px(cam, 'mayor', mp), sun=sun_box(cam, d, size, 77),
                        hb=project(cam, (HB_START[0], GY, HB_START[2])), perch=project(cam, PERCH))}


def s08(t, g):
    if g < CUE['s08_b2']:
        return _s08_b1(t, g)
    if g < CUE['s08_b3']:
        return _s08_b2(t, g)
    return _s08_b3(t, g)


SHOTS = {'S05': s05, 'S06': s06, 'S07': s07, 'S08': s08}
