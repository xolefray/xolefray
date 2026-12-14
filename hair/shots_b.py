"""shots_b.py - ACT B, S03-S04: the landlord.
Owner: ANIMATOR B.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.
Every camera / placement is a module-level constant so the director can nudge a frame.  fr['_dbg'] = probe data.

Milo = 'milo_biz' (cowlick 1).  Room: set_apt living room.  Exterior: set_block.
State handed to Act C: room tilt TILT held, hole=1 (+ debris), Milo brace_up at beam_spot, concrete feet, spike
stretched to TIP_Y, 4 bolts seated (BOLT_YS / BOLT_SCALE, same call as shots_c), neighbour on the toilet at
toilet_spot (phone, panic), landlord by the door (LL_DOOR).

Setups
    S03 A  cut            frontal close, shock_o; record-scratch SNAP ZOOM onto the O mouth ON fx_s03_scratch
    S03 B  s03_b2         low angle up: the stained ceiling patch bulges down + drips (groan on "sagging" =
                          bigger sag + zoom punch); landlord below looks up
    S03 C  s03_b3         medium two-shot: landlord waves the crumpled $20 (rustle on "twenty"), shoves Milo back
                          under the beam; the spike SPROINGS up into the beam (pop)
    S03 D  s03_b4         feet close: chute pours, neat block over the sneakers ON fx_s03_splorch_peak
    S03 E  s03_b5         3/4 low: landlord drills FOUR bolts through the spike into the beam, one pop each
    S04 A  cut            squint close: blank -> squint_grit on "yank", YANK down ON fx_s04_grunt (tip pinned)
    S04 B  s04_b2         EXTERIOR low wide, building fills the frame: jerks sideways ON fx_s04_boom_peak
    (b3 holds S04 B: wobble settles, dust drifts, crack + gap at the base)
    S04 D  s04_b4         SMASH CUT inside (tilted room): Milo deadpan right; drywall bursts ON fx_s04_crash_peak,
                          neighbour drops in on the toilet (squash), panic + phone; flush ON fx_s04_flush
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, trans, rot_x, rot_y, rot_z, scale_m
import toon as T
import props_hr as HR
import props_leg as PL
import set_apt as S
import set_block as B

F = 1.0 / FPS
MB = 'milo_biz'
LL = 'landlord'
NB = 'neighbor'
A = S.APT
BK = B.BLOCK

# ---- continuity with shots_c (Act C) ----
TILT = 2.5
TIP_Y = A['beam_underside_y'] + 0.15
BOLT_YS = (0.34, 0.52, 0.7, 0.88)
BOLT_SCALE = 0.6
MILO_POS = A['beam_spot']
NB_TOILET = A['toilet_spot']
NB_YAW = 15.0
LL_DOOR = (4.6, 0.0, -3.2)
LL_DOOR_YAW = -140.0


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
    """0 -> 1 in dur with overshoot, settles."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return (1 + amt) * (1 - (1 - u) ** 2)
    u = t - dur
    return 1.0 + amt * math.exp(-u * 12.0) * math.cos(u * 30.0)


def punch(t, dur=4 * F, amt=0.2):
    if t <= 0:
        return 0.0
    if t < dur:
        return amt * (t / dur)
    u = t - dur
    return amt * math.exp(-u * 7.0) * math.cos(u * 18.0)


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
    """camera at pos, fov, target solved so that world point pt lands on screen xy."""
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


def tw(p, tilt):
    M = S.tilt_m(tilt)
    return tuple(float(v) for v in (np.asarray(M) @ np.r_[np.asarray(p, float)[:3], 1.0])[:3])


def face_px(c, style, pose, tilt=0.0):
    M, size = T.part_matrices(style, pose)['head']
    M = np.asarray(S.tilt_m(tilt)) @ np.array(M)
    hc = M[:3, 3]
    up = M[:3, 1] / (np.linalg.norm(M[:3, 1]) + 1e-9)
    k = 0.5 * float(size[1])
    p = project(c, tuple(hc))
    a = project(c, tuple(hc + up * k))
    b = project(c, tuple(hc - up * k))
    return (round(p[0]), round(p[1]), round(math.hypot(a[0] - b[0], a[1] - b[1])))


def facing(c, style, pose, tilt=0.0):
    """100 * cos(face direction vs direction to the lens): >= 70 reads."""
    hc = np.array(tw(T.head_center(style, pose), tilt))
    v = np.array(c['pos']) - hc
    v /= np.linalg.norm(v)
    return (round(100 * float(np.dot(np.array(T.face_forward(style, pose)), v))), 0)


def pt_px(c, xyz, size_units=0.0, tilt=0.0):
    xyz = tw(xyz, tilt)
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


def xf_items(items, M):
    """run items through a 4x4 (like set_apt.tilt_items)."""
    out = []
    M = np.asarray(M, float)
    for it in items:
        n = dict(it)
        if n.get('billboard'):
            p = np.asarray(n.get('pos', np.asarray(n.get('m', np.eye(4)))[:3, 3]), float)
            n['pos'] = tuple((M @ np.r_[p[:3], 1.0])[:3])
            n.pop('m', None)
        else:
            m = n.pop('m', None)
            if m is None:
                from engine import mat_trs
                m = mat_trs(n.pop('pos', (0, 0, 0)), n.pop('rot', (0, 0, 0)))
            n['m'] = M @ np.asarray(m, float)
        out.append(n)
    return out


