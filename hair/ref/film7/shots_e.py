"""shots_e.py - ACT D (S12-S15): the double shutdown at the courtyard bench.  Owner: ANIMATOR E.

Pure functions of (t, g); all sync from timing.CUE / CUT (word timings for mouth flaps from audio/words.json).
"""
import json
import math
import os

import numpy as np
from scipy.optimize import minimize

from timing import CUT, CUE, FPS
from world import look
import avatar as A
import props as P
import overlay as O
import set_yard as Y
from engine import project

F = 1.0 / FPS
YD = Y.YARD
MS = YD['milo_stand']
MYAW = YD['yaw']['milo_stand']
SP = YD['sit_pos']
SEAT = YD['seat_y']

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audio', 'words.json')) as _f:
    WORDS = json.load(_f)


def _words(shot, beat=None):
    return [(w['s'], w['e'], w['w']) for w in WORDS if w['shot'] == shot and (beat is None or w['beat'] == beat)]


# a soft whisper face for Maya: her oval eyes + a small open smile (added beside the existing faces)
A._EXPR.setdefault('e_whisper', ('oval', 'hope', 'soft_up'))


# ------------------------------------------------------------------ helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def lerp(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def overshoot(x):
    """0 -> 1 with a small overshoot and settle."""
    x = clamp(x)
    if x >= 1:
        return 1.0
    return 1 - math.exp(-6 * x) * math.cos(9 * x) * (1 - x)


def punch(tt, dur=4 * F, amt=0.18):
    """fov multiplier for a zoom punch starting at tt=0: down by amt over dur with a little overshoot, then holds."""
    if tt < 0:
        return 1.0
    u = clamp(tt / dur)
    k = 1 - (1 - u) ** 2
    ov = 0.0
    if tt > dur:
        ov = 0.12 * math.exp(-9 * (tt - dur)) * math.sin(2 * math.pi * 2.6 * (tt - dur))
    return 1.0 - amt * (k + ov)


def cam(pos, target, fov):
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': float(fov)}


def flap(g, words, amp=0.85, rate=11.0):
    """mouth 0..1 flapping while a word in `words` is being spoken (syllable-ish rate)."""
    for s, e, _w in words:
        if s - 0.02 <= g <= e:
            u = (g - s) / max(0.05, e - s)
            env = math.sin(math.pi * clamp(u)) ** 0.5
            return amp * env * (0.45 + 0.55 * abs(math.sin(math.pi * rate * (g - s) + 0.6)))
    return 0.0


def blinkv(g, period=3.1, ph=0.0):
    """0..1 eyelid: a quick blink every `period` s."""
    u = ((g + ph) % period)
    if u < 0.14:
        return math.sin(math.pi * u / 0.14)
    return 0.0


def desat_k(g, c):
    """frozen grey look: 0 -> 1 in 3 frames from cue c (first frame on the cue already a third grey)."""
    return clamp((g - c + F) / (3 * F))


def face_px(c, style, pose):
    hc = A.head_center(style, pose)
    ht = A.head_top(style, pose)
    a = project(c, hc)
    b = project(c, ht)
    return round(a[0]), round(a[1]), round(abs(a[1] - b[1]) * 2)


def frame(c, items, overlay, lk='yard', center=MS, radius=26):
    P.set_camera(c)
    return {'cam': c, 'items': items, **look(lk, center=center, radius=radius), 'overlay': [o for o in overlay if o]}


# ------------------------------------------------------------------ cast poses
def milo_statue(rock=0.0, axis='pitch'):
    """Milo frozen mid-wave (the 'Hey Maya, sorry I'm-' statue); rock = degrees of a rigid rock about the feet."""
    p = A.frozen_wave({'pos': MS, 'yaw': MYAW}, mouth=0.45)
    if rock:
        p[axis] = float(p.get(axis, 0.0)) + rock
    return p


