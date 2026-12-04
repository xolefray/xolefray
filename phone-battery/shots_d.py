"""shots_d.py - ACT D "your phone" (S13-S16): the fourth-wall turn.  Owner: ANIMATOR D.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT, every mouth flap from audio/words.json.
    S13  b1 intense close-up, eyes widen on "hit"  |  b2 slow uncanny dolly-out, phone bezel slides in on "phone"
         |  b3 hard 2-frame fov snap on "Your", Milo points at the lens, dead still            (town street, 61)
    S14  b1 medium, rigid arm to the upper right, red arrow pops on "corner" (sun parked left)
         |  b2 punch-in, squint, lean, two taps on the glass ("check", "it")
         |  b3 six citizens pop up (one per plip) staring hopefully into the lens; arrow bouncing   (street, 61)
    S15  b1 park medium, Milo beams + waves both arms (86)  |  b2 crowd cheers + confetti on "hero", statue still
         covered  |  b3 long-lens Milo -> whip to the statue, cloth whips off on "statue", sparkles, slow push
    S16  b1 pleading close, charger plug up on "charger" (red 14 dusk)  |  b2 lamp post + three flicker dips on
         s16_buzz1..3, nervous glances  |  b3 the dog barking -> FROZEN on "froze", spinner, Milo deadpan.

The narrator faces are 'eyes + talk mouth' variants registered into avatar._EXPR at import (additive keys
prefixed 'd_'; avatar.py itself is not edited): only the 'talk' mouth honours the `mouth` amount.
"""
import math
import json
import os

import numpy as np

from timing import CUT, CUE, FPS
from engine import project
import avatar as A
import props as P
import props2 as P2
import cast
import world
import critters as C
import set_town as T
import set_phone as SP
import set_park as K
import overlay as O

F = 1.0 / FPS
_D = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ narrator faces (eyes kept, mouth = talk)
_LOOKS = {
    'deadpan': ('deadpan', 'flat', 'flat'),
    'stunned': ('blank', 'flat_small', 'up'),
    'intense': ('oval', 'flat', 'stern'),
    'squint': ('squint', 'flat_small', 'stern'),
    'beam': ('happy_open', 'd_big', 'up'),
    'hope': ('sparkle', 'hope', 'worried_soft'),
    'worried': ('wide_dot', 'thin_frown', 'worried'),
    'nervous': ('pinpoint', 'flat_small', 'worried'),
}
for _k, (_e, _m, _b) in _LOOKS.items():
    A._EXPR.setdefault('d_' + _k, (_e, _m, _b))
    A._EXPR.setdefault('d_' + _k + '_t', (_e, 'talk', _b))

# ------------------------------------------------------------------ words -> mouth
with open(os.path.join(_D, 'audio', 'words.json')) as _f:
    _WORDS = [(float(w['s']), float(w['e'])) for w in json.load(_f) if w['shot'] in ('S13', 'S14', 'S15', 'S16')]


def mouth_at(g, lead=0.03):
    """0 in gaps; while a word sounds a syllable flap 0.25..0.95 (one open-close per ~0.15 s)."""
    gg = g + lead
    for s, e in _WORDS:
        if s <= gg < e:
            dur = e - s
            n = max(1, int(round(dur / 0.15)))
            syl = dur / n
            ph = ((gg - s) % syl) / syl
            return 0.25 + 0.7 * math.sin(math.pi * ph)
    return 0.0


def face(look, g, talk=True):
    """-> pose keys {'face', 'mouth'} for a narrator look at global time g."""
    m = mouth_at(g) if talk else 0.0
    if m > 0.04:
        return {'face': 'd_' + look + '_t', 'mouth': m}
    return {'face': 'd_' + look, 'mouth': None}


# ------------------------------------------------------------------ small maths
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


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def snap(t, dur=3 * F, over=0.12, settle=0.25):
    """0 -> 1 in `dur` with an overshoot of `over` that settles over `settle` s (pose changes, zoom punches)."""
    if t <= 0:
        return 0.0
    if t < dur:
        return ease_out(t / dur) * (1 + over)
    u = (t - dur) / settle
    if u >= 1:
        return 1.0
    return 1 + over * (1 - u) ** 2 * math.cos(math.pi * 1.5 * u)


def blink_at(t, period=3.1, phase=0.0):
    u = (t + phase) % period
    return math.sin(math.pi * u / 0.16) if u < 0.16 else 0.0


