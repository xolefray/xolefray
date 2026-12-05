"""shots_b.py - ACT B "the town has lost it": S03 (rich kid topples a tower / neighbour + conspiracy board),
S04 (Grandma's loading screen), S05 (Milo buried in the chest mountain, Kevin chewing rocks).  Owner: ANIMATOR B.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  Each frame dict carries a '_dbg'
entry (ignored by the renderer) with the subject poses / cameras, for the measuring scripts in tests/anim_b/.
"""
import math
import numpy as np

from timing import CUT, CUE, FPS
from world import look
import world
import avatar as A
import props as P
import props_pt as PT            # MUST be imported before any avatar holds a pickaxe (registers the names)
import props_misc as PM
import creatures as C
import set_town as T
import set_storm as ST
from engine import project, trans, mat_trs

F = 1.0 / FPS
TOWN = T.TOWN
TOWER = ST.TOWER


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


def snap(tb, dur=0.13):
    """Snappy 0 -> 1 pose change (3-5 frames) with overshoot."""
    if tb <= 0:
        return 0.0
    return overshoot(tb / dur)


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


def punch(cam, tb, amt=0.2, dur=0.13):
    """Zoom punch: fov down by amt over ~4 frames with a little overshoot, then held."""
    if tb < 0:
        return cam
    c = dict(cam)
    c['fov'] = cam['fov'] * (1 - amt * overshoot(tb / dur))
    return c


def lerp_cam(a, b, k):
    return {'pos': lerp(a['pos'], b['pos'], k), 'target': lerp(a['target'], b['target'], k),
            'fov': lerp(a['fov'], b['fov'], k)}


def blink_at(t, period=3.1, phase=0.0):
    u = (t + phase) % period
    if u < 0.18:
        return math.sin(math.pi * u / 0.18)
    return 0.0


def talk_mouth(t, rate=7.0, phase=0.0):
    a = 2 * math.pi * rate * t + phase
    return 0.5 + 0.35 * math.sin(a) * abs(math.sin(0.37 * a + 1.0)) ** 0.3


def breathe(t, amp=0.03, rate=0.45):
    return amp * math.sin(2 * math.pi * rate * t)


def face_info(cam, style, pose):
    """-> (head-centre x, y px, head-cylinder height px) for measuring."""
    hc = A.head_center(style, pose)
    s = float(pose.get('scale', 1.0)) * float(__import__('cast').STYLES[style].get('scale') or 1.0)
    a = project(cam, add(hc, (0, 0.6 * s, 0)))
    b = project(cam, add(hc, (0, -0.6 * s, 0)))
    c = project(cam, hc)
    return (round(c[0]), round(c[1]), round(abs(a[1] - b[1])))


def frame_out(cam, items, center, radius=30, overlay=None, name='day', dbg=None, storm=None, pile=False, **kw):
    """Frame dict: the (culled) town + optional storm wall (storm = time) + optional chest mountain + items."""
    allit = town(cam)
    if pile:
        allit += cull('pile', _pile_items, cam)
    if storm is not None:
        allit += ST.storm_items(storm, cam)
    allit += items
    fr = {'cam': cam, 'items': allit, **look(name, center=center, radius=radius, **kw), 'overlay': overlay or []}
    if dbg:
        fr['_dbg'] = dbg
    return fr


# ------------------------------------------------------------------ frustum culling of big static lists
_CULL = {}


def _bounds(items):
    """centre + bounding radius per item (numpy arrays), computed once per static list."""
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


def _static(key, fn):
    if key not in _CULL:
        items = list(fn())
        _CULL[key] = (items,) + _bounds(items)
    return _CULL[key]


def cull(key, fn, cam, margin=0.25, pad=1.5):
    """Items of a static list that can be seen from cam (+ a margin so near-frame shadow casters stay)."""
    items, C, Rr = _static(key, fn)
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
    th = tv * 9.0 / 16.0 * (1 + margin) / (1 + margin) * (1 + margin)
    R = Rr + pad
    keep = (z + R > 0.05) & (x < (np.maximum(z, 0) + R) * th + R) & (y < (np.maximum(z, 0) + R) * tv + R)
    return [items[i] for i in np.nonzero(keep)[0]]


def town(cam):
    return cull('town', T.town_items, cam)


# ================================================================== S03 b1: the rich kid topples the tower
V_POS = TOWER['street_spot']                     # (-42.3, 0, 9.1)
CAM_TOWER = {'pos': (-33.0, 3.4, 20.2), 'target': (-60.0, 14.2, -4.2), 'fov': 62}
_cf = np.array([CAM_TOWER['target'][0] - CAM_TOWER['pos'][0], CAM_TOWER['target'][2] - CAM_TOWER['pos'][2]])
V_YAW = math.degrees(math.atan2(-_cf[0], -_cf[1])) - 8.0      # facing the camera, a hair toward the tower
GOLD = (255, 200, 60)
RED = (220, 50, 50)
DARK = (40, 36, 44)


