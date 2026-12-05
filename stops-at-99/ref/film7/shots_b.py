"""shots_b.py - S03 (the packed hallway: eye contact -3%, small talk -10%), S04 (full stealth mode),
S05 (army crawl past the chatty teacher, 15 -> 12).  Owner: ANIMATOR B.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  Each frame dict carries a '_dbg'
entry (ignored by the renderer) with the poses/cameras used, for the measuring scripts in tests/anim_b/.
"""
import math
import numpy as np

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
STU = cast.STUDENTS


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


def spring(t, freq=3.0, damp=5.0):
    if t < 0:
        return 0.0
    return math.exp(-damp * t) * math.cos(2 * math.pi * freq * t)


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def px(cam, xyz):
    x, y, _ = project(cam, xyz)
    return (float(x), float(y))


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


def punch(cam, tb, amt=0.2, dur=0.13):
    """Zoom punch: fov down by amt over ~4 frames with a little overshoot, then held."""
    if tb < 0:
        return cam
    c = dict(cam)
    k = overshoot(tb / dur)
    c['fov'] = cam['fov'] * (1 - amt * k)
    return c


def blink_at(t, period=3.1, phase=0.0):
    u = ((t + phase) % period)
    if u < 0.18:
        return math.sin(math.pi * u / 0.18)
    return 0.0


def talk_mouth(t, rate=7.0, phase=0.0):
    """Mouth flap 0.15..0.85 for 'talk' faces."""
    a = 2 * math.pi * rate * t + phase
    return 0.5 + 0.35 * math.sin(a) * abs(math.sin(0.37 * a + 1.0)) ** 0.3


def badge(cam, style, pose, pct, g, prev=None, since=None, anchor=None, min_scale=None, **kw):
    b = O.battery_badge(cam, style, pose, pct, g, prev=prev, since=since, anchor=anchor, **kw)
    if b is not None and min_scale is not None and b['scale'] < min_scale:
        b = O.battery_badge(cam, style, pose, pct, g, prev=prev, since=since, anchor=anchor, scale=min_scale, **kw)
    return b


def drain_below(b, t, text='-3%'):
    """'-3%' popup just under the badge's right half (clear of the caption band and of the ticking digits)."""
    if not b:
        return None
    bw, bh = O.badge_size(b['pct'], b['scale'])
    return {'kind': 'drain', 'xy': (b['xy'][0] + 0.30 * bw, b['xy'][1] + 1.75 * bh), 't': t, 'text': text,
            'size': 1.1}


def milo_pct(g):
    """Milo's badge state for this act -> (pct, prev, since)."""
    if g >= CUE['s05_twelve']:
        return 12, 15, g - CUE['s05_twelve']
    if g >= CUE['s03_three']:
        return 15, 18, g - CUE['s03_three']
    return 18, None, None


def milo_badge(cam, pose, g, anchor=None, min_scale=0.85):
    pct, prev, since = milo_pct(g)
    return badge(cam, 'milo', pose, pct, g, prev=prev, since=since, anchor=anchor, min_scale=min_scale)


def face_px(cam, style, pose):
    hc = A.head_center(style, pose)
    ht = A.head_top(style, pose)
    a = px(cam, hc)
    b = px(cam, ht)
    return (round(a[0]), round(a[1])), round(abs(a[1] - b[1]) * 2)


def frame(cam, items, center, ov, radius=22, **dbg):
    fr = {'cam': cam, 'items': items, **look('hall', center=center, radius=radius),
          'overlay': [o for o in ov if o]}
    fr['_dbg'] = dbg
    return fr