def maya_seat(**kw):
    p = {'pos': (SP[0], 0, SP[2]), 'yaw': 0}
    p = A.sit(p, SEAT)
    p.update({'head_yaw': -30, 'head_pitch': -12})
    p.update(kw)
    return p


def _solve_arm(style, pose, side, target, start=(90.0, 0.0)):
    """(fwd, side) angles that put the fist of `side` closest to world `target` (deterministic Nelder-Mead)."""
    tgt = np.array(target, float)

    def err(v):
        q = dict(pose)
        q['arm_' + side] = (float(v[0]), float(v[1]))
        return float(np.sum((A.hand_matrix(style, q, side)[:3, 3] - tgt) ** 2))
    r = minimize(err, np.array(start, float), method='Nelder-Mead',
                 options={'xatol': 0.05, 'fatol': 1e-6, 'maxiter': 300})
    return (float(r.x[0]), float(r.x[1])), math.sqrt(r.fun)


_CACHE = {}


def cached(key, fn):
    if key not in _CACHE:
        _CACHE[key] = fn()
    return _CACHE[key]


# =================================================================== S12
C_TWO = dict(Y.CAMS['bench_two_shot'])
S12_POS = (SP[0] + 0.45, SEAT + 0.02, SP[2])   # nudged along the bench so Milo's wave fist does not cover her face
C12 = CUE['s12_zero']
C12_HOLE = CUE['sfx_s12_hole']
W12 = _words('S12', 1)


def milo_wave_live(g):
    """b1: panting Milo raises his 'r' arm into a wave and talks. Everything holds still during the silent hole."""
    gh = min(g, C12_HOLE)                                     # breathing / waving freeze in the hole
    t0 = CUT['S12'][0]
    up = overshoot((gh - t0) / 0.28)                          # arm swings up from the skid stop
    s = math.sin(2 * math.pi * 2.3 * (gh - C12_HOLE))         # wave phase: 0 at the hole (= the frozen arm)
    arm = lerp((20.0, 30.0), (128.0 + 8 * s, 24.0 + 22 * s), up)
    br = math.sin(2 * math.pi * 2.7 * (gh - t0))              # quick panting
    p = {'pos': MS, 'yaw': MYAW, 'pitch': 5.0 + 1.2 * br, 'bend': 4.0 + 3.0 * br, 'lift': 0.05 + 0.05 * br,
         'head_pitch': -4 - 2 * br, 'head_yaw': 0, 'leg_l': (0, 2), 'leg_r': (0, 2),
         'arm_r': arm, 'arm_l': (6 + 6 * br, 6), 'face': 'talk', 'sweat': 2, 'flush': 0.25,
         'mouth': max(0.08, flap(gh, W12)), 'blink': blinkv(gh, 2.7, 0.4)}
    if g >= C12_HOLE:
        p['mouth'] = 0.45                                     # mid-word "I'm-" : mouth hangs open in the silence
    return p


def _s12_cam(g):
    t0 = CUT['S12'][0]
    k = smooth((min(g, C12) - t0) / (C12 - t0))               # slow push that ends dead on the zero cue
    c = dict(C_TWO)
    c['fov'] = lerp(42.5, 39.0, k)
    c['target'] = lerp((3.9, 5.5, 0.6), (3.7, 5.35, 0.6), k)
    return cam(c['pos'], c['target'], c['fov'])