def key_from(c, side=0.35):
    r, u, d = _axes(c)
    f = (np.array(c['target'], float) - np.array(c['pos'], float)) / d
    v = f * 0.75 + r * side - np.array([0.0, 1.0, 0.0])
    return tuple(v / np.linalg.norm(v))


def llook(g, c, center=None, radius=16, amb=1.0, key=1.0, bloom=0.1, vig=0.3):
    lk = S.living_look(g, center=center if center is not None else MILO_POS, radius=radius)
    lk = {k: (dict(v) if isinstance(v, dict) else v) for k, v in lk.items()}
    lk['light'].update(dir=key_from(c), ambient=lk['light']['ambient'] * amb, key=lk['light']['key'] * key)
    lk['post'].update(bloom=bloom, vignette=vig)
    return lk


def room_frame(g, c, actors, dbg, ov=(), tilt=0.0, hole=0, extra=(), center=None, **lk):
    items = S.living_items(g, c, tilt=tilt, hole=hole) + S.tilt_items(actors, tilt) + list(extra)
    return {'cam': c, 'items': items, **llook(g, c, center=center, **lk), 'overlay': list(ov), '_dbg': dbg}


# ================================================================== the cast
MILO_A = (-0.35, 0.0, 1.7)            # where Milo stands before the landlord shoves him under the beam
SAG_POS = (0.25, A['ceiling_y'], 1.75)
SAG_SIZE = 3.2
LL_B = (1.35, 0.0, 2.8)                 # landlord in S03 b2/b3 (front-right of Milo)
LL_B_YAW = -35.0


def stretch_for(q, tip_y=TIP_Y):
    st0 = dict(q, cowlick_stretch=1.0)
    b = T.cowlick_frame(MB, st0, 0.0)[:3, 3]
    tip = T.cowlick_tip(MB, st0)
    return (tip_y - b[1]) / max(1e-3, tip[1] - b[1])


def milo_q(g, pos=MILO_POS, face='blank', brace=True, feet=True, stretch=True, **kw):
    q = {'pos': pos, 'yaw': 0.0, 'face': face, 'cowlick': 1, 'blink': blink_at(g, 3.3, 0.7)}
    if feet:
        q['concrete_feet'] = True
    if brace:
        q = T.brace_up(q, 1.0)
        q['face'] = face
    q.update(kw)
    if stretch is True:
        q['cowlick_stretch'] = stretch_for(q)
    elif stretch:
        q['cowlick_stretch'] = float(stretch)
    return q


BRACE_Q0 = milo_q(0.0)                 # reference pose: bolts live in its spike frame (pinned in the beam)
BOLT_FRAME = T.cowlick_frame(MB, BRACE_Q0, 0.0)
BOLT_H = T.cowlick_len(MB, BRACE_Q0)


def bolt_items(ks):
    return HR.bolts(ks, BOLT_FRAME, h=BOLT_H, scale=BOLT_SCALE, ys=BOLT_YS)


def bolt_head(i):
    """world point of seated bolt i's head (front of the spike)."""
    d = np.array([0, 0.12, -1.0])
    d /= np.linalg.norm(d)
    xs = (-0.08, 0.08, -0.08, 0.08)
    p = np.array([xs[i], BOLT_YS[i] * BOLT_H, 0.0]) - d * 0.45 * BOLT_SCALE
    return tuple((BOLT_FRAME @ np.r_[p, 1.0])[:3])


NB_PHONE_Y = 4.0                       # rig default 3.75 (phone sat in the caption band in the drop shot)


def neighbor_q(g, pos=NB_TOILET):
    q = T.toilet_sit({'pos': (pos[0], 0.0, pos[2] + 0.2), 'yaw': NB_YAW, 'sweat': 1, 'sweat_t': g,
                         'blink': blink_at(g, 2.3, 1.4)}, seat_y=HR.TOILET_SEAT, t=g)
    j = 0.02 * math.sin(2 * math.pi * 7 * float(g))
    for sd, sx in (('l', -0.1), ('r', 0.1)):           # phone held a touch higher than the rig default
        q = T.reach(q, sd, T._body_pt(NB, q, sx, NB_PHONE_Y + j, 0.95), NB)
        q['hand_' + sd] = 'fist'
    return q


def neighbor_items(g, flush_t=None):
    q = neighbor_q(g)
    return (HR.toilet(NB_TOILET, NB_YAW, flush_t=flush_t) + T.avatar_items(NB, q)
            + PL.smartphone(m=T.phone2_frame(NB, q), content='feed', scroll=g * 0.4)), q


# ================================================================== S03 A: record scratch snap zoom
CAM_3A_POS = add(MILO_A, (1.2, 4.75, 10.0))
CAM_3A_FOV0 = 34.0
CAM_3A_ZOOM = 0.5                      # fov x (1 - this) after the snap
CAM_3A_XY0 = (540, 800)                # mouth on screen before the snap
CAM_3A_XY1 = (540, 690)                # after
SNAP_3A = 3 * F