# ------------------------------------------------------------------ crowd (S03 b1)
def _crowd(g, zmax=-11.0, skip=()):
    """Cheerful hallway crowd: (style, pose, level) for every crowd spot behind zmax + a few walkers.
    One RNG per person seeded from (seed, index); every draw unconditional."""
    out = []
    spots = HALL['crowd_spots']
    yaws = HALL['yaw']['crowd_spots']
    for i, sp in enumerate(spots):
        r = np.random.default_rng((303, i))
        ph = float(r.uniform(0, 6.0))
        kind = int(r.integers(0, 4))
        lv = int(r.integers(85, 100))
        sty = STU[int(r.integers(0, 12))] if i >= 12 else STU[i % 12]
        if sp[2] > zmax or i in skip:
            continue
        tt = g + ph
        p = {'pos': sp, 'yaw': yaws[i], 'blink': blink_at(g, 2.6 + 0.3 * (i % 4), ph)}
        if kind == 0:
            p = A.wave(p, tt, 'r' if i % 2 else 'l')
            p['face'] = 'wave_smile'
        elif kind == 1:
            p = A.clap(p, tt, rate=2.0, sway=1.0)
            p['face'] = 'laugh'
        elif kind == 2:
            p.update(face='talk', mouth=talk_mouth(tt, 6.0, ph),
                     arm_r=(40 + 25 * math.sin(4.0 * tt), 12), head_yaw=8 * math.sin(1.3 * tt))
        else:
            p.update(face='smile_big', lift=0.12 * abs(math.sin(3.0 * tt)),
                     arm_l=(10, 8), arm_r=(150, 20 + 15 * math.sin(5 * tt)))
        out.append((sty, p, lv))
    # walkers down the middle (toward / away from camera)
    for j in range(12):
        r = np.random.default_rng((304, j))
        x = float(r.uniform(-3.0, 3.6))
        z0 = float(r.uniform(-80.0, -24.0))
        d = 1.0 if r.uniform() < 0.5 else -1.0
        lv = int(r.integers(85, 100))
        ph = float(r.uniform(0, 3))
        sty = STU[(j * 5 + 3) % 12]
        z = z0 + d * 2.2 * (g - CUT['S03'][0])
        p = A.walk({'pos': (x, 0.0, z), 'yaw': 0.0 if d > 0 else 180.0,
                    'face': 'smile_big' if j % 2 else 'wave_smile', 'blink': blink_at(g, 3.0, ph)}, g + ph, speed=1.4)
        if j % 3 == 0:
            p = A.wave(p, g + ph, 'r')
        if z < zmax:
            out.append((sty, p, lv))
    return out


# ====================================================================== S03
CORNER = HALL['corner_peek']


def _milo_peek(g, lean=1.0, face='nervous_smile', **kw):
    """Milo at the corner, facing -Z (down the hall), leaning round the corner toward +X."""
    base = (CORNER[0] + 0.4, 0.0, CORNER[2] - 0.1)
    p = {'pos': base, 'yaw': 180.0, 'roll': 14.0 * lean, 'head_yaw': -14.0 * lean, 'head_pitch': 2,
         'arm_l': (6, 4), 'arm_r': (6, 2), 'face': face, 'blink': blink_at(g, 2.7, 0.4),
         'lift': 0.02 * math.sin(2 * math.pi * 0.45 * g)}
    p.update(kw)
    return p


def _s03_b1(t, g):
    tb = g - CUT['S03'][0]
    T = CUE['s03_b2'] - CUT['S03'][0]
    u = smooth(tb / T)
    # dolly-zoom: camera pushes toward the doors while the fov widens -> the corridor stretches away
    u = smooth(clamp((g - CUE['s03_b1'] + 0.05) / 1.35))
    zc = lerp(3.6, 0.0, u)
    fov = lerp(30.0, 57.0, u)
    cam = {'pos': (-6.2, 6.9, zc), 'target': (-1.6, 3.2, zc - 40.0), 'fov': fov}
    mp = _milo_peek(g, lean=1.0, face='nervous_smile')
    crowd = _crowd(g, zmax=-11.0, skip=(0, 1, 3, 4))
    items = H.hall_items() + A.avatar_items('milo', mp)
    for s, p, lv in crowd:
        items += A.avatar_items(s, p)
    cb = []
    for i, (s, p, lv) in enumerate(crowd):
        if i % 2 == 0:                     # thinned (fixed subset, so nothing pops between frames)
            cb.append(O.battery_badge(cam, s, p, lv, g + i * 0.13))
    ov = O.sort_badges(cb)
    mb = None
    return frame(cam, items, (-2.0, 0, -30.0), ov + [mb], radius=40, milo=mp)


