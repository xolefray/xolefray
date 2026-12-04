"""shots_d.py - ACT C (S09-S11): the birthday ambush, the singing ring countdown 7 -> 6 -> 3 -> 1, the sprint out
of the doors and the skid up to Maya's bench.  Owner: ANIMATOR D.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.
    S09  b1 shout + confetti + party hat (door-side 3/4, shake-zoom Kevin -> favour Milo)  |  b2 deadpan close-up
    S10  b1 high 3/4 wide on the closing singing ring  |  b2/b3/b4 one-axis punch-in staircase 6 -> 3 -> 1 + bolt
    S11  b1 door burst + sprint toward camera  |  b2 skid on the gravel beside seated Maya (her badge hidden)
"""
import math
import numpy as np
from PIL import Image

from timing import CUT, CUE, FPS
from world import look
import world as Wd
import avatar as A
import props as P
import overlay as O
import cast
import set_school as H
import set_yard as Y
from engine import project, trans, mat_trs

F = 1.0 / FPS
MILO_P = Wd.AMBUSH                       # (0, 0, -97.5)
KEV_P = Wd.KEVIN_SPOT                    # (2.6, 0, -97.0)
CONF_POS = (1.2, 7.8, -97.4)
HAT_S = 0.8                              # party hat scaled to 80 % so it never swamps the badge
KEV_S09 = (1.95, 0.0, -97.4)         # Kevin has stepped in beside Milo to point at him (from KEVIN_SPOT)             # confetti pop point above the two of them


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


def punch(t, dur=0.12, amt=0.12):
    """Zoom punch: 0 before t=0, snaps to 1 over `dur` with an overshoot of `amt`, settles by ~2.5*dur."""
    if t <= 0:
        return 0.0
    if t < dur:
        return ease_out(t / dur) * (1 + amt)
    u = (t - dur) / (1.5 * dur)
    return 1 + amt * math.exp(-3 * u) * math.cos(2.2 * u) if u < 3 else 1.0


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def shake(cam, t, amp=0.15, dur=0.25, freq=22.0, seed=0.0):
    """Decaying camera shake starting at t=0 (t<0 or t>dur -> none). Moves pos and target together."""
    if t < 0 or t > dur:
        return cam
    k = (1 - t / dur) ** 2 * amp
    dx = k * math.sin(2 * math.pi * freq * t + seed)
    dy = k * math.sin(2 * math.pi * freq * 1.3 * t + 1.7 + seed)
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx, dy, 0))
    return c


def jitter(cam, t, amp=0.04, freq=9.0, seed=0.0):
    """Continuous small handheld/panic jitter (no decay)."""
    dx = amp * (math.sin(2 * math.pi * freq * t + seed) + 0.5 * math.sin(2 * math.pi * freq * 2.3 * t + 2.1 + seed))
    dy = amp * (math.sin(2 * math.pi * freq * 1.17 * t + 1.3 + seed) + 0.5 * math.sin(2 * math.pi * freq * 1.9 * t + seed))
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx, dy, 0))
    return c


def blink_at(t, period=3.1, phase=0.0):
    u = ((t + phase) % period)
    if u < 0.18:
        return math.sin(math.pi * u / 0.18)
    return 0.0


def flap(t, rate=7.0, lo=0.25, hi=0.95, phase=0.0):
    """Mouth flap for 'saying' a line: syllable-ish open/close."""
    s = 0.5 + 0.5 * math.sin(2 * math.pi * rate * t + phase) * (0.75 + 0.25 * math.sin(2 * math.pi * 2.3 * t + 1.1))
    return lo + (hi - lo) * s


def px(cam, xyz):
    x, y, _ = project(cam, xyz)
    return (float(x), float(y))


def face_px(cam, style, pose):
    """(head centre px, head height px) for framing checks."""
    hc = A.head_center(style, pose)
    st = cast.STYLES[style] if isinstance(style, str) else style
    sc = float(st.get('scale', 1.0)) * float((pose or {}).get('scale', 1.0))
    a = project(cam, add(hc, (0, 0.6 * sc, 0)))
    b = project(cam, add(hc, (0, -0.6 * sc, 0)))
    c = project(cam, hc)
    return (round(c[0]), round(c[1])), round(abs(b[1] - a[1]))


def aim(pos, tgt, fov, pt, sy):
    """Return a target (same x/z as tgt) whose height puts world point pt at screen y = sy (bisection)."""
    lo, hi = tgt[1] - 6.0, tgt[1] + 6.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        y = project({'pos': pos, 'target': (tgt[0], mid, tgt[2]), 'fov': fov}, pt)[1]
        if y > sy:          # point too low on screen -> aim lower
            hi = mid
        else:
            lo = mid
    return (tgt[0], 0.5 * (lo + hi), tgt[2])


