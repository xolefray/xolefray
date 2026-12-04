"""shots_e.py - S12 "the town tilts" and ACT E S17-S19 "the countdown".  Owner: ANIMATOR E.

Pure functions of (t, g); all sync from timing.CUE / CUT; mouth flaps from audio/words.json.
"""
import json
import math
import os

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, blob_shadow
import avatar as A
import cast
import world
import overlay as O
import critters as C
import set_town as T
import set_phone as SP
import set_park as K

F = 1.0 / FPS
DBG = {}            # measurements for the scratch tools (never read by the render path)

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audio', 'words.json')) as _f:
    WORDS = json.load(_f)


def _words(shot):
    return [(w['s'], w['e']) for w in WORDS if w['shot'] == shot]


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
    if isinstance(a, (tuple, list)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def settle(tt, amp=1.0, freq=2.6, damp=7.0):
    """damped oscillation starting at tt=0 (0 before)."""
    if tt <= 0:
        return 0.0
    return amp * math.exp(-damp * tt) * math.sin(2 * math.pi * freq * tt)


def pop_in(tt, dur=3 * F, over=0.12):
    """0 -> 1 in `dur` with an overshoot and settle (fast snaps)."""
    if tt <= 0:
        return 0.0
    if tt < dur:
        return ease_out(tt / dur) * (1 + over)
    return 1.0 + over * math.exp(-9 * (tt - dur)) * math.cos(2 * math.pi * 2.4 * (tt - dur))


def wob(g, seed, freq=1.0):
    """smooth deterministic noise -1..1."""
    return (math.sin(g * freq * 6.283 + seed * 1.7) * 0.6 + math.sin(g * freq * 13.1 + seed * 4.3) * 0.4)


def shake_cam(cam, g, amp, seed=0, freq=9.0):
    if amp <= 1e-4:
        return cam
    c = dict(cam)
    d = (amp * wob(g, seed, freq), amp * wob(g, seed + 7, freq * 1.13), 0.0)
    c['pos'] = tuple(p + o for p, o in zip(cam['pos'], d))
    c['target'] = tuple(p + o * 0.6 for p, o in zip(cam['target'], d))
    return c


def blinkv(g, period=3.1, ph=0.0):
    u = (g + ph) % period
    if u < 0.14:
        return math.sin(math.pi * u / 0.14)
    return 0.0


def flap(g, words, amp=0.9, rate=11.0):
    for s, e in words:
        if s - 0.02 <= g <= e:
            u = (g - s) / max(0.05, e - s)
            env = math.sin(math.pi * clamp(u)) ** 0.5
            return amp * env * (0.45 + 0.55 * abs(math.sin(math.pi * rate * (g - s) + 0.6)))
    return 0.0


def face_px(cam, style, pose):
    a = project(cam, A.head_center(style, pose))
    b = project(cam, A.head_top(style, pose))
    return round(a[0]), round(a[1]), round(abs(a[1] - b[1]) * 2) if not cam.get('roll') else round(
        math.hypot(a[0] - b[0], a[1] - b[1]) * 2)


def head_px(cam, style, pose):
    a = project(cam, A.head_center(style, pose))
    b = project(cam, A.head_top(style, pose))
    return a[0], a[1], math.hypot(a[0] - b[0], a[1] - b[1]) * 2


def sun(cam, pct, g, at=(540, 320), px=420, d=None, dist=None, **kw):
    """battery sun aimed at a pixel (or along d) sized to px wide for THIS camera. -> (items, dir)."""
    if d is None:
        d = SP.aim_dir(cam, *at)
    dk = {} if dist is None else {'dist': dist}
    size = px / max(1.0, SP.sun_px(cam, d, 1.0, pct, **dk)[2])
    DBG.setdefault('sun', [round(v) for v in SP.sun_px(cam, d, size, pct, **dk)])
    return SP.battery_sun(cam, pct, g, dir=d, size=size, **dk, **kw), d


def town(time_='day'):
    return list(T.town_items(time=time_)) + list(world.town_sky(mansion=False))


def B(c):
    """setup switch time for a beat cue: 2 frames before the word (the beat cut)."""
    return CUE[c] - 2 * F


def fr(cam, items, look, overlay=()):
    return {'cam': cam, 'items': items, **look, 'overlay': [o for o in overlay if o]}


# ================================================================== S12  the town tilts
TL = K.TILT
CAM12_UP = {'pos': (-3.8, 4.6, 45.0), 'target': (-3.8, 6.4, 27.0), 'fov': 44.0, 'roll': 0.0}
CAM12_TILT = {'pos': (-5.8, 6.6, 46.0), 'target': (-6.0, 7.4, 27.0), 'fov': 44.0, 'roll': 90.0}
TILT_DUR = 0.35


def _tilt_k(g):
    """roll fraction for the S12 b1 tilt: 0 before the cue, 1.06 overshoot at +0.35 s, settles to 1."""
    tt = g - CUE['s12_tilt']
    if tt <= 0:
        return 0.0
    if tt < TILT_DUR:
        u = tt / TILT_DUR
        return 1.06 * (u * u * (3 - 2 * u)) ** 1.3
    x = tt - TILT_DUR
    return 1.0 + 0.06 * math.exp(-5.0 * x) * math.cos(2 * math.pi * 1.8 * x)


def _hang(g, face='shocked', swing=1.0, **kw):
    s1 = math.sin(2 * math.pi * 0.9 * g)
    s2 = math.sin(2 * math.pi * 0.9 * g + 1.3)
    p = K.milo_hang_pose(face=face, leg_l=(8 + 15 * swing * s1, 6 + 6 * swing * s2),
                         leg_r=(-6 - 14 * swing * s2, -4 - 5 * swing * s1), bend=7 * swing * s1)
    p['blink'] = blinkv(g, 2.7, 0.4)
    p.update(kw)
    return p


def _s12_b1(t, g):
    T0 = CUE['s12_tilt']
    k = _tilt_k(g)
    kb = clamp(k)
    cam = {'pos': lerp(CAM12_UP['pos'], CAM12_TILT['pos'], kb), 'target': lerp(CAM12_UP['target'], CAM12_TILT['target'], kb),
           'fov': 44.0 - 4.0 * smooth((g - CUE['s12_b1']) / 1.4) * (1 - kb), 'roll': 90.0 * k}
    rumble = clamp((g - (T0 - 0.45)) / 0.45) * (1 if g < T0 else 0) * 0.07
    after = 0.32 * math.exp(-4.5 * max(0.0, g - T0 - TILT_DUR)) if g >= T0 + TILT_DUR * 0.8 else 0.0
    cam = shake_cam(cam, g, rumble + after, seed=12, freq=11.0)
    items = K.tilt_items(slide=0.0, t=g)
    if k < 0.42:
        nerv = clamp((g - (T0 - 0.45)) / 0.15)
        mp = {'pos': TL['milo_stand'], 'yaw': -8, 'face': 'shocked' if nerv > 0.5 else 'neutral',
              'arm_l': (10 + 25 * nerv, 18 + 20 * nerv), 'arm_r': (10 + 25 * nerv, 18 + 20 * nerv),
              'head_yaw': -25 * nerv + 6 * math.sin(g * 7) * nerv, 'blink': blinkv(g, 2.9),
              'look': (0.6 * nerv, 0.2 * nerv)}
        style_pose = mp
    else:
        style_pose = _hang(g, swing=1.0 + 0.6 * math.exp(-3 * max(0, g - T0 - 0.2)))
    items = items + A.avatar_items('milo', style_pose)
    # sun glued to the screen strip (a phone UI element); in front of the scenery after the roll
    s_items, d = sun(cam, 61, g, at=(700, 320) if k < 0.3 else (540, 320), px=400, dist=30.0 if k > 0.3 else None)
    DBG['face'] = face_px(cam, 'milo', style_pose)
    look = SP.phone_look(61, g, center=TL['milo_post'], sun_dir=SP.aim_dir(CAM12_UP, 700, 320))
    return fr(cam, items + s_items, look)


def _slide(g):
    """house slide value: eases in from the b2 cut, first impact exactly on s12_splash, then constant speed."""
    gs = CUE['s12_splash']
    s1 = TL['splash'][0][1]
    rate = (TL['splash'][1][1] - s1) / (CUE['sfx_s12_splash2'] - gs)
    g0 = B('s12_b2') - 0.45
    g = g + SLIDE_LEAD          # the toy house visibly meets the water ~0.15 s after its slide value says so
    if g >= gs:
        return s1 + rate * (g - gs)
    u = clamp((g - g0) / (gs - g0))
    return s1 * u ** 1.3


SPLASH_SIZES = (1.4, 0.8, 1.0, 0.7, 0.9)
SLIDE_LEAD = 0.15


def _splashes(g):
    s = _slide(g)
    gs = CUE['s12_splash']
    s1 = TL['splash'][0][1]
    rate = (TL['splash'][1][1] - s1) / (CUE['sfx_s12_splash2'] - gs)
    out = []
    for i, (pos, sv) in enumerate(TL['splash']):
        ti = gs + (sv - s1) / rate
        if g >= ti:
            out += K.splash_items(pos, g - ti, SPLASH_SIZES[i], up=(1.0, 0.0, 0.0))
    return out, s


def _s12_b2(t, g):
    tb = g - B('s12_b2')
    cam = {'pos': (-19.0, 10.0, 23.0), 'target': (-20.0, 3.0, -6.0), 'fov': 62.0 - 4.0 * smooth(tb / 1.4), 'roll': 90.0}
    ts = g - CUE['s12_splash']
    cam = shake_cam(cam, g, 0.5 * math.exp(-7 * ts) if ts > 0 else 0.0, seed=3, freq=10.0)
    sp, s = _splashes(g)
    items = K.tilt_items(slide=s, t=g) + sp + A.avatar_items('milo', _hang(g, swing=1.2))
    s_items, d = sun(cam, 61, g, at=(300, 330), px=380, dist=18.0)
    look = SP.phone_look(61, g, center=(-20, 0, -6), radius=40, sun_dir=d)
    return fr(cam, items + s_items, look)


# ---- the car (b3)
CAR_PITCH_PER_UNIT = 45.0 / 3.2


def _car_state(g):
    """car tumbling end over end down the tilted road (world -X), driver window to the camera."""
    g0 = B('s12_b3')
    tt = g - g0
    x0 = 14.0
    x = x0 - 13.0 * tt - 9.0 * tt * tt
    pitch = (x0 - x) * CAR_PITCH_PER_UNIT + 25.0
    y = C.car_rest_y(0.0, pitch) if hasattr(C, 'car_rest_y') else 0.0
    return (x, y, 7.0), -90.0, pitch


def _s12_b3(t, g):
    tt = g - B('s12_b3')
    pos, yaw, pitch = _car_state(g)
    cx = pos[0] + lerp(0.5, 6.0, clamp(tt / 1.45))
    cam = {'pos': (cx + 1.0, 6.6, 24.0), 'target': (cx, 6.6, 7.0), 'fov': 52.0, 'roll': 90.0}
    cam = shake_cam(cam, g, 0.06, seed=5, freq=7.0)
    items = K.tilt_items(slide=1.0, t=g) + C.car_items(pos, yaw, 0.0, pitch, t=g, spin=tt * 3)
    sp = C.car_driver_pose(pos, yaw, 0.0, pitch, wave=None, t=g * 2.2, head_yaw=60, face='panic',
                           mouth=0.8, blink=0.0)
    items += A.avatar_items('steve', sp)
    s_items, d = sun(cam, 61, g, at=(320, 330), px=380, dist=14.0)
    DBG['face'] = face_px(cam, 'steve', sp)
    look = SP.phone_look(61, g, center=pos, radius=35, sun_dir=d)
    return fr(cam, items + s_items, look)


def _s12_b4(t, g):
    cp, cy = TL['car_rest'], TL['yaw']['car_rest']
    cam = C.car_window_cam(cp, cy, 0, dist=14.0, ahead=1.2, up=0.3, fov=29)
    cam['roll'] = 90.0
    tb = g - CUE['s12_steve']
    wv = 0.0
    if 0.55 < tb < 1.35:
        wv = 0.5 - 0.5 * math.cos(2 * math.pi * (tb - 0.55) / 0.4)
    sp = C.car_driver_pose(cp, cy, roll=0, wave=0.3 * wv if tb > 0.5 else False, t=g, head_yaw=62, face='deadpan',
                           blink=blinkv(tb + 2.0, 10.0, 0.0) if tb < 0.6 else 0.0)
    items = K.tilt_items(slide=1.0, t=g) + C.car_items(cp, cy, roll=0) + A.avatar_items('steve', sp)
    DBG['face'] = face_px(cam, 'steve', sp)
    look = SP.phone_look(61, g, center=cp)
    return fr(cam, items, look)


CAM12_POST = {'pos': (-5.8, 7.8, 46.0), 'target': (-6.0, 7.6, 27.0), 'fov': 42.0, 'roll': 90.0}


def _s12_b5(t, g):
    tb = g - B('s12_b5')
    th = g - CUE['s12_horizontal']
    cam = dict(CAM12_POST)
    cam['fov'] = 42.0 - 3.0 * smooth(tb / 2.4)
    up = smooth((tb - 0.25) / 0.25)
    sigh = smooth((th - 0.35) / 0.3)
    hp = _hang(g, face='deadpan' if th > 0.3 else 'shocked', swing=0.35,
               look=(-1.0 * up, 0.3 * up), head_pitch=0.0)
    if sigh > 0:
        hp['blink'] = 0.45 * sigh
        hp['bend'] = hp.get('bend', 0) - 6 * sigh
    items = K.tilt_items(slide=1.0, t=g) + A.avatar_items('milo', hp)
    s_items, d = sun(cam, 61, g, at=(300, 330), px=380, dist=30.0)
    items += s_items
    ov = []
    if th >= 0:
        pk = pop_in(th, 4 * F, 0.15)
        items += SP.status_icon(cam, 'rotate', g, at=(260, 1000), size=1.3, pop=clamp(pk, 0, 1.15), dist=30.0)
        ov.append({'kind': 'pill', 'xy': (300, 1330), 't': th, 'text': 'ROTATE', 'icon': 'rotate', 'scale': 1.0})
    DBG['face'] = face_px(cam, 'milo', hp)
    look = SP.phone_look(61, g, center=TL['milo_post'], sun_dir=d)
    return fr(cam, items, look, ov)


def s12(t, g):
    if g < B('s12_b2'):
        return _s12_b1(t, g)
    if g < B('s12_b3'):
        return _s12_b2(t, g)
    if g < B('s12_b4'):
        return _s12_b3(t, g)
    if g < B('s12_b5'):
        return _s12_b4(t, g)
    return _s12_b5(t, g)


# ================================================================== ACT E street helpers
import props2 as P2
W17, W18, W19 = _words('S17'), _words('S18'), _words('S19')


def _yaw_to(pos, cam):
    return math.degrees(math.atan2(cam['pos'][0] - pos[0], cam['pos'][2] - pos[2]))


def _milo_talk(g, words, **kw):
    p = {'yaw': 0.0, 'mouth': flap(g, words), 'blink': blinkv(g, 2.6, 0.3), 'lift': 0.03 * math.sin(g * 4.1)}
    p.update(kw)
    return p


# ---- S17 b1: Milo lunges at the lens
CAM17A = {'pos': (0.4, 4.6, 21.0), 'target': (0.2, 6.6, 8.0), 'fov': 44.0}


def _s17_b1(t, g):
    tl = g - CUE['s17_wait']
    k = pop_in(tl, 3 * F, 0.16)
    z = 8.0 + 3.6 * k
    mp = _milo_talk(g, W17, pos=(0.0, 0.08, z), face='panic' if tl >= 0 else 'shocked', bend=14 * k,
                    arm_l=(10 + 78 * k, 4 + 10 * k), arm_r=(10 + 78 * k, 4 + 10 * k), sweat=1.5 * clamp(k),
                    head_pitch=-10 * k, look=(0.0, 0.15), blink=0.0)
    mp['yaw'] = _yaw_to(mp['pos'], CAM17A)
    jit = 0.05 * k
    mp['arm_l'] = (mp['arm_l'][0] + 6 * jit * wob(g, 1, 6), mp['arm_l'][1])
    mp['arm_r'] = (mp['arm_r'][0] + 6 * jit * wob(g, 2, 6), mp['arm_r'][1])
    cam = dict(CAM17A)
    cam['fov'] = 44.0 * (1 - 0.06 * k)
    cam = shake_cam(cam, g, 0.12 * math.exp(-6 * max(0.0, tl)) if tl >= 0 else 0.0, seed=17, freq=12)
    s_items, d = sun(cam, 58, g, at=(540, 300), px=420, dist=24.0)
    items = town() + A.avatar_items('milo', mp) + s_items
    DBG['face'] = face_px(cam, 'milo', mp)
    look = SP.phone_look(58, g, center=(0, 0, 9), sun_dir=d)
    return fr(cam, items, look)


# ---- S17 b2: the uncle frozen mid-jump, time-lapse
UNC = (5.0, 0.08, 1.6)
UNC_LIFT = 4.2
CAM17B = {'pos': (13.0, 4.6, 20.0), 'target': (4.6, 8.0, 1.6), 'fov': 54.0}
TL_DUR = 0.95


def _uncle_pose():
    return {'pos': UNC, 'yaw': 58.0, 'lift': UNC_LIFT, 'face': 'shocked', 'bend': 8.0, 'pitch': -6.0,
            'arm_l': (150.0, 48.0), 'arm_r': (70.0, -62.0), 'leg_l': (62.0, 12.0), 'leg_r': (-48.0, 8.0),
            'head_yaw': -12.0, 'head_pitch': -4.0, 'look': (-0.4, 0.1), 'blink': 0.0, 'mouth': 0.55}


UNCLE = _uncle_pose()


def _tl_u(g):
    return clamp((g - CUE['s17_six']) / TL_DUR)


def _warp(g):
    """walker clock: real time + 7x extra during the time-lapse."""
    return (g - CUE['s17_b2']) + 7.0 * TL_DUR * _tl_u(g)


WALKERS = [('cit3', -1.4, 1.0, 1.25, 1.2), ('cit6', -3.2, -1.0, 1.0, 4.4)]     # style, z, dir, speed, x phase


def _s17_b2(t, g):
    tb = g - B('s17_b2')
    u = _tl_u(g)
    cam = dict(CAM17B)
    cam['fov'] = 54.0 - 2.5 * smooth(tb / 4.0)
    items = town()
    # the frozen uncle + his shadow + the tiny puddle
    items += A.avatar_items('uncle', UNCLE)
    items += P2.prop2('puddle', pos=(UNC[0] + 0.6, 0.09, UNC[2]), scale=0.9)
    items.append(blob_shadow((UNC[0] + 0.3, 0.1, UNC[2]), 2.2, alpha=0.55))
    # bored walkers (fast-forward during the time-lapse)
    w = _warp(g)
    for i, (st, z, dr, sp, ph) in enumerate(WALKERS):
        span = 30.0
        x = ((ph + dr * sp * 1.9 * w + 15.0) % span) - 15.0 + UNC[0]
        wp = A.walk({'pos': (x, 0.08, z), 'yaw': 90.0 * dr, 'face': 'bored', 'blink': blinkv(g, 3.3, i)},
                    t=w * 1.0 + i * 0.37, speed=sp)
        items += A.avatar_items(st, wp)
    # the bird: flies in during the time-lapse, perches on his head
    top = A.head_top('uncle', UNCLE)
    if u > 0.45:
        v = clamp((u - 0.45) / 0.5)
        start = (top[0] + 9.0, top[1] + 6.0, top[2] + 3.0)
        pos = lerp(start, (top[0], top[1] - 0.05, top[2]), ease_out(v))
        if v < 1:
            items += C.helmet_bird(pos, (-120.0, 0, 0), g, flap=(g * 7.0) % 1.0, helmet=False, scale=2.4)
        else:
            items += C.helmet_bird(pos, (-60.0, 0, 0), g, flap=None, helmet=False, scale=2.4,
                                   look=0.3 * math.sin(g * 2.0))
    pct = int(round(58 - 3 * u))
    s_items, d = sun(cam, pct, g, at=(290, 300), px=380)
    items += s_items
    day = SP.phone_look(58, g, center=UNC, sun_dir=d)
    lk = day
    ov = []
    if u > 0:
        dusk = SP.phone_look(14, g, 'dusk', center=UNC, sun_dir=d)
        lk = SP.look_mix(day, dusk, math.sin(math.pi * u) ** 0.8)
        a = math.radians(360.0 * u)
        ld = lk['light']['dir']
        lk['light'] = dict(lk['light'], dir=(ld[0] * math.cos(a) - ld[2] * math.sin(a), ld[1],
                                             ld[0] * math.sin(a) + ld[2] * math.cos(a)))
    th = g - CUE['s17_six']
    if th > -F:
        ov.append({'kind': 'timelapse', 'xy': (735, 300), 't': max(0.0, th), 'hours': 6, 'k': u})
    DBG['face'] = face_px(cam, 'uncle', UNCLE)
    a1 = project(cam, top)
    b1 = project(cam, (UNC[0], 0.08, UNC[2]))
    DBG['uncle_px_tall'] = round(abs(b1[1] - a1[1]))
    f1 = project(cam, (UNC[0], UNC_LIFT, UNC[2]))
    DBG['uncle_body_px'] = round(abs(f1[1] - a1[1]))
    return fr(cam, items, lk, ov)


def s17(t, g):
    if g < B('s17_b2'):
        return _s17_b1(t, g)
    return _s17_b2(t, g)


# ================================================================== S18 / S19  the crowd
MILO18 = (0.0, 0.08, 9.0)
CROWD = [('grandma', -3.3, 6.0), ('neighbor', -1.7, 5.6), ('mayor', 1.8, 5.6), ('grocer', 3.4, 6.0),
         ('cit1', -4.3, 3.0), ('cit2', -2.5, 2.6), ('cit5', 0.0, 2.4), ('cit3', 2.5, 2.6), ('cit4', 4.4, 3.0)]
CAM18 = {'pos': (0.5, 7.4, 21.0), 'target': (0.3, 5.6, 6.0), 'fov': 52.0}


def _dim_look(g, center, d, day=0.45):
    return SP.look_mix(SP.phone_look(3, g, 'dim', center=center, sun_dir=d),
                       SP.phone_look(40, g, center=center, sun_dir=d), day)


def _crowd(g, cam, mode='look', k_up=None, skip=(), faces=None):
    """the townsfolk behind Milo. k_up(i) -> 0..1 look-up amount per person."""
    items, heads = [], []
    for i, (st, x, z) in enumerate(CROWD):
        if st in skip:
            continue
        pos = (x, 0.08, z)
        p = {'pos': pos, 'yaw': _yaw_to(pos, cam) + 4 * wob(g, i, 0.3), 'blink': blinkv(g, 2.4 + 0.37 * i, 0.61 * i),
             'lift': 0.04 * math.sin(g * 3.3 + i), 'face': (faces or {}).get(st, 'nervous_smile'),
             'look': (0.0, 0.0), 'arm_l': (8, 6), 'arm_r': (8, 6)}
        if mode == 'panic':
            p = A.flail(p, t=g + 0.21 * i, speed=1.7 + 0.13 * (i % 3))
            p['face'] = (faces or {}).get(st, 'panic' if i % 2 else 'scream')
        ku = k_up(i) if k_up else 0.0
        if ku:
            p['head_pitch'] = -30.0 * ku
            p['look'] = (0.0, 0.9 * clamp(ku))
            p['bend'] = -4.0 * ku
        items += A.avatar_items(st, p)
        heads.append((st, p))
    return items, heads


def _snap_up(g, c, delay):
    tt = g - c - delay
    if tt <= 0:
        return 0.0
    return pop_in(tt, 4 * F, 0.12)


def _s18_b1(t, g):
    tb = g - B('s18_b1')
    cam = dict(CAM18)
    cam['fov'] = 52.0 - 2.0 * smooth(tb / 2.0)
    mp = _milo_talk(g, W18, pos=MILO18, face='nervous_smile', arm_l=(12, 8), arm_r=(12, 8))
    mp['yaw'] = _yaw_to(MILO18, cam)
    tc = g - CUE['s18_comment']
    if tc > 0:      # points down at the comment box
        k = pop_in(tc, 4 * F, 0.1)
        mp['arm_r'] = (12 + 40 * k, 8 - 10 * k)
        mp['head_pitch'] = 6 * clamp(k)
    s_items, d = sun(cam, 3, g, at=(540, 290), px=400, dist=20.0)
    c_items, _ = _crowd(g, cam)
    items = town() + A.avatar_items('milo', mp) + c_items + s_items
    ov = []
    if tc > -F:
        ov.append({'kind': 'comment', 'xy': (520, 1470), 't': max(0.0, tc), 'text': 'my battery: __%', 'width': 820})
    DBG['face'] = face_px(cam, 'milo', mp)
    DBG['crowd'] = [face_px(cam, st, p) for st, p in _crowd(g, cam)[1]][:3]
    return fr(cam, items, _dim_look(g, MILO18, d), ov)


CAM18B = {'pos': (0.4, 5.2, 21.0), 'target': (0.2, 6.8, 6.0), 'fov': 50.0}


def _s18_b2(t, g):
    tb = g - B('s18_b2')
    cam = dict(CAM18B)
    cam['fov'] = 50.0 - 4.0 * smooth(tb / 2.0)
    L = CUE['s18_live']
    ku = lambda i: _snap_up(g, L, 0.02 * (i % 3))
    mk = _snap_up(g, L, 0.28)
    mp = _milo_talk(g, W18, pos=MILO18, face='nervous_smile' if mk <= 0 else 'horrified', arm_l=(12, 8), arm_r=(12, 8))
    mp['yaw'] = _yaw_to(MILO18, cam)
    if mk > 0:
        mp['head_pitch'] = -30 * mk
        mp['look'] = (0.0, 0.9 * clamp(mk))
    elif g > L:
        mp['look'] = (-0.6, 0.3)       # glances at the others first
    s_items, d = sun(cam, 3, g, at=(540, 290), px=400, dist=20.0)
    c_items, _ = _crowd(g, cam, k_up=ku, faces={st: ('horrified' if g > L else 'nervous_smile') for st, _, _ in CROWD})
    items = town() + A.avatar_items('milo', mp) + c_items + s_items
    DBG['face'] = face_px(cam, 'milo', mp)
    return fr(cam, items, _dim_look(g, MILO18, d))


def s18(t, g):
    if g < B('s18_b2'):
        return _s18_b1(t, g)
    return _s18_b2(t, g)


# ---- S19
def _s19_b1(t, g):
    tb = g - B('s19_b1')
    t1 = g - CUE['s19_one']
    cam = dict(CAM18B)
    cam['fov'] = (46.0 - 2.0 * smooth(tb / 0.95)) * (1 - (0.16 * pop_in(t1, 3 * F, 0.15) if t1 > 0 else 0.0))
    if t1 > 0:          # punch toward Milo's face, not the sky
        kp = clamp(pop_in(t1, 3 * F, 0.15))
        cam['target'] = (cam['target'][0], cam['target'][1] - 1.3 * kp, cam['target'][2])
    cam = shake_cam(cam, g, 0.25 * math.exp(-4 * t1) if t1 > 0 else 0.0, seed=19, freq=13)
    up = 1.0 if t1 < 0 else 1.0 - clamp(pop_in(t1, 3 * F, 0.1))     # still staring up from S18, snap to the lens on 'one'
    mp = _milo_talk(g, W19, pos=MILO18, face='pinpoint' if t1 >= 0 else 'horrified', arm_l=(12, 8), arm_r=(12, 8))
    mp['yaw'] = _yaw_to(MILO18, cam)
    mp['head_pitch'] = -26 * up
    mp['look'] = (0.0, 0.9 * up)
    if t1 >= 0:
        k = pop_in(t1, 3 * F, 0.15)
        mp.update(arm_l=(12 + 20 * k, 30 * k), arm_r=(12 + 20 * k, 30 * k), sweat=2.0, blink=0.0)
    s_items, d = sun(cam, 1 if t1 >= 0 else 3, g, at=(540, 290), px=400, dist=20.0, prev=3 if t1 >= 0 else None,
                     since=t1 if t1 >= 0 else None)
    faces = {st: ('shocked' if t1 >= 0 else 'horrified') for st, _, _ in CROWD}
    c_items, _ = _crowd(g, cam, k_up=lambda i: up, faces=faces)
    items = town() + A.avatar_items('milo', mp) + c_items + s_items
    ov = []
    if t1 >= 0:
        ov.append({'kind': 'tint', 'color': (255, 40, 50), 'alpha': 0.42 * math.exp(-5 * t1) + 0.08 * (0.5 + 0.5 * math.sin(g * 26))})
    DBG['face'] = face_px(cam, 'milo', mp)
    return fr(cam, items, _dim_look(g, MILO18, d), ov)


# ---- the giant cable hauled across the street
CARRIERS = ('cit6', 'cit7', 'cit8')
CABLE_Z = 1.2
CABLE_R = 0.8


def _cable_items(pts):
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float)
        v = b - a
        L = float(np.linalg.norm(v))
        if L < 1e-3:
            continue
        y = v / L
        x = np.cross(y, [0.0, 0.0, 1.0]) if abs(y[2]) < 0.9 else np.cross(y, [1.0, 0.0, 0.0])
        x /= np.linalg.norm(x)
        z = np.cross(x, y)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, (a + b) / 2
        out.append({'kind': 'cyl', 'radius': CABLE_R, 'height': L + 0.25, 'segments': 14, 'color': (246, 246, 242), 'm': M})
    return out


