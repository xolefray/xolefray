"""shots_c.py - ACT C: Kevin and the chain reaction (S07-S10).  Owner: ANIMATOR C.

S07  "It popped right out. I collapsed."          ball rolls to a stop, Milo stares, plank-falls face down (thud).
S08  Kevin plods in, chomps the ball, belly-flops through the toddler hoop, shatters the backboard: 100%.
S09  the giant sky bar snaps to green 100%, then shatters over the town.
S10  vending machines burst + chip flood, the five-year sneeze, the trucks racked + "lightweight", arms pop off.
     THE FINAL FRAME (CUE['freeze']) is the poster frame.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  No state, no unseeded randomness.
Every camera / placement is a module constant so the director can nudge it.
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from world import look
import avatar as A
import props as P
import props_play as PL
import props_food as FD
import props_gym as G
import creatures as C
import bar99 as B
import set_town as T
import cast
from engine import project

F = 1.0 / FPS


# ------------------------------------------------------------------ helpers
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
    return x * x


def lerp(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def bump(t, dur):
    if t < 0 or t > dur:
        return 0.0
    return math.sin(math.pi * t / dur)


def punch(t, dur=4 * F, amt=1.0, settle=0.35):
    """0 before t=0; snaps to amt over dur with a small overshoot, then settles at amt."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return amt * 1.12 * (1 - (1 - u) ** 2)
    u = t - dur
    return amt * (1.0 + 0.12 * math.exp(-u / settle * 4.0) * math.cos(2 * math.pi * u / settle * 0.8))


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


def blink_at(t, period=3.1, phase=0.0, dur=0.16):
    u = (t + phase) % period
    return math.sin(math.pi * u / dur) if u < dur else 0.0


def cam_lerp(a, b, k):
    return {'pos': lerp(a['pos'], b['pos'], k), 'target': lerp(a['target'], b['target'], k),
            'fov': lerp(a['fov'], b['fov'], k)}


def zoom(cam, k):
    """fov multiplied by (1 - k)."""
    c = dict(cam)
    c['fov'] = cam['fov'] * (1.0 - k)
    return c


def face_px(cam, style, pose):
    """(x, y, head-block px) like tools/probe.face_px."""
    hc = A.head_center(style, pose)
    k = 0.6 * float(pose.get('scale', 1.0)) * float(cast.STYLES[style].get('scale') or 1.0)
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + k, hc[2])); b = project(cam, (hc[0], hc[1] - k, hc[2]))
    return (round(c[0]), round(c[1]), round(abs(a[1] - b[1])))


def kevin_px(cam, kp):
    hc = C.turtle_head(kp)
    s = 0.4 * float(kp.get('scale', 1.0))
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + s, hc[2])); b = project(cam, (hc[0], hc[1] - s, hc[2]))
    return (round(c[0]), round(c[1]), round(abs(a[1] - b[1])))


def pt_px(cam, p, size=0):
    c = project(cam, p)
    return (round(c[0]), round(c[1]), size)


def town():
    return list(T.town_items())


DAY = dict(radius=26)

# ------------------------------------------------------------------ shared placements
HOOP = PL.PLAY['hoop']
HOOP_YAW = PL.PLAY['yaw']['hoop']
RIM = PL.rim_point(HOOP, HOOP_YAW)
BALL_R = 0.42

# Milo: stands beside the hoop (cheated from milo_dunk), falls face-down toward the street; the flat body covers
# the same strip as PLAY['milo_flat'] (x 4.4, z -4.8 .. 0.4), head toward the street this time.
MILO_FEET = (4.4, 0.0, -4.8)
MILO_FALL_YAW = 0.0
KEVIN_DIR = (math.sin(math.radians(PL.PLAY['yaw']['kevin_walk'])), 0.0,
             math.cos(math.radians(PL.PLAY['yaw']['kevin_walk'])))
BALL_REST = (PL.PLAY['kevin_walk'][0] + 3.3 * KEVIN_DIR[0], BALL_R, PL.PLAY['kevin_walk'][2] + 3.3 * KEVIN_DIR[2])
BALL_POP = (2.2, 2.3, -3.9)            # S07 frame 0: just off the rim, heading to the street


def milo_flat_pose(face='stunned'):
    return _milo_fall(1.0, 1.0, face)


def _milo_fall(p, bounce_lift=0.0, face='stunned', blink=0.0):
    """p 0 standing .. 1 face down; rotates about the front toe edge so the front face lands on the grass."""
    pose = A.plank({'pos': MILO_FEET, 'yaw': MILO_FALL_YAW, 'face': face, 'blink': blink}, pitch=90.0 * p)
    yaw = math.radians(MILO_FALL_YAW)
    toe = (MILO_FEET[0] + 0.5 * math.sin(yaw), MILO_FEET[1] + 0.13 * math.sin(math.radians(90 * p)) + bounce_lift,
           MILO_FEET[2] + 0.5 * math.cos(yaw))
    pose.update(pivot=(0.0, 0.0, 0.5), pos=toe, ground=False)
    return pose


def _flat_milo():
    pose = _milo_fall(1.0)
    return pose, A.avatar_items('milo', pose)


# =================================================================== S07
CAM_S07_A = {'pos': (2.6, 5.6, 11.0), 'target': (3.1, 4.0, -3.6), 'fov': 52}       # medium-wide from the street
CAM_S07_B = {'pos': (5.4, 8.6, 8.6), 'target': (3.4, 4.7, -3.6), 'fov': 50}       # high front: he falls toward us
CAM_S07_B2 = {'pos': (5.3, 8.2, 8.9), 'target': (3.4, 1.0, -2.4), 'fov': 50}     # ...the tilt follows him down
S07_BALL_END = (1.9, BALL_R, -2.4)        # S07 ball stops in frame, screen-left of Milo (S08 cheats it to BALL_REST)
S07_BALL_T0 = 0.72        # v2: the ball popped out back in S06, so S07 opens on its last slow roll to a stop
S07_FALL = 0.30                                                                     # s from tip to impact


