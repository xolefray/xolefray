"""shots_b.py - ACT B, S05-S08: the flashback (Caleb swallowed by the fog), the family + Toby's red flashlight,
the sprint (cage drop, lamps dying, the mimics stepping out of the white) and Tessa.  Owner: ANIMATOR B.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  All cameras and placements are
module-level constants so the director can nudge a frame without re-running the animator.
"""
import json
import math
import os

import numpy as np

from timing import CUT, CUE, FPS
from world import look
import avatar as A
import props_fog as PF            # registers the fog props for held pose['prop_r']
import horror as HR
import set_harbor as H
import set_bridge as B
import cast
from engine import project

F = 1.0 / FPS

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audio', 'words.json')) as _f:
    _WORDS = json.load(_f)


def WORD(shot, word, n=1, end=False):
    """start (or end) time, global s, of the n-th occurrence of `word` in `shot` (narration alignment)."""
    k = 0
    for w in _WORDS:
        if w['shot'] == shot and w['w'].strip('.,?!—\'"').lower() == word.lower():
            k += 1
            if k == n:
                return float(w['e'] if end else w['s'])
    raise KeyError((shot, word, n))
HB = H.HARBOR
BR = B.BRIDGE

# Mouth-flap faces: the kit only opens the 'talk' mouth by an amount, so add two talking variants of the
# needed expressions (new keys only; nothing existing changes).
A._EXPR.setdefault('tessa_talk', ('calm', 'talk', 'soft_up'))       # tilt_smile eyes, talking mouth
A._EXPR.setdefault('yell_shut', ('yell', 'firm', 'up_high'))        # yell eyes, mouth closed between syllables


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


def snap(t, dur=4 * F, settle=0.3, amt=0.1):
    """0 before t=0 -> 1 over `dur` with overshoot `amt` that settles over `settle` s."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return (1 + amt) * (1 - (1 - u) ** 2)
    u = t - dur
    return 1.0 + amt * math.exp(-u / settle * 4.0) * math.cos(2 * math.pi * u / settle * 0.9)


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def sub(a, b):
    return tuple(float(x) - float(y) for x, y in zip(a, b))


def shake(cam, t, amp=0.15, dur=0.3, freq=22.0, seed=0.0):
    if t < 0 or t > dur:
        return cam
    k = (1 - t / dur) ** 2 * amp
    dx = k * math.sin(2 * math.pi * freq * t + seed)
    dy = k * math.sin(2 * math.pi * freq * 1.3 * t + 1.7 + seed)
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx, dy, 0))
    return c


def push(cam, k, frac):
    """move the camera toward its target by `frac` of the distance * k (slow push-ins)."""
    c = dict(cam)
    c['pos'] = lerp(cam['pos'], cam['target'], frac * k)
    return c


def blink_at(t, period=3.1, phase=0.0):
    u = (t + phase) % period
    if u < 0.16:
        return math.sin(math.pi * u / 0.16)
    return 0.0


def flap(t, rate=4.6, lo=0.1, hi=0.9, phase=0.0):
    v = 0.5 + 0.5 * math.sin(2 * math.pi * rate * t + phase) * math.cos(2 * math.pi * rate * 0.37 * t + 1.1)
    return lo + (hi - lo) * abs(v * 2 - 1) ** 0.7


def breathe(t, amp=0.025, rate=0.33, phase=0.0):
    return amp * math.sin(2 * math.pi * rate * t + phase)


def face_px(cam, style, pose):
    """(x, y of the head centre, head block height px) - same measure as tools/probe.face_px."""
    hc = A.head_center(style, pose)
    k = 0.6 * float(pose.get('scale', 1.0)) * float(cast.STYLES[style].get('scale') or 1.0)
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + k, hc[2]))
    b = project(cam, (hc[0], hc[1] - k, hc[2]))
    return round(c[0]), round(c[1]), round(abs(a[1] - b[1]))


def top_y(cam, style, pose):
    return round(project(cam, A.head_top(style, pose))[1])


def obj_px(cam, xyz, size):
    """(x, y, px) of an object of world size `size` centred at xyz."""
    c = project(cam, xyz)
    a = project(cam, (xyz[0], xyz[1] + size / 2, xyz[2]))
    b = project(cam, (xyz[0], xyz[1] - size / 2, xyz[2]))
    return round(c[0]), round(c[1]), round(abs(a[1] - b[1]))


def avatar(style, pose, t=None, drips=False):
    out = A.avatar_items(style, pose)
    if drips:
        out += HR.drips_items(style, pose, t or 0.0)
    return out


def frame(cam, items, lk, center, radius=30, dbg=None, **kw):
    fr = {'cam': cam, 'items': items, **look(lk, center=center, radius=radius, **kw), 'overlay': []}
    if dbg:
        fr['_dbg'] = dbg
    return fr


_PUFF = {}


def _puff_tex():
    if 'p' not in _PUFF:
        for it in H.fog_wall_items(100.0, 0.0):
            if it.get('tex_key') == ('harbor', 'puff'):
                _PUFF['p'] = (it['img'], it['tex_key'])
                break
    return _PUFF['p']


def fog_bank(z_edge, t, x0, x1, y0=0.0, y1=14.0, depth=26.0, alpha=0.55, seed=5, n=26):
    """camera-facing billboards of white fog filling z >= z_edge (an advancing bank seen from the side).
    Deterministic: one RNG per bank seeded from `seed`, every draw unconditional."""
    img, key = _puff_tex()
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        u, v, w, s, r, ph = rng.random(6)
        z = z_edge + 1.0 + depth * u
        x = x0 + (x1 - x0) * w
        y = y0 + (y1 - y0) * v
        size = 6.0 + 7.0 * s
        dz = 0.6 * math.sin(0.5 * t + 6.28 * ph)
        a = alpha * (0.6 + 0.4 * r) * smooth((z - z_edge) / 2.5)
        out.append({'kind': 'quad', 'size': size, 'img': img, 'tex_key': key, 'cast': False, 'alpha': a,
                    'billboard': True, 'pos': (x, y + 0.3 * math.sin(0.4 * t + 9 * ph), z - 2.0 + dz),
                    'roll': 360 * ph + 8 * t * (r - 0.5), 'decal': True})
    return out


# ================================================================== S05 FLASHBACK (look 'flashback')
# b1a  cut -> LEVER_END     Vance's right hand slams the steel lever down (CLUNK on lever_clunk)
# b1b  LEVER_END -> s05_b2  Caleb close-up on the lip, the leaf tilting up under him
# b2   s05_b2 -> end        wide: the leaf rising, Caleb small on the causeway ledge, the fog bank swallows him
CAM_S05_LEVER = {'pos': (11.2, 16.4, 2.2), 'target': (10.45, 17.2, -5.0), 'fov': 46}
VANCE_S05 = {'pos': (12.4, 13.9, -6.4), 'yaw': -90, 'face': 'flat_serious'}
# (k, bend, arm fwd, arm side) fitted offline so the fist sits on the red knob (tests/anim_b/fit_table.py)
LEVER_FIT = [(0.3, 32, 108, -6), (0.4, 28, 99, -6), (0.5, 20, 87, -6), (0.6, 16, 78, -6), (0.7, 13, 69, -6),
             (0.8, 11, 63, -6), (0.9, 10, 55, -6), (1.0, 10, 48, -6)]   # fist on the shaft under the knob
LEVER_CUT_DUR = 0.62                       # the cut-in lasts ~0.6 s from the shot's cut
CAM_S05_LIP = {'pos': (2.0, 6.2, 3.0), 'target': (0.0, 7.8, 18.0), 'fov': 34}
CALEB_LIP_D = 18.4
CAM_S05_WIDE = {'pos': (-27.0, 7.0, 16.5), 'target': (0.0, 7.6, 19.6), 'fov': 44}
CALEB_LEDGE = (0.0, 0.0, 22.6)
S05_LEAF0, S05_LEAF_RATE = 3.0, 9.0       # leaf angle at the clunk, degrees per second after it


LEVER_SCALE = 1.5                           # the kit lever is tiny next to an avatar fist: a 1.5x handle


def _lever_m(k):
    return B.lever_m(k)


def lever_grip_b(k):
    """where Vance's fist sits: on the (scaled) shaft just under the red knob."""
    p = _lever_m(k) @ np.array([0, 1.75 * LEVER_SCALE - 0.62, 0, 1.0])
    return tuple(float(v) for v in p[:3])