def _s12_two(t, g):
    c = _s12_cam(g)
    frozen = g >= C12
    if frozen:
        mp = milo_statue()
        mp['desat'] = desat_k(g, C12)
    else:
        mp = milo_wave_live(g)
    # Maya: happy, looking up at him; on the zero: shocked -> raised brow, two blinks, leans in
    tz = g - C12
    if tz < 0:
        my = maya_seat(face='happy', blink=blinkv(g, 3.3, 1.1), pos=S12_POS)
    else:
        face = 'shocked' if tz < 0.5 else 'raised_brow'
        bl = 0.0
        for b0 in (0.2, 0.42):
            if b0 <= tz < b0 + 0.13:
                bl = math.sin(math.pi * (tz - b0) / 0.13)
        lean = overshoot((tz - 0.45) / 0.3)
        my = maya_seat(face=face, blink=bl, bend=10 * lean, roll=-2 * lean, head_yaw=-30 + 4 * lean, pos=S12_POS,
                       head_pitch=-12 + 3 * lean)
    items = Y.yard_items() + A.avatar_items('milo', mp) + A.avatar_items('maya', my)
    if frozen:
        b = O.battery_badge(c, 'milo', mp, 0, g, prev=1, since=tz, scale=0.9)
        ov = [b, O.poweroff_at(b, tz)]
    else:
        ov = [O.battery_badge(c, 'milo', mp, 1, g, scale=0.9)]
    return frame(c, items, ov, center=MS)


# ---- b3: close on the statue; Maya's hand waves in front of his face, then knocks on his forearm
C_B3_A = cam((9.19, 5.77, 12.39), (3.2, 5.52, 1.59), 36.5)
C_B3_B = cam((7.63, 5.77, 12.11), (3.15, 5.5, 1.6), 35.0)
C12_TONK = CUE['s12_tonk']
C12_B3 = CUE['s12_b3']


def _maya_reach_base():
    """Maya leaning in toward Milo (her body is (almost) out of frame in this setup)."""
    return {'pos': (SP[0], 0.0, SP[2]), 'yaw': 28, 'face': 'raised_brow', 'arm_r': (10, 6)}   # standing cheat: legs never enter


def _knock_point():
    mp = milo_statue()
    H = A.hand_matrix('milo', mp, 'r')
    return np.array(P.arm_perch(H, 0.75), float)


def _fist(q):
    return np.array(A.hand_matrix('maya', q, 'l')[:3, 3], float)


def _shifted(q, off):
    q = dict(q)
    x, y, z = q['pos']
    q['pos'] = (x + off[0], y + off[1], z + off[2])
    return q


WAVE_DN, WAVE_UP = (6.0, 58.0), (6.0, 130.0)
KNOCK_HI, KNOCK_HIT = (8.0, 128.0), (8.0, 100.0)


WAVE_DEPTH = 0.75


def _arm_offsets():
    """body offsets (a cheat: her body is out of frame) so the rigid arm reaches his face / his forearm."""
    base = _maya_reach_base()
    mp = milo_statue()
    hc = np.array(A.head_center('milo', mp))
    to_cam = np.array(C_B3_A['pos']) - hc
    to_cam /= np.linalg.norm(to_cam)
    face_front = hc + to_cam * WAVE_DEPTH + np.array([0.0, 0.35, 0.0])      # just in front of his face, toward the lens
    mid = lerp(WAVE_DN, WAVE_UP, 0.5)
    q = dict(base, arm_l=mid)
    off_w = face_front - _fist(q)
    kp = _knock_point()
    q = dict(base, arm_l=KNOCK_HIT)
    off_k = kp + np.array([0.0, 0.42, 0.0]) - _fist(q)
    return off_w, off_k