def bump(cam, t, amp=0.06, dur=0.14, seed=0.0):
    """Tiny decaying camera bump (taps, snaps)."""
    if t < 0 or t > dur:
        return cam
    k = (1 - t / dur) ** 2 * amp
    dy = k * math.cos(2 * math.pi * 18 * t + seed)
    dx = 0.5 * k * math.sin(2 * math.pi * 14 * t + 1.3 + seed)
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx, dy, 0))
    return c


# ------------------------------------------------------------------ camera rigs
def dir_vec(deg):
    a = math.radians(deg)
    return (math.sin(a), 0.0, math.cos(a))


def rig(subj, deg, dist, h, fov, pt, sy, side=0.0, look=None):
    """Camera `dist` from subj (feet) along the yaw `deg` (0 = +Z, 90 = +X), at height h.  Target = subj xz shifted
    `side` units along the camera's right; target height solved so world point pt lands at screen y = sy."""
    d = dir_vec(deg)
    pos = (subj[0] + d[0] * dist, h, subj[2] + d[2] * dist)
    fwd = (-d[0], -d[2])
    right = (-fwd[1], fwd[0])
    base = look or subj
    tx, tz = base[0] + right[0] * side, base[2] + right[1] * side
    lo, hi = -20.0, 40.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        y = project({'pos': pos, 'target': (tx, mid, tz), 'fov': fov}, pt)[1]
        if y > sy:
            hi = mid
        else:
            lo = mid
    return {'pos': pos, 'target': (tx, 0.5 * (lo + hi), tz), 'fov': fov}


def cam_lerp(a, b, k):
    c = {'pos': lerp(a['pos'], b['pos'], k), 'target': lerp(a['target'], b['target'], k),
         'fov': lerp(a['fov'], b['fov'], k)}
    return c


def face_px(cam, style, pose):
    a = project(cam, A.head_center(style, pose))
    b = project(cam, A.head_top(style, pose))
    return round(a[0]), round(a[1]), round(abs(a[1] - b[1]) * 2)


def sun(cam, pct, g, at=(540, 320), px=420, **kw):
    d = SP.aim_dir(cam, *at)
    size = px / max(1.0, SP.sun_px(cam, d, 1.0, pct)[2])
    return SP.battery_sun(cam, pct, g, dir=d, size=size, **kw), d, size


def sun_box(cam, d, size, pct):
    cx, cy, w, h = SP.sun_px(cam, d, size, pct)
    return (round(cx - w / 2), round(cy - h / 2), round(cx + w / 2), round(cy + h / 2))


def town(time_='day'):
    return list(T.town_items(time=time_)) + list(world.town_sky(mansion=False))


def out(cam, items, look, ov=(), **dbg):
    return {'cam': cam, 'items': items, **look, 'overlay': [o for o in ov if o], '_dbg': dbg}


def breathe(t, amp=0.025, rate=0.33, phase=0.0):
    return amp * math.sin(2 * math.pi * rate * t + phase)


# =================================================================== S13  (61, upright town street)
M13 = (0.0, 0.08, 7.0)
DEG13 = 82.0                    # camera sits down the street toward +X, Milo faces it
HC = lambda pos: (pos[0], pos[1] + 4.6, pos[2])   # head centre of a standing default-scale avatar


def _milo13(g, look, extra=None, blink=True):
    p = {'pos': M13, 'yaw': DEG13, 'look': (0.0, 0.0)}
    p.update(face(look, g))
    if blink:
        p['blink'] = blink_at(g - CUT['S13'][0], 3.3, 1.4)
    if extra:
        p.update(extra)
    return p


def _s13_cam_b1(g):
    k = smooth((g - CUT['S13'][0]) / (CUE['s13_b2'] - CUT['S13'][0]))
    return rig(M13, DEG13, lerp(9.8, 9.2, k), 4.9, 40, HC(M13), 1045)


def _s13_cam_b2(g):
    k = smooth((g - CUE['s13_b2']) / (CUE['s13_b3'] - CUE['s13_b2']))
    dist = lerp(9.2, 24.0, k)
    return rig(M13, DEG13, dist, lerp(4.9, 4.6, k), 40, HC(M13), lerp(1045, 960, k))


def _s13_cam_b3_end():
    return rig(M13, DEG13, 24.0, 4.6, 25.5, HC(M13), 1015, side=0.0)