def bdbg(b):
    return None if not b else (tuple(round(v) for v in b['xy']), round(b['scale'], 2))


def frame(cam, items, look_d, ov, **dbg):
    fr = {'cam': cam, 'items': items, **look_d, 'overlay': [o for o in ov if o]}
    fr['_dbg'] = dbg
    return fr


def milo_badge(cam, pose, pct, t, prev=None, since=None, scale=None, min_scale=0.85, gap=None, anchor=None,
               max_nudge=120.0):
    """Milo's badge; scale never below min_scale (readability rule)."""
    b = O.battery_badge(cam, 'milo', pose, pct, t, prev=prev, since=since, scale=scale, gap=gap, anchor=anchor,
                        max_nudge=max_nudge)
    if b is not None and scale is None and b['scale'] < min_scale:
        b = O.battery_badge(cam, 'milo', pose, pct, t, prev=prev, since=since, scale=min_scale, gap=gap,
                            anchor=anchor)
    return b


def hat_items(style, pose, tilt=-8.0, drop=0.0, spin=0.0, m=None):
    """Party hat on the head (drop = extra world height above the resting spot, spin = extra roll)."""
    if m is None:
        m = trans(0.0, drop, 0.0) @ P.on_head(style, pose) @ np.diag([HAT_S, HAT_S, HAT_S, 1.0])
    return P.prop('party_hat', m=m, tilt=tilt + spin)


# ------------------------------------------------------------------ red alarm vignette (3D quad in front of the lens)
_VIG = {}


def _vignette_img():
    if 'img' not in _VIG:
        w, h = 216, 384
        ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
        nx = (xs + 0.5) / w * 2 - 1
        ny = (ys + 0.5) / h * 2 - 1
        r = np.sqrt((nx * 1.0) ** 2 + (ny * 0.78) ** 2)
        a = np.clip((r - 0.62) / 0.42, 0, 1) ** 1.6
        # keep the caption band (y 480..700 of 1920) clear, soft feather
        yy = (ys + 0.5) / h * 1920
        d = np.maximum(470 - yy, yy - 710)
        a = a * np.clip(d / 40.0, 0, 1)
        rgba = np.zeros((h, w, 4), np.uint8)
        rgba[..., 0] = 235
        rgba[..., 1] = 20
        rgba[..., 2] = 30
        rgba[..., 3] = (a * 255).astype(np.uint8)
        _VIG['img'] = Image.fromarray(rgba, 'RGBA')
    return _VIG['img']


def red_vignette(cam, strength):
    """Full-frame red edge glow as a quad 0.5 units in front of the camera (caption band left clear)."""
    if strength <= 0.01:
        return []
    eye = np.asarray(cam['pos'], float)
    f = np.asarray(cam['target'], float) - eye
    f /= np.linalg.norm(f)
    s = np.cross(f, (0, 1, 0))
    s /= np.linalg.norm(s)
    u = np.cross(s, f)
    D = 0.5
    hh = 2 * D * math.tan(math.radians(cam.get('fov', 40)) / 2) * 1.04
    ww = hh * 1080 / 1920 * 1.04
    c = eye + f * D
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = s, u, -f, c
    return [{'kind': 'quad', 'm': M, 'size': (ww, hh), 'img': _vignette_img(), 'tex_key': 'shots_d_redvig',
             'unlit': True, 'alpha': clamp(strength), 'cast': False}]


# ====================================================================== S09
# Shot from the HALL side (the lobby is too shallow on the door side for a two-shot): Kevin turns and yells down
# the hall toward the camera (= at everybody), his stiff arm pointing at Milo; behind them the sunny glass doors.
# Milo is turned to face the hall (Kevin has outed him to everyone), Kevin screen-right, Milo screen-left.
POP = CUE['sfx_s09_pop']
HAT_LAND = POP + 0.40
MILO_YAW9 = -32.0                         # Milo 3/4 to camera, turned away from Kevin
KEV_YAW9 = -14.0                          # Kevin facing the hall / camera, slightly toward Milo


