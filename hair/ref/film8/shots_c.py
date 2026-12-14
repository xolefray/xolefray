"""shots_c.py - ACT C "the last hour": S06 (final Treasure Hour, the sprint, "Nothing.") and S07 (the squad
gives up and leaves the party at the storm edge).  Owner: ANIMATOR C.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  Scattered objects use one numpy RNG per
object seeded from (seed, index) with a fixed number of unconditional draws.  Cached lists are never mutated.
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from world import look, SQUAD
from engine import project, mat_trs, trans
import avatar as A
import props as P
import props_pt as PT          # must be imported before any avatar holds a pickaxe
import props_misc as PM
import set_town as T
import set_storm as ST
import cast

F = 1.0 / FPS
KIDS = ('milo',) + tuple(SQUAD)          # milo, carry1, stu6, stu10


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
    """0 -> 1 with a little overshoot and settle (snappy pose changes)."""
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


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def sub(a, b):
    return tuple(float(x) - float(y) for x, y in zip(a, b))


def scl(a, k):
    return tuple(float(x) * k for x in a)


def yaw_to(a, b):
    """yaw (deg) that makes something at a face toward b (yaw 0 faces +Z)."""
    return math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))


def fwd_of(yaw):
    r = math.radians(yaw)
    return (math.sin(r), 0.0, math.cos(r))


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


def blink_at(t, period=3.1, phase=0.0, dur=0.18):
    u = (t + phase) % period
    if u < dur:
        return math.sin(math.pi * u / dur)
    return 0.0


def face_px(cam, style, pose):
    """(head centre px, head height px [1.2-unit head])."""
    hc = A.head_center(style, pose)
    sc = float(pose.get('scale', 1.0)) * float(cast.STYLES[style].get('scale', 1.0))
    c = project(cam, hc)
    a = project(cam, add(hc, (0, 0.6 * sc, 0)))
    b = project(cam, add(hc, (0, -0.6 * sc, 0)))
    return (round(c[0]), round(c[1])), round(abs(b[1] - a[1]))


def px(cam, p):
    q = project(cam, p)
    return (round(q[0]), round(q[1]))


def kid_items(style, pose, lamp=0.6, helmet=True):
    items = A.avatar_items(style, pose)
    if helmet:
        items += PT.prop('helmet', m=PT.helmet_m(style, pose), lamp=lamp)
    return items


def held_prop_m(style, pose, side='r'):
    """World 4x4 of the prop held in pose['prop_<side>'] (hand @ T(offset) @ R(rot))."""
    spec = pose['prop_' + side]
    H = A.hand_matrix(style, pose, side)
    return np.asarray(H, float) @ trans(*spec.get('offset', (0, 0, 0))) @ mat_trs((0, 0, 0), spec.get('rot', (0, 90, 0)))


def ground_at(cam, sx, sy, y=0.0):
    """World point on the plane Y=y seen at screen pixel (sx, sy) of a 1080x1920 frame."""
    P0 = np.array(cam['pos'], float)
    f = np.array(cam['target'], float) - P0
    f /= np.linalg.norm(f)
    r = np.cross(f, (0.0, 1.0, 0.0))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    tv = math.tan(math.radians(cam['fov']) / 2)
    nx = sx / 1080.0 * 2 - 1
    ny = 1 - sy / 1920.0 * 2
    d = f + r * nx * tv * (1080.0 / 1920.0) + u * ny * tv
    k = (y - P0[1]) / d[1]
    q = P0 + d * k
    return (float(q[0]), float(y), float(q[2]))


def timer_ov(g):
    """The gold FINAL sky timer (comedy clock: 02:00 -> 00:10 by s06_b3 (gold), then red 00:09 -> 00:00 by the deflate)."""
    h = CUE['s06_hour']
    if g < h:
        return None
    tau = g - h
    t1 = CUE['s06_b3'] - h
    zero_at = CUE['sfx_s06_deflate']
    if tau < 0.4:
        s = 120.0 - tau * 1.0
    elif g < CUE['s06_b3']:
        u = (tau - 0.4) / (t1 - 0.4)
        s = 119.6 - (119.6 - 10.0) * u ** 1.25      # stays >= 10 (gold digits) through the whole montage
    else:
        s = max(0.0, 10.0 * (1.0 - (g - CUE['s06_b3']) / (zero_at - CUE['s06_b3'])))   # red from s06_b3
    return {'kind': 'timer', 'xy': (540, 330), 't': tau, 'label': 'FINAL', 'seconds': s}


def town_gold():
    return T.town_items(time='gold')


# ================================================================== S06 - final Treasure Hour
S06_C = (10.0, 0.0, 7.0)          # centre of the action on the main street (storm wall at x ~34 down the street)
_B2A = CUE['s06_b2'] - 0.22       # setup A (Milo, smash1) starts a hair before the beat: the wind-up reads
_B2B = 0.5 * (CUE['s06_smash1'] + CUE['s06_smash2']) + 0.13      # setup B (carry1 + stu6, smash2 + smash3)
_B2C = CUE['s06_smash4'] - 0.21   # setup C (stu10, smash4)

# --- b1: the tense row
S06_CAM1 = {'pos': (30.0, 8.0, 8.5), 'target': (6.0, 4.0, 6.5), 'fov': 33.3}   # looking WEST: gold sky + houses
# staggered row placed in screen space (head centre px) so no body covers another kid's face
S06_ROW_XY = (('stu6', (212, 895)), ('milo', (400, 985)), ('stu10', (600, 895)), ('carry1', (790, 985)))


def _row_spots():
    out = []
    for st, xy in S06_ROW_XY:
        h = ground_at(S06_CAM1, xy[0], xy[1], 4.6)
        out.append((st, (h[0], 0.0, h[2])))
    return out


S06_ROW = _row_spots()


def _row_pose(i, st, p, g):
    h = CUE['s06_hour']
    tb = g - h
    yaw = yaw_to(p, S06_CAM1['pos']) + (8, 10, 8, 10)[i]
    snap = overshoot(clamp((tb - 0.03 * i) / 0.16), 0.2)
    breathe = 0.04 * math.sin(2 * math.pi * 0.9 * g + i * 1.3)
    q = {'pos': p, 'yaw': yaw, 'face': 'bored' if snap < 0.5 else 'determined',
         'look': lerp((0.0, 0.8), ((0.3 if i < 2 else -0.3), 0.0), snap),
         'head_pitch': lerp(-14.0, -7.0, snap), 'sweat': 1 if snap > 0.5 else 0,
         'blink': blink_at(g - CUT['S06'][0], 2.7 + 0.4 * i, 0.5 + 0.7 * i)}
    side = 'l' if st == 'carry1' else 'r'          # carry1's pickaxe goes to the frame edge, off stu10's face
    if snap < 0.5:
        # pickaxe hanging from one hand: nothing crosses a face
        q['arm_' + side] = (10.0, 8.0)
        q['arm_' + ('l' if side == 'r' else 'r')] = (6.0, 6.0)
        q['prop_' + side] = {'name': 'pickaxe', 'rot': (0, 95, 0), 'offset': (0, -0.15, 0.1)}
        q['lift'] = breathe
    else:
        q = PT.swing_pose(q, 0.0, side=side)
        q['arm_l'] = (34.0, -26.0)             # grip held low across the body: pick head below the chins
        q['arm_r'] = (34.0, -26.0)
        q['bend'] = q.get('bend', 0.0) + 2 * snap
        q['leg_l'] = (14 * snap, 10 * snap)
        q['leg_r'] = (-10 * snap, 10 * snap)
        q['lift'] = breathe - 0.12 * snap
    # coil to sprint just before the cut to b2
    lean = smooth((g - (_B2A - 0.3)) / 0.3)
    if lean > 0:
        q['bend'] = q.get('bend', 0.0) + 6 * lean
        q['head_pitch'] = q['head_pitch'] - 10 * lean
    return q


def _s06_b1(g):
    t = g - CUT['S06'][0]
    h = CUE['s06_hour']
    items = list(town_gold()) + ST.storm_items(g)
    dbg = {}
    for i, (st, p) in enumerate(S06_ROW):
        q = _row_pose(i, st, p, g)
        items += kid_items(st, q, lamp=0.35 + 0.25 * clamp((g - h) / 0.1))
        if st == 'milo':
            mq = q
    # slow push-in, punch on "final"
    k = smooth(t / 1.6)
    cam = dict(S06_CAM1)
    cam['pos'] = lerp(S06_CAM1['pos'], add(S06_CAM1['pos'], (-0.3, -0.05, 0.0)), k)
    cam['fov'] = S06_CAM1['fov'] * (1.0 - 0.05 * punch(g - h, 3 * F, 1.0))
    cam = shake(cam, g - h, amp=0.12, dur=0.25)
    dbg['milo'] = face_px(cam, 'milo', mq)
    ov = [timer_ov(g)]
    if g >= h:
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 330), 't': g - h, 'color': 'gold', 'alpha': 0.35})
    return {'cam': cam, 'items': items, **look('gold', center=S06_C, radius=26), 'overlay': ov, '_dbg': dbg}


# --- b2: the sprint.  A kid runs in along `dirn`, winds up, IMPACT (swing phase 0.5) exactly on cue.
def _swing_phase(dt):
    """dt = g - cue.  -> (phase, running)"""
    if dt < -0.30:
        return 0.0, True
    if dt < -0.08:
        return 0.4 * ease_out((dt + 0.30) / 0.22), False
    if dt < 0.0:
        return 0.4 + 0.1 * ease_in((dt + 0.08) / 0.08), False
    if dt < 0.14:
        return 0.5 + 0.12 * ease_out(dt / 0.14), False
    return 0.62 + 0.06 * smooth((dt - 0.14) / 0.4), False


def _runner(st, chest, yaw, cue, g, speed=9.0, face_run='determined', face_hit='strain'):
    """Kid sprinting toward a chest and smashing it on `cue`. chest = chest origin; the kid's feet stand 3.85
    behind it along yaw.  Returns (pose, items)."""
    f = fwd_of(yaw)
    stand = sub(chest, scl(f, 3.85))
    dt = g - cue
    phase, running = _swing_phase(dt)
    if dt < -0.30:
        back = speed * (-0.30 - dt)
        pos = sub(stand, scl(f, back))
    else:
        pos = stand
    q = {'pos': pos, 'yaw': yaw, 'face': face_run if dt < -0.08 else face_hit, 'sweat': 2,
         'head_pitch': -4}
    if running:
        q = A.run(q, g * 1.0 + 0.3 * len(st), speed=2.2)
        q = PT.carry_pose(q, side='r')
    else:
        # decelerating skid into the swing
        q = PT.swing_pose(q, phase, side='r')
        if dt > 0.0:
            q['face'] = 'strain' if dt < 0.25 else face_hit
            q['squash'] = 1.0 - 0.06 * math.exp(-dt * 12) * math.cos(dt * 40)
    return q


def _chest(chest, yaw, cue, g, seed=0):
    """Closed glowing chest that pops open EMPTY on cue (+ sparks, a sad grey puff, a little hop)."""
    dt = g - cue
    items = []
    if dt < 0:
        items += PT.prop('chest_gold', pos=chest, rot=(yaw, 0, 0), open=0.0, glow=1.0)
        return items
    hop = 0.35 * math.exp(-dt * 9) * abs(math.sin(dt * 18)) if dt < 0.5 else 0.0
    op = overshoot(clamp(dt / 0.12), 0.15)
    roll = 5 * math.exp(-dt * 8) * math.sin(dt * 40)
    items += PT.prop('chest_gold', pos=add(chest, (0, hop, 0)), rot=(yaw, 0, roll), open=op, empty=True)
    top = add(chest, (0, 1.4, 0))
    if dt < 0.5:
        items += P.burst(top, dt, n=18, color=(255, 214, 90), speed=7.0, gravity=14.0)
    if dt < 0.12:
        items.append(P.glow(top, 2.2, (255, 230, 150), strength=1.0 - dt / 0.12))
    if 0.08 < dt < 1.0:
        items += P.puff(add(chest, (0, 1.5 + 0.8 * (dt - 0.08), 0)), 1.3, dt - 0.08, color=(150, 146, 140))
    return items


def _street_chests(seed, center, n, spread, exclude=(), r_ex=2.6, cam_side=None):
    """Static scatter of OPEN EMPTY chests (one RNG per chest, 4 unconditional draws each)."""
    items = []
    out = []
    for i in range(n):
        r = np.random.default_rng([seed, i, 4441])
        u = r.random(4)
        p = (center[0] + (u[0] - 0.5) * spread[0], 0.0, center[2] + (u[1] - 0.5) * spread[1])
        if any(math.hypot(p[0] - e[0], p[2] - e[2]) < r_ex for e in exclude):
            continue
        yaw = -180 + 360 * u[2]
        out.append((p, yaw, 0.75 + 0.25 * u[3]))
    return out


def _cam_on(p, toward, dist, height, fov, side=0.0, tgt_y=3.0):
    """Camera `dist` from p toward `toward` direction (xz), looking at p (+tgt_y)."""
    d = sub(toward, p)
    L = math.hypot(d[0], d[2])
    ux, uz = d[0] / L, d[2] / L
    pos = (p[0] + ux * dist - uz * side, height, p[2] + uz * dist + ux * side)
    return {'pos': pos, 'target': (p[0], tgt_y, p[2]), 'fov': fov}


def _ahead(stand, yaw):
    return add(stand, scl(fwd_of(yaw), 3.85))


# setup A: Milo (looking east: the storm wall down the street behind him)
A_STAND, A_YAW = (6.0, 0.0, 8.0), -60.0
A_CHEST = _ahead(A_STAND, A_YAW)
A_CAM = {'pos': (-11.5, 5.2, 2.6), 'target': (4.4, 3.9, 9.2), 'fov': 52}
# setup B: carry1 and stu6 split apart toward the camera (looking -Z at the hero houses); whip-pan between them
B_STAND1, B_YAW1 = (14.0, 0.0, 7.0), 38.0       # carry1 (smash2), screen-left (camera looks -Z: +X is screen-left)
B_STAND2, B_YAW2 = (6.0, 0.0, 7.0), -38.0       # stu6   (smash3), screen-right
B_CHEST1 = _ahead(B_STAND1, B_YAW1)
B_CHEST2 = _ahead(B_STAND2, B_YAW2)
B_CAMPOS = (10.0, 5.2, 20.0)
# setup C: stu10 charges at the camera (looking west into the gold sky)
C_STAND, C_YAW = (12.0, 0.0, 6.4), 74.0
C_CHEST = _ahead(C_STAND, C_YAW)
C_CAM = {'pos': (27.5, 6.2, 12.0), 'target': (13.6, 3.6, 6.8), 'fov': 54}


def _whip(cam, tw, dx, dur=5 * F):
    """Whip-in: the target arrives from an offset (world vector dx) over `dur`."""
    w = 1.0 - ease_out(tw / dur)
    c = dict(cam)
    c['target'] = add(cam['target'], scl(dx, w))
    return c


def _s06_A(g):
    cue = CUE['s06_smash1']
    q = _runner('milo', A_CHEST, A_YAW, cue, g, face_run='determined', face_hit='strain')
    items = list(town_gold()) + ST.storm_items(g) + kid_items('milo', q, lamp=1.0) + _chest(A_CHEST, A_YAW + 180, cue, g)
    # background: the squad scattering down the street
    for i, (st, p, yw) in enumerate((('carry1', (16.0, 0, 9.0), 60), ('stu6', (17.5, 0, 5.0), 120),
                                     ('stu10', (20.0, 0, 7.2), 95))):
        qq = A.run({'pos': add(p, scl(fwd_of(yw), 7.0 * (g - _B2A))), 'yaw': yw, 'face': 'determined'}, g + i * 0.2, 2.2)
        items += kid_items(st, PT.carry_pose(qq, 'r'))
    tw = g - _B2A
    cam = _whip(A_CAM, tw, (0, 0, -6.0))
    cam['fov'] = A_CAM['fov'] * (1.0 - 0.12 * punch(g - cue, 3 * F))
    cam = shake(cam, g - cue, amp=0.22, dur=0.3)
    ov = [timer_ov(g), {'kind': 'fx', 'name': 'speed', 'xy': (520, 1000), 't': tw, 'dir': 'radial',
                        'strength': 0.9 if g < cue + 0.15 else 0.45}]
    if g >= cue:
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': px(cam, add(A_CHEST, (0, 1.3, 0))), 't': g - cue, 'size': 170})
    return {'cam': cam, 'items': items, **look('gold', center=A_STAND, radius=24), 'overlay': ov,
            '_dbg': {'milo': face_px(cam, 'milo', q), 'chest': px(cam, A_CHEST)}}


def _b_target(g):
    c2, c3 = CUE['s06_smash2'], CUE['s06_smash3']
    t1 = lerp(B_STAND1, B_CHEST1, 0.45)
    t2 = lerp(B_STAND2, B_CHEST2, 0.45)
    k = smooth((g - (c2 + 0.07)) / 0.13)
    t = lerp(t1, t2, k)
    return (t[0], 3.6, t[2]), k


def _s06_B(g):
    c2, c3 = CUE['s06_smash2'], CUE['s06_smash3']
    q1 = _runner('carry1', B_CHEST1, B_YAW1, c2, g, face_run='determined', face_hit='strain')
    q2 = _runner('stu6', B_CHEST2, B_YAW2, c3, g, face_run='determined', face_hit='strain')
    items = list(town_gold()) + ST.storm_items(g)
    items += kid_items('carry1', q1, lamp=1.0) + kid_items('stu6', q2, lamp=1.0)
    items += _chest(B_CHEST1, B_YAW1 + 180, c2, g) + _chest(B_CHEST2, B_YAW2 + 180, c3, g)
    tw = g - _B2B
    tgt, k = _b_target(g)
    cam = {'pos': B_CAMPOS, 'target': tgt, 'fov': 58}
    cam = _whip(cam, tw, (-5.0, 0, 0))
    cam['fov'] = 58 * (1.0 - 0.08 * punch(g - c2, 3 * F) * (1 - k) - 0.1 * punch(g - c3, 3 * F))
    cam = shake(cam, g - c2, amp=0.18, dur=0.22)
    cam = shake(cam, g - c3, amp=0.22, dur=0.28, seed=1.0)
    whip = 4 * k * (1 - k)
    ov = [timer_ov(g), {'kind': 'fx', 'name': 'speed', 'xy': (520, 1000), 't': tw, 'dir': 'radial',
                        'strength': min(1.0, 0.55 + whip)}]
    for c, ch in ((c2, B_CHEST1), (c3, B_CHEST2)):
        if g >= c:
            ov.append({'kind': 'fx', 'name': 'pop', 'xy': px(cam, add(ch, (0, 1.3, 0))), 't': g - c, 'size': 160})
    return {'cam': cam, 'items': items, **look('gold', center=(12.0, 0, 8.0), radius=24), 'overlay': ov,
            '_dbg': {'carry1': face_px(cam, 'carry1', q1), 'stu6': face_px(cam, 'stu6', q2),
                     'ch1': px(cam, B_CHEST1), 'ch2': px(cam, B_CHEST2)}}


def _s06_C(g):
    cue = CUE['s06_smash4']
    q = _runner('stu10', C_CHEST, C_YAW, cue, g, speed=8.0, face_run='determined', face_hit='strain')
    dt = g - cue
    if dt > 0.3:
        q['face'] = 'stunned'
        q['sweat'] = 3
    items = list(town_gold()) + ST.storm_items(g) + kid_items('stu10', q, lamp=1.0) + _chest(C_CHEST, C_YAW + 180, cue, g)
    tw = g - _B2C
    cam = _whip(C_CAM, tw, (0, 0, -6.0))
    cam['fov'] = C_CAM['fov'] * (1.0 - 0.14 * punch(dt, 3 * F))
    cam = shake(cam, dt, amp=0.25, dur=0.3)
    ov = [timer_ov(g), {'kind': 'fx', 'name': 'speed', 'xy': (520, 1000), 't': tw, 'dir': 'radial',
                        'strength': 0.8 if dt < 0.2 else 0.0}]
    if dt >= 0:
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': px(cam, add(C_CHEST, (0, 1.3, 0))), 't': dt, 'size': 190})
    if dt >= 0.25:
        ov.append({'kind': 'fx', 'name': 'sweatdrops', 'xy': px(cam, A.head_top('stu10', q)), 't': dt - 0.25, 'size': 90})
    return {'cam': cam, 'items': items, **look('gold', center=C_STAND, radius=22), 'overlay': ov,
            '_dbg': {'stu10': face_px(cam, 'stu10', q), 'chest': px(cam, C_CHEST)}}


# --- b3: "Nothing."  dead-still wide, the four slumped among open empty chests, a spoon tumbles past.
S06_B3_CAM = {'pos': (34.0, 3.6, 7.0), 'target': (10.0, 3.1, 7.0), 'fov': 34}   # low, still, into the gold sky


def place_by_face(cam, sx, size):
    """Ground point for a kid whose head should sit at screen x `sx` with head height `size` px."""
    P0 = np.array(cam['pos'], float)
    f = np.array(cam['target'], float) - P0
    f /= np.linalg.norm(f)
    r = np.cross(f, (0.0, 1.0, 0.0))
    r /= np.linalg.norm(r)
    tv = math.tan(math.radians(cam['fov']) / 2)
    d = 1.2 * (960.0 / tv) / size
    p = P0 + f * d + r * (sx / 1080.0 * 2 - 1) * tv * (1080.0 / 1920.0) * d
    return (float(p[0]), 0.0, float(p[2]))


# Milo sits in the foreground; the three slump behind him, each in his own patch of frame
S06_B3_FACE = (('milo', (250, 190)), ('stu10', (530, 123)), ('stu6', (790, 124)), ('carry1', (862, 132)))
B3_KIDS = {st: place_by_face(S06_B3_CAM, *v) for st, v in S06_B3_FACE}

# the open empty chests: screen spots (chest base px) on the open road in front of the three -> ground points
B3_CHEST_XY = ((690, 1200), (470, 1330), (800, 1320), (990, 1300), (620, 1450), (900, 1460), (1040, 1560))
_B3 = {}


def _b3_static():
    """7 open EMPTY chests scattered on the street around the four (one RNG per chest for yaw / lid;
    cached; callers copy the list)."""
    if 'items' not in _B3:
        items = []
        for i, xy in enumerate(B3_CHEST_XY):
            u = np.random.default_rng([61, i, 4441]).random(2)
            p = ground_at(S06_B3_CAM, *xy)
            items += PT.prop('chest_gold', pos=p, rot=(-180 + 360 * u[0], 0, 0), scale=0.62,
                             open=0.8 + 0.2 * u[1], empty=True)
        _B3['items'] = items
    return _B3['items']


def _b3_kids(g):
    C = S06_B3_CAM['pos']
    items = []
    poses = {}
    p = B3_KIDS['stu10']
    poses['stu10'] = {'pos': p, 'yaw': yaw_to(p, C) - 12, 'face': 'eyes_shut', 'head_pitch': 4, 'bend': 8,
                     'arm_l': (3, 5), 'arm_r': (5, 8), 'sweat': 1, 'look': (0.0, -0.3),
                     'prop_r': {'name': 'pickaxe', 'rot': (0, 95, 0), 'offset': (0, -0.15, 0.1)}}
    p = B3_KIDS['carry1']
    c = A.sit({'pos': p, 'yaw': yaw_to(p, C) + 15, 'face': 'eyes_shut'}, seat_y=0.0)
    c['arm_l'] = (10, 25)
    c['arm_r'] = (10, 25)
    c['head_pitch'] = 8
    poses['carry1'] = c
    p = B3_KIDS['stu6']
    poses['stu6'] = {'pos': p, 'yaw': yaw_to(p, C) - 20, 'face': 'dizzy', 'bend': 38, 'arm_l': (38, -6),
                     'arm_r': (38, -6), 'head_pitch': -26, 'sweat': 3, 'leg_l': (8, 6), 'leg_r': (-4, 6)}
    p = B3_KIDS['milo']
    d = A.sit({'pos': p, 'yaw': yaw_to(p, C) - 14, 'face': 'bored', 'sweat': 2}, seat_y=0.0)
    d['arm_l'] = (-28, 8)
    d['arm_r'] = (-28, 8)
    d['bend'] = -14
    d['head_pitch'] = -8
    d['look'] = (0.0, 0.25)
    poses['milo'] = d
    for st in KIDS:
        items += kid_items(st, poses[st], lamp=0.2)
    # the teammates' pickaxes dropped on the road beside them
    for st, off, yw in (('stu6', (1.6, 0.2, -0.4), 30), ('carry1', (1.4, 0.2, 1.4), -60), ('milo', (-1.0, 0.2, -2.4), 80)):
        items += PT.prop('pickaxe', pos=add(B3_KIDS[st], off), rot=(yw, 0, 90))
    return items, poses


def _spoon(g):
    """White plastic spoon skittering slowly across the foreground like a tumbleweed (pure function of g)."""
    tb = g - CUE['s06_b3']
    a = ground_at(S06_B3_CAM, 1040, 1585)
    b = ground_at(S06_B3_CAM, 40, 1575)
    k = clamp((tb + 0.15) / 1.25)
    p = lerp(a, b, k)
    hop = 0.22 * abs(math.sin(tb * 6.5))
    spin = tb * 300.0
    return PM.prop('spoon', pos=add(p, (0, 0.06 + hop, 0)), rot=(spin, 0, 12 * math.sin(tb * 9)), scale=2.2)


def _s06_b3(g):
    kitems, poses = _b3_kids(g)
    items = list(town_gold()) + ST.storm_items(CUE['s06_b3']) + list(_b3_static()) + kitems + _spoon(g)
    cam = dict(S06_B3_CAM)
    ov = [timer_ov(g)]
    return {'cam': cam, 'items': items, **look('gold', center=(10, 0, 7), radius=24), 'overlay': ov,
            '_dbg': {st: face_px(cam, st, poses[st]) for st in KIDS}}


def s06(t, g):
    if g < _B2A:
        return _s06_b1(g)
    if g < _B2B:
        return _s06_A(g)
    if g < _B2C:
        return _s06_B(g)
    if g < CUE['s06_b3']:
        return _s06_C(g)
    return _s06_b3(g)


# ================================================================== S07 - the squad leaves the party
DROPS = ('s07_drop1', 's07_drop2', 's07_drop3')
LEAVES = ('s07_leave1', 's07_leave2', 's07_leave3')
S07_CAM1 = {'pos': (8.0, 7.6, 4.0), 'target': (28.0, 3.8, 6.5), 'fov': 38}
# Milo screen-left; the three in a shallow receding diagonal (~2.4 apart), placed by face position / size so
# no helmet covers the next face
MILO7 = place_by_face(S07_CAM1, 193, 205)
SQ7 = [place_by_face(S07_CAM1, 445, 172), place_by_face(S07_CAM1, 630, 162), place_by_face(S07_CAM1, 795, 155)]
S07_ALONE = CUE['s07_leave3'] + 0.3      # hard cut: Milo alone, slow deflated push-in
S07_CAM_A0 = {'pos': add(MILO7, (-13.8, 7.5, -4.0)), 'target': add(MILO7, (2.8, 3.7, 2.6)), 'fov': 33.5}
S07_CAM_A1 = {'pos': add(MILO7, (-12.1, 7.0, -3.4)), 'target': add(MILO7, (2.8, 3.8, 2.6)), 'fov': 35.5}
SIDE = 'l'                        # teammates carry on the LEFT shoulder: the arm stays on the far side of camera


def _sq_yaw(i):
    return yaw_to(SQ7[i], S07_CAM1['pos']) + (14, 16, 18)[i]


# landing spots: the open road in front of the three, right of Milo (screen px at frame start)
PICK_XY = ((560, 1650), (760, 1610), (940, 1570))
PICK0_ALONE_XY = (830, 1560)


def _pick_rest(i):
    """Where teammate i's thrown pickaxe lies (pos, rot) on the road: in front of him, toward the camera side."""
    if i == 0:      # carry1's lands where it also reads in the alone shot, on the road at Milo's right
        rest = add(ground_at(S07_CAM_A0, *PICK0_ALONE_XY), (0.0, 0.2, 0.0))
    else:
        rest = add(ground_at(S07_CAM1, *PICK_XY[i]), (0.0, 0.2, 0.0))
    return rest, (_sq_yaw(i) + (70, 10, 110)[i], 0.0, 90.0)