def _milo_a_q(g, face='shock_o'):
    q = {'pos': MILO_A, 'yaw': 8.0, 'face': face, 'cowlick': 1, 'blink': 0.0, 'mouth': 1.0}
    return q


def mouth_pt(q):
    hc = np.array(T.head_center(MB, q))
    return tuple(hc + np.array([0.0, -0.2, 0.3]))


def _s03_a(g):
    ts = g - CUE['fx_s03_scratch']
    q = _milo_a_q(g)
    tsh = g - CUT['S03'][0]
    q['head_pitch'] = -4.0 * snap(ts, 3 * F, 0.3)
    q['bend'] = -3.0 * snap(ts, 3 * F, 0.3)
    k = snap(ts, SNAP_3A, 0.1)
    mp = mouth_pt(q)
    c = aim(CAM_3A_POS, mp, CAM_3A_FOV0 * (1 - CAM_3A_ZOOM * k), lerp(CAM_3A_XY0, CAM_3A_XY1, clamp(k)))
    c = zoom(c, 0.03 * smooth((ts - 0.15) / 0.75))
    c = shake_px(c, ts, 16, 0.35, freq=23)
    actors = T.avatar_items(MB, q)
    ov = [fx('speed', ts, dir='radial', strength=0.8, xy=project(c, mp)[:2])] if 0 <= ts < 0.5 else []
    dbg = {'milo': face_px(c, MB, q), 'mouth': pt_px(c, mp), 'tip': pt_px(c, T.cowlick_tip(MB, q)),
           'fwd': facing(c, MB, q)}
    return room_frame(g, c, actors, dbg, ov, center=MILO_A)


# ================================================================== S03 B: the sag, landlord looks up
CAM_3B_POS = (2.6, 3.2, 12.5)
CAM_3B_FOV = 46.0
CAM_3B_XY = (440, 560)                 # sag low point on screen
CAM_3B_PUSH = 0.07
SAG_K0 = 0.45
GROAN_PUNCH = 0.1


def sag_k(g):
    tg = g - CUE['fx_s03_groan']
    base = SAG_K0 + 0.15 * smooth((g - CUE['s03_b2']) / 1.1)
    if tg > 0:
        base = 0.6 + 0.4 * snap(tg, 5 * F, 0.15)
    return base


SAG_BELLY = 1.3                        # extra downward stretch of the bulge (fat belly)
SAG_RECOLOR = {HR.DRYWALL: (212, 186, 140), (226, 214, 190): (150, 102, 52), HR.STAIN: (112, 72, 34),
               HR.STAIN_L: (168, 120, 66), (172, 124, 70): (98, 62, 28)}
DRIP_COL = (120, 84, 44)
DRIP_PER = 0.42                         # s between big brown drips


def sag_items(g):
    k = sag_k(g)
    raw = HR.ceiling_sag(k, t=g, pos=SAG_POS, size=SAG_SIZE, drips=False, fall=A['ceiling_y'])
    out = []
    for it in raw:                      # water-stained, not a light fitting: brown rings, no glow, dark halo
        n = dict(it)
        if n.get('color') in SAG_RECOLOR:
            n['color'] = SAG_RECOLOR[n['color']]
        if 'emit' in n:
            n['emit'] = 0.0
        if n.get('alpha') is not None and n.get('mesh_key') == ('toon', 'disc'):
            n['alpha'] = 0.75
            n['color'] = (150, 104, 56)
        out.append(n)
    p = SAG_POS
    M = trans(*p) @ scale_m(1.0, SAG_BELLY, 1.0) @ trans(-p[0], -p[1], -p[2])
    out = xf_items(out, M)
    # big dark stain halo on the ceiling plane round the bulge
    out.append(dict(T._mesh(T._disc_geo(), trans(p[0], p[1] - 0.01, p[2]) @ rot_x(90)
                            @ scale_m(SAG_SIZE * 0.85, SAG_SIZE * 0.85, 0.01), (176, 132, 82)), cast=False, alpha=0.55))
    if k > 0.3:                         # fat brown drips from the low point
        D = SAG_SIZE * 0.32 * k * SAG_BELLY
        low = np.array([p[0], p[1] - D, p[2]])
        for j in range(3):
            u = ((g + j * DRIP_PER / 3) % DRIP_PER)
            if u < 0.12:
                s = u / 0.12
                q = low + np.array([0, -0.1 * s, 0])
                out.append(HR._gem(trans(*q) @ scale_m(1, 1.5, 1), 0.2 * (0.4 + 0.6 * s), DRIP_COL))
            else:
                w = u - 0.12
                y = 0.5 * 26 * w * w
                if y < low[1] - 0.2:
                    out.append(HR._gem(trans(*(low + np.array([0, -0.2 - y, 0]))) @ scale_m(0.8, 1.9, 0.8), 0.18, DRIP_COL))
    return out


def _ll_up_q(g, pos=LL_B, yaw=LL_B_YAW):
    tb = g - CUE['s03_b2']
    up = smooth((tb - 0.25) / 0.3)
    return {'pos': pos, 'yaw': yaw, 'face': 'worried', 'head_pitch': -26.0 * up, 'head_yaw': 10.0,
            'look': (0.0, 0.5 * up), 'blink': blink_at(g, 2.8, 0.2), 'arm_l': (10, 8), 'arm_r': (10, 8)}