def _maya_arm(g):
    """-> (maya pose, knock contact point)."""
    base = _maya_reach_base()
    off_w, off_k = cached('offs', _arm_offsets)
    off_rest = off_w + np.array([1.2, -1.6, -0.6])
    kp = _knock_point()
    tb = g - C12_B3
    tk = g - C12_TONK
    w_in, w_end = 0.4, C12_TONK - C12_B3 - 0.5               # hand enters, waves, then winds up for the knock
    hz = 1.5
    if tb < w_in:                                           # enters from the frame side
        u = ease_out(tb / w_in)
        arm, off = lerp(WAVE_UP, WAVE_DN, u), lerp(off_rest, off_w, u)
    elif tb < w_end:                                        # waves up and down in front of his face
        s = 0.5 - 0.5 * math.cos(2 * math.pi * hz * (tb - w_in))
        arm, off = lerp(WAVE_DN, WAVE_UP, s), off_w
    elif tk < 0:                                            # wind-up above the forearm, then a quick knock
        s0 = 0.5 - 0.5 * math.cos(2 * math.pi * hz * (w_end - w_in))
        a0 = lerp(WAVE_DN, WAVE_UP, s0)
        u = (tb - w_end) / (C12_TONK - C12_B3 - w_end)
        if u < 0.7:
            v = smooth(u / 0.7)
            arm, off = lerp(a0, KNOCK_HI, v), lerp(off_w, off_k, v)
        else:
            v = (u - 0.7) / 0.3
            arm, off = lerp(KNOCK_HI, KNOCK_HIT, v * v), off_k
    elif tk < 0.1:
        arm, off = KNOCK_HIT, off_k
    elif tk < 0.4:
        arm, off = lerp(KNOCK_HIT, KNOCK_HI, ease_out((tk - 0.1) / 0.3)), off_k
    else:                                                   # hand withdraws out of frame
        v = smooth((tk - 0.4) / 0.4)
        arm, off = lerp(KNOCK_HI, WAVE_UP, v), lerp(off_k, off_rest, v)
    q = dict(base)
    q['arm_l'] = tuple(arm)
    return _shifted(q, off), kp


def milo_rock(g):
    """rigid rock about the feet after the knock: damped, 2-3 swings, ~0.6 s, peak ~7 degrees."""
    tk = g - C12_TONK
    if tk < 0:
        return 0.0
    return -12.0 * math.exp(-5.0 * tk) * math.sin(2 * math.pi * 2.6 * tk)


def _s12_close(t, g):
    u = smooth((g - C12_B3) / (CUT['S12'][1] - C12_B3))
    c = cam(lerp(C_B3_A['pos'], C_B3_B['pos'], u), lerp(C_B3_A['target'], C_B3_B['target'], u),
            lerp(C_B3_A['fov'], C_B3_B['fov'], u))
    mp = milo_statue(milo_rock(g), 'roll')
    my, kp = _maya_arm(g)
    items = Y.yard_items() + A.avatar_items('milo', mp) + A.avatar_items('maya', my)
    b = O.battery_badge(c, 'milo', mp, 0, g)
    ov = [b]
    tk = g - C12_TONK
    if 0 <= tk < 0.5:
        x, y, _ = project(c, tuple(kp))
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': (x, y), 't': tk, 'size': 150})
        ov.append({'kind': 'fx', 'name': 'shock', 'xy': (x, y), 't': tk, 'size': 130})
    return frame(c, items, ov, center=MS)


def s12(t, g):
    if g < CUE['s12_b3']:
        return _s12_two(t, g)
    return _s12_close(t, g)


# =================================================================== S13
C13_REV = CUE['s13_reveal']
C13_B2 = CUE['s13_b2']
C_13A = cam((3.0, 3.55, 7.2), (5.25, 5.45, -0.4), 40)      # tight: hair top just under the caption band
C_13B = cam((2.9, 2.4, 8.2), (5.3, 6.6, -0.4), 40)      # eased back + tilted: sky opens above her head
W13 = _words('S13', 2)


def _s13_cam(g):
    t0 = CUT['S13'][0]
    if g < C13_REV:
        u = smooth((g - t0) / (C13_REV - t0))
        return cam(C_13A['pos'], lerp(C_13A['target'], (5.25, 5.5, -0.4), u), lerp(40.0, 39.0, u))
    u = ease_out((g - C13_REV) / 0.5)
    return cam(lerp(C_13A['pos'], C_13B['pos'], u), lerp((5.25, 5.5, -0.4), C_13B['target'], u),
               lerp(39.0, C_13B['fov'], u))