_WIND = (165.0, 8.0)
_FLING = (25.0, 35.0)


def _sq_pose(i, g):
    st = SQUAD[i]
    cue = CUE[DROPS[i]]
    dt = g - cue
    yaw = _sq_yaw(i)
    faces = ('bored', 'eyes_shut', 'stern')
    arm = 'arm_' + SIDE
    q = {'pos': SQ7[i], 'yaw': yaw, 'face': 'deadpan', 'head_pitch': 3,
         'blink': blink_at(g, 3.0 + 0.5 * i, 0.9 * i)}
    if dt < -0.45:
        q = PT.carry_pose(q, SIDE)
        q['lift'] = 0.03 * math.sin(2 * math.pi * 0.8 * g + i)
        # opening beat: carry1 and stu10 trade a look across stu6, who slowly shakes his head
        tl = g - CUT['S07'][0]
        env = smooth((tl - 0.08) / 0.2) * (1 - smooth((tl - 0.72) / 0.18))
        if i == 1:
            q['head_yaw'] = 22 * math.sin(2 * math.pi * 1.25 * max(0.0, tl - 0.12)) * env
            q['face'] = 'bored'
            q['head_pitch'] = 3 + 5 * env
        else:
            q['head_yaw'] = (-30, 0, 30)[i] * env
            q['look'] = ((-0.9, 0.0), (0, 0), (0.9, 0.0))[i] if env > 0.3 else (0.0, 0.0)
            q['face'] = 'raised_brow' if env > 0.3 else 'deadpan'
        return q
    if dt < -0.15:
        # wind: heave the pickaxe up off the shoulder
        k = ease_out((dt + 0.45) / 0.30)
        q = PT.carry_pose(q, SIDE)
        q[arm] = lerp(PT.CARRY_ARM(SIDE), _WIND, k)
        q['face'] = faces[i]
        q['bend'] = -6 * k
        q['head_pitch'] = 3 - 8 * k
        return q
    # released: the arm flings down and out, then arms crossed
    k = ease_out((dt + 0.15) / 0.15)
    q['face'] = faces[i]
    q[arm] = lerp(_WIND, _FLING, k)
    q['bend'] = lerp(-6.0, 5.0, k)
    q['head_pitch'] = lerp(-5.0, 1.0, k)
    if dt > 0.22:
        u = overshoot(clamp((dt - 0.22) / 0.18), 0.15)
        ac = {'arm_l': (3.0, 2.0), 'arm_r': (3.0, 2.0)}   # arms drop slack (crossed arms poked into the next face)
        for key in ('arm_l', 'arm_r'):
            q[key] = lerp(q.get(key, (0.0, 0.0)), ac[key], u)
        q['head_pitch'] = lerp(q['head_pitch'], -4.0, u)
        if i == 1:
            q['roll'] = 4 * u
        q['bend'] = lerp(q['bend'], 0.0, u)
        q['head_yaw'] = (-18, 0, 18)[i] * u
    return q


