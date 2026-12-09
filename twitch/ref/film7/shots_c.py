"""shots_c.py - ACT B part 2 (S06-S08): the cardboard-box shuffle, three feet from the exit, Kevin rips the box off.
Owner: ANIMATOR C.  Pure functions of (t, g); all sync from timing.CUE / CUT.

S06  b1 medium: the box lands over Milo in the hall (squash-bounce), eyes blink and dart.      badge 12
     b2 side tracking: the box crab-shuffles on the tiptoe rhythm, freezes when a student looks.
     b3 close two-shot: a curious student leans in to peer at the eye holes; 12 -> 8 on s06_eight; scuttle.
S07  b1 long-lens low shot from behind the box at world.AMBUSH, sunlit glass doors huge behind it.   badge 8
     b2 tighter on the same axis: happy hop on s07_free; Kevin sneaks in beside the box (spikes + grin).
S08  b1 hall-side low 3/4: Kevin looms, the eyes slide to him, wind-up, YANK on s08_yank (whip-zoom, shake,
        flash), Milo exposed crouching, 8 -> 7 on sfx_s08_drain, hold the tableau to the cut.
"""
import math
import numpy as np

from timing import CUT, CUE, FPS
from world import look, AMBUSH, KEVIN_SPOT
import avatar as A
import props as P
import overlay as O
import set_school as H
import cast
from engine import project, mat_trs

F = 1.0 / FPS
HALL = H.HALL
DBG = {}            # debug side channel (measurements for the test scripts; never read by the renderer)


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
    """0 -> 1 with a little overshoot and settle."""
    x = clamp(x)
    if x >= 1:
        return 1.0
    return 1 - math.exp(-6 * x) * math.cos(9 * x) * (1 - x) + amt * math.sin(math.pi * x) * (1 - x)


def spring(t, freq=3.0, damp=5.0):
    if t < 0:
        return 0.0
    return math.exp(-damp * t) * math.cos(2 * math.pi * freq * t)


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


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


def face_px(cam, style, pose):
    """(x, y, face height px) of the head: centre projected, height = the 1.2-tall head cylinder (no hair)."""
    hc = np.array(A.head_center(style, pose))
    hs = 0.6 * float(cast.STYLES[style].get('scale', 1.0)) * float(pose.get('scale', 1.0)) * \
        float(cast.STYLES[style].get('head_scale', 1.0))
    a = project(cam, tuple(hc))
    b = project(cam, tuple(hc + (0, hs, 0)))
    c = project(cam, tuple(hc - (0, hs, 0)))
    return (round(a[0]), round(a[1]), round(abs(c[1] - b[1])))


def yaw_to(src, dst):
    return math.degrees(math.atan2(dst[0] - src[0], dst[2] - src[2]))


def aim_arm(style, pose, side, world_pt):
    """(fwd, side) for `side` arm pointing at a world point (ignores bend/pitch/roll of the body)."""
    p = pose.get('pos', (0, 0, 0))
    sc = float(cast.STYLES[style].get('scale', 1.0)) * float(pose.get('scale', 1.0))
    yw = math.radians(pose.get('yaw', 0.0))
    d = np.array(world_pt, float) - np.array(p, float)
    lx = d[0] * math.cos(yw) - d[2] * math.sin(yw)
    lz = d[0] * math.sin(yw) + d[2] * math.cos(yw)
    return A._arm_aim(side, (lx / sc, d[1] / sc, lz / sc))


# ------------------------------------------------------------------ badges
def milo_pct(g):
    """-> (pct, prev, since) for Milo's badge at global time g (continuity: 12 -> 8 -> 7)."""
    if g < CUE['s06_eight']:
        return 12, None, None
    if g < CUE['s06_eight'] + 1.0:
        return 8, 12, g - CUE['s06_eight']
    if g < CUE['sfx_s08_drain']:
        return 8, None, None
    return 7, 8, g - CUE['sfx_s08_drain']


