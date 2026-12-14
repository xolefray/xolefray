"""shots_c.py - ACT C, S06-S07: game over (bust, backseat, jail).
Owner: ANIMATOR C.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.
Every camera / placement is a module-level constant so the director can nudge a frame.  fr['_dbg'] = probe data.

Setups
    S06 A  cut              barricade lot: driver door bangs open ON fx_s06_door, Milo dives out stiff TOWARD the
                            lens, belly-flops and slides (face big), cruisers + strobes behind the car
    S06 B  TASE_CUT         he scrambles up and sprints at the lens; cop (cop_aim + taser) behind him fires on
                            fx_s06_taser, wires HIT ON fx_s06_taser_peak: zap arcs, shake, he locks rigid and
                            timbers over backwards (lands on the b2 cut)
    S06 C  s06_b2           low ground close: rigid horizontal on the asphalt rolled to the lens, vibrating,
                            tased_chew shoving the melted candy bar in ON fx_s06_crunch (zoom punch)
    S06 D  s06_b3           wider + higher: floating HP bar beside him FLAT EMPTY, low-health flash/sliver ON
                            fx_s06_beep. Wanted stars (3, blinking) over all of S06.
    S07 A  cut / s07_b1     cruiser backseat 3/4: mask rolled up, serene smile, cuffed, city sliding past (push)
    S07 B  s07_b2           closer, dreamy slow push, gentle head sway
    S07 C  s07_b3           SMASH CUT: cell door SLAMS shut in his face ON fx_s07_clang_peak (clang_fx, shake)
    S07 D  s07_b4           bunk_tight: jail Milo deadpan, thumbs_mash cuffed from w_mashing to END (mid-jab)
"""
import math

import numpy as np

from timing import CUT, CUE, FPS, END
from engine import project, trans, rot_x, rot_y, rot_z
import toon as T
import props_hx as H
import set_carwash as S

F = 1.0 / FPS
MR = 'milo_robber'
MJ = 'milo_jail'
W = S.WASH
CAMS = S.CAMS


# ================================================================== helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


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


def face_px(c, style, pose):
    """(x, y, size): head centre on screen + head height along the HEAD's own up axis (works lying down)."""
    M, size = T.part_matrices(style, pose)['head']
    M = np.array(M)
    hc = M[:3, 3]
    up = M[:3, 1] / (np.linalg.norm(M[:3, 1]) + 1e-9)
    k = 0.5 * float(size[1])
    p = project(c, tuple(hc))
    a = project(c, tuple(hc + up * k))
    b = project(c, tuple(hc - up * k))
    return (round(p[0]), round(p[1]), round(math.hypot(a[0] - b[0], a[1] - b[1])))


def facing(c, style, pose):
    """(100 * cos of the angle between the face direction and the direction to the lens, 0): >= 70 reads."""
    hc = np.array(T.head_center(style, pose))
    v = np.array(c['pos']) - hc
    v /= np.linalg.norm(v)
    return (round(100 * float(np.dot(np.array(T.face_forward(style, pose)), v))), 0)


def pt_px(c, xyz, size_units=0.0):
    p = project(c, xyz)
    if size_units:
        q = project(c, add(xyz, (0, size_units, 0)))
        return (round(p[0]), round(p[1]), round(abs(p[1] - q[1])))
    return (round(p[0]), round(p[1]))


def fx(name, t, **kw):
    d = {'kind': 'fx', 'name': name, 't': float(t)}
    d.update(kw)
    return d


def _post(lk, bloom=None, vig=None, amb=1.0, key=1.0, ldir=None):
    lk = dict(lk)
    post = dict(lk['post'])
    if bloom is not None:
        post['bloom'] = bloom
    if vig is not None:
        post['vignette'] = vig
    lk['post'] = post
    light = dict(lk['light'], ambient=lk['light']['ambient'] * amb, key=lk['light']['key'] * key)
    if ldir is not None:
        light['dir'] = tuple(float(v) for v in ldir)
    lk['light'] = light
    return lk