def _s07_ball(t):
    """S07 ball: bounces out from the rim and rolls to BALL_REST by ~0.9 s (t = s since the cut)."""
    T_END = 0.95
    s = ease_out(t / T_END)
    x = lerp(BALL_POP[0], S07_BALL_END[0], s)
    z = lerp(BALL_POP[2], S07_BALL_END[2], s)
    if t < 0.24:
        u = t / 0.24
        y = BALL_R + (BALL_POP[1] - BALL_R) * (1 - u * u)
    elif t < 0.52:
        u = (t - 0.24) / 0.28
        y = BALL_R + 0.75 * 4 * u * (1 - u)
    elif t < 0.70:
        u = (t - 0.52) / 0.18
        y = BALL_R + 0.22 * 4 * u * (1 - u)
    else:
        y = BALL_R
    dist = math.hypot(x - BALL_POP[0], z - BALL_POP[2])
    yaw = math.degrees(math.atan2(S07_BALL_END[0] - BALL_POP[0], S07_BALL_END[2] - BALL_POP[2]))
    return (x, y, z), (yaw, dist / BALL_R * 57.3, 0.0)


def _hoop_items(shatter=None):
    if shatter is None:
        return PL.prop('hoop', pos=HOOP, rot=(HOOP_YAW, 0, 0))
    return PL.prop('hoop', pos=HOOP, rot=(HOOP_YAW, 0, 0), shatter=shatter)


def s07(t, g):
    items = town() + _hoop_items()
    tc = g - CUT['S07'][0]
    bp, br = _s07_ball(tc + S07_BALL_T0)
    items += PL.prop('basketball', pos=bp, rot=br)
    t_fall0 = CUE['s07_thud'] - S07_FALL
    if g < CUE['s07_b2']:
        # b1: Milo watches the ball dribble away, blank; one slow blink
        cam = CAM_S07_A
        cam = dict(cam, fov=cam['fov'] * (1 - 0.03 * smooth(tc / 1.2)))
        hp = 14 * smooth((tc - 0.15) / 0.6)
        yaw = -14 * smooth((tc - 0.1) / 0.5)
        bl = 0.0
        tb = g - (CUE['s07_b2'] - 0.62)
        if 0 <= tb < 0.5:
            bl = math.sin(math.pi * tb / 0.5)
        pose = {'pos': MILO_FEET, 'yaw': yaw, 'face': 'stunned', 'head_pitch': hp, 'look': (-0.35, -0.6),
                'blink': bl, 'arm_l': (4, 4), 'arm_r': (4, 4)}
        items += A.avatar_items('milo', pose)
        dbg = {'milo': face_px(cam, 'milo', pose), 'ball': pt_px(cam, bp, 0)}
        return {'cam': cam, 'items': items, **look('day', center=MILO_FEET, radius=22), '_dbg': dbg}
    # b2: profile; rigid tip forward, impact ON s07_thud, one small bounce, dust, then dead still + tiny push-in
    tt = g - t_fall0
    td = g - CUE['s07_thud']
    if tt < 0:
        p, lift = 0.0, 0.0
        face = 'stunned'
    elif td < 0:
        p, lift = ease_in(tt / S07_FALL), 0.0
        face = 'stunned'
    else:
        p, lift = 1.0, 0.22 * bump(td, 0.2) + 0.05 * bump(td - 0.2, 0.12)
        face = 'stunned'
    # tiny wobble before the tip (he sways once, rigid)
    sway = 2.5 * bump(g - (t_fall0 - 0.35), 0.35)
    pose = _milo_fall(clamp(p + sway / 90.0, 0, 1), lift, face)
    items += A.avatar_items('milo', pose)
    cam = cam_lerp(CAM_S07_B, CAM_S07_B2, smooth((tt + 0.05) / (S07_FALL + 0.25)))
    if td >= 0:
        cam = shake(cam, td, amp=0.12, dur=0.25)
        cam = dict(cam, fov=CAM_S07_B['fov'] * (1 - 0.05 * smooth((td - 0.3) / 0.6)))
        P.set_camera(cam)
        for i, dz in enumerate((-3.6, -2.2, -0.8, 0.4)):
            items += P.puff((MILO_FEET[0] + (0.9 if i % 2 else -0.9), 0.25, MILO_FEET[2] + 4.6 + dz), 0.9, td)
    dbg = {'milo': face_px(cam, 'milo', pose), 'hoop_top': pt_px(cam, add(HOOP, (0, 4.6, 0)), 0),
           'ball': pt_px(cam, bp, 0)}
    return {'cam': cam, 'items': items, **look('day', center=(4.4, 0, -2.5), radius=22), '_dbg': dbg}


# =================================================================== S08
KEVIN_STOP = (BALL_REST[0] - 2.2 * KEVIN_DIR[0], 0.0, BALL_REST[2] - 2.2 * KEVIN_DIR[2])
KEVIN_SPEED = 0.85                                     # units / s (a plod)
CAM_S08_A = {'pos': (-0.6, 1.0, -3.6), 'target': (2.7, 1.0, 2.6), 'fov': 58}
CAM_S08_A0 = {'pos': (-0.6, 1.0, -3.6), 'target': (3.2, 1.0, 2.0), 'fov': 58}    # opens on Milo's body   # grass level, in front of Kevin
CAM_S08_B = {'pos': (-8.6, 0.6, -3.0), 'target': (1.5, 3.9, -5.6), 'fov': 56}
CAM_S08_C = {'pos': (0.5, 3.0, 5.2), 'target': (2.6, 2.0, -5.4), 'fov': 48}       # shatter: Kevin + hoop
KEVIN_SIT_YAW = 18.0