def lever_knob_b(k):
    p = _lever_m(k) @ np.array([0, 1.75 * LEVER_SCALE, 0, 1.0])
    return tuple(float(v) for v in p[:3])


def _lever_set(k):
    """the kit cab set (lever_items) minus its near side wall (z -2.25, it would sit between the lens and the
    lever) and minus its handle, which is rebuilt LEVER_SCALE times bigger so it reads next to the fist."""
    base = B.lever_items(k)[:-4]
    out = [i for i in base
           if not (i.get('size') == (6.0, 4.6, 0.3) and 'm' in i and abs(float(i['m'][2, 3]) + 2.25) < 0.01)]
    S = LEVER_SCALE
    M = _lever_m(k)
    T = lambda y: np.array([[1, 0, 0, 0], [0, 1, 0, y], [0, 0, 1, 0], [0, 0, 0, 1.0]])
    RX = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])
    piv = np.array([[1, 0, 0, B.LEVER_PIVOT[0]], [0, 1, 0, B.LEVER_PIVOT[1]], [0, 0, 1, B.LEVER_PIVOT[2]],
                    [0, 0, 0, 1.0]])
    out.append({'kind': 'cyl', 'radius': 0.34 * S, 'height': 0.5 * S, 'segments': 16, 'm': piv @ RX,
                'color': B.STEEL_L})
    out.append({'kind': 'box', 'size': (0.26 * S, 1.7 * S, 0.26 * S), 'm': M @ T(0.85 * S), 'color': B.STEEL_L,
                'bevel': True})
    out.append({'kind': 'rcyl', 'radius': 0.2 * S * 1.15, 'height': 0.75 * S, 'round': 0.1, 'segments': 16,
                'm': M @ T(1.75 * S) @ RX, 'color': (200, 30, 26)})
    out.append({'kind': 'box', 'size': (0.36 * S, 0.16 * S, 0.36 * S), 'm': M @ T(0.12 * S), 'color': B.SAFETY_Y,
                'bevel': True})
    return out


def _vance_lever_pose(k):
    k = clamp(k, 0.3, 1.0)
    for (k0, b0, f0, s0), (k1, b1, f1, s1) in zip(LEVER_FIT, LEVER_FIT[1:]):
        if k <= k1 + 1e-9:
            u = (k - k0) / (k1 - k0)
            return dict(VANCE_S05, bend=lerp(b0, b1, u), arm_r=(lerp(f0, f1, u), lerp(s0, s1, u)))
    return dict(VANCE_S05, bend=10, arm_r=(48, -6))