def key_from(c, side=0.35):
    """Key light direction that lights a face looking back at camera c (from over the camera, a bit to the left)."""
    r, u, d = _axes(c)
    f = (np.array(c['target'], float) - np.array(c['pos'], float)) / d
    v = f * 0.75 + r * side - np.array([0.0, 1.0, 0.0])
    return tuple(v / np.linalg.norm(v))


def euler_yxz(R):
    """(yaw, pitch, roll) deg with R = Ry(yaw) Rx(pitch) Rz(roll) (engine.mat_trs order)."""
    b = math.asin(clamp(-R[1, 2], -1.0, 1.0))
    c = math.atan2(R[1, 0], R[1, 1])
    a = math.atan2(R[0, 2], R[2, 2])
    return math.degrees(a), math.degrees(b), math.degrees(c)


def lying(q, yaw, twist):
    """Re-orient a lying plank pose (tased: pitch -90) so it spins `twist` deg about its own long axis."""
    R = rot_y(yaw)[:3, :3] @ rot_x(-90.0)[:3, :3] @ rot_y(twist)[:3, :3]
    a, b, c = euler_yxz(R)
    q = dict(q)
    q['yaw'], q['pitch'], q['roll'] = a, b, c
    return q


# ================================================================== S06  barricade lot
CAR_POS = W['car_stop']
CAR_YAW = -90.0                       # nose +Z (out of the wash), driver door on +X
CAR_SPARKLE = 0.45                    # still shiny from S05
CRUISER_R = 1.2                       # ring pushed out a touch around car_stop (room for the plank between)
WANTED_XY = (930, 230)
SEAT = tuple(H.hatchback_seat(CAR_POS, CAR_YAW))


def cruisers(g, c, skip_r=7.5, skip=()):
    out = []
    cx, _, cz = CAR_POS
    cp = np.array(c['pos'])
    for i, s in enumerate(W['cruiser_slots']):
        if i in skip:
            continue
        x, y, z = s['pos']
        p = (cx + (x - cx) * CRUISER_R, 0.0, cz + (z - cz) * CRUISER_R)
        if math.hypot(p[0] - cp[0], p[2] - cp[2]) < skip_r:
            continue
        out += H.cruiser(p, s['yaw'] - 90.0, g, lights=1.0, phase=0.17 * i)
    return out


def lot(g, c, door=1.0, skip=()):
    return (S.wash_items(g, c, police=1.0)
            + H.hatchback(CAR_POS, CAR_YAW, g, sparkle=CAR_SPARKLE, door=door, seed=3, wheel=True)
            + cruisers(g, c, skip=skip))


def plook(g, c, center, radius=18, **kw):
    return _post(S.wash_look('police', g, police=1.0, center=center, radius=radius), ldir=key_from(c), **kw)


def hud_stars(g):
    return H.wanted_stars(3, t=g - CUT['S06'][0], blink=True, xy=WANTED_XY)


def robber(**kw):
    q = {'bump': 1.0, 'face': 'shocked'}
    q.update(kw)
    return q


# ---- A: the dive
DIVE_K_DUR = 0.22                    # crouch-lean -> horizontal
DIVE_LAND = 0.30                     # s after the door: belly hits the asphalt
DIVE_SLIDE = 0.55                    # sliding to a stop
DIVE_P0 = add(SEAT, (1.4, 0.6, -0.3))           # body middle when launching from the door
DIVE_P1 = (6.0, 0.62, 21.6)                     # belly-flop point
DIVE_P2 = (7.4, 0.58, 21.0)
DIVE_YAW = 115.0                                # out of the door, angled toward the lens (rear side of the open door)                     # slid to here
DIVE_APEX = 0.5                                 # extra height of the arc
CAM_A_POS = (15.5, 4.4, 14.5)
CAM_A_FOV = 40.0
CAM_A_PT = (6.0, 1.6, 21.5)                     # aim point (between the door and the landing)
CAM_A_XY = (540, 640)
CAM_A_PUSH = 0.08