def _plug_items(p, sx=-1.0):
    """giant charger plug head: chunky white body, a collar, and two big metal prongs pointing along sx."""
    x, y, z = p
    out = [{'kind': 'box', 'size': (2.6, 2.3, 2.1), 'bevel': True, 'color': (250, 250, 247), 'pos': (x + sx * 1.3, y, z)},
           {'kind': 'box', 'size': (0.5, 1.7, 1.6), 'bevel': True, 'color': (222, 224, 230), 'pos': (x + sx * 2.75, y, z)},
           {'kind': 'cyl', 'radius': 0.95, 'height': 0.8, 'segments': 18, 'color': (236, 236, 232),
            'pos': (x - sx * 0.15, y, z), 'rot': (0, 0, 90)}]
    for dz in (-0.45, 0.45):
        out.append({'kind': 'box', 'size': (2.2, 0.5, 0.34), 'bevel': False, 'color': (150, 158, 176),
                    'pos': (x + sx * 4.0, y + 0.0, z + dz * 1.25), 'emit': 0.1})
    return out


def _haul(g, cam):
    """three citizens running the giant cable end across the street (right -> left, behind Milo's side)."""
    gc = CUE['s19_cable']
    lead = 3.0 - 2.2 * (g - gc)           # leader x: just right of centre on 'cable'
    items, carry = [], []
    for i, st in enumerate(CARRIERS):
        x = lead + 3.2 * i
        p = A.run({'pos': (x, 0.08, CABLE_Z - 0.9), 'yaw': -90.0, 'face': 'strain' if i else 'panic'},
                  t=g + 0.3 * i, speed=1.3)
        p.update(arm_l=(42.0, 16.0), arm_r=(42.0, -16.0), head_yaw=62.0, bend=10.0)
        items += A.avatar_items(st, p)
        hl = A.hand_matrix(st, p, 'l')[:3, 3]
        hr = A.hand_matrix(st, p, 'r')[:3, 3]
        carry.append(tuple((hl + hr) / 2 + np.array([0.0, 0.35, 0.9])))
    # cable: plug ahead of the leader, through each carrier's hands, sagging between, trailing off right
    pts = [carry[0]]
    for a, b in zip(carry[:-1], carry[1:]):
        for j in (1, 2):
            u = j / 3.0
            q = lerp(a, b, u)
            pts.append((q[0], q[1] - 0.6 * math.sin(math.pi * u), q[2]))
        pts.append(b)
    tail = carry[-1]
    for j in range(1, 5):
        pts.append((tail[0] + 3.0 * j, max(0.7, tail[1] - 1.6 * j), tail[2]))
    items += _cable_items(pts) + _plug_items((carry[0][0] - 0.6, carry[0][1], carry[0][2]))
    return items


