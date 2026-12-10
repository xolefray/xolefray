"""S11 - THE BOARDING (night, headlight cones). Animator C.
b1  A  wide side-rear tracking: the caboose rolls away, its two white flood cones sweep the upward snow; Noah
       sprints between the rails toward the deck; cones flare on `train_horn`.
    B  side profile, locked to the train: Noah lunges off the gravel and slams onto the deck against the rail
       on `deck_thud`, then turns back on his knees.
b2  C  over-the-shoulder from the moving deck: Noah's hand stretches back toward Sam sprinting just feet away;
       zoom punch as Sam reaches for it.
"""
import math
import numpy as np
from mathutils import Vector
from timing import CUT, CUE
from blk import core as C, rig, sets, fx, looks
from blk.sets import TIE_Z

NAME = 'S11'
T0 = CUT['S11'][0]
T1 = CUT['S11'][1]
FRAMES = round((T1 - T0) * 30)
LOOK = 'night'

T_HORN, T_THUD, T_B2 = CUE['train_horn'], CUE['deck_thud'], CUE['s11_b2']
CUT_B = T_THUD - 1.15             # cut to the side profile
LEAP0 = T_THUD - 0.42             # takes off
TURN0, TURN1 = T_THUD + 0.55, T_THUD + 1.05
T_REACH = T_B2 + 1.75             # Sam stretches for the hand (punch-in)

V_TRAIN = 11.0                    # studs/s
Y_REAR0 = 100.0                   # caboose rear at T0
DECK_Z = 3.2
NOAH_X = 0.7
CAM_A = dict(off=(13.0, -1.5, 3.0), tgt=(0.0, -2.6, 4.6), lens=20.0)          # relative to the caboose rear
CAM_B = dict(dist=11.0, back=-0.5, up=1.5, drop=0.15, lens=24.0)        # follows Noah's head
CAM_C = dict(off=(-1.7, 2.6, 7.6), tgt=(0.7, -6.2, 4.4), lens=20.0, punch=1.2)
SAM_GAP = 5.2                     # Sam's distance behind the deck edge in b2
FLOOD = dict(apex=(2.6, 4.0, 10.6), tgt=(2.5, -24.0, 0.0), sweep=7.0, energy=26000.0, r1=3.2, glow=0.2)
S = {}


def y_rear(g):
    return Y_REAR0 + V_TRAIN * (g - T0)


# ---------------------------------------------------------------------------------------------- shared helpers
def snow_world(sn, t, cam, near=3.0):
    """fx.Snow drawn as a world-fixed field wrapped around the camera (flakes stream past a tracking camera)."""
    h = sn.h
    cp = np.array(cam.location, float)
    z = (sn.u[:, 2] + sn.sp * t / (2 * h[2])) % 1.0
    lo = cp - h                                   # window around the camera; lattice fixed in the world
    x = lo[0] + (sn.u[:, 0] * 2 * h[0] - lo[0]) % (2 * h[0])
    y = lo[1] + (sn.u[:, 1] * 2 * h[1] - lo[1]) % (2 * h[1])
    P = np.stack([x + sn.sway * np.sin(t * 0.9 + sn.ph), y + sn.sway * 0.6 * np.cos(t * 0.7 + sn.ph * 1.3),
                  sn.c[2] - h[2] + z * 2 * h[2]], 1)
    a = np.clip(np.minimum(z, 1 - z) / 0.08, 0, 1)
    d = np.linalg.norm(P - cp, axis=1)
    k = np.clip((d - near * 0.6) / (near * 0.4), 0, 1)
    sn.cl.set(P, np.where(k > 0, sn.sz, 0.0), a * k)


def build_floods(tr):
    """Two white flood cones on the caboose roof aimed back down the track (+ their spot lights)."""
    out = []
    for s in (-1, 1):
        ax, ay, az = FLOOD['apex']
        apex = (s * ax, ay, az)
        cone = sets.light_cone('flood_cone%d' % (s > 0), apex, (s * FLOOD['tgt'][0], FLOOD['tgt'][1], FLOOD['tgt'][2]),
                               r0=0.45, r1=FLOOD['r1'], color=(255, 248, 232), strength=FLOOD['glow'], parent=tr.root)
        sp = C.light('flood_spot%d' % (s > 0), 'SPOT', apex, FLOOD['energy'], (255, 248, 232), spot=34, blend=0.6,
                     radius=0.3, shadow=False, parent=tr.root)
        C.box('flood_lamp%d' % (s > 0), (1.2, 0.8, 0.9), (30, 30, 34), (apex[0], apex[1] + 0.5, apex[2]), tr.root, 0.1)
        out.append((cone, sp, s, Vector(apex)))
    return out


