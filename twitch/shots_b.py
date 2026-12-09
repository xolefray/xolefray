"""shots_b.py - ACT B, S04-S05: the escape + the mafia.
Owner: ANIMATOR B.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.
Every camera / placement is a module-level constant so the director can nudge a frame.  fr['_dbg'] = probe data.

Milo = 'milo_tired'.  EYEPATCH on the rig-LEFT eye (screen-left when facing the lens) from the S04 b3 slap on.

Setups
    S04 A  cut          riot medium: 4 shoppers flail + hurl cereal boxes, exploded yogurt fridge behind; punch ON
                        fx_s04_riot
    S04 B  s04_b2       from the lot: Milo sprints out through the opening automatic doors toward the lens
    S04 C  s04_b3       tape close: napkin in the left fist, SLAP over the left eye ON fx_s04_tape -> eyepatch
    S04 D  s04_b4       parking low hero angle: stern boss look, wind (blowing scraps), slow push, punch ON w_cartel
    S04 E  s04_b5       two-shot: the black SUV skids in sideways ON fx_s04_screech (smoke, skid marks), door
                        slides open, suited arms yank him in, door SLAMS ON fx_s04_door, SUV peels off
    S05 A  cut          table_wide: long table, mobster rows, Milo at the head under the lamp; punch ON fx_s05_violin
    S05 B  s05_b2       2-shot: seat-10 mobster leans in "Boss, sink the yacht?"; tw_11 patch jolt + arrow + punch
    S05 C  SEA_IN       FLASH CUT: the yacht explodes (fireball peak ON fx_s05_boom_peak)
    S05 D  s05_b3       left-side mobster asks "Bribe the mayor?"; tw_12 + punch
    S05 E  MAYOR_IN     FLASH CUT: briefcase slaps onto the mayor's desk ON fx_s05_briefcase, pops open, mayor shocked
    S05 F  MAYOR_OUT    front close: two mobsters "Invade Canada?"; tw_13 + tw_14 double twitch
    S05 G  FLAG_IN      FLASH CUT: maple-leaf flag swaps to the winking-eye flag ON fx_s05_flag
    S05 H  FLAG_OUT     head close: Milo DEAD STILL at the head of the table (b5 "You haven't spoken a word")
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, trans, rot_x, rot_y, rot_z
import toon as T
import props_tw as TW
import set_grocery as G
import set_mafia as S

F = 1.0 / FPS
MT = 'milo_tired'
GR, PK, WH = G.GROCERY, G.PARKING, S.WAREHOUSE


# ================================================================== helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x, p=3):
    x = clamp(x)
    return 1 - (1 - x) ** p


def ease_in(x, p=2):
    return clamp(x) ** p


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


def post(lk, **kw):
    lk = dict(lk)
    p = dict(lk.get('post', {}))
    for k, v in kw.items():
        if k == 'amb':
            lk['light'] = dict(lk['light'], ambient=lk['light']['ambient'] * v)
        else:
            p[k] = v
    lk['post'] = p
    return lk


def twitch_pose(q, g, ticks, jolt=5.0):
    q = dict(q)
    q['eye_l_squish'] = T.twitch_k(g, ticks)
    q['eye_r_squish'] = SQUINT_R * q['eye_l_squish']          # the open eye squints with each twitch
    q['head_pitch'] = float(q.get('head_pitch', 0.0) or 0.0) + T.twitch_jolt(g, ticks, amp=jolt)
    return q


def _last(g, ticks):
    past = [c for c in ticks if c - 2 * F <= g]
    return past[-1] if past else None


def arrow_items(q, g, ticks, c=None, size=0.5):
    tk = _last(g, ticks)
    if tk is None:
        return []
    p = T.blinker_point(MT, q, 'l')
    out = _halo_k(TW.blinker_cue(p, g - tk, size=size, dir=-1))
    if c is not None:     # small ring round the arrow, outside the head silhouette; no white glow
        rp = T.blinker_point(MT, q, 'l', gap=RING_GAP)
        out += [it for it in TW.click_ring(rp, g - tk, size=RING_SIZE, n=8, cam=c['pos']) if not _is_glow(it)]
    return out


SQUINT_R = 0.45
GLOW_K = 0.5                       # arrow's additive halo scaled down (it washed the face)
RING_GAP = 0.62                    # click ring centre: further out past the temple than the arrow
RING_SIZE = 0.42


def _is_glow(it):
    return str(it.get('tex_key', ''))[:10] == "('fxss_glo"


def _halo_k(items):
    return [dict(it, size=(it['size'][0] * GLOW_K, it['size'][1] * GLOW_K), alpha=it.get('alpha', 1.0) * 0.75)
            if _is_glow(it) else it for it in items]


# ================================================================== S04 A: riot
RIOT_CAM = cam((3.6, 5.4, -4.0), (3.5, 2.3, -22.0), 44.0)
RIOT_PUNCH = 0.08
RIOTERS = [  # (style, pos, yaw, phase)
    ('shopper1', (2.5, 0.0, -13.0), 15.0, 0.00),
    ('shopper2', (4.9, 0.0, -17.0), -18.0, 0.41),
    ('cop_undercover', (1.9, 0.0, -20.5), 12.0, 0.73),
    ('shopper3', (5.1, 0.0, -22.6), -8.0, 0.22),
]
BOX_BURSTS = [  # (origin, dir, launch offset from the cut, seed)
    ((2.6, 6.0, -13.5), (-0.2, 0.2, 1.0), -0.35, 3),
    ((5.2, 6.0, -17.5), (0.2, 0.3, 1.0), 0.0, 5),      # launched ON fx_s04_riot
    ((3.5, 6.5, -21.0), (0.0, 0.4, 1.0), 0.25, 8),
]


def _s04_a(g):
    tc = g - CUT['S04'][0]
    tr = g - CUE['fx_s04_riot']
    c = zoom(RIOT_CAM, 0.04 * smooth(tc / 1.0) + punch(tr, 4 * F, RIOT_PUNCH))
    c = shake_px(c, tr, 12, 0.3)
    items = G.grocery_items(g, cam=c, t_crash=CUE['fx_s03_crash_peak'])
    dbg = {}
    for i, (st, p, yaw, ph) in enumerate(RIOTERS):
        q = T.flail_throw({'pos': p, 'yaw': yaw}, g, rate=1.5, phase=ph)
        items += T.avatar_items(st, q)
        u = (g * 1.5 + ph) % 1.0
        if u < 0.5:     # a box in the throwing fist during the wind-up
            h = T.hand_world(st, q, 'r')
            items += TW.cereal_box(pos=h, rot=(20, yaw + 30 * i, 10), scale=0.8, kind=i % 4)
        dbg[st] = face_px(c, st, q)
    for j, (o, d, off, seed) in enumerate(BOX_BURSTS):
        t0 = CUT['S04'][0] + off if j != 1 else CUE['fx_s04_riot'] - 0.05
        items += TW.flying_boxes(g - t0, o, dir=d, n=7, size=1.0, seed=seed, floor=0.0, spread=0.8)
    ov = []
    if tr > 0:
        ov.append(fx('pop', tr, xy=(540, 300), size=180))
    fr = {'cam': c, 'items': items, **G.grocery_look((3.5, 0, -18.0), 12), 'overlay': ov}
    fr['_dbg'] = dbg
    return fr


# ================================================================== S04 B: sprint out of the doors
SPRINT_CAM_POS = (11.0, 3.0, 31.0)
SPRINT_FOV = 50.0
SPRINT_Z = (10.0, 19.7)            # Milo runs +Z from inside the doors to the curb
SPRINT_HXY = (540, 800)
DOORS_OPEN_AT = -0.32              # s relative to s04_b2 (the doors are already sliding when we cut)


def _sprint_pose(g):
    tb = g - CUE['s04_b2']
    k = clamp(tb / (CUE['s04_b3'] - CUE['s04_b2'] - 2 * F))
    z = lerp(SPRINT_Z[0], SPRINT_Z[1], ease_out(k, 1.6))
    y = PK['sidewalk_y'] * smooth((z - 14.0) / 0.8)
    q = T.sprint({'pos': (MILO_CURB[0], y, z), 'yaw': 0.0, 'face': 'panicked'}, tb, speed=2.6)
    q['head_pitch'] = q.get('head_pitch', 0.0) + 14     # head up: face to the lens
    return q


def _s04_b(g):
    q = _sprint_pose(g)
    hc = T.head_center(MT, _sprint_pose(CUE['s04_b2'] + 0.45))
    c = aim(SPRINT_CAM_POS, hc, SPRINT_FOV, SPRINT_HXY)
    tb = g - CUE['s04_b2']
    c = zoom(c, 0.06 * smooth(tb / 0.9))
    d = G.doors_k(g, t_open=CUE['s04_b2'] + DOORS_OPEN_AT)
    items = G.parking_items(g, doors=d, cam=c) + T.avatar_items(MT, q)
    ov = [fx('speed', tb, xy=(540, 700), dir='radial', strength=0.55)]
    fr = {'cam': c, 'items': items, **G.parking_look(MILO_CURB, 22), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MT, q)}
    return fr


# ================================================================== S04 C: napkin + tape slap
MILO_CURB = (9.0, PK['sidewalk_y'], 19.7)   # S04 b3-b5: at the curb, turned back toward the store (and the lens)
MILO_LOT_YAW = 176.0
TAPE_CAM_POS = (9.6, 5.0, 14.8)
TAPE_FOV = 40.0
TAPE_HXY = (540, 640)
SLAP_HOLD = 0.22                   # hand stays on the patch after the slap
SLAP_OFF = 0.22                    # hand drops away over this


def milo_lot(**kw):
    q = {'pos': MILO_CURB, 'yaw': MILO_LOT_YAW, 'face': 'deadpan'}
    q.update(kw)
    return q


def _tape_pose(g):
    tt = g - CUE['fx_s04_tape']
    tb = g - CUE['s04_b3']
    pre = CUE['fx_s04_tape'] - CUE['s04_b3']
    if tt < 0:
        k = ease_in(tb / pre, 2.2) * 0.98
        q = milo_lot(face='scrunch' if tb > pre * 0.5 else 'panicked')
        q['head_pitch'] = 4 * smooth(tb / pre)
        return T.slap_patch(q, k, MT), k, False
    k = 1.0 if tt < SLAP_HOLD else 1.0 - smooth((tt - SLAP_HOLD) / SLAP_OFF)
    face = 'scrunch' if tt < SLAP_HOLD + 0.1 else 'angry'
    q = milo_lot(face=face, eyepatch=True)
    q['head_pitch'] = -6 * math.exp(-tt * 10) * math.cos(tt * 40)      # head knocked back by the slap
    q['patch_jolt'] = clamp(1.0 - tt / 0.25)
    q['blink'] = blink_at(tt, 2.6, 1.9)
    if k > 0.001:
        q = T.slap_patch(q, k, MT)
    return q, k, True


def _s04_c(g):
    q, k, on = _tape_pose(g)
    tt = g - CUE['fx_s04_tape']
    hc = T.head_center(MT, milo_lot())
    c = aim(TAPE_CAM_POS, hc, TAPE_FOV, TAPE_HXY)
    c = zoom(c, 0.05 * smooth((g - CUE['s04_b3']) / 1.5) + punch(tt, 3 * F, 0.12))
    c = shake_px(c, tt, 14, 0.25)
    items = G.parking_items(g, cam=c) + T.avatar_items(MT, q)
    if not on:     # the napkin + tape in the left fist, face toward the eye
        M = T.hand_upright(MT, q, 'l') @ trans(0.0, 0.05, 0.2)
        items += TW.napkin_tape(m=M, k=0.0, scale=1.1)
    ov = []
    if tt > 0:
        ex = pt_px(c, T.eye_world(MT, q, 'l'))
        ov.append(fx('pop', tt, xy=(ex[0] - 260, ex[1] - 40), size=200))     # beside the face, not on it
    fr = {'cam': c, 'items': items, **G.parking_look(MILO_CURB, 14), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MT, q), 'patch': pt_px(c, T.eye_world(MT, q, 'l'), 0.36)}
    return fr


# ================================================================== S04 D: the cartel-boss hero angle
BOSS_CAM_POS = (8.8, 3.1, 15.0)   # low on the sidewalk by the doors, looking up at him against the sky
BOSS_FOV = 50.0
BOSS_ROLL = -5.0                   # slight dutch tilt for the hero angle
BOSS_HXY = (520, 620)
BOSS_PUSH = 0.12
BOSS_PUNCH = 0.12
WIND_N = 14


def _boss_pose(g):
    tb = g - CUE['s04_b4']
    q = milo_lot(face='angry', eyepatch=True)
    q['yaw'] = MILO_LOT_YAW - 8.0
    q['head_pitch'] = -4.0 + 1.0 * math.sin(tb * 1.4)
    q['blink'] = blink_at(tb, 2.9, 1.2)
    q.update(arm_l=(4, 8), arm_r=(4, 8), hand_l='fist', hand_r='fist')
    return q


def wind_items(g, center, n=WIND_N, seed=11, span=14.0):
    """Paper scraps + leaves tumbling across in the wind (pure function of g)."""
    out = []
    for i in range(n):
        r = np.random.default_rng((seed, i))
        sp = r.uniform(5.0, 8.0)
        ph = r.uniform(0, span)
        x = center[0] + span / 2 - ((g * sp + ph) % span)
        band = (0.4, 2.2) if i % 2 else (7.2, 9.0)    # legs level or above the head: never across the face
        y = center[1] - 2.6 + r.uniform(*band) + 0.3 * math.sin(g * 3 + i)
        z = center[2] + r.uniform(2.0, 6.0)          # behind him: never across the face
        col = [(250, 250, 245), (214, 168, 70), (120, 170, 60)][i % 3]
        M = trans(x, y, z) @ rot_y(g * 200 + i * 40) @ rot_x(g * 330 + i * 70)
        out.append(TW._box(M, (0.42, 0.02, 0.3), col, bevel=False, cast=False))
    return out


def _s04_d(g):
    tb = g - CUE['s04_b4']
    q = _boss_pose(g)
    hc = T.head_center(MT, _boss_pose(CUE['s04_b4']))
    c = aim(BOSS_CAM_POS, hc, BOSS_FOV, BOSS_HXY)
    tcart = g - CUE['w_cartel']
    c = zoom(c, BOSS_PUSH * smooth(tb / 2.3) + punch(tcart, 4 * F, BOSS_PUNCH))
    c['roll'] = BOSS_ROLL
    items = G.parking_items(g, cam=c) + T.avatar_items(MT, q) + wind_items(g, add(MILO_CURB, (0, 2.6, 0.0)))
    fr = {'cam': c, 'items': items, **post(G.parking_look(MILO_CURB, 14), vignette=0.4)}
    fr['_dbg'] = {'milo': face_px(c, MT, q), 'patch': pt_px(c, T.eye_world(MT, q, 'l'), 0.36)}
    return fr


# ================================================================== S04 E: the SUV scoop
SUV_CAM_POS = (12.6, 1.9, 14.7)   # from the store front, Milo at the curb facing the lens, the lane behind him
SUV_FOV = 70.0
SUV_HXY = (560, 430)
SUV_STOP = (9.9, 0.0, 25.6)
SUV_YAW = 180.0                    # nose -X, sliding door (+Z flank) faces the store / Milo
SUV_FROM = (32.0, 0.0, 27.2)
SUV_SKID_YAW = 34.0                # extra yaw while sliding in
SUV_IN0 = -0.22                    # enters this long before the screech
SUV_IN1 = 0.36                     # stops this long after the screech
DOOR_OPEN = (0.30, 0.40)           # s after screech
ARMS = (0.40, 0.52)                # arms shoot out of the door gap and clamp his shoulder + arm (held to the yank)
YANK = (0.70, 0.86)                # sideways into the door
ARM_SRC_UP = 0.9                   # arms come out of the upper half of the door gap
SLAM = 0.07                        # door closes over this, ending ON fx_s04_door
PEEL = 0.30                        # s after the slam the SUV peels off
MILO_SUV_YAW = MILO_LOT_YAW
ARM_SLEEVE = (96, 100, 122)         # lighter than the pitch-black SUV so the arms read


def _suv_state(g):
    ts = g - CUE['fx_s04_screech']
    k = clamp((ts - SUV_IN0) / (SUV_IN1 - SUV_IN0))
    p = lerp(SUV_FROM, SUV_STOP, ease_out(k, 2.4))
    yaw = SUV_YAW + SUV_SKID_YAW * (1 - ease_out(k, 2.0))
    ksk = 1.0 if k < 1 else max(0.0, 1 - (ts - SUV_IN1) / 0.25)
    td = g - CUE['fx_s04_door']
    if td > PEEL:
        u = td - PEEL
        p = add(SUV_STOP, (-9.0 * u * u, 0, 0))
    if ts < DOOR_OPEN[0]:
        door = 0.0
    elif td < -SLAM:
        door = smooth((ts - DOOR_OPEN[0]) / (DOOR_OPEN[1] - DOOR_OPEN[0]))
    else:
        door = clamp(-td / SLAM)
    return p, yaw, ksk, door, k, ts


def _suv_milo(g, ts):
    q = milo_lot(face='angry', eyepatch=True, yaw=MILO_SUV_YAW, pos=MILO_CURB)
    q.update(arm_l=(4, 8), arm_r=(4, 8), hand_l='fist', hand_r='fist')
    q['blink'] = blink_at(g, 3.0, 0.7)
    h = clamp((ts - ARMS[1]) / 0.08)
    if h > 0:              # grabbed: shocked, a tug toward the door, free arm flails
        q['face'] = 'shocked'
        q.update(roll=6 * h, arm_r=(40 * h, 30 * h), elbow_r=40 * h, hand_r='open')
    u = clamp((ts - YANK[0]) / (YANK[1] - YANK[0]))
    if u > 0:              # yanked SIDEWAYS into the gap: feet lift, body tilts toward the door
        door = TW.suv_door_point(SUV_STOP, SUV_YAW, 1.0, 0.0)
        tgt = (door[0] + 0.6, MILO_CURB[1] + 0.7, door[2] + 0.8)
        e = ease_in(u, 2.2)
        p = lerp(MILO_CURB, tgt, e)
        q.update(pos=(p[0], p[1] + 0.6 * math.sin(math.pi * min(1.0, u * 1.5)), p[2]), roll=6 + 50 * e,
                 arm_r=(70, 60), elbow_r=20, leg_l=(20 * u, 25 * u), leg_r=(35 * u, 30 * u),
                 knee_l=30 * u, knee_r=45 * u)
    return q, u


def _s04_e(g):
    p, yaw, ksk, door, k, ts = _suv_state(g)
    td = g - CUE['fx_s04_door']
    c = aim(SUV_CAM_POS, T.head_center(MT, milo_lot(pos=MILO_CURB, yaw=MILO_SUV_YAW)), SUV_FOV, SUV_HXY)
    c = zoom(c, 0.05 * smooth((g - CUE['s04_b5']) / 1.8))
    c = shake_px(c, ts - SUV_IN1, 10, 0.25)
    c = shake_px(c, td, 18, 0.3, seed=1.3)
    items = G.parking_items(g, cam=c)
    if ts > SUV_IN0:
        items += TW.black_suv(p, yaw, k_skid=ksk, door_open=door, t=g)
        if k > 0:
            items += TW.skid_marks(SUV_FROM, add(p, (0.0, 0.36, 0.0)), width=0.7, k=1.0, gap=4.2)
        R = rot_y(yaw)
        wheels = [tuple(np.array(p) + (R[:3, :3] @ np.array(w))) for w in ((4.1, 0.2, 2.6), (-4.2, 0.2, 2.6),
                                                                           (4.1, 0.2, -2.6), (-4.2, 0.2, -2.6))]
        items += TW.tire_smoke(wheels, ts - SUV_IN0, size=1.2, seed=4, rate=9, drift=(2.0, 0, 0), life=0.9,
                               k=1.0 if ts < SUV_IN1 + 0.1 else 0.0)
        if td > PEEL:
            items += TW.tire_smoke(wheels[:2], td - PEEL, size=1.2, seed=9, rate=9, drift=(3.0, 0, 0), life=0.8)
    q, u = _suv_milo(g, ts)
    if u < 0.97:
        items += T.avatar_items(MT, q)
    a = clamp((ts - ARMS[0]) / (ARMS[1] - ARMS[0]))
    if a > 0 and td < -SLAM * 0.5:
        dp = add(TW.suv_door_point(SUV_STOP, SUV_YAW, 1.0, 0.0), (0, ARM_SRC_UP, 0))
        sh = T.part_matrices(MT, q)['upper_arm_l'][0][:3, 3]     # his door-side shoulder / upper arm
        grab = (float(sh[0]), float(sh[1]) + 0.1, float(sh[2]) - 0.15)
        items += TW.grab_arms(dp, grab, k=ease_out(a, 2), spread=1.1, sleeve=ARM_SLEEVE)
    ov = []
    if td > 0:
        ov.append(fx('pop', td, xy=pt_px(c, TW.suv_door_point(SUV_STOP, SUV_YAW)), size=220))
    fr = {'cam': c, 'items': items, **G.parking_look((9.0, 0, 22.0), 22), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MT, q), 'door': pt_px(c, TW.suv_door_point(SUV_STOP, SUV_YAW))}
    return fr


def s04(t, g):
    if g < CUE['s04_b2']:
        return _s04_a(g)
    if g < CUE['s04_b3']:
        return _s04_b(g)
    if g < CUE['s04_b4']:
        return _s04_c(g)
    if g < CUE['s04_b5']:
        return _s04_d(g)
    return _s04_e(g)


# ================================================================== S05 shared: the warehouse table
TW11, TW12, TW1314 = [CUE['tw_11']], [CUE['tw_12']], [CUE['tw_13'], CUE['tw_14']]
TICKS = TW11 + TW12 + TW1314
SEA_IN = CUE['fx_s05_boom'] - 3 * F          # yacht flash cut (intact for 3 frames, then boom)
MAYOR_IN = CUE['fx_s05_briefcase'] - 0.10    # case falls in from the top, slaps ON the cue
MAYOR_OUT = CUE['fx_s05_briefcase'] + 0.52
FLAG_IN = CUE['tw_14'] + 0.12
FLAG_OUT = CUE['fx_s05_flag'] + 0.72          # flag swap + first wink


def milo_head(**kw):
    q = {'pos': WH['head_seat'], 'yaw': WH['head_yaw'], 'eyepatch': True, 'face': 'deadpan'}
    q.update(kw)
    return T.boss_sit(q, seat_y=WH['seat_y'], table_y=WH['table_top'], style=MT)


def milo_twitch(g, **kw):
    q = milo_head(**kw)
    q['blink'] = 0.0
    return twitch_pose(q, g, TICKS)


SEAT_HEADYAW = 40.0
_SEATED = {}


def seated_mobsters(skip=()):
    key = tuple(skip)
    if key not in _SEATED:
        out = []
        for i, (p, yaw) in enumerate(WH['side_seats']):
            if i in skip:
                continue
            st = T.MOBSTERS[(i * 3 + 1) % 4]
            hy = -SEAT_HEADYAW if yaw > 0 else SEAT_HEADYAW
            q = T.sit({'pos': p, 'yaw': yaw, 'face': 'deadpan'}, seat_y=WH['seat_y'])
            q.update(bend=14, head_yaw=hy, head_pitch=-8)
            out += T.crowd_items(st, q)
        _SEATED[key] = out
    return _SEATED[key]


def asker(seat, style, g, a, b, k=1.0, head_yaw=0.0, toward=0.6):
    """A seated mobster leaning in toward Milo, mouth flapping between a and b."""
    p, yaw0 = WH['side_seats'][seat]
    dx, dz = WH['head_seat'][0] - p[0], WH['head_seat'][2] - p[2]
    yaw = math.degrees(math.atan2(dx, dz))
    yaw = lerp(yaw0, yaw, toward)
    q = T.sit({'pos': p, 'yaw': yaw, 'face': 'deadpan'}, seat_y=WH['seat_y'])
    q = T.lean_in(q, k, g)
    q['mouth_open'] = flap(g, a, b)
    q['head_yaw'] = head_yaw
    q['blink'] = blink_at(g, 2.7, seat * 0.3)
    return q


def wlook(center=None, radius=12, **kw):
    return post(S.warehouse_look(center=center or WH['head_seat'], radius=radius), **kw)


def room(g, motes=True):
    return S.warehouse_items(g, doors=None, map_k=0.0, motes=motes)


# ================================================================== S05 A: table wide
TABLE_CAM_POS = (0.0, 7.9, 7.6)
TABLE_FOV = 40.0
TABLE_HXY = (540, 620)
TABLE_PUSH = 0.10
TABLE_PUNCH = 0.16


def _s05_a(g):
    tc = g - CUT['S05'][0]
    tv = g - CUE['fx_s05_violin']
    c = aim(TABLE_CAM_POS, T.head_center(MT, milo_head()), TABLE_FOV, TABLE_HXY)
    c = zoom(c, TABLE_PUSH * smooth(tc / 1.4) + punch(tv, 4 * F, TABLE_PUNCH))
    q = milo_head()
    q['blink'] = blink_at(tc, 3.0, 2.2)
    items = room(g) + seated_mobsters() + T.avatar_items(MT, q)
    fr = {'cam': c, 'items': items, **wlook((0, 0, -4.0), 18)}
    fr['_dbg'] = {'milo': face_px(c, MT, q)}
    return fr


# ================================================================== S05 B / D / F: the questions
# raised 3/4 two-shots over the side rows (the seat next to the asker is emptied: its head would sit in the band)
ASK_B = dict(seat=10, style='mob2', cam_pos=(4.4, 7.0, 0.0), fov=26.0, hxy=(300, 420), head_yaw=60.0, hide=(10, 11))
ASK_D = dict(seat=0, style='mob3', cam_pos=(-4.8, 6.8, -1.0), fov=28.0, hxy=(780, 420), head_yaw=-60.0, hide=(0, 1))
ASK_F = dict(seat=10, style='mob1', cam_pos=(4.8, 6.8, -1.0), fov=28.0, hxy=(300, 400), head_yaw=55.0, hide=(10, 11))
ASK_TOWARD = 0.0                   # askers sit square to the table, heads turned 3/4 to the lens
ASK_LEAN = 0.55
ASK_PUNCH = 0.16                   # zoom punch on each twitch


def _ask(g, spec, line, ticks, t0):
    a, b = line
    qa = asker(spec['seat'], spec['style'], g, a, b, k=ASK_LEAN * (0.7 + 0.3 * smooth((g - t0) / 0.25)), head_yaw=spec['head_yaw'],
               toward=ASK_TOWARD)
    q = milo_twitch(g)
    hc = T.head_center(MT, milo_head())
    pk = sum(punch(g - tk, 3 * F, ASK_PUNCH / len(ticks)) for tk in ticks)
    z = 0.04 * smooth((g - t0) / 1.2) + pk
    c = aim(spec['cam_pos'], hc, spec['fov'] * (1 - z), lerp(spec['hxy'], (lerp(spec['hxy'][0], 540, 0.4), spec['hxy'][1]), clamp(pk / ASK_PUNCH)))
    c = shake_px(c, g - ticks[-1], 6, 0.15)
    items = room(g) + seated_mobsters(skip=spec['hide']) + T.avatar_items(MT, q) \
        + T.avatar_items(spec['style'], qa) + arrow_items(q, g, ticks, c)
    fr = {'cam': c, 'items': items, **wlook()}
    fr['_dbg'] = {'milo': face_px(c, MT, q), 'asker': face_px(c, spec['style'], qa)}
    return fr


def _s05_b(g):
    return _ask(g, ASK_B, (CUE['w_boss'], CUE['w_twitch5a'] - 0.1), TW11, CUE['s05_b2'])


def _s05_d(g):
    return _ask(g, ASK_D, (CUE['s05_b3'], CUE['w_mayor'] + 0.32), TW12, CUE['s05_b3'])


def _s05_f(g):
    """'Invade Canada?' - a third mobster (left side, wider angle), double twitch."""
    return _ask(g, ASK_F, (MAYOR_OUT - 0.1, CUE['w_canada'] + 0.4), TW1314, MAYOR_OUT)


# ================================================================== S05 C: yacht flash cut
SEA_CAM = S.CAMS['sea']
YACHT_SCALE = 1.0


def _s05_c(g):
    te = g - CUE['fx_s05_boom']
    c = zoom(SEA_CAM, punch(te, 3 * F, 0.1))
    c = shake_px(c, te, 26, 0.5)
    items = S.sea_items(g) + TW.yacht(S.SEA['yacht'], S.SEA['yacht_yaw'], YACHT_SCALE, t=g,
                                      t_explode=te if te >= 0 else None, seed=2)
    ov = []
    if te >= 0:
        ov.append(flash_ov(te, 'white', 0.9))
    fr = {'cam': c, 'items': items, **S.sea_look(), 'overlay': ov}
    fr['_dbg'] = {'yacht': pt_px(c, S.SEA['blast'], 6.0)}
    return fr


# ================================================================== S05 E: mayor flash cut
MAYOR_CAM_POS = S.CAMS['mayor']['pos']
MAYOR_FOV = 46.0
MAYOR_HXY = (560, 400)
CASE_DROP = 0.10                   # s of fall before the slap
CASE_OPEN = (0.16, 0.30)           # s after the slap: pops open, cash showing


def _mayor_pose(g):
    tl = g - CUE['fx_s05_briefcase']
    q = T.sit({'pos': S.MAYOR['seat'], 'yaw': S.MAYOR['seat_yaw'], 'face': 'smug' if tl < 2 * F else 'shocked'},
              seat_y=S.MAYOR['seat_y'])
    if tl > 2 * F:
        u = snap(tl - 2 * F, 3 * F, 0.2)
        q['head_pitch'] = -8 * u
        q['lift'] = 0.15 * u
        q.update(arm_l=(70 * u, 30 * u), arm_r=(70 * u, 30 * u), elbow_l=60, elbow_r=60)
    return q


def _s05_e(g):
    tl = g - CUE['fx_s05_briefcase']
    q = _mayor_pose(g)
    q0 = T.sit({'pos': S.MAYOR['seat'], 'yaw': 0}, seat_y=S.MAYOR['seat_y'])
    c = aim(MAYOR_CAM_POS, T.head_center('mayor', q0), MAYOR_FOV, MAYOR_HXY)
    c = zoom(c, punch(tl, 3 * F, 0.1))
    c = shake_px(c, tl, 18, 0.3)
    sp = S.MAYOR['slap']
    items = S.mayor_items(g) + T.avatar_items('mayor', q)
    if tl < 0:
        y = sp[1] + 6.0 * (-tl / CASE_DROP) ** 2
        items += TW.briefcase(pos=(sp[0], y, sp[2]), rot=(-25 * (-tl / CASE_DROP), 0, 0), scale=1.2)
    else:
        ok = smooth((tl - CASE_OPEN[0]) / (CASE_OPEN[1] - CASE_OPEN[0]))
        if ok <= 0:
            sq = 1.0 - 0.25 * math.exp(-tl * 25)
            items += TW.briefcase(m=trans(*sp) @ np.diag([1.0 + (1 - sq), sq, 1.0, 1.0]), scale=1.2)
        else:
            items += TW.briefcase(pos=sp, rot=(0, 0, 0), scale=1.2, open_k=ok)
    ov = []
    if tl >= 0:
        ov.append(fx('pop', tl, xy=pt_px(c, sp), size=220))
        ov.append(fx('shock', tl, xy=pt_px(c, sp), size=260, flat=0.4))
    if tl >= CASE_OPEN[0]:
        ov.append(fx('sparkle', tl - CASE_OPEN[0], xy=add(pt_px(c, sp), (0, -60)), size=120, n=4))
    fr = {'cam': c, 'items': items, **S.mayor_look(), 'overlay': ov}
    fr['_dbg'] = {'mayor': face_px(c, 'mayor', q), 'case': pt_px(c, add(sp, (0, 0.6, 0)), 1.2)}
    return fr


# ================================================================== S05 G: flag flash cut
FLAG_CAM = dict(S.CAMS['flagpole'], fov=34.0)
FLAG_SCALE = 1.3


def _s05_g(g):
    ts = g - CUE['fx_s05_flag']
    c = zoom(FLAG_CAM, 0.04 * smooth((g - FLAG_IN) / 0.8) + punch(ts - 0.3, 3 * F, 0.1))
    base = S.FLAG['pole_base']
    items = S.flagpole_items(g) + TW.flagpole_flag(base, t_swap=ts if ts >= 0 else None, wave=g, scale=FLAG_SCALE,
                                                   height=(S.FLAG['pole_top'][1] + 0.2 - base[1]) / FLAG_SCALE)
    fc = add(S.FLAG['pole_top'], (3.0, -1.5, 0))
    ov = []
    if ts >= 0.3:
        ov.append(fx('sparkle', ts - 0.3, xy=pt_px(c, fc), size=260, n=4))
    fr = {'cam': c, 'items': items, **S.flagpole_look(), 'overlay': ov}
    fr['_dbg'] = {'flag': pt_px(c, fc, 3.0)}
    return fr


# ================================================================== S05 H: dead still
STILL_CAM = S.CAMS['head_close']
STILL_T = 0.5


def _s05_h(g):
    q = milo_head()
    q['blink'] = 0.0
    items = room(STILL_T, motes=False) + T.avatar_items(MT, q)
    fr = {'cam': STILL_CAM, 'items': items, **wlook()}
    fr['_dbg'] = {'milo': face_px(STILL_CAM, MT, q)}
    return fr


def s05(t, g):
    if g < CUE['s05_b2']:
        return _s05_a(g)
    if g < SEA_IN:
        return _s05_b(g)
    if g < CUE['s05_b3']:
        return _s05_c(g)
    if g < MAYOR_IN:
        return _s05_d(g)
    if g < MAYOR_OUT:
        return _s05_e(g)
    if g < FLAG_IN:
        return _s05_f(g)
    if g < FLAG_OUT:
        return _s05_g(g)
    return _s05_h(g)


SHOTS = {'S04': s04, 'S05': s05}