def milo_dive(g):
    td = g - CUE['fx_s06_door']
    if td < 0:
        q = T.drive({'pos': (SEAT[0], 0.0, SEAT[2]), 'yaw': CAR_YAW + 90.0, 'bump': 1.0, 'face': 'grit',
                     'look': (0.6, 0.0)}, seat_y=SEAT[1])
        return q, 'drive'
    k = clamp(td / DIVE_K_DUR)
    if td < DIVE_LAND:
        u = td / DIVE_LAND
        p = lerp(DIVE_P0, DIVE_P1, u)
        p = (p[0], p[1] + DIVE_APEX * math.sin(math.pi * u) * (1 - 0.3 * u), p[2])
        face = 'shocked'
    else:
        u = smooth((td - DIVE_LAND) / DIVE_SLIDE)
        u = 1 - (1 - clamp((td - DIVE_LAND) / DIVE_SLIDE)) ** 2
        p = lerp(DIVE_P1, DIVE_P2, u)
        face = 'grit'
    q = T.dive_out(robber(yaw=DIVE_YAW, face=face, mask_tilt=-13 + 9 * math.exp(-max(0, td - DIVE_LAND) * 6)
                          * math.sin(max(0, td - DIVE_LAND) * 30)), k, center=p)
    if td >= DIVE_LAND:
        tl = td - DIVE_LAND
        q['squash'] = 1.0 - 0.12 * math.exp(-tl * 14) * math.cos(tl * 30)
    return q, 'dive'


def _s06_a(g):
    tc = g - CUT['S06'][0]
    td = g - CUE['fx_s06_door']
    q, mode = milo_dive(g)
    door = clamp(snap(td, 3 * F, 0.08), 0, 1.05) if td > 0 else 0.0
    c = aim(CAM_A_POS, CAM_A_PT, CAM_A_FOV, CAM_A_XY)
    c = zoom(c, CAM_A_PUSH * smooth(tc / 0.8))
    c = shake_px(c, td - DIVE_LAND, 18, 0.3)
    items = lot(g, c, door=door)
    if mode == 'drive':
        items = items + T.avatar_items(MR, q)
    else:
        items = items + T.avatar_items(MR, q)
    ov = [hud_stars(g)]
    tl = td - DIVE_LAND
    if 0 <= tl < 0.4:
        pass
    fr = {'cam': c, 'items': items, **plook(g, c, DIVE_P2, amb=1.3, key=1.35), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MR, q), 'fwd': facing(c, MR, q), 'door': pt_px(c, add(SEAT, (1.4, 1.0, 0)), 1.0)}
    return fr


# ---- B: taser
TASE_CUT = 30.50                      # (global) not a cue: half-way between "foot" and "eat"; DIRECTION's b1 split
MILO_B0 = (7.0, 0.0, 21.0)            # feet when the setup starts (scrambling up)
MILO_B_V = 2.2                        # run speed toward the lens (+X)
FALL_AT = 0.12                        # s after the hit: rigid buzz, then timber over backwards
FALL_DUR = 0.28
COP_POS = (1.5, 0.0, 16.2)           # behind the hatchback's tail, behind Milo
COP_STYLE = 'cop1'
COP2_POS = (-4.5, 0.0, 15.0)          # second cop, pistol, further back (background life)
COP2_STYLE = 'cop3'
CAM_B_POS = (16.0, 3.6, 24.0)
CAM_B_FOV = 46.0
CAM_B_PT = (7.8, 4.8, 21.0)            # Milo's head when the wires hit
CAM_B_XY = (460, 560)
CAM_B_FOLLOW = 0.45                   # the camera tilts after the timber fall