def _box(M, size, pos, color, bevel=True, **kw):
    d = {'kind': 'box', 'size': tuple(size), 'm': M @ trans(*pos), 'color': color, 'bevel': bevel}
    d.update(kw)
    return d


def _plunger(handle_y):
    """Chunky red detonator box with a golden T-handle (Vince's local frame), + a wire to the tower."""
    M = mat_trs(V_POS, (V_YAW, 0, 0))
    z = 1.75
    out = [_box(M, (1.7, 1.55, 1.15), (0, 0.775, z), RED),
           _box(M, (1.78, 0.16, 1.23), (0, 1.47, z), DARK),
           _box(M, (1.78, 0.16, 1.23), (0, 0.18, z), DARK),
           _box(M, (0.5, 0.36, 0.06), (0.0, 0.85, z + 0.6), (255, 220, 70), bevel=False),
           _box(M, (0.22, max(0.2, handle_y - 1.5), 0.22), (0, 1.5 + max(0.2, handle_y - 1.5) / 2, z), (200, 200, 210)),
           _box(M, (2.3, 0.3, 0.32), (0, handle_y, z), GOLD, emit=0.25),
           _box(M, (0.34, 0.42, 0.42), (-1.2, handle_y, z), GOLD, emit=0.25),
           _box(M, (0.34, 0.42, 0.42), (1.2, handle_y, z), GOLD, emit=0.25)]
    # wire from the back of the box to the tower base (along the ground)
    p0 = np.array((M @ np.array((0.6, 0.05, z - 0.4, 1.0)))[:3])
    p1 = np.array((TOWER['pos'][0] + 6.0, 0.05, TOWER['pos'][2] + 6.0))
    d = p1 - p0
    L = float(np.linalg.norm(d))
    yaw = math.degrees(math.atan2(d[0], d[2]))
    Mw = mat_trs(tuple((p0 + p1) / 2), (yaw, 0, 0))
    out.append({'kind': 'box', 'size': (0.09, 0.09, L), 'm': Mw, 'color': DARK, 'bevel': False, 'cast': False})
    return out


def _s03_b1(g):
    tb = g - CUE['s03_b1']
    tc = g - CUE['s03_crash']
    imp = CUE['s03_b1'] + 0.5                    # the plunger hits bottom
    ti = g - imp
    k = max(0.0, tc / ST.TOWER_SECONDS + ST.K_BREAK)    # lean before the crash cue, break ON it
    # --- Vince: hands on the golden T-handle, wind-up, SLAM down, then a cool shades adjust
    up = (66, -18)
    high = (82, -18)
    down = (44, -18)
    pose = {'pos': V_POS, 'yaw': V_YAW, 'face': 'smug', 'blink': blink_at(g, 2.9, 0.4)}
    if ti < -0.28:
        w = smooth((tb + 0.1) / 0.3)
        arm = lerp(up, high, w)
        bend = -4 * w
    elif ti < 0:
        w = ease_in((ti + 0.28) / 0.28)
        arm = lerp(high, down, w)
        bend = lerp(-4, 18, w)
    else:
        w = overshoot(ti / 0.12)
        arm = down
        bend = 18 + 4 * (1 - w) * math.sin(ti * 30) * math.exp(-ti * 8)
    pose.update(arm_r=arm, arm_l=arm, bend=bend, head_pitch=8 if ti < 0.6 else 0)
    hy = A.hand_matrix(world.RICH, pose, 'r')[1, 3]
    rel = g - (CUE['s03_crash'] + 0.55)          # lets go of the handle, stands tall
    if rel > 0:
        k2 = snap(rel, 0.14)
        pose.update(bend=lerp(18, 0, k2), arm_l=lerp(down, (4, 6), k2), arm_r=lerp(down, (4, 6), k2),
                    head_pitch=0)
        ts = g - (CUE['s03_crash'] + 0.95)       # adjusts his shades
        sk = snap(ts, 0.14) - snap(ts - 0.75, 0.16)
        if sk > 0:
            pose['arm_r'] = lerp((4, 6), (146, -32), sk)
            pose['head_pitch'] = -5 * sk
            pose['head_yaw'] = -6 * sk
        hy = 2.4
    pose['lift'] = float(pose.get('lift', 0.0)) + breathe(g, 0.02)
    items = []
    items += ST.tower_items(k, g)
    if k > ST.K_BREAK:
        items += ST.chest_rain(k, g, detail='kit')
    items += A.avatar_items(world.RICH, pose)
    items += _plunger(hy)
    if 0 <= ti < 0.35:
        M = mat_trs(V_POS, (V_YAW, 0, 0))
        c = tuple((M @ np.array((0, 1.7, 1.75, 1.0)))[:3])
        items += P.burst(c, ti, n=14, color=(255, 214, 90), speed=5.0)
    # camera: slow push, a tiny bump on the plunger, the big shake on the crash
    c0 = dict(CAM_TOWER)
    c1 = {'pos': add(c0['pos'], (-1.0, 0.2, -0.8)), 'target': c0['target'], 'fov': 60}
    cam = lerp_cam(c0, c1, smooth((g - CUT['S03'][0]) / 3.2))
    cam = shake(cam, ti, amp=0.07, dur=0.16, freq=24.0, seed=2.0)
    cam = shake(cam, tc, amp=0.4, dur=0.55, freq=16.0)
    return frame_out(cam, items, V_POS, radius=40,
                     dbg={'style': world.RICH, 'pose': pose, 'cam': cam, 'k': k})


