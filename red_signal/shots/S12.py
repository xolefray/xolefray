"""S12 - TAKEN (night, headlight cones). Animator C.
b1  A  low side-front tracking with Sam: the snow between the ties ahead cracks; two long PALE arms shoot up out of
       it BETWEEN THE TIES, outside his legs, and clamp his ankles on `grab`; the camera jolts to a stop with him.
    B  high front 3/4 from the train side: Sam pinned, reaching for the receding train; pale hands on his ankles.
b2  C  front medium: yanked straight down through the snow; gone on `thump` (chunk burst, kick).
b3  D  rail level, dead still: the hole seals to flat snow between the ties; the caboose lights recede (`dropout`).
"""
import math
import numpy as np
from mathutils import Vector
from timing import CUT, CUE
from blk import core as C, rig, sets, fx, looks
from blk.sets import TIE_Z

NAME = 'S12'
T0 = CUT['S12'][0]
T1 = CUT['S12'][1]
FRAMES = round((T1 - T0) * 30)
LOOK = 'night'

G, T_B2, T_THUD, T_B3 = CUE['grab'], CUE['s12_b2'], CUE['thump'], CUE['s12_b3']
CRACK0 = G - 0.55                 # snow between the ties starts to crack
BURST = G - 0.18                  # arms shoot up
CUT_B = G + 1.5                   # second b1 setup
SINK0 = T_THUD - 0.42             # the yank starts
SEAL0, SEAL1 = T_B3 + 0.1, T_B3 + 0.7

V_TRAIN = 11.0
Y_GRAB = 60.0                     # Sam's feet when caught (centre of a gap between two ties)
SAM_GAP = 8.0                     # Sam behind the deck edge while running (camera fits between)
ARM_GAP = 3.4                     # pale arms come up OUTSIDE his legs
BURST_PEAK = 0.66                 # how high the arms shoot before clamping down on the ankles
SNOW_Z = 0.40                     # top of the snow lying between the ties
CAM_A = dict(off=(4.4, 6.4, 3.6), tgt=(0.0, 0.2, 4.9), lens=15.0, tilt=3.3, punch=1.5)        # relative to Sam's feet
CAM_B = dict(loc=(-4.5, Y_GRAB + 11.5, 9.0), tgt=(0.0, Y_GRAB + 0.3, 4.1), lens=24.0)
CAM_C = dict(loc=(3.2, Y_GRAB + 11.0, 3.4), tgt=(0.0, Y_GRAB, 4.2), lens=24.0)
CAM_D = dict(loc=(0.6, Y_GRAB - 7.0, 1.9), tgt=(0.0, Y_GRAB + 16.0, 1.75), lens=30.0, push=0.35)
FLOOD = dict(apex=(2.6, 4.0, 10.6), tgt=(2.5, -24.0, 0.0), sweep=7.0, energy=4000.0, r1=3.2, glow=0.2)
S = {}


def y_rear(g):
    return Y_GRAB + SAM_GAP + V_TRAIN * (g - G)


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
    sets.rail_line(-20, 320, density=0.8, seed=13)
    C.box('snow_patch', (4.3, 9.0, 0.1), sets.SNOW, (0, Y_GRAB, SNOW_Z - 0.05), None, 0.03)
    S['train'] = sets.train(y=y_rear(T0), cars=('caboose', 'car'))
    S['train'].set_tail(0.6); S['train'].set_lock('red')
    S['floods'] = build_floods(S['train'])
    S['sam'] = rig.Avatar('sam')
    S['br'] = fx.Breath('br_sam', seed=4, period=0.55)
    S['arms'] = fx.PaleArms((0, Y_GRAB, SNOW_Z - 0.04), gap=ARM_GAP, length=7.0)
    S['hole'] = fx.SnowHole((0, Y_GRAB, SNOW_Z + 0.01), radius=2.0)
    S['snow'] = fx.Snow(center=(0, 0, 7), half=(12, 22, 8), n=1600, size=0.06, seed=32, speed=1.1)
    S['fill'] = C.light('cold_fill', 'AREA', (3, Y_GRAB + 6, 9), 1500.0, (160, 180, 255), target=(0, Y_GRAB, 1),
                        shadow=False)
    S['fill'].data.size = 6.0
    S['cam'] = C.camera(lens=24)


def _arms(g):
    """(rise, grab, sink) of the pale arms + hole (open, seal)."""
    if g < BURST:
        rise = 0.0
    elif g < G - 0.07:
        rise = BURST_PEAK * rig.ease((g - BURST) / (G - 0.07 - BURST))
    elif g < G + 0.03:
        rise = BURST_PEAK - (BURST_PEAK - 0.46) * rig.ease((g - (G - 0.07)) / 0.10)
    else:
        rise = 0.46 + 0.04 * math.sin((g - G) * 13) * math.exp(-(g - G) * 1.5)
    grab = rig.ramp(g, G - 0.06, G + 0.04)
    sink = rig.ramp(g, SINK0, T_THUD) ** 2
    open_u = 0.25 * rig.ramp(g, CRACK0, BURST) + 0.75 * rig.ramp(g, BURST, BURST + 0.08)
    seal = rig.ramp(g, SEAL0, SEAL1)
    return rise, grab, sink, open_u, seal