CAM19B = {'pos': (0.4, 5.0, 21.0), 'target': (0.3, 6.4, 6.0), 'fov': 50.0}
CAM19H = {'pos': (0.0, 3.6, 19.5), 'target': (0.0, 5.4, 0.3), 'fov': 52.0}
HAUL_CUT = 0.22          # the haul setup starts this long before the 'cable' cue


def _s19_b2a(t, g):
    """'No, no,': Milo waving both rigid arms at the lens, the crowd flailing behind, the picture flickering."""
    tb = g - B('s19_b2')
    cam = dict(CAM19B)
    cam['fov'] = 50.0 - 3.0 * smooth(tb / 0.7)
    cam = shake_cam(cam, g, 0.06, seed=4, freq=8)
    mp = _milo_talk(g, W19, pos=MILO18, face='panic', sweat=2.0, blink=0.0)
    mp['yaw'] = _yaw_to(MILO18, cam)
    a = 2 * math.pi * 2.6 * g
    mp['arm_l'] = (150 + 24 * math.sin(a), 26 + 14 * math.sin(a))
    mp['arm_r'] = (150 + 24 * math.sin(a + math.pi), 26 + 14 * math.sin(a + math.pi))
    mp['roll'] = 3 * math.sin(a * 0.5)
    s_items, d = sun(cam, 1, g, at=(540, 290), px=400, dist=20.0)
    c_items, _ = _crowd(g, cam, mode='panic')
    items = town() + A.avatar_items('milo', mp) + c_items + s_items
    ov = [{'kind': 'dim', 'k': max(0.4, O.dim_flicker(g, 0.2 + 0.1 * clamp(tb / 0.7), seed=191))}]
    DBG['face'] = face_px(cam, 'milo', mp)
    return fr(cam, items, _dim_look(g, MILO18, d), ov)