def milo_tase_feet(g):
    tb = g - TASE_CUT
    tp = g - CUE['fx_s06_taser_peak']
    trun = min(tb, tb - tp) if tp > 0 else tb
    x = MILO_B0[0] + MILO_B_V * max(0.0, trun)
    return (x, 0.0, MILO_B0[2])


def milo_tase(g):
    tb = g - TASE_CUT
    tp = g - CUE['fx_s06_taser_peak']
    feet = milo_tase_feet(g)
    if tp < 0:
        q = T.sprint(robber(pos=feet, yaw=90.0, face='grit', look=(0.0, 0.1)), tb, speed=2.6)
        q['ground'] = True
        return q
    q = T.tased(robber(pos=feet, yaw=90.0, face='grit'))
    f = clamp((tp - FALL_AT) / FALL_DUR)
    q['pitch'] = -90.0 * f * f
    q['head_pitch'] = -6.0 - 10 * (1 - f)
    q = T.apply_vibrate(q, g, amp=1.0 - 0.3 * f, hz=16)
    return q


def cop_taser(g):
    aimp = add(milo_tase_feet(g), (0, 3.0, 0))
    d = np.array(aimp) - np.array(COP_POS)
    yaw = math.degrees(math.atan2(d[0], d[2]))
    body = yaw + 28.0                       # body turned toward the lens, arms swung onto the target
    pitch = math.degrees(math.atan2(d[1] - 3.6, math.hypot(d[0], d[2])))
    tf = g - CUE['fx_s06_taser']
    q = T.cop_aim({'pos': COP_POS, 'yaw': body, 'face': 'cold'}, COP_STYLE, aim_yaw=yaw - body, aim_pitch=pitch)
    if tf > 0:
        q['bend'] = q.get('bend', 0.0) - 3.0 * math.exp(-tf * 10)     # recoil
    return q


def _s06_b(g):
    tb = g - TASE_CUT
    tp = g - CUE['fx_s06_taser_peak']
    tf = g - CUE['fx_s06_taser']
    q = milo_tase(g)
    qc = cop_taser(g)
    Ml, Mr = T.pistol_frames(COP_STYLE, qc)
    fall = clamp((tp - FALL_AT) / FALL_DUR) if tp > 0 else 0.0
    c = aim(CAM_B_POS, lerp(CAM_B_PT, add(milo_tase_feet(g), (-2.6, 1.0, 0)), CAM_B_FOLLOW * fall * fall),
            CAM_B_FOV, CAM_B_XY)
    c = zoom(c, 0.05 * smooth(tb / 0.4) + punch(tp, 3 * F, 0.12))
    c = shake_px(c, tp, 26, 0.35)
    tl = tp - FALL_AT - FALL_DUR
    c = shake_px(c, tl, 14, 0.2, seed=1.0)
    items = lot(g, c, door=1.0) + T.avatar_items(MR, q) + T.avatar_items(COP_STYLE, qc) + H.taser(Mr)
    ov = [hud_stars(g)]
    if tf >= 0:
        chest = np.array(T.part_matrices(MR, q)['torso'][0])[:3, 3]
        back = tuple(chest - np.array(T.face_forward(MR, q)) * 0.3)
        items += H.taser_wires(H.taser_muzzle(Mr), back, tf, seed=5, fly=CUE['fx_s06_taser_peak'] - CUE['fx_s06_taser'])
        if tp >= 0:
            hip = np.array(T.hip_point(MR, q, 'l')) * 0.5 + np.array(T.hip_point(MR, q, 'r')) * 0.5
            items += H.zap_arcs(tuple(hip), tp, size=2.0, n=5, seed=9)
            if tp < 0.2:
                ov.append(fx('flash', tp, color=(200, 230, 255), alpha=0.5))
    fr = {'cam': c, 'items': items, **plook(g, c, milo_tase_feet(g), amb=1.25, key=1.3), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MR, q), 'fwd': facing(c, MR, q), 'cop': face_px(c, COP_STYLE, qc),
                  'muzzle': pt_px(c, tuple(H.taser_muzzle(Mr)), 0.3)}
    return fr


