r"""shots_a.py - ACT A, S01-S02: the cowlick goes into business.
Owner: ANIMATOR A.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.
Every camera / placement is a module-level constant so the director can nudge a frame.  fr['_dbg'] = probe data.

Setups
    S01 A  cut (frame 0)       bedroom close: Milo already mid sit-up, POPS upright, the spike shoots up (overshoot);
                               slow push; gleam base -> tip + zoom punch ON fx_s01_shing
    S01 B  s01_b2              bathroom mirror (cam = the mirror): comb_up drags the blue comb up the spike; comb
                               SNAPS ON fx_s01_snap_peak, halves fly, shake
    S01 C  s01_b3              mirror, wider + lower: hammer raised, swing ON fx_s01_shatter_peak: head SHATTERS
                               (shards, flash, shake, punch); face stays blank
    S02 A  cut                 apartment stoop: Milo deadpan beside the HAIR FOR HIRE sign, quick push, brow up +
                               zoom punch on "business"
    S02 B  s02_b2              curb close 3/4: crouched, spike under the bumper; lifts the sedan nose ~3 ft on
                               fx_s02_crank
    S02 C  WRENCH_CUT          wider two-shot: mechanic's impact wrench revs ON fx_s02_wrench, front wheel pops off
    S02 D  s02_b3              SMASH CUT ATM: spike jammed in the seam, levers the panel off ON fx_s02_crowbar_peak;
                               cash fountain + punch ON fx_s02_cash
    S02 E  s02_b4              stairwell: marches up flight 1, giant fridge spinning slowly on the spike tip
    S02 F  s02_b5              "Genius": smug U close-up, pop ON fx_s02_ding
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, trans, rot_x, rot_y, rot_z, scale_m
import toon as T
import props_hr as HR
import set_apt as SA
import set_block as SB

F = 1.0 / FPS
MP = 'milo_pj'
MB = 'milo_biz'
MC = 'mechanic'
A = SA.APT
B = SB.BLOCK


# ================================================================== helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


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
    """(x, y, size): head centre on screen + head height in px (hair not counted)."""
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
    """100 * cos(face direction vs direction to the lens): >= 70 reads."""
    hc = np.array(T.head_center(style, pose))
    v = np.array(c['pos']) - hc
    v /= np.linalg.norm(v)
    return (round(100 * float(np.dot(np.array(T.face_forward(style, pose)), v))), 0)


def pt_px(c, xyz, size_units=0.0):
    p = project(c, tuple(float(v) for v in xyz))
    if size_units:
        q = project(c, add(xyz, (0, size_units, 0)))
        return (round(p[0]), round(p[1]), round(abs(p[1] - q[1])))
    return (round(p[0]), round(p[1]))


def fx(name, t, **kw):
    d = {'kind': 'fx', 'name': name, 't': float(t)}
    d.update(kw)
    return d


def key_from(c, side=0.35, down=1.0):
    r, u, d = _axes(c)
    f = (np.array(c['target'], float) - np.array(c['pos'], float)) / d
    v = f * 0.75 + r * side - np.array([0.0, down, 0.0])
    return tuple(v / np.linalg.norm(v))


def tune(lk, c=None, amb=1.0, key=1.0, bloom=None, vig=None, side=0.35):
    lk = {k: (dict(v) if isinstance(v, dict) else v) for k, v in lk.items()}
    if c is not None:
        lk['light']['dir'] = key_from(c, side)
    lk['light']['ambient'] = lk['light']['ambient'] * amb
    lk['light']['key'] = lk['light']['key'] * key
    if bloom is not None:
        lk['post']['bloom'] = bloom
    if vig is not None:
        lk['post']['vignette'] = vig
    return lk


def frame_from(o, z, yup=(0.0, 1.0, 0.0)):
    """4x4 at o with +Z along z and +Y as close to yup as possible."""
    z = np.asarray(z, float)
    z = z / (np.linalg.norm(z) + 1e-9)
    y = np.asarray(yup, float)
    x = np.cross(y, z)
    x /= np.linalg.norm(x) + 1e-9
    y = np.cross(z, x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, np.asarray(o, float)[:3]
    return M


def cow_base(style, q):
    return tuple(float(v) for v in T.cowlick_frame(style, q, 0.0)[:3, 3])


def cow_tip(style, q):
    return tuple(float(v) for v in T.cowlick_tip(style, q))


def grow(t, dur=4 * F):
    """cowlick key: 0 -> overshoot -> 1 (the rig's own overshoot lives in values < 1)."""
    if t <= 0:
        return 0.0
    return min(1.0, 0.04 + t / dur) if t < dur else 1.0


# ================================================================== S01 A: bedroom sit-up + gleam
BED_POS = A['bed_sit']
BED_Y = A['bed_seat_y']
SIT_K0 = 0.16                      # frame 0: already part-way up (interesting frame 0)
SIT_DUR = 4 * F                    # pop upright
GROW_AT = 3 * F                    # spike starts shooting up (s since cut)
GROW_DUR = 4 * F
CAM_1A_POS = (BED_POS[0] - 4.6, 5.3, BED_POS[2] + 7.6)
CAM_1A_FOV = 34.0
CAM_1A_XY = (500, 830)             # head centre on screen
CAM_1A_PUSH = 0.06
COWLICK_AT = 1.81                 # s after s01_b1: the word "cowlick" -> zoom punch
GLEAM_DUR = 7 * F


def _s01_pose(g):
    t = g - CUT['S01'][0]
    k = SIT_K0 + (1 - SIT_K0) * clamp(t / SIT_DUR)
    q = {'pos': BED_POS, 'yaw': 0.0, 'face': 'blank', 'blink': blink_at(g, 2.8, 1.1)}
    q = T.sit_up_bed(q, k, bed_y=BED_Y)
    q['cowlick'] = grow(t - GROW_AT, GROW_DUR)
    if t < GROW_AT + GROW_DUR + 0.3:
        q['blink'] = 0.0
    tg = g - CUE['fx_s01_shing']
    if 0 <= tg <= GLEAM_DUR:
        q['gleam_t'] = tg / GLEAM_DUR
    q['head_yaw'] = -8.0 * smooth((t - 1.2) / 0.2)          # small turn toward the lens on "woke up"
    return q


def _s01_a(g):
    t = g - CUT['S01'][0]
    tg = g - CUE['fx_s01_shing']
    q = _s01_pose(g)
    q1 = dict(q, cowlick=1)
    hc = T.head_center(MP, dict(T.sit_up_bed({'pos': BED_POS, 'yaw': 0.0}, 1.0, bed_y=BED_Y), cowlick=1))
    c = aim(CAM_1A_POS, hc, CAM_1A_FOV, CAM_1A_XY)
    tw = g - (CUE['s01_b1'] + COWLICK_AT)
    c = zoom(c, CAM_1A_PUSH * smooth(t / 3.3) + punch(tw, 3 * F, 0.07) + punch(tg, 3 * F, 0.07))
    tp = t - GROW_AT
    c = shake_px(c, tp - GROW_DUR, 10, 0.25)
    items = SA.bed_items(g, c) + T.avatar_items(MP, q)
    ov = []
    if 0 <= tp < 0.4:
        ov.append(fx('pop', tp, xy=pt_px(c, cow_tip(MP, q1)), size=150))
    if t < SIT_DUR + 2 * F:
        ov.append(fx('speed', t, dir='up', strength=0.6))
    if tg >= 0:
        items += HR.gleam_fx(tg, cow_base(MP, q1), cow_tip(MP, q1), dur=GLEAM_DUR, size=0.6, cam=c['pos'])
    dbg = {'milo': face_px(c, MP, q), 'tip': pt_px(c, cow_tip(MP, q1)), 'fwd': facing(c, MP, q)}
    lk = tune(SA.bed_look(g), amb=1.0, bloom=0.16, vig=0.3)
    return {'cam': c, 'items': items, **lk, 'overlay': ov, '_dbg': dbg}


# ================================================================== S01 B/C: mirror (cam = the mirror)
MIR_POS = A['mirror_spot']
MIR_YAW = 180.0
CAM_1B_POS = (MIR_POS[0] + 2.1, 4.9, -5.0)
CAM_1B_FOV = 36.0
CAM_1B_XY = (440, 800)
COMB_SCALE = 0.75
COMB_LEAD = 0.12                   # comb reaches the top this long before the snap (strain)
CAM_1C_POS = (MIR_POS[0] + 2.4, 4.3, -6.2)
CAM_1C_FOV = 38.0
CAM_1C_XY = (470, 860)
HAM_SCALE = 0.9
SWING_DUR = 0.2
HAM_U = 0.8                        # strike point up the spike (keeps the fist above the eyes)
HAM_RAISE = (0.95, 5.35, 0.3)       # body-local: hammer cocked up beside the head, clear of the face
ARM_DROP = 0.35                    # s after the shatter: the arm (handle stub) drops to the side


def _mirror_q(g, **kw):
    q = {'pos': MIR_POS, 'yaw': MIR_YAW, 'face': 'blank', 'cowlick': 1, 'blink': blink_at(g, 2.6, 0.4)}
    q.update(kw)
    return q


def _comb_m(q):
    return T.comb_frame(MP, q) @ rot_x(-90) @ trans(-0.35, 0.0, 0.0) @ scale_m(COMB_SCALE)


def _s01_b(g):
    tb = g - CUE['s01_b2']
    ts = g - CUE['fx_s01_snap_peak']
    span = CUE['fx_s01_snap_peak'] - COMB_LEAD - CUE['s01_b2']
    if ts < 0:
        k = smooth(clamp(tb / span)) ** 1.2
        jit = 0.02 * math.sin(g * 60) if tb > span else 0.0
        k = clamp(k + jit)
    else:
        k = 1.0 - 0.25 * smooth(ts / 0.25)
    q = T.comb_up(_mirror_q(g), k, MP)
    if ts >= 0:
        q['blink'] = 0.0
    hc = T.head_center(MP, _mirror_q(g))
    c = aim(CAM_1B_POS, hc, CAM_1B_FOV, CAM_1B_XY)
    c = zoom(c, 0.06 * smooth(tb / 1.0) + punch(ts, 3 * F, 0.1))
    c = shake_px(c, ts, 14, 0.3)
    items = SA.bath_items(g, c) + T.avatar_items(MP, q)
    ov = []
    qs = T.comb_up(_mirror_q(g), 1.0, MP)
    M = _comb_m(qs)
    brk = tuple(M[:3, 3] + M[:3, 0] * 0.62 * COMB_SCALE)
    if ts < 0:
        items += HR.comb(m=_comb_m(q))
    else:
        items += HR.comb_snap(ts, brk, yaw=0.0, scale=COMB_SCALE, floor=A['counter_y'])
        ov.append(fx('snap', ts, xy=pt_px(c, brk), size=130))
    dbg = {'milo': face_px(c, MP, q), 'tip': pt_px(c, cow_tip(MP, q)), 'comb': pt_px(c, brk, 0.3),
           'fwd': facing(c, MP, q)}
    lk = tune(SA.bath_look(g), bloom=0.14, vig=0.3)
    return {'cam': c, 'items': items, **lk, 'overlay': ov, '_dbg': dbg}


def _hammer_q(g, k, tp):
    q0 = _mirror_q(g, blink=0.0 if tp > -0.6 else blink_at(g, 2.6, 0.4))
    q = T.self_hammer(q0, k, MP, u=HAM_U)
    h1 = np.array(T.hand_world(MP, T.self_hammer(q0, 1.0, MP, u=HAM_U), 'r'))
    h0 = np.array(T._body_pt(MP, q, *HAM_RAISE))
    tgt = h0 + (h1 - h0) * (k * k)
    if tp > ARM_DROP:                       # handle stub drops away: the blank face reads clean
        d = smooth((tp - ARM_DROP) / 0.25)
        right = np.array(T._body_pt(MP, q, 1.0, 0, 0)) - np.array(T._body_pt(MP, q, 0, 0, 0))
        tgt = tgt + (np.array([0.0, -1.2, 0.0]) + right * 0.9) * d
    q = T.reach(q, 'r', tuple(tgt), MP)
    q['hand_r'] = 'fist'
    return q


def _s01_c(g):
    tb = g - CUE['s01_b3']
    tp = g - CUE['fx_s01_shatter_peak']
    if tp < -SWING_DUR:
        k = 0.0
    elif tp < 0:
        k = (tp + SWING_DUR) / SWING_DUR
    else:
        k = 1.0 - 0.12 * smooth(tp / 0.12) * (1 - smooth((tp - 0.3) / 0.4))
    q = _hammer_q(g, k, tp)
    hc = T.head_center(MP, _mirror_q(g))
    c = aim(CAM_1C_POS, hc, CAM_1C_FOV, CAM_1C_XY)
    c = zoom(c, 0.05 * smooth(tb / 1.3) + punch(tp, 3 * F, 0.16))
    c = shake_px(c, tp, 26, 0.4)
    q1 = _hammer_q(g, 1.0, -1.0)
    hit = tuple(float(v) for v in T.hammer_head(MP, q1))
    items = SA.bath_items(g, c) + T.avatar_items(MP, q)
    items += HR.hammer_shatter(tp, T.hammer_frame(MP, q), scale=HAM_SCALE, origin=hit if tp >= 0 else None,
                               floor=A['counter_y'])
    ov = []
    if tp >= 0:
        ov.append(fx("flash", tp, color="white", alpha=0.3))
        ov.append(fx('pop', tp, xy=pt_px(c, hit), size=200))
    dbg = {'milo': face_px(c, MP, q), 'tip': pt_px(c, cow_tip(MP, q)), 'hammer': pt_px(c, T.hammer_head(MP, q), 0.3),
           'fwd': facing(c, MP, q)}
    lk = tune(SA.bath_look(g), bloom=0.14, vig=0.3)
    return {'cam': c, 'items': items, **lk, 'overlay': ov, '_dbg': dbg}


def s01(t, g):
    if g < CUE['s01_b2']:
        return _s01_a(g)
    if g < CUE['s01_b3']:
        return _s01_b(g)
    return _s01_c(g)


# ================================================================== S02 block props (always drawn: continuity)
SIGN_POS = (-0.75, 5.3, -7.5)      # taped to the left door leaf, at head height (centre)
SIGN_ROT = (0.0, 0.0, -4.0)
SIGN_SCALE = 0.8
SEDAN_POS = (8.0, 0.0, B['sedan_spot'][2])
SEDAN_YAW = 180.0                  # nose -> -X (toward the stoop) so the off wheel is on the ROAD side
ATM_POS = (B['atm_spot'][0], B['atm_spot'][1], -9.4)
ATM_YAW = 0.0
ATM_SCALE = 0.93                   # seam height == pry_lever k0 tip height


def block_frame(g, c, actors, dbg, ov=(), center=None, sedan_kw=None, atm_k=0.0, radius=40, **lk):
    items = SB.block_items(g, c, sign=False, sedan=False, atm=False)
    items += HR.hair_sign(pos=SIGN_POS, rot=SIGN_ROT, scale=SIGN_SCALE, stick=False)
    items += HR.sedan(**dict(dict(t=g, pos=SEDAN_POS, yaw=SEDAN_YAW), **(sedan_kw or {})))
    items += HR.atm_machine(atm_k, pos=ATM_POS, yaw=ATM_YAW, scale=ATM_SCALE, t=g)
    items += actors
    look = tune(SB.block_look(g, center=center, radius=radius), c, **lk)
    return {'cam': c, 'items': items, **look, 'overlay': list(ov), '_dbg': dbg}


# ================================================================== S02 A: stoop + sign
STOOP = (B['stoop'][0] + 0.4, B['stoop'][1], B['stoop'][2])
CAM_2A_POS = (1.6, 5.6, -7.0 + 13.0)
CAM_2A_FOV = 38.0
CAM_2A_XY = (690, 690)
CAM_2A_PUSH = 0.10                 # quick push over the first second
BIZ_AT = 2.0                       # s after s02_b1: "business" -> brow up + punch


def _s02_a(g):
    tc = g - CUT['S02'][0]
    tz = g - (CUE['s02_b1'] + BIZ_AT)
    face = 'blank' if tz < 0 else 'raised_brow'
    q = {'pos': STOOP, 'yaw': 6.0, 'face': face, 'cowlick': 1, 'blink': blink_at(g, 2.7, 0.9),
         'head_yaw': 4.0}
    if tz >= 0:
        q['squash'] = 1.0 + 0.05 * math.exp(-tz * 10) * math.cos(tz * 35)
        q['blink'] = 0.0
    hc = T.head_center(MB, q)
    c = aim(CAM_2A_POS, hc, CAM_2A_FOV, CAM_2A_XY)
    c = zoom(c, CAM_2A_PUSH * ease_out(tc / 0.9) + punch(tz, 3 * F, 0.12))
    ov = []
    if tz >= 0:
        ov.append(fx('sparkle', tz, xy=pt_px(c, add(hc, (0.7, 0.6, 0))), size=70, n=2))
    dbg = {'milo': face_px(c, MB, q), 'tip': pt_px(c, cow_tip(MB, q)),
           'sign': pt_px(c, SIGN_POS, 0.9), 'fwd': facing(c, MB, q)}
    return block_frame(g, c, T.avatar_items(MB, q), dbg, ov, center=STOOP)


# ================================================================== S02 B/C: the curb lift
LIFT_C0 = dict(head_pitch=83.0, bend=55.0, knee=135.0, leg=85.0)   # spike horizontal under the bumper lip
LIFT_C1 = dict(head_pitch=10.0, bend=8.0, knee=140.0, leg=85.0)    # back + neck straightened: nose up ~4 ft
LIFT_DUR = 0.85                    # crank: s from fx_s02_crank to full lift
LIFT_YAW = 90.0
LIFT_HEAD_YAW = -38.0              # face turns toward the lens as the neck straightens
LIFT_Z = SEDAN_POS[2]
WRENCH_CUT = CUE['fx_s02_wrench'] - 5 * F
CAM_2B_POS = (0.4, 3.0, 12.2)      # road side, level with the nose: Milo left, car nose rising right
CAM_2B_FOV = 50.0
CAM_2B_PT = (0.9, 4.2, 2.9)         # spike tip at full lift
CAM_2B_XY = (440, 410)
CAM_2C_OFF = (-8.0, 1.4, 3.2)      # insert: low, from the front-left of the wheel, facing the mechanic
CAM_2C_FOV = 46.0
CAM_2C_XY = (520, 600)
WHEEL_OFF_AT = 0.3                 # s after fx_s02_wrench: the wheel pops off
MECH_DZ = 1.75                     # mechanic kneels this far in front (+Z) of the hub
MECH_DX = 1.0
MECH_YAW = 210.0                   # kneels at the wheel's rear corner, turned toward the hub
MECH_HEAD_YAW = 55.0               # glances round at the lens: eyes under the cap brim


def lift_k(g):
    u = clamp((g - CUE['fx_s02_crank']) / LIFT_DUR)
    return smooth(u) if u < 1 else 1.0


def _lift_pose(kk):
    q = T.lift_crouch({'pos': (0.0, 0.0, 0.0), 'yaw': LIFT_YAW, 'cowlick': 1, 'face': 'blank'}, 0.0)
    v = {n: lerp(LIFT_C0[n], LIFT_C1[n], kk) for n in LIFT_C0}
    q.update(head_pitch=v['head_pitch'], bend=v['bend'], knee_l=v['knee'], knee_r=v['knee'],
             leg_l=(v['leg'], 6), leg_r=(v['leg'], 6))
    return q


def _lift_for_y(y):
    lo, hi = 0.0, 6.0
    if HR.sedan_lift_point(SEDAN_POS, SEDAN_YAW, 1.0, 0.0)[1] >= y:
        return 0.0
    for _ in range(30):
        m = 0.5 * (lo + hi)
        if HR.sedan_lift_point(SEDAN_POS, SEDAN_YAW, 1.0, m)[1] < y:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


def _lift_x0():
    q = _lift_pose(0.0)
    tip = np.array(T.cowlick_tip(MB, q))
    lp = HR.sedan_lift_point(SEDAN_POS, SEDAN_YAW, 1.0, _lift_for_y(float(tip[1])))
    return float(lp[0] - tip[0])


LIFT_X = _lift_x0()                # Milo's feet stay planted here


def lift_state(g):
    """-> (milo pose, sedan lift, sedan pos). Tip pinned under the bumper: the nose follows the tip height and the
    car rolls back toward him a little so the bumper stays on the tip (feet planted)."""
    kk = lift_k(g)
    q = _lift_pose(kk)
    q['pos'] = (LIFT_X, 0.0, LIFT_Z)
    tip = np.array(T.cowlick_tip(MB, q))
    lift = _lift_for_y(float(tip[1]))
    lp = HR.sedan_lift_point(SEDAN_POS, SEDAN_YAW, 1.0, lift)
    cpos = (SEDAN_POS[0] + float(tip[0] - lp[0]), SEDAN_POS[1], SEDAN_POS[2])
    q['blink'] = blink_at(g, 2.4, 0.2)
    q['head_yaw'] = LIFT_HEAD_YAW * kk
    q['face'] = 'squint_grit' if g >= CUE['fx_s02_crank'] - 2 * F else 'blank'
    if 0.0 < g - CUE['fx_s02_crank'] < LIFT_DUR:
        q['blink'] = 0.0
    return q, lift, cpos


def _hub(lift, cpos=SEDAN_POS):
    Bm = HR._sedan_frame(cpos, SEDAN_YAW, 1.0, lift, 'front')
    return tuple(float(v) for v in (Bm @ np.array([3.7, 1.0, -HR.SEDAN_W / 2 + 0.25, 1.0]))[:3])


def mech_items(g, lift, cpos):
    hub = _hub(lift, cpos)
    tw = g - CUE['fx_s02_wrench']
    pos = (hub[0] + MECH_DX, 0.0, hub[2] + MECH_DZ)
    q = T.mechanic_crouch({'pos': pos, 'yaw': MECH_YAW, 'blink': blink_at(g, 2.2, 0.6), 'head_yaw': MECH_HEAD_YAW,
                           'head_pitch': -6.0}, t=g, hub=hub,
                          style=MC)
    hold = (hub[0] + 0.1, hub[1] - 0.15, hub[2] + 1.0)
    q = T.reach(q, 'r', hold, MC)
    q['hand_r'] = 'fist'
    hw = T.hand_world(MC, q, 'r')
    M = frame_from(hw, np.array(hub) - np.array(hw))
    rev = 1.0 if 0 <= tw < 0.9 else 0.0
    out = T.avatar_items(MC, q) + HR.impact_wrench(m=M @ trans(0, -0.42, 0) @ scale_m(0.9), t=g, rev=rev)
    off = tw >= WHEEL_OFF_AT
    if off:
        tt = tw - WHEEL_OFF_AT
        fall = smooth(tt / 0.3)
        wp = (hub[0] + 0.4 * fall, lerp(hub[1], 0.25, fall ** 2), hub[2] + 1.1 * fall)
        out += HR.wheel_prop(pos=wp, rot=(90 * fall, 0, 20 * fall))
    return out, q, off


def _s02_b(g):
    tb = g - CUE['s02_b2']
    q, lift, cpos = lift_state(g)
    tk = g - CUE['fx_s02_crank']
    c = aim(CAM_2B_POS, CAM_2B_PT, CAM_2B_FOV, CAM_2B_XY)
    c = zoom(c, 0.05 * smooth(tb / 1.2))
    c = shake_px(c, tk - LIFT_DUR, 8, 0.25)
    off = False                       # the mechanic walks on in setup C (he would block the car here)
    actors = T.avatar_items(MB, q)
    ov = []
    if 0 < tk < LIFT_DUR:
        ov.append(fx('dust', tk, xy=pt_px(c, (q['pos'][0], 0.0, LIFT_Z)), size=120))
    dbg = {'milo': face_px(c, MB, q), 'tip': pt_px(c, cow_tip(MB, q)), 'lift': (round(lift, 2), 0),
           'fwd': facing(c, MB, q)}
    return block_frame(g, c, actors, dbg, ov, center=q['pos'], sedan_kw=dict(lift=lift, wheel_off=off, pos=cpos))


def _s02_c(g):
    tw = g - CUE['fx_s02_wrench']
    q, lift, cpos = lift_state(g)
    hub = _hub(lift, cpos)
    mid = add(hub, (MECH_DX * 0.5, 0.6, MECH_DZ * 0.5))           # between the hub and the mechanic's head
    c = aim(add(hub, CAM_2C_OFF), mid, CAM_2C_FOV, CAM_2C_XY)
    c = zoom(c, 0.04 * smooth((g - WRENCH_CUT) / 0.8) + punch(tw, 3 * F, 0.08))
    mi, qm, off = mech_items(g, lift, cpos)
    actors = T.avatar_items(MB, q) + mi
    ov = []
    if tw >= 0:
        ov.append(fx('sparkle', tw, xy=pt_px(c, hub), size=60, n=3))
    if tw >= WHEEL_OFF_AT:
        ov.append(fx('pop', tw - WHEEL_OFF_AT, xy=pt_px(c, hub), size=110))
    dbg = {'milo': face_px(c, MB, q), 'tip': pt_px(c, cow_tip(MB, q)), 'mech': face_px(c, MC, qm),
           'hub': pt_px(c, hub, 1.0), 'fwd': facing(c, MB, q)}
    return block_frame(g, c, actors, dbg, ov, center=q['pos'], sedan_kw=dict(lift=lift, wheel_off=off, pos=cpos))


# ================================================================== S02 D: ATM pry + cash
PRY_YAW = 180.0
PRY_HEAD_YAW = -45.0               # after the jerk he looks round at the lens
JERK_DUR = 4 * F
CAM_2D_POS = (20.5, 6.2, -1.0)
CAM_2D_FOV = 58.0
CAM_2D_XY = (520, 660)
CASH_PUNCH = 0.06


def pry_k(g):
    tp = g - CUE['fx_s02_crowbar_peak']
    if tp < 0:
        return 0.0
    return min(1.0, snap(tp, JERK_DUR, 0.06))


def atm_k(g):
    tp = g - CUE['fx_s02_crowbar_peak']
    if tp < 0:
        return 0.0
    return 0.25 * smooth(tp / (3 * F)) + 0.75 * smooth((tp - 0.12) / 0.5)


def _pry_pos():
    q = T.pry_lever({'pos': (0.0, 0.0, 0.0), 'yaw': PRY_YAW, 'cowlick': 1}, 0.0)
    tip = np.array(T.cowlick_tip(MB, q))
    seam = np.array(HR.atm_seam_point(ATM_POS, ATM_YAW, ATM_SCALE))
    return (float(seam[0] - tip[0]), B['atm_stand'][1], float(seam[2] - tip[2] + 0.15))


PRY_POS = _pry_pos()


def _s02_d(g):
    tb = g - CUE['s02_b3']
    tp = g - CUE['fx_s02_crowbar_peak']
    tc = g - CUE['fx_s02_cash']
    k = pry_k(g)
    strain = 0.0 if tp >= 0 else 2.0 * math.sin(g * 70)
    q = T.pry_lever({'pos': PRY_POS, 'yaw': PRY_YAW, 'cowlick': 1, 'face': 'blank',
                     'blink': blink_at(g, 2.5, 0.5) if tp > 0.4 else 0.0,
                     'head_yaw': PRY_HEAD_YAW * smooth(tp / 0.3)}, k)
    q['head_pitch'] = q.get('head_pitch', 0.0) + strain
    hc = T.head_center(MB, T.pry_lever({'pos': PRY_POS, 'yaw': PRY_YAW, 'cowlick': 1}, 1.0))
    seam0 = HR.atm_seam_point(ATM_POS, ATM_YAW, ATM_SCALE)
    c = aim(CAM_2D_POS, lerp(hc, seam0, 0.35), CAM_2D_FOV, CAM_2D_XY)
    c = zoom(c, punch(tp, 3 * F, 0.06) + punch(tc, 3 * F, CASH_PUNCH))
    c = shake_px(c, tp, 22, 0.35)
    c = shake_px(c, tc, 10, 0.25, seed=1.3)
    actors = T.avatar_items(MB, q)
    seam = HR.atm_seam_point(ATM_POS, ATM_YAW, ATM_SCALE)
    Ma = trans(*ATM_POS) @ rot_y(ATM_YAW) @ scale_m(ATM_SCALE)
    corig = tuple(float(v) for v in (Ma @ np.array([0.0, 2.8, 0.7, 1.0]))[:3])
    if tc >= 0:
        actors += HR.cash_fountain(tc, corig, dir=(0.4, 1.2, 0.5), n=50, floor=B['atm_stand'][1], size=1.4, dur=1.0)
    ov = []
    if tp >= 0:
        ov.append(fx('pop', tp, xy=pt_px(c, seam), size=170))
    if tc >= 0:
        ov.append(fx('sparkle', tc, xy=pt_px(c, add(corig, (0, 1.2, 1.0))), size=110, n=3))
    dbg = {'milo': face_px(c, MB, q), 'tip': pt_px(c, cow_tip(MB, q)), 'seam': pt_px(c, seam),
           'cash': pt_px(c, corig, 1.0), 'fwd': facing(c, MB, q)}
    return block_frame(g, c, actors, dbg, ov, center=PRY_POS, atm_k=atm_k(g))


# ================================================================== S02 E/F: stairwell + fridge, "Genius"
FLIGHT_FOOT, FLIGHT_YAW = B['stair_flights'][0]
MARCH_T0 = 0.9                     # s of march already done at the cut (a few treads up)
MARCH_SPEED = 0.85
FRIDGE_SCALE = 0.58
FRIDGE_SPIN = 40.0                 # deg / s
CAM_2E_OFF = (4.5, 4.6, 1.2)       # from the feet: up the flight ahead of him, looking back down (rail at the side)
CAM_2E_FOV = 87.0
CAM_2E_XY = (500, 990)
MARCH_HEAD_YAW = -8.0
CAM_2F_OFF = (3.5, 1.0, 8.5)        # from the head
CAM_2F_FOV = 34.0
CAM_2F_XY = (520, 860)


def march_q(g, face='blank'):
    t = MARCH_T0 + (g - CUE['s02_b4'])
    q = T.march_stairs({'pos': FLIGHT_FOOT, 'yaw': FLIGHT_YAW, 'cowlick': 1, 'face': face,
                        'blink': blink_at(g, 2.9, 0.3), 'head_yaw': MARCH_HEAD_YAW}, t, speed=MARCH_SPEED, rise=B['stair_riser'],
                       run=B['stair_run'], style=MB)
    return q


def fridge_items(g, q):
    tip = cow_tip(MB, q)
    return HR.fridge(t=g, spin=FRIDGE_SPIN * (g - CUE['s02_b4']), pos=tip, scale=FRIDGE_SCALE, wobble=1.0)


def stair_frame(g, c, actors, dbg, ov=(), center=None, **lk):
    look = tune(SB.stair_look(g, center=center), c, **lk)
    return {'cam': c, 'items': SB.stair_items(g, c) + actors, **look, 'overlay': list(ov), '_dbg': dbg}


def _s02_e(g):
    tb = g - CUE['s02_b4']
    q = march_q(g)
    base = q['pos']
    pos0 = march_q(CUE['s02_b4'])['pos']
    follow = lerp(pos0, base, 1.0)
    hc = T.head_center(MB, q)
    pt = (hc[0], hc[1] + (follow[1] - base[1]), hc[2])
    c = aim(add(follow, CAM_2E_OFF), pt, CAM_2E_FOV, CAM_2E_XY)
    c = zoom(c, 0.02 * smooth(tb / 2.7))
    actors = T.avatar_items(MB, q) + fridge_items(g, q)
    tip = cow_tip(MB, q)
    dbg = {'milo': face_px(c, MB, q), 'tip': pt_px(c, tip), 'fridge_top': pt_px(c, add(tip, (0, 5.1 * FRIDGE_SCALE, 0))),
           'feet': pt_px(c, base), 'fwd': facing(c, MB, q)}
    return stair_frame(g, c, actors, dbg, center=base)


def _s02_f(g):
    td = g - CUE['fx_s02_ding']
    q = march_q(CUE['s02_b5'], face='smug_u')
    q.update(blink=0.0, head_yaw=-25.0, head_pitch=-4.0)
    q['head_scale'] = 1.0 + 0.1 * snap(td, 3 * F, 0.5) * math.exp(-td * 4)
    hc = T.head_center(MB, q)
    pos = add(hc, CAM_2F_OFF)
    c = aim(pos, hc, CAM_2F_FOV, CAM_2F_XY)
    c = zoom(c, punch(td, 3 * F, 0.1) + 0.04 * smooth(td / 0.7))
    actors = T.avatar_items(MB, q) + HR.fridge(t=CUE['s02_b5'], spin=FRIDGE_SPIN * (CUE['s02_b5'] - CUE['s02_b4']) + 8 * td,
                                               pos=cow_tip(MB, q), scale=FRIDGE_SCALE, wobble=1.0)
    side = pt_px(c, hc)
    ov = [fx('sparkle', td, xy=(side[0] + 300, side[1] - 120), size=150, n=3)]
    if td >= 0:
        ov.append(fx('pop', td, xy=(side[0] + 290, side[1] + 60), size=120))
    dbg = {'milo': face_px(c, MB, q), 'tip': pt_px(c, cow_tip(MB, q)), 'fwd': facing(c, MB, q)}
    return stair_frame(g, c, actors, dbg, ov, center=q['pos'], key=1.1)


def s02(t, g):
    if g < CUE['s02_b2']:
        return _s02_a(g)
    if g < WRENCH_CUT:
        return _s02_b(g)
    if g < CUE['s02_b3']:
        return _s02_c(g)
    if g < CUE['s02_b4']:
        return _s02_d(g)
    if g < CUE['s02_b5']:
        return _s02_e(g)
    return _s02_f(g)


SHOTS = {'S01': s01, 'S02': s02}