def _s19_b2b(t, g):
    """'grab the cable- plug it in-': three citizens run the giant cable end across the street."""
    tb = g - (CUE['s19_cable'] - HAUL_CUT)
    cam = dict(CAM19H)
    cam['fov'] = 52.0 - 2.0 * smooth(tb / 1.1)
    cam = shake_cam(cam, g, 0.05, seed=6, freq=8)
    s_items, d = sun(cam, 1, g, at=(540, 290), px=400, dist=20.0)
    items = town() + s_items + _haul(g, cam)
    ov = [{'kind': 'dim', 'k': max(0.4, O.dim_flicker(g, 0.3 + 0.15 * clamp(tb / 1.1), seed=192))}]
    DBG['face'] = face_px(cam, CARRIERS[0], {'pos': (0, 0, 0)})
    return fr(cam, items, _dim_look(g, (0, 0, 1), d), ov)


def _s19_b2(t, g):
    if g < CUE['s19_cable'] - HAUL_CUT:
        return _s19_b2a(t, g)
    return _s19_b2b(t, g)


CAM19C = {'pos': (0.3, 5.4, 21.0), 'target': (0.2, 4.2, 8.6), 'fov': 56.0}
MILO19C = (0.0, 0.08, 8.6)
OFF_LINES = ['COMMENT YOUR', '*BATTERY %*']