def _sam(g):
    if g < G:
        y = y_rear(g) - SAM_GAP
        return dict(rig.sprint(g, 1.05), pos=(0, y, TIE_Z), yaw=180, face='determined', fill=0.45, head_pitch=-12), (0, V_TRAIN, 0)
    a = g - G
    jolt = math.exp(-a * 5) * math.sin(a * 18)
    st = math.sin(g * 11) * 0.5 + math.sin(g * 17) * 0.5               # struggle
    p = dict(pos=(0, Y_GRAB, TIE_Z), yaw=180, face='panic', fill=0.45, pitch=14 + 16 * jolt, bend=10 + 6 * st,
             leg_r=(6, 0), leg_l=(-6, 0), arm_r=(150 + 15 * st, 25), arm_l=(120 - 15 * st, 25), twist=7 * st,
             head_pitch=-22, blink=0)
    if g >= SINK0:
        u = rig.ramp(g, SINK0, T_THUD) ** 2
        p.update(dict(lift=-6.8 * u, pitch=4, arm_r=(172, 14 + 6 * st), arm_l=(168, 14 - 6 * st), face='o_mouth',
                      head_pitch=-30, bend=0, twist=0))
        if g >= T_THUD:
            p = dict(hidden=True)
    return p, (0, 0, 0)


def pose(t):
    g = T0 + t
    yr = y_rear(g)
    tr, cam, sam = S['train'], S['cam'], S['sam']
    tr.place(yr)
    pose_floods(S['floods'], g, 1.0)
    rise, grab, sink, open_u, seal = _arms(g)
    S['_hands'] = S['arms'].update(rise, grab, sink)
    for root, fingers, s in S['arms'].arms:
        for o in [root] + list(root.children_recursive):
            o.hide_render = not (rise > 0.01 and sink < 0.99)
    chunk = 1.0 + 0.6 * math.exp(-max(0.0, g - T_THUD) * 6) * (g >= T_THUD)
    S['hole'].update(open_u * chunk if seal <= 0 else open_u, seal)
    p, vel = _sam(g)
    sam.pose(p)
    if g < CUT_B:                                                              # A
        sy = y_rear(min(g, G)) - SAM_GAP
        if g >= G:
            a = g - G
            sy += V_TRAIN * a * math.exp(-a * 8)                               # camera overshoots, settles back
        sh = add(C.shake(g, 0.05, 9.0, 1), kick(g, G, 0.35, 5.0))
        loc = add((CAM_A['off'][0], sy + CAM_A['off'][1], CAM_A['off'][2]), sh)
        tz = CAM_A['tgt'][2] - CAM_A['tilt'] * rig.ramp(g, G - 0.03, G + 0.12)       # whip-tilt down to the hands
        C.aim(cam, loc, (CAM_A['tgt'][0], sy + CAM_A['tgt'][1], tz), lens=punch(g, G, CAM_A['lens'], CAM_A['punch']))
    elif g < T_B2:                                                             # B
        k = rig.ramp(g, CUT_B, T_B2)
        sh = C.shake(g, 0.05, 7.0, 2)
        loc = add(CAM_B['loc'], (sh[0], sh[1] - 0.8 * k, sh[2] - 0.4 * k))
        C.aim(cam, loc, CAM_B['tgt'], lens=CAM_B['lens'])
    elif g < T_B3:                                                             # C
        sh = add(C.shake(g, 0.04, 7.0, 3), kick(g, T_THUD, 0.45, 5.0))
        C.aim(cam, add(CAM_C['loc'], sh), CAM_C['tgt'], lens=punch(g, T_THUD, CAM_C['lens'], 1.12))
    else:                                                                      # D: dead still, slow push
        k = rig.ramp(g, T_B3, T1)
        lx, ly, lz = CAM_D['loc']
        C.aim(cam, (lx, ly + CAM_D['push'] * k, lz), CAM_D['tgt'], lens=CAM_D['lens'])
    alive = not p.get('hidden') and p.get('lift', 0) > -2.5
    S['br'].follow(g, sam, vel=vel, period=0.55 if g < G else 0.42, strength=1.25, k=1.0 if alive else 0.0)
    S['fill'].data.energy = 1500.0 if g < T_B3 else 2600.0
    snow_world(S['snow'], g, cam)


def probes():
    hs = S.get('_hands', [])
    out = {'sam_foot': S['sam'].foot('r') if not S['sam'].p['hidden'] else (0, 0, -99),
           'hole': (0, Y_GRAB, SNOW_Z), 'train_tail': (0, S['train'].root.location.y, 8.6)}
    for i, h in enumerate(hs):
        out['pale%d' % i] = h
    return out