def maya_s13(g):
    t0 = CUT['S13'][0]
    if g < C13_B2:
        # laughing softly, looking up toward frozen Milo, little shoulder shake
        sh = math.sin(2 * math.pi * 4.2 * (g - t0)) * smooth((g - t0) / 0.3) * (1 - smooth((g - C13_B2 + 0.25) / 0.25))
        return maya_seat(face='tired_laugh', blush=True, lift=0.035 * sh, roll=1.2 * sh,
                         head_yaw=-30, head_pitch=-14 + 1.5 * sh, arm_l=(22 + 2 * sh, 4), arm_r=(22 + 2 * sh, 4))
    # turns her eyes to the lens, half-lidded tired smile, whispers "Honestly... same."
    u = overshoot((g - C13_B2) / 0.35)
    m = flap(g, W13, amp=0.9, rate=8.0)
    p = maya_seat(face='e_whisper' if m > 0.15 else 'soft_smile', blush=True, blink=0.3,
                  head_yaw=lerp(-30, -14, u), head_pitch=lerp(-14, -4, u), roll=lerp(0, -3, u),
                  look=(lerp(-0.4, -0.15, u), lerp(0.3, 0.0, u)))
    return p


def s13(t, g):
    c = _s13_cam(g)
    my = maya_s13(g)
    items = Y.yard_items() + A.avatar_items('maya', my)       # Milo left out: his frozen arm would cover her face
    ov = []
    tr = g - C13_REV
    if tr >= 0:
        # scale pop: already half size on the cue frame, overshoots ~1.4x, settles at 1.15
        pop = 0.5 + 0.5 * overshoot((tr + F) / 0.2)
        sc = 1.15 * pop * (1.0 + 0.25 * math.exp(-10 * tr) * math.sin(math.pi * clamp((tr + F) / 0.18)))
        b = O.battery_badge(c, 'maya', my, 1, g, scale=sc)
        ov.append(b)
        if b and tr < 0.4:
            ov.append({'kind': 'fx', 'name': 'pop', 'xy': b['xy'], 't': tr, 'size': 220})
    return frame(c, items, ov, center=SP, radius=22)


# =================================================================== S14
C_14 = cam((8.0, 4.6, 22.5), (5.6, 5.45, 0.0), 46)
C14_Z = CUE['s14_zero']
C14_TIP = CUE['s14_tip']
C14_THUMP = CUE['s14_thump']
END_LIE = A.freeze({'pos': YD['lie_feet'], 'yaw': 0, 'roll': -90, 'arm_l': (0, 0), 'arm_r': (0, 0),
                    'leg_l': 0, 'leg_r': 0, 'ground': True}, 1.0, mouth=0.25)


S14_POS = (SP[0] + 0.4, SEAT + 0.02, SP[2])   # nudged 0.4 along the bench: clear of Milo's frozen fist from C_14


def maya_seated_s14(g):
    """content little sigh, then locks solid mid-smile on s14_zero (same seated pose)."""
    t0 = CUT['S14'][0]
    sig = math.sin(math.pi * clamp((g - (t0 + 0.55)) / 0.9))   # a slow sigh: shoulders rise and fall
    if g >= C14_Z:
        sig = 0.0
    base = maya_seat(head_yaw=0, head_pitch=-4, face='soft_smile', blush=True, pos=S14_POS)
    if g < C14_Z:
        base.update(lift=0.07 * sig, bend=-2 * sig, head_pitch=-4 - 4 * sig, arm_l=(22 - 4 * sig, 4 + 3 * sig),
                    arm_r=(22 - 4 * sig, 4 + 3 * sig), blink=0.75 * sig if sig > 0.3 else blinkv(g, 3.0))
        if sig > 0.3:
            base['face'] = 'zen'
        return base
    base.update(arm_l=(22, 4), arm_r=(22, 4))
    q = A.freeze(base, desat_k(g, C14_Z), mouth=0.25)
    return q