# ================================================================== S03 b2/b3: the neighbour
N_POS = ST.STORM['lawn']                         # (23.6, 0, -4.6)
CAM_LAWN = {'pos': (12.2, 4.4, 8.4), 'target': (26.0, 6.4, -6.2), 'fov': 44}
_lf = np.array([CAM_LAWN['target'][0] - CAM_LAWN['pos'][0], CAM_LAWN['target'][2] - CAM_LAWN['pos'][2]])
_lf = _lf / np.linalg.norm(_lf)
L_FWD = (float(_lf[0]), 0.0, float(_lf[1]))
L_RIGHT = (float(-_lf[1]), 0.0, float(_lf[0]))
N_YAW = math.degrees(math.atan2(-_lf[0], -_lf[1]))          # facing the lawn camera


def _off(p, r=0.0, f=0.0, y=0.0):
    return (p[0] + L_RIGHT[0] * r + L_FWD[0] * f, p[1] + y, p[2] + L_RIGHT[2] * r + L_FWD[2] * f)


def _heap(center, n=10, seed=31):
    """A small heap of opened EMPTY chests at varied angles (one RNG per chest, unconditional draws)."""
    out = []
    for i in range(n):
        r = np.random.default_rng((seed, i))
        a, rad, yaw, tilt, roll, opn, sc = r.random(7)
        layer = 0 if i < 6 else 1
        ang = 2 * math.pi * (i / 6.0 if layer == 0 else (i - 6) / 4.0 + 0.12) + 0.4 * a
        rr = (1.45 + 0.35 * rad) if layer == 0 else (0.55 + 0.3 * rad)
        p = (center[0] + rr * math.cos(ang), 0.0 if layer == 0 else 0.8 + 0.15 * rad,
             center[2] + rr * math.sin(ang) * 0.8)
        out += PT.prop('chest_gold', pos=p, rot=(N_YAW + (yaw - 0.5) * 140,
                                                  (tilt - 0.5) * (10 if layer == 0 else 34),
                                                  (roll - 0.5) * (8 if layer == 0 else 30)),
                       open=0.75 + 0.25 * opn, empty=True, scale=0.9 + 0.15 * sc)
    return out


_HEAP_C = _off(N_POS, r=2.6, f=-0.6)


def _neighbor_base(g, face='panic', yaw=None):
    return {'pos': N_POS, 'yaw': N_YAW if yaw is None else yaw, 'face': face, 'sweat': 3,
            'blink': blink_at(g, 2.3, 1.1), 'look': (0.25 * math.sin(g * 9.0), 0.1 * math.cos(g * 7.0))}


def _hat(pose):
    return PM.prop('tinfoil_hat', m=P.on_head('neighbor', pose, sink=0.5), scale=1.6)


def _s03_b2(g):
    tb = g - CUE['s03_b2']
    tn = g - CUE['s03_nothing']
    pose = _neighbor_base(g, 'panic')
    dig_yaw = N_YAW + 34
    if tn < -0.2:
        # rummaging: hunched over the heap, arms digging alternately, flinging nothing
        a = 2 * math.pi * 2.6 * tb
        pose.update(bend=16, head_pitch=4, yaw=dig_yaw, head_yaw=-24,
                    arm_r=(70 + 28 * math.sin(a), 10), arm_l=(70 + 28 * math.sin(a + math.pi), 10),
                    look=(-0.3, -0.2))
    elif tn < 0:
        # anticipation: straighten, sink, arms down
        k = smooth((tn + 0.2) / 0.2)
        pose.update(bend=20 * (1 - k) - 4 * k, yaw=lerp(dig_yaw, N_YAW, k), squash=1 - 0.07 * k,
                    arm_r=(lerp(70, 8, k), lerp(10, 22, k)), arm_l=(lerp(70, 8, k), lerp(10, 22, k)),
                    head_pitch=10 * (1 - k), head_yaw=-18 * (1 - k))
    else:
        k = snap(tn, 0.12)
        pose.update(face='yell', mouth=0.65 + 0.3 * abs(math.sin(tn * 14)),
                    arm_r=(lerp(8, 168, k), lerp(22, 34, k)), arm_l=(lerp(8, 168, k), lerp(22, 34, k)),
                    bend=-8 * k, head_pitch=-8 * k, lift=0.3 * math.sin(math.pi * clamp(tn / 0.3)),
                    look=(0, 0.35))
    items = A.avatar_items('neighbor', pose) + _hat(pose)
    items += _heap(_HEAP_C)
    mid = _off(N_POS, r=1.0, y=3.4)
    c0 = {'pos': _off(mid, f=-17.0, y=0.2), 'target': _off(mid, y=1.0), 'fov': 42}
    cam = {'pos': lerp(c0['pos'], _off(c0['pos'], f=1.5), smooth(tb / 2.2)), 'target': c0['target'], 'fov': 42}
    cam = punch(cam, tn, 0.12, 0.12)
    return frame_out(cam, items, N_POS, radius=24, storm=g, dbg={'style': 'neighbor', 'pose': pose, 'cam': cam})