def _s03_b2(t, g):
    tb = g - CUE['s03_b2']
    t3 = g - CUE['s03_three']
    # reverse angle: in the hall looking back (+Z) at Milo's face poking round the corner
    cam = {'pos': (-1.0, 5.4, -16.0), 'target': (-5.816, 5.711, -5.366), 'fov': 40}
    cam['fov'] -= 2.0 * smooth(tb / 1.7)
    if t3 >= 0:
        cam = shake(cam, t3, amp=0.05, dur=0.22)
    flinch = overshoot(t3 / 0.12) if t3 >= 0 else 0.0
    face = 'nervous_smile' if t3 < -0.25 else ('raised_brow' if t3 < 0 else 'pinpoint')
    look_dx = 0.0
    if -0.45 < t3 < 0:
        look_dx = -0.6
    mp = _milo_peek(g, lean=1.0 - 0.15 * flinch, face=face, look=(look_dx, 0.0),
                    head_pitch=2 - 6 * flinch, sweat=1 if t3 >= 0 else 0)
    mp['arm_l'] = (-35, -18)
    if t3 >= 0:
        mp['blink'] = 0.0
    # passing student, near-foreground edge, walking across toward +Z; she turns her head and waves at Milo
    sx = -4.3 - 0.2 * smooth(tb / 1.7)
    sz = -3.9 - 1.25 * tb
    sp = A.walk({'pos': (sx, 0.0, sz), 'yaw': 165.0, 'face': 'wave_smile', 'head_yaw': 40.0, 'look': (0.8, 0.0),
                 'blink': blink_at(g, 3.3, 1.0)}, g, speed=1.2, amp=0.6)
    if tb > 0.35:
        sp = A.wave(sp, g, 'l', speed=2.6)
    items = H.hall_items() + A.avatar_items('milo', mp) + A.avatar_items('stu6', sp)
    ov = [badge(cam, 'stu6', sp, 97, g + 0.4)]
    mb = milo_badge(cam, mp, g)
    if -0.28 <= t3 < 0.55:
        e1 = px(cam, A.head_center('stu6', sp))
        e2 = px(cam, A.head_center('milo', mp))
        ov.append({'kind': 'fx', 'name': 'eyecontact', 'xy': e1, 'xy2': e2, 't': t3 + 0.28, 'size': 14})
    ov.append(mb)
    if t3 >= 0 and mb:
        ov.append(drain_below(mb, t3))
        ov.append({'kind': 'pricetag', 'xy': (330, 1420), 't': t3, 'text': 'EYE CONTACT', 'cost': '-3%',
                   'icon': 'eye', 'angle': -5, 'size': 0.85})
    return frame(cam, items, CORNER, ov, milo=mp, stu=sp)


def _s03_b3(t, g):
    tb = g - CUE['s03_b3']
    t10 = g - CUE['s03_ten']
    cam = {'pos': (-1.6, 5.3, -15.0), 'target': (-5.542, 5.443, -5.259), 'fov': 34}
    cam['fov'] -= 2.0 * smooth(tb / 1.4)
    yank_t = g - (CUE['s03_ten'] + 0.24)
    yk = ease_in(yank_t / 0.16) if yank_t > 0 else 0.0
    face = 'nervous_smile' if t10 < 0 else 'pinpoint'
    mp = _milo_peek(g, lean=1.0 - 1.6 * yk, face=face, look=(0.5, 0.0) if t10 < 0 else (0.0, 0.0),
                    sweat=2 if t10 >= 0 else 1)
    mp['pos'] = add(mp['pos'], (-1.4 * yk, 0, 0))
    if t10 >= 0:
        mp['blink'] = 0.0
    # far-too-friendly student leans in right beside him (screen left of him? -> hall side)
    k_in = overshoot(tb / 0.22)
    cx = lerp(-0.6, -2.95, k_in)
    cp = {'pos': (cx, 0.0, -7.0), 'yaw': 192.0, 'bend': 10 * k_in, 'face': 'talk', 'roll': -12 * k_in,
          'mouth': talk_mouth(g, 8.0), 'head_yaw': 22 + 6 * math.sin(5 * g), 'head_pitch': -4, 'look': (0.8, 0.1),
          'arm_r': (60 + 30 * math.sin(9 * g), -10), 'arm_l': (20, 6), 'blink': blink_at(g, 2.9, 0.2)}
    items = H.hall_items() + A.avatar_items('milo', mp) + A.avatar_items('stu3', cp)
    ov = [badge(cam, 'stu3', cp, 99, g + 0.7, scale=0.95)]
    mb = milo_badge(cam, mp, g)
    ov.append(mb)
    if t10 >= 0:
        cpx = px(cam, A.head_center('stu3', cp))
        ov.append({'kind': 'pricetag', 'xy': (cpx[0] + 385, 1535), 't': t10, 'text': 'SMALL TALK', 'cost': '-10%',
                   'icon': 'chat', 'angle': 6, 'size': 1.0})
    return frame(cam, items, CORNER, ov, milo=mp, stu=cp)