def s13(t, g):
    items = town()
    if g < CUE['s13_b2']:
        cam = _s13_cam_b1(g)
        tw = g - CUE['s13_b1']
        widen = snap(g - (CUE['s13_b1'] + 0.32), 3 * F, 0.15)     # on "hit"
        look = 'stunned' if g >= CUE['s13_b1'] + 0.32 else 'intense'
        mp = _milo13(g, look, {'head_pitch': -3.0 * widen + 2.0, 'lift': breathe(tw)})
        s_items, d, size = sun(_s13_cam_b1(CUT['S13'][0]), 61, g, at=(540, 305), px=400)
        items += A.avatar_items('milo', mp) + s_items
        return out(cam, items, SP.phone_look(61, g, center=M13, sun_dir=d),
                   face=face_px(cam, 'milo', mp), sun=sun_box(cam, d, size, 61))
    if g < CUE['s13_b3']:
        cam = _s13_cam_b2(g)
        tw = g - CUE['s13_b2']
        mp = _milo13(g, 'stunned', {'lift': breathe(tw)})
        s_items, d, size = sun(cam, 61, g, at=(540, 305), px=400)      # glued: the dolly is uncanny, the sun is not
        items += A.avatar_items('milo', mp) + s_items
        tb = g - CUE['s13_phone']
        ov = [{'kind': 'bezel', 't': tb, 'k': clamp(tb / 0.4)}] if tb >= 0 else []
        return out(cam, items, SP.phone_look(61, g, center=M13, sun_dir=d), ov,
                   face=face_px(cam, 'milo', mp), sun=sun_box(cam, d, size, 61))
    # b3: hard 2-frame snap from the b2 end framing to the tight framing, dead still after
    ts = g - CUE['s13_b3']
    k = snap(ts, 2 * F, 0.06, 0.12)
    cam = cam_lerp(_s13_cam_b2(CUE['s13_b3'] - 1e-4), _s13_cam_b3_end(), k)
    kp = snap(ts, 2 * F, 0.10, 0.12)
    pt = A.point_at({'pos': M13, 'yaw': DEG13}, side='r', yaw=-22.0, pitch=-14.0)
    arm = lerp((0.0, 4.0), pt['arm_r'], kp)
    mp = _milo13(g, 'intense', {'arm_r': arm, 'head_yaw': 0.0, 'head_pitch': 0.0}, blink=False)
    ce = _s13_cam_b3_end()
    s_items, d, size = sun(ce, 61, g, at=(540, 305), px=400)
    items += A.avatar_items('milo', mp) + s_items
    return out(cam, items, SP.phone_look(61, g, center=M13, sun_dir=d),
               [{'kind': 'bezel', 't': g - CUE['s13_phone'], 'k': 1.0}],
               face=face_px(cam, 'milo', mp), sun=sun_box(cam, d, size, 61))




# =================================================================== S14  (61, same street, bezel gone)
M14 = (0.0, 0.08, 7.0)
DEG14 = 74.0
ARROW = {'kind': 'arrow', 'xy': (800, 300), 'angle': 315, 'size': 260, 'color': (255, 50, 64), 'bounce': 1.0}
SUN14 = dict(at=(250, 300), px=300)


def cpos(subj, deg, dx, dz):
    """World point dx units to the camera's right and dz units further from the camera than subj."""
    d = dir_vec(deg)
    fwd = (-d[0], -d[2])
    right = (-fwd[1], fwd[0])
    return (subj[0] + right[0] * dx + fwd[0] * dz, subj[1], subj[2] + right[1] * dx + fwd[1] * dz)


def _arrow(g):
    ta = g - CUE['s14_corner']
    return dict(ARROW, t=ta) if ta >= 0 else None


def _s14_cam_b1(g):
    k = smooth((g - CUT['S14'][0]) / (CUE['s14_b2'] - CUT['S14'][0]))
    return rig(M14, DEG14, lerp(16.5, 15.0, k), 4.6, 40, HC(M14), 1060, side=0.9)


def _s14_cam_b2(g):
    k = snap(g - CUE['s14_b2'], 4 * F, 0.10, 0.2)
    a = rig(M14, DEG14, 15.0, 4.6, 40, HC(M14), 1060, side=0.9)
    b = rig(M14, DEG14, 15.0, 4.8, 29, HC(M14), 1040, side=0.3)
    return cam_lerp(a, b, k)


def _s14_cam_b3(g):
    k = smooth((g - CUE['s14_b3']) / (CUT['S14'][1] - CUE['s14_b3']))
    return rig(M14, DEG14, lerp(16.0, 15.2, k), 4.5, 42, HC(M14), 1060, side=0.0)


# six citizens, one per plip (0.07 s apart from s14_percent): (style, dx, dz, mode, seed)
POPS = [('cit2', -2.3, 2.6, 'up'), ('cit5', 2.4, 2.8, 'up'), ('cit3', -3.6, 0.6, 'side'),
        ('cit7', 3.7, 0.8, 'side'), ('cit1', -1.5, 6.0, 'up'), ('cit6', 1.6, 6.4, 'up')]


