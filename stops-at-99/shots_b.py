"""shots_b.py - ACT B "everyone tries": S04 (rich kids' brick + the bench-press neighbour + DROP 2), S05 (Grandma vs
the claw machine), S06 (Milo's toddler-hoop dunk + DROP 3).  Owner: ANIMATOR B.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  No state, no unseeded randomness.
Every camera / placement is a module-level constant so the director can nudge a frame without re-running me.
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from world import look
import world
import avatar as A
import props as P
import props_gym as G
import props_play as PL
import bar99 as B
import set_town as T
import cast
from engine import project

F = 1.0 / FPS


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


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def sub(a, b):
    return tuple(float(x) - float(y) for x, y in zip(a, b))


def scl(a, k):
    return tuple(float(x) * k for x in a)


def punch(t, dur=4 * F, amt=1.0, settle=0.35):
    """0 before t=0; snaps to amt over `dur` with a small overshoot, then settles."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return amt * 1.12 * (1 - (1 - u) ** 2)
    u = t - dur
    return amt * (1.0 + 0.12 * math.exp(-u / settle * 4.0) * math.cos(2 * math.pi * u / settle * 0.8))


def snap(t, dur=4 * F, over=0.15, settle=0.3):
    """0 -> 1 pose change in `dur` with overshoot `over` and a damped settle (for rigid-body acting)."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return (1 + over) * (1 - (1 - u) ** 2)
    u = t - dur
    return 1.0 + over * math.exp(-u / settle * 3.0) * math.cos(2 * math.pi * u / settle * 0.9)


def bump(t, dur):
    if t < 0 or t > dur:
        return 0.0
    return math.sin(math.pi * t / dur)


def jerk(t, up=0.07, down=0.32):
    """fast rise to 1 in `up` s, slower sag back to 0 over `down` s."""
    if t < 0:
        return 0.0
    if t < up:
        return smooth(t / up)
    return 1.0 - smooth((t - up) / down)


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


def cam_shift(cam, d):
    c = dict(cam)
    c['pos'] = add(cam['pos'], d)
    c['target'] = add(cam['target'], d)
    return c


def blink_at(t, period=3.1, phase=0.0):
    u = (t + phase) % period
    if u < 0.16:
        return math.sin(math.pi * u / 0.16)
    return 0.0


def cam_of(pos, target, fov, roll=0.0):
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': float(fov),
            'roll': float(roll)}


def cam_lerp(a, b, k):
    return cam_of(lerp(a['pos'], b['pos'], k), lerp(a['target'], b['target'], k), lerp(a['fov'], b['fov'], k),
                  lerp(a.get('roll', 0.0), b.get('roll', 0.0), k))


def zoom(cam, k):
    """fov multiplied by (1 - k) (k > 0 = punch in)."""
    c = dict(cam)
    c['fov'] = cam['fov'] * (1 - k)
    return c


def face_px(cam, style, pose):
    """-> (x, y of the head centre, head-block height px) - same measure as tools/probe.py."""
    hc = A.head_center(style, pose)
    k = 0.6 * float(pose.get('scale', 1.0)) * float(cast.STYLES[style].get('scale') or 1.0)
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + k, hc[2]))
    b = project(cam, (hc[0], hc[1] - k, hc[2]))
    return (round(c[0]), round(c[1]), round(abs(a[1] - b[1])))


def pt_px(cam, xyz, r=0.5):
    """(x, y, size px) of a world point with world radius r (vertical estimate)."""
    c = project(cam, xyz)
    a = project(cam, (xyz[0], xyz[1] + r, xyz[2]))
    b = project(cam, (xyz[0], xyz[1] - r, xyz[2]))
    return (round(c[0]), round(c[1]), round(abs(a[1] - b[1])))


def yaw_to(a, b):
    return math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))


def mat_trs(pos, rot=(0, 0, 0), s=1.0):
    from engine import trans, rot_y, rot_x, rot_z, scale as sc
    return trans(*pos) @ rot_y(rot[0]) @ rot_x(rot[1]) @ rot_z(rot[2]) @ sc(s, s, s)


# ------------------------------------------------------------------ frustum culling of big static lists
_CULL = {}


def _bounds(items):
    C = np.zeros((len(items), 3))
    Rr = np.zeros(len(items))
    for i, it in enumerate(items):
        if 'm' in it:
            M = np.asarray(it['m'], float)
            c = M[:3, 3]
            sc = np.linalg.norm(M[:3, :3], axis=0)
        else:
            c = np.asarray(it.get('pos', (0, 0, 0)), float)
            sc = np.ones(3)
        if 'size' in it:
            r = 0.5 * float(np.linalg.norm(np.asarray(it['size'], float) * sc))
        else:
            r = float(it.get('radius', 1.0)) * float(sc.max()) + float(it.get('height', 0.0) or 0.0)
        C[i] = c
        Rr[i] = r
    return C, Rr


def cull_list(key, fn, cam, margin=0.25, pad=1.5):
    if key not in _CULL:
        items = list(fn())
        _CULL[key] = (items,) + _bounds(items)
    items, C, Rr = _CULL[key]
    p = np.asarray(cam['pos'], float)
    f = np.asarray(cam['target'], float) - p
    f /= np.linalg.norm(f)
    r = np.cross(f, (0.0, 1.0, 0.0))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    d = C - p
    z = d @ f
    x = np.abs(d @ r)
    y = np.abs(d @ u)
    tv = math.tan(math.radians(cam['fov']) / 2) * (1 + margin)
    th = tv * 9.0 / 16.0 * (1 + margin)
    R = Rr + pad
    keep = (z + R > 0.05) & (x < (np.maximum(z, 0) + R) * th + R) & (y < (np.maximum(z, 0) + R) * tv + R)
    return [items[i] for i in np.nonzero(keep)[0]]


def town(cam):
    return cull_list('town', T.town_items, cam)


def frame(cam, items, center, radius=24, overlay=None, dbg=None, **kw):
    fr = {'cam': cam, 'items': town(cam) + items, **look('day', center=center, radius=radius, **kw),
          'overlay': [o for o in (overlay or []) if o]}
    if dbg:
        fr['_dbg'] = dbg
    return fr


def bar_at(xy, t, w=300, pct=99, **kw):
    d = {'kind': 'bar', 'xy': (float(xy[0]), float(xy[1])), 'w': w, 'pct': pct, 't': t}
    d.update(kw)
    return d


# =====================================================================================================
# S04  "Rich kids dropped their last Lego brick down a drain. My neighbor tried bench-pressing two pickup
#       trucks on his lawn - he's been stuck one inch from the rack for four days." + DROP 2
# =====================================================================================================
CASTLE = G.GYM['castle']
SLOT = add(CASTLE, G.CASTLE_SLOT)                     # world centre of the missing brick slot
KID1 = G.GYM['kids'][0]                               # richkid1, beside the drain, holds the last brick
KID1_YAW = 20.0
KID2 = (-46.6, 0.08, 2.45)                            # richkid2, front-left corner of the castle (GYM kids[1] nudged toward the lens)
KID2_YAW = 40.0
DRAIN = G.GYM['drain']
CAM_S04_KIDS = cam_of((-30.0, 3.4, 9.0), (-43.0, 3.2, 1.5), 41)
CAM_S04_KIDS_END = cam_of((-30.4, 3.3, 8.4), (-42.9, 3.0, 1.6), 40)
CAM_S04_DRAIN = cam_of((-40.35, 2.35, 5.6), (-40.5, 0.15, 3.25), 46)
CAM_S04_DRAIN_END = cam_of((-40.4, 2.0, 5.1), (-40.5, 0.1, 3.35), 44)
S04_WHIP = CUE['s04_clink'] - 0.5                      # hard cut down to the drain
BRICK_S = G.CASTLE_BRICK
# brick path keys (seconds since s04_b1): slip, 2 bounces on the pavement, skid, hop off the kerb, teeter, drop
BRICK_KEYS = [
    (0.0, None),                                 # in the fist
    (CUE['sfx_s04_bounce'] - CUE['s04_b1'], (-40.75, 0.26, 2.15)),
    (0.62, (-40.62, 0.26, 2.45)),
    (1.05, (-40.55, 0.40, 2.86)),                # skids to the kerb edge (kerb top 0.22)
    (1.30, (-40.52, 0.18, 3.22)),                # tumbles down into the gutter
    (1.80, (-40.50, 0.18, 3.48)),                # slides onto the grate
]


def _kid1_pose(g):
    tb = g - CUE['s04_b1']
    up = 1.0 - snap(tb, 3 * F, 0.1)                 # arm raised with the brick -> drops after the slip
    arm = lerp((60.0, -12.0), (172.0, -8.0), up)
    face = 'determined' if tb < 0.05 else ('shocked' if g < CUE['s04_b1'] + 0.9 else 'horrified')
    look_dn = smooth(tb / 0.4)
    p = {'pos': KID1, 'yaw': KID1_YAW, 'arm_l': arm, 'arm_r': (18 + 50 * smooth(tb / 0.3), 22),
         'face': face, 'head_pitch': 32 * look_dn, 'head_yaw': -10 * look_dn, 'bend': 8 * look_dn,
         'blink': blink_at(g, 2.7, 0.3), 'look': (0.0, -0.8 * look_dn)}
    if tb < 0:
        p['prop_l'] = {'name': 'brick', 'scale': BRICK_S, 'rot': (0, 0, 0), 'offset': (0, -0.35, 0)}
    return p


def _kid2_pose(g):
    tb = g - CUE['s04_b1']
    look_dn = smooth((tb - 0.15) / 0.4)
    face = 'smug' if tb < 0.15 else ('shocked' if g < CUE['s04_b1'] + 1.0 else 'horrified')
    hands = snap(tb - 0.25, 4 * F, 0.12)
    return {'pos': KID2, 'yaw': KID2_YAW, 'face': face, 'head_pitch': 26 * look_dn, 'head_yaw': 18 * look_dn,
            'arm_l': lerp((8, 6), (150, -30), hands), 'arm_r': lerp((8, 6), (150, -30), hands),
            'blink': blink_at(g, 3.3, 1.1)}


def _brick_state(g):
    """-> (world pos, rot (yaw, pitch, roll)) of the loose brick, or None (in hand / gone down the drain)."""
    tb = g - CUE['s04_b1']
    if tb < 0:
        return None
    tc = CUE['s04_clink'] - CUE['s04_b1']
    if tb > tc + 0.25:
        return None
    hand = tuple(A.hand_matrix('richkid1', _kid1_pose(CUE['s04_b1'] - 0.01), 'l')[:3, 3])
    keys = [(0.0, add(hand, (0, -0.3, 0.1)))] + BRICK_KEYS[1:]
    if tb >= keys[-1][0]:
        # teeter on the grate, then slip through on the clink
        u = tb - keys[-1][0]
        p = keys[-1][1]
        rock = 14 * math.sin(u * 2 * math.pi * 3.0) * (1 - clamp(u / (tc - keys[-1][0])))
        if tb < tc:
            return p, (20.0, rock, 0.0)
        d = tb - tc
        return (p[0], p[1] - 6.0 * d * d - 1.2 * d, p[2]), (20.0, 70 * clamp(d / 0.12), 0.0)
    for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
        if t0 <= tb < t1:
            u = (tb - t0) / (t1 - t0)
            x = lerp(p0, p1, u)
            h = {0: 0.0, 1: 0.55, 2: 0.2, 3: 0.12}.get(keys.index((t0, p0)), 0.0)
            if keys.index((t0, p0)) == 0:
                x = (x[0], lerp(p0[1], p1[1], u * u), x[2])            # falls from the fist
            else:
                x = (x[0], x[1] + 4 * h * u * (1 - u), x[2])           # bounce arcs
            spin = 540 * tb
            return x, (30 + 0.3 * spin, spin, 0.6 * spin)
    return None


def _brick_items(g):
    st = _brick_state(g)
    if st is None:
        return []
    return G.prop('brick', pos=st[0], rot=st[1], scale=BRICK_S)


def _s04_kids(g):
    tb = g - CUT['S04'][0]
    k = smooth(tb / (S04_WHIP - CUT['S04'][0]))
    cam = cam_lerp(CAM_S04_KIDS, CAM_S04_KIDS_END, k)
    cam = shake(cam, g - CUE['sfx_s04_bounce'], amp=0.03, dur=0.18)
    p1, p2 = _kid1_pose(g), _kid2_pose(g)
    items = G.prop('brick_castle', pos=CASTLE, rot=(0, 0, 0), done=False) + G.prop('drain', pos=DRAIN)
    items += A.avatar_items('richkid1', p1) + A.avatar_items('richkid2', p2) + _brick_items(g)
    ov = [B.sticker(cam, SLOT, g - CUT['S04'][0] + 0.4, pct=99, w=300, dy=-330)]
    st = _brick_state(g)
    dbg = {'kid1': face_px(cam, 'richkid1', p1), 'kid2': face_px(cam, 'richkid2', p2),
           'slot': pt_px(cam, SLOT, 0.25)}
    if st:
        dbg['brick'] = pt_px(cam, st[0], 0.25)
    return frame(cam, items, center=add(CASTLE, (2.0, 0, 0)), radius=16, overlay=ov, dbg=dbg)


def _s04_drain(g):
    tc = g - CUE['s04_clink']
    k = smooth((g - S04_WHIP) / (CUE['s04_b2'] - S04_WHIP))
    cam = cam_lerp(CAM_S04_DRAIN, CAM_S04_DRAIN_END, k)
    cam = zoom(cam, 0.12 * punch(tc, 3 * F))
    cam = shake(cam, tc, amp=0.04, dur=0.2)
    items = G.prop('drain', pos=DRAIN) + G.prop('brick_castle', pos=CASTLE, done=False) + _brick_items(g)
    # the kids' feet / legs at the top of frame keep the place readable
    items += A.avatar_items('richkid1', _kid1_pose(g))
    if 0 <= tc < 0.5:
        P.set_camera(cam)
        items += P.puff(add(DRAIN, (0, 0.1, 0.15)), 0.3, tc, color=(200, 205, 215))
    st = _brick_state(g)
    dbg = {'drain': pt_px(cam, DRAIN, 0.45)}
    if st:
        dbg['brick'] = pt_px(cam, st[0], 0.25)
    return frame(cam, items, center=DRAIN, radius=10, dbg=dbg)


# ---------------------------------------------------------------- bench press
BENCH = G.GYM['bench']
BENCH_YAW = G.GYM['yaw']['bench']
SIGN = G.GYM['sign']
SIGN_YAW = G.GYM['yaw']['sign']
CAM_S04_WIDE = cam_of((38.4, 2.1, 14.8), (17.6, 6.4, -5.15), 50)       # a little wider than CAMS['bench_wide']
CAM_S04_WIDE_END = cam_of((30.2, 2.3, 7.6), (17.6, 4.4, -4.6), 48)     # push in toward the lifter
CAM_S04_GAP = cam_of(G.CAMS['bench_gap']['pos'], G.CAMS['bench_gap']['target'], G.CAMS['bench_gap']['fov'])
CAM_S04_GAP_END = cam_of(add(G.CAMS['bench_gap']['pos'], (0.1, 0.0, 0.4)), G.CAMS['bench_gap']['target'], 34)
CAM_S04_SIGN = cam_of((15.6, 2.5, 6.6), (16.3, 2.3, -2.0), 40)
CAM_S04_SIGN_END = cam_of((15.6, 2.5, 6.1), (16.3, 2.3, -2.0), 39)
CAM_S04_FACE = cam_of((23.2, 2.2, -1.6), (18.25, 2.3, -4.75), 54)      # head end / driveway diagonal        # head end of the bench, looking along him
CAM_S04_FACE_END = cam_of((23.1, 2.2, -1.7), (18.25, 2.3, -4.75), 54)


def _lifter(g, rig, face=None, sweat=3, **kw):
    p = dict(rig['pose'], face=face or 'strain', sweat=sweat, blink=blink_at(g, 2.4, 0.5))
    p.update(kw)
    return p


def _bench_scene(g, k=0.0, shk=0.5):
    rig = G.bench_rig(BENCH, BENCH_YAW, k, g, shake=shk)
    items = rig['items'] + G.prop('day_sign', pos=SIGN, rot=(SIGN_YAW, 0, 0))
    return rig, items


def _s04_wide(g):
    tb = g - CUE['s04_b2']
    dur = CUE['s04_b3'] - CUE['s04_b2']
    cam = cam_lerp(CAM_S04_WIDE, CAM_S04_WIDE_END, smooth(tb / dur) * 0.6 + 0.4 * ease_out(tb / dur))
    tg = g - CUE['s04_groan']
    cam = zoom(cam, 0.1 * punch(tg, 4 * F))
    cam = shake(cam, tg, amp=0.12, dur=0.45, freq=15)
    rig, items = _bench_scene(g, 0.0, 0.5 + 0.4 * bump(tg, 0.8))
    p = _lifter(g, rig, face='strain')
    items += A.avatar_items('gymbro', p)
    dbg = {'gymbro': face_px(cam, 'gymbro', p), 'truck_top': pt_px(cam, rig['truck_top'], 0.5),
           'sign': pt_px(cam, add(SIGN, (0, 1.9, 0)), 0.6), 'blue_r': pt_px(cam, (20.9, 9.0, -4.9), 0.3),
           'blue_l': pt_px(cam, (16.3, 9.0, -4.9), 0.3)}
    return frame(cam, items, center=BENCH, radius=24, dbg=dbg)


def _s04_gap(g):
    tb = g - CUE['s04_b3']
    cam = cam_lerp(CAM_S04_GAP, CAM_S04_GAP_END, smooth(tb / (CUE['s04_days'] - CUE['s04_b3'])))
    rig, items = _bench_scene(g, 0.0, 0.6)
    items += A.avatar_items('gymbro', _lifter(g, rig))
    xy = project(cam, rig['gap_point'])
    bx, by = max(250.0, xy[0] - 300), xy[1] + 300
    ov = [bar_at((bx, by), tb + 0.3, w=400, label='DAY 4')]
    dbg = {'gap': pt_px(cam, rig['gap_point'], 0.18), 'bar': (bx, by, 120)}
    return frame(cam, items, center=BENCH, radius=20, overlay=ov, dbg=dbg)


def _s04_sign(g):
    tb = g - CUE['s04_days']
    cam = cam_lerp(CAM_S04_SIGN, CAM_S04_SIGN_END, smooth(tb / (CUE['drop2'] - CUE['s04_days'])))
    cam = zoom(cam, 0.08 * punch(tb, 3 * F))
    rig, items = _bench_scene(g, 0.0, 0.5)
    items += A.avatar_items('gymbro', _lifter(g, rig))
    dbg = {'sign': pt_px(cam, add(SIGN, (0, 1.9, 0)), 0.58)}
    return frame(cam, items, center=SIGN, radius=20, dbg=dbg)


def _drop_k(g, d='drop2'):
    """bar jerk toward the hooks on each ALMOST (0 -> 0.25 -> 0)."""
    k = 0.0
    for w in ('_w2', '_w3', '_w4'):
        k = max(k, 0.25 * jerk(g - CUE[d + w], 0.07, 0.34))
    return k


def _s04_drop(g):
    t0 = g - CUE['drop2']
    tw = g - CUE['drop2_w1']
    yl = world.yell(g)
    if g < CUE['drop2_w1']:
        gasp = smooth(t0 / 0.5)
        face, mouth, shk = ('strain' if t0 < 0.25 else 'shocked'), None, 0.4
    else:
        gasp = 1.0
        face, mouth, shk = world.yell_face(g), world.yell_mouth(g), 1.0
    k = _drop_k(g)
    cam = cam_lerp(CAM_S04_FACE, CAM_S04_FACE_END, smooth(t0 / (CUE['drop2_end'] - CUE['drop2'])))
    lurch = sum(0.035 * punch(g - CUE['drop2' + w], 3 * F) for w in ('_w2', '_w3', '_w4'))
    cam = zoom(cam, lurch + 0.04 * punch(tw, 3 * F))
    if tw >= 0:
        dx, dy = world.yell_shake(g, 0.035)
        cam = cam_shift(cam, (dx, dy, 0))
    rig, items = _bench_scene(g, k, shk)
    p = _lifter(g, rig, face=face, head_pitch=-14 * gasp)
    if mouth is not None:
        p['mouth'] = mouth
    items += A.avatar_items('gymbro', p)
    gp = rig['gap_point']
    xy = project(cam, gp)
    ov = [bar_at((540, 300), g - CUE['drop2'] + 0.6, w=280)]
    dbg = {'gymbro': face_px(cam, 'gymbro', p), 'bar': (540, 300, 80)}
    return frame(cam, items, center=BENCH, radius=20, overlay=ov, dbg=dbg)


def s04(t, g):
    if g < S04_WHIP:
        return _s04_kids(g)
    if g < CUE['s04_b2']:
        return _s04_drain(g)
    if g < CUE['s04_b3']:
        return _s04_wide(g)
    if g < CUE['s04_days']:
        return _s04_gap(g)
    if g < CUE['drop2']:
        return _s04_sign(g)
    return _s04_drop(g)


# =====================================================================================================
# S05  "Claw machines drop prizes at ninety-nine percent too. Grandma got annoyed, kicked the glass out,
#       crawled inside, and walked home with forty giant teddy bears."
# =====================================================================================================
CLAW = PL.PLAY['claw']
ARCADE = PL.PLAY['arcade']
GRANNY = PL.PLAY['grandma_kick']
CAM_S05_CLAW = cam_of((-28.0, 5.2, -44.0), (-36.5, 4.4, -51.5), 42)
CAM_S05_CLAW_END = cam_of((-28.3, 5.1, -44.5), (-36.5, 4.4, -51.5), 40)
CHUTE_W = add(CLAW, (1.15, 2.6, 1.2))                 # world point just above the chute
BAR_S05 = (700.0, 1525.0)                             # b1 sticker: under the chute, clear of the claw + teddy
# kick: grandma turned so the camera sees her straight leg in profile and the glass front at 3/4
KICK_YAW = 145.0
KICK_POS = (-38.23, 0.1, -50.09)
CAM_S05_KICK = cam_of((-28.0, 4.8, -40.0), (-37.6, 4.2, -50.6), 46)
CAM_S05_KICK_END = cam_of((-28.4, 4.7, -40.6), (-37.6, 4.1, -50.6), 44)
CAM_S05_CRAWL = cam_of(PL.CAMS['crawl']['pos'], PL.CAMS['crawl']['target'], PL.CAMS['crawl']['fov'])
CAM_S05_BEARS = cam_of((-18.6, 2.7, -45.9), (-33.0, 8.4, -48.4), 54)
WALK_FROM, WALK_TO = PL.PLAY['walk_from'], PL.PLAY['walk_to']
WALK_SPEED = 1.2
WORKER_B4 = (-37.0, 0.1, -46.0)                       # b4: he followed her out; screen-left, clear of the stack
WORKER = PL.PLAY['worker']


def _arcade_items(g):
    return PL.prop('arcade', pos=ARCADE, t=g)


def _granny_b1(g):
    td = g - CUE['s05_drop']
    turn = snap(td - 0.45, 5 * F, 0.12)
    p = {'pos': GRANNY, 'yaw': 180 - 40 * turn, 'arm_r': (40, -8), 'arm_l': (8, 4), 'face': 'stern',
         'head_yaw': -72 * turn, 'head_pitch': -4 * turn, 'blink': blink_at(g, 3.0, 0.8)}
    return p


def _s05_claw(g):
    tb = g - CUT['S05'][0]
    td = g - CUE['s05_drop']
    cam = cam_lerp(CAM_S05_CLAW, CAM_S05_CLAW_END, smooth(tb / (CUE['s05_b2'] - CUT['S05'][0])))
    cam = zoom(cam, 0.08 * punch(td, 3 * F))
    gp = _granny_b1(g)
    items = _arcade_items(g) + PL.claw_demo(td + 1.0, CLAW, 0.0) + A.avatar_items('grandma', gp)
    # bar ticks 97 -> 99 while the claw carries the teddy, then judders at 99
    t_carry = clamp((g - (CUE['s05_drop'] - 1.0)) / 1.0)
    pct = 97 + 2 * t_carry if td < 0 else 99
    xy = BAR_S05
    ov = [bar_at(xy, max(td, 0) + 0.01, w=300, pct=pct)]
    dbg = {'grandma': face_px(cam, 'grandma', gp), 'chute': pt_px(cam, CHUTE_W, 0.4)}
    return frame(cam, items, center=GRANNY, radius=18, overlay=ov, dbg=dbg)


def _granny_kick(g):
    tk = g - CUE['s05_kick']
    wind = smooth((tk + 0.45) / 0.3)                 # anticipation: knee back + lean
    kick = snap(tk + 2 * F, 3 * F, 0.12)            # straight leg lands on the cue
    rec = smooth((tk - 0.55) / 0.3)
    leg = lerp(lerp((0, 0), (-30, 0), wind), (118, 0), kick)
    leg = lerp(leg, (20, 0), rec * 0.0)
    p = {'pos': KICK_POS, 'yaw': KICK_YAW, 'face': 'stern', 'leg_l': leg,
         'arm_l': lerp((10, 6), (35, 30), max(wind, kick)), 'arm_r': lerp((10, 6), (35, 30), max(wind, kick)),
         'bend': -12 * kick + 6 * wind * (1 - kick), 'head_pitch': -6, 'head_yaw': -22.0,
         'blink': blink_at(g, 3.2, 0.2)}
    return p


def _s05_kick(g):
    tb = g - CUE['s05_b2']
    tc = g - CUE['s05_crash']
    cam = cam_lerp(CAM_S05_KICK, CAM_S05_KICK_END, smooth(tb / (CUE['s05_b3'] - CUE['s05_b2'])))
    cam = zoom(cam, 0.1 * punch(tc, 3 * F))
    cam = shake(cam, tc, amp=0.22, dur=0.45, freq=19)
    gp = _granny_kick(g)
    if tc < 0:
        mach = PL.prop('claw_machine', pos=CLAW, rot=(0, 0, 0), t=g)
    else:
        mach = PL.prop('claw_machine', pos=CLAW, rot=(0, 0, 0), t=g, glass=0, shards=False)
        P.set_camera(cam)
        mach += PL.kick_glass(CLAW, 0.0, tc)
    items = _arcade_items(g) + mach + A.avatar_items('grandma', gp)
    foot = tuple(A.foot_matrix('grandma', gp, 'l')[:3, 3])
    dbg = {'grandma': face_px(cam, 'grandma', gp), 'foot': pt_px(cam, foot, 0.3),
           'impact': pt_px(cam, add(CLAW, (-0.9, 2.7, 1.42)), 0.5)}
    return frame(cam, items, center=GRANNY, radius=18, dbg=dbg)


TEDDY_POP = [(0.05, (-0.6, 0.0, 3.0), 0), (0.30, (0.7, 0.0, 3.6), 1), (0.55, (-0.1, 0.0, 4.2), 3)]


def _s05_crawl(g):
    tb = g - CUE['s05_b3']
    cam = cam_lerp(CAM_S05_CRAWL, zoom(CAM_S05_CRAWL, 0.06), smooth(tb / 1.0))
    pose = PL.crawl_in(CLAW, 0.0, tb)
    items = _arcade_items(g) + PL.prop('claw_machine', pos=CLAW, rot=(0, 0, 0), t=g, glass=0)
    items += A.avatar_items('grandma', pose)
    for i, (t0, land, col) in enumerate(TEDDY_POP):
        u = (g - CUE['sfx_s05_plush']) - t0 + 0.05
        if u < 0:
            continue
        s = add(CLAW, (0.0, 3.2, 1.5))
        e = add(CLAW, land)
        k = clamp(u / 0.4)
        pos = lerp(s, e, k)
        pos = (pos[0], pos[1] + 2.2 * 4 * k * (1 - k) * 0.5 + (0 if k < 1 else 0), pos[2])
        if k >= 1:
            pos = (e[0], e[1] + 0.25 * abs(math.sin((u - 0.4) * 9)) * math.exp(-(u - 0.4) * 6), e[2])
        rot = (30 * i - 20 + 200 * (1 - k), -40 * (1 - k), 0)
        items += PL.prop('teddy', pos=pos, rot=rot, scale=0.42, color=col, lod=1)
    dbg = {'legs': pt_px(cam, tuple(A.foot_matrix('grandma', pose, 'l')[:3, 3]), 0.4)}
    return frame(cam, items, center=CLAW, radius=16, dbg=dbg)


def _s05_bears(g):
    tb = g - CUE['s05_b4']
    x = WALK_FROM[0] + WALK_SPEED * tb
    p = (x, WALK_FROM[1], WALK_FROM[2])
    w = A.walk({'pos': p, 'yaw': 90.0, 'face': 'deadpan', 'blink': blink_at(g, 2.9, 0.4)}, tb, speed=1.1)
    bc = PL.bear_carry('grandma', w, tb)
    gp = bc['pose']
    cam = cam_shift(CAM_S05_BEARS, (x - WALK_FROM[0], 0, 0))
    tw = g - CUE['s05_b4']
    turn = smooth(tw / 1.6)
    wk = {'pos': WORKER_B4, 'yaw': yaw_to(WORKER_B4, p) - 25 * turn, 'face': 'shocked', 'head_yaw': 0.0,
          'arm_l': (30, 20), 'arm_r': (30, 20), 'blink': blink_at(g, 2.5, 1.3)}
    items = PL.prop('arcade', pos=ARCADE, t=g) + PL.prop('claw_machine', pos=CLAW, rot=(0, 0, 0), t=g, glass=0)
    items += bc['items'] + A.avatar_items('worker', wk)
    fr = {'cam': cam, 'items': cull_list('town', T.town_items, cam, margin=0.05, pad=0.5) + items,
          **look('day', center=p, radius=20), 'overlay': []}
    fr['_dbg'] = {'grandma': face_px(cam, 'grandma', gp), 'worker': face_px(cam, 'worker', wk)}
    return fr


def s05(t, g):
    if g < CUE['s05_b2']:
        return _s05_claw(g)
    if g < CUE['s05_b3']:
        return _s05_kick(g)
    if g < CUE['s05_b4']:
        return _s05_crawl(g)
    return _s05_bears(g)


# =====================================================================================================
# S06  "So I tried dunking on a three-foot toddler hoop. I leaped like Jordan, and the ball just kept
#       spinning on the rim-" + DROP 3
# =====================================================================================================
HOOP = PL.PLAY['hoop']
HOOP_YAW = PL.PLAY['yaw']['hoop']
RIM = PL.rim_point(HOOP, HOOP_YAW)
MILO_SIDE = PL.PLAY['milo_side']
MILO_DUNK = PL.PLAY['milo_dunk']
CAM_S06_WIDE = cam_of((3.2, 3.4, 12.6), (3.3, 3.9, -5.4), 40)
CAM_S06_WIDE_END = cam_of((3.2, 3.3, 11.4), (3.3, 4.05, -5.4), 40)
CAM_S06_LOW = cam_of((8.5, 0.4, -8.0), (1.6, 3.7, -3.8), 62)       # low, front-right: face + raised ball arm clear
CAM_S06_LOW_END = cam_of((8.1, 0.4, -7.6), (1.6, 3.8, -3.8), 56)
CAM_S06_RIM = cam_of(PL.CAMS['rim']['pos'], PL.CAMS['rim']['target'], PL.CAMS['rim']['fov'])
CAM_S06_RIM_END = cam_of(add(PL.CAMS['rim']['pos'], (0.0, -0.3, -0.8)), PL.CAMS['rim']['target'], 35)
CAM_S06_FACE = cam_of((-12.0, 5.0, -4.0), (1.5, 4.75, -4.62), 30)      # side-on long lens: rim fore-left, face right
CAM_S06_FACE_END = cam_of((-11.7, 5.0, -4.0), (1.5, 4.75, -4.62), 30)
MILO_DROP = (1.5, 0.0, -3.8)
DROP3_PHASE = 0.75                                     # drop3 cut: phase so the ball pops out on the near (-X) side, in clear view
RIM_T0 = 0.54                                          # rim-roll clock offset: the ball lands on the +X (camera-right) side
MILO_DROP_YAW = -130.0
BAR_DROP3 = (300.0, 380.0)                            # sticker in the strip above the caption band                                # 3/4 toward the side camera, eyes on the ball


def _hoop_items(g):
    return PL.prop('hoop', pos=HOOP, rot=(HOOP_YAW, 0, 0), sway=g)


def _milo_b1(g):
    tt = g - CUE['s06_three']
    p = {'pos': MILO_SIDE, 'yaw': -20.0, 'face': 'determined', 'arm_r': (16, 12), 'arm_l': (4, 6),
         'blink': blink_at(g, 3.1, 0.2), 'head_yaw': -12 * smooth(tt / 0.2) + 0.0, 'head_pitch': 8 * smooth(tt / 0.2)}
    return p


def _ball_under_arm(pose):
    H = A.hand_matrix('milo', pose, 'r')
    y = math.radians(pose.get('yaw', 0.0))
    fwd = (math.sin(y), 0.0, math.cos(y))
    return add(tuple(H[:3, 3]), (fwd[0] * 0.55 - fwd[2] * 0.15, 0.45, fwd[2] * 0.55 + fwd[0] * 0.15))


def _s06_wide(g):
    tb = g - CUT['S06'][0]
    tt = g - CUE['s06_three']
    cam = cam_lerp(CAM_S06_WIDE, CAM_S06_WIDE_END, smooth(tb / (CUE['s06_b2'] - CUT['S06'][0])))
    # punch-in on the hoop on "three"
    cam = zoom(cam, 0.13 * punch(tt, 4 * F))
    mp = _milo_b1(g)
    items = _hoop_items(g) + A.avatar_items('milo', mp) + PL.prop('basketball', pos=_ball_under_arm(mp),
                                                                     rot=(0, 0, 0))
    dbg = {'milo': face_px(cam, 'milo', mp), 'rim': pt_px(cam, RIM, 1.1)}
    return frame(cam, items, center=HOOP, radius=18, dbg=dbg)


def _milo_leap(g):
    tb = g - CUE['s06_b2']
    tw = g - CUE['s06_whoosh']
    ts = g - CUE['s06_slam']
    crouch = smooth((tb + 0.05) / 0.12) * (1 - smooth(tw / 0.12))
    rise = clamp(tw / (ts - 0.2 + 1e-6))
    h = 0.45 * math.sin(math.pi * clamp(tw / (ts + 0.25))) if tw > 0 else 0.0       # a few inches, slow-mo
    up = smooth(tw / 0.25)
    slam = snap(ts + 3 * F, 3 * F, 0.15)
    arm_up = lerp((20, 10), (180, -4), up)
    arm = lerp(arm_up, (95, -6), slam)
    p = {'pos': add(MILO_DUNK, (0, h, 0)), 'yaw': 180.0, 'face': 'determined' if ts < 0 else 'scream',
         'arm_r': arm, 'arm_l': lerp((10, 6), (30, 75), up),
         'leg_l': lerp(lerp((0, 0), (-30, 4), crouch), (40, 8), up), 'leg_r': lerp(lerp((0, 0), (30, 4), crouch), (-36, 8), up),
         'bend': 18 * crouch - 8 * up + 20 * slam, 'head_pitch': -14 * up + 18 * slam}
    return p, rise


def _s06_low(g):
    tb = g - CUE['s06_b2']
    ts = g - CUE['s06_slam']
    cam = cam_lerp(CAM_S06_LOW, CAM_S06_LOW_END, smooth(tb / (CUE['s06_b3'] - CUE['s06_b2'])))
    cam = shake(cam, ts, amp=0.12, dur=0.3)
    mp, rise = _milo_leap(g)
    items = _hoop_items(g) + A.avatar_items('milo', mp)
    if ts < -2 * F:
        H = A.hand_matrix('milo', mp, 'r')
        ball = tuple((H @ np.array([0.0, -0.45, 0.0, 1.0]))[:3])
    else:
        ball = PL.ball_on_rim_pos(HOOP, HOOP_YAW, RIM_T0, 0.0)
    items += PL.prop('basketball', pos=ball, rot=(0, 200 * tb, 0))
    P.set_camera(cam)
    items += [P.glow(add(MILO_DUNK, (2.0, 9.0, -8.0)), 3.5, (255, 240, 190), 0.9, blend='add')]
    if ts >= 0:
        items += P.burst(RIM, ts, n=16, color=(255, 214, 90), speed=5.0)
    dbg = {'milo': face_px(cam, 'milo', mp), 'ball': pt_px(cam, ball, 0.42), 'rim': pt_px(cam, RIM, 1.1)}
    return frame(cam, items, center=MILO_DUNK, radius=16, dbg=dbg)


def _ball_t(g):
    """eased rim-roll clock: fast after the slam, slowing on each ALMOST."""
    ts = g - CUE['s06_slam']
    t = RIM_T0 + ts
    for w, d in (('_w2', 0.3), ('_w3', 0.22), ('_w4', 0.18)):     # roll rate 1 -> 0.7 -> 0.48 -> 0.3
        u = g - CUE['drop3' + w]
        if u > 0:
            t -= d * u
    return t


def _s06_rim(g):
    tb = g - CUE['s06_b3']
    cam = cam_lerp(CAM_S06_RIM, CAM_S06_RIM_END, smooth(tb / (CUE['s06_boing'] - S06_PRE - CUE['s06_b3'])))
    items = _hoop_items(g) + PL.ball_on_rim(HOOP, HOOP_YAW, _ball_t(g), 0.0, rate=1.6)
    xy = B.track(cam, RIM, w=360, dy=470)
    ov = [bar_at(xy, tb, w=360, tick_from=98)] if xy else []
    bp = PL.ball_on_rim_pos(HOOP, HOOP_YAW, _ball_t(g), 0.0, 1.6)
    dbg = {'rim': pt_px(cam, RIM, 1.1), 'ball': pt_px(cam, bp, 0.42)}
    if xy:
        dbg['bar'] = (xy[0], xy[1], 90)
    return frame(cam, items, center=HOOP, radius=14, overlay=ov, dbg=dbg)


# v2 (Brian): the ball pops OUT first (boing), THEN the clip plays as Milo's reaction.
S06_PRE = 0.30                                         # cut to the side-on close-up this long before the boing
BALL_POP_V = (-2.2, 9.0, 1.0)                          # pop velocity: up, toward the camera, a little toward Milo
BALL_POP_G = 30.0


def _pop_phase():
    return _ball_t(CUE['s06_boing']) + DROP3_PHASE


def _ball_drop(g):
    """(items, pos) of the ball in the side-on setup: on the rim, then popping out on s06_boing."""
    tb = g - CUE['s06_boing']
    if tb < 0:
        bt = _pop_phase() + tb                          # rolls at rate 1 into the pop position
        return PL.ball_on_rim(HOOP, HOOP_YAW, bt, 0.0, rate=1.6), PL.ball_on_rim_pos(HOOP, HOOP_YAW, bt, 0.0, 1.6)
    p0 = PL.ball_on_rim_pos(HOOP, HOOP_YAW, _pop_phase(), 0.0, 1.6)      # jumps straight up off the rim
    u = tb
    vx, vy, vz = BALL_POP_V
    # time it reaches the ground (y = 0.42): it lands off-screen, below the frame, and stays there
    ug = (vy + math.sqrt(vy * vy + 2 * BALL_POP_G * (p0[1] - 0.42))) / BALL_POP_G
    u = min(u, ug)
    bpos = (p0[0] + vx * u, p0[1] + vy * u - 0.5 * BALL_POP_G * u * u, p0[2] + vz * u)
    return PL.prop('basketball', pos=bpos, rot=(0, -500 * u, 260 * u)), bpos


def _milo_drop(g):
    tb = g - CUE['s06_boing']
    t0 = g - CUE['drop3']
    tw = g - CUE['drop3_w1']
    te = g - CUE['drop3_end']
    gasp = smooth(t0 / 0.3)
    mouth = None
    if te >= 0:
        face = 'stunned'
    elif tw >= 0:
        face, mouth = world.yell_face(g), world.yell_mouth(g)
    elif tb >= 0:
        face = 'panic' if t0 < 0.2 else 'shocked'
    else:
        face = 'hopeful'
    yelling = tw >= 0 and te < 0
    hop = 0.0
    if yelling:
        hop = 0.1 * abs(math.sin(tw * 2 * math.pi * 3.2)) + 0.03 * world.yell(g)
    p = A.crouch({'pos': add(MILO_DROP, (0, hop, 0)), 'yaw': MILO_DROP_YAW}, 0.55)
    fists = lerp((58, 30), (84, 48), gasp)             # fists half up (come on...) -> thrown up on the gasp
    drop = smooth(te / 0.2)
    watch = smooth(tb / 0.5) * (1 - smooth(tw / 0.15))  # eyes follow the ball down, then snap up for the yell
    p.update({'face': face, 'sweat': 3 if te < 0 else 1, 'arm_l': lerp(fists, (20, 8), drop),
              'arm_r': lerp(fists, (20, 8), drop), 'head_pitch': 6 - 14 * gasp + 10 * watch + 14 * drop,
              'bend': 12 - 6 * gasp, 'blink': blink_at(g, 2.6, 0.9) if tb < 0 else 0.0,
              'look': (0.0, -0.4 - 0.5 * watch)})
    if mouth is not None:
        p['mouth'] = mouth
    if yelling:
        dx, dy = world.yell_shake(g, 0.03)
        p['pos'] = add(p['pos'], (dx, 0, 0))
    return p


def _s06_drop(g):
    tc = g - (CUE['s06_boing'] - S06_PRE)
    tb = g - CUE['s06_boing']
    cam = cam_lerp(CAM_S06_FACE, CAM_S06_FACE_END, smooth(tc / (CUE['drop3_end'] - CUE['s06_boing'] + S06_PRE)))
    lurch = sum(0.03 * punch(g - CUE['drop3' + w], 3 * F) for w in ('_w2', '_w3', '_w4'))
    cam = zoom(cam, lurch)
    cam = shake(cam, tb, amp=0.06, dur=0.2)
    if g >= CUE['drop3_w1'] and g < CUE['drop3_end']:
        dx, dy = world.yell_shake(g, 0.02)
        cam = cam_shift(cam, (dx, dy, 0))
    mp = _milo_drop(g)
    ball, bpos = _ball_drop(g)
    items = _hoop_items(g) + ball + A.avatar_items('milo', mp)
    ov = [bar_at(BAR_DROP3, tc + 0.5, w=280)] if tb < 0 else []      # the 99% is gone the moment it pops out
    dbg = {'milo': face_px(cam, 'milo', mp), 'ball': pt_px(cam, bpos, 0.42), 'rim': pt_px(cam, RIM, 1.1)}
    return frame(cam, items, center=MILO_DROP, radius=14, overlay=ov, dbg=dbg)


def s06(t, g):
    if g < CUE['s06_b2']:
        return _s06_wide(g)
    if g < CUE['s06_b3']:
        return _s06_low(g)
    if g < CUE['s06_boing'] - S06_PRE:
        return _s06_rim(g)
    return _s06_drop(g)


SHOTS = {'S04': s04, 'S05': s05, 'S06': s06}