BOARD_POS = _off(N_POS, r=-3.95, f=0.3)
BOARD_YAW = N_YAW + 6


def _s03_b3(g):
    tb = g - CUE['s03_b3']
    tp = g - CUE['s03_paid']
    pose = _neighbor_base(g, 'yell', yaw=N_YAW - 16)
    jab = snap(tb - 0.04, 0.12)
    stab = 0.5 + 0.5 * math.sin(2 * math.pi * 2.8 * tb)       # the stiff arm stabs at the board
    if jab > 0:
        pose = A.point_at(pose, 'l', yaw=lerp(0, -70 - 6 * stab, jab), pitch=lerp(0, -42 + 5 * stab, jab))
    pose['face'] = 'yell'
    pose['mouth'] = talk_mouth(g, 7.5)
    pose['bend'] = 3 * stab
    pose['head_yaw'] = 14.0
    pose['head_pitch'] = -2.0
    items = A.avatar_items('neighbor', pose) + _hat(pose)
    items += PM.prop('corkboard', pos=BOARD_POS, rot=(BOARD_YAW, 0, 0))
    mid = _off(N_POS, r=-2.4, y=3.7)
    cam = {'pos': _off(mid, f=-16.0, y=0.9), 'target': mid, 'fov': 58}
    cam['pos'] = lerp(cam['pos'], _off(cam['pos'], f=1.2), smooth(tb / 2.5))
    # zoom punch on the PAID ACTORS strip
    strip = _off(BOARD_POS, r=0.0, y=4.75)
    aim = _off(N_POS, r=-2.4, y=4.3)
    k = overshoot(tp / 0.13) if tp >= 0 else 0.0
    cam = {'pos': cam['pos'], 'target': lerp(cam['target'], aim, k),
           'fov': cam['fov'] * (1 - 0.14 * k)}
    cam = shake(cam, tp, amp=0.05, dur=0.2, freq=20)
    return frame_out(cam, items, N_POS, radius=24, storm=g, dbg={'style': 'neighbor', 'pose': pose, 'cam': cam,
                                                         'strip': strip})


def s03(t, g):
    if g < CUE['s03_b2']:
        return _s03_b1(g)
    if g < CUE['s03_b3']:
        return _s03_b2(g)
    return _s03_b3(g)


# ================================================================== S04: Grandma's loading screen
G_DOOR = TOWN['grandma_door']                    # (-23, 0.5, -10.6); her door: x -24.15..-21.85, y 0.5..6.3
G_POS = (-23.4, 0.0, -8.3)                        # on the front path, just below the stoop
G_CHEST = (-21.4, 0.5, -10.2)                     # on the porch, behind her to screen-right (raised 0.5)
DOOR_HINGE = (-24.15, 0.5, -11.47)
PIC_SCALE = 1.8
PIC_LAND = (-21.0, 0.03, -9.4)                   # where the tossed picture ends up lying (lawn, right of the stoop)
PINK = (250, 120, 160)


def _door_items(ang):
    """Grandma's front door, re-built so it can open (inward, ang deg) and SLAM.  A dark doorway plane sits just in
    front of the town's (static) door, so anything that walks through it is hidden like a real doorway."""
    out = [{'kind': 'box', 'size': (2.3, 5.8, 0.03), 'm': trans(-23.0, 3.4, -11.49), 'color': (34, 26, 40),
            'bevel': False, 'cast': False}]
    M = trans(*DOOR_HINGE) @ mat_trs((0, 0, 0), (ang, 0, 0))
    if ang < 80:
        out += [{'kind': 'box', 'size': (2.3, 5.8, 0.16), 'm': M @ trans(1.15, 2.9, 0.09), 'color': PINK, 'bevel': True},
                {'kind': 'box', 'size': (1.5, 1.2, 0.08), 'm': M @ trans(1.15, 4.18, 0.2), 'color': (255, 138, 184),
                 'bevel': False},
                {'kind': 'sphere', 'radius': 0.17, 'm': M @ trans(1.9, 2.61, 0.27), 'color': (250, 200, 70)}]
    return out