def hero_badge(cam, g, anchor=None, style=None, pose=None, min_scale=0.85, scale=None):
    pct, prev, since = milo_pct(g)
    b = O.battery_badge(cam, style, pose, pct, g, prev=prev, since=since, anchor=anchor, scale=scale)
    if scale is None and (b is None or b['scale'] < min_scale):
        b2 = O.battery_badge(cam, style, pose, pct, g, prev=prev, since=since, anchor=anchor,
                             scale=max(min_scale, b['scale'] if b else min_scale))
        b = b2 or b
    return b


def finish(cam, items, center, ov, radius=24, strength=None, sid=None, extra=None):
    fr = {'cam': cam, 'items': items, **look('hall', center=center, radius=radius, strength=strength),
          'overlay': [o for o in ov if o]}
    return fr


# ------------------------------------------------------------------ the box + Milo inside
def box_and_milo(feet, yaw, g, eyes=(0, 0), blink=0.0, legs=None, lift=0.0, roll=0.0, pitch=0.0,
                 sq=(1.0, 1.0, 1.0), drop=0.0):
    """Milo standing inside the worn box (only jeans + sneakers show). Box and body share one pivot at the rim so
    roll / pitch / lift move them as one piece. -> (items, box_top, milo_pose)."""
    bpos = (feet[0], feet[1] + P.BOX_WEAR_Y + lift, feet[2])
    rot = (yaw, pitch, roll)
    mp = {'pos': bpos, 'pivot': (0.0, P.BOX_WEAR_Y, 0.0), 'yaw': yaw, 'pitch': pitch, 'roll': roll,
          'arm_l': (0, -4), 'arm_r': (0, -4), 'face': 'nervous_smile'}
    if legs:
        mp.update(legs)
    items = A.avatar_items('milo', mp)
    dpos = (bpos[0], bpos[1] + drop, bpos[2])          # drop: the box alone is still falling onto him
    items += P.prop('box', pos=dpos, rot=rot, scale=sq, eyes=eyes, blink=blink)
    top = P.box_top(dpos, rot, scale=sq)
    return items, top, mp


# ------------------------------------------------------------------ crowd helpers
def student(i, pos, yaw, g, face='raised_brow', head_yaw=0.0, talk=False, extra=None):
    st = cast.STUDENTS[i % 12]
    ph = i * 0.73
    p = {'pos': pos, 'yaw': yaw, 'face': face, 'head_yaw': head_yaw + 3 * math.sin(g * 1.3 + ph),
         'lift': 0.02 * math.sin(g * 2.4 + ph), 'blink': blink_at(g, 2.7 + 0.3 * (i % 4), ph),
         'arm_l': (4 + 3 * math.sin(g * 1.1 + ph), 4), 'arm_r': (4 - 3 * math.sin(g * 1.1 + ph), 4)}
    if talk:
        p['face'] = 'talk'
        p['mouth'] = 0.25 + 0.6 * abs(math.sin(g * 9.0 + ph))
    if extra:
        p.update(extra)
    return st, p


def box_rect(cam, feet, margin=10):
    """Screen rect (x0, y0, x1, y1) of a worn box at rest (no badge of a hidden head may sit on it)."""
    pts = [project(cam, (feet[0] + sx * 2.3, feet[1] + y, feet[2] + sz * 1.5))
           for sx in (-1, 1) for sz in (-1, 1) for y in (P.BOX_WEAR_Y, P.BOX_WEAR_Y + P.BOX_H)]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)


def crowd_badges(cam, people, g, base=86, avoid=None, scale=None, block=None):
    """Small green crowd badges, far-to-near; any that would touch the hero badge `avoid` are dropped."""
    out = []
    for i, (st, p) in enumerate(people):
        b = O.battery_badge(cam, st, p, base + (i * 7) % 13, g + i * 0.13, scale=scale)
        if b and avoid:
            w1, h1 = O.badge_size(b['pct'], b['scale'])
            w0, h0 = O.badge_size(avoid['pct'], avoid['scale'])
            if abs(b['xy'][0] - avoid['xy'][0]) < (w0 + w1) / 2 + 12 and abs(b['xy'][1] - avoid['xy'][1]) < (h0 + h1) / 2 + 12:
                continue
        if b and block and block[0] < b['xy'][0] < block[2] and block[1] < b['xy'][1] < block[3]:
            continue
        out.append(b)
    return O.sort_badges(out)