def _s09_kevin(g):
    base = {'pos': KEV_P, 'yaw': KEV_YAW9, 'face': 'yell'}
    p = A.cup_shout(base, side='r')
    # Milo relative to Kevin in Kevin's body frame -> point_at yaw (+ toward 'r'); Milo is on his 'l' side
    p = A.point_at(p, side='l', yaw=-60.0, pitch=10.0)
    k = overshoot((g - CUT['S09'][0]) / 0.16)       # snaps in from the box fling (arm high)
    p['arm_l'] = lerp((165.0, 25.0), p['arm_l'], k)
    p['head_yaw'] = -6.0
    p['head_pitch'] = -8.0 + 2.0 * math.sin(2 * math.pi * 3.0 * g)
    p['bend'] = -8.0 - 3.0 * math.sin(2 * math.pi * 2.0 * g)
    if g < CUE['s09_b2']:
        p['mouth'] = flap(g, rate=6.5, lo=0.35, hi=1.0)
    p['face'] = 'yell' if p['mouth'] > 0.62 else 'talk'
    p['look'] = (0.0, 0.0)
    return p


def _s09_milo(g):
    t0 = CUT['S09'][0]
    k_hide = overshoot((g - t0) / 0.14)            # hands clamp over the face in 4 frames
    shrink = ease_out((g - POP) / 0.25)
    p = A.crouch({'pos': MILO_P, 'yaw': MILO_YAW9, 'face': 'pinpoint', 'sweat': 2, 'flush': 0.15},
                 0.45 - 0.15 * shrink)
    h = A.hide_face(dict(p))
    p['arm_l'] = lerp(p['arm_l'], h['arm_l'], k_hide)
    p['arm_r'] = lerp(p['arm_r'], h['arm_r'], k_hide)
    p['bend'] = 12.0 + 6.0 * shrink
    p['head_pitch'] = lerp(-20.0, 6.0, k_hide)
    p['squash'] = 1.0 - 0.07 * shrink
    p['roll'] = 1.2 * math.sin(2 * math.pi * 7.0 * g)       # nervous tremble
    return p


def _hat_drop(g):
    """(drop height, spin) of the party hat: falls in, lands on HAT_LAND, one little bounce."""
    t = g - HAT_LAND
    if t < -0.32:
        return None
    if t < 0:
        u = (t + 0.32) / 0.32
        return 4.5 * (1 - u * u), 30.0 * (1 - u)
    if t < 0.22:
        return 0.35 * math.sin(math.pi * t / 0.22), -10.0 * math.sin(math.pi * t / 0.22)
    if t < 0.34:
        return 0.08 * math.sin(math.pi * (t - 0.22) / 0.12), 0.0
    return 0.0, 0.0


S09_CAM = (-0.4, 5.6, -81.5)              # hall side, Kevin's pointing side


def _s09_b1(t, g):
    kp = _s09_kevin(g)
    mp = _s09_milo(g)
    tk = g - POP
    sw = smooth((g - (POP + 1.1)) / 0.3)          # swing to favour Milo
    kh = A.head_center('kevin', kp)
    mh = A.head_center('milo', mp)
    pos = lerp(S09_CAM, (-0.6, 5.2, -84.0), sw)
    fov = 48.0 - 6.0 * punch(tk, 0.1, 0.15)
    fov = lerp(fov, 36.0, sw)
    fx = lerp(lerp(1.1, 1.35, smooth(tk / 0.12)), mh[0] + 0.35, sw)
    focus = lerp(lerp(kh, mh, 0.45), lerp(kh, mh, 0.75), sw)
    tgt = aim(pos, (fx, 4.0, -97.3), fov, focus, lerp(1150.0, 1260.0, sw))
    cam = {'pos': pos, 'target': tgt, 'fov': fov}
    cam = shake(cam, tk, amp=0.28, dur=0.35, freq=18)
    cam = shake(cam, g - (POP + 1.1), amp=0.12, dur=0.25, freq=20, seed=1.0)

    items = H.hall_items()
    items += A.avatar_items('kevin', kp) + A.avatar_items('milo', mp)
    # the flung box lies crumpled on the floor behind them (toward the doors)
    items += P.prop('box', pos=(3.9, 0.0, -100.2), rot=(-35.0, 0.0, 80.0), crumple=0.6)
    hd = _hat_drop(g)
    if hd is not None:
        items += hat_items('milo', mp, tilt=-10.0 + hd[1], drop=hd[0])
    items += P.confetti(CONF_POS, g - POP, n=60, seed=3, spread=3.0, floor=0.0)

    bk = O.battery_badge(cam, 'kevin', kp, 100, g)
    anchor = None
    if hd is not None and hd[0] < 0.5 and sw > 0.5:     # Milo-favour framing: the badge floats above the hat tip
        hm = trans(0.0, hd[0], 0.0) @ P.on_head('milo', mp)
        tip = (hm @ np.array([0.0, 1.25 * HAT_S, 0.0, 1.0]))[:3]
        anchor = (mh[0], float(tip[1]), mh[2])
    bm = milo_badge(cam, mp, 7, g, min_scale=0.9, anchor=anchor)
    ov = [bk]
    if g - POP >= 0:
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': px(cam, CONF_POS), 't': g - POP, 'size': 170})
    ov.append(bm)
    return frame(cam, items, look('hall', center=(1.3, 0, -97.3), radius=20), ov,
                 kevin=face_px(cam, 'kevin', kp), milo=face_px(cam, 'milo', mp), bm=bdbg(bm), bk=bdbg(bk))