def maya_tip(k):
    """seated -> straight rigid plank lying on her side across the seat, head toward +X. k 0..1 (already eased).
    The body rolls about the +X outer edge of her thighs (legs still forward, so nothing dips into the seat);
    over the last third of the roll the legs and arms snap in line, so she lands as one straight board."""
    k = clamp(k)
    seated = A.freeze(maya_seat(head_yaw=0, head_pitch=-4, arm_l=(22, 4), arm_r=(22, 4), pos=S14_POS), 1.0, mouth=0.25)
    R = 90.0 * k
    sk = smooth((k - 0.62) / 0.3)                          # legs/arms straighten late in the fall
    piv_b = (1.0, A.SEAT_Y, 0.0)
    x0 = S14_POS[0] + 1.0
    x1 = YD['lie_feet'][0] + 0.3 + A.SEAT_Y                 # end = END_LIE shifted 0.3 toward +X (feet at x 4.2)
    p = dict(seated)
    p.update(roll=-R, pivot=piv_b, pos=(lerp(x0, x1, k * k), SEAT, SP[2]), ground=True,
             leg_l=(lerp(90, 0, sk), lerp(3, 0, sk)), leg_r=(lerp(90, 0, sk), lerp(3, 0, sk)),
             arm_l=lerp((22, 4), (0, 0), sk), arm_r=lerp((22, 4), (0, 0), sk), head_pitch=lerp(-4, 0, sk))
    return p


def maya_s14(g):
    if g < C14_TIP:
        return maya_seated_s14(g)
    tt = g - C14_TIP
    dur = C14_THUMP - C14_TIP
    if tt < dur:
        u = tt / dur
        return maya_tip(u * u)
    p = maya_tip(1.0)
    tb = g - C14_THUMP
    if tb < 0.2:                                           # one tiny rigid bounce
        p['pos'] = (p['pos'][0], SEAT + 0.16 * math.sin(math.pi * tb / 0.2), p['pos'][2])
        p['roll'] = -90 + 3.0 * math.sin(math.pi * tb / 0.2)
    return p


def s14(t, g):
    c = dict(C_14)
    t0 = CUT['S14'][0]
    c['fov'] = lerp(54.0, 52.5, smooth((g - t0) / (C14_THUMP - t0)))
    tb = g - C14_THUMP
    if tb >= 0:
        # snappy punch-in on the thump (3 frames), then it relaxes back out to the wide aftermath hold (fov 52)
        kin = clamp((tb + F) / (3 * F))
        kout = smooth((tb - 4 * F) / 0.35)
        c['fov'] = lerp(52.5, 52.5 * 0.88, kin * kin) * (1 - kout) + 52.0 * kout
        c['target'] = lerp(C_14['target'], (5.6, 5.35, 0.0), ease_out(tb / (4 * F)))
    c = cam(c['pos'], c['target'], c['fov'])
    mp = milo_statue()
    my = maya_s14(g)
    items = Y.yard_items() + A.avatar_items('milo', mp) + A.avatar_items('maya', my)
    tb = g - C14_THUMP
    if 0 <= tb < 0.95:
        hp = A.head_center('maya', my)
        items += P.puff((hp[0] - 0.6, SEAT + 0.1, SP[2] + 1.0), 0.7, tb)
        items += P.puff((YD['lie_feet'][0] + 1.2, SEAT + 0.1, SP[2] + 1.0), 0.6, tb)
    bm = O.battery_badge(c, 'milo', mp, 0, g, scale=0.85)
    if g < C14_TIP:
        if g < C14_Z:
            ba = O.battery_badge(c, 'maya', my, 1, g + 0.3, scale=0.8)
            extra = []
        else:
            ba = O.battery_badge(c, 'maya', my, 0, g + 0.5, prev=1, since=g - C14_Z, scale=0.8)
            extra = [O.poweroff_at(ba, g - C14_Z)]
    else:
        ba = O.battery_badge(c, 'maya', my, 0, g + 0.5, anchor=A.head_peak('maya', my), scale=0.8)
        extra = []
    ov = [bm, ba] + extra
    if 0 <= tb < 0.7:
        x, y, _ = project(c, (YD['lie_feet'][0] + 2.6, SEAT, SP[2] + 1.0))
        ov.append({'kind': 'fx', 'name': 'dust', 'xy': (x, y), 't': tb, 'size': 200})
    return frame(c, items, ov, center=(6.0, 0, 0.5))