def s05_leaf(g):
    return S05_LEAF0 + S05_LEAF_RATE * max(0.0, g - CUE['lever_clunk'])


def _s05_lever(g):
    tc = g - CUE['lever_clunk']
    if tc < 0:                              # the pull: accelerating down into the clunk
        u = clamp((g - CUT['S05'][0]) / (CUE['lever_clunk'] - CUT['S05'][0]))
        k = 0.38 + 0.62 * u * u
    else:                                   # slammed home, a small recoil and settle
        k = 1.0 - 0.06 * math.exp(-tc * 9) * abs(math.sin(tc * 26))
    p = _vance_lever_pose(k)
    cam = shake(CAM_S05_LEVER, tc, amp=0.06, dur=0.3, freq=18)
    items = _lever_set(k) + avatar('vance_keeper', p)
    knob = lever_knob_b(k)
    return frame(cam, items, 'flashback', (10.5, 13.9, -5.0), radius=10,
                 dbg={'knob': obj_px(cam, knob, 0.75), 'fist': obj_px(cam, tuple(A.hand_matrix('vance_keeper', p, 'r')[:3, 3]), 1.0)})


def _s05_bridge_ctx(cam, a, t):
    return (B.bridge_items(a, t, cam=cam) + B.tower_items(t, cam=cam)
            + H.causeway_items(20, 64, t=t, cam=cam) + H.water_items(cam, t))


def _s05_caleb(g):
    t = g - CUT['S05'][0]
    tl = g - (CUT['S05'][0] + LEVER_CUT_DUR)
    a = s05_leaf(g)
    sway = math.sin(tl * 5.0) * math.exp(-tl * 1.2)
    p = {'pos': B.deck_point(a, 0.0, CALEB_LIP_D), 'yaw': 180, 'face': 'dread', 'sweat': 2,
         'arm_l': (28 + 10 * sway, 26), 'arm_r': (34 - 10 * sway, 22), 'roll': 3 * sway, 'bend': -4,
         'head_pitch': 6, 'look': (0.0, -0.3), 'blink': blink_at(tl, 2.9, 2.2)}
    rise = p['pos'][1] - B.deck_point(s05_leaf(CUT['S05'][0] + LEVER_CUT_DUR), 0.0, CALEB_LIP_D)[1]
    cam = push(CAM_S05_LIP, smooth(tl / 1.0), 0.06)
    cam = dict(cam, pos=add(cam['pos'], (0, 0.8 * rise, 0)), target=add(cam['target'], (0, rise, 0)),
               roll=-0.6 * (a - s05_leaf(CUT['S05'][0] + LEVER_CUT_DUR)))      # dutch tilt grows with the leaf
    items = _s05_bridge_ctx(cam, a, t) + H.fog_wall_items(40.0, t) + avatar('caleb', p)
    return frame(cam, items, 'flashback', p['pos'], radius=20,
                 dbg={'caleb': face_px(cam, 'caleb', p), 'caleb_top': (0, top_y(cam, 'caleb', p))})


def _s05_wide(g):
    t = g - CUT['S05'][0]
    tb = g - CUE['s05_b2']
    a = s05_leaf(g)
    gone = CUE['fog_swallow'] + 0.5
    # fog bank edge: from beyond the ledge, rolling over Caleb (z 22.6) - fully gone by `gone`
    k = smooth((g - CUE['s05_b2']) / (gone - CUE['s05_b2']))
    z_edge = lerp(34.0, 17.0, k)
    p = {'pos': CALEB_LEDGE, 'yaw': 180, 'face': 'dread', 'arm_l': (6, 6), 'arm_r': (6, 6), 'head_pitch': -4}
    cam = push(CAM_S05_WIDE, smooth(tb / 1.3), 0.05)
    fogk = lerp(1.0, 1.5, k)
    items = (_s05_bridge_ctx(cam, a, t) + H.fog_wall_items(z_edge + 4.0, t)
             + fog_bank(z_edge, t, -9.0, 6.0, -2.0, 15.0, depth=22, alpha=0.62 * (0.4 + 0.6 * k), seed=55)
             + H.haze_items(cam, t, 0.8 + 1.0 * k) + avatar('caleb', p))
    return frame(cam, items, 'flashback', (0, 0, 16), radius=30, fog_k=fogk,
                 dbg={'caleb': face_px(cam, 'caleb', p), 'lip': obj_px(cam, B.bridge_lip(a), 2.0),
                      'fog_edge_minus_feet': (z_edge, CALEB_LEDGE[2])})


def s05(t, g):
    if g < CUT['S05'][0] + LEVER_CUT_DUR:
        return _s05_lever(g)
    if g < CUE['s05_b2']:
        return _s05_caleb(g)
    return _s05_wide(g)