# ================================================================== S06
TIPTOE = [CUE['sfx_s06_tiptoe'] + 0.16 * k for k in range(40) if k % 5 != 4]
STEP_D = 0.12        # one step lasts 0.12 s (quick little shuffle), then the foot is planted
STEP_LEN = 0.62      # box travel per step


def steps_done(g):
    """(completed steps + fraction of the current one, index of the current step, its phase 0..1 or None)."""
    n = 0.0
    cur, ph = None, None
    for j, ts in enumerate(TIPTOE):
        if g < ts:
            break
        u = (g - ts) / STEP_D
        if u < 1:
            n += smooth(u)
            cur, ph = j, u
        else:
            n += 1
    return n, cur, ph


def shuffle_legs(cur, ph):
    """Crab shuffle: the leading leg kicks out sideways, the other follows."""
    if cur is None:
        return {'leg_l': (0, 2), 'leg_r': (0, 2)}, 0.0, 0.0
    s = math.sin(math.pi * ph)
    if cur % 2 == 0:
        legs = {'leg_l': (8 * s, 4 + 22 * s), 'leg_r': (-4 * s, 2)}
    else:
        legs = {'leg_r': (8 * s, -10 * s), 'leg_l': (-4 * s, 2 + 6 * s)}
    bob = 0.14 * s
    roll = (3.0 if cur % 2 == 0 else -3.0) * s
    return legs, bob, roll


def _s06_b1(g):
    """Medium: the box drops over Milo in the middle of the hall; eyes blink and dart left-right."""
    t = g - CUT['S06'][0]
    bx = HALL['box_a']
    yaw = 172.0
    tl = g - CUE['sfx_s06_box']
    lift = 0.0
    sq = (1.0, 1.0, 1.0)
    if tl < 0:
        lift = 28.0 * (-tl) + 0.15
    else:
        s = spring(tl, 3.4, 6.0)
        sy = 1.0 - 0.15 * s
        sq = (1.0 + 0.5 * (1 - sy), sy, 1.0 + 0.5 * (1 - sy))
    # eyes: shut on impact, pop open, dart left, dart right, blink, back to centre-left
    if tl < 0.22:
        eyes, bl = (0, 0), 1.0
    elif tl < 0.5:
        eyes, bl = (0, 0), clamp(1 - (tl - 0.22) / 0.06)
    elif tl < 0.86:
        eyes, bl = (-0.85, 0.0), 0.0
    elif tl < 1.22:
        eyes, bl = (0.85, 0.0), 0.0
    elif tl < 1.40:
        eyes, bl = (0.85, 0.0), math.sin(math.pi * (tl - 1.22) / 0.18)
    else:
        eyes, bl = (-0.6, -0.15), 0.0
    lean = 0.0
    if tl >= 0.5:
        lean = -3.0 * overshoot((tl - 0.5) / 0.12) + 6.0 * overshoot((tl - 0.86) / 0.12) - 3.0 * overshoot((tl - 1.4) / 0.15)
    items, top, mp = box_and_milo(bx, yaw, g, eyes=eyes, blink=bl, drop=lift, sq=sq, roll=lean)
    items = H.hall_items() + items
    # crowd behind the box (farther from the camera only) + one onlooker beside it
    people = []
    for i, sp in enumerate(HALL['crowd_spots']):
        if sp[2] > bx[2] + 1.5 and i % 2 == 0:
            people.append(student(i, sp, HALL['yaw']['crowd_spots'][i], g, face='talk' if i % 3 else 'laugh',
                                  talk=(i % 3 == 1)))
    s1 = student(4, (bx[0] - 3.7, 0, bx[2] + 2.4), 135, g, face='raised_brow',
                 head_yaw=-25 * smooth((tl - 0.3) / 0.15))
    people.append(s1)
    for st, p in people:
        items += A.avatar_items(st, p)
    d = 19.0 - 2.2 * smooth(t / 1.9)
    cam = {'pos': (bx[0] - 3.2, 4.6, bx[2] - d), 'target': (bx[0] - 0.9, 5.6, bx[2]), 'fov': 42}
    if tl >= 0:
        cam = shake(cam, tl, amp=0.10, dur=0.22)
    if tl < 0.5:
        for k, (dx, dz) in enumerate(((-2.4, -1.3), (2.4, -1.3), (-2.0, 1.2), (2.0, 1.2))):
            if tl >= 0:
                items += P.puff((bx[0] + dx, 0.35, bx[2] + dz), 1.2, tl + 0.04 * k)
    rest_top = P.box_top((bx[0], P.BOX_WEAR_Y, bx[2]), (yaw, 0, 0))
    b = hero_badge(cam, g, anchor=add(rest_top, (0, max(0.0, lift), 0)))
    b_rest = hero_badge(cam, g, anchor=rest_top)            # fixed reference so crowd badges never pop
    if b_rest:
        b_rest = dict(b_rest, xy=(b_rest['xy'][0], b_rest['xy'][1] - 60), scale=b_rest['scale'] * 1.25)
    ov = crowd_badges(cam, people, g, avoid=b_rest, block=box_rect(cam, bx))
    ov.append(b)
    DBG['S06b1'] = {'badge': b and (b['xy'], round(b['scale'], 2)), 'box_top_px': project(cam, top)[:2]}
    return finish(cam, items, bx, ov)