_REL = {}


def _release_m(i):
    """World matrix of teammate i's pickaxe at the moment it leaves the hand (cue - 0.15)."""
    if i not in _REL:
        q = {'pos': SQ7[i], 'yaw': _sq_yaw(i)}
        q = PT.carry_pose(q, SIDE)
        q['arm_' + SIDE] = _WIND
        q['bend'] = -6
        _REL[i] = held_prop_m(SQUAD[i], q, SIDE)
    return _REL[i]


def _thrown_pick(i, g):
    cue = CUE[DROPS[i]]
    dt = g - cue
    if dt < -0.15:
        return []
    rest, rrot = _pick_rest(i)
    if dt < 0.0:
        M0 = _release_m(i)
        p0 = tuple(float(v) for v in M0[:3, 3])
        r0 = P.euler_of(M0)
        u = (dt + 0.15) / 0.15
        # a real arc out over the open road (quadratic Bezier: up, toward camera and screen-right)
        c = add(lerp(p0, rest, 0.5), (-1.0, 3.2, 1.8))
        p = add(add(scl(p0, (1 - u) ** 2), scl(c, 2 * u * (1 - u))), scl(rest, u * u))
        dy = ((rrot[0] - r0[0] + 180) % 360) - 180
        rot = (r0[0] + dy * u, lerp(r0[1], rrot[1], u), lerp(r0[2], rrot[2], u))
        return PT.prop('pickaxe', pos=p, rot=rot)
    hop = 0.32 * math.exp(-dt * 7) * abs(math.sin(dt * 16)) if dt < 0.6 else 0.0
    tilt = 8 * math.exp(-dt * 7) * math.sin(dt * 16)
    items = PT.prop('pickaxe', pos=add(rest, (0, hop, 0)), rot=(rrot[0], rrot[1], rrot[2] + tilt))
    if dt < 0.7:
        items += P.puff(add(rest, (0, 0.2, 0)), 1.0, dt, color=(200, 180, 200))
    return items