def _s03_b(g):
    tb = g - CUE['s03_b2']
    tg = g - CUE['fx_s03_groan']
    low = add(SAG_POS, (0, -0.32 * SAG_SIZE * sag_k(g), 0))
    c = aim(CAM_3B_POS, low, CAM_3B_FOV, CAM_3B_XY)
    c = zoom(c, CAM_3B_PUSH * smooth(tb / 1.7) + punch(tg, 4 * F, GROAN_PUNCH))
    c = shake_px(c, tg, 7, 0.5, freq=13)
    ql = _ll_up_q(g)
    qm = milo_q(g, pos=MILO_A, face='shock_o', brace=False, feet=False, stretch=False, mouth=0.5,
                head_pitch=-14.0, look=(0.0, 0.5))
    actors = T.avatar_items(LL, ql) + T.avatar_items(MB, qm) + sag_items(g)
    dbg = {'ll': face_px(c, LL, ql), 'milo': face_px(c, MB, qm), 'sag': pt_px(c, low, 0.6),
           'fwdL': facing(c, LL, ql)}
    return room_frame(g, c, actors, dbg, center=MILO_A)


# ================================================================== S03 C: $20 + shove under the beam
CAM_3C_POS = (-0.2, 4.6, 10.8)
CAM_3C_FOV = 40.0
CAM_3C_PT = (0.6, 5.0, 1.2)
CAM_3C_XY = (530, 600)
CAM_3C_PUSH = 0.05
LL_C = (1.25, 0.0, 2.4)
LL_C_YAW = -40.0
W_PROP = 20.92                          # placeholder overwritten below from words.json
SHOVE_T0 = 0.0                          # set below
SHOVE_DUR = 0.42
BILL_K = 0.6                            # bill hand: fraction of the way from Milo's head to the landlord's
SPROING_DUR = 4 * F


def _word(word, shot):
    import json
    import os
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audio', 'words.json')) as f:
        ws = json.load(f)
    for w in ws:
        if w.get('shot') == shot and w['w'].strip('.,!?—"“” ').lower() == word:
            return float(w['s'])
    raise KeyError(word)


W_PROP = _word('prop', 'S03')
W_UP = _word('up', 'S03')
W_YANK = _word('yank', 'S04')
W_STILL = _word('still', 'S04')
SHOVE_T0 = W_PROP - 0.05               # landlord shoves on "prop"
SPROING_T = W_UP                        # spike tip slams up into the beam on "up"


def _milo_c_q(g):
    ts = g - SHOVE_T0
    k = smooth(ts / SHOVE_DUR)
    pos = lerp(MILO_A, MILO_POS, k)
    tsp = g - SPROING_T
    q = milo_q(g, pos=pos, face='shock_o' if k < 0.5 else 'blank', brace=tsp > 0, feet=False, stretch=False,
               mouth=0.4)
    q['bend'] = q.get('bend', 0.0) - 8.0 * math.sin(math.pi * clamp(ts / SHOVE_DUR))   # rocks back from the shove
    if tsp > 0:
        s_full = stretch_for(q)
        q['cowlick_stretch'] = 1.0 + (s_full - 1.0) * snap(tsp, SPROING_DUR, 0.18)
        q['face'] = 'blank'
    if k < 0.5:
        q['look'] = (0.5, 0.1)
    return q


def _ll_c_q(g):
    tb = g - CUE['s03_b3']
    ts = g - SHOVE_T0
    k = smooth(ts / SHOVE_DUR)
    pos = lerp(LL_C, add(LL_C, (-0.35, 0.0, -0.9)), k)
    q = T.wave_bill({'pos': pos, 'yaw': LL_C_YAW, 'face': 'smug', 'blink': blink_at(g, 2.7, 0.9),
                     'head_yaw': 18.0}, t=g)
    qm0 = _milo_c_q(g)
    hm = np.array(T.head_center(MB, qm0))
    hl = np.array(T.head_center(LL, dict(q, pos=pos)))
    w = math.sin(2 * math.pi * 3.0 * g)
    bh = hm + (hl - hm) * BILL_K + np.array([0.0, -0.55 - 0.75 * k + 0.06 * w, 0.55 + 0.3 * k])
    q = T.reach(q, 'r', tuple(bh), LL)
    q['hand_r'] = 'fist'
    ka = smooth((ts + 0.2) / 0.16)       # left mitt swings from his hip onto Milo's shoulder for the shove
    rest = np.array(T._body_pt(LL, q, -0.55, 2.9, 0.25))
    sh = np.array(T.head_center(MB, qm0)) + np.array([0.35, -0.95, 0.15])
    q = T.reach(q, 'l', tuple(rest + (sh - rest) * ka), LL)
    q['hand_l'] = None if ka > 0.5 else 'fist'
    q['bend'] = 6.0 * math.sin(math.pi * clamp(ts / SHOVE_DUR))
    return q