def _s09_b2(t, g):
    """Dead-still deadpan close-up (hall side, glass doors behind): no camera move, one slow blink, confetti."""
    tb = g - CUE['s09_b2']
    mp = {'pos': MILO_P, 'yaw': 0.0, 'face': 'deadpan', 'look': (0.0, 0.0), 'arm_l': (2.0, 3.0),
          'arm_r': (2.0, 3.0), 'head_pitch': 2.0, 'bend': 2.0, 'flush': 0.1}
    bt = tb - 0.55
    if 0 <= bt < 0.36:
        mp['blink'] = math.sin(math.pi * bt / 0.36)
    pos = (0.0, 5.0, -88.5)
    cam = {'pos': pos, 'target': aim(pos, (0.0, 5.0, -97.5), 34.0, A.head_center('milo', mp), 1230.0), 'fov': 34.0}
    items = H.hall_items() + A.avatar_items('milo', mp)
    items += hat_items('milo', mp, tilt=-68.0)
    items += P.confetti(CONF_POS, g - POP, n=60, seed=3, spread=3.0, floor=0.0)
    items += P.confetti((0.2, 10.8, -96.4), g - (POP + 1.1), n=12, seed=11, spread=1.6)
    bm = milo_badge(cam, mp, 7, g, min_scale=0.9)
    return frame(cam, items, look('hall', center=MILO_P, radius=18), [bm],
                 milo=face_px(cam, 'milo', mp), bm=bdbg(bm))


def s09(t, g):
    if g < CUE['s09_b2']:
        return _s09_b1(t, g)
    return _s09_b2(t, g)


# ====================================================================== S10
SINGERS = Wd.singers()
SIX, THREE, ONE = CUE['s10_six'], CUE['s10_three'], CUE['s10_one']
BOLT = CUT['S10'][1] - 4 * F                     # last 4 frames: he bolts out toward the doors


def _ring_k(g):
    """Ring radius factor: closes in from 1.3 to 1.0 through b1, then creeps to 0.9."""
    a = CUT['S10'][0]
    if g < SIX:
        return 1.3 - 0.3 * smooth((g - a) / (SIX - a))
    return 1.0 - 0.22 * smooth((g - SIX) / (CUE['s10_b4'] - SIX))


def _singer(i, g, rk):
    pos, yaw = SINGERS[i]
    st = cast.STUDENTS[i % 12]
    q = (MILO_P[0] + (pos[0] - MILO_P[0]) * rk, 0.0, MILO_P[2] + (pos[2] - MILO_P[2]) * rk)
    ph = i * 0.37
    p = {'pos': q, 'yaw': yaw + 6 * math.sin(1.3 * g + i), 'face': 'sing'}
    p = A.clap(p, g + ph, rate=2.0 + 0.15 * (i % 3))
    moving = g < SIX
    if moving:
        w = A.walk({}, g + ph, speed=1.4, amp=0.6)
        p['leg_l'], p['leg_r'] = w['leg_l'], w['leg_r']
    p['mouth'] = 0.75 + 0.25 * math.sin(2 * math.pi * 1.1 * g + i)
    p['head_pitch'] = -6 + 4 * math.sin(2 * math.pi * 0.9 * g + i * 0.8)
    p['head_yaw'] = 8 * math.sin(2 * math.pi * 0.5 * g + i * 1.7)
    p['roll'] = 4 * math.sin(2 * math.pi * 0.95 * (g + ph))
    p['blink'] = 0.0
    return st, p, 85 + (i * 7) % 15


def _kevin_conduct(g, face='laugh'):
    a = 2 * math.pi * 1.9 * g
    p = {'pos': KEV_P, 'yaw': -160.0, 'face': face,
         'arm_l': (150 + 25 * math.sin(a), 30 + 18 * math.cos(a)),
         'arm_r': (150 + 25 * math.sin(a + math.pi), 30 + 18 * math.cos(a + math.pi)),
         'head_yaw': -25 + 10 * math.sin(a * 0.5), 'head_pitch': -8,
         'roll': 4 * math.sin(a * 0.5), 'lift': 0.08 * abs(math.sin(a))}
    return p