def _kevin_walk_pose(g):
    tw = CUE['s08_chomp'] - 0.35 - g                  # time left walking
    d = max(0.0, tw) * KEVIN_SPEED
    pos = (KEVIN_STOP[0] - d * KEVIN_DIR[0], 0.0, KEVIN_STOP[2] - d * KEVIN_DIR[2])
    kp = {'pos': pos, 'yaw': PL.PLAY['yaw']['kevin_walk'], 'head': 1.0, 'blink': blink_at(g, 2.7, 0.9)}
    if tw > 0:
        kp['walk'] = (g - CUT['S08'][0]) * 0.75
    return kp


def _look_at_cam_yaw(kp, cam_pos, lim=40.0):
    h = C.turtle_head(dict(kp, head_yaw=0.0))
    want = math.degrees(math.atan2(cam_pos[0] - h[0], cam_pos[2] - h[2]))
    d = (want - kp['yaw'] + 180.0) % 360.0 - 180.0
    return clamp(d, -lim, lim)


def _s08_b1(g):
    tcm = g - CUE['s08_chomp']
    kp = _kevin_walk_pose(g)
    # reach: head dips + jaw opens before the chomp, snaps shut ON the cue, lifts back with a little overshoot
    if tcm < -0.3:
        hp, jaw = 0.0, 0.0
    elif tcm < 0:
        u = (tcm + 0.3) / 0.3
        hp, jaw = 24 * smooth(u), 1.0 * smooth(u / 0.6)
    else:
        hp = 24 * (1 - smooth(tcm / 0.18)) - 5 * bump(tcm - 0.15, 0.2)
        jaw = 0.75
    kp.update(head_pitch=hp, jaw=jaw, head_yaw=_look_at_cam_yaw(kp, CAM_S08_A['pos']))
    if tcm >= 0:
        kp['chew'] = None
        # the beat: dead stare into the lens, one slow blink
        tb = tcm - 0.45
        kp['blink'] = math.sin(math.pi * tb / 0.32) if 0 <= tb < 0.32 else 0.0
    tc = g - CUT['S08'][0]
    cam = cam_lerp(CAM_S08_A0, CAM_S08_A, smooth((tc - 0.3) / 1.4))
    cam['fov'] = CAM_S08_A['fov'] * (1 - 0.06 * smooth(tc / 2.0) - 0.08 * punch(tcm, dur=3 * F, amt=1.0) * (tcm >= 0))
    if tcm >= 0:
        cam = shake(cam, tcm, amp=0.04, dur=0.2)
    milo_pose, milo = _flat_milo()
    items = town() + _hoop_items() + milo + C.turtle_items(kp)
    if tcm < 0:
        items += PL.prop('basketball', pos=BALL_REST, rot=_s07_ball(5.0)[1])
    else:
        items += PL.kevin_ball(kp)
    dbg = {'kevin': kevin_px(cam, kp), 'ball': pt_px(cam, BALL_REST if tcm < 0 else PL.kevin_ball_pos(kp), 0),
           'milo_head': pt_px(cam, A.head_center('milo', milo_pose), 0)}
    return {'cam': cam, 'items': items, **look('day', center=kp['pos'], radius=18), '_dbg': dbg}


def _flop_k(t):
    """t = s since sfx_s08_flight.  k 0..0.45 leap, apex hang, drop, k 0.83 ON s08_slam, k 1 just after."""
    ts = CUE['s08_slam'] - CUE['sfx_s08_flight']
    if t < 0.2:
        return 0.45 * ease_out(t / 0.2)
    if t < ts - 0.24:
        return 0.45 + 0.15 * (t - 0.2) / (ts - 0.44)
    if t < ts:
        return 0.6 + 0.23 * ease_in((t - (ts - 0.24)) / 0.24)
    return 0.83 + 0.17 * clamp((t - ts) / 0.1)


def _s08_b2(g):
    t = g - CUE['sfx_s08_flight']
    k = _flop_k(t)
    pos, pitch = PL.flop_path(PL.PLAY['kevin_from'], PL.PLAY['yaw']['kevin_from'], k)
    td = g - CUE['s08_slam']
    sq = 1.0
    if td >= 0.1:
        sq = 1.0 - 0.22 * math.exp(-(td - 0.1) * 9) * math.cos((td - 0.1) * 30)
    kp = {'pos': pos, 'yaw': PL.PLAY['yaw']['kevin_from'], 'pitch': pitch, 'jaw': 0.75, 'head': 1.0,
          'squash': sq, 'blink': 0.0}
    cam = dict(CAM_S08_B)
    cam['fov'] = CAM_S08_B['fov'] * (1 - 0.07 * smooth(t / 0.55))
    cam = shake(cam, td, amp=0.35, dur=0.45, freq=18)
    milo_pose, milo = _flat_milo()
    items = town() + _hoop_items(sway_t=None) if False else town() + _hoop_items()
    items += milo + C.turtle_items(kp) + PL.kevin_ball(kp, spin=t * 2.0)
    if td >= 0:
        P.set_camera(cam)
        items += P.puff((RIM[0], 0.3, RIM[2]), 1.6, td)
        items += P.puff((RIM[0] + 1.0, 0.3, RIM[2] + 0.6), 1.1, td - 0.05)
    dbg = {'kevin': kevin_px(cam, kp), 'rim': pt_px(cam, RIM, 0)}
    return {'cam': cam, 'items': items, **look('day', center=HOOP, radius=18), '_dbg': dbg}