def pose_floods(floods, g, k=1.0):
    for cone, sp, s, apex in floods:
        sw = FLOOD['sweep'] * math.sin(g * 1.25 + (0.0 if s > 0 else 2.1))
        tgt = Vector((s * FLOOD['tgt'][0] + sw, FLOOD['tgt'][1], FLOOD['tgt'][2]))
        d = tgt - apex
        cone.rotation_mode = 'QUATERNION'
        cone.rotation_quaternion = (-d).to_track_quat('Z', 'Y')
        sp.rotation_mode = 'QUATERNION'
        sp.rotation_quaternion = d.to_track_quat('-Z', 'Y')
        C.set_glow(cone.data.materials[0], FLOOD['glow'] * k)
        sp.data.energy = FLOOD['energy'] * k


def punch(g, t0, base, k):
    if g < t0:
        return base
    u = (g - t0) / (4 / 30)
    if u < 1:
        return base * (1 + (k - 1) * 1.12 * rig.ease(u))
    return base * (1 + (k - 1) * (1 + 0.12 * math.exp(-(g - t0 - 4 / 30) * 9)))


def kick(g, t0, amp, decay=7.0, seed=3):
    if g < t0:
        return (0.0, 0.0, 0.0)
    k = amp * math.exp(-(g - t0) * decay)
    sx, sy, sz = C.shake(g, 1.0, 23.0, seed)
    return (sx * k, sy * k, sz * k)


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


# ---------------------------------------------------------------------------------------------- build / pose
def build():
    looks.apply('night')
    sets.rail_line(-20, 320, density=0.8, seed=12)
    S['train'] = sets.train(y=Y_REAR0, cars=('caboose', 'car'))
    S['train'].set_tail(0.45); S['train'].set_lock('red')
    S['floods'] = build_floods(S['train'])
    S['noah'] = rig.Avatar('noah')
    S['sam'] = rig.Avatar('sam')
    S['br_n'] = fx.Breath('br_noah', seed=1, period=0.6)
    S['br_s'] = fx.Breath('br_sam', seed=4, period=0.6)
    S['snow'] = fx.Snow(center=(0, 0, 7), half=(12, 22, 8), n=1600, size=0.06, seed=31, speed=1.1)
    S['moon_fill'] = C.light('cold_fill', 'AREA', (0, 0, 14), 1400.0, (150, 170, 255), shadow=False)
    S['cam'] = C.camera(lens=24)


def _noah(g, yr):
    """Noah: sprint -> leap -> slam on the deck -> turn back kneeling -> reach (b2)."""
    if g < LEAP0:
        ly = -4.6 + 1.6 * rig.ramp(g, T0, LEAP0)
        p = dict(rig.sprint(g), pos=(NOAH_X, yr + ly, TIE_Z), yaw=180, face='determined', fill=0.5)
        vel = (0, V_TRAIN, 0)
    elif g < T_THUD:
        u = (g - LEAP0) / (T_THUD - LEAP0)
        ly = rig.lerp(-3.0, 0.9, u)
        z = rig.lerp(TIE_Z, DECK_Z, u) + 1.5 * math.sin(math.pi * u)
        p = dict(pos=(NOAH_X, yr + ly, z), yaw=180, pitch=30 * u, arm_r=(165, 12), arm_l=(150, 25),
                 leg_r=(-50 * (1 - u), 0), leg_l=(35 - 70 * u, 0), bend=10, face='panic', fill=0.5, head_pitch=-20)
        vel = (0, V_TRAIN, 0)
    else:
        a = g - T_THUD
        sl = math.exp(-a * 7) * math.cos(a * 22)                 # slam overshoot settling
        turn = rig.ramp(g, TURN0, TURN1)
        p = dict(rig.kneel(1.0), pos=(NOAH_X, yr + 0.9 + 0.3 * turn, DECK_Z), yaw=180 - 180 * turn,
                 pitch=22 * sl * (1 - turn), arm_r=(120 - 70 * turn + 30 * sl, 30), arm_l=(60 - 40 * turn, 10),
                 face='panic', fill=0.5, head_pitch=-6 + 10 * sl, blink=rig.blink(g, 2.7, 0.3))
        p['bend'] = 12 + 14 * sl
        vel = (0, V_TRAIN, 0)
        if g >= T_B2:                                           # b2: lean out over the edge, hand back to Sam
            r = rig.ramp(g, T_B2, T_B2 + 0.4)
            st = 0.5 + 0.5 * math.sin((g - T_B2) * 9)           # strain wobble
            p.update(dict(yaw=0, pitch=0, pos=(NOAH_X, yr + 1.2 - 0.6 * r, DECK_Z), bend=12 + 12 * r, arm_r=(80 + 18 * r + 4 * st, 6), arm_l=(30, 25),
                          head_pitch=10 * r, face='panic'))
    return p, vel