def _s06_b2(g):
    """Diagonal tracking shot: the box shuffles toward the exit on the tiptoe rhythm, freezes when a student looks."""
    z0 = HALL['box_a'][2] - 1.5
    n, cur, ph = steps_done(g)
    legs, bob, roll = shuffle_legs(cur, ph)
    bz = z0 - STEP_LEN * n
    bx = 2.4
    yaw = 180.0
    feet = (bx, 0.0, bz)
    gap1 = TIPTOE[3] + STEP_D               # the box stands dead still from here ...
    gap1_end = TIPTOE[4]                    # ... to the next step
    if gap1 + 0.02 <= g < gap1_end - 0.02:
        eyes = (-0.9, 0.05)                 # slide toward the staring student (screen left)
    else:
        eyes = (0.0, 0.0) if (cur is None or cur % 4 < 2) else (-0.4, 0.0)
    items, top, mp = box_and_milo(feet, yaw, g, eyes=eyes, blink=0.0, legs=legs, lift=bob, roll=roll)
    items = H.hall_items() + items
    # students along the right lockers; each turns to stare as the box passes
    people = []
    spots = [(5.0, -46.6, -110, 6, False), (5.2, -54.0, -80, 0, True), (5.0, -58.4, -100, 9, False),
             (3.9, -45.4, -150, 11, False)]
    fz = z0 - STEP_LEN * 4                  # where the box freezes
    for k, (sx, sz, syaw, idx, starer) in enumerate(spots):
        dz = bz - sz
        if starer:
            lk = smooth((g - (gap1 - 0.12)) / 0.08)
            hy = -40 * lk
            face = 'raised_brow'
        else:
            lk = smooth((3.5 - abs(dz)) / 1.5)
            hy = clamp(-dz * 14, -40, 40) * lk
            face = 'raised_brow' if lk > 0.5 else ('talk' if k % 2 else 'happy')
        people.append(student(idx, (sx, 0, sz), syaw, g, face=face, head_yaw=hy, talk=(face == 'talk')))
    for st, p in people:
        items += A.avatar_items(st, p)
    cz = bz - 0.35 * (bz - fz)              # the camera lags a touch behind the box (feels like a pan)
    cam = {'pos': (-5.7, 5.4, cz - 11.0), 'target': (bx + 0.3, 4.0, cz - 1.8), 'fov': 64}
    b = hero_badge(cam, g, anchor=top)
    ov = crowd_badges(cam, people, g, avoid=b)
    ov.append(b)
    DBG['S06b2'] = {'badge': b and (b['xy'], round(b['scale'], 2)), 'bz': round(bz, 2),
                    'starer': face_px(cam, *people[1])}
    return finish(cam, items, feet, ov)