def _s08_b3(g):
    tcr = g - CUE['s08_crunch']
    land, _ = PL.flop_path(PL.PLAY['kevin_from'], PL.PLAY['yaw']['kevin_from'], 1.0)
    kp = {'pos': land, 'yaw': KEVIN_SIT_YAW, 'jaw': 0.75, 'head': 1.0, 'blink': 0.0}
    tro = g - CUE['sfx_s08_rollout']
    if tcr >= 0:
        kp['squash'] = 1.0 - 0.08 * math.exp(-tcr * 8) * math.cos(tcr * 28)
    tb = g - (CUE['s08_crunch'] + 0.75)
    kp['blink'] = math.sin(math.pi * tb / 0.22) if 0 <= tb < 0.22 else 0.0
    if tro > -0.15:
        kp['jaw'] = 0.75 + 0.25 * bump(tro + 0.15, 0.45)
    cam = dict(CAM_S08_C)
    tz = g - CUT['S08'][0]
    cam['fov'] = CAM_S08_C['fov'] * (1 - 0.22 * punch(tcr, dur=3 * F, amt=1.0) + 0.0)
    if tcr >= 0:
        cam['fov'] = CAM_S08_C['fov'] * (1 - 0.22 * punch(tcr, dur=3 * F) + 0.05 * smooth((tcr - 0.4) / 1.2))
    cam = shake(cam, tcr, amp=0.22, dur=0.4, freq=20)
    milo_pose, milo = _flat_milo()
    items = town() + milo + C.turtle_items(kp)
    if tcr < 0:
        items += _hoop_items()
    else:
        P.set_camera(cam)
        items += _hoop_items(shatter=tcr) + PL.backboard_shatter(HOOP, HOOP_YAW, tcr)
    # ball: in the jaws, rolls out on sfx_s08_rollout toward the camera-right
    if tro < 0:
        items += PL.kevin_ball(kp)
        bp = PL.kevin_ball_pos(kp)
    else:
        b0 = PL.kevin_ball_pos(kp)
        d = 2.2 * ease_out(tro / 1.3)
        dirx, dirz = -0.92, 0.38
        y = BALL_R + max(0.0, (b0[1] - BALL_R) * (1 - (tro / 0.18) ** 2)) if tro < 0.18 else BALL_R + 0.18 * bump(tro - 0.18, 0.22)
        bp = (b0[0] + dirx * d, y, b0[2] + dirz * d)
        items += PL.prop('basketball', pos=bp, rot=(33, -d / BALL_R * 57.3, 0))
    # bar sticker over the hoop: 99 judder -> 100 GREEN on the crunch
    st_pt = add(HOOP, (0.0, 4.7, 0.0))
    if tcr < 0:
        ov = B.sticker(cam, st_pt, g - CUE['s08_b3'] + 1.0, pct=99, w=340, dy=-150, pointer=False)
    else:
        ov = B.sticker(cam, st_pt, tcr, pct=100, w=340, dy=-150, pointer=False)
    dbg = {'kevin': kevin_px(cam, kp), 'milo_feet': pt_px(cam, (4.4, 0.4, -4.6), 0), 'ball': pt_px(cam, bp, 0)}
    if ov:
        dbg['bar'] = (ov['xy'][0], ov['xy'][1], 120)
    return {'cam': cam, 'items': items, **look('day', center=land, radius=18), 'overlay': [ov] if ov else [],
            '_dbg': dbg}


def s08(t, g):
    if g < CUE['sfx_s08_flight']:
        return _s08_b1(g)
    if g < CUE['s08_b3']:
        return _s08_b2(g)
    return _s08_b3(g)


# =================================================================== S09
CAM_S09_A = dict(B.CAMS['sky'])
CAM_S09_END = {'pos': (0.0, 6.5, 31.0), 'target': (0.0, 33.0, -40.0), 'fov': 66}
SKY_POST = {'bloom': 0.45, 'vignette': 0.1, 'grade': (255, 255, 255), 'saturation': 1.1}
CROWD_S09 = ('t1', 'milo', 't5', 't4', 't2', 't6')


def s09(t, g):
    tdg = g - CUE['s09_ding']
    tsh = g - CUE['s09_shatter']
    items = town()
    if tsh < 0:
        if tdg < 0:
            items += B.sky_bar(99, g - CUT['S09'][0] + 0.4)
        else:
            items += B.sky_bar(100, tdg)
        cam = dict(CAM_S09_A)
        tz = g - CUT['S09'][0]
        cam['fov'] = CAM_S09_A['fov'] * (1 - 0.05 * smooth(tz / 2.0) - 0.08 * punch(tdg, dur=3 * F)
                                         - 0.05 * punch(g - CUE['s09_b2'], dur=4 * F))
    else:
        items += B.sky_bar(100, 0.0, shatter=tsh)
        k = smooth(tsh / 0.6)
        cam = cam_lerp(CAM_S09_A, CAM_S09_END, k)
        cam = shake(cam, tsh, amp=0.6, dur=0.6, freq=16)
        # townspeople on the street below throw their arms up as the pull-back reveals them
        for i, (p, y) in enumerate(zip(B.SKY['crowd'], B.SKY['crowd_yaw'])):
            ph = 0.37 * i
            up = 160 + 14 * math.sin(2 * math.pi * 2.2 * tsh + ph)
            pose = {'pos': p, 'yaw': y, 'head_pitch': -30, 'face': 'stunned' if i == 1 else 'happy',
                    'arm_l': (up, 18), 'arm_r': (up, 18), 'lift': 0.35 * abs(math.sin(math.pi * 2.0 * tsh + ph))}
            items += A.avatar_items(CROWD_S09[i], pose)
    sky = B.SKY['pos']
    dbg = {'bar': pt_px(cam, sky, 300)}
    return {'cam': cam, 'items': items, **look('day', center=(0, 0, 6), radius=30, post=SKY_POST), '_dbg': dbg}