# ================================================================== S06 FAMILY (overcast)
# b1   cut -> s06_b2        family portrait in front of the blue door (slow push, heartbeat micro-pulse)
# b2a  s06_b2 -> flash_on   Toby behind the yellow chain, red flashlight glowing (slow push)
# b2b  flash_on -> end      hard cut closer: Toby's face + the red flashlight big (click: beam flares)
CAM_S06_FAMILY = {'pos': (-20.05, 4.4, -45.0), 'target': (-19.95, 4.6, -59.0), 'fov': 44}
FAMILY_POS = [(-21.75, 0.0, -59.3), (-18.45, 0.0, -59.1), (-20.1, 0.0, -57.6)]     # mom, eli, toby (closer in)
MOM_S06 = {'pos': FAMILY_POS[0], 'yaw': 14, 'face': 'soft_smile'}
ELI_S06 = {'pos': FAMILY_POS[1], 'yaw': -12, 'face': 'soft_smile'}
TOBY_S06 = {'pos': FAMILY_POS[2], 'yaw': 0, 'face': 'happy'}
CAM_S06_BARRIER = {'pos': (-0.9, 2.6, -12.5), 'target': (-1.5, 3.4, -23.0), 'fov': 38}
CAM_S06_CLOSE = {'pos': (-0.2, 2.3, -15.6), 'target': (-1.08, 3.62, -23.0), 'fov': 40}
TOBY_S06B = {'pos': BR['toby_wait'], 'yaw': 0, 'face': 'hopeful'}
FLASH_HELD = {'name': 'red_flashlight', 'rot': (0, 0, 180), 'on': 1, 'beam': 0.35}


def _heart(g):
    """soft double-thump envelope at 76 bpm from the heartbeat cue."""
    u = (g - CUE['heartbeat']) % (60.0 / 76.0)
    return math.exp(-u * 18) + 0.6 * math.exp(-max(0.0, u - 0.22) * 18) * (u > 0.22)


def _s06_family(g):
    t = g - CUT['S06'][0]
    tb = g - CUT['S06'][0]
    mom = dict(MOM_S06, arm_r=(22, -24), arm_l=(4, 4), lift=breathe(t, 0.02, 0.3),
               blink=blink_at(t, 3.3, 0.4), head_roll=-4)
    eli = dict(ELI_S06, arm_l=(18, -20), arm_r=(4, 4), lift=breathe(t, 0.02, 0.3, 1.3),
               blink=blink_at(t, 2.7, 1.6), head_pitch=4)
    toby = dict(TOBY_S06, arm_r=(10, 6), arm_l=(10, 6), lift=breathe(t, 0.015, 0.4, 2.1),
                blink=blink_at(t, 3.0, 2.4), head_pitch=-6, prop_r=dict(FLASH_HELD, rot=(0, 90, 0), on=0, beam=0))
    cam = push(CAM_S06_FAMILY, smooth(tb / 2.6), 0.07)
    c = dict(cam)
    c['fov'] = cam['fov'] * (1 - 0.006 * _heart(g))
    items = (B.plaza_items(t, cam=c) + avatar('mom', mom) + avatar('eli', eli) + avatar('toby', toby))
    return frame(c, items, 'overcast', TOBY_S06['pos'], radius=16,
                 dbg={'mom': face_px(c, 'mom', mom), 'eli': face_px(c, 'eli', eli), 'toby': face_px(c, 'toby', toby),
                      'mom_top': (0, top_y(c, 'mom', mom))})


def _toby_b(t, beam, arm_up=0.0):
    return dict(TOBY_S06B, arm_r=(58 + 16 * arm_up, 8), arm_l=(6, 4), head_pitch=-2,
                lift=breathe(t, 0.012, 0.45), blink=blink_at(t, 2.6, 0.9), look=(0.0, 0.1),
                prop_r=dict(FLASH_HELD, beam=beam))


def _flash_dbg(cam, p):
    m = A.hand_matrix('toby', p, 'r')
    return obj_px(cam, tuple(m[:3, 3]), 0.86 * 0.68 * 1.0)


def _s06_barrier(g):
    t = g - CUT['S06'][0]
    tb = g - CUE['s06_b2']
    p = _toby_b(t, 0.4)
    cam = push(CAM_S06_BARRIER, smooth(tb / 2.4), 0.16)
    items = B.plaza_items(t, cam=cam) + B.bridge_items(0.0, t, cam=cam) + avatar('toby', p)
    return frame(cam, items, 'overcast', p['pos'], radius=14,
                 dbg={'toby': face_px(cam, 'toby', p), 'flashlight': _flash_dbg(cam, p),
                      'toby_top': (0, top_y(cam, 'toby', p))})


def _s06_close(g):
    t = g - CUT['S06'][0]
    tc = g - CUE['flash_on']
    beam = 0.35 + 0.45 * math.exp(-max(0.0, tc) * 2.5) * smooth(tc / (2 * F)) + 0.15 * smooth(tc / 0.2)
    up = snap(tc, 4 * F, 0.3, 0.12)
    p = _toby_b(t, min(1.0, beam), up)
    p['face'] = 'hopeful'
    cam = push(CAM_S06_CLOSE, smooth(tc / 1.9), 0.10)
    items = B.plaza_items(t, cam=cam) + avatar('toby', p)
    return frame(cam, items, 'overcast', p['pos'], radius=12,
                 dbg={'toby': face_px(cam, 'toby', p), 'flashlight': _flash_dbg(cam, p),
                      'toby_top': (0, top_y(cam, 'toby', p))})


def s06(t, g):
    if g < CUE['s06_b2']:
        return _s06_family(g)
    if g < CUE['flash_on']:
        return _s06_barrier(g)
    return _s06_close(g)