def s03(t, g):
    if g < CUE['s03_b2']:
        return _s03_b1(t, g)
    if g < CUE['s03_b3']:
        return _s03_b2(t, g)
    return _s03_b3(t, g)


# ====================================================================== S04
BTL = HALL['back_to_lockers']


def s04(t, g):
    ts = g - CUE['sfx_s04_slam']
    tst = g - CUE['s04_stealth']
    t_end = CUT['S04'][1] - g          # seconds left in the shot
    # slam: a frame of travel, then flat against the lockers ON the slam cue (squash, shake)
    travel = 0.0 if ts >= 0 else clamp(-ts / 0.03) * 0.5
    sq = 1.0 - 0.06 * spring(ts, 4.0, 9.0) if ts >= 0 else 1.0
    p = A.back_to_wall({'pos': (BTL[0] + travel, 0.0, BTL[2]), 'yaw': 90.0}, 'r')
    sp = 1.0 - math.exp(-ts / 0.05) if ts >= 0 else 0.4          # arms slap flat against the lockers
    p['arm_l'] = (-4.0, 36 + 24 * sp)
    p['arm_r'] = (-4.0, 36 + 24 * sp)
    # spy routine: eyes + head snap down the hall (screen right), up the hall, back down; hold on 'stealth'
    ph = g - CUE['s04_b1']
    keys = [(-1.0, 28.0, 0.9), (0.30, -26.0, -0.9), (0.62, 30.0, 0.95)]
    hy, lx = keys[0][1], keys[0][2]
    for k0, (tk, yv, lv) in enumerate(keys[1:]):
        if ph >= tk:
            prev = keys[k0]
            k = overshoot((ph - tk) / 0.12)
            hy = lerp(prev[1], yv, k)
            lx = lerp(prev[2], lv, clamp(k * 1.6))
    p.update(face='squint', look=(lx, 0.05), head_yaw=hy, head_pitch=-4, roll=-2.0 * math.sin(2 * math.pi * 0.5 * g),
             squash=sq, sweat=1, blink=0.0, lift=0.015 * math.sin(2 * math.pi * 0.6 * g))
    if tst >= 0:                                   # on 'stealth': tiny determined nod and eyebrows down
        p['head_pitch'] = -4 + 5 * spring(tst, 3.0, 7.0)
    # drop straight down out of frame in the last ~5 frames
    dk = ease_in((5.5 * F - t_end) / (5.0 * F)) if t_end < 5.5 * F else 0.0
    if dk > 0:
        p['lift'] = -5.5 * dk
        p['face'] = 'determined'
    cam = {'pos': (2.4, 4.6, -17.6), 'target': (-6.275, 5.509, -14.013), 'fov': 47.0}
    cam['fov'] -= 2.0 * smooth((g - CUT['S04'][0]) / 1.0)
    cam = punch(cam, tst, amt=0.26)
    cam = shake(cam, ts, amp=0.12, dur=0.25)
    items = H.hall_items() + A.avatar_items('milo', p)
    mb = milo_badge(cam, p, g, min_scale=0.9)
    ov = [mb]
    if 0 <= ts < 0.4:
        hc = A.head_center('milo', p)
        for dz in (-1.6, 1.6):
            ov.append({'kind': 'fx', 'name': 'pop', 'xy': px(cam, add(hc, (-0.3, -0.9, dz))), 't': ts, 'size': 170})
    return frame(cam, items, BTL, ov, milo=p)


