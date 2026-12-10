"""shots_a.py - ACT A, S01-S02: the hook (carried frozen kid, a kid freezing at 0 %, carried off like furniture)
and Milo's first appearance at his locker (18 %, Maya's text).  Owner: ANIMATOR A.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT or from audio/words.json (word starts).
"""
import json
import math
import os

from timing import CUT, CUE, FPS
from world import look
import avatar as A
import props as P
import overlay as O
import set_school as H
import cast
from engine import project

F = 1.0 / FPS
HALL = H.HALL

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audio', 'words.json')) as _f:
    _WORDS = json.load(_f)


def WORD(shot, word):
    """start time (global s) of the first occurrence of `word` in `shot` (from the narration alignment)."""
    for w in _WORDS:
        if w['shot'] == shot and w['w'].strip('.,?!—\'"').lower() == word.lower():
            return float(w['s'])
    raise KeyError((shot, word))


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


def overshoot(x, amt=0.12):
    """0 -> 1 with a little overshoot and settle (snappy pose changes / zoom punches)."""
    x = clamp(x)
    if x >= 1:
        return 1.0
    return 1 - math.exp(-6 * x) * math.cos(9 * x) * (1 - x) + amt * math.sin(math.pi * x) * (1 - x)


def punch(t, dur=4 * F, amt=1.0, settle=0.35):
    """0 before t=0; snaps to amt over `dur` with a small overshoot, settles over `settle` s."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return amt * 1.12 * (1 - (1 - u) ** 2)
    u = t - dur
    return amt * (1.0 + 0.12 * math.exp(-u / settle * 4.0) * math.cos(2 * math.pi * u / settle * 0.8))


def spring(t, freq=3.0, damp=5.0):
    if t < 0:
        return 0.0
    return math.exp(-damp * t) * math.cos(2 * math.pi * freq * t)


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def sub(a, b):
    return tuple(float(x) - float(y) for x, y in zip(a, b))


def scl(a, k):
    return tuple(float(x) * k for x in a)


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


def blink_at(t, period=3.1, phase=0.0):
    u = (t + phase) % period
    if u < 0.18:
        return math.sin(math.pi * u / 0.18)
    return 0.0


def flap(t, rate=4.5, lo=0.15, hi=0.85, phase=0.0):
    """talking mouth 0..1."""
    v = 0.5 + 0.5 * math.sin(2 * math.pi * rate * t + phase) * math.cos(2 * math.pi * rate * 0.37 * t + 1.1)
    return lo + (hi - lo) * abs(v * 2 - 1) ** 0.7


def face_px(cam, style, pose):
    """(head centre px, head height px [1.2-unit head], hair-top y px)."""
    hc = A.head_center(style, pose)
    ht = A.head_top(style, pose)
    sc = float(pose.get('scale', 1.0)) * float(cast.STYLES[style].get('scale', 1.0))
    c = project(cam, hc)
    a = project(cam, add(hc, (0, 0.6 * sc, 0)))
    b = project(cam, add(hc, (0, -0.6 * sc, 0)))
    tp = project(cam, ht)
    return (round(c[0]), round(c[1])), round(abs(b[1] - a[1])), round(tp[1])


def dbg(fr, **kw):
    fr['_dbg'] = kw
    return fr


def bdg(o):
    return o and (tuple(round(v) for v in o['xy']), round(o['scale'], 2))


def _rect_of_badge(o, pad=10):
    w, h = O.badge_size(o['pct'], o['scale'])
    x, y = o['xy']
    return (x - w / 2 - pad, y - h / 2 - pad, x + w / 2 + pad, y + h / 2 + pad)


def _hits(r, rects):
    return any(not (r[2] < q[0] or r[0] > q[2] or r[3] < q[1] or r[1] > q[3]) for q in rects)


def thin_crowd_badges(crowd, keep_out, cap=4):
    """crowd badges that do not touch the hero rects (badges, faces) nor each other; at most cap, nearest first."""
    out, rects = [], list(keep_out)
    for o in sorted([o for o in crowd if o], key=lambda o: o['depth']):
        r = _rect_of_badge(o, 6)
        if _hits(r, rects):
            continue
        out.append(o)
        rects.append(r)
        if len(out) >= cap:
            break
    return O.sort_badges(out)


def face_rect(cam, style, pose, pad=1.0):
    (cx, cy), hpx, top = face_px(cam, style, pose)
    return (cx - 0.6 * hpx * pad, top - 10, cx + 0.6 * hpx * pad, cy + 0.55 * hpx)


def _crowd_items(cam, zmax, t, badges=True, exclude=(), stride=1):
    """background students at HALL crowd spots with z < zmax (never near the lens), own idle phases."""
    items, ov = [], []
    ys = HALL['yaw']['crowd_spots']
    for i, sp in enumerate(HALL['crowd_spots']):
        if sp[2] >= zmax or i in exclude:
            continue
        st = cast.STUDENTS[(i * 5 + 3) % 12]
        ph = i * 0.37
        p = {'pos': sp, 'yaw': ys[i], 'face': ('happy', 'smile_big', 'talk', 'laugh')[i % 4],
             'head_yaw': 8 * math.sin(0.8 * t + ph), 'lift': 0.04 * abs(math.sin(2.1 * t + ph)),
             'blink': blink_at(t, 2.7 + (i % 3) * 0.4, ph), 'mouth': flap(t + ph, 3.5) if i % 4 == 2 else None}
        if p['mouth'] is None:
            del p['mouth']
        if i % 5 == 1:
            p = A.wave(p, t + ph, 'r')
        items += A.avatar_items(st, p)
        if badges and i % stride == 0:
            ov.append(O.battery_badge(cam, st, p, 85 + (i * 7) % 15, t + i * 0.13))
    return items, ov


# ====================================================================== S01
# ---------------------------------------------------------------- b1: the carried frozen kid (hook)
C1_Z0 = -35.0          # group floor z at g = 0 (walks toward +Z, toward the camera)
C1_V = 1.25 * 1.1      # units/s (matches the walk stride)
C1_XA, C1_XB = -1.55, 1.55     # carriers, shoulder to shoulder
C1_PLANK = (0.45, 2.35, 1.85)  # kid's body centre relative to the group floor point (x, y, z): low, head out right


C1_FOV, C1_CAMY, C1_CAMX, C1_D, C1_TX, C1_TY, C1_TYK = 44.0, 5.0, 0.75, 17.0, 0.05, 5.1, 0.3


def _s01_b1(g):
    t = g - CUT['S01'][0]
    zc = C1_Z0 + C1_V * t
    wt = t + 0.21                                     # walk phase: mid-stride at frame 0
    ca = A.walk({'pos': (C1_XA, 0, zc), 'yaw': 4, 'face': 'happy', 'blink': blink_at(t, 2.3, 1.4),
                 'head_yaw': 6, 'head_pitch': -3}, wt, 1.1)
    cb = A.walk({'pos': (C1_XB, 0, zc), 'yaw': -4, 'face': 'smile_big', 'blink': blink_at(t, 2.9, 0.4),
                 'head_yaw': -8, 'head_pitch': -2}, wt + 0.4545, 1.1)
    # carriers' arms grip the plank; carry1's free outer arm waves at the lens (cheerful)
    ca['arm_r'] = (34, -16)
    cb['arm_l'] = (34, 16)
    cb['arm_r'] = (34, -10)
    lift = 0.5 * (ca.get('lift', 0) + cb.get('lift', 0))
    pc = (C1_PLANK[0], C1_PLANK[1] + lift, zc + C1_PLANK[2])
    pl = A.freeze(A.plank({'yaw': 0}, pitch=0, roll=-90, center=pc), 1.0, mouth=0.4)

    # camera: tracks back with them; snappy micro push already running at frame 0; punch on "battery"
    tp = g - WORD('S01', 'battery')
    k = punch(tp, 4 * F, 1.0) - 0.5 * smooth((tp - 0.3) / 0.6)
    fov = C1_FOV * (1 + 0.06 * math.exp(-t * 2.5)) * (1 - 0.15 * k)
    cy = C1_CAMY + 0.03 * math.sin(2 * math.pi * 1.1 * 2 * t)          # tiny handheld bob in step
    cam = {'pos': (C1_CAMX, cy, zc + C1_D), 'target': (C1_CAMX + C1_TX * k, C1_TY + C1_TYK * k, zc), 'fov': fov}

    items = H.hall_items() + A.avatar_items('carry1', ca) + A.avatar_items('carry2', cb) + A.avatar_items('blondie', pl)
    citems, cov = _crowd_items(cam, zc - 10.0, t)
    items += citems
    for o in cov:
        if o:
            o['scale'] = min(o['scale'], 0.4)
    ba = O.battery_badge(cam, 'carry1', ca, 88, t)
    bb = O.battery_badge(cam, 'carry2', cb, 92, t + 0.3)
    bk = O.battery_badge(cam, 'blondie', pl, 0, 2.0 * t, anchor=A.head_peak('blondie', pl), scale=1.0)
    keep = [_rect_of_badge(o, 30) for o in (ba, bb, bk) if o]
    keep += [face_rect(cam, 'carry1', ca), face_rect(cam, 'carry2', cb)]
    ov = thin_crowd_badges(cov, keep, 4)
    ov += [ba, bb, bk]
    fr = {'cam': cam, 'items': items, **look('hall', center=(0, 0, zc), radius=22), 'overlay': [o for o in ov if o]}
    return dbg(fr, carry1=face_px(cam, 'carry1', ca), carry2=face_px(cam, 'carry2', cb),
               kid=face_px(cam, 'blondie', pl), badges=[bdg(ba), bdg(bb), bdg(bk)])


# ---------------------------------------------------------------- b2/b3: the kid who hits 0 at the lockers
L_Z = -17.0                       # in front of the LEFT lockers (x = -6.6), camera looks -X at them
X_POS = (-5.0, 0.0, L_Z + 1.2)    # student X (freezes), screen left
Y_POS = (-4.8, 0.0, L_Z - 1.25)    # friend Y, screen right
X_STY, Y_STY = 'stu8', 'stu3'
X_YAW, Y_YAW = 118.0, 62.0


def _x_pose_live(t, wind):
    """X chatting mid-laugh. wind 0 = full speed, 1 = wound down (toy running out)."""
    rate = 1.0 - 0.72 * wind
    tt = t * rate
    s = math.sin(2 * math.pi * 1.6 * tt)
    return {'pos': X_POS, 'yaw': X_YAW, 'face': 'laugh' if wind < 0.5 else 'talk',
            'arm_l': (168 + 8 * s - 34 * wind, -2 + 5 * s), 'arm_r': (44 + 8 * s - 15 * wind, -14),
            'pitch': -5 + 2 * s + 6 * wind, 'roll': 2 * math.sin(2 * math.pi * 0.9 * tt),
            'head_pitch': -8 + 4 * s + 8 * wind, 'head_yaw': -16 + 3 * s,
            'lift': 0.05 * abs(math.sin(2 * math.pi * 1.6 * tt)) * (1 - wind),
            'mouth': flap(tt, 4.2, 0.25, 0.95), 'blink': 0.0 if wind < 0.05 else 0.35 * wind,
            'sweat': 0}


X_LOCK = {'pos': X_POS, 'yaw': X_YAW, 'arm_l': (164, -2), 'arm_r': (40, -14), 'pitch': -4, 'roll': 1.5,
          'head_pitch': -6, 'head_yaw': -14}


def _x_pose(g):
    """student X across b2: chatting at 1 %, winding down at 0 %, hard lock on s01_freeze."""
    t = g - CUE['s01_b2']
    tz = g - CUE['s01_zero']
    tf = g - CUE['s01_freeze']
    if tf < 0:
        wind = smooth(tz / (CUE['s01_freeze'] - CUE['s01_zero'])) if tz > 0 else 0.0
        p = _x_pose_live(t, wind)
        if tf > -3 * F:                       # last 3 frames: ease into the lock pose
            k = smooth((tf + 3 * F) / (3 * F))
            for key in ('arm_l', 'arm_r', 'pitch', 'roll', 'head_pitch', 'head_yaw'):
                p[key] = lerp(p[key], X_LOCK[key], k)
        return p, 0.0
    p = dict(X_LOCK)
    p['mouth'] = 0.62
    d = clamp(tf / (3 * F))
    w = 2.6 * spring(tf - 3 * F, 5.0, 7.0) if tf > 3 * F else 0.0     # tiny rigid wobble, then dead still
    if tf > 0.9:
        w = 0.0
    p['roll'] = X_LOCK['roll'] + w
    p['pivot'] = (0.0, 0.0, 0.0)
    return A.freeze(p, d, mouth=0.62), d


def _y_pose(g):
    t = g - CUE['s01_b2']
    tf = g - CUE['s01_freeze']
    p = {'pos': Y_POS, 'yaw': Y_YAW, 'face': 'happy', 'head_yaw': 14, 'head_pitch': -4,
         'arm_l': (8, 6), 'arm_r': (4, 6), 'blink': blink_at(t, 2.4, 0.9),
         'lift': 0.02 * math.sin(2 * math.pi * 0.5 * t)}
    # listening: small nods + a giggle
    p['head_pitch'] += 4 * max(0.0, math.sin(2 * math.pi * 1.3 * t))
    if tf >= 0:
        # beat of silence, two blinks at him, then a hand waved in front of his face
        p['face'] = 'neutral' if tf < 0.35 else 'raised_brow'
        p['blink'] = max(blink_at(tf - 0.15, 9.0), blink_at(tf - 0.42, 9.0))
        p['head_pitch'] = -4
        p['head_yaw'] = 18 + 4 * smooth((tf - 0.2) / 0.2)
        kw = smooth((tf - 0.5) / 0.16)
        sw = 22 * math.sin(2 * math.pi * 2.6 * (tf - 0.5)) * kw
        p['arm_l'] = lerp((8, 6), (100, -22 + 1.4 * sw), kw)
        p['look'] = (-0.6, 0.1)
    return p


def _s01_lockers_cam(g):
    t = g - CUE['s01_b2']
    tf = g - CUE['s01_freeze']
    k = punch(tf, 3 * F, 1.0)
    fov = 59.0 * (1 - 0.02 * t) * (1 - 0.15 * k)
    c = {'pos': (5.6, 4.7, L_Z + 0.1), 'target': (-5.0, 5.2 - 0.1 * k, L_Z + 0.35 - 0.15 * k), 'fov': fov}
    return shake(c, tf, 0.10, 0.22)


def _s01_b2(g):
    t = g - CUE['s01_b2']
    tz = g - CUE['s01_zero']
    tf = g - CUE['s01_freeze']
    xp, desat = _x_pose(g)
    yp = _y_pose(g)
    cam = _s01_lockers_cam(g)
    items = H.hall_items() + A.avatar_items(X_STY, xp) + A.avatar_items(Y_STY, yp)
    if tz < 0:
        bx = O.battery_badge(cam, X_STY, xp, 1, t)
    else:
        bx = O.battery_badge(cam, X_STY, xp, 0, t, prev=1, since=tz)
    by = O.battery_badge(cam, Y_STY, yp, 91, t + 0.4)
    ov = [by, bx]
    if bx and tz >= 0:
        w, h = O.badge_size(1, bx['scale'])
        ov.append({'kind': 'drain', 'xy': (bx['xy'][0] + 0.5 * w + 95, bx['xy'][1] + 80), 't': tz, 'text': '-1%',
                   'size': 0.9})
    if bx and tf >= 0:
        ov.append(O.poweroff_at(bx, tf))
    fr = {'cam': cam, 'items': items, **look('hall', center=(-4.2, 0, L_Z), radius=18), 'overlay': [o for o in ov if o]}
    return dbg(fr, X=face_px(cam, X_STY, xp), Y=face_px(cam, Y_STY, yp), badges=[bdg(bx), bdg(by)])


# b3: Y grabs the statue round the middle, flips it horizontal and tucks it under her arm like a rolled carpet
# (feet first), strolls screen-right, swings it upright onto its feet: CLUNK on sfx_s01_furniture, then leans
# her arm on it like a coat rack and gives the lens a bored look.
B3_REACH = 0.30        # s after b3: Y steps in and reaches
B3_FLIP = 0.58         # flip starts
B3_FLIP_D = 0.30       # flip duration
B3_WALK = 0.92         # walk starts
B3_SWING = 0.36        # the swing-up takes this long and ends ON the clunk
B3_DZ = 1.7            # how far Y walks (toward -Z = screen right)
CARRY_OFF = (1.1, 2.95, 0.6)      # statue centre relative to Y's feet while carried
STAND_DX, STAND_DZ = 0.25, -3.0      # statue planted upright beside Y (relative to her feet at the clunk)


def _statue_base():
    xs = dict(X_LOCK)
    return A.freeze(xs, 1.0, mouth=0.62)


def _b3_y_pose(g):
    t = g - CUE['s01_b3']
    tc = g - CUE['sfx_s01_furniture']
    t_walk_end = (CUE['sfx_s01_furniture'] - CUE['s01_b3']) - B3_SWING
    kstep = smooth((t - B3_REACH) / 0.22)
    kw = smooth((t - B3_WALK) / (t_walk_end - B3_WALK))
    z = Y_POS[2] + 0.55 * kstep - (B3_DZ + 0.55) * kw
    yp = {'pos': (Y_POS[0], 0.0, z), 'yaw': Y_YAW, 'face': 'neutral', 'head_yaw': 14, 'head_pitch': -4,
          'blink': blink_at(t, 2.3, 0.2), 'arm_l': (8, 6), 'arm_r': (4, 6)}
    if t < B3_REACH:                                 # deadpan glance at the statue, tiny shrug
        yp['face'] = 'bored'
        yp['arm_l'] = (14 * smooth(t / 0.2), 22 * smooth(t / 0.2))
        yp['arm_r'] = (14 * smooth(t / 0.2), 22 * smooth(t / 0.2))
    elif t < B3_FLIP:
        k = smooth((t - B3_REACH) / 0.2)
        yp['face'] = 'bored'
        yp['arm_l'] = lerp((14, 22), (78, -18), k)
        yp['bend'] = 6 * k
    else:
        k = overshoot((t - B3_FLIP) / B3_FLIP_D)
        yp['face'] = 'bored'
        yp['yaw'] = lerp(Y_YAW, 118, k)
        yp['arm_l'] = lerp((78, -18), (52, -34), k)
        yp['head_yaw'] = lerp(14, -8, k)
        if 0 < kw < 1:
            w = A.walk(yp, t, 1.9, 0.75)
            yp['leg_l'], yp['leg_r'], yp['arm_r'], yp['lift'] = w['leg_l'], w['leg_r'], w['arm_r'], w['lift']
        if tc > -B3_SWING:                            # swing up: lean into it
            ks = smooth((tc + B3_SWING) / B3_SWING)
            yp['arm_l'] = lerp((52, -34), (70, -8), ks)
            yp['bend'] = 8 * ks
        if tc >= 0:                                   # turn to the lens, arm resting on the "coat rack"
            k2 = overshoot(tc / (4 * F))
            yp['yaw'] = lerp(118, 84, k2)
            yp['arm_l'] = lerp((70, -8), (6, 6), k2)
            yp['arm_r'] = lerp(yp['arm_r'] if isinstance(yp['arm_r'], tuple) else (4, 6), (40, 70), k2)
            yp['roll'] = -5 * k2
            yp['bend'] = 8 * (1 - k2)
            yp['head_yaw'] = 0
            yp['head_pitch'] = -2
            yp['face'] = 'bored' if tc < 0.32 else 'deadpan'
            yp['blink'] = blink_at(tc - 0.28, 9.0)
            yp['look'] = (0.0, 0.0)
    return yp


def _b3_statue(g, yp):
    t = g - CUE['s01_b3']
    tc = g - CUE['sfx_s01_furniture']
    xs = _statue_base()
    stand_c = add(X_POS, (0, 2.7, 0))
    yf = yp['pos']
    carry_c = add(yf, CARRY_OFF)
    carry_c = add(carry_c, (0, float(yp.get('lift', 0.0)), 0))
    if t < B3_FLIP:
        xs['pos'] = stand_c
        xs['pivot'] = (0.0, 2.7, 0.0)
        return xs
    if tc < -B3_SWING:
        k = overshoot((t - B3_FLIP) / B3_FLIP_D, 0.08)
        kp = smooth((t - B3_FLIP) / B3_FLIP_D)
        xs['pivot'] = (0.0, 2.7, 0.0)
        xs['yaw'] = lerp(X_YAW, 90.0, kp)
        xs['roll'] = lerp(X_LOCK['roll'], 90.0, k)
        xs['pitch'] = lerp(X_LOCK['pitch'], 0.0, kp)
        xs['pos'] = lerp(stand_c, carry_c, kp)
        return xs
    # swing up about the leading feet (screen right) -> CLUNK upright on the floor in front of the lockers
    ks = clamp((tc + B3_SWING) / B3_SWING)
    ks = ks * ks                                       # accelerate into the impact
    feet0 = add(carry_c, (0, 0, -2.7))
    land = _b3_land()
    if tc < 0:
        xs['pivot'] = (0.0, 0.0, 0.0)
        xs['yaw'] = 90.0
        xs['roll'] = 90.0 * (1 - ks)
        xs['pitch'] = -5.0 * ks
        xs['pos'] = lerp(feet0, land, ks)
        return xs
    # frozen at the clunk spot: tiny rigid rattle, then dead still
    land = _b3_land()
    xs['pivot'] = (0.0, 0.0, 0.0)
    xs['yaw'] = 90.0
    xs['roll'] = 3.5 * spring(tc, 5.0, 8.0) if tc < 0.7 else 0.0
    xs['pitch'] = -5.0
    xs['pos'] = land
    return xs


def _b3_land():
    """floor point where the statue is planted at the clunk (beside Y, screen right of her)."""
    yp = _b3_y_pose(CUE['sfx_s01_furniture'] - 1e-4)
    return (yp['pos'][0] + STAND_DX, 0.0, yp['pos'][2] + STAND_DZ)


def _s01_b3(g):
    t = g - CUE['s01_b3']
    tc = g - CUE['sfx_s01_furniture']
    yp = _b3_y_pose(g)
    xs = _b3_statue(g, yp)
    zt = yp['pos'][2] + lerp(1.4, -1.6, smooth((tc + B3_SWING + 0.05) / (B3_SWING + 0.1)))
    k = punch(tc, 3 * F, 1.0)
    fov0 = 60.0
    cam = {'pos': (5.6, 4.7, zt + 0.1), 'target': (-5.0, 5.05 + 0.1 * k, zt), 'fov': fov0 * (1 - 0.08 * k)}
    cam = shake(cam, tc, 0.12, 0.25)
    items = H.hall_items() + A.avatar_items(X_STY, xs) + A.avatar_items(Y_STY, yp)
    bx = O.battery_badge(cam, X_STY, xs, 0, t + 0.5, anchor=A.head_peak(X_STY, xs))
    by = O.battery_badge(cam, Y_STY, yp, 91, t + 0.4)
    ov = [by, bx]
    if tc >= 0:
        ov.insert(0, {'kind': 'fx', 'name': 'dust', 'xy': project(cam, xs['pos'])[:2], 't': tc, 'size': 190})
        if bx:
            ov.append({'kind': 'fx', 'name': 'pop', 'xy': project(cam, xs['pos'])[:2], 't': tc, 'size': 120})
    fr = {'cam': cam, 'items': items, **look('hall', center=(-4.8, 0, zt), radius=18), 'overlay': [o for o in ov if o]}
    return dbg(fr, X=face_px(cam, X_STY, xs), Y=face_px(cam, Y_STY, yp), badges=[bdg(bx), bdg(by)])


def s01(t, g):
    if g < CUE['s01_b2'] - 0.07:
        return _s01_b1(g)
    if g < CUE['s01_b3'] - 0.07:
        return _s01_b2(g)
    return _s01_b3(g)


# ====================================================================== S02
ML = HALL['milo_locker']
ML_YAW = HALL['yaw']['milo_locker']


def _milo_b1(g):
    t = g - CUE['s02_b1']
    br = math.sin(2 * math.pi * 0.35 * t)
    # slow, heavy blink: eyes half-lidded, one long blink on "already"
    tb = g - WORD('S02', 'already')
    bl = 0.45 + 0.55 * (math.sin(math.pi * clamp(tb / 0.42)) if 0 < tb < 0.42 else 0.0)
    # tired sigh: shoulders sink and the head droops a little on "down"
    ks = smooth((g - WORD('S02', 'down') + 0.1) / 0.35)
    p = {'pos': ML, 'yaw': ML_YAW, 'face': 'deadpan', 'blink': bl, 'bend': 5 + 5 * ks, 'pitch': 1,
         'head_pitch': 2 + 3 * ks + 1.5 * br, 'head_yaw': -6, 'roll': -2.5 * ks,
         'arm_l': (4 - 6 * ks, 2), 'arm_r': (2 - 6 * ks, 2),
         'lift': 0.05 * (1 - ks) - 0.06 * ks + 0.02 * br, 'look': (-0.15, -0.25)}
    # on "eighteen" his eyes roll up to his own badge, then back
    te = g - CUE['s02_eighteen']
    ku = smooth((te - 0.08) / 0.12) * (1 - smooth((te - 0.62) / 0.15))
    if ku > 0:
        p['look'] = lerp((-0.15, -0.25), (0.05, 1.0), ku)
        p['head_pitch'] -= 6 * ku
        p['blink'] = lerp(bl, 0.2, ku)
    return p


PH_ARM = (70.0, -14.0)


def _milo_b2(g):
    t = g - CUE['s02_b2']
    tb = g - CUE['s02_buzz']
    p = _milo_b1(g)
    raise_k = overshoot(t / (5 * F))
    p['prop_r'] = P.phone_held(70, screen='on' if tb < 0 else 'msg', glow=0.5 if tb >= 0 else 0.2)
    p['arm_r'] = lerp((4, 2), PH_ARM, raise_k)
    p['head_pitch'] = lerp(p['head_pitch'], 8, raise_k)
    p['blink'] = 0.4
    if tb >= 0:
        k = overshoot(tb / (3 * F))
        p['face'] = 'hopeful'
        p['blink'] = 0.0
        p['sweat'] = 1
        p['head_pitch'] = lerp(8, 2, k)
        p['bend'] = lerp(7, -2, k)
        p['lift'] = 0.13 * abs(math.sin(math.pi * clamp(tb / 0.3))) if tb < 0.6 else 0.0
        if 0.3 <= tb < 0.6:
            p['lift'] = 0.05 * abs(math.sin(math.pi * (tb - 0.3) / 0.3))
        p['look'] = (0.25, -0.35)
        # phone buzz shake in the hand
        bz = 5.0 * math.exp(-tb * 4) * math.sin(2 * math.pi * 24 * tb) if tb < 0.7 else 0.0
        p['arm_r'] = (PH_ARM[0] + bz, PH_ARM[1] + bz * 0.6)
    return p


def _s02_cam(g):
    t = g - CUT['S02'][0]
    tb2 = g - CUE['s02_b2']
    base = {'pos': (-5.5, 4.9, -7.8), 'target': (4.9, 5.4, -11.5), 'fov': 42.0}
    fov = base['fov'] * (1 - 0.045 * min(t, CUE['s02_b2'] - CUT['S02'][0]))
    tgt = base['target']
    if tb2 >= 0:
        k = ease_out(tb2 / 0.32)
        kb = punch(g - CUE['s02_buzz'], 3 * F, 1.0)
        fov *= (1 - 0.07 * k) * (1 - 0.05 * kb) * (1 - 0.02 * tb2)
        tgt = add(tgt, (0, 0.0, 0.45 * k))
    c = {'pos': base['pos'], 'target': tgt, 'fov': fov}
    return shake(c, g - CUE['s02_buzz'], 0.07, 0.22)


def s02(t, g):
    b2 = g >= CUE['s02_b2'] - 0.02
    mp = _milo_b2(g) if b2 else _milo_b1(g)
    cam = _s02_cam(g)
    items = H.hall_items(locker=1.0) + A.avatar_items('milo', mp)
    te = g - CUE['s02_eighteen']
    sc = 1.0
    if 0 <= te < 3 * F:
        sc = 1.0 + 0.4 * te / (3 * F)
    elif te >= 3 * F:
        u = te - 3 * F
        sc = 1.0 + 0.4 * math.exp(-u * 5.0) * math.cos(2 * math.pi * 1.6 * u)
    bm = O.battery_badge(cam, 'milo', mp, 18, t, scale=sc)
    ov = [bm]
    if bm and 0 <= te < 0.5:
        ov.insert(0, {'kind': 'fx', 'name': 'shock', 'xy': bm['xy'], 't': te, 'size': 230, 'flat': 0.5})
    tb = g - CUE['s02_buzz']
    if tb >= 0:
        ov.append({'kind': 'sms', 'xy': (400, 1460), 't': tb, 'name': 'Maya', 'text': 'Meet me at the bench?',
                   'icon': 'smile', 'width': 800, 'size': 0.84, 'tail': 'right'})
        hc = project(cam, A.head_center('milo', mp))
        ov.append({'kind': 'fx', 'name': 'sweatdrops', 'xy': (hc[0] - 60, hc[1] - 90), 't': tb, 'size': 70, 'n': 1})
    fr = {'cam': cam, 'items': items, **look('hall', center=ML, radius=18), 'overlay': [o for o in ov if o]}
    return dbg(fr, milo=face_px(cam, 'milo', mp), badge=bdg(bm))


SHOTS = {'S01': s01, 'S02': s02}