# ---- C / D: rigid on the asphalt, chewing; HP bar
LIE_FEET = (4.0, 0.0, 18.2)           # lying along the car's flank, feet toward the wash exit, head toward the cruisers
LIE_YAW = 180.0                       # tased: head toward local -Z -> world +Z
LIE_TWIST = 0.0
LIE_HEAD_LIFT = 30.0                  # chin tucked: he strains to look down his body (face toward the feet-end lens)
CHEW_IN = 0.18                        # s before the crunch the bar starts to travel
CHEW_K1 = 0.74                        # fist stops at the chin (bar tip in the mouth, face stays clear)
CHEW_K0 = 0.5                        # bar already up at the chest when b2 opens (in frame), then SHOVED in
CAM_C_POS = (5.9, 6.0, 14.6)          # high over his FEET end looking down along him: face upright on screen
CAM_C_FOV = 28.0
CAM_C_XY = (520, 640)
CAM_D_POS = (6.3, 7.6, 14.6)          # same axis, higher and wider (room for the HP bar right above his head)
CAM_D_FOV = 40.0
CAM_D_XY = (540, 700)
HP_XY = (540, 420)
DOOR_CD = 0.0                         # the driver door has swung shut again (clear of his head)
HP_W = 450


def milo_lying(g, chew=True):
    tb2 = g - CUE['s06_b2']
    tc = g - CUE['fx_s06_crunch']
    if tc < -CHEW_IN:
        k = CHEW_K0 + 0.12 * smooth((g - CUE['s06_b2']) / (CUE['fx_s06_crunch'] - CHEW_IN - CUE['s06_b2']))
    elif tc < 0:
        k = CHEW_K0 + 0.12 + (CHEW_K1 - 0.12 - CHEW_K0) * clamp((tc + CHEW_IN) / CHEW_IN) ** 2
    else:
        k = CHEW_K1
    face = 'grit' if tc < -CHEW_IN - 0.15 else 'eyes_wide'
    base = robber(pos=LIE_FEET, yaw=LIE_YAW, face=face)
    if chew:
        q = T.tased_chew(base, k=k, t=max(0.0, tc), rate=3.2)
        if tc < 0:
            q['mouth_open'] = 0.15 + 0.5 * clamp((tc + CHEW_IN) / CHEW_IN)
    else:
        q = T.tased(base)
    q = lying(q, LIE_YAW, LIE_TWIST)
    q['head_pitch'] = float(q.get('head_pitch', 0.0) or 0.0) + LIE_HEAD_LIFT
    amp = 0.55 if tb2 < 0.25 else 0.4
    q = T.apply_vibrate(q, g, amp=amp, hz=15)
    return q, k


def lying_items(g, c):
    q, k = milo_lying(g)
    items = T.avatar_items(MR, q)
    Mb = T.bar_frame(MR, q, 'r') @ trans(0, -0.17, 0)
    tc = g - CUE['fx_s06_crunch']
    items += H.candy_bar(m=Mb, scale=0.6 * 1.25, melt=1.0, bite=0.35 if tc > 0 else 0.0, t=g)
    hip = np.array(T.hip_point(MR, q, 'l')) * 0.5 + np.array(T.hip_point(MR, q, 'r')) * 0.5
    items += H.zap_arcs(tuple(hip + np.array([0.0, 0.3, 0.7])), g, size=0.7, n=3, seed=21)
    return q, items, Mb


