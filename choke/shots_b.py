"""shots_b.py - ACT B, S04-S05: the federal case.
Owner: ANIMATOR B.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.
Every camera / placement is a module-level constant so the director can nudge a frame.  fr['_dbg'] = probe data.

Milo = 'milo_suit', still purple-ish (choke_k fades 0.5 -> 0.3 over S04, ~0.15 on the stretcher).

Setups
    S04 A  cut              FLOP: Milo slams face-down onto the tablecloth (flop_point), trembling right arm pointing
                            at the breadstick basket; zoom punch on "breadsticks"; cough jolt ON fx_s04_cough
    S04 B  s04_b2           dying-face ECU on the cloth: raspy "Tell my mom... I knew too much" mouth flap, slow push,
                            punch on "much"; holds through "Instant"
    S04 C  fx_s04_gavel_peak SMASH CUT: windows wide, CRIME SCENE tape snaps across all 3 windows, red/blue police
                            flood + white flash + shake; punch ON fx_s04_siren
    S05 A  cut              entrance: the front doors BURST open ON "Hazmat" (fx_s05_radio), 3 yellow hazmat suits
                            storm in toward the lens, staggered in depth
    S05 B  s05_b2           side track down the aisle: two feds carry the chef rigid + horizontal, hugging the giant
                            butter, face turned to the lens; swear mouth flap + punch ON fx_s05_shout
    S05 C  s05_b3           street: Milo rolls out the doors on the stretcher, reclined, sunglasses, can at the chest,
                            police car bar in the foreground
    S05 D  fx_s05_slurp     close: SLURP through the bendy straw, smug, red/blue light
"""
import json
import math
import os

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, trans, rot_x, rot_y, rot_z
import toon as T
import props_ch as C
import set_restaurant as S

F = 1.0 / FPS
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audio', 'words.json')) as _f:
    WORDS = json.load(_f)
MS = 'milo_suit'
R = S.REST
TOP = R['table_top']
SEAT_Y = R['seat_y']


# ================================================================== helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x, p=3):
    x = clamp(x)
    return 1 - (1 - x) ** p