def _pop_pose(i, g):
    st, dx, dz, mode = POPS[i]
    tp = g - (CUE['s14_percent'] + 0.07 * i)
    pos = cpos(M14, DEG14, dx, dz)
    p = {'pos': pos, 'yaw': DEG14 - dx * 2.0, 'face': 'hopeful', 'look': (0.0, 0.0),
         'blink': blink_at(g, 2.9 + 0.3 * i, 0.7 * i), 'head_pitch': -2.0}
    if tp < 0:
        return None
    k = snap(tp, 4 * F, 0.16, 0.3)
    if mode == 'up':
        p['lift'] = (k - 1.0) * 6.5 + 0.7 * k        # tiptoe-peek: heads clear of Milo's
        p['squash'] = 1.0 - 0.10 * math.sin(math.pi * clamp((tp - 4 * F) / 0.18))
        p['arm_l'] = (lerp(120, 20, clamp(tp / 0.35)), lerp(60, 18, clamp(tp / 0.35)))
        p['arm_r'] = (lerp(120, 20, clamp(tp / 0.35)), lerp(60, 18, clamp(tp / 0.35)))
    else:
        sgn = 1.0 if dx > 0 else -1.0
        d = dir_vec(DEG14)
        right = (d[2], -d[0])                  # camera right in world xz
        off = (1 - k) * 5.0 * sgn
        p['pos'] = (pos[0] + right[0] * off, pos[1], pos[2] + right[1] * off)
        p['roll'] = -sgn * 14.0 * k
        p['arm_l'] = (30, 10)
        p['arm_r'] = (30, 10)
    p['lift'] = p.get('lift', 0.0) + 0.04 * math.sin(2 * math.pi * 1.3 * g + i)
    return st, p


def s14(t, g):
    items = town()
    if g < CUE['s14_b2']:
        cam = _s14_cam_b1(g)
        ta = g - CUE['s14_b1'] - 0.42                           # arm starts on "look up"
        k = snap(ta, 4 * F, 0.12, 0.25)
        jab = 0.0
        tc = g - CUE['s14_corner']
        if 0 <= tc < 0.25:
            jab = 8.0 * math.sin(math.pi * tc / 0.25)
        mp = {'pos': M14, 'yaw': DEG14, 'arm_r': (lerp(0, 148 + jab, k), lerp(4, 58, k)),
              'head_yaw': 6.0 * k, 'head_pitch': -4.0 * k, 'blink': blink_at(g, 3.2, 1.0),
              'lift': breathe(g - CUT['S14'][0])}
        mp.update(face('intense', g))
        s_items, d, size = sun(_s14_cam_b1(CUT['S14'][0]), 61, g, **SUN14)
        items += A.avatar_items('milo', mp) + s_items
        return out(cam, items, SP.phone_look(61, g, center=M14, sun_dir=d), [_arrow(g)],
                   face=face_px(cam, 'milo', mp), sun=sun_box(cam, d, size, 61))
    if g < CUE['s14_b3']:
        cam = _s14_cam_b2(g)
        tb = g - CUE['s14_b2']
        lean = snap(tb, 4 * F, 0.12, 0.25)
        taps = (CUE['s14_b2'] + 0.515, CUE['s14_b2'] + 0.723)   # "check", "it" (word starts)
        tap = 0.0
        ov = [_arrow(g)]
        for j, tt in enumerate(taps):
            u = g - tt
            if -0.08 <= u < 0.12:
                tap = max(tap, math.sin(math.pi * (u + 0.08) / 0.2))
            if u >= 0:
                cam = bump(cam, u, amp=0.07, dur=0.15, seed=j)
        mp = {'pos': M14, 'yaw': DEG14, 'bend': 12.0 * lean + 4.0 * tap,
              'arm_r': (lerp(148, 96 + 6 * tap, lean), lerp(58, -14, lean)), 'arm_l': (8, 6),
              'head_pitch': -10.0 * lean, 'blink': 0.0}
        mp.update(face('squint', g))
        for j, tt in enumerate(taps):
            u = g - tt
            if 0 <= u < 0.4:
                fx = project(cam, A.hand_matrix('milo', mp, 'r')[:3, 3])
                ov.append({'kind': 'fx', 'name': 'shock', 'xy': (round(fx[0]), round(fx[1])), 't': u, 'size': 120})
        s_items, d, size = sun(_s14_cam_b2(CUE['s14_b2'] + 0.5), 61, g, **SUN14)
        items += A.avatar_items('milo', mp) + s_items
        return out(cam, items, SP.phone_look(61, g, center=M14, sun_dir=d), ov,
                   face=face_px(cam, 'milo', mp), sun=sun_box(cam, d, size, 61))
    cam = _s14_cam_b3(g)
    mp = A.shrug({'pos': M14, 'yaw': DEG14, 'head_pitch': -3.0, 'blink': blink_at(g, 3.0, 2.0),
                  'lift': breathe(g - CUT['S14'][0])}, k=0.55 * smooth((g - CUE['s14_b3']) / 0.15))
    mp.update(face('hope', g))
    items += A.avatar_items('milo', mp)
    n = 0
    for i in range(len(POPS)):
        r = _pop_pose(i, g)
        if r:
            items += A.avatar_items(r[0], r[1])
            n += 1
    s_items, d, size = sun(_s14_cam_b3(CUE['s14_b3']), 61, g, **SUN14)
    items += s_items
    return out(cam, items, SP.phone_look(61, g, center=M14, sun_dir=d), [_arrow(g)],
               face=face_px(cam, 'milo', mp), sun=sun_box(cam, d, size, 61), pops=n)