WALK_T0 = 0.28                                    # walk starts (s after s04_knees), mid-turn
WALK_T1 = CUE['s04_slam'] - 0.02 - CUE['s04_knees']   # ... and ends just through the doorway
WALK_Z1 = -12.6
DOOR_U = (10.4 - 8.3) / (12.6 - 8.3)              # the door swings open when she is ~1 unit from it
TOSS_T = 0.55
TOSS_H = 0.5
TOSS_OUT = 3.5                                    # extra sideways swing to the right (out of frame)
FLICK = (165, 40)                                 # the flick: arm swings out to her right
TOSS_REL = 0.04                                   # release (s after s04_knees)


def _release_m(hold):
    """World matrix of the held picture at the release instant (so the throw starts exactly from the hand)."""
    rp = {'pos': G_POS, 'yaw': 0.0, 'arm_r': lerp(hold, FLICK, snap(TOSS_REL, 0.10))}
    H = A.hand_matrix('grandma', rp, 'r')
    return np.array(P.held_m(H, (-8, 0, 0), (0.35, -1.0, 0.62)), dtype=float)


def _step_y(z):
    """Path (0) -> stoop (0.25, z -8.9..-9.8) -> porch (0.5), softened over 0.15 units."""
    return 0.25 * smooth((-8.85 - z) / 0.15) + 0.25 * smooth((-9.75 - z) / 0.15)


def _squeeze_arms(items, pose):
    """While she passes through the (narrow) doorway, slide her two arm blocks into her torso so nothing pokes
    through the wall beside the frame (her blocky arms are wider than the door)."""
    z = pose['pos'][2]
    k = smooth((-10.6 - z) / 0.7)
    if k <= 0:
        return items
    yaw = math.radians(pose.get('yaw', 0.0))
    xa = np.array((math.cos(yaw), 0.0, -math.sin(yaw)))
    fa = np.array((math.sin(yaw), 0.0, math.cos(yaw)))
    p0 = np.asarray(pose['pos'], float)
    out = list(items)
    for i in (6, 7):                               # avatar_items order: legs, boots, skirt, torso, arm_l, arm_r, ...
        it = out[i]
        M = np.asarray(it['m'], float)
        side = 1.0 if (M[:3, 3] - p0) @ xa > 0 else -1.0
        off = -side * 0.78 * k * xa + 0.06 * k * fa
        d = dict(it)
        d['m'] = trans(*off) @ M
        out[i] = d
    return out


def _doorway_mask():
    """Wall-coloured patches just in front of the facade around the doorway (only while Grandma walks through it):
    her blocky arms are wider than the door, so they would otherwise poke out of the wall beside the frame."""
    WALL = (184, 232, 198)
    WHITE = (250, 250, 246)
    z = -11.47
    out = []
    for x0, x1, y0, y1, c in ((-24.45, -24.15, 0.5, 6.7, WHITE), (-21.85, -21.55, 0.5, 6.7, WHITE),
                              (-24.45, -21.55, 6.3, 6.7, WHITE), (-25.4, -24.45, 0.5, 7.6, WALL),
                              (-21.55, -20.6, 0.5, 7.6, WALL), (-24.45, -21.55, 6.7, 7.6, WALL)):
        out.append({'kind': 'box', 'size': (x1 - x0, y1 - y0, 0.04), 'm': trans((x0 + x1) / 2, (y0 + y1) / 2, z),
                    'color': c, 'bevel': False, 'cast': False})
    return out