def _milo_s10(g):
    """Standing, hunched, getting redder; head darting in b1; then pinned facing the lens."""
    a = CUT['S10'][0]
    p = {'pos': MILO_P, 'yaw': 180.0, 'arm_l': (16, -14), 'arm_r': (16, -14), 'bend': 6, 'sweat': 2}
    if g < SIX:
        k = smooth((g - a) / (SIX - a))
        p['flush'] = 0.2 + 0.3 * k
        # head darts between fixed targets every ~0.3 s (snappy, 3 frames)
        darts = [(-28, -6), (24, -2), (-12, 4), (30, -8), (-30, 0), (8, -4), (-20, 6)]
        n = int((g - a) / 0.29)
        u = (g - a) / 0.29 - n
        h0 = darts[n % len(darts)]
        h1 = darts[(n + 1) % len(darts)]
        kk = overshoot(u / 0.35) if u < 0.35 else 1.0
        p['head_yaw'] = lerp(h0[0], h1[0], kk)
        p['head_pitch'] = lerp(h0[1], h1[1], kk) - 14.0      # face up toward the high camera / the crowd
        p['yaw'] = 180.0 + 0.35 * p['head_yaw']
        p['face'] = 'pinpoint' if (n % 3) != 2 else 'dizzy'
        p['look'] = (clamp(p['head_yaw'] / 40.0, -1, 1) * 0.8, 0.0)
    else:
        p['face'] = 'pinpoint'
        p['look'] = (0.0, 0.0)
        p['head_pitch'] = -3
        p['flush'] = 0.5 if g < THREE else (0.75 if g < ONE else 1.0)
        p['sweat'] = 2 if g < ONE else 3
        if g >= THREE:
            p['face'] = 'horrified' if g < ONE else 'scream'
    p['lift'] = 0.03 * math.sin(2 * math.pi * 3.0 * g)
    return p


def _ring_items(g, rk, skip=()):
    items, crowd = [], []
    for i in range(len(SINGERS)):
        if i in skip:
            continue
        st, p, lv = _singer(i, g, rk)
        items += A.avatar_items(st, p)
        crowd.append((st, p, lv, i))
    return items, crowd


def _notes(cam, crowd, g, every=4, size=60):
    ov = []
    for st, p, lv, i in crowd:
        if i % every:
            continue
        hc = A.head_center(st, p)
        x, y, d = project(cam, add(hc, (0, 0.8, 0)))
        if d <= 0 or not (40 < x < 1000 and 700 < y < 1560):
            continue
        ov.append({'kind': 'fx', 'name': 'notes', 'xy': (x, y), 't': g + i * 0.3, 'size': size, 'n': 3,
                   'spread': 120, 'rise': 260, 'seed': i})
    return ov


def _s10_b1(t, g):
    rk = _ring_k(g)
    mp = _milo_s10(g)
    kp = _kevin_conduct(g)
    tb = g - CUT['S10'][0]
    k = smooth(tb / 1.8)                                  # slow push-in + panic jitter
    pos = lerp((-0.9, 9.4, -103.4), (-0.7, 9.0, -103.4), k)
    fov = lerp(78.0, 72.0, k)
    cam = {'pos': pos, 'target': aim(pos, (0.9, 2.0, -94.0), fov, A.head_center('milo', mp), 1290.0), 'fov': fov}
    cam = jitter(cam, g, amp=0.03, freq=4.0)
    items = H.hall_items() + A.avatar_items('milo', mp) + A.avatar_items('kevin', kp)
    items += hat_items('milo', mp, tilt=-24.0)
    ritems, crowd = _ring_items(g, rk)
    items += ritems
    cb = [O.battery_badge(cam, st, p, lv, g + i * 0.13, scale=0.42) for (st, p, lv, i) in crowd if i % 2 == 0]
    ov = O.sort_badges(cb)
    ov += _notes(cam, crowd, g, every=3, size=56)
    ov.append(O.battery_badge(cam, 'kevin', kp, 100, g, scale=0.5))
    bm = milo_badge(cam, mp, 7, g, scale=0.95)
    ov.append(bm)
    return frame(cam, items, look('hall', center=MILO_P, radius=22), ov,
                 milo=face_px(cam, 'milo', mp), bm=bdbg(bm), n=len(items))


# punch-in staircase: one axis from the door side, straight at Milo's face
AX_POS = (0.35, 5.0, -103.3)