# =================================================================== S15  (park, green 86)
MP15 = K.PARK['milo']
MP15B = (-2.4, 0.03, 26.0)          # b2/b3: Milo on the front path, presenting the plaza behind him


def _yaw_to(src, dst):
    return math.degrees(math.atan2(dst[0] - src[0], dst[2] - src[2]))


CONF_FRONT = [(-6.0, 4.0, 16.0), (5.5, 4.5, 15.0), (0.5, 3.5, 19.0)]
CROWD_FRONT = [(-7.4, 0.0, 10.6), (7.0, 0.0, 10.8)]


def _park_crowd(g, cheer_t, cam):
    """Crowd at K.PARK['crowd'] (+ a front row at the plaza rim) facing the camera; arms up / clap on their own
    phases from cheer_t on."""
    it = []
    for i, spot in enumerate(list(K.PARK['crowd']) + CROWD_FRONT):
        st = cast.CITIZENS[i % len(cast.CITIZENS)]
        sx, sy_, dep = project(cam, add(spot, (0, 4.6, 0)))
        if dep <= 0 or sx < -120 or sx > 1200:
            continue
        yaw = _yaw_to(spot, cam['pos'])
        p = {'pos': spot, 'yaw': yaw, 'face': 'happy', 'blink': blink_at(g, 2.7 + 0.23 * i, 0.61 * i)}
        tc = g - cheer_t - 0.03 * (i % 5)
        if tc >= 0:
            p['face'] = 'laugh' if i % 2 else 'smile_big'
            if i % 3 == 0:
                p = A.clap(p, t=tc + 0.1 * i, rate=2.4)
            else:
                k = snap(tc, 4 * F, 0.12, 0.25)
                sw = 10.0 * math.sin(2 * math.pi * 2.2 * tc + i)
                p['arm_l'] = (lerp(0, 165 + sw, k), 20)
                p['arm_r'] = (lerp(0, 165 - sw, k), 20)
                p['lift'] = 0.35 * abs(math.sin(math.pi * 2.2 * tc + 0.5 * i)) * k
        it += A.avatar_items(st, p)
    return it


def _confetti(g, t0):
    it = []
    tc = g - t0
    if tc < 0:
        return it
    for j, pos in enumerate(list(K.PARK['confetti']) + CONF_FRONT):
        it += P.confetti(pos, tc, n=30, seed=11 + j, spread=3.6, floor=0.12, size=1.8)
    return it


def _milo15(g, cam, extra=None):
    p = {'pos': MP15, 'yaw': _yaw_to(MP15, cam['pos']), 'blink': blink_at(g, 3.4, 0.4), 'look': (0.0, 0.0)}
    p.update(face('beam', g))
    if extra:
        p.update(extra)
    return p


def _s15_cam_b1(g):
    k = smooth((g - CUT['S15'][0]) / (CUE['s15_b2'] - CUT['S15'][0]))
    hc = add(MP15, (0, 4.6, 0))
    return rig(MP15, 30.0, lerp(13.5, 12.5, k), 4.4, 46, hc, 1040)


def _s15_cam_b2(g):
    k = smooth((g - CUE['s15_b2']) / (CUE['s15_b3'] - CUE['s15_b2']))
    hc = add(MP15B, (0, 4.6, 0))
    pos = lerp((1.4, 8.6, 40.5), (1.3, 8.3, 39.3), k)
    d = math.hypot(pos[0] - MP15B[0], pos[2] - MP15B[2])
    return rig(MP15B, _yaw_to(MP15B, pos), d, pos[1], 48, hc, 1190, side=1.5)