def _s06_c(g):
    tb = g - CUE['s06_b2']
    tc = g - CUE['fx_s06_crunch']
    q, items, Mb = lying_items(g, None)
    hc = T.head_center(MR, q)
    c0 = aim(CAM_C_POS, hc, CAM_C_FOV, CAM_C_XY)
    c = zoom(c0, 0.06 * smooth(tb / 1.9) + punch(tc, 3 * F, 0.10))
    c = shake_px(c, tb, 16, 0.25)
    c = shake_px(c, tc, 12, 0.25, seed=2.0)
    items = lot(g, c, door=DOOR_CD) + items
    ov = [hud_stars(g)]
    if 0 <= tc < 0.3:
        ov.append(fx('pop', tc, xy=pt_px(c, add(T.mouth_point(MR, q), (0.0, 0.9, -0.3))), size=110))
    fr = {'cam': c, 'items': items, **plook(g, c, LIE_FEET, 14, amb=1.2, key=1.4), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MR, q), 'fwd': facing(c, MR, q), 'bar': pt_px(c, tuple(Mb[:3, 3]), 0.5)}
    return fr


def _s06_d(g):
    tb = g - CUE['s06_b3']
    tbeep = g - CUE['fx_s06_beep']
    q, items, Mb = lying_items(g, None)
    hc = T.head_center(MR, q)
    c = aim(CAM_D_POS, hc, CAM_D_FOV, CAM_D_XY)
    c = zoom(c, 0.10 * smooth(tb / 1.9) + punch(tbeep, 3 * F, 0.08))
    items = lot(g, c, door=DOOR_CD) + items
    ov = [hud_stars(g), H.hp_bar(0.0, t=tb, xy=HP_XY, w=HP_W, drop_t=tbeep if tbeep >= 0 else None)]
    if 0 <= tbeep < 0.2:
        ov.append(fx('flash', tbeep, color=(255, 40, 40), alpha=0.28))
    fr = {'cam': c, 'items': items, **plook(g, c, LIE_FEET, 14, amb=1.2, key=1.4), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MR, q), 'fwd': facing(c, MR, q), 'hp': (HP_XY[0], HP_XY[1], 60)}
    return fr


def s06(t, g):
    if g < TASE_CUT:
        return _s06_a(g)
    if g < CUE['s06_b2']:
        return _s06_b(g)
    if g < CUE['s06_b3']:
        return _s06_c(g)
    return _s06_d(g)


# ================================================================== S07  backseat -> cell -> bunk
BS_SEAT = W['backseat_seat']
BS_SEAT_Y = W['backseat_seat_y']
BS_KEY = (255, 214, 176)              # warm key so the skin reads skin, not grey
BS_AMB = (206, 190, 204)
BS_HANDS = (2.55, 1.0)                # cuffed fists in the lap (body y, forward)
CAM_E_POS = CAMS['backseat']['pos']
CAM_E_FOV = 60.0
CAM_E_XY = (500, 580)
CAM_E_PUSH = 0.10
CAM_F_POS = CAMS['backseat_cage']['pos']    # b2: frontal, through the cage from the front seat
CAM_F_FOV = 40.0
CAM_F_XY = (540, 640)
CAM_F_PUSH = 0.12


def milo_backseat(g, tb):
    sway = math.sin(tb * 1.6)
    q = T.backseat_chill({'pos': BS_SEAT, 'yaw': 0.0, 'face': 'serene', 'mask_up': True, 'bump': 1.0,
                          'head_roll': 0.0}, seat_y=BS_SEAT_Y, style=MR)
    q['head_yaw'] = float(q.get('head_yaw', 0.0) or 0.0) + 5.0 * sway
    q['head_pitch'] = float(q.get('head_pitch', 0.0) or 0.0) - 1.5 * math.sin(tb * 1.1)
    q['roll'] = float(q.get('roll', 0.0) or 0.0) + 1.5 * sway + 0.6 * math.sin(g * 9.0) * 0.4   # road rumble
    for sd, sx in (('l', -0.09), ('r', 0.09)):                      # cuffed hands resting in front, in the lap
        q = T.reach(q, sd, T._body_pt(MR, q, sx, BS_HANDS[0], BS_HANDS[1]), MR)
        q['hand_' + sd] = 'fist'
    q['handcuffs'] = True
    return q