def _axis_cam(mp, fov, sy):
    """Camera on the fixed punch-in axis; Milo's (un-bolted) head centre lands at screen y = sy."""
    hc = A.head_center('milo', mp)
    tgt = (hc[0] * 0.6, hc[1], hc[2])
    return {'pos': AX_POS, 'target': aim(AX_POS, tgt, fov, hc, sy), 'fov': fov}


def _crowders(g, n_step):
    """Two singers squeezed in at the frame edges (b3/b4): the ring closing round the lens."""
    out = []
    spots = [((-1.95, 0.0, -98.1), 165.0, 3), ((2.45, 0.0, -98.0), -165.0, 7)]
    for j, (pos, yaw, si) in enumerate(spots[:n_step]):
        st = cast.STUDENTS[si]
        sw = math.sin(2 * math.pi * 0.9 * g + j * 2)
        p = {'pos': pos, 'yaw': yaw + 5 * math.sin(2 * g + j), 'face': 'sing',
             'mouth': 0.8 + 0.2 * math.sin(2 * math.pi * 1.2 * g + j), 'bend': 14, 'head_pitch': -6,
             'roll': 5 * sw, 'arm_l': (8 + 6 * sw, 6), 'arm_r': (8 - 6 * sw, 6),
             'head_yaw': (-1) ** j * 18.0}
        out.append((st, p))
    return out


def _s10_punch(t, g, which):
    mp = _milo_s10(g)
    rk = _ring_k(g)
    if which == 2:
        t0, fov, fov_in, sy = SIX, 74.0, 0.14, 1180.0
    elif which == 3:
        t0, fov, fov_in, sy = THREE, 56.0, 0.16, 1210.0
    else:
        t0, fov, fov_in, sy = CUE['s10_b4'], 47.0, 0.16, 1300.0
    tl = g - t0
    f = fov * (1 + fov_in) - fov * fov_in * punch(tl, 0.1, 0.12)
    cam = _axis_cam(_milo_s10(min(g, BOLT)), f, sy)
    if which == 2:
        cam = shake(cam, tl, amp=0.08, dur=0.22)
    elif which == 3:
        cam = shake(cam, tl, amp=0.14, dur=0.3)
        cam = jitter(cam, g, amp=0.015, freq=11)
    else:
        cam = jitter(cam, g, amp=0.012, freq=12)
        cam = shake(cam, g - ONE, amp=0.12, dur=0.35, freq=24)
        # second, smaller punch on 'one'
        if g >= ONE:
            cam['fov'] = cam['fov'] * (1 - 0.06 * punch(g - ONE, 0.1, 0.15))

    # bolt: last 5 frames he dashes out of frame toward the doors (screen-left/down past the lens)
    hat_m = None
    if g >= BOLT:
        tb = g - BOLT
        kb = ease_in(clamp(tb / (4 * F)))
        mp = A.run(dict(mp, face='panic'), tb, speed=3.2)
        mp['pos'] = (MILO_P[0] - 4.5 * kb, 0.0, MILO_P[2] - 1.2 * kb)
        mp['yaw'] = 180.0 + 75.0 * clamp(tb / (2 * F))
        mp['bend'] = 22
        hm = P.on_head('milo', _milo_s10(BOLT)) @ np.diag([HAT_S, HAT_S, HAT_S, 1.0])
        hat_m = trans(-0.25 * tb / F, 0.35 * tb / F, 0.0) @ hm
    items = H.hall_items() + A.avatar_items('milo', mp)
    if hat_m is not None:
        items += P.prop('party_hat', m=hat_m, tilt=-24.0 + 60 * (g - BOLT) / F)
    else:
        items += hat_items('milo', mp, tilt=-24.0)
    ritems, crowd = _ring_items(g, rk)
    items += ritems

    ov = []
    ov += _notes(cam, crowd, g, every=2 if which == 2 else 3, size=60 if which == 2 else 76)
    if which == 2:
        bm = milo_badge(cam, mp, 6, g, prev=7, since=g - SIX, scale=1.1)
        drop, dt = '-1%', g - SIX
    elif which == 3:
        bm = milo_badge(cam, mp, 3, g, prev=6, since=g - THREE, scale=1.3)
        drop, dt = '-3%', g - THREE
    else:
        if g < ONE:
            bm = milo_badge(cam, mp, 3, g, scale=1.35)
            drop, dt = None, 0
        else:
            sc = 1.35 + 0.45 * overshoot((g - ONE) / 0.22, 0.2)
            # digits tick 3 -> 1 twice as fast (0.15 s) so the flashing 1% holds longer before the bolt
            bm = milo_badge(cam, mp, 1, g, prev=3, since=2.0 * (g - ONE), scale=sc, max_nudge=220.0)
            drop, dt = '-2%', g - ONE
        if g >= BOLT and bm is None:
            pass
    if which == 4 and g >= ONE:
        # red alarm pulse on the edges, synced to the alarm/pulse sfx (2 pulses/s from the pulse cue)
        tp = g - CUE['sfx_s10_pulse']
        st = 0.55 + 0.45 * math.cos(2 * math.pi * 2.2 * max(0.0, tp))
        st *= ease_out((g - ONE) / 0.08)
        items += red_vignette(cam, 0.85 * st)
        hc = A.head_center('milo', mp)
        ov.append({'kind': 'fx', 'name': 'sweatdrops', 'xy': px(cam, add(hc, (0.4, 0.3, 0))), 't': (g - ONE) % 0.7,
                   'size': 120, 'n': 3})
        ov.append({'kind': 'fx', 'name': 'sweatdrops', 'xy': px(cam, add(hc, (-0.5, 0.1, 0))),
                   't': (g - ONE + 0.35) % 0.7, 'size': 110, 'n': 2})
    elif which == 4:
        items += red_vignette(cam, 0.25 + 0.1 * math.sin(2 * math.pi * 2.2 * g))
    if which == 3:
        items += red_vignette(cam, 0.18 * ease_out((g - THREE) / 0.1))
    if bm is not None and drop and dt >= 0:
        dr = O.drain_at(bm, dt, drop)
        bw, bh = O.badge_size(bm['pct'], bm['scale'])
        ds = max(0.6, min(1.3, bm['scale']))
        dr['xy'] = (min(bm['xy'][0] + bw * 0.5 + 40 * bm['scale'], 950.0 - 150.0 * ds), bm['xy'][1] + 0.9 * bh)   # beside/below the badge: its float-up stays out of the caption band
        ov.append(dr)
    ov.append(bm)
    return frame(cam, items, look('hall', center=MILO_P, radius=20), ov,
                 milo=face_px(cam, 'milo', mp), bm=bdbg(bm), n=len(items))