STATUE_CAM_A = {'pos': (1.0, 1.2, 20.2), 'target': (0.0, 9.15, 0.0), 'fov': 50}
STATUE_CAM_B = {'pos': (1.0, 1.3, 19.0), 'target': (0.0, 9.3, 0.0), 'fov': 50}
WHIP_T0 = 0.26          # s after s15_b3 the whip starts (lands 4 frames later, before the cue)


def s15(t, g):
    if g < CUE['s15_b2']:
        cam = _s15_cam_b1(g)
        tw = g - CUT['S15'][0]
        k = snap(tw - 0.05, 4 * F, 0.12, 0.25)
        sw = 22.0 * math.sin(2 * math.pi * 1.9 * tw)
        mp = _milo15(g, cam, {'arm_l': (lerp(0, 158 + sw, k), 30), 'arm_r': (lerp(0, 158 - sw, k), 30),
                              'lift': 0.08 * abs(math.sin(2 * math.pi * 1.9 * tw))})
        s_items, d, size = sun(_s15_cam_b1(CUT['S15'][0]), 86, g, at=(540, 300), px=400)
        items = K.park_items(unveil=0.0, t=g) + A.avatar_items('milo', mp) + s_items
        return out(cam, items, SP.phone_look(86, g, center=MP15, sun_dir=d),
                   face=face_px(cam, 'milo', mp), sun=sun_box(cam, d, size, 86))
    if g < CUE['s15_b3']:
        cam = _s15_cam_b2(g)
        th = g - CUE['s15_hero']
        if 0 <= th < 0.2:
            cam = bump(cam, th, amp=0.10, dur=0.2)
        k = snap(th, 4 * F, 0.12, 0.25) if th >= 0 else 0.0
        sw = 14.0 * math.sin(2 * math.pi * 2.0 * max(th, 0))
        mp = _milo15(g, cam, {'pos': MP15B, 'yaw': _yaw_to(MP15B, cam['pos']), 'arm_l': (lerp(20, 170 + sw, k), 22), 'arm_r': (lerp(20, 170 - sw, k), 22),
                              'lift': 0.3 * k * abs(math.sin(math.pi * 2.0 * max(th, 0)))})
        s_items, d, size = sun(_s15_cam_b2(CUE['s15_b2']), 86, g, at=(300, 285), px=340)
        items = K.park_items(unveil=0.0, t=g) + A.avatar_items('milo', mp) + s_items
        items += _park_crowd(g, CUE['s15_hero'], cam) + _confetti(g, CUE['s15_hero'])
        return out(cam, items, SP.phone_look(86, g, center=(0, 0, 0), radius=36, sun_dir=d),
                   face=face_px(cam, 'milo', mp), sun=sun_box(cam, d, size, 86))
    tb = g - CUE['s15_b3']
    wa = rig(MP15B, _yaw_to(MP15B, (0.5, 0, 45.0)), 12.0, 4.6, 34, add(MP15B, (0, 4.6, 0)), 1090)
    u0 = (CUE['s15_statue'] - 0.15) - 0.0            # cloth starts 0.15 s before the cue
    unveil = clamp((g - u0) / 0.6)
    ov = []
    if tb < WHIP_T0:
        cam = wa
        mp = _milo15(g, cam, {'pos': MP15B, 'yaw': _yaw_to(MP15B, cam['pos']), 'arm_l': (20, 18),
                              'arm_r': (lerp(20, 120, snap(tb, 4 * F)), 40)})       # presents: "we just built..."

        items = K.park_items(unveil=0.0, t=g) + A.avatar_items('milo', mp)
        s_items, d, size = [], SP.aim_dir(cam, 540, 300), 1.0
        dbg = dict(face=face_px(cam, 'milo', mp))
    else:
        kw = smooth((tb - WHIP_T0) / (4 * F))
        ks = smooth((g - CUE['s15_statue']) / (CUT['S15'][1] - CUE['s15_statue']))
        dest = cam_lerp(STATUE_CAM_A, STATUE_CAM_B, ks)
        cam = cam_lerp(wa, dest, kw)
        if kw < 1:
            ov.append({'kind': 'fx', 'name': 'speed', 'xy': (540, 1100), 't': tb, 'dir': 'radial', 'strength': 1.0})
        sp_ = dict(A.hoist_overhead({'pos': K.PARK['statue_feet'], 'yaw': 0, 'scale': 1.3}),
                   arm_l=(178, -14), arm_r=(178, -14))
        items = K.park_items(unveil=unveil, t=g) + A.avatar_items('statue', sp_) + K.trophy_on_fists('statue', sp_)
        ts = g - CUE['s15_statue']
        if ts >= 0:
            for j, sp in enumerate(K.PARK['sparkles']):
                items += P.sparkle(sp, 0.9 + 0.25 * j, ts + 0.17 * j)
            ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 1000), 't': ts, 'color': 'gold', 'alpha': 0.55})
            cx, cy = project(cam, add(K.PARK['statue_feet'], (0, 4.4, 0)))[:2]
            for j, dx in enumerate((-230, 235)):
                ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': (round(cx + dx), round(cy - 60 + 90 * j)),
                           't': ts + 0.3 * j, 'size': 130, 'n': 3})
        s_items, d, size = sun(dest, 86, g, at=(250, 300), px=330)
        a = project(cam, A.head_top('statue', sp_)); b = project(cam, K.PARK['statue_feet'])
        dbg = dict(statue_px=round(abs(a[1] - b[1])), unveil=round(unveil, 2), sun=sun_box(cam, d, size, 86))
    items += s_items
    return out(cam, items, SP.phone_look(86, g, center=K.PARK['statue_base'], radius=40, sun_dir=d), ov, **dbg)