def _blink_center(seed, t_from=1.0):
    """first time >= t_from at which the 'eyes' overlay for this seed is fully shut (deterministic scan)."""
    tt = t_from
    while tt < 12.0:
        b, _, _ = O._eye_state(tt, seed, (0.0, 0.0))
        if b > 0.97:
            return tt
        tt += 0.004
    return t_from


def _s19_b3_pose(g, cam, off):
    mp = _milo_talk(g, W19, pos=MILO19C, face='scream', sweat=2.5, blink=0.0)
    mp['yaw'] = _yaw_to(MILO19C, cam)
    gg = min(g, CUE['s19_off'])
    a = 2 * math.pi * 3.0 * gg
    mp['arm_l'] = (168 + 6 * math.sin(a), 24 + 4 * math.sin(a * 1.3))
    mp['arm_r'] = (168 + 6 * math.sin(a + 1.0), 24 + 4 * math.sin(a * 1.1))
    mp['mouth'] = 1.0 if not off else 0.0
    if off:
        mp['face'] = 'off'
    return mp


EYE_SEEDS = {}
DARK_EYES = [(236, 792, 70), (770, 786, 78), (868, 940, 66), (168, 1016, 100), (806, 1112, 104),
             (318, 1236, 120), (668, 1300, 128), (150, 1420, 88), (486, 1462, 94), (850, 1440, 82)]