# =================================================================== S10
VEND = FD.FOOD['vending']
VEND_YAW = FD.FOOD['yaw']['vending']
STU = FD.FOOD['vend_guy_side']
CAM_S10_VEND = {'pos': (0.4, 4.6, 16.5), 'target': (0.4, 4.7, 0.9), 'fov': 44}
CAM_S10_FLOOD = {'pos': (4.0, 13.0, 24.0), 'target': (-1.5, 7.6, 7.0), 'fov': 46}
FLOOD_X = FD.FOOD['flood_x']
S10_FLOOD_CUT = 1.0                     # s after s10_boom
S10_FLOOD_DUR = 1.25                    # chip_flood k 0 -> 1
STU_RIDE_X = -1.5

SNEEZER = FD.FOOD['sneezer']
SNEEZE_YAW = FD.FOOD['yaw']['sneezer']
CAM_S10_SNEEZE = {'pos': (6.0, 4.9, 10.6), 'target': (7.4, 4.9, 1.5), 'fov': 42}
CAM_S10_STREET = {'pos': (13.0, 3.4, 14.5), 'target': (-2.0, 4.6, 6.5), 'fov': 50}
SNEEZE_CUT = 0.42                       # s after s10_achoo: cut to the street
STREET_HOLD = 0.62                      # the street shot runs into b3 by this much past the cut... (>= 0.6 s)
PICKUP0 = (3.0, 0.0, 7.2)

BENCH = G.GYM['bench']
BENCH_YAW = G.GYM['yaw']['bench']
CAM_S10_LAWN = {'pos': (31.5, 3.2, 9.0), 'target': (20.0, 5.6, -4.8), 'fov': 45}
# After the lie-to-stand hard cut he stands at the front of his driveway, the racked stack behind him (upper
# left), facing a high 3/4 street-side camera.  The popped arms fly BACK over his shoulders (ARM_BACK), land
# behind-beside him and roll down the driveway toward the street: at the freeze they are just behind his feet
# line, which is the only way a 220 px head and both arms on the ground fit the 9:16 frame (see report).
LIFT_POS = (24.0, 0.0, -1.5)
LIFT_YAW = 70.0
ARM_OFF = (-1.5, 0.0, -3.5)             # world drift added to the arms during their flight (lands them behind him)
CAM_S10_STAND = {'pos': (32.6, 7.0, 2.2), 'target': (24.0, 5.4, -1.6), 'fov': 50}
STAND_CUT = 0.55                        # s after s10_clang: hard cut to the standing medium
CAM_S10_FINAL = {'pos': (31.52, 9.0, 1.24), 'target': (24.12, 4.8, -1.83), 'fov': 52}
CAM_S10_B4 = {'pos': (30.9, 7.8, 1.2), 'target': (24.0, 5.2, -1.5), 'fov': 48}
ARM_TIME_SCALE = 0.7


def _street_start():
    return CUE['s10_achoo'] + SNEEZE_CUT


def _b3_start():
    return _street_start() + STREET_HOLD


def _vend_items(burst=None, shake_t=None, swing=0.0):
    return FD.prop('vending', pos=VEND, rot=(VEND_YAW, 0, 0), stuck=burst is None or burst <= 0.0, swing=swing,
                   shake=shake_t, burst=burst or 0.0)


def _settled_hoop():
    return _hoop_items(shatter=6.0) + PL.backboard_shatter(HOOP, HOOP_YAW, 6.0)


def _s10_vend(g):
    tb = g - CUE['s10_boom']
    cam = dict(CAM_S10_VEND)
    tz = g - CUT['S10'][0]
    cam['fov'] = CAM_S10_VEND['fov'] * (1 - 0.04 * smooth(tz / 1.1))
    if tb >= 0:
        cam['fov'] = CAM_S10_VEND['fov'] * (0.96 + 0.08 * ease_out(tb / 0.25))       # blast pushes the lens back
        cam = shake(cam, tb, amp=0.35, dur=0.5)
    P.set_camera(cam)
    items = town() + _settled_hoop()
    if tb < 0:
        items += _vend_items(None, shake_t=g, swing=g)
        sh = 1.5 * math.sin(2 * math.pi * 7 * g)
        pose = {'pos': STU, 'yaw': FD.FOOD['yaw']['vend_guy_side'], 'arm_l': (82, -4), 'arm_r': (82, -4),
                'face': 'strain', 'sweat': 2, 'bend': 6 + sh, 'roll': sh * 0.5}
    else:
        items += _vend_items(clamp(tb / 0.15), shake_t=None)
        items += FD.chip_burst(FD.window_center(VEND, VEND_YAW), tb, n=60, yaw=VEND_YAW)
        u = tb
        # blown back: ballistic toward -X / +Z, spinning, flailing
        pos = (STU[0] - 5.5 * u, STU[1] + max(0.0, 6.0 * u - 7.5 * u * u), STU[2] + 4.0 * u)
        pose = {'pos': pos, 'yaw': FD.FOOD['yaw']['vend_guy_side'] + 40 * u, 'pitch': -70 * clamp(u / 0.5),
                'roll': 25 * u, 'arm_l': (160, 40), 'arm_r': (150, 35), 'leg_l': (40, 10), 'leg_r': (-20, 10),
                'face': 'shocked'}
        items += P.burst(add(FD.window_center(VEND, VEND_YAW), (0, 0, 1.2)), tb, n=28, speed=8.0)
    items += A.avatar_items('stu5', pose)
    dbg = {'stu5': face_px(cam, 'stu5', pose), 'vend': pt_px(cam, add(VEND, (0, 3.1, 1.0)), 0)}
    return {'cam': cam, 'items': items, **look('day', center=VEND, radius=22), '_dbg': dbg}


