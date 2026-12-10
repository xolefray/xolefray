"""S07 - THE SPRINT. A: Sam drops his shovel (lands on `shovel_drop`), both boys spin. B: front tracking, the boys
break into the sprint on `run`. C (s07_b2): wide from behind the runners: stiff barefoot mimics step out of the
pines in unison on `mimics` and line the tracks ahead. Look dusk (red signal wash)."""
import math
import numpy as np
from mathutils import Vector
from blk import core as C, rig, sets, fx, looks
from blk.sets import TIE_Z
from timing import CUT, CUE

NAME = 'S07'
T0 = CUT['S07'][0]
FRAMES = round((CUT['S07'][1] - T0) * 30)
LOOK = 'dusk'

T_DROP = CUE['shovel_drop']
T_RUN = CUE['run']
T_B = T_RUN - 0.33                 # cut to the front tracking setup (anticipation lean before `run`)
B2 = CUE['s07_b2']
T_MIM = CUE['mimics']

SAM_X, NOAH_X = 1.2, -1.1
BLADE_Z = -0.25                     # shovel blade dug into the snow bank at Sam's left-front
BLADE_DIR = (-0.12, 0.99)          # horizontal direction hand -> blade (toward camera, between the boys)
HOLD_ARM = (75, 10)
CAM_A = dict(loc=(0.4, 13.0, 7.0), aim=(-0.2, 0.0, 4.75), lens=22.0)
CAM_B = dict(back=10.0, x=0.4, z=3.9, aim_dz=4.75, lens=22.0)
# C: in FRONT of the runners (like B) but higher and wider, looking back past them down the track they came from.
CAM_C = dict(ahead=15.0, x=0.4, z=9.0, look_back=28.0, aim_z=2.5, lens=24.0)
# mimics: (cast key, name, side, y offset from where the boys are at s07_b2; + = BEHIND them, they run toward -Y).
# They step out of the pines at the tree line BEHIND the boys (nearest ~14 behind when they appear, and the boys
# keep pulling away): the boys run away while the dead come out. Matches S09/S10, where Sam's dad is behind them.
MIMICS = [('pete', 'pete', 1, 8), ('miller_a', 'miller_a', -1, 11), ('miller_b', 'miller_b', -1, 14),
          ('sams_dad', 'sams_dad', 1, 17), ('pete', 'm_pete2', -1, 21), ('miller_a', 'm_mil3', 1, 25),
          ('pete', 'm_pete3', 1, 30), ('miller_b', 'm_mil4', -1, 36)]
MIM_X0, MIM_X1 = 8.6, 5.6          # start behind the pines -> stop at the tree line (not on the rails' edge)
S = {}

def _no_moon_shadow():
    # looks.apply() creates the moon with a shadow map (~2-3 s/frame); the film runs with shadow maps off.
    import bpy as _b
    for o in _b.data.objects:
        if o.name.startswith('look_') and o.type == 'LIGHT':
            o.data.use_shadow = False


def run_y(g):
    """Boys' y (they run toward -Y). Smooth acceleration over the first 0.2 s after `run`."""
    d = g - T_RUN
    if d <= 0:
        return 0.0
    return -16.0 * (d * d / 0.4 if d < 0.2 else d - 0.1)


Y_B2 = run_y(B2)


def build():
    looks.apply('dusk')
    _no_moon_shadow()
    S['rail'] = sets.rail_line(-120, 60, density=0.8, seed=7)
    S['sig'] = sets.signal_post((5.2, 40.0, 0))
    S['sam'] = rig.Avatar('sam')
    S['noah'] = rig.Avatar('noah')
    S['shovel'] = sets.shovel('s07_shovel')
    S['shovel'].rotation_mode = 'QUATERNION'
    S['sbr'] = fx.Breath('sam_br', seed=2, period=0.9)
    S['nbr'] = fx.Breath('noah_br', seed=5, period=0.9)
    # near pines the mimics step out from (pure build, seeded)
    rng = np.random.default_rng(17)
    mb = C.MB()
    S['mim'] = []
    for key, name, side, dy in MIMICS:
        y = Y_B2 + dy
        sets.pine(mb, side * 7.6, y + 1.7, rng.uniform(10, 12), rng)
        a = rig.Avatar(key, name=name)
        S['mim'].append((a, side, y))
    mb.build('s07_near_pines')
    S['red'] = C.light('s07_red', 'POINT', (6, 10, 10), 1400.0, (255, 40, 28), radius=2.0, shadow=False)
    S['snow'] = fx.Snow(center=(0, 0, 6), half=(12, 14, 8), n=1300, size=0.05, seed=71, name='s07_snow')
    S['cam'] = C.camera(lens=30)