def _s06_b3(g):
    """Close two-shot: a curious student bends in to peer at the eye holes; 12 -> 8; the box scuttles off."""
    t = g - CUE['s06_b3']
    bz = HALL['box_a'][2] - 1.5 - STEP_LEN * steps_done(CUE['s06_b3'])[0]
    bx = 3.3
    yaw = -136.0
    te = g - CUE['s06_eight']
    ts = g - CUE['sfx_s06_scuttle']
    feet = (bx, 0.0, bz)
    legs, bob, roll = {'leg_l': (0, 2), 'leg_r': (0, 2)}, 0.0, 0.0
    if ts >= -0.05:
        u = max(0.0, ts)
        feet = (bx + 1.5 * u, 0.0, bz + 26.0 * u)
        j = int((ts + 0.05) / 0.055)
        legs, bob, roll = shuffle_legs(j, ((ts + 0.05) / 0.055) % 1)
    # eyes: on the student, wide + centred as he leans in, blink on the drain, then dart away
    if t < 0.12:
        eyes, bl = (-0.5, 0.0), 0.0
    else:
        eyes, bl = (-0.25, 0.0), 0.0
    if 0.04 <= te < 0.2:
        bl = math.sin(math.pi * (te - 0.04) / 0.16)
    if ts >= -0.05:
        eyes = (0.9, 0.0)
    items, top, mp = box_and_milo(feet, yaw, g, eyes=eyes, blink=bl, legs=legs, lift=bob, roll=roll)
    items = H.hall_items() + items
    lean = overshoot(t / 0.22, 0.1)
    sp = (1.7, 0.0, bz - 3.3)
    st, p = student(3, sp, -70.0, g, face='raised_brow',
                    extra={'bend': 30 * lean, 'head_yaw': 30 * lean, 'head_pitch': -26 * lean, 'roll': -5 * lean,
                           'arm_l': (-18 * lean, 6), 'arm_r': (-22 * lean, 8)})
    if te >= 0:
        p['face'] = 'shocked' if te < 0.3 else 'raised_brow'
    if ts >= 0:
        p['face'] = 'shocked'
    items += A.avatar_items(st, p)
    cam = {'pos': (-5.8, 4.0, bz - 1.9), 'target': (bx - 0.6, 5.0, bz - 1.2), 'fov': 66.0 - 3.0 * smooth(t / 0.7)}
    b = hero_badge(cam, g, anchor=add(P.box_top((bx, P.BOX_WEAR_Y, bz), (yaw, 0, 0)), (feet[0] - bx, bob, feet[2] - bz)))
    ov = [O.battery_badge(cam, st, p, 93, g), b]
    if b and te >= 0:
        ov.append({'kind': 'drain', 'xy': (b['xy'][0] - 40, b['xy'][1] + 160), 't': te, 'text': '-4%', 'life': 0.8})
    DBG['S06b3'] = {'badge': b and (b['xy'], round(b['scale'], 2)), 'student_face': face_px(cam, st, p)}
    return finish(cam, items, feet, ov)


def s06(t, g):
    if g < CUE['s06_b2']:
        return _s06_b1(g)
    if g < CUE['s06_b3']:
        return _s06_b2(g)
    return _s06_b3(g)


# ================================================================== S07
K_PRE = (3.7, 0.0, -97.6)
RIP_LEAD = 0.03


def rip_curve(tr):
    """0 -> 1 in 0.07 s (fast ease-out) then a small overshoot that settles."""
    if tr <= 0:
        return 0.0
    if tr < 0.07:
        return 1 - (1 - tr / 0.07) ** 2
    u = tr - 0.07
    return 1 + 0.12 * math.sin(math.pi * min(u / 0.1, 1.0)) * math.exp(-4 * u) if u < 0.1 else 1.0       # Kevin beside the box before the yank (the 4.4-wide box needs the room)