# ================================================================== S07 THE SPRINT (overcast)
# b1  cut -> s07_b2   Marcus throws the cage down (hits the deck on cage_drop), both spin and sprint at the lens;
#                     the camera backs away down the pier; behind them lamps die on lamp1..lamp4
# b2  s07_b2 -> end   telephoto wide on the fog wall: four mimics step out of the white (clear on 'mimics');
#                     the lamps between them and the lens die on lamp5..lamp8
S07_RUN_SPEED = 13.0
S07_FOG_B1 = 424.0
ELI_S07 = {'pos': HB['trap_spot'], 'yaw': 128, 'face': 'panic'}
MARCUS_S07 = {'pos': (2.0, 0.0, 406.4), 'yaw': 215, 'face': 'panic_furrow'}
CAM_S07_B1_Z0 = 389.0
CAGE_DROP_S07 = (2.3, 0.0, 404.9)            # at Marcus's feet (HARBOR['cage_drop'] lands too low in frame)
S07_LAMP_Z = {'lamp1': 412, 'lamp2': 404, 'lamp3': 396, 'lamp4': 388,
              'lamp5': 380, 'lamp6': 372, 'lamp7': 364, 'lamp8': 356}
CAM_S07_B2 = {'pos': (-0.4, 4.3, 354.0), 'target': (-0.4, 4.1, 388.0), 'fov': 30}
S07_FOG_B2 = 388.0
MIMICS_S07 = [('halvorsen', (-2.85, 0.0), 0.0, 0.10, 45), ('baker1', (-0.95, 0.0), 1.2, 0.55, 45),
              ('tessa', (0.95, 0.0), 0.3, 0.30, 45), ('baker2', (2.85, 0.0), 1.6, 0.80, -45)]   # style, x, dz, phase, tilt   # style, (x,_), dz, phase


def _lamps_state(g):
    dead, snaps = None, []
    for i in range(1, 9):
        c = CUE['lamp%d' % i]
        if g >= c:
            z = S07_LAMP_Z['lamp%d' % i]
            dead = z if dead is None else min(dead, z)
            if g - c < 0.8:
                snaps.append((z, g - c))
    return dead, snaps


def _run_dist(g):
    """distance run since the start (ease-in over 0.25 s), units."""
    u = g - (CUE['cage_drop'] + 0.08)
    if u <= 0:
        return 0.0
    tau = 0.18
    return S07_RUN_SPEED * (u - tau * (1 - math.exp(-u / tau)))


def _cage_items(g, mar):
    """the crab cage: held at chest, thrown down so it slams the deck on cage_drop, a little bounce."""
    rel = CUE['cage_drop'] - 0.28
    hl = A.hand_matrix('marcus', mar, 'l')[:3, 3]
    hr = A.hand_matrix('marcus', mar, 'r')[:3, 3]
    held = tuple(((hl + hr) / 2 - np.array([0.0, 0.75, 0.0])).tolist())
    dst = CAGE_DROP_S07
    if g < rel:
        return PF.prop('crab_cage', pos=held, rot=(mar['yaw'], 0, 0)), held
    tc = g - CUE['cage_drop']
    if tc < 0:
        u = (g - rel) / 0.28
        y0 = held[1]
        y = max(0.0, y0 * (1 - u) - 4.9 * (g - rel) * (0.28 - (g - rel)))
        pos = (lerp(held[0], dst[0], u), y, lerp(held[2], dst[2], u))
        rot = (lerp(MARCUS_S07['yaw'], 200, u), 14 * u, -8 * u)
    else:
        hop = 0.22 * abs(math.sin(min(tc, 0.3) / 0.3 * math.pi)) * (tc < 0.3)
        pos = (dst[0], hop, dst[2])
        rot = (200, 14 * math.exp(-tc * 10) * math.cos(tc * 30), -8 * math.exp(-tc * 8))
    return PF.prop('crab_cage', pos=pos, rot=rot), pos


def _s07_boys(g):
    tc = g - CUE['cage_drop']
    spin = overshoot(tc / 0.16) if tc > 0 else 0.0
    d = _run_dist(g)
    rt = max(0.0, g - (CUE['cage_drop'] + 0.08))
    ez = HB['trap_spot'][2] - d
    mz = MARCUS_S07['pos'][2] - d * 1.02
    ex = lerp(HB['trap_spot'][0], -1.3, smooth(d / 6))
    mx = lerp(MARCUS_S07['pos'][0], 1.3, smooth(d / 6))
    eli = {'pos': (ex, 0.0, ez), 'yaw': lerp(ELI_S07['yaw'], 180, spin), 'face': 'panic', 'sweat': 1,
           'blink': blink_at(g, 2.4, 0.3)}
    mar = {'pos': (mx, 0.0, mz), 'yaw': lerp(MARCUS_S07['yaw'], 180, spin), 'face': 'panic', 'sweat': 1,
           'blink': blink_at(g, 2.8, 1.1)}
    if rt > 0:
        k = smooth(rt / 0.12)
        eli = HR.run_pose(eli, rt, speed=1.25) if k >= 1 else _blend_run(eli, rt, k)
        mar = HR.run_pose(mar, rt + 0.21, speed=1.25) if k >= 1 else _blend_run(mar, rt + 0.21, k)
    else:
        rel = CUE['cage_drop'] - 0.28
        th = clamp((g - rel) / (4 * F))
        mar['arm_l'] = (lerp(78, 18, th), lerp(-10, 8, th))
        mar['arm_r'] = (lerp(78, 18, th), lerp(-10, 8, th))
        mar['bend'] = lerp(4, 16, th)
        eli['arm_l'] = (14, 10)
        eli['arm_r'] = (14, 10)
        eli['head_yaw'] = 18 * (1 - spin)
    return eli, mar