# where the dropped helmets come to rest: chosen in the alone shot's frame (to Milo's right, clear of him)
# helmets: drop at the feet, then two of them roll off down the road and settle where the alone shot sees
# them, to Milo's right (rest spots chosen in the alone shot's opening frame; None = stays where it lands)
HELMET_REST_XY = ((745, 1195), (770, 1385), (600, 1160))
ROLL_T = 0.55


def _helmet_land(i):
    p = SQ7[i]
    return (p[0] + 0.2, 0.0, p[2] + 1.0)


def _helmet_spot(i):
    """Final resting point of teammate i's helmet."""
    xy = HELMET_REST_XY[i]
    return ground_at(S07_CAM_A0, *xy) if xy else _helmet_land(i)


def _helmet_items(i, g):
    """Teammate i's helmet after he has left: drops straight down at his feet, bounces, rolls off down the
    road (0, 1) and rocks to rest."""
    cue = CUE[LEAVES[i]]
    dt = g - cue - 0.15
    if dt < 0:
        return []
    q = _sq_pose(i, cue + 0.15)
    M0 = np.asarray(PT.helmet_m(SQUAD[i], q))
    p0 = tuple(float(v) for v in M0[:3, 3])
    land = _helmet_land(i)
    rest = _helmet_spot(i)
    gr = 30.0
    fall = math.sqrt(2 * max(0.01, p0[1] - land[1]) / gr)
    yaw = _sq_yaw(i) + (10, -20, 30)[i]
    dist = math.hypot(rest[0] - land[0], rest[2] - land[2])
    if dt < fall:
        u = dt / fall
        p = (lerp(p0[0], land[0], u), p0[1] - 0.5 * gr * dt * dt, lerp(p0[2], land[2], u))
        rock = 6 * u
    else:
        du = dt - fall
        k = ease_out(du / ROLL_T) if dist > 0.01 else 1.0
        hop = 0.35 * abs(math.sin(du * 11)) * math.exp(-du * 6) if du < ROLL_T else 0.0
        p = add(lerp(land, rest, k), (0, hop, 0))
        spin = 260 * k if dist > 0.01 else 0.0           # it tumbles on its rim as it rolls
        yaw = yaw + spin
        rest_t = max(0.0, du - (ROLL_T if dist > 0.01 else 0.0))
        rock = 16 * math.exp(-rest_t * 3.0) * math.cos(rest_t * 12)
    items = PT.prop('helmet', pos=p, rot=(yaw, 0, rock), lamp=0.3)
    if dt >= fall and dt - fall < 0.6:
        items += P.puff(add(land, (0, 0.15, 0)), 0.8, dt - fall, color=(200, 180, 210))
    return items