def _s07_back(g, close):
    t0 = CUT['S07'][0] if not close else CUE['s07_b2']
    tb = g - t0
    q = milo_backseat(g, g - CUT['S07'][0])
    hc = T.head_center(MR, q)
    if not close:
        c = aim(CAM_E_POS, hc, CAM_E_FOV, CAM_E_XY)
        c = zoom(c, CAM_E_PUSH * smooth(tb / 1.5))
    else:
        c = aim(CAM_F_POS, hc, CAM_F_FOV, CAM_F_XY)
        c = zoom(c, CAM_F_PUSH * smooth(tb / (CUE['s07_b3'] - CUE['s07_b2'])))
    items = S.backseat_items(g, c, speed=1.0, police=1.0) + T.avatar_items(MR, q)
    lk = _post(S.backseat_look(g, police=1.0), ldir=key_from(c, 0.3), bloom=0.2, key=1.2)
    lk['light'] = dict(lk['light'], color=BS_KEY, ambient_color=BS_AMB)
    fr = {'cam': c, 'items': items, **lk, 'overlay': []}
    fr['_dbg'] = {'milo': face_px(c, MR, q), 'fwd': facing(c, MR, q)}
    return fr


# ---- cell door slam
CD = W['cell_door']
DOOR_W, DOOR_H = CD['size']
SLAM_DUR = 0.16
MILO_CELL = (1201.74, 0.0, 1.55)      # standing right behind the bars; nose lined up on a bar, eyes in the gaps
CAM_G_POS = CAMS['cell_door']['pos']
CAM_G_FOV = 42.0
CAM_G_XY = (540, 640)
CAM_G_PUSH = 0.08
CLANG_OFF = (0.95, 4.95, CD['bars_z'] + 0.2 - MILO_CELL[2])   # clang star on the bars, beside (not on) his face


def door_k(g):
    ts = g - (CUE['fx_s07_clang_peak'] - SLAM_DUR)
    return H.cell_door_k(ts, SLAM_DUR), ts


def _s07_cell(g):
    tb = g - CUE['s07_b3']
    tp = g - CUE['fx_s07_clang_peak']
    k, ts = door_k(g)
    face = 'shocked' if tp < 0.55 else 'deadpan'
    q = {'pos': MILO_CELL, 'yaw': 0.0, 'face': face, 'bump': 1.0, 'blink': 1.0 if 0.0 <= tp < 0.1 else
         blink_at(tb, 2.4, 0.9), 'arm_l': (4, 6), 'arm_r': (4, 6)}
    if tp > 0:
        q['head_pitch'] = 8.0 * math.exp(-tp * 8) * math.sin(tp * 40)       # flinch
    hc = T.head_center(MJ, q)
    c = aim(CAM_G_POS, hc, CAM_G_FOV, CAM_G_XY)
    c = zoom(c, CAM_G_PUSH * smooth((tp - 0.3) / 1.6) + punch(tp, 3 * F, 0.10))
    c = shake_px(c, tp, 34, 0.45)
    latch = add(MILO_CELL, CLANG_OFF)
    items = S.cell_items(g, c) + T.avatar_items(MJ, q) \
        + H.cell_door(CD['closed_center'], 0.0, k, w=DOOR_W, h=DOOR_H, t=max(0.0, tp), wall=False)
    items += H.clang_fx(latch, tp, size=0.4, seed=4)
    ov = []
    if 0 <= tp < 2 * F:
        ov.append(fx('flash', tp * 2.7, alpha=0.35))      # 2 frames only
    fr = {'cam': c, 'items': items, **_post(S.cell_look('front'), ldir=key_from(c, 0.3)), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MJ, q), 'fwd': facing(c, MJ, q), 'latch': pt_px(c, latch, 0.5)}
    return fr