def _s10_flood(g):
    tf = g - (CUE['s10_boom'] + S10_FLOOD_CUT)
    k = 0.3 + 0.7 * ease_out(tf / S10_FLOOD_DUR)      # the street is already filling when we cut in
    # stu5 surfs the wave crest toward the camera, standing, arms thrown up, laughing
    z = lerp(2.0, 8.5, k)
    y = FD.flood_height(STU_RIDE_X, z, k, FLOOD_X[0], FLOOD_X[1])
    bob = 0.15 * math.sin(2 * math.pi * 1.6 * g)
    sw = math.sin(2 * math.pi * 1.1 * g)
    pose = {'pos': (STU_RIDE_X, y + 0.4 + bob, z), 'yaw': 20.0 + 8 * sw, 'roll': 6 * sw, 'face': 'laugh',
            'arm_l': (165 + 10 * math.sin(9 * g), 25), 'arm_r': (165 + 10 * math.sin(9 * g + 1.3), 25),
            'leg_l': (22, 6), 'leg_r': (-18, 6), 'bend': -6}
    cam = dict(CAM_S10_FLOOD)
    cam['target'] = (CAM_S10_FLOOD['target'][0], y + 4.6 + 0.6 * bob, CAM_S10_FLOOD['target'][2] + 0.6 * (z - 5))
    cam['fov'] = CAM_S10_FLOOD['fov'] * (1 - 0.06 * smooth(tf / 1.8))
    cam = shake(cam, tf, amp=0.15, dur=1.0, freq=9)
    items = town() + FD.chip_flood(FLOOD_X[0], FLOOD_X[1], k, g)
    for key in ('vending', 'vending2', 'vending3'):
        items += FD.prop('vending', pos=FD.FOOD[key], rot=(0, 0, 0), stuck=False, burst=1.0)
    items += A.avatar_items('stu5', pose)
    dbg = {'stu5': face_px(cam, 'stu5', pose)}
    return {'cam': cam, 'items': items, **look('day', center=(STU_RIDE_X, 0, 6), radius=30), '_dbg': dbg}


def _sneezer_pose(g):
    ta = g - CUE['s10_achoo']
    t0 = g - CUE['s10_b2']
    if ta < -3 * F:
        k = 0.0
    else:
        k = clamp((ta + 3 * F) / (3 * F))
    pose = FD.sneeze_pose(SNEEZER, SNEEZE_YAW, k)
    if ta < -3 * F:
        # wind-up "ah... ah..." : leans further back in two hitches, trembling, flush rising
        w = 0.5 * smooth(t0 / 0.25) + 0.5 * smooth((t0 - 0.55) / 0.25)
        tr = 0.8 * math.sin(2 * math.pi * 11 * g) * smooth(t0 / 0.4)
        pose['bend'] = pose.get('bend', 0.0) - 7 * w + tr
        pose['head_pitch'] = pose.get('head_pitch', 0.0) - 8 * w
        pose['flush'] = 0.6 + 0.4 * w
    elif ta >= 0:
        pose['face'] = 'scream' if ta < 0.22 else 'relieved'
        pose['flush'] = max(0.0, 1.0 - ta * 2.5)
        pose['bend'] = pose.get('bend', 0.0) + 4 * math.exp(-ta * 6) * math.cos(ta * 25)
    return pose


def _s10_sneeze(g):
    ta = g - CUE['s10_achoo']
    pose = _sneezer_pose(g)
    cam = dict(CAM_S10_SNEEZE)
    t0 = g - CUE['s10_b2']
    cam['fov'] = CAM_S10_SNEEZE['fov'] * (1 - 0.05 * smooth(t0 / 1.3))
    if ta >= 0:
        cam['fov'] = cam['fov'] * (1 + 0.1 * ease_out(ta / 0.2))
        cam = shake(cam, ta, amp=0.25, dur=0.45)
    P.set_camera(cam)
    items = town() + A.avatar_items('sneezer', pose)
    nest_m = P.on_head('sneezer', _sneezer_pose(CUE['s10_achoo'] - 0.5))
    if ta < 0:
        items += FD.cobwebbed('sneezer', pose, g)
        items += P.prop('nest', m=P.on_head('sneezer', pose))
    else:
        o, d = FD.sneeze_origin('sneezer', pose)
        items += FD.sneeze_gust(o, d, ta)
        # cobwebs + nest blown off: up and back, tumbling
        back = (-d[0], 0.0, -d[2])
        for i in range(4):
            rng = np.random.default_rng([11, i, 3])
            v = rng.uniform(0.6, 1.2, 3)
            p0 = add(SNEEZER, (rng.uniform(-0.8, 0.8), 4.0 + rng.uniform(0, 0.8), rng.uniform(-0.5, 0.5)))
            p = (p0[0] + back[0] * 7 * v[0] * ta, p0[1] + 5 * v[1] * ta, p0[2] + back[2] * 7 * v[0] * ta)
            items += FD.prop('cobweb', pos=p, rot=(400 * v[2] * ta, 300 * v[1] * ta, 0), kind='full', size=0.9)
        hp = (nest_m[0][3], nest_m[1][3], nest_m[2][3])
        p = (hp[0] + back[0] * 6 * ta, hp[1] + 7 * ta - 4 * ta * ta, hp[2] + back[2] * 6 * ta)
        items += P.prop('nest', pos=p, rot=(500 * ta, 200 * ta, 120 * ta))
    dbg = {'sneezer': face_px(cam, 'sneezer', pose)}
    return {'cam': cam, 'items': items, **look('day', center=SNEEZER, radius=20), '_dbg': dbg}