def _grandma(g):
    """-> (pose or None, picture items, door angle, extra fx items).  One continuous performance for S04."""
    to = g - CUE['s04_open']
    tl = g - CUE['s04_loading']
    tk = g - CUE['s04_knees']
    ts = g - CUE['s04_slam']
    pose = {'pos': G_POS, 'yaw': 0.0, 'face': 'stern', 'blink': blink_at(g, 3.3, 0.9), 'lift': breathe(g, 0.02)}
    hold = (155, 28)
    pic = []
    fx = []
    door = 0.0
    if to < -0.4:
        pose.update(yaw=6, head_yaw=14, head_pitch=10, look=(0.6, -0.3))
    elif to < 0:
        # reaches back and TAPS the chest lid with her knuckles (the tap lands on the open cue)
        k = smooth((to + 0.4) / 0.32)
        pose.update(yaw=0, roll=-6 * k, arm_r=(lerp(0, -50, k), lerp(0, 8, k)), head_yaw=30 * k,
                    head_pitch=10 + 2 * k, look=(0.8 * k, -0.5 * k))
        if to > -0.08:                            # tiny knock bounce
            pose['arm_r'] = (-50 + 6 * math.sin(math.pi * (to + 0.08) / 0.08), 8)
    elif tl < 0:
        # grab: lean over and pull the prize out
        k = smooth(to / 0.12)
        pose.update(yaw=0, roll=-6, arm_r=(-50 + 10 * k, 8 + 7 * k), head_yaw=30, head_pitch=12,
                    look=(0.8, -0.5))
    elif tk < 0:
        # the stiff raised arm, picture toward the camera; she stares at it, unimpressed
        k = snap(tl, 0.12)
        pose.update(yaw=0, roll=lerp(-6, 0, k), arm_r=lerp((-40, 15), hold, k),
                    head_yaw=lerp(30, 16, k), head_pitch=lerp(12, 12, k), look=(lerp(0.8, 0.75, k), lerp(-0.5, 0.25, k)))
        if g > CUE['s04_b2'] + 0.12:
            pose['face'] = 'bored'
    else:
        # flick it away over the shoulder, turn, march in (arms tucked to her sides)
        kt = snap(tk, 0.10)
        tt = clamp((tk - 0.16) / 0.24)            # turn toward the door
        pose.update(face='bored', head_yaw=16 * (1 - kt), look=(0.4 * (1 - kt), 0))
        if tk < 0.16:
            pose['arm_r'] = lerp(hold, FLICK, kt)
        else:
            ka = smooth((tk - 0.16) / 0.14)
            pose['arm_r'] = lerp(FLICK, (0, 0), ka)
            pose['arm_l'] = (0, 0)
        pose['yaw'] = lerp(0, 180, smooth(tt))
        tw = tk - WALK_T0
        if tw > 0:
            u = clamp(tw / (WALK_T1 - WALK_T0))
            z = lerp(G_POS[2], WALK_Z1, u)
            pose = A.walk(pose, tw, speed=2.2, amp=0.7)
            pose['arm_r'] = (0, 0)
            pose['arm_l'] = (0, 0)
            pose['pos'] = (lerp(G_POS[0], -23.0, u), _step_y(z), z)
    # --- the picture
    if tl >= 0 and tk < TOSS_REL:
        H = A.hand_matrix('grandma', pose, 'r')
        pic = PM.prop('loading_pic', m=P.held_m(H, (-8, 0, 0), (0.35, -1.0, 0.62)), scale=PIC_SCALE)
    elif tk >= TOSS_REL:
        u = (tk - TOSS_REL) / TOSS_T
        M0 = _release_m(hold)
        p0 = tuple(M0[:3, 3])
        if u < 1:
            # up and to the RIGHT, then down onto the lawn beside the stoop, spinning
            x = lerp(p0[0], PIC_LAND[0], ease_out(u)) + TOSS_OUT * math.sin(math.pi * min(1.0, 1.4 * u))
            z = lerp(p0[2], PIC_LAND[2], u)
            y = lerp(p0[1], PIC_LAND[1], u) + TOSS_H * math.sin(math.pi * u)
            us = u * u                                # starts exactly as it left her hand, spin builds up
            R = mat_trs((0, 0, 0), (-120 * us, -60 * us, -300 * us)) @ M0
            R[:3, 3] = (x, y, z)
            pic = PM.prop('loading_pic', m=R, scale=PIC_SCALE)
        else:
            tland = tk - TOSS_REL - TOSS_T
            hop = 0.22 * abs(math.sin(math.pi * clamp(tland / 0.18))) * (1 - clamp(tland / 0.18))
            tc = g - CUE['sfx_s04_clatter'] + 0.12     # the slam makes it jump; it clatters down
            hop += 0.35 * math.sin(math.pi * clamp(tc / 0.12)) if 0 <= tc < 0.12 else 0.0
            pitch = -90.0 + (6 * math.sin(math.pi * clamp(tc / 0.12)) if 0 <= tc < 0.12 else 0.0)
            pic = PM.prop('loading_pic', pos=(PIC_LAND[0], PIC_LAND[1] + hop, PIC_LAND[2] + 0.95),
                          rot=(-8 - 200 + 180, pitch, 0), scale=PIC_SCALE)
            if tland < 0.5:
                fx += P.puff((PIC_LAND[0], 0.4, PIC_LAND[2]), 1.6, tland)
    # --- the door: opens as she arrives, SLAMS on the cue
    t_open = CUE['s04_knees'] + WALK_T0 + (WALK_T1 - WALK_T0) * DOOR_U
    if g >= t_open:
        door = 95 * smooth((g - t_open) / 0.15)
    t_close = CUE['s04_slam'] - 0.21
    if g >= t_close:
        u = (g - t_close) / 0.21
        door = 95 * (1 - ease_in(u)) if u < 1 else -4 * math.exp(-ts * 10) * math.sin(ts * 40)
    if ts >= 0:
        fx += P.puff((-24.4, 0.9, -11.3), 2.0, ts) + P.puff((-21.6, 0.9, -11.3), 2.0, ts + 0.05)
        fx += P.puff((-23.0, 6.4, -11.4), 1.6, ts + 0.1)
    if pose['pos'][2] < -11.95 or ts >= -0.02:
        pose = None
    return pose, pic, door, fx