# ====================================================================== S05
TS = HALL['teacher_spot']
CA, CB = HALL['crawl_a'], HALL['crawl_b']
STUD_A = (-5.0, 0.0, -31.0)            # by the lockers behind her, facing the teacher (and the -Z cameras)
STUD_B = (0.9, 0.0, -39.2)
S05_B1B = CUE['s05_b1'] + 0.94          # second setup of b1 (low tracking) starts between squeak3 and squeak4


def _stud_levels(g):
    """The bored students' badges tick down a point every 0.55 s while the teacher talks."""
    k = int(max(0.0, g - CUE['s05_b1'] + 0.2) // 0.55)
    k = min(k, 4)
    ks = g - CUE['s05_b1'] + 0.2 - 0.55 * k
    a = (34 - k, 35 - k if k > 0 else None, ks if k > 0 else None)
    b = (41 - k, 42 - k if k > 0 else None, ks if k > 0 else None)
    return a, b


def _milo_crawl_z(g):
    s0 = CUT['S05'][0]
    z = -38.6 - 0.85 * (g - s0)
    if g > CUE['s05_twelve']:            # freeze two frames, then scramble faster
        tz = g - CUE['s05_twelve']
        z = -38.6 - 0.85 * (CUE['s05_twelve'] - s0)
        if tz > 2 * F:                   # nervous scrabble, then a cartoon zip out under the camera
            u = tz - 2 * F
            z -= 0.9 * u
            if tz > 0.42:
                z -= 320.0 * (tz - 0.42) ** 2
    return z


def _crawl_phase(g):
    """Crawl cycle phase: one stroke per squeak (0.36 s apart), cycle = 2 strokes."""
    return (g - CUE['sfx_s05_squeak1']) / 0.72


def _milo_crawl(g, face='determined', sweat=2, blink=None):
    t12 = g - CUE['s05_twelve']
    if t12 < 0:
        ph = _crawl_phase(g)
    elif t12 < 2 * F:
        ph = _crawl_phase(CUE['s05_twelve'])
    else:
        ph = _crawl_phase(CUE['s05_twelve']) + (t12 - 2 * F) / 0.72 * 2.2
    z = _milo_crawl_z(g)
    return A.crawl({'pos': (CA[0] - 0.85, 0.0, z + 4.16), 'yaw': 168.0, 'face': face, 'sweat': sweat,
                    'blink': blink_at(g, 2.4, 0.2) if blink is None else blink}, ph), z


def _teacher(g):
    tp = {'pos': TS, 'yaw': 128.0, 'face': 'talk', 'mouth': talk_mouth(g, 7.5),
          'arm_r': (62, -42), 'arm_l': (78 + 26 * abs(math.sin(2.6 * g)), 4 + 14 * math.sin(1.7 * g)),
          'head_yaw': 10 * math.sin(1.1 * g), 'head_pitch': -2, 'blink': blink_at(g, 2.5, 0.3)}
    clip = P.prop('clipboard', m=P.held_m(A.hand_matrix('teacher', tp, 'r'), (tp['yaw'], -12, 0), (-0.35, -0.45, 0.55)))
    return tp, clip


def _students(g, glance=0.0):
    sa = {'pos': STUD_A, 'yaw': 168.0, 'face': 'bored', 'head_pitch': 6, 'blink': blink_at(g, 3.4, 0.9),
          'arm_l': (4, 2), 'arm_r': (4, 2), 'bend': 3, 'head_yaw': -8}
    sb = {'pos': STUD_B, 'yaw': 165.0, 'face': 'bored', 'head_pitch': 4, 'bend': 4,
          'blink': blink_at(g, 3.0, 2.1), 'arm_l': (0, -6), 'arm_r': (0, -6)}
    if glance > 0:
        sa.update(head_yaw=-8 + 26 * glance, head_pitch=6 + 30 * glance, bend=3 + 10 * glance,
                  face='raised_brow', blink=0.0, look=(0.5 * glance, -0.9 * glance))
    return sa, sb


def _s05_scene(g, cam, mp, z, glance=0.0, extra_ov=()):
    tp, clip = _teacher(g)
    sa, sb = _students(g, glance)
    items = H.hall_items() + A.avatar_items('milo', mp) + A.avatar_items('teacher', tp) + clip
    items += A.avatar_items('stu8', sa) + A.avatar_items('stu11', sb)
    (la, pa, sa_s), (lb, pb, sb_s) = _stud_levels(g)
    ov = O.sort_badges([badge(cam, 'teacher', tp, 96, g + 0.3),
                        badge(cam, 'stu8', sa, la, g, prev=pa, since=sa_s),
                        badge(cam, 'stu11', sb, lb, g + 0.5, prev=pb, since=sb_s)])
    return items, ov, tp, sa, sb


def _s05_b1a(t, g):
    """Establishing: the teacher lecturing two bored students; Milo crawling along the lockers at her feet."""
    mp, z = _milo_crawl(g)
    mp.update(head_yaw=-30.0 + mp.get('head_yaw', 0.0), head_pitch=-74.0)
    tb = g - CUT['S05'][0]
    cam = {'pos': (5.0 - 0.2 * tb, 8.5 - 0.3 * tb, -46.0 + 0.5 * tb), 'target': (-4.884, 5.007, -36.536), 'fov': 62}
    items, ov, tp, sa, sb = _s05_scene(g, cam, mp, z)
    ov.append(milo_badge(cam, mp, g, anchor=A.head_peak('milo', mp)))
    return frame(cam, items, (-3.6, 0, -37.5), ov, radius=24, milo=mp, teacher=tp, sa=sa, sb=sb)


def _s05_b1b(t, g):
    """Low floor-level tracking slide with Milo, the teacher's legs right beside him."""
    mp, z = _milo_crawl(g)
    cam = {'pos': (-4.6, 1.2, z - 6.6), 'target': (-5.38, 2.75, z), 'fov': 56}
    items, ov, tp, sa, sb = _s05_scene(g, cam, mp, z)
    ov.append(milo_badge(cam, mp, g, anchor=A.head_peak('milo', mp)))
    return frame(cam, items, (CA[0], 0, z), ov, milo=mp, teacher=tp, sa=sa, sb=sb)


def _s05_b2(t, g):
    t12 = g - CUE['s05_twelve']
    zc = _milo_crawl_z(CUE['s05_twelve'])
    face = 'determined' if t12 < 0 else ('pinpoint' if t12 < 0.22 else 'panic')
    mp, z = _milo_crawl(g, face=face, sweat=3 if t12 >= 0 else 2, blink=0.0)
    gl = smooth((g - (CUE['s05_twelve'] - 0.2)) / 0.15)
    cam = {'pos': (-5.0, 1.5, -48.0), 'target': (-5.25, 2.8, -40.43), 'fov': 40}
    cam['fov'] -= 3.0 * smooth((g - CUE['s05_b2']) / 0.8)
    if t12 >= 0:
        cam = shake(cam, t12, amp=0.06, dur=0.2)
    items, ov, tp, sa, sb = _s05_scene(g, cam, mp, z, glance=gl)
    mb = milo_badge(cam, mp, g, anchor=A.head_peak('milo', mp))
    if -0.15 <= t12 < 0.5 and mb:
        e1 = px(cam, A.head_center('stu8', sa))
        e2 = px(cam, A.head_center('milo', mp))
        ov.append({'kind': 'fx', 'name': 'eyecontact', 'xy': e1, 'xy2': e2, 't': t12 + 0.15, 'size': 12})
    ov.append(mb)
    if t12 >= 0:
        ov.append(drain_below(mb, t12))
    if t12 > 0.40:
        ov.insert(0, {'kind': 'fx', 'name': 'speed', 'dir': 'radial', 'xy': (560, 1450), 't': t12 - 0.40,
                      'strength': 0.7})
    return frame(cam, items, (CA[0], 0, z), ov, milo=mp, teacher=tp, sa=sa, sb=sb)


def s05(t, g):
    if g < S05_B1B:
        return _s05_b1a(t, g)
    if g < CUE['s05_b2']:
        return _s05_b1b(t, g)
    return _s05_b2(t, g)


SHOTS = {'S03': s03, 'S04': s04, 'S05': s05}