def _s07_box_feet(g):
    """The box shuffles its last few steps into AMBUSH at the top of S07 (soft cardboard steps)."""
    ts = g - CUE['sfx_s07_steps']
    k = smooth(ts / 0.55)
    return (AMBUSH[0], 0.0, AMBUSH[2] + 1.6 * (1 - k)), ts


def _s07_scene(g, cam, kevin=False):
    feet, ts = _s07_box_feet(g)
    legs, bob, roll = {'leg_l': (0, 2), 'leg_r': (0, 2)}, 0.0, 0.0
    if 0 <= ts < 0.55:
        j = int(ts / 0.14)
        legs, bob, roll = shuffle_legs(j, (ts / 0.14) % 1)
        legs = {'leg_l': (14 * math.sin(math.pi * ((ts / 0.14) % 1)) if j % 2 == 0 else 0, 2),
                'leg_r': (14 * math.sin(math.pi * ((ts / 0.14) % 1)) if j % 2 else 0, 2)}
        roll = 0.0
    th = g - CUE['s07_free']
    sq = (1.0, 1.0, 1.0)
    lift = bob
    if -0.12 <= th < 0:                       # anticipation squash
        k = smooth((th + 0.12) / 0.12)
        sq = (1 + 0.06 * k, 1 - 0.1 * k, 1 + 0.06 * k)
    elif 0 <= th < 0.34:                     # hop
        u = th / 0.34
        lift = 0.95 * 4 * u * (1 - u)
        sq = (0.97, 1.05, 0.97)
        legs = {'leg_l': (-14 * math.sin(math.pi * u), 2), 'leg_r': (-14 * math.sin(math.pi * u), 2)}
    elif th >= 0.34:                          # land
        s = spring(th - 0.34, 3.5, 7.0)
        sy = 1 - 0.1 * s
        sq = (1 + 0.5 * (1 - sy), sy, 1 + 0.5 * (1 - sy))
    items, top, mp = box_and_milo(feet, 180.0, g, eyes=(0, 0.2), legs=legs, lift=lift, roll=roll, sq=sq)
    items = H.hall_items() + items
    ov = []
    kp = None
    if kevin:
        tk = g - (CUT['S07'][1] - 0.42)
        if tk >= 0:
            k = ease_out(tk / 0.36)
            kpos = lerp((8.2, 0.0, -99.4), (K_PRE[0], 0.0, -99.2), k)
            kp = A.sneak({'pos': kpos, 'yaw': -24.0, 'face': 'evil_grin'}, tk * 1.2, speed=1.1)
            kp['head_yaw'] = -16.0
            kp['arm_l'] = (64, -34)
            kp['arm_r'] = (60, -30)
            items += A.avatar_items('kevin', kp)
            ov.append(O.battery_badge(cam, 'kevin', kp, 100, g))
    if th >= 0:
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': project(cam, add(top, (0, -0.4, 0)))[:2], 't': th,
                   'size': 70, 'n': 3})
    b = hero_badge(cam, g, anchor=top)
    ov.append(b)
    return items, ov, b, feet, kp


def _s07_b1(g):
    t = g - CUT['S07'][0]
    k = smooth(t / 1.6)
    cam = {'pos': (0.9, 1.9, -59.0 - 5.0 * k), 'target': (0.1, 5.6, -100.0), 'fov': 27.0 - 2.5 * k}
    items, ov, b, feet, kp = _s07_scene(g, cam)
    DBG['S07b1'] = {'badge': b and (b['xy'], round(b['scale'], 2))}
    return finish(cam, items, feet, ov, radius=22)


def _s07_b2(g):
    t = g - CUE['s07_b2']
    cam = {'pos': (6.0, 2.2, -71.0 - 0.8 * t), 'target': (1.3, 5.4, -97.5), 'fov': 30.0}
    items, ov, b, feet, kp = _s07_scene(g, cam, kevin=True)
    DBG['S07b2'] = {'badge': b and (b['xy'], round(b['scale'], 2)), 'kevin': kp and face_px(cam, 'kevin', kp)}
    return finish(cam, items, feet, ov, radius=22)


def s07(t, g):
    if g < CUE['s07_b2']:
        return _s07_b1(g)
    return _s07_b2(g)