def _s04_items(g):
    pose, pic, door, fx = _grandma(g)
    to = g - CUE['s04_open']
    tl = g - CUE['s04_loading']
    items = _door_items(door) + pic + fx
    opn = 0.0 if to < 0 else overshoot(to / 0.2)
    items += PT.prop('chest_gold', pos=G_CHEST, rot=(-22, 0, 0), open=opn, glow=0.8, empty=tl >= -0.05)
    if 0 <= to < 0.6:
        items.append(P.glow(add(G_CHEST, (0, 1.4, 0)), 2.2 * (1 - to / 0.6), (255, 230, 150), strength=0.9, blend='add'))
        items += P.burst(add(G_CHEST, (0, 1.2, 0)), to, n=14, color=(255, 220, 120), speed=4.0)
    if pose is not None:
        items += _squeeze_arms(A.avatar_items('grandma', pose), pose)
        if pose['pos'][2] < -10.9:
            items += _doorway_mask()
    return items, pose


def _s04_b1(g):
    items, pose = _s04_items(g)
    tb = g - CUT['S04'][0]
    tl = g - CUE['s04_loading']
    # high three-quarter from the right (clear of the tree): bun below the caption band, face big,
    # chest + lid pop on the porch beside her; a slow push, a small settle on "loading"
    c0 = {'pos': (-17.0, 11.0, 1.7), 'target': (-22.0, 4.75, -8.3), 'fov': 42}
    c1 = {'pos': (-17.1, 11.0, 1.5), 'target': (-22.0, 4.75, -8.3), 'fov': 42}
    cam = lerp_cam(c0, c1, smooth(tb / 1.6))
    cam = shake(cam, g - CUE['s04_open'], amp=0.04, dur=0.15, freq=20)
    return frame_out(cam, items, G_POS, radius=22, dbg={'style': 'grandma', 'pose': pose, 'cam': cam})


def _s04_b2(g):
    items, pose = _s04_items(g)
    tb = g - CUE['s04_b2']
    tk = g - CUE['s04_knees']
    face = add(G_POS, (0.0, 4.3, 0.0))
    c0 = {'pos': add(face, (3.6, 1.4, 9.6)), 'target': add(face, (1.0, 0.95, 0)), 'fov': 41}
    c1 = {'pos': add(face, (3.4, 1.4, 8.6)), 'target': add(face, (0.95, 0.95, 0)), 'fov': 41}
    cam = lerp_cam(c0, c1, smooth(tb / 0.9))
    c2 = {'pos': (-20.4, 4.6, 2.9), 'target': (-21.9, 2.5, -11.0), 'fov': 44}
    cam = lerp_cam(cam, c2, smooth((tk - 0.3) / 0.9))
    cam = shake(cam, g - CUE['s04_slam'], amp=0.12, dur=0.3, freq=20)
    return frame_out(cam, items, G_POS, radius=22, dbg={'style': 'grandma', 'pose': pose, 'cam': cam})


def s04(t, g):
    if g < CUE['s04_b2']:
        return _s04_b1(g)
    return _s04_b2(g)


# ================================================================== S05: the chest mountain
PILE_C = world.PILE_C
PILE_R = 6.0
_TOP = PT.pile_top(seed=3, center=PILE_C, radius=PILE_R)
M_POS, M_YAW = _TOP['milo']
SEAT = (PILE_C[0] - 4.0, 2.9, PILE_C[2] + 3.6)          # Kevin's chest on the front slope of the pile
SEAT_S = 1.15
K_POS = (SEAT[0], SEAT[1] + 1.42 * SEAT_S - 0.05, SEAT[2])
K_YAW = -30.0


def _pile_items():
    return PT.chest_pile(seed=3, center=PILE_C, radius=PILE_R)


def _milo_pose(g, face):
    return {'pos': M_POS, 'yaw': M_YAW, 'face': face, 'arm_l': (20, 35), 'arm_r': (25, 30), 'head_pitch': 4,
            'blink': blink_at(g, 2.7, 0.2), 'lift': breathe(g, 0.03)}


def _loot():
    out = []
    for i, lp in enumerate(_TOP['loot'][:6]):
        out += PM.prop('bandage' if i % 2 else 'spoon', pos=lp, rot=(40 * i + 15, 0, 0), scale=1.6)
    # his pickaxe, dropped on the pile beside him
    out += PT.prop('pickaxe', pos=add(M_POS, (2.0, 1.6, 0.6)), rot=(20, 70, 80), scale=1.0)
    return out


def _kevin_pose(g, crunch=None):
    kp = {'pos': K_POS, 'yaw': K_YAW, 'rock': 'rock', 'chew': (g - CUT['S05'][0]) / 1.6,
          'blink': 0.0, 'head_yaw': -5.0}
    return kp


def _seat():
    return PT.prop('chest_wood', pos=SEAT, rot=(K_YAW + 6, 0, -3), scale=SEAT_S, open=0.0)