def _blend_run(p, rt, k):
    r = HR.run_pose(p, rt, speed=1.25)
    out = dict(r)
    for key in ('leg_l', 'leg_r', 'arm_l', 'arm_r'):
        out[key] = lerp((0, 0), r[key], k)
    out['bend'] = 10 * k
    return out


def _s07_b1(g):
    t = g - CUT['S07'][0]
    eli, mar = _s07_boys(g)
    cage, cpos = _cage_items(g, mar)
    d = _run_dist(g)
    bz = (eli['pos'][2] + mar['pos'][2]) / 2
    cz = CAM_S07_B1_Z0 - 0.93 * d
    cam = {'pos': (0.0, 9.0, cz), 'target': (0.3, 3.3, bz + 2.0), 'fov': 40}
    cam = shake(cam, g - CUE['cage_drop'], amp=0.07, dur=0.25)
    dead, snaps = _lamps_state(g)
    for i in range(1, 5):
        cam = shake(cam, g - CUE['lamp%d' % i], amp=0.03, dur=0.15, seed=i)
    items = (H.causeway_items(cz - 6, 420, lamps_dead_from=dead, t=t, cam=cam) + H.water_items(cam, t)
             + H.fog_wall_items(S07_FOG_B1 - 6 * smooth(t / 3.0), t) + H.haze_items(cam, t, 0.8) + H.cages_items(t)
             + avatar('eli', eli) + avatar('marcus', mar) + cage)
    for z, ts in snaps:
        items += H.lamp_snap_items(z, ts)
    return frame(cam, items, 'overcast', (0, 0, bz), radius=22,
                 dbg={'eli': face_px(cam, 'eli', eli), 'marcus': face_px(cam, 'marcus', mar),
                      'cage': obj_px(cam, add(cpos, (0, 0.5, 0)), 1.0), 'dead_from': (dead or 0, 0)})


def _mimic_poses(g):
    tb = g - CUE['s07_b2']
    out = []
    for i, (st, (x, _), dz, ph, tilt) in enumerate(MIMICS_S07):
        z = S07_FOG_B2 + 1.3 + dz - HR.MIMIC_SPEED * tb
        p = HR.mimic_pose({'pos': (x, 0.0, z), 'yaw': 180 + (4 - 2.5 * i)}, tb + 1.7 * ph, phase=ph,
                          tilt=tilt)
        out.append((st, p))
    return out


def s07_fog_b2(g):
    """the fog front recedes a little as the figures step out: ghosts at the cut, clear on 'mimics'."""
    k = smooth((g - CUE['s07_b2']) / (CUE['mimics'] - CUE['s07_b2']))
    return S07_FOG_B2 + 3.4 * k + 0.3 * smooth((g - CUE['mimics']) / 1.0)


def _s07_b2(g):
    t = g - CUT['S07'][0]
    tb = g - CUE['s07_b2']
    cam = push(CAM_S07_B2, smooth(tb / 1.4), 0.05)
    dead, snaps = _lamps_state(g)
    fz = s07_fog_b2(g)
    items = (H.causeway_items(352, 400, lamps_dead_from=dead, t=t, cam=cam) + H.water_items(cam, t)
             + H.fog_wall_items(fz, t) + H.haze_items(cam, t, 0.3))
    dbg = {}
    for st, p in _mimic_poses(g):
        items += avatar(st, p, t, drips=True)
        dbg[st] = face_px(cam, st, p)
    dbg['fog_minus_feet0'] = (fz - _mimic_poses(g)[0][1]['pos'][2], 0)
    for z, ts in snaps:
        items += H.lamp_snap_items(z, ts)
    return frame(cam, items, 'overcast', (0, 0, 388), radius=22, dbg=dbg)


def s07(t, g):
    if g < CUE['s07_b2']:
        return _s07_b1(g)
    return _s07_b2(g)


# ================================================================== S08 TESSA (overcast)
# b1a cut -> portrait2       Mrs Halvorsen portrait (tilt_smile)            [portrait1 hit]
# b1b portrait2 -> tessa     the Baker twins side by side (blank_stare)
# b1c tessa -> s08_b2        hold on TESSA (yellow raincoat, scarf, gentle smile, head 45), slow push
# b2a s08_b2 -> skid         Tessa close-up, mouth flap on "Marcus...", tiny slow push
# b2b skid -> S08_COLD       Marcus skids to a stop, 'gasp', his head starting to turn back (the rule!)
# b2c S08_COLD -> yank       Tessa tighter: "I'm so cold." mouth flap
# b3a yank -> S08_REV        Eli snaps into frame, grabs Marcus's arm, yanks: "That's not Tessa!" (yell flap)
# b3b S08_REV -> end         reverse: Marcus 'panic_furrow' yanked round, Eli's grip on his arm
S08_BOYS_Z = 328.6
S08_FOG = 345.0
S08_DEAD = 332                              # lamps behind the boys (z >= 332) are dead, ahead still lit
TESSA_S08 = (0.4, 0.0, 338.6)
HALV_S08 = (-2.2, 0.0, 341.6)
BAKER1_S08 = (1.15, 0.0, 342.4)
BAKER2_S08 = (2.55, 0.0, 342.4)
CAM_S08_HALV_D = (0.25, 0.35, -10.5)        # camera offset from the head centre (toward town)
CAM_S08_BAKERS = {'pos': (1.95, 5.2, 328.4), 'target': (1.95, 5.1, 342.4), 'fov': 30}
CAM_S08_TESSA_D = (0.45, 0.4, -16.0)
CAM_S08_TCU_D = (0.25, 0.1, -10.8)
CAM_S08_COLD_D = (0.2, 0.05, -7.6)
MARCUS_S08 = (1.3, 0.0, S08_BOYS_Z)
CAM_S08_SKID = {'pos': (-1.4, 4.3, 316.8), 'target': (0.46, 4.9, 329.0), 'fov': 34}
CAM_S08_YANK = {'pos': (0.3, 4.6, 315.2), 'target': (0.0, 5.0, 328.6), 'fov': 38}
CAM_S08_REV = {'pos': (1.0, 4.9, 320.4), 'target': (-0.05, 5.05, 328.3), 'fov': 38}