def _eyes_t(seed, te):
    """remap the eyes clock so each pair blinks once ~0.15 s after the cut."""
    if seed not in EYE_SEEDS:
        EYE_SEEDS[seed] = _blink_center(seed)
    return EYE_SEEDS[seed] - 0.08 + (te - 0.17 - 0.012 * (seed % 5))


def _s19_b3(t, g):
    toff = g - CUE['s19_off']
    off = toff >= 0
    cam = dict(CAM19C)
    tb = g - B('s19_b3')
    if not off:
        cam['fov'] = 56.0 - 3.0 * smooth(tb / 1.3)
        cam = shake_cam(cam, g, 0.08 + 0.06 * clamp(tb / 1.3), seed=9, freq=14)
    else:
        cam['fov'] = 53.0
    mp = _s19_b3_pose(g, cam, off)
    c_items, heads = _crowd(g if not off else CUE['s19_off'], cam, mode='panic',
                            skip=('neighbor', 'cit5', 'cit2', 'cit3', 'mayor', 'grandma', 'cit4', 'cit1'),
                            faces={'grocer': 'off', 'cit1': 'off'} if off else None)
    if not off:
        s_items, d = sun(cam, 1, g, at=(540, 290), px=400, dist=14.0)
        items = town() + A.avatar_items('milo', mp) + c_items + s_items
        st = 0.45 + 0.45 * clamp(tb / 1.3)
        ov = [{'kind': 'dim', 'k': max(0.3, O.dim_flicker(g, st, seed=193))}]
        DBG['face'] = face_px(cam, 'milo', mp)
        return fr(cam, items, _dim_look(g, MILO19C, d, day=0.35), ov)
    # ---- LIGHTS OUT (hard cut, no fade).  0% = the screen is OFF: pure black, only the eyes of the whole
    # crowd where their heads were (Brian's note after the first cut: no town, no battery, no end card).
    _, d = sun(cam, 0, g, at=(540, 290), px=400, dist=14.0)
    look = SP.phone_look(0, g, 'off', center=MILO19C, sun_dir=d)
    # Milo's eyes stay exactly where his head was at the cut; the crowd's eyes are staged around him (in the dark
    # the layout is free): small = far, big = near, all inside x 100-950 / y 740-1540.
    x, y, h = head_px(cam, 'milo', mp)
    spots = [(round(x), round(y + 0.06 * h), round(h * 0.44))] + DARK_EYES
    pairs = []
    te = toff
    for i, (x, y, size) in enumerate(spots):
        seed = 3 + i
        before = te < 0.17
        lk = (0.0, 0.0) if not before else ((0.55, 0.5) if i == 0 else (0.5 * ((i % 3) - 1), 0.5))
        pairs.append((x, y, size, seed, lk))
    ov = [{'kind': 'tint', 'color': (0, 0, 0), 'alpha': 1.0}]
    for (x, y, size, seed, lk) in pairs:
        ov.append({'kind': 'eyes', 't': max(0.4, _eyes_t(seed, te)), 'pairs': [(x, y, size, seed, lk)]})
    DBG['eyes'] = pairs
    return fr(cam, [], look, ov)


def s19(t, g):
    if g < B('s19_b2'):
        return _s19_b1(t, g)
    if g < B('s19_b3'):
        return _s19_b2(t, g)
    return _s19_b3(t, g)


SHOTS = {'S12': s12, 'S17': s17, 'S18': s18, 'S19': s19}