def _s05_b1(g):
    tb = g - CUT['S05'][0]
    face = 'dizzy' if g < CUE['s05_forty'] - 0.5 else 'bored'
    mp = _milo_pose(g, face)
    if face == 'dizzy':
        mp['head_yaw'] = 6 * math.sin(g * 2.2)
        mp['roll'] = 2.5 * math.sin(g * 2.2 + 1.0)
    hc = A.head_center('milo', mp)
    c0 = {'pos': add(hc, (0.15, 0.25, 6.4)), 'target': add(hc, (0, 0.25, 0)), 'fov': 40}
    c1 = {'pos': (PILE_C[0] + 0.7, 10.0, PILE_C[2] + 17.0), 'target': (PILE_C[0] + 0.8, 7.5, PILE_C[2]), 'fov': 38}
    u = smooth(tb / 4.0) * 0.85 + 0.15 * clamp(tb / 4.0)
    cam = lerp_cam(c0, c1, u)
    items = A.avatar_items('milo', mp) + _loot() + _seat() + C.turtle_items(_kevin_pose(g))
    ov = []
    tf = g - CUE['s05_forty']
    if tf >= 0:
        ov.append({'kind': 'counter', 'xy': (540, 1390), 't': tf, 'chests': 40000, 'tokens': 0,
                   'stamp_at': CUE['s05_zero'] - CUE['s05_forty']})
    cam = shake(cam, g - CUE['s05_zero'], amp=0.06, dur=0.2, freq=20)
    return frame_out(cam, items, PILE_C, radius=26, overlay=ov, pile=True,
                     dbg={'style': 'milo', 'pose': mp, 'cam': cam})


def _rock_bits(mouth, t, yaw, n=10, seed=77):
    """Chunky grey rock crumbs spraying out and down from Kevin's mouth (one RNG per bit, unconditional draws,
    ballistic arcs, gone by ~0.5 s).  Launched sideways / forward and DOWN so they never cross his eyes."""
    out = []
    if t < 0 or t > 0.55:
        return out
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for i in range(n):
        r = np.random.default_rng((seed, i))
        side, fwd, up, sz, shade, spin, rx, ry = r.random(8)
        lx = (side - 0.5) * 5.0                      # sideways speed (Kevin's local x)
        lz = 0.8 + 1.6 * fwd                         # forward (out of the mouth)
        vy = 0.2 + 1.0 * up
        p = (mouth[0] + (lx * cy + lz * sy) * t, mouth[1] - 0.05 + vy * t - 0.5 * 11.0 * t * t,
             mouth[2] + (-lx * sy + lz * cy) * t)
        s = 0.09 + 0.09 * sz
        col = (128, 128, 136) if shade < 0.5 else (92, 92, 100)
        M = mat_trs(p, (360 * rx + 900 * spin * t, 360 * ry + 700 * t, 0))
        out.append({'kind': 'box', 'size': (s, s * 0.8, s * 0.9), 'm': M, 'color': col, 'bevel': False,
                    'cast': False})
    return out


def _s05_b2(g):
    tb = g - CUE['s05_b2']
    tc = g - CUE['s05_crunch']
    mp = _milo_pose(g, 'bored')
    mp['head_pitch'] = 14
    mp['look'] = (-0.5, -0.6)
    kp = _kevin_pose(g)
    # slow blink, mid-shot
    bt = g - (CUE['s05_b2'] + 1.0)
    kp['blink'] = math.sin(math.pi * clamp(bt / 0.7)) if 0 <= bt <= 0.7 else 0.0
    fx = []
    if tc >= -0.25:
        # bigger chew: jaw opens wide just before, CRUNCH on the cue
        if tc < 0:
            kp['jaw'] = 0.9 * smooth((tc + 0.25) / 0.2)
            kp['chew'] = None
        else:
            kp['jaw'] = 0.9 * (1 - snap(tc, 0.07))
            kp['chew'] = None
            kp['squash'] = 1 - 0.06 * math.exp(-tc * 8) * math.cos(tc * 30)
            kp['rock'] = 'gravel'
            m = C.turtle_mouth(kp)
            fx += _rock_bits(m, tc, kp['yaw'])
            fx += P.puff(add(m, (0.55, -0.1, 0.1)), 0.45, tc + 0.2, color=(205, 205, 210))
    kh = C.turtle_head(kp)
    cam = {'pos': add(kh, (-3.0, 0.35, 5.0)), 'target': add(kh, (0.6, 0.9, 0)), 'fov': 56}
    cam['pos'] = lerp(cam['pos'], add(cam['pos'], (0, 0, -0.5)), smooth(tb / 2.8))
    cam = shake(cam, tc, amp=0.03, dur=0.15, freq=24)
    items = A.avatar_items('milo', mp) + _loot() + _seat() + C.turtle_items(kp) + fx
    return frame_out(cam, items, K_POS, radius=20, pile=True,
                     dbg={'style': 'milo', 'pose': mp, 'cam': cam, 'kevin': kp})


def s05(t, g):
    if g < CUE['s05_b2']:
        return _s05_b1(g)
    return _s05_b2(g)


SHOTS = {'S03': s03, 'S04': s04, 'S05': s05}