def _cold_cue():
    """the cut back to Tessa for "I'm so cold" (never less than 0.6 s after the skid cut)."""
    return max(WORD('S08', "I'm"), CUE['skid'] + 0.6)


def _head_cam(style, p, off, fov=30, tgt_dy=0.55):
    hc = A.head_center(style, p)
    return {'pos': add(hc, off), 'target': add(hc, (0, tgt_dy, 0)), 'fov': fov}


def _still_mimic(base, g, ph, tilt=45):
    p = HR.mimic_pose(base, g, phase=ph, tilt=tilt)
    p.update(leg_l=(0, 2), leg_r=(0, 2), roll=0.0, lift=0.0)
    return p


def _s08_env(cam, t, extra_mimics=True, skip=()):
    items = (H.causeway_items(cam['pos'][2] - 4, S08_FOG + 6, lamps_dead_from=S08_DEAD, t=t, cam=cam)
             + H.water_items(cam, t) + H.fog_wall_items(S08_FOG, t) + H.haze_items(cam, t, 0.6))
    return items


def _tessa_pose(g, talk=0.0):
    p = _still_mimic({'pos': TESSA_S08, 'yaw': 180}, g, 0.3, 45)
    p['head_pitch'] = 6
    if talk > 0:
        p['face'] = 'tessa_talk'
        p['mouth'] = talk
    return p


def _background_mimics(g, skip=()):
    out = []
    for st, pos, ph, tilt in (('halvorsen', HALV_S08, 0.1, 45), ('baker1', BAKER1_S08, 0.55, -45),
                              ('baker2', BAKER2_S08, 0.8, -45)):
        if st in skip:
            continue
        out.append((st, _still_mimic({'pos': pos, 'yaw': 180}, g, ph, tilt)))
    return out


def _s08_portrait(g, who):
    t = g - CUT['S08'][0]
    mims = _background_mimics(g)
    if who == 'halvorsen':
        tl = g - CUT['S08'][0]
        p = dict(mims[0][1])
        cam = _head_cam('halvorsen', p, CAM_S08_HALV_D, fov=30)
        subj = [('halvorsen', p)]
    else:
        tl = g - CUE['portrait2']
        cam = dict(CAM_S08_BAKERS)
        subj = [mims[1], mims[2]]
    cam = push(cam, smooth(tl / 0.7), 0.05)
    c = dict(cam)
    c['fov'] = cam['fov'] * (1.0 + 0.10 * math.exp(-tl * 14))          # the hit: punch in
    items = _s08_env(c, t)
    dbg = {}
    for st, p in mims:                       # (Tessa is left out: she would stand between lens and subject)
        items += avatar(st, p, t, drips=True)
    for st, p in subj:
        dbg[st] = face_px(c, st, p)
        dbg[st + '_top'] = (0, top_y(c, st, p))
    return frame(c, items, 'overcast', subj[0][1]['pos'], radius=16, dbg=dbg)


def _s08_tessa(g, mode):
    t = g - CUT['S08'][0]
    if mode == 'hold':
        tl = g - CUE['tessa']
        p = _tessa_pose(g)
        cam = _head_cam('tessa', p, CAM_S08_TESSA_D, fov=30)
        cam = push(cam, smooth(tl / 2.1), 0.12)
    elif mode == 'cu':
        tl = g - CUE['s08_b2']
        talk = flap(tl, 4.0, 0.15, 0.75) if g < WORD('S08', 'Marcus', 1, end=True) else 0.0
        p = _tessa_pose(g, talk)
        cam = _head_cam('tessa', p, CAM_S08_TCU_D, fov=30, tgt_dy=0.45)
        cam = push(cam, tl / 1.2, 0.04)
    else:
        tl = g - _cold_cue()
        c0 = _cold_cue()
        talk = flap(tl, 4.2, 0.15, 0.8) if g < WORD('S08', 'cold', end=True) else 0.0
        p = _tessa_pose(g, talk)
        cam = _head_cam('tessa', p, CAM_S08_COLD_D, fov=30, tgt_dy=0.38)
        cam = push(cam, tl / (CUE['yank'] - c0), 0.05)
    items = _s08_env(cam, t)
    for st, q in _background_mimics(g):
        items += avatar(st, q, t, drips=True)
    items += avatar('tessa', p, t, drips=True)
    return frame(cam, items, 'overcast', TESSA_S08, radius=16,
                 dbg={'tessa': face_px(cam, 'tessa', p), 'tessa_top': (0, top_y(cam, 'tessa', p))})


def _marcus_skid(g):
    ts = g - CUE['skid']
    k = smooth(0.35 + ts / 0.18)
    slide = 1.4 * (1 - math.exp(-max(0.0, ts) * 7))
    p = A.skid({'pos': (MARCUS_S08[0], 0.0, S08_BOYS_Z + 1.4 - slide), 'yaw': 180, 'face': 'gasp', 'sweat': 2},
               k * (1 - 0.6 * smooth((ts - 0.3) / 0.2)))
    p['head_yaw'] = -38 * smooth((ts - 0.25) / 0.35)          # his head starts turning back toward her voice
    p['look'] = (-0.6 * smooth((ts - 0.25) / 0.35), 0.0)
    p['blink'] = 0.0
    return p