def _s03_c(g):
    tb = g - CUE['s03_b3']
    tr = g - CUE['fx_s03_rustle']
    tsp = g - SPROING_T
    c = aim(CAM_3C_POS, CAM_3C_PT, CAM_3C_FOV, CAM_3C_XY)
    c = zoom(c, CAM_3C_PUSH * smooth(tb / 2.3) + punch(tr, 4 * F, 0.06) + punch(tsp, 3 * F, 0.06))
    c = shake_px(c, tsp, 10, 0.3, freq=22)
    qm = _milo_c_q(g)
    ql = _ll_c_q(g)
    wave = clamp(1.0 - 0.6 * smooth((tr - 0.9) / 0.5)) if tr > 0 else 0.25
    bill = HR.bill_20(T.bill_frame(LL, ql) @ trans(0, -0.05, 0.05) @ rot_y(-LL_C_YAW * 0.5), crumple=0.45,
                      t=g, wave=wave)
    actors = T.avatar_items(MB, qm) + T.avatar_items(LL, ql) + bill + sag_items(g)
    ov = []
    if tsp >= 0:
        ov.append(fx('pop', tsp, xy=pt_px(c, T.cowlick_tip(MB, qm)), size=110))
    if tr >= 0:
        bp = np.array(T.bill_frame(LL, ql)[:3, 3]) + np.array([0, 0.35, 0])
        ov.append(fx('sparkle', tr, xy=pt_px(c, tuple(bp)), size=90, n=3))
    dbg = {'milo': face_px(c, MB, qm), 'll': face_px(c, LL, ql),
           'bill': pt_px(c, tuple(T.bill_frame(LL, ql)[:3, 3]), 0.56), 'tip': pt_px(c, T.cowlick_tip(MB, qm)),
           'fwdM': facing(c, MB, qm), 'fwdL': facing(c, LL, ql)}
    return room_frame(g, c, actors, dbg, ov)


# ================================================================== S03 D: the concrete block
CAM_3D_POS = (1.7, 2.6, 6.9)
CAM_3D_FOV = 42.0
CAM_3D_PT = (0.0, 0.35, 0.1)
CAM_3D_XY = (470, 820)
CAM_3D_PUSH = 0.05
CHUTE_SRC = (2.6, 3.3, 2.0)
POUR_LEAD = 0.16                       # concrete starts falling this long before the splorch peak
SET_DUR = 0.4                          # mound -> crisp block


def _block_k(g):
    tp = g - CUE['fx_s03_splorch_peak']
    if tp < -POUR_LEAD * 0.4:
        return -1.0
    if tp < 0:
        return 0.5 * (tp + POUR_LEAD * 0.4) / (POUR_LEAD * 0.4)
    return 0.5 + 0.5 * smooth(tp / SET_DUR)


def _s03_d(g):
    tb = g - CUE['s03_b4']
    tp = g - CUE['fx_s03_splorch_peak']
    kb = _block_k(g)
    q = milo_q(g, feet=kb >= 1.0)
    c = aim(CAM_3D_POS, CAM_3D_PT, CAM_3D_FOV, CAM_3D_XY)
    c = zoom(c, CAM_3D_PUSH * smooth(tb / 1.9) + punch(tp, 3 * F, 0.12))
    c = shake_px(c, tp, 22, 0.4, freq=17)
    actors = T.avatar_items(MB, q)
    cb, size, yaw = T.concrete_box(MB, dict(q, concrete_feet=True))
    floor_c = (cb[0], 0.0, cb[2])
    if 0 <= kb < 1.0:
        actors += HR.concrete_block(kb, floor_c, size=size, yaw=yaw)
    pour = clamp((tp + POUR_LEAD) / 0.06) * (1 - smooth((tp - 0.35) / 0.3))
    actors += HR.concrete_chute(g, CHUTE_SRC, floor_c, k=pour, width=1.0, drop=1.5)
    ov = []
    if tp >= 0:
        ov.append(fx('pop', tp, xy=pt_px(c, add(floor_c, (0, 0.7, 0))), size=200))
        ov.append(fx('dust', tp, xy=pt_px(c, add(floor_c, (0, 0.05, 0.6))), size=260))
    dbg = {'block': pt_px(c, floor_c, size[1]), 'block_top': pt_px(c, add(floor_c, (0, size[1], 0))),
           'knee': pt_px(c, T.knee_point(MB, q, 'r')), 'chute': pt_px(c, CHUTE_SRC)}
    return room_frame(g, c, actors, dbg, center=floor_c)


# ================================================================== S03 E: drill + 4 bolts
CAM_3E_POS = (-1.2, 3.7, 9.0)
CAM_3E_FOV = 38.0
CAM_3E_PT = (0.45, 5.15, 0.3)
CAM_3E_XY = (400, 640)
CAM_3E_PUSH = 0.03
LL_E = (1.3, 0.0, 1.3)
LL_E_YAW = -75.0
BOLT_T0 = 0.06                          # first bolt starts this long after fx_s03_drill
BOLT_GAP = 0.36                          # s between bolt seats
BOLT_SPIN = 0.2                          # s to spin in
DRILL_DIR = (0.78, -0.5, 0.38)         # from the bolt head back toward the grip (drill points the other way)