# =================================================================== S15
C_15 = cam((15.0, 7.0, 30.0), (5.33, 6.2, 0.0), 40.5)
C15_BIRD = CUE['s15_bird']
C15_FLUT = CUE['sfx_s15_flutter']
C15_CHIRP = CUE['sfx_s15_chirp']
C_FZ = CUE['freeze']


def _bird_path(u, a, b):
    """curved flight: quadratic bezier from a to b with a high, slightly sideways control point."""
    a = np.array(a, float)
    b = np.array(b, float)
    ctl = np.array([b[0] + 6.0, max(a[1], b[1]) + 1.5, b[2] + 6.0])
    return (1 - u) ** 2 * a + 2 * (1 - u) * u * ctl + u * u * b


def s15(t, g):
    t0 = CUT['S15'][0]
    c = dict(C_15)
    c["fov"] = lerp(39.6, 40.5, smooth((g - t0) / (C15_BIRD - t0)))          # very slow zoom-out
    mp = milo_statue()
    my = A.freeze(dict(END_LIE), 1.0, mouth=0.25)
    perch = np.array(P.arm_perch(A.hand_matrix('milo', mp, 'r'), 0.55))
    c = cam(c['pos'], c['target'], c['fov'])
    items = Y.yard_items() + A.avatar_items('milo', mp) + A.avatar_items('maya', my)
    if g >= C15_FLUT:
        if g < C15_BIRD:
            u = (g - C15_FLUT) / (C15_BIRD - C15_FLUT)
            uu = 1 - (1 - u) ** 1.6
            pos = _bird_path(uu, YD['bird_from'], perch)
            nxt = _bird_path(min(1.0, uu + 0.02), YD['bird_from'], perch)
            d = nxt - pos
            hd = math.degrees(math.atan2(d[0], d[2]))
            items += P.prop('bird', pos=tuple(pos), rot=(hd, 8, 0), flap=g * 6, scale=2.0)
        else:
            tb = g - C15_BIRD
            hop = 0.0
            if 0.05 <= tb < 0.3:
                hop = (tb - 0.05) / 0.25
            tc = g - C15_CHIRP
            tilt = 22.0 * smooth(tc / 0.08) if tc >= 0 else 0.0
            lk = -25.0 * smooth((tc - 0.15) / 0.1) if tc >= 0 else 0.0
            items += P.prop('bird', pos=tuple(perch), rot=(110, 0, 0), perched=True, hop=hop, tilt=tilt, look=lk,
                            scale=2.0)
    # twin empty badges blinking out of phase; both forced into the visible phase at the freeze frame
    tm = g - C_FZ + 3.0
    ty = g - C_FZ + 0.5 if g < C_FZ - 1e-6 else 0.0
    bm = O.battery_badge(c, 'milo', mp, 0, tm, scale=0.85)
    by = O.battery_badge(c, 'maya', my, 0, ty, anchor=A.head_peak('maya', my), scale=0.8)
    ov = [bm, by]
    if 0 <= g - C15_CHIRP < C_FZ - C15_CHIRP - 0.05:
        x, y, _ = project(c, tuple(perch + np.array([0.0, 0.9, 0.0])))
        ov.append({'kind': 'fx', 'name': 'notes', 'xy': (x, y), 't': g - C15_CHIRP, 'size': 46, 'n': 2,
                   'spread': 60, 'rise': 120})
    return frame(c, items, ov, lk='yard_late', center=(6.0, 0, 0.5), radius=28)


SHOTS = {'S12': s12, 'S13': s13, 'S14': s14, 'S15': s15}