# ================================================================== S08
def _m_interp(M0, M1, k):
    """Blend two rigid 4x4s (translation lerp, rotation via SVD re-orthonormalisation); k may overshoot."""
    M = np.eye(4)
    M[:3, 3] = M0[:3, 3] + (M1[:3, 3] - M0[:3, 3]) * k
    R = M0[:3, :3] + (M1[:3, :3] - M0[:3, :3]) * k
    U, _, Vt = np.linalg.svd(R)
    M[:3, :3] = U @ Vt
    return M


def _s08(g):
    t = g - CUT['S08'][0]
    ty = g - CUE['s08_yank']
    mf = AMBUSH
    BOX_YAW = 2.0
    cam_base = {'pos': (0.6, 5.6, -78.5), 'target': (1.3, 4.9, -97.5), 'fov': 50.0}
    # ---- Kevin: looms beside the box (scheming hands), winds DOWN to grab the rim, rips it straight up
    tr = ty + RIP_LEAD                      # rip progress: the box is ~3/4 off on the first frame after the cue
    k_pre = K_PRE
    kpos = k_pre if tr < 0 else lerp(k_pre, KEVIN_SPOT, smooth(tr / 0.12))
    kyaw = -38.0
    kp = {'pos': kpos, 'yaw': kyaw, 'face': 'sly_grin', 'head_yaw': -20, 'blink': blink_at(g, 2.3, 0.4)}
    wind = smooth((tr + 0.36) / 0.24)
    sway = math.sin((ty - 0.3) * 3.1) * 2.5 * smooth((ty - 0.25) / 0.3)
    up_arm = (172.0 + sway, 10.0)
    if tr < 0:
        rub = 5 * math.sin(g * 26.0) * (1 - wind)
        kp['arm_l'] = lerp((64 + rub, -34), (8, 34), wind)
        kp['arm_r'] = lerp((60 - rub, -30), (20, 18), wind)
        kp['bend'] = 6 + 14 * wind
        kp['roll'] = -4 * wind
        kp['squash'] = 1 - 0.05 * wind
        kp['face'] = 'sly_grin' if t < 0.55 else 'evil_grin'
    else:
        u = rip_curve(tr)
        kp['arm_l'] = lerp((8, 34), up_arm, u)
        kp['arm_r'] = lerp((20, 18), (28, 26), u)
        kp['bend'] = lerp(20, -6, u)
        kp['roll'] = lerp(-4, 3, u)
        kp['face'] = 'evil_grin'
        kp['head_yaw'] = -22
        kp['head_pitch'] = -6
    # ---- the box
    bpos = (mf[0], P.BOX_WEAR_Y, mf[2])
    M_worn = mat_trs(bpos, (BOX_YAW, 0, 0))
    if tr >= 0:
        kp_up = dict(kp, arm_l=up_arm, bend=-6, roll=3)
        M_lift = P.box_lifted(A.hand_matrix('kevin', kp_up, 'l'), yaw=kyaw, tilt=55)
        kb = rip_curve(tr)
        Mb = M_lift if abs(kb - 1) < 1e-6 else _m_interp(M_worn, M_lift, kb)
        crumple = 0.15 * smooth(tr / 0.09)
        box_items = P.prop('box', m=Mb, crumple=crumple, eyes=None)
        box_top = P.box_top(m=Mb, crumple=crumple)
    else:
        # dread: the eyes slide sideways toward Kevin, blink, stay locked on him
        if t < 0.3:
            eyes, bl = (-0.3, 0.0), 0.0
        else:
            eyes, bl = (0.9, 0.05), 0.0
        if 0.62 < t < 0.8:
            bl = math.sin(math.pi * (t - 0.62) / 0.18)
        if wind > 0:
            eyes = (0.9, -0.3 * wind)          # eyes follow his hand down
        box_items = P.prop('box', pos=bpos, rot=(BOX_YAW, 0, 0), eyes=eyes, blink=bl)
        box_top = P.box_top(bpos, (BOX_YAW, 0, 0))
    # ---- Milo: hidden standing inside, then exposed in a crouch facing the camera
    m_yaw = yaw_to(mf, cam_base['pos']) - 4
    if tr < 0.02:
        mp = {'pos': mf, 'yaw': BOX_YAW, 'arm_l': (0, -4), 'arm_r': (0, -4), 'face': 'pinpoint'}
    else:
        kc = overshoot((tr - 0.02) / 0.12)
        trem = math.sin(g * 61.0) * 0.6 + math.sin(g * 43.0) * 0.4
        mp = A.crouch({'pos': mf, 'yaw': m_yaw, 'face': 'pinpoint', 'sweat': 3, 'look': (0.5, 0.4),
                       'blink': 0.0}, 1.0 * kc)
        mp['arm_l'] = (40 * kc, -30 * kc)
        mp['arm_r'] = (40 * kc, -30 * kc)
        mp['roll'] = 1.2 * trem * smooth(ty / 0.3)
        mp['head_yaw'] = 10 + 2 * trem
        mp['head_pitch'] = -14 * kc
        if g >= CUE['sfx_s08_gasp']:
            mp['look'] = (-0.2, 0.2)
    items = H.hall_items() + A.avatar_items('kevin', kp) + A.avatar_items('milo', mp) + box_items
    # ---- camera: slow creep, whip-zoom + shake on the yank, slow push-in hold
    cam = dict(cam_base)
    cam['pos'] = add(cam['pos'], (0.0, 0.0, -0.6 * smooth(t / 1.1)))
    cam['fov'] = 50.0 - 4.0 * smooth(t / (CUE['s08_yank'] - CUT['S08'][0]))
    if ty >= 0:
        z = overshoot(ty / 0.1, 0.18)
        cam['fov'] = 46.0 - 7.0 * z - 2.0 * smooth((ty - 0.2) / 1.4)
        cam['target'] = lerp(cam['target'], (1.1, 5.0, -97.5), z)
        cam = shake(cam, ty, amp=0.28, dur=0.35, freq=19.0)
    ov = []
    ov.append(O.battery_badge(cam, 'kevin', kp, 100, g + 0.4))
    # Milo's badge: on the box top, then slides down onto his own head over 4 frames
    if tr < 0:
        b = hero_badge(cam, g, anchor=box_top)
    else:
        bh = hero_badge(cam, g, style='milo', pose=mp)
        bb = hero_badge(cam, g, anchor=add(bpos, (0, P.BOX_H, 0)))
        kk = smooth(tr / 0.15)
        b = dict(bh) if bh else None
        if b and bb:
            b['xy'] = lerp(bb['xy'], bh['xy'], kk)
            b['scale'] = lerp(bb['scale'], bh['scale'], kk)
    if ty >= 0:
        hc = project(cam, A.head_center('milo', mp))
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 960), 't': ty, 'alpha': 0.35})
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': project(cam, box_top)[:2], 't': ty, 'size': 170})
        ov.append({'kind': 'fx', 'name': 'sweatdrops', 'xy': (hc[0] + 85, hc[1] - 60), 't': ty - 0.05,
                   'size': 95, 'n': 3, 'loop': True})
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': (hc[0], hc[1]), 't': ty, 'dir': 'radial',
                   'strength': 1.0 - smooth(ty / 0.45)} if ty < 0.45 else None)
    ov.append(b)
    if b and g >= CUE['sfx_s08_drain']:
        ov.append({'kind': 'drain', 'xy': (b['xy'][0] + 215, b['xy'][1] + 95),   # director: clear of the badge
                   't': g - CUE['sfx_s08_drain'], 'text': '-1%', 'life': 0.9})
    DBG['S08'] = {'badge': b and (b['xy'], round(b['scale'], 2)), 'milo': face_px(cam, 'milo', mp),
                  'kevin': face_px(cam, 'kevin', kp), 'box_top_px': project(cam, box_top)[:2]}
    return finish(cam, items, mf, ov, radius=22)


def s08(t, g):
    return _s08(g)


SHOTS = {'S06': s06, 'S07': s07, 'S08': s08}