def bolt_seat_t(i):
    return CUE['fx_s03_drill'] + BOLT_T0 + BOLT_SPIN + i * BOLT_GAP


def bolt_ks(g):
    ks = []
    for i in range(4):
        ts = bolt_seat_t(i)
        u = g - (ts - BOLT_SPIN)
        if u < 0:
            ks.append(None)
        elif g < ts:
            ks.append(u / BOLT_SPIN)
        else:
            ks.append(1.0 + (g - ts))
    return ks


def _drill_target(g):
    """bolt head the drill is on (moves to the next after each pop)."""
    for i in range(4):
        if g < bolt_seat_t(i) + 0.08:
            k = bolt_ks(g)[i]
            back = 0.0 if k is None else 0.0
            if k is None or k < 0:
                return bolt_head(i), -1.0
            return bolt_head(i), k
    return bolt_head(3), 2.0


def _drill_m(head, back=0.0):
    """drill matrix with the bit tip on `head` (+ back along the drill axis)."""
    z = -np.array(DRILL_DIR, float)
    z /= np.linalg.norm(z)
    y = np.array([0.0, 1.0, 0.0]) - z * z[1]
    y /= np.linalg.norm(y)
    x = np.cross(y, z)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = x, y, z
    tip = np.array(head) - z * back
    M[:3, 3] = tip - z * 1.48 - y * 0.42
    return M


def _s03_e(g):
    tb = g - CUE['s03_b5']
    td = g - CUE['fx_s03_drill']
    qm = milo_q(g, face='blank')
    ks = bolt_ks(g)
    head, k = _drill_target(g)
    if td < 0:
        back = 0.9 * (1 - smooth((tb) / 0.12)) + 0.35
    else:
        # drill rides in with each bolt (bolt spins in from 1.6 out)
        kk = clamp(k) if k >= 0 else 0.0
        back = 1.6 * BOLT_SCALE * (1 - ease_out(kk)) if k < 1.0 else 0.08
    M = _drill_m(head, back)
    grip = M[:3, 3]
    ql = {'pos': LL_E, 'yaw': LL_E_YAW, 'face': 'smug', 'head_yaw': 30.0, 'head_pitch': -12.0,
          'blink': blink_at(g, 2.6, 0.4), 'look': (-0.3, 0.3)}
    ql = T.reach(ql, 'r', tuple(grip), LL)
    ql.update(arm_l=(6.0, 8.0), elbow_l=18.0)        # off arm hangs relaxed
    ql['hand_r'] = ql['hand_l'] = 'fist'
    rev = 1.0 if 0 <= td < 1.75 else 0.3 * clamp((tb) / 0.1)
    c = aim(CAM_3E_POS, CAM_3E_PT, CAM_3E_FOV, CAM_3E_XY)
    pk = 0.0
    for i in range(4):
        pk += punch(g - bolt_seat_t(i), 2 * F, 0.035)
    c = zoom(c, CAM_3E_PUSH * smooth(tb / 1.9) + pk)
    for i in range(4):
        c = shake_px(c, g - bolt_seat_t(i), 9, 0.2, freq=25, seed=i)
    c = shake_px(c, td, 2.5, 1.6, freq=30)            # drill buzz
    actors = (T.avatar_items(MB, qm) + T.avatar_items(LL, ql) + bolt_items(ks)
              + HR.power_drill(m=M, t=g, rev=rev) + sag_items(g))
    ov = []
    for i in range(4):
        ti = g - bolt_seat_t(i)
        if 0 <= ti < 0.35:
            ov.append(fx('pop', ti, xy=pt_px(c, bolt_head(i)), size=80))
    dbg = {'milo': face_px(c, MB, qm), 'll': face_px(c, LL, ql), 'b0': pt_px(c, bolt_head(0), 0.3),
           'b3': pt_px(c, bolt_head(3), 0.3), 'tip': pt_px(c, T.cowlick_tip(MB, qm)),
           'fwdM': facing(c, MB, qm), 'fwdL': facing(c, LL, ql),
           'grip_err': (round(100 * float(np.linalg.norm(np.array(T.hand_world(LL, ql, 'r')) - grip))), 0)}
    return room_frame(g, c, actors, dbg, ov)


BOLTS_DONE = (5.0, 5.0, 5.0, 5.0)


# ================================================================== S04 A: squint + yank
CAM_4A_POS = (0.35, 4.85, 9.6)
CAM_4A_FOV = 33.0
CAM_4A_PT = (0.0, 4.72, 0.0)
CAM_4A_XY = (530, 800)
CAM_4A_PUSH = 0.04
YANK_ANT = 0.18                         # anticipation (rise) before the yank