def _milo7(g):
    l1, l3 = CUE['s07_leave1'], CUE['s07_leave3']
    yaw = yaw_to(MILO7, S07_CAM1['pos']) + 14
    q = {'pos': MILO7, 'yaw': yaw, 'face': 'hopeful', 'head_yaw': 8, 'look': (0.8, 0.1),
         'blink': blink_at(g, 2.9, 0.4), 'lift': 0.025 * math.sin(2 * math.pi * 0.7 * g),
         'arm_r': (10.0, 8.0), 'arm_l': (6.0, 6.0),
         'prop_r': {'name': 'pickaxe', 'rot': (0, 95, 0), 'offset': (0, -0.15, 0.1)}}
    # opening beat: Milo hoists his pickaxe overhead with a hopeful grin, then lowers it again
    tl = g - CUT['S07'][0]
    up = overshoot(clamp((tl - 0.06) / 0.28), 0.15) * (1 - smooth((tl - 0.78) / 0.32))
    if up > 0:
        if up > 0.02:                       # eager two-handed 'ready!' grip held up in front of his chest
            ka = smooth(clamp(up / 0.7))    # arms ease between the hanging pose and the grip (no one-frame snap)
            q = PT.swing_pose(q, 0.0, side='r')
            q['arm_l'] = lerp((6.0, 6.0), (34.0 + 20 * up, -26.0), ka)
            q['arm_r'] = lerp((10.0, 8.0), (34.0 + 20 * up, -26.0), ka)
        q['face'] = 'smile_big' if up > 0.4 else 'hopeful'
        q['lift'] += 0.08 * up
        q['head_pitch'] = -6 * up
    for c in DROPS:
        d = g - CUE[c]
        if 0 <= d < 0.3:
            q['lift'] = -0.07 * math.exp(-d * 10)
            q['blink'] = max(q['blink'], math.exp(-d * 18))
    if g >= CUE['s07_drop1'] + 0.12:
        q['face'] = 'nervous_smile'
    if g >= CUE['s07_drop3'] + 0.12:
        q['face'] = 'stunned'
        q['look'] = (0.8, 0.0)
    if g >= l1:
        k = smooth((g - l1) / 0.7)
        q['look'] = lerp((0.8, 0.0), (1.0, -0.1), k)
        q['head_yaw'] = 8 + 8 * k
    if g >= S07_ALONE:
        # deflated: the pickaxe slides off his shoulder and hangs from one hand
        q['yaw'] = yaw_to(MILO7, S07_CAM_A1['pos']) + 26
        q['arm_r'] = (3.0, 5.0)
        q['arm_l'] = (5.0, 8.0)             # pickaxe on the far-left hand: the road to his right stays clear
        q['prop_l'] = q.pop('prop_r')
    if g >= l3 + 0.3:
        u = smooth((g - (l3 + 0.3)) / 0.4)
        q['face'] = 'bored' if u > 0.5 else 'stunned'
        q['head_yaw'] = lerp(16.0, -6.0, u)
        q['look'] = lerp((1.0, -0.1), (0.0, -0.25), u)
        q['head_pitch'] = -3 * u
        q['bend'] = 3 * u
        bt = g - (l3 + 0.62)
        q['blink'] = math.sin(math.pi * clamp(bt / 0.45)) if 0 <= bt < 0.45 else 0.0
    return q