def _shovel(g):
    """Sam leans on the shovel (grip in his left fist, blade dug in); released 0.3 s before the cue, it topples and
    slams flat ON `shovel_drop` with a small bounce."""
    L = 4.75
    h0 = Vector(S['hand0'])
    r = math.sqrt(max(0.0, L * L - (h0.z - BLADE_Z) ** 2))
    b = Vector((h0.x + BLADE_DIR[0] * r, h0.y + BLADE_DIR[1] * r, BLADE_Z))
    d0 = (h0 - b).normalized()
    if g < T_DROP - 0.3:
        d = d0
    else:
        u = min(1.0, max(0.0, (g - (T_DROP - 0.3)) / 0.3)) ** 2          # gravity: accelerating fall
        a0 = math.acos(max(-1, min(1, d0.z)))
        e = max(0.0, g - T_DROP)
        bounce = 6.0 * math.exp(-e * 10) * abs(math.sin(e * 22)) * (g > T_DROP)
        a = a0 + (math.radians(84) - a0) * u - math.radians(bounce)
        hz = Vector((d0.x, d0.y, 0)).normalized()
        d = hz * math.sin(a) + Vector((0, 0, 1)) * math.cos(a)
        b = Vector((b.x, b.y, BLADE_Z + 0.6 * u))
    S['shovel'].location = b + d * L
    S['shovel'].rotation_quaternion = d.to_track_quat('Z', 'Y')


def _boys_a(g):
    """Standing, facing +Y (the signal); drop; spin away on the `run` lead-in."""
    spin = rig.ramp(g, T_DROP + 0.12, T_DROP + 0.32)
    ov = 14 * math.sin(rig.ramp(g, T_DROP + 0.32, T_DROP + 0.5) * math.pi)
    rel = rig.ramp(g, T_DROP - 0.3, T_DROP - 0.2)
    ps = dict(rig.idle(g), pos=(SAM_X, 0, TIE_Z), yaw=180 - 180 * spin - ov, face='panic', fill=0.45,
              arm_l=(HOLD_ARM[0] * (1 - rel), HOLD_ARM[1] * (1 - rel)), arm_r=(6, 6), head_pitch=-4)
    ps['blink'] = 0.0
    pn = dict(rig.idle(g + 0.7), pos=(NOAH_X, 0.4, TIE_Z), yaw=180 - 180 * rig.ramp(g, T_DROP + 0.05, T_DROP + 0.25) - ov,
              face='panic', fill=0.45, head_yaw=18 * (1 - spin))
    return ps, pn