# =================================================================== S16  (red 14, dusk, flicker)
M16 = (-5.6, 0.08, 5.2)
DEG16 = 96.0
LAMP16 = (-10.8, 8.55, 2.25)
LAMPS = [(-49.0, 8.55, 2.25), (-10.8, 8.55, 2.25), (31.0, 8.55, 2.25),
         (-20.0, 8.55, 11.95), (20.0, 8.55, 11.95), (49.0, 8.55, 11.95)]
BUZZ = ('s16_buzz1', 's16_buzz2', 's16_buzz3')


def _dim16(g):
    """Screen brightness: slowly sinking over the shot, with a 3-frame dip to ~0.45 on every buzz."""
    a, b = CUT['S16']
    base = lerp(1.0, 0.84, smooth((g - a) / (b - a)))
    k = base
    for c in BUZZ:
        u = g - CUE[c]
        if -0.5 * F <= u < 3 * F:
            k = min(k, 0.45 if u < 2 * F else 0.62)
        elif 3 * F <= u < 5 * F:
            k = min(k, base * 0.85)
    return k


def _lamp_on(g):
    for c in BUZZ:
        u = g - CUE[c]
        if -0.5 * F <= u < 3 * F:
            return 0.0
    return 1.0


def _lamp_glows(g):
    on = _lamp_on(g)
    it = []
    if on > 0:
        for p in LAMPS:
            it.append(P.glow(p, 1.6, (255, 214, 140), 0.85 * on))
    return it


def _milo16(g, look, extra=None, cam=None):
    p = {'pos': M16, 'yaw': DEG16, 'blink': blink_at(g, 2.6, 0.9), 'look': (0.0, 0.0),
         'lift': breathe(g - CUT['S16'][0], 0.03, 0.5)}
    p.update(face(look, g))
    if extra:
        p.update(extra)
    return p


def _s16_cam_b1(g):
    k = smooth((g - CUT['S16'][0]) / (CUE['s16_b2'] - CUT['S16'][0]))
    return rig(M16, DEG16, lerp(12.5, 10.8, k), 4.8, 40, HC(M16), 1050, side=0.9)


def _s16_cam_b2(g):
    k = smooth((g - CUE['s16_b2']) / (CUE['s16_b3'] - CUE['s16_b2']))
    return rig(M16, DEG16 + 14.0, lerp(15.5, 14.8, k), 3.0, 46, HC(M16), 1180, side=1.8)


ARM_DOG = (30.0, 10.0)          # crouched, open palm down-out toward the dog
DOG16 = cpos(M16, DEG16, 3.1, -0.3)
DOGYAW = DEG16 - 32.0


def _milo16_crouch():
    p = A.crouch({'pos': M16, 'yaw': DEG16}, 1.0)
    p['head_pitch'] = -14.0
    return p


def _s16_cam_b3(g):
    k = smooth((g - CUE['s16_b3']) / (CUT['S16'][1] - CUE['s16_b3']))
    look = cpos(M16, DEG16, 1.9, -0.2)
    hc = A.head_center('milo', _milo16_crouch())
    return rig(look, DEG16 - 16.0, lerp(13.6, 13.0, k), 2.0, 44, hc, 900, side=-0.4)