def _milo_4a_q(g):
    ty = g - CUE['fx_s04_grunt']
    tq = g - (W_YANK - 0.05)
    face = 'squint_grit' if tq > 0 else 'blank'
    if ty < -YANK_ANT:
        q = milo_q(g, face=face)
        if tq > 0:
            q['blink'] = 0.0
        return q
    if ty < 0:                          # anticipation: braces up, chin lifts
        u = (ty + YANK_ANT) / YANK_ANT
        q = milo_q(g, face='squint_grit', head_pitch=-8.0 - 6.0 * smooth(u))
        q['blink'] = 0.0
        return q
    k = clamp(snap(ty, 4 * F, 0.15), 0, 1.15)
    q = T.yank_down({'pos': MILO_POS, 'yaw': 0.0, 'face': 'squint_grit', 'cowlick': 1, 'concrete_feet': True},
                    min(k, 1.0), MB, tip_y=TIP_Y)
    j = math.sin(ty * 2 * math.pi * 11) * clamp(ty / 0.1)     # straining tremble
    q['head_roll'] = 1.5 * j
    q['bend'] = q.get('bend', 0.0) + 1.0 * j
    return q


def _s04_a(g):
    tc = g - CUT['S04'][0]
    ty = g - CUE['fx_s04_grunt']
    q = _milo_4a_q(g)
    c = aim(CAM_4A_POS, CAM_4A_PT, CAM_4A_FOV, CAM_4A_XY)
    c = zoom(c, CAM_4A_PUSH * smooth(tc / 1.6) + punch(ty, 3 * F, 0.06))
    c = shake_px(c, ty, 14, 0.5, freq=21)
    actors = T.avatar_items(MB, q) + bolt_items(BOLTS_DONE)
    ov = [fx('speed', ty, dir='down', strength=0.7)] if 0 <= ty < 0.45 else []
    dbg = {'milo': face_px(c, MB, q), 'tip': pt_px(c, T.cowlick_tip(MB, q)), 'b3': pt_px(c, bolt_head(3)),
           'fwd': facing(c, MB, q)}
    return room_frame(g, c, actors, dbg, ov)


# ================================================================== S04 B/C: exterior BOOM
CAM_4B_POS = (3.0, 6.0, 40.0)
CAM_4B_FOV = 50.0
CAM_4B_PT = BK['building_base']         # building base centre
CAM_4B_XY = (530, 1430)
CAM_4B_PUSH = 0.03
BOOM_LEAD = 0.08                        # jerk starts this long before the boom peak (mid-snap ON the peak)
BOOM_PUNCH = 0.08
SHIFT_AMP = 1.5                         # exterior jerk exaggerated (x BLOCK shift_dx) so it reads on a phone
CAM_4C_POS = (0.5, 6.0, 30.0)
CAM_4C_FOV = 40.0
CAM_4C_PT = (6.6, 8.0, -8.0)           # the dark gap between the shifted building and the shop
CAM_4C_XY = (720, 640)
CAM_4C_PUSH = 0.05


def _boom_t():
    return CUE['fx_s04_boom_peak'] - BOOM_LEAD


def _ext(g, c, extra_dust=True, sedan=False):
    tb = _boom_t()
    sh = SHIFT_AMP * B.jerk_k(g, tb)
    wb = 1.5 * B.jerk_wobble(g, tb)
    items = B.block_items(g, cam=c, shift=sh, wobble=wb, sign=False, sedan=sedan, atm=True)
    tau = g - CUE['fx_s04_boom_peak']
    if tau >= 0 and extra_dust:
        base = add(BK['building_base'], (BK['shift_dx'] * sh, 0.4, 0.8))
        items += HR.dust_burst(tau, base, width=20.0, size=3.0)
    lk = B.block_look(g, center=BK['building_base'], radius=60)
    lk['post'] = dict(lk['post'], bloom=0.14)
    return items, lk


def _s04_b(g):
    tb = g - CUE['s04_b2']
    tau = g - CUE['fx_s04_boom_peak']
    c = aim(CAM_4B_POS, CAM_4B_PT, CAM_4B_FOV, CAM_4B_XY)
    c = zoom(c, CAM_4B_PUSH * smooth(tb / 2.4) + punch(tau, 3 * F, BOOM_PUNCH))
    c = shake_px(c, tau, 34, 0.75, freq=15)
    items, lk = _ext(g, c)
    ov = []
    if tau >= 0:
        ov.append(fx('flash', tau, color='white', alpha=0.35))
        if tau < 0.5:
            ov.append(fx('speed', tau, dir='radial', strength=0.6, xy=(520, 700)))
    bb = BK['building_base']
    dbg = {'base_l': pt_px(c, add(bb, (-9, 0, 0))), 'base_r': pt_px(c, add(bb, (9, 0, 0))),
           'roof': pt_px(c, add(bb, (0, 30.0, 0))), 'tank': pt_px(c, add(bb, (0, 42.0, -3)))}
    return {'cam': c, 'items': items, **lk, 'overlay': ov, '_dbg': dbg}


# ================================================================== S04 D: neighbour drops in on the toilet
CAM_4D_POS = (-2.5, 2.6, 10.5)
CAM_4D_FOV = 47.0
CAM_4D_PT = None                        # = neighbour head (seated, tilted)
CAM_4D_XY = (330, 840)
CAM_4D_PUSH = 0.05
DROP_DUR = 0.3                          # ceiling -> floor
LAND_SQ = 0.22                          # squash amount on landing
HOLE_O = (NB_TOILET[0], A['ceiling_y'], NB_TOILET[2])
FLUSH_PUNCH = 0.07
BURST_SIZE = 0.65
BURST_OFF = (0.0, 0.0, -0.8)            # puffs a bit behind the neighbour so they never cover his face