def s10(t, g):
    if g < SIX:
        return _s10_b1(t, g)
    if g < THREE:
        return _s10_punch(t, g, 2)
    if g < CUE['s10_b4']:
        return _s10_punch(t, g, 3)
    return _s10_punch(t, g, 4)


# ====================================================================== S11
YD = Y.YARD
BANG, SKID = CUE['s11_bang'], CUE['s11_skid']


def _doors(g):
    """0 until the bang, bursts to ~1.08 in 3 frames, settles to 1."""
    t = g - BANG
    if t < 0:
        return 0.0
    if t < 3 * F:
        return 1.08 * ease_out(t / (3 * F))
    u = t - 3 * F
    return 1.0 + 0.08 * math.exp(-6 * u) * math.cos(14 * u)


def _s11_b1(t, g):
    tb = g - BANG
    # Milo: right behind the glass at the bang, then sprints toward the camera
    z0 = -30.7                       # shoulder hits the push bars on the bang
    z = z0 + 11.0 * tb if tb >= 0 else z0 - 0.4 + 6.0 * (tb + 0.07)
    ground = YD['sill_y'] if z < -26.6 else (YD['step'][1] if z < -25.6 else 0.0)
    mp = A.run({'pos': (0.0, ground, z), 'yaw': 0.0, 'face': 'panic', 'sweat': 3,
                'flush': lerp(1.0, 0.55, clamp(tb / 1.2))}, g, speed=3.0)
    mp['bend'] = 18
    mp['head_pitch'] = -14
    mp['arm_l'] = (mp['arm_l'][0] * 1.5, 14)
    mp['arm_r'] = (mp['arm_r'][0] * 1.5, 14)
    # camera glides back with him, low and energetic
    cz = lerp(-11.0, -6.8, smooth(clamp(tb / 1.2)) if tb > 0 else 0.0)
    cam = {'pos': (0.6, 4.2, cz), 'target': (0.0, 5.3, z - 3.0), 'fov': 54.0}
    cam = shake(cam, tb, amp=0.25, dur=0.3, freq=20)
    items = Y.yard_items(doors=_doors(g)) + A.avatar_items('milo', mp)
    ov = []
    if tb >= 0:
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': px(cam, A.head_center('milo', mp)), 't': tb,
                   'dir': 'radial', 'strength': 0.6})
    bm = milo_badge(cam, mp, 1, g, min_scale=0.95)
    ov.append(bm)
    return frame(cam, items, look('yard', center=(0, 0, z), radius=26), ov,
                 milo=face_px(cam, 'milo', mp), bm=bdbg(bm), z=round(z, 2))