def _s07_cam(g, mq):
    t = g - CUT['S07'][0]
    if g < S07_ALONE:
        cam = dict(S07_CAM1)
        k = smooth(t / 3.4)
        cam['pos'] = lerp(S07_CAM1['pos'], add(S07_CAM1['pos'], (1.0, -0.12, 0.08)), k)
        for c in DROPS:                      # tiny jolt on each clatter
            cam = shake(cam, g - CUE[c], amp=0.05, dur=0.15)
        return cam
    u = smooth((g - S07_ALONE) / (CUT['S07'][1] - S07_ALONE))
    u = 0.6 * (g - S07_ALONE) / (CUT['S07'][1] - S07_ALONE) + 0.4 * u
    return {k: lerp(S07_CAM_A0[k], S07_CAM_A1[k], u) for k in ('pos', 'target', 'fov')}


def _s07(g):
    mq = _milo7(g)
    cam = _s07_cam(g, mq)
    items = list(T.town_items()) + ST.storm_items(g, cam) + kid_items('milo', mq, lamp=0.5)
    dbg = {}
    for i, st in enumerate(SQUAD):
        dl = g - CUE[LEAVES[i]]
        q = _sq_pose(i, g)
        if dl < 0.15:
            items += kid_items(st, q, lamp=0.5)
            dbg[st] = face_px(cam, st, q)
        if 0 <= dl < 1.2:
            items += PT.leave_beam(SQ7[i], dl, seed=i)
        items += _thrown_pick(i, g)
        items += _helmet_items(i, g)
    dbg['milo'] = face_px(cam, 'milo', mq)
    dbg['helmets'] = [px(cam, _helmet_spot(i)) for i in range(3)]
    ov = []
    l1 = CUE['s07_leave1']
    if g >= l1:
        ov.append({'kind': 'toast', 'xy': (430, 222), 't': g - l1,
                   'rows': ['Player 2 left the party', 'Player 3 left the party', 'Player 4 left the party'],
                   'times': [0.0, CUE['s07_leave2'] - l1, CUE['s07_leave3'] - l1],
                   'title': '3 Players Left the Party'})
    return {'cam': cam, 'items': items, **look('twilight', center=(27.5, 0, 7.0), radius=22), 'overlay': ov,
            '_dbg': dbg}


def s07(t, g):
    return _s07(g)


SHOTS = {'S06': s06, 'S07': s07}