def _dog_pose(g):
    tf = g - CUE['s16_froze']
    if tf >= 0:
        return C.dog_frozen({'pos': DOG16, 'yaw': DOGYAW})
    tb = g - CUE['s16_b3']
    return {'pos': DOG16, 'yaw': DOGYAW, 'bark': 0.5 + 0.5 * math.sin(2 * math.pi * 3.2 * tb),
            'wag': 2.5 * tb, 'paw': clamp(tb / 0.4), 'head_pitch': 4.0, 'head_yaw': 8.0}


def s16(t, g):
    items = town('gold') + _lamp_glows(g)
    ov = [{'kind': 'dim', 'k': _dim16(g)}]
    if g < CUE['s16_b2']:
        cam = _s16_cam_b1(g)
        tc = g - CUE['s16_charger']
        k = snap(tc + 3 * F, 4 * F, 0.14, 0.25)               # lands ON "charger"
        rattle = 4.0 * math.sin(2 * math.pi * 9 * tc) * clamp(1 - tc / 0.5) if tc > 0 else 0.0
        mp = _milo16(g, 'worried', {'arm_r': (lerp(0, 100 + rattle, k), lerp(4, 12, k)),
                                    'arm_l': (lerp(0, 30, smooth((g - CUT['S16'][0]) / 0.3)), -8),
                                    'head_pitch': -3.0, 'bend': 4.0})
        items += A.avatar_items('milo', mp)
        if k > 0:
            m = P.held_m(A.hand_matrix('milo', mp, 'r'), (DEG16 + 90, -80, 0), (0.0, 0.6, 0.3))   # side-on, tip up, cable trailing down
            items += P2.prop2('cable', m=m @ np.diag([1.5, 1.5, 1.5, 1.0]))
        s_items, d, size = sun(_s16_cam_b1(CUT['S16'][0]), 14, g, at=(540, 300), px=400)
        items += s_items
        return out(cam, items, SP.phone_look(14, g, center=M16, sun_dir=d), ov,
                   face=face_px(cam, 'milo', mp), sun=sun_box(cam, d, size, 14))
    if g < CUE['s16_b3']:
        cam = _s16_cam_b2(g)
        # nervous glance up at the lamp on each buzz, back to the lens in between
        gl = 0.0
        for c in BUZZ:
            u = g - CUE[c]
            if -0.05 <= u < 0.22:
                gl = max(gl, math.sin(math.pi * clamp((u + 0.05) / 0.27)))
        mp = _milo16(g, 'nervous', {'head_yaw': 14.0 * gl, 'head_pitch': -16.0 * gl,
                                    'look': (0.7 * gl, 0.8 * gl), 'arm_l': (20, 8), 'arm_r': (20, 8),
                                    'blink': 0.0})
        items += A.avatar_items('milo', mp)
        u1 = g - CUE['s16_buzz1']
        if u1 >= 0:
            cam = bump(cam, u1, 0.03, 0.12)
        s_items, d, size = sun(_s16_cam_b2(CUE['s16_b2']), 14, g, at=(300, 300), px=360)
        items += s_items
        lp = project(cam, LAMP16)
        return out(cam, items, SP.phone_look(14, g, center=M16, sun_dir=d), ov,
                   face=face_px(cam, 'milo', mp), sun=sun_box(cam, d, size, 14), lamp=(round(lp[0]), round(lp[1])))
    cam = _s16_cam_b3(g)
    dp = _dog_pose(g)
    tf = g - CUE['s16_froze']
    kp = snap(tf + 2 * F, 4 * F, 0.10, 0.2)
    mp = _milo16_crouch()
    mp.update({'blink': blink_at(g, 2.6, 0.9), 'look': (0.0, 0.0), 'arm_r': lerp((30.0, 4.0), ARM_DOG, kp)})
    mp.update(face('deadpan', g))
    items += A.avatar_items('milo', mp) + C.dog_items(dp)
    hx, hy = project(cam, C.dog_head(dp))[:2]
    if tf >= 0:
        ov.append({'kind': 'spinner', 'xy': (round(hx), round(hy) - 135), 't': tf, 'size': 160,
                   'color': (255, 206, 30)})
    s_items, d, size = sun(_s16_cam_b3(CUE['s16_b3']), 14, g, at=(540, 300), px=400)
    items += s_items
    feet = project(cam, DOG16)
    return out(cam, items, SP.phone_look(14, g, center=M16, sun_dir=d), ov,
               face=face_px(cam, 'milo', mp), dog=(round(hx), round(hy), round(feet[1] - hy)),
               sun=sun_box(cam, d, size, 14))


SHOTS = {'S13': s13, 'S14': s14, 'S15': s15, 'S16': s16}