def _s10_street(g):
    ta = g - CUE['s10_achoo']
    ts = g - _street_start()
    cam = dict(CAM_S10_STREET)
    cam['fov'] = CAM_S10_STREET['fov'] * (1 - 0.06 * smooth(ts / STREET_HOLD))
    cam = shake(cam, ts, amp=0.1, dur=0.6, freq=14)
    P.set_camera(cam)
    items = town()
    # the gust tearing down the road (kept in its bright early phase so it never fogs the frame)
    items += FD.sneeze_gust((9.5, 3.0, 7.0), (-1.0, 0.05, -0.05), 0.18 + 0.35 * clamp(ts / STREET_HOLD),
                            length=20.0, spread=14.0)
    # red pickup flipped end over end down the street
    u = max(0.0, ta - 0.2)
    px = PICKUP0[0] - 9.0 * u - 5.0 * u * u
    py = max(0.0, 7.5 * u - 3.0 * u * u)
    items += G.prop('pickup', pos=(px, py, PICKUP0[2] - 0.6 * u), rot=(90 + 25 * u, 0, 260 * u), color=G.RED,
                    wheel=900 * u)
    # chip bags tumbling away in the gust
    for i in range(14):
        rng = np.random.default_rng([21, i, 7])
        r = rng.uniform(0, 1, 6)
        p0 = (4.0 + 6.0 * r[0], 0.6 + 1.5 * r[1], 4.0 + 6.0 * r[2])
        sp = 10 + 8 * r[3]
        bx = p0[0] - sp * u
        by = p0[1] + max(-p0[1] + 0.3, (3 + 3 * r[4]) * u - 2.5 * u * u)
        items += FD.prop('chip_bag', pos=(bx, by, p0[2] + 2 * (r[5] - 0.5) * u),
                         rot=(700 * r[4] * u, 500 * r[5] * u, 300 * r[3] * u), color=i % 6, lod=1, scale=1.4)
    dbg = {'truck': pt_px(cam, (px, py + 2.3, PICKUP0[2]), 0)}
    return {'cam': cam, 'items': items, **look('day', center=(4, 0, 7), radius=26), '_dbg': dbg}


def _rig_k(g):
    tc = g - CUE['s10_clang']
    if tc < -3 * F:
        return 0.0
    return ease_in(clamp((tc + 3 * F) / (3 * F)))


def _s10_lawn(g):
    tc = g - CUE['s10_clang']
    k = _rig_k(g)
    shk = 0.5 if tc < 0 else 0.5 + 0.8 * math.exp(-tc * 5)
    rig = G.bench_rig(BENCH, BENCH_YAW, k, g, shake=shk)
    face = 'strain' if tc < 0 else 'shocked' if tc < 0.25 else 'smug'
    lifter = dict(rig['pose'], face=face, sweat=3 if tc < 0 else 2)
    cam = dict(CAM_S10_LAWN)
    t0 = g - _b3_start()
    cam['fov'] = CAM_S10_LAWN['fov'] * (1 - 0.05 * smooth(t0 / 0.7) - 0.1 * punch(tc, dur=3 * F))
    cam = shake(cam, tc, amp=0.3, dur=0.45)
    items = town() + rig['items'] + A.avatar_items('gymbro', lifter)
    items += G.prop('day_sign', pos=G.GYM['sign'], rot=(G.GYM['yaw']['sign'], 0, 0))
    if tc < 0:
        ov = B.sticker(cam, rig['gap_point'], g - _b3_start() + 0.5, pct=99, w=300, dy=-170, label='DAY 4')
    else:
        ov = B.sticker(cam, rig['gap_point'], tc, pct=100, w=300, dy=-170, label='DAY 4')
    dbg = {'gymbro': face_px(cam, 'gymbro', lifter), 'gap': pt_px(cam, rig['gap_point'], 0)}
    if ov:
        dbg['bar'] = (ov['xy'][0], ov['xy'][1], 110)
    return {'cam': cam, 'items': items, **look('day', center=BENCH, radius=26), 'overlay': [ov] if ov else [],
            '_dbg': dbg}


def _stand_base():
    return dict(G.stand_after(BENCH, BENCH_YAW), pos=LIFT_POS, yaw=LIFT_YAW)


def _flex_k(g):
    tl = g - CUE['s10_light']
    if tl < -2 * F:
        return 0.0
    u = (tl + 2 * F) / (4 * F)
    if u < 1:
        return 1.1 * ease_out(u)
    return 1.0 + 0.1 * math.exp(-(tl - 2 * F) * 8) * math.cos((tl - 2 * F) * 30)


def _light_face(g):
    tl = g - CUE['s10_light']
    if tl < 0:
        return 'smug'
    if tl < 0.16 or 0.24 <= tl < 0.44:
        return 'yell'
    if tl < 0.24:
        return 'smug'
    return 'laugh'


def _s10_stand(g):
    tl = g - CUE['s10_light']
    rig = G.bench_rig(BENCH, BENCH_YAW, 1.0, g, shake=0.0)
    pose = G.flex_pose(_stand_base(), clamp(_flex_k(g), 0, 1.1))
    pose.update(face=_light_face(g), sweat=1, blink=blink_at(g, 2.9, 0.4),
                head_pitch=-6 * bump(tl, 0.5), lift=0.12 * bump(tl, 0.3))
    cam = dict(CAM_S10_STAND)
    t0 = g - (CUE['s10_clang'] + STAND_CUT)
    cam['fov'] = CAM_S10_STAND['fov'] * (1 - 0.04 * smooth(t0 / 1.4) - 0.1 * punch(tl, dur=3 * F))
    items = town() + rig['items'] + A.avatar_items('gymbro', pose)
    dbg = {'gymbro': face_px(cam, 'gymbro', pose)}
    return {'cam': cam, 'items': items, **look('day', center=LIFT_POS, radius=24), '_dbg': dbg}