def _sam(g, yr):
    gap = SAM_GAP + 0.5 * math.sin((g - T_B2) * 1.7) - 0.6 * rig.ramp(g, T_REACH - 0.3, T_REACH + 0.4)
    p = dict(rig.sprint(g, 1.05), pos=(0.2, yr - gap, TIE_Z), yaw=180, face='panic', fill=0.55, head_pitch=-16)
    r = rig.ramp(g, T_REACH - 0.15, T_REACH + 0.15)
    if r > 0:
        p['arm_l'] = (rig.lerp(p['arm_l'][0], 138, r), 4)
    return p


def pose(t):
    g = T0 + t
    yr = y_rear(g)
    tr, cam = S['train'], S['cam']
    tr.place(yr)
    flare = 1.0 + 1.4 * math.exp(-max(0.0, g - T_HORN) * 3.5) * (g >= T_HORN)
    pose_floods(S['floods'], g, flare)
    noah, sam = S['noah'], S['sam']
    np_, nvel = _noah(g, yr)
    noah.pose(np_)
    if g < T_B2:
        sam.pose(dict(hidden=True))
        if g < CUT_B:                                                       # A
            sx, sy, sz = add(C.shake(g, 0.05, 8.0, 1), kick(g, T_HORN, 0.25))
            loc = add((CAM_A['off'][0], yr + CAM_A['off'][1], CAM_A['off'][2]), (sx, sy, sz))
            C.aim(cam, loc, (CAM_A['tgt'][0], yr + CAM_A['tgt'][1], CAM_A['tgt'][2]), lens=CAM_A['lens'])
        else:                                                               # B
            hp = noah.head_pos()
            tg = (0.0, hp.y + CAM_B['back'], hp.z - CAM_B['drop'])
            sh = add(C.shake(g, 0.04, 8.0, 2), kick(g, T_THUD, 0.4, 6.0))
            loc = add((CAM_B['dist'], tg[1] - 0.6, tg[2] + CAM_B['up']), sh)
            C.aim(cam, loc, tg, lens=punch(g, T_THUD, CAM_B['lens'], 1.16))
    else:                                                                   # C
        sam.pose(_sam(g, yr))
        sh = C.shake(g, 0.06, 9.0, 5)
        loc = add((CAM_C['off'][0], yr + CAM_C['off'][1], CAM_C['off'][2]), sh)
        C.aim(cam, loc, (CAM_C['tgt'][0], yr + CAM_C['tgt'][1], CAM_C['tgt'][2]),
              lens=punch(g, T_REACH, CAM_C['lens'], CAM_C['punch']))
    S['br_n'].follow(g, noah, vel=nvel, period=0.6 if g < T_THUD else 0.75, strength=1.2)
    S['br_s'].follow(g, sam, vel=(0, V_TRAIN, 0), period=0.55, strength=1.2)
    S['moon_fill'].location = (cam.location.x * 0.5 - 4, cam.location.y - 2, 14)
    C.point_at(S['moon_fill'], (0, yr - 3, 2))
    snow_world(S['snow'], g, cam)


def probes():
    yr = y_rear(T0)
    return {'noah_head': S['noah'].head_pos(), 'noah_hand': S['noah'].hand('r'), 'sam_hand': S['sam'].hand('l') if not S['sam'].p['hidden'] else (0, 0, -99)}