def pose(t):
    g = T0 + t
    sam, noah = S['sam'], S['noah']
    # Sam's holding hand (fixed pose) -> shovel direction before release
    sam.pose(dict(pos=(SAM_X, 0, TIE_Z), yaw=180, arm_l=HOLD_ARM))
    S['hand0'] = tuple(sam.hand('l'))
    for a, side, y in S['mim']:
        a.pose({'hidden': True})
    if g < T_B:                                            # ---- A: the drop
        ps, pn = _boys_a(g)
        sam.pose(ps); noah.pose(pn)
        vel = (0, 0, 0)
        c = CAM_A
        sx, sy, sz = C.shake(g, 0.03, 6.0, 7)
        punch = 0.18 * rig.ramp(g, T_DROP, T_DROP + 0.1) - 0.06 * rig.ramp(g, T_DROP + 0.1, T_DROP + 0.2)
        C.aim(S['cam'], (c['loc'][0] + sx, c['loc'][1] + sy, c['loc'][2] + sz), c['aim'], lens=c['lens'] * (1 + punch))
        snow_c = (0, 2, 6)
    else:
        y = run_y(g)
        d = g - T_RUN
        if d < 0:                                          # anticipation: crouch-lean, arms cocked
            k = rig.ramp(g, T_B, T_RUN)
            base = dict(bend=14 * k, arm_r=(-30 * k, 8), arm_l=(40 * k, 8), leg_r=(18 * k, 0), leg_l=(-12 * k, 0),
                        head_pitch=-6 * k, blink=0.0)
            ps = dict(base, pos=(SAM_X, 0, TIE_Z), yaw=0, face='panic', fill=0.45)
            pn = dict(base, pos=(NOAH_X, 0.4, TIE_Z), yaw=0, face='panic', fill=0.45)
        else:
            ps = dict(rig.sprint(d), pos=(SAM_X, y, TIE_Z), yaw=0, face='panic', fill=0.45)
            pn = dict(rig.sprint(d + 0.13), pos=(NOAH_X, y + 0.4 - 0.3 * math.sin(d * 3), TIE_Z), yaw=0,
                      face='panic', fill=0.45)
        sam.pose(ps); noah.pose(pn)
        vel = (0, -16.0 if d > 0.2 else -16.0 * max(0.0, d) / 0.2, 0)
        if g < B2:                                         # ---- B: front tracking, sprint on `run`
            c = CAM_B
            cy = -c['back'] - 13.0 * max(0.0, d)
            sx, sy, sz = C.shake(g, 0.06 if d > 0 else 0.02, 9.0, 8)
            C.aim(S['cam'], (c['x'] + sx, cy + sy, c['z'] + sz), (0.0, y, c['aim_dz']), lens=c['lens'])
            snow_c = (0, cy + 8, 6)
        else:                                              # ---- C: wide from behind, mimics step out
            c = CAM_C
            for i, (a, side, my) in enumerate(S['mim']):
                st = T_MIM - 0.05
                u = min(1.0, max(0.0, (g - st) / 0.6))
                uq = math.floor(u * 6) / 6.0               # stop-motion steps (6 poses per s)
                x = side * (MIM_X0 + (MIM_X1 - MIM_X0) * uq)
                face_yaw = rig.face_to((x, my), (0.0, my - 12.0))  # turn to the track, toward the fleeing boys
                yaw = side * 90 + (face_yaw - side * 90) * rig.ramp(g, st + 0.6, st + 0.72)
                p = dict(rig.mimic_walk(g - st) if 0 < u < 1 else rig.mimic_stand(g, 1.0), pos=(x, my, 0.12),
                         yaw=yaw, fill=0.3, head_roll=(6 if i % 3 == 0 else -4) * rig.ramp(g, st + 0.7, st + 1.2))
                a.pose(p)
            cy = run_y(g) - c['ahead']                     # keeps pace in front of the boys, looking back
            sx, sy, sz = C.shake(g, 0.05, 8.0, 9)
            C.aim(S['cam'], (c['x'] + sx, cy + sy, c['z'] + sz), (0.0, run_y(g) + c['look_back'], c['aim_z']),
                  lens=c['lens'])
            snow_c = (0, cy + 12, 6)
    S['sbr'].follow(g, sam, vel=vel, period=0.6 if g >= T_RUN else 0.9, strength=(0.5 if g >= B2 else 0.8) if g >= T_RUN else 1.2)
    S['nbr'].follow(g, noah, vel=vel, period=0.6 if g >= T_RUN else 0.85, strength=(0.5 if g >= B2 else 0.8) if g >= T_RUN else 1.2)
    _shovel(g)
    S['sig'].set('red')
    S['red'].location = (8.0, S['cam'].location.y - 2.0, 12.0)
    S['snow'].update(g, center=snow_c, cam=S['cam'], near=4.0)


CHECK = [T0, T_DROP, T_B - 0.04, T_B, T_RUN, B2 - 0.04, B2, T_MIM + 0.5, CUT['S07'][1] - 0.04]


def MEASURE(g):
    out = [('sam', S['sam']), ('noah', S['noah'])]
    if g < T_B:
        out.append(('shovel', S['shovel']))
    if g >= B2:
        out = [('sam', S['sam'])] + [(a.name, a) for a, _, _ in S['mim'][:4]]
    return out