def lerp(a, b, k):
    if isinstance(a, (tuple, list, np.ndarray)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def snap(t, dur=4 * F, amt=0.12):
    """0 -> 1 in `dur` with a small overshoot, then settles."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return (1 + amt) * (1 - (1 - u) ** 2)
    u = t - dur
    return 1.0 + amt * math.exp(-u * 12.0) * math.cos(u * 30.0)


def punch(t, dur=4 * F, amt=0.2):
    return amt * snap(t, dur, 0.15) if t > 0 else 0.0


def cam(pos, target, fov):
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': float(fov)}


def zoom(c, k):
    d = dict(c)
    d['fov'] = c['fov'] * (1 - k)
    return d


def _axes(c):
    f = np.array(c['target'], float) - np.array(c['pos'], float)
    d = float(np.linalg.norm(f))
    f /= d
    r = np.cross(f, (0.0, 1.0, 0.0))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return r, u, d


def aim(pos, pt, fov, xy):
    """Camera at pos with fov whose target is solved so that world point pt lands on screen xy."""
    c = cam(pos, pt, fov)
    for _ in range(6):
        p = project(c, pt)
        r, u, d = _axes(c)
        k = 2 * d * math.tan(math.radians(c['fov']) / 2) / 1920.0
        dx, dy = p[0] - xy[0], p[1] - xy[1]
        c['target'] = tuple(np.array(c['target']) + r * dx * k - u * dy * k)
    return c


def shake_px(c, t, amp_px, dur, freq=19.0, seed=0.0):
    if t < 0 or t > dur:
        return c
    r, u, d = _axes(c)
    k = 2 * d * math.tan(math.radians(c['fov']) / 2) / 1920.0
    a = (1 - t / dur) ** 1.5 * amp_px * k
    dx = a * (math.sin(2 * math.pi * freq * t + seed) * 0.75 + 0.25 * math.sin(2 * math.pi * freq * 2.3 * t + 2.1))
    dy = a * (math.cos(2 * math.pi * freq * 1.31 * t + 1.7 + seed) * 0.75 + 0.25 * math.sin(2 * math.pi * freq * 1.9 * t))
    off = r * dx + u * dy
    d2 = dict(c)
    d2['pos'] = tuple(np.array(c['pos']) + off)
    d2['target'] = tuple(np.array(c['target']) + off)
    return d2


def blink_at(t, period=3.1, phase=0.0, dur=0.16):
    u = (t + phase) % period
    return math.sin(math.pi * u / dur) if u < dur else 0.0


def flap(g, a, b, rate=7.0):
    """Mouth flap 0..1 between global times a and b."""
    if g < a or g > b:
        return 0.0
    return 0.15 + 0.6 * abs(math.sin(math.pi * rate * (g - a)))


def face_px(c, style, pose):
    M, size = T.part_matrices(style, pose)['head']
    hc = (float(M[0][3]), float(M[1][3]), float(M[2][3]))
    k = 0.5 * float(size[1])
    p = project(c, hc)
    a = project(c, (hc[0], hc[1] + k, hc[2]))
    b = project(c, (hc[0], hc[1] - k, hc[2]))
    return (round(p[0]), round(p[1]), round(abs(a[1] - b[1])))


def pt_px(c, xyz, size_units=0.0):
    p = project(c, xyz)
    if size_units:
        q = project(c, add(xyz, (0, size_units, 0)))
        return (round(p[0]), round(p[1]), round(abs(p[1] - q[1])))
    return (round(p[0]), round(p[1]))


def fx(name, t, **kw):
    d = {'kind': 'fx', 'name': name, 't': float(t)}
    d.update(kw)
    if 'xy' in d:
        d['xy'] = (int(d['xy'][0]), int(d['xy'][1]))
    return d


def flash_ov(t, color='white', alpha=0.85):
    return {'kind': 'fx', 'name': 'flash', 'xy': (540, 700), 't': float(t), 'color': color, 'alpha': alpha}


def keyed(lk, key=None, amb=None, **post):
    """copy of a look with the key / ambient scaled and post keys overridden (faces lit in the police look)."""
    lk = {k: (dict(v) if isinstance(v, dict) else v) for k, v in lk.items()}
    if key is not None:
        lk['light']['key'] = lk['light']['key'] * key
    if amb is not None:
        lk['light']['ambient'] = lk['light']['ambient'] * amb
    lk['post'].update(post)
    return lk


def head_dir(style, q):
    M, _ = T.part_matrices(style, q)['head']
    return np.array(M)[:3, 2]


# ================================================================== S04: the flop + croak
MILO_SEAT = {'pos': R['milo_seat'], 'yaw': R['milo_yaw']}
CHOKE_K = (0.5, 0.3)               # purple fades over S04
FLOP_DROP = 0.22                   # s: head drops onto the cloth from the cut
FLOP_LIFT = 18.0                   # deg of bend missing at the cut (he is still falling)
FACE_KEY = 1.45                    # extra key on the flopped face (it sits under his hair)
HEAD_LIFT = -32.0                  # chin lifted off the cloth toward the lens
HEAD_YAW_FIX = -20.0               # head turned (cheek on the cloth) so the face looks at the lens


def _choke_k(g):
    a, b = CUT['S04']
    return lerp(CHOKE_K[0], CHOKE_K[1], smooth((g - a) / (b - a)))


def milo_flop(g, mouth=0.0, cough=0.0):
    tc = g - CUT['S04'][0]
    q = T.flop_point(dict(MILO_SEAT, choke_k=_choke_k(g), face='dying'), seat_y=SEAT_Y, table_y=TOP, t=g,
                     style=MS, tremble=1.0)
    k = smooth(tc / FLOP_DROP)
    bounce = 0.0
    if tc > FLOP_DROP:                      # squash bounce on the cloth
        u = tc - FLOP_DROP
        bounce = -4.0 * math.exp(-u * 14) * math.sin(u * 40)
    q['bend'] = q['bend'] - FLOP_LIFT * (1 - k) + bounce
    q['head_pitch'] = q['head_pitch'] + 20 * (1 - k)
    q['head_yaw'] = q.get('head_yaw', 0.0) + HEAD_YAW_FIX
    q['head_pitch'] = q['head_pitch'] + HEAD_LIFT
    if cough > 0:
        q['head_pitch'] += 9 * cough
        q['bend'] -= 4 * cough
    q['mouth_open'] = max(mouth, 0.9 * cough)
    q['blink'] = blink_at(g, 2.7, 0.4)
    return q


BASKET_DIR = 88.0                 # deg (world yaw) from the table centre toward the basket
BASKET_R = 1.25                    # basket distance from the table centre


CANDLE_DIR = 270.0                 # candle on the far side of his head from the lens
CANDLE_R = 1.0


def _ring(r, h, ang=None):
    a = math.radians(BASKET_DIR if ang is None else ang)
    ht = R['hero_table']
    return (ht[0] + math.sin(a) * r, h, ht[2] + math.cos(a) * r)


BASKET = _ring(BASKET_R, TOP)
BASKET_SCALE = 0.8
SETTING_YAW = R['milo_yaw']


def hero_dressing(g):
    """props_ch table setting on the hero table (restaurant_items(hero=False))."""
    ht = R['hero_table']
    out = C.table_setting((ht[0], TOP, ht[2]), yaw=SETTING_YAW, t=g, places=(-1,), wine=(0.5,), spread=0.8,
                          candle_on=False)
    out += C.candle(_ring(CANDLE_R, TOP, CANDLE_DIR), g, seed=3)
    out += C.breadstick_basket(pos=BASKET, rot=(0, 20, 0), scale=BASKET_SCALE)
    return out


# --- S04 A: flop medium (face + arm + basket) --------------------------------------------------------------
FLOP_CAM_DIST = 7.2
FLOP_CAM_YAW = 12.0                # world yaw of the camera seen from his head (face looks ~24 deg off it)
FLOP_CAM_UP = 1.3
FLOP_FOV = 40.0
FLOP_HXY = (330, 600)               # where the head lands on screen
FLOP_PUNCH = 0.16                   # on "breadsticks"


def _flop_cam(dist, yaw, up, fov, hxy):
    q = milo_flop(CUT['S04'][0] + 1.0)
    hc = np.array(T.head_center(MS, q))
    a = math.radians(yaw)
    pos = hc + np.array([math.sin(a) * dist, up, math.cos(a) * dist])
    return aim(pos, tuple(hc), fov, hxy)


CAM_S04_A = _flop_cam(FLOP_CAM_DIST, FLOP_CAM_YAW, FLOP_CAM_UP, FLOP_FOV, FLOP_HXY)


def _s04_a(g):
    tc = g - CUT['S04'][0]
    tk = g - CUE['fx_s04_cough']
    cough = math.exp(-tk * 6) * (1 - math.exp(-tk * 40)) if tk > 0 else 0.0
    q = milo_flop(g, cough=cough)
    c = zoom(CAM_S04_A, 0.03 * smooth(tc / 1.6) + punch(g - CUE['w_breadsticks'], 4 * F, FLOP_PUNCH))
    c = shake_px(c, tc - FLOP_DROP + 0.05, 14, 0.25)
    c = shake_px(c, tk, 6, 0.3, seed=1.0)
    items = S.restaurant_items(g, cam=c, hero=False) + hero_dressing(g) + T.avatar_items(MS, q)
    lk = keyed(S.restaurant_look('candle', g, center=R['hero_table'], radius=10), key=FACE_KEY, amb=1.08)
    fr = {'cam': c, 'items': items, **lk, 'overlay': []}
    fr['_dbg'] = {'milo': face_px(c, MS, q), 'basket': pt_px(c, add(BASKET, (0, 0.6, 0)), 1.2),
                  'fist': pt_px(c, T.hand_world(MS, q, 'r'))}
    return fr


# --- S04 B: dying ECU ---------------------------------------------------------------------------------------
ECU_DIST = 6.0
ECU_YAW = 14.0
ECU_UP = 1.3
ECU_FOV = 36.0
ECU_HXY = (450, 640)
ECU_PUNCH = 0.12                    # on "much"
QUOTE = [(w['s'], w['e']) for w in WORDS if w['shot'] == 'S04' and w['beat'] == 2]   # "Tell my mom I knew too much"
MUCH = QUOTE[-1][0]


def _croak_mouth(g):
    """one open-close per word of the quote (raspy, slow)."""
    for s, e in QUOTE:
        if s - 0.03 <= g <= e:
            u = (g - s + 0.03) / max(e - s + 0.03, 0.05)
            return 0.25 + 0.65 * math.sin(math.pi * clamp(u))
    return 0.12


CAM_S04_B = _flop_cam(ECU_DIST, ECU_YAW, ECU_UP, ECU_FOV, ECU_HXY)


def _s04_b(g):
    tb = g - CUE['s04_b2']
    q = milo_flop(g, mouth=_croak_mouth(g))
    c = zoom(CAM_S04_B, 0.06 * smooth(tb / 1.7) + punch(g - MUCH, 4 * F, ECU_PUNCH))
    items = S.restaurant_items(g, cam=c, hero=False) + hero_dressing(g) + T.avatar_items(MS, q)
    lk = keyed(S.restaurant_look('candle', g, center=R['hero_table'], radius=10), key=FACE_KEY, amb=1.08, vignette=0.45)
    fr = {'cam': c, 'items': items, **lk, 'overlay': []}
    fr['_dbg'] = {'milo': face_px(c, MS, q)}
    return fr


# --- S04 C: smash cut, tape snaps across the lens + police flood on his face ----------------------------------
SMASH_DIST = 7.2                     # same axis as the croak close, a touch wider
SMASH_FOV = 38.0
SMASH_HXY = (470, 660)
CAM_S04_C = _flop_cam(SMASH_DIST, ECU_YAW, ECU_UP * 1.1, SMASH_FOV, SMASH_HXY)
SIREN_PUNCH = 0.06
LENS_TAPE = [  # (screen p0, screen p1, depth from the lens, width, snap delay after the gavel)
    ((-160, 360), (1240, 200), 3.2, 0.15, 0.0),
    ((-160, 930), (1240, 1060), 3.4, 0.15, 0.07),
]
FLOOD_PTS = [(130, 260, 14.0), (980, 420, 14.0), (90, 1000, 12.0)]   # red/blue glows on the far room, off his face


def screen_pt(c, xy, d):
    """world point at screen xy, d units in front of camera c."""
    r, u, _ = _axes(c)
    f = np.array(c['target'], float) - np.array(c['pos'], float)
    f /= np.linalg.norm(f)
    k = 2 * math.tan(math.radians(c['fov']) / 2) / 1920.0 * d
    p = np.array(c['pos']) + f * d + r * (xy[0] - 540) * k - u * (xy[1] - 960) * k
    return tuple(float(v) for v in p)


def _s04_c(g):
    tg = g - CUE['fx_s04_gavel_peak']
    q = milo_flop(g, mouth=0.25)
    base = CAM_S04_C
    c = zoom(base, -0.05 * math.exp(-tg * 8) + punch(g - CUE['fx_s04_siren'], 4 * F, SIREN_PUNCH)
             + 0.0 * smooth(tg / 1.0))
    c = shake_px(c, tg, 26, 0.45)
    items = S.restaurant_items(g, cam=c, police=1.0, tape=CUE['fx_s04_gavel_peak'] - 0.02, hero=False)
    items += hero_dressing(g) + T.avatar_items(MS, q)
    for p0, p1, d, w, dl in LENS_TAPE:          # strands fixed in the room just in front of the (unshaken) lens
        items += C.crime_scene_tape(screen_pt(base, p0, d), screen_pt(base, p1, d), tg - dl, width=w, sag=0.12)
    items += C.police_flood([screen_pt(base, (x, y), d) for x, y, d in FLOOD_PTS], g, size=6.0, k=1.0)
    lk = keyed(S.restaurant_look('police', g, center=R['hero_table'], radius=10), key=1.4, amb=1.05)
    fr = {'cam': c, 'items': items, **lk, 'overlay': [flash_ov(tg, 'white', 0.75)]}
    fr['_dbg'] = {'milo': face_px(c, MS, q), 'tape0': pt_px(c, screen_pt(base, (540, 250), 3.2)),
                  'tape1': pt_px(c, screen_pt(base, (540, 995), 3.4))}
    return fr


def s04(t, g):
    if g < CUE['s04_b2']:
        return _s04_a(g)
    if g < CUE['fx_s04_gavel_peak']:
        return _s04_b(g)
    return _s04_c(g)


# ================================================================== S05 A: hazmat storm in
ENT_X = R['entrance'][0]
HAZ_PATH = [(ENT_X, 0.0, 19.6), (ENT_X, 0.0, 17.0), (7.4, 0.0, 11.0)]
HAZ_TEAM = [  # (style, lateral offset, delay behind the leader in s, phase)
    ('hazmat3', 0.0, 0.0, 0.0),
    ('hazmat4', -1.5, 0.28, 0.31),
    ('hazmat3', 1.5, 0.5, 0.62),
]
HAZ_SPEED = 1.3
HAZ_DOOR_LEAD = 0.05               # doors burst this long after "Hazmat"
CAM_S05_A = cam((5.6, 4.6, 6.5), (ENT_X - 0.3, 4.0, 18.0), 46.0)
HAZ_PUNCH = 0.12


def _path(P, d):
    P = [np.asarray(p, float) for p in P]
    for i in range(len(P) - 1):
        L = float(np.linalg.norm(P[i + 1] - P[i]))
        if d <= L or i == len(P) - 2:
            v = (P[i + 1] - P[i]) / L
            return P[i] + v * min(d, L + 3.0), v
        d -= L
    return P[-1], np.zeros(3)


def _hazmat(g, i):
    st, lat, delay, ph = HAZ_TEAM[i]
    t = g - CUE['s05_b1'] - delay
    d = T.storm_dist(max(t, 0.0) + 0.12, HAZ_SPEED)
    p, v = _path(HAZ_PATH, d)
    side = np.array([v[2], 0.0, -v[0]])
    p = p + side * lat
    yaw = math.degrees(math.atan2(v[0], v[2]))
    q = T.storm_in({'pos': tuple(float(x) for x in p), 'yaw': yaw}, max(t, 0.0) + ph, HAZ_SPEED)
    q['head_pitch'] = 4.0        # visor up to the lens
    return st, q


def _s05_a(g):
    tb = g - CUE['s05_b1']
    door = snap(tb - HAZ_DOOR_LEAD, 3 * F, 0.08) if tb > HAZ_DOOR_LEAD else 0.0
    c = zoom(CAM_S05_A, 0.04 * smooth((g - CUT['S05'][0]) / 1.4) + punch(tb - HAZ_DOOR_LEAD, 4 * F, HAZ_PUNCH))
    c = shake_px(c, tb - HAZ_DOOR_LEAD, 16, 0.3)
    items = S.restaurant_items(g, cam=c, police=1.0, tape=CUE['fx_s04_gavel_peak'] - 1.0, entrance=clamp(door),
                               hero=False)
    dbg = {}
    for i in range(len(HAZ_TEAM)):
        if g - CUE['s05_b1'] - HAZ_TEAM[i][2] < -0.1:
            continue
        st, q = _hazmat(g, i)
        items += T.avatar_items(st, q)
        dbg['haz%d' % i] = face_px(c, st, q)
    lk = keyed(S.restaurant_look('police', g, center=(ENT_X, 0, 14), radius=14), key=1.1)
    fr = {'cam': c, 'items': items, **lk, 'overlay': []}
    fr['_dbg'] = dbg
    return fr


# ================================================================== S05 B: chef carried out
CHEF_LEAD = 35.0                    # world yaw the chef's head leads toward (toward the entrance, +X+Z)
CHEF_START = (2.2, 3.0, -2.6)       # chef body centre at s05_b2
CHEF_TRAVEL = 3.6                   # units travelled over the beat
CHEF_HEAD_YAW = -60.0                # head rolled toward the lens
CARRY_HIP = 2.45
CAM_S05_B_X = 14.2                  # camera on the +X side, in the clear lane between the table rows (z ~ 0)
CAM_S05_B_Y = 5.6
CAM_S05_B_Z = (-1.0, 1.2)
CAM_S05_B_FOV = 44.0
CHEF_HXY = (770, 760)               # chef centre on screen
SHOUT_PUNCH = 0.08
BUTTER_SCALE = 0.7
BUTTER_ROLL = 90.0                  # with rot_y(180): label face to the lens, reading left-to-right
SWEAR_END = [w['e'] for w in WORDS if w['shot'] == 'S05' and w['beat'] == 2][-1]
CARRY_PTS = (('fed', 1.25, 0.0), ('fed2', -1.15, 0.27))   # (style, offset along the body from the centre, walk phase)
CARRY_SIDE = 0.95                   # carriers stand on the FAR side of the body, facing the lens
CARRIER_TURN = -15.0


def _lead():
    a = math.radians(CHEF_LEAD)
    return np.array([math.sin(a), 0.0, math.cos(a)])


def _chef_k(g):
    return clamp((g - CUE['s05_b2']) / (CUE['s05_b3'] - CUE['s05_b2']))


def _chef_center(g):
    k = _chef_k(g)
    bob = 0.06 * math.sin(2 * math.pi * 2.2 * (g - CUE['s05_b2']))
    p = np.array(CHEF_START) + _lead() * CHEF_TRAVEL * k
    return (float(p[0]), float(p[1]) + bob, float(p[2]))


def _chef(g):
    ctr = _chef_center(g)
    ts = g - CUE['fx_s05_shout']
    mo = flap(g, CUE['fx_s05_shout'], SWEAR_END, rate=7.5)
    if ts < 0:
        mo = 0.35 + 0.25 * abs(math.sin(9 * (g - CUE['s05_b2'])))
    q = T.carried({'yaw': 180.0 + CHEF_LEAD, 'mouth_open': mo}, center=ctr, t=g, face_up=True, style='chef')
    q['head_yaw'] = CHEF_HEAD_YAW
    return q


def _carriers(g):
    ctr = np.array(_chef_center(g))
    u = _lead()
    n = np.array([u[2], 0.0, -u[0]])
    if n[0] > 0:                                 # far side from the lens (camera at +X)
        n = -n
    yaw = math.degrees(math.atan2(-n[0], -n[2])) + CARRIER_TURN
    t = g - CUE['s05_b2']
    out = []
    for st, du, ph in CARRY_PTS:
        pos = ctr + n * CARRY_SIDE + u * du
        q = T.carry_side({'pos': (float(pos[0]), 0.0, float(pos[2])), 'yaw': yaw}, t=0.35 * t + ph, style=st,
                         hip=CARRY_HIP)
        out.append((st, q))
    return out


def _s05_b(g):
    tb = g - CUE['s05_b2']
    qc = _chef(g)
    ctr = _chef_center(g)
    pos = (CAM_S05_B_X, CAM_S05_B_Y, lerp(CAM_S05_B_Z[0], CAM_S05_B_Z[1], _chef_k(g)))
    c = aim(pos, ctr, CAM_S05_B_FOV, CHEF_HXY)
    c = zoom(c, 0.02 * smooth(tb / 1.0) + punch(g - CUE['fx_s05_shout'], 4 * F, SHOUT_PUNCH))
    c = shake_px(c, g - CUE['fx_s05_shout'], 8, 0.3)
    items = S.restaurant_items(g, cam=c, police=1.0, tape=CUE['fx_s04_gavel_peak'] - 1.0, hero=False, cart=False)
    items += hero_dressing(g)
    items += C.dessert_crash(10.0, R['dessert_cart'], dir=(0, 0, 1), floor=0.0)
    items += T.avatar_items('chef', qc)
    Mb = T.hug_frame('chef', qc) @ rot_z(BUTTER_ROLL) @ rot_y(180)
    items += C.giant_butter(m=Mb, scale=BUTTER_SCALE, peel=0.45)
    dbg = {'chef': face_px(c, 'chef', qc)}
    for st, q in _carriers(g):
        items += T.avatar_items(st, q)
        dbg[st] = face_px(c, st, q)
    dbg['butter'] = pt_px(c, Mb[:3, 3], 0.75 * BUTTER_SCALE)
    lk = keyed(S.restaurant_look('police', g, center=(ctr[0], 0, ctr[2]), radius=12), key=1.15)
    fr = {'cam': c, 'items': items, **lk, 'overlay': []}
    fr['_dbg'] = dbg
    return fr


# ================================================================== S05 C/D: stretcher + sip
SW_Y = R['sidewalk_y']
PUSH_BACK = 2.6                    # hazmat pusher behind the head end
PUSH_SIDE = -1.9                   # ...and off to screen-left so his visor is beside Milo, not above
STR_X = (9.3, 8.7)
STR_Z = (18.4, 22.6)               # stretcher centre z over b3 (rolling out the doors toward the street)
STR_YAW = 90.0                     # pillow (+X local) toward the doors: feet first, face to the street
RIDER_OFF = (0.0, 0.0, 0.25)       # hips on the mattress relative to the stretcher centre
CAN_SIP_AT = 'fx_s05_slurp'
SIP_MAX = 0.3                      # arm lift at the slurp; the can itself is placed so the straw tip meets the lips
SIP_RAISE = 0.18                   # s: can rises to the mouth before the slurp
CAM_S05_C_POS = (13.8, 6.8, 31.0)
CAM_S05_C_FOV = 36.0
STR_HXY = (560, 600)
CAM_S05_D_OFF = (-3.0, 1.5, 7.6)    # close: from the head, toward the street + right
CAM_S05_D_FOV = 34.0
SIP_HXY = (520, 500)
SLURP_PUNCH = 0.1


def _stretcher_pos(g):
    a, b = CUE['s05_b3'], CUT['S05'][1]
    k = ease_out(clamp((g - a) / (b - a)), 1.8)
    return (lerp(STR_X[0], STR_X[1], k), SW_Y, lerp(STR_Z[0], STR_Z[1], k)), k * (STR_Z[1] - STR_Z[0])


def _milo_ride(g):
    p, roll = _stretcher_pos(g)
    ts = g - CUE[CAN_SIP_AT]
    sip = SIP_MAX * smooth((ts + SIP_RAISE) / SIP_RAISE) if ts > -SIP_RAISE else 0.0
    jit = 0.02 * math.sin(g * 50.0)
    pos = add(p, (RIDER_OFF[0], C.STRETCHER_TOP + jit, RIDER_OFF[2]))
    q = T.stretcher_recline({'pos': pos, 'yaw': STR_YAW - 90.0, 'choke_k': 0.15, 'face': 'smug_shades'}, MS,
                            sip=sip)
    q['head_yaw'] = q.get('head_yaw', 0.0) - 8.0
    return q, p, roll, sip


def _pusher(g, p):
    a = math.radians(STR_YAW - 90.0)
    fwd = np.array([math.sin(a), 0, math.cos(a)])
    pos = np.array(p) - fwd * PUSH_BACK + np.array([PUSH_SIDE, 0, 0])
    pos[1] = SW_Y
    return T.carry_side({'pos': tuple(float(v) for v in pos), 'yaw': STR_YAW - 90.0}, t=g, style='hazmat4', hip=2.1)


def can_frame(q, k):
    """can upright in the right fist (k 0) -> raised so the bendy straw tip sits on the lips (k 1)."""
    h = np.array(T.hand_world(MS, q, 'r'))
    m = np.array(T.mouth_point(MS, q, out=0.05))
    d = m - h
    Rm = rot_y(math.degrees(math.atan2(-d[0], -d[2])))
    hold = np.array(T.hand_upright(MS, q, 'r'))[:3, 3]
    sipc = m - np.array(C.straw_tip(Rm))
    M = Rm.copy()
    M[:3, 3] = hold + (sipc - hold) * smooth(k)
    return M


def _stretcher_frame(g, c, q, p, roll, sip, dbg, pusher=True):
    items = S.street_out_items(g, cam=c, police=1.0, tape=CUE['fx_s04_gavel_peak'] - 1.0, entrance=1.0)
    items += C.stretcher(pos=p, yaw=STR_YAW, k_roll=roll, t=g)
    items += T.avatar_items(MS, q)
    M = can_frame(q, sip / SIP_MAX)
    items += C.can_straw(m=M, bend=1.0)
    dbg['milo'] = face_px(c, MS, q)
    dbg['can'] = pt_px(c, M[:3, 3], 0.72)
    if pusher:
        qp = _pusher(g, p)
        items += T.avatar_items('hazmat4', qp)
        dbg['pusher'] = face_px(c, 'hazmat4', qp)
    return items


def _s05_c(g):
    tb = g - CUE['s05_b3']
    q, p, roll, sip = _milo_ride(g)
    q0, _, _, _ = _milo_ride(CUE['s05_b3'] + 0.6)
    c = aim(CAM_S05_C_POS, T.head_center(MS, q0), CAM_S05_C_FOV, STR_HXY)
    c = zoom(c, 0.07 * smooth(tb / 1.2) + punch(g - CUE['w_stretcher'], 4 * F, 0.08))
    dbg = {}
    items = _stretcher_frame(g, c, q, p, roll, sip, dbg)
    lk = keyed(S.street_out_look(g, police=1.0, center=p), key=1.15)
    fr = {'cam': c, 'items': items, **lk, 'overlay': []}
    fr['_dbg'] = dbg
    return fr


def _s05_d(g):
    ts = g - CUE[CAN_SIP_AT]
    q, p, roll, sip = _milo_ride(g)
    hc = T.head_center(MS, q)
    c = aim(add(hc, CAM_S05_D_OFF), hc, CAM_S05_D_FOV, SIP_HXY)
    c = zoom(c, punch(ts, 4 * F, SLURP_PUNCH) + 0.03 * smooth(ts / 1.0))
    dbg = {}
    items = _stretcher_frame(g, c, q, p, roll, sip, dbg, pusher=False)
    lk = keyed(S.street_out_look(g, police=1.0, center=p), key=1.2)
    fr = {'cam': c, 'items': items, **lk, 'overlay': []}
    fr['_dbg'] = dbg
    return fr


def s05(t, g):
    if g < CUE['s05_b2']:
        return _s05_a(g)
    if g < CUE['s05_b3']:
        return _s05_b(g)
    if g < CUE[CAN_SIP_AT]:
        return _s05_c(g)
    return _s05_d(g)


SHOTS = {'S04': s04, 'S05': s05}