NB_HEAD = tw(T.head_center(NB, neighbor_q(0.0)), TILT)


def _drop_y(g):
    tc = g - CUE['fx_s04_crash_peak']
    if tc < 0:
        return None
    if tc < DROP_DUR:
        u = tc / DROP_DUR
        return (A['ceiling_y'] - 0.6) * (1 - u * u)
    return 0.0


def _s04_d(g):
    tb = g - CUE['s04_b4']
    tc = g - CUE['fx_s04_crash_peak']
    tf = g - CUE['fx_s04_flush']
    tl = tc - DROP_DUR
    look_up = smooth((tb - 0.35) / 0.2) * (1 - smooth((tc - 0.6) / 0.25))
    qm = milo_q(g, face='blank', look=(-0.45 * look_up - 0.4 * (tc > 0.6), 0.45 * look_up),
                head_yaw=-12.0 * look_up - 10.0 * smooth((tc - 0.6) / 0.25) * (tc > 0.6))
    c = aim(CAM_4D_POS, NB_HEAD, CAM_4D_FOV, CAM_4D_XY)
    c = zoom(c, CAM_4D_PUSH * smooth(tb / 3.1) + punch(tc, 3 * F, 0.08) + punch(tl, 2 * F, 0.04)
             + punch(tf, 4 * F, FLUSH_PUNCH))
    c = shake_px(c, tc, 30, 0.5, freq=18)
    c = shake_px(c, tl, 16, 0.3, freq=22, seed=1.3)
    actors = T.avatar_items(MB, qm) + bolt_items(BOLTS_DONE)
    actors += T.avatar_items(LL, {'pos': LL_DOOR, 'yaw': LL_DOOR_YAW, 'face': 'worried',
                                  'blink': blink_at(g, 2.5, 0.6)})
    dy = _drop_y(g)
    hole = 1 if tc >= 0 else 0
    extra = []
    qn = None
    if dy is not None:
        nb, qn = neighbor_items(g, flush_t=tf if tf >= 0 else None)
        M = trans(0, dy, 0)
        if tl > 0:                       # squash on landing
            s = LAND_SQ * math.exp(-tl * 9) * math.cos(tl * 26)
            p = NB_TOILET
            M = trans(*p) @ scale_m(1 + 0.6 * s, 1 - s, 1 + 0.6 * s) @ trans(-p[0], -p[1], -p[2])
        actors += xf_items(nb, M)
        if tc < 1.6:
            actors += HR.drywall_burst(tc, add(HOLE_O, BURST_OFF), size=BURST_SIZE, floor=0.0, hole=False)
    else:
        # creaks: plaster dust trickles from the ceiling patch just before the crash
        tt = g - (CUE['fx_s04_crash'] - 0.6)
        if tt > 0:
            for i in range(6):
                u = (tt * 1.6 + i / 6) % 1.0
                extra_p = (HOLE_O[0] + 0.5 * math.sin(i * 2.1), HOLE_O[1] - 0.1 - u * 5.0, HOLE_O[2] + 0.4 * math.cos(i * 1.7))
                actors.append(HR._gem(trans(*extra_p), 0.05, (225, 220, 210)))
    ov = []
    if tc >= 0:
        ov.append(fx('flash', tc, color='white', alpha=0.5))
    if tl >= 0:
        ov.append(fx('dust', tl, xy=pt_px(c, add(NB_TOILET, (0, 0, 0.6)), tilt=TILT), size=260))
    if tf >= 0 and qn is not None:
        ov.append(fx('sweatdrops', tf, xy=pt_px(c, T.head_top(NB, qn), tilt=TILT), size=90))
    dbg = {'milo': face_px(c, MB, qm, TILT), 'tip': pt_px(c, T.cowlick_tip(MB, qm), tilt=TILT),
           'hole': pt_px(c, HOLE_O, tilt=TILT), 'fwdM': facing(c, MB, qm, TILT)}
    if qn is not None:
        dbg['nb'] = face_px(c, NB, qn, TILT) if dy == 0.0 else pt_px(c, add(NB_TOILET, (0, dy + 3.9, 0)), tilt=TILT)
        dbg['fwdN'] = facing(c, NB, qn, TILT)
        dbg['phone'] = pt_px(c, tuple(T.phone2_frame(NB, qn)[:3, 3]), 0.4, tilt=TILT)
    return room_frame(g, c, actors, dbg, ov, tilt=TILT, hole=hole, extra=extra)


# ================================================================== shot functions
def s03(t, g):
    if g < CUE['s03_b2']:
        return _s03_a(g)
    if g < CUE['s03_b3']:
        return _s03_b(g)
    if g < CUE['s03_b4']:
        return _s03_c(g)
    if g < CUE['s03_b5']:
        return _s03_d(g)
    return _s03_e(g)


def s04(t, g):
    if g < CUE['s04_b2']:
        return _s04_a(g)
    if g < CUE['s04_b4']:             # b3 holds the shifted building (wobble settles, dust drifts)
        return _s04_b(g)
    return _s04_d(g)


SHOTS = {'S03': s03, 'S04': s04}