# ---- bunk mash (LAST FRAME = END mid-jab)
BUNK = W['bunk']
BUNK_SEAT_Y = W['bunk_seat_y']
LAST_G = (math.ceil(END * FPS - 1e-6) - 1) / FPS      # the film's last frame (hard cut there)
MASH_END_PHASE = 2.5                  # rad of the jab cycle on the last frame: hand mid-way DOWN (mid-click)
MASH_RATE = (MASH_END_PHASE + 2 * math.pi * 7) / (math.pi * (LAST_G - CUE['w_mashing']))   # ~6.7 jabs/s
CAM_H_DIST = 4.4                      # back from the head along the set's bunk_tight axis (bars at z 3)
CAM_H_FOV = 50.0
CAM_H_LIFT = 2.4                       # camera raised: looks down a touch so the hands sit above the band
CAM_H_XY = (540, 430)
CAM_H_PUSH = 0.03


MASH_Y, MASH_Z = 3.66, 0.98            # thumbs_mash, but higher + further out toward the lens (bigger, above the band)


def mash_hands(q, tm):
    """toon.thumbs_mash with the pad raised/forward; before w_mashing the cuffed fists hold still on the pad."""
    a = math.pi * MASH_RATE * tm if tm >= 0 else 0.0
    ul, ur = (max(0.0, math.sin(a)), max(0.0, -math.sin(a))) if tm >= 0 else (0.0, 0.0)
    q = dict(q)
    for sd, x, u in (('l', -0.1, ul), ('r', 0.1, ur)):
        q = T.reach(q, sd, T._body_pt(MJ, q, x, MASH_Y + 0.14 * u, MASH_Z - 0.05 * u), MJ)
        q['hand_' + sd] = 'thumb' if u > 0.25 else 'fist'
    q['handcuffs'] = True
    return q


def _s07_bunk(g):
    tb = g - CUE['s07_b4']
    tm = g - CUE['w_mashing']
    base = {'pos': (BUNK[0], 0.0, BUNK[2] + 0.35), 'yaw': 0.0, 'face': 'deadpan', 'bump': 1.0,
            'blink': blink_at(tb, 2.2, 1.5), 'look': (0.0, -0.05)}
    q = T.bunk_sit(base, seat_y=BUNK_SEAT_Y, t=None, style=MJ)
    q = mash_hands(q, tm)
    q['head_pitch'] = float(q.get('head_pitch', 0.0) or 0.0) - 9.0      # chin up a touch: face to the raised lens
    if tm >= 0:
        q['head_pitch'] = float(q.get('head_pitch', 0.0) or 0.0) + 1.2 * math.sin(tm * 2 * math.pi * MASH_RATE / 2)
    hc = np.array(T.head_center(MJ, q))
    ax = np.array(CAMS['bunk_tight']['pos']) - np.array(CAMS['bunk_tight']['target'])
    c = aim(tuple(np.array(W['bunk_head']) + ax / np.linalg.norm(ax) * CAM_H_DIST + np.array([0, CAM_H_LIFT, 0])), tuple(hc), CAM_H_FOV, CAM_H_XY)
    c = zoom(c, CAM_H_PUSH * smooth(tb / 2.5) + punch(tm, 3 * F, 0.04))
    items = S.cell_items(g, c) + T.avatar_items(MJ, q)
    fr = {'cam': c, 'items': items, **_post(S.cell_look('front'), ldir=key_from(c, 0.3)), 'overlay': []}
    fr['_dbg'] = {'milo': face_px(c, MJ, q), 'fwd': facing(c, MJ, q), 'hand_l': pt_px(c, T.hand_world(MJ, q, 'l'), 0.3),
                  'hand_r': pt_px(c, T.hand_world(MJ, q, 'r'), 0.3)}
    return fr


def s07(t, g):
    if g < CUE['s07_b2']:
        return _s07_back(g, False)
    if g < CUE['s07_b3']:
        return _s07_back(g, True)
    if g < CUE['s07_b4']:
        return _s07_cell(g)
    return _s07_bunk(g)


SHOTS = {'S06': s06, 'S07': s07}