def _milo_skid_pose(g):
    """Last stretch of the sprint -> skid on SKID -> slides to a stop at milo_stand, yaw ramps to 75."""
    a = CUE['s11_b2']
    ts = g - SKID
    A0 = (1.55, 0.0, -2.9)          # where he is at the b2 cut (last stretch, past Maya's line)
    SK = (1.85, 0.0, -1.1)           # where the skid starts (on SKID)
    MS = YD['milo_stand']
    if ts < 0:
        u = clamp((g - a) / (SKID - a))
        pos = lerp(A0, SK, u)
        p = A.run({'pos': pos, 'yaw': 22.0, 'face': 'panic', 'sweat': 2, 'flush': 0.5}, g, speed=3.0)
        p['bend'] = 16
        return p, 0.0
    slide = 0.55
    u = ease_out(clamp(ts / slide))
    pos = lerp(SK, MS, u)
    k = overshoot(clamp(ts / 0.14), 0.15) if ts < slide else 1.0 - smooth((ts - slide) / 0.25)
    yaw = lerp(22.0, 75.0, ease_out(clamp(ts / 0.45)))
    p = A.skid({'pos': pos, 'yaw': yaw, 'face': 'strain' if ts < 0.4 else 'nervous_smile', 'sweat': 2,
                'flush': 0.45}, k)
    if ts >= slide:
        # stopped: upright, panting (breath bob), arms easing down
        kk = smooth((ts - slide) / 0.25)
        p['arm_l'] = lerp(p['arm_l'], (8, 8), kk)
        p['arm_r'] = lerp(p['arm_r'], (8, 8), kk)
        p['bend'] = 10 + 4 * math.sin(2 * math.pi * 2.4 * ts)
        p['lift'] = 0.0
        p['face'] = 'nervous_smile'
        p['mouth'] = 0.5
        p['head_pitch'] = -4 + 3 * math.sin(2 * math.pi * 2.4 * ts)
    return p, ts


def _maya(g):
    sp = YD['sit_pos']
    ts = g - SKID
    up = smooth(clamp((ts + 0.1) / 0.3))
    p = {'pos': (sp[0], 0, sp[2]), 'yaw': 0, 'head_yaw': lerp(-8.0, -30.0, up), 'head_pitch': lerp(4.0, -12.0, up),
         'face': 'soft_smile' if ts < 0.35 else 'happy'}
    p = A.sit(p, YD['seat_y'])
    # little wave with the hand nearer Milo once he has stopped
    if ts > 0.45:
        tw = ts - 0.45
        kw = ease_out(tw / 0.2)
        p['arm_l'] = (lerp(22.0, 128.0, kw) + 10 * math.sin(2 * math.pi * 2.6 * tw) * kw, lerp(4.0, -6.0, kw))
    p['blink'] = blink_at(g, 2.7, 0.4)
    return p


def _s11_b2(t, g):
    mp, ts = _milo_skid_pose(g)
    my = _maya(g)
    cam = {'pos': (15.0, 4.6, 18.5), 'target': (3.9, 4.5, 0.0), 'fov': 44.0}
    tb = g - CUE['s11_b2']
    cam['target'] = lerp(cam['target'], (3.7, 4.6, 0.6), smooth(tb / 1.4))
    cam = shake(cam, ts, amp=0.08, dur=0.25)
    items = Y.yard_items() + A.avatar_items('milo', mp) + A.avatar_items('maya', my)
    ov = []
    for i, dp in enumerate(YD['dust']):
        td = ts - i * 0.09
        if 0 <= td < 0.95:
            items += P.puff(dp, 2.4 + 0.5 * i, td)
    if ts >= 0:
        fp = mp['pos']
        ov.append({'kind': 'fx', 'name': 'dust', 'xy': px(cam, fp), 't': ts, 'size': 230})
    bm = milo_badge(cam, mp, 1, g, min_scale=0.9)
    ov.append(bm)
    return frame(cam, items, look('yard', center=YD['milo_stand'], radius=26), ov,
                 milo=face_px(cam, 'milo', mp), maya=face_px(cam, 'maya', my), bm=bdbg(bm))


def s11(t, g):
    if g < CUE['s11_b2']:
        return _s11_b1(t, g)
    return _s11_b2(t, g)


SHOTS = {'S09': s09, 'S10': s10, 'S11': s11}