def _s08_skid(g):
    t = g - CUT['S08'][0]
    ts = g - CUE['skid']
    p = _marcus_skid(g)
    cam = shake(CAM_S08_SKID, ts, amp=0.08, dur=0.3)
    cam = push(cam, smooth(ts / 0.6), 0.05)
    items = _s08_env(cam, t)
    q = _tessa_pose(g, flap(ts, 4.0, 0.1, 0.7) if g < WORD('S08', 'me', end=True) else 0.0)
    for st, r in _background_mimics(g):
        items += avatar(st, r, t, drips=True)
    items += avatar('tessa', q, t, drips=True) + avatar('marcus', p)
    return frame(cam, items, 'overcast', p['pos'], radius=16,
                 dbg={'marcus': face_px(cam, 'marcus', p), 'tessa_bg': face_px(cam, 'tessa', q),
                      'marcus_top': (0, top_y(cam, 'marcus', p))})


def _yank_poses(g):
    ty = g - CUE['yank']
    s = snap(ty, 4 * F, 0.3, 0.1)
    pull = smooth((ty - 0.14) / 0.25)
    ex = lerp(-4.8, -0.95, s)
    eli = {'pos': (ex, 0.0, S08_BOYS_Z - 0.4), 'yaw': 112 - 12 * pull, 'face': 'yell', 'sweat': 2,
           'arm_r': (lerp(60, 84, s) - 22 * pull, -6), 'arm_l': (-30 * pull, 10),
           'bend': 10 - 18 * pull, 'head_yaw': 40, 'roll': -4 * pull}
    tt = g - CUE['yank']
    if g < WORD('S08', 'Tessa', 2, end=True):
        m = flap(tt, 4.6, 0.0, 1.0)
        eli['face'] = 'yell' if m > 0.35 else 'yell_shut'
    mar = {'pos': (1.3 - 0.35 * pull, 0.0, S08_BOYS_Z), 'yaw': 180 + 25 * pull, 'face': 'horrified',
           'sweat': 2, 'arm_r': (40 * s + 10 * pull, 24 * s), 'arm_l': (10, 8), 'roll': -9 * pull,
           'bend': -6 * s + 8 * pull, 'head_yaw': -38 * (1 - s) - 10 * s, 'blink': 0.0}
    return eli, mar


def _s08_yank(g):
    t = g - CUT['S08'][0]
    ty = g - CUE['yank']
    eli, mar = _yank_poses(g)
    cam = shake(CAM_S08_YANK, ty - 0.12, amp=0.12, dur=0.3)
    items = _s08_env(cam, t) + avatar('eli', eli) + avatar('marcus', mar)
    q = _tessa_pose(g)
    items += avatar('tessa', q, t, drips=True)
    return frame(cam, items, 'overcast', (0.4, 0, S08_BOYS_Z), radius=16,
                 dbg={'eli': face_px(cam, 'eli', eli), 'marcus': face_px(cam, 'marcus', mar),
                      'eli_top': (0, top_y(cam, 'eli', eli))})


S08_REV_AT = 0.66                           # seconds after 'yank' for the reverse


def _s08_rev(g):
    t = g - CUT['S08'][0]
    tr = g - (CUE['yank'] + S08_REV_AT)
    eli, mar = _yank_poses(g)
    lurch = smooth(tr / 0.3)
    mar = dict(mar, yaw=205 + 12 * lurch, bend=8 + 6 * lurch, roll=0, head_yaw=-18,
               pos=(1.3 - 0.35 - 0.5 * lurch, 0.0, S08_BOYS_Z - 0.3 * lurch))
    # Eli (cheated a step further away) is out of frame: only his gripping arm reaches in from screen-right
    hand_to = A.hand_matrix('marcus', mar, 'r')[:3, 3]
    eli = {'pos': (hand_to[0] - 2.6, 0.0, hand_to[2] + 0.2), 'yaw': 90, 'face': 'yell', 'arm_r': (88, 4),
           'bend': -6}
    cam = shake(CAM_S08_REV, tr, amp=0.09, dur=0.25)
    cam = push(cam, smooth(tr / 0.7), 0.06)
    items = _s08_env(cam, t) + avatar('eli', eli) + avatar('marcus', mar)
    return frame(cam, items, 'overcast', mar['pos'], radius=16,
                 dbg={'marcus': face_px(cam, 'marcus', mar), 'marcus_top': (0, top_y(cam, 'marcus', mar))})


def s08(t, g):
    if g < CUE['portrait2']:
        return _s08_portrait(g, 'halvorsen')
    if g < CUE['tessa']:
        return _s08_portrait(g, 'bakers')
    if g < CUE['s08_b2']:
        return _s08_tessa(g, 'hold')
    if g < CUE['skid']:
        return _s08_tessa(g, 'cu')
    if g < _cold_cue():
        return _s08_skid(g)
    if g < CUE['yank']:
        return _s08_tessa(g, 'cold')
    if g < CUE['yank'] + S08_REV_AT:
        return _s08_yank(g)
    return _s08_rev(g)


SHOTS = {'S05': s05, 'S06': s06, 'S07': s07, 'S08': s08}