def _arm_t(ta):
    """time fed to arms_off (ARM_TIME_SCALE < 1 slows the roll after the bounce)."""
    if ta < 0.8:
        return ta
    return 0.8 + (ta - 0.8) * ARM_TIME_SCALE


def _arms(pop_pose, ta, cam):
    """arms_off with the arms drifting back (ARM_BACK) during their flight, + our own pop / landing fx."""
    out = []
    it = G.arms_off('gymbro', pop_pose, _arm_t(ta), G.GYM['driveway_dir'], fx=False)
    for k, i in enumerate(it):
        t_arm = ta - (0.0 if k < 4 else G.POP2)
        d = smooth(t_arm / 0.55)
        j = dict(i)
        m = np.array(i['m'], float).copy()
        m[0][3] += ARM_OFF[0] * d
        m[2][3] += ARM_OFF[2] * d
        j['m'] = m
        out.append(j)
    P.set_camera(cam)
    for k, t0 in ((0, 0.0), (1, G.POP2)):
        tp = ta - t0
        if tp < 0:
            continue
        sh = G.arms_off('gymbro', pop_pose, t0 + 1e-3, G.GYM['driveway_dir'], fx=False)
        sh = sh[0] if k == 0 else sh[4] if len(sh) > 4 else sh[0]
        sp = (sh['m'][0][3], sh['m'][1][3], sh['m'][2][3])
        out += P.burst(sp, tp, n=18, color=(255, 236, 150), speed=5.0)
        out += P.puff(sp, 0.9, tp)
        tl = tp - 0.6
        if tl >= 0:
            lp = out[4 * k]['m']
            out += P.puff((lp[0][3], 0.2, lp[2][3]), 1.2, tl)
    return out


def _s10_pop(g):
    ta = g - CUE['s10_pop1']
    rig = G.bench_rig(BENCH, BENCH_YAW, 1.0, g, shake=0.0)
    pop_pose = G.flex_pose(_stand_base(), 1.0)
    pose = dict(pop_pose)
    look_dn = smooth((ta - 0.85) / 0.3)
    face = 'laugh' if ta < 0 else 'smug' if ta < 0.85 else 'nervous_smile'
    pose.update(face=face, sweat=1 if ta < 0.85 else 2, head_pitch=-16 * look_dn, look=(-0.25 * look_dn, -0.75 * look_dn),
                blink=blink_at(g, 3.3, 1.1), **G.arms_pose_keys(ta))
    if ta >= 0:
        pose['lift'] = 0.1 * bump(ta, 0.12) + 0.1 * bump(ta - G.POP2, 0.12)
    cam = cam_lerp(CAM_S10_B4, CAM_S10_FINAL, smooth((g - CUE['s10_b4']) / 0.9))
    # whip-zoom to the empty shoulders, then ease back to the poster framing
    tw = g - CUE['sfx_s10_whip']
    if tw >= 0:
        zin = 0.2 * (punch(tw, dur=3 * F) if tw < 0.45 else 1.0) * (1 - smooth((tw - 0.45) / 0.55))
        sh = add(A.head_center('gymbro', pop_pose), (0, -0.2, 0))
        cam = dict(cam, fov=cam['fov'] * (1 - zin), target=lerp(cam['target'], sh, zin / 0.2 * 0.5))
    cam = shake(cam, ta, amp=0.06, dur=0.2)
    cam = shake(cam, g - CUE['s10_pop2'], amp=0.06, dur=0.2, seed=1.3)
    P.set_camera(cam)
    items = town() + rig['items'] + A.avatar_items('gymbro', pose)
    arms = _arms(pop_pose, ta, cam) if ta >= 0 else []
    items += arms
    dbg = {'gymbro': face_px(cam, 'gymbro', pose)}
    if ta >= 0:
        it = arms[:8] if ta >= G.POP2 else arms[:4]
        for nm, sl in (('armR', it[:4]), ('armL', it[4:8])) if len(it) >= 8 else (('armR', it[:4]),):
            c = np.mean([[i['m'][0][3], i['m'][1][3], i['m'][2][3]] for i in sl], axis=0)
            e0 = project(cam, (sl[0]['m'][0][3], sl[0]['m'][1][3], sl[0]['m'][2][3]))
            e1 = project(cam, (sl[-1]['m'][0][3], sl[-1]['m'][1][3], sl[-1]['m'][2][3]))
            dbg[nm] = pt_px(cam, tuple(c), round(math.hypot(e0[0] - e1[0], e0[1] - e1[1])))
    dbg['rack_bar'] = pt_px(cam, rig['bar'], 0)
    return {'cam': cam, 'items': items, **look('day', center=LIFT_POS, radius=24), '_dbg': dbg}


def s10(t, g):
    if g < CUE['s10_boom'] + S10_FLOOD_CUT:
        return _s10_vend(g)
    if g < CUE['s10_b2']:
        return _s10_flood(g)
    if g < _street_start():
        return _s10_sneeze(g)
    if g < _b3_start():
        return _s10_street(g)
    if g < CUE['s10_clang'] + STAND_CUT:
        return _s10_lawn(g)
    if g < CUE['s10_b4']:
        return _s10_stand(g)
    return _s10_pop(g)


SHOTS = {'S07': s07, 'S08': s08, 'S09': s09, 'S10': s10}
