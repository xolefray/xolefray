"""S09 - SMOKE. b1 Sam skids to a stop on `skid` (hopeful gasp). b2 close on Sam, hopeful, pointing back at his dad
("he's breathing! I see smoke!"). b3 `yank`: shot - reverse shot: Noah's hand clamps Sam's shoulder (over Sam's
shoulder onto Noah's panic), then Sam yanked round to face him. b4 extreme close-up on Sam's dad: mouth sealed, clear
air, GRAY smoke curling out of his ear (dead still, slow push from `stare`). Look dusk (red wash)."""
import json
import math
import os
from blk import core as C, rig, sets, fx, looks
from blk.sets import TIE_Z
from timing import CUT, CUE

NAME = 'S09'
T0 = CUT['S09'][0]
FRAMES = round((CUT['S09'][1] - T0) * 30)
LOOK = 'dusk'

_W = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audio', 'words.json')))
_SHOT = [x for x in _W if T0 <= x['s'] < CUT['S09'][1]]

T_SKID, B2, B3, B4, T_STARE = CUE['skid'], CUE['s09_b2'], CUE['s09_b3'], CUE['s09_b4'], CUE['stare']
T_REV = B3 + (B4 - B3) / 2           # reverse shot halfway through b3

SAM = (0.0, 0.0)                      # where Sam stops
DAD = (6.6, 22.0, 0.12)               # Sam's dad on the ballast edge, behind the boys, facing the track
SAM_YAW_B3 = 168.0                    # Sam faces his dad
SAM_YAW_REV = 300.0                   # yanked round to face Noah (face_to = -60 = 300)
NOAH_B3 = (-2.5, -1.45)               # Noah behind Sam's left shoulder (his right hand on it)
CAM_B1 = dict(loc=(1.6, -10.5, 3.9), aim=(0.0, 0.0, 4.85), lens=26.0)
CAM_B2 = dict(loc=(-0.6, -10.5, 5.0), aim=(0.75, 0.0, 5.35), lens=36.0, push=0.5)
CAM_B3A = dict(loc=(-5.0, 6.2, 5.5), aim=(-1.8, -0.8, 5.4), lens=24.0)
CAM_B3B = dict(loc=(-4.8, -5.8, 5.3), aim=(0.0, 0.0, 5.55), lens=32.0)
CAM_B4 = dict(d=9.5, ang=18.0, z=4.25, az=5.15, lens=50.0, push=0.5, side=0.22)
S = {}

def _no_moon_shadow():
    # looks.apply() creates the moon with a shadow map (~2-3 s/frame); the film runs with shadow maps off.
    import bpy as _b
    for o in _b.data.objects:
        if o.name.startswith('look_') and o.type == 'LIGHT':
            o.data.use_shadow = False


def talk(g, who):
    """Talk frame for `who`'s words (speaker by beat), None outside words."""
    for x in _SHOT:
        if x['s'] <= g < x['e']:
            sp = 'noah' if x['s'] >= B3 - 1e-6 and x['s'] < B4 - 1e-6 else ('sam' if B2 - 1e-6 <= x['s'] < B3 else None)
            if sp == who:
                return (1, 3, 2, 3, 1, 2)[int((g - x['s']) * 12) % 6]
            return None
    return None


def build():
    looks.apply('dusk')
    _no_moon_shadow()
    S['rail'] = sets.rail_line(-60, 90, density=0.9, seed=9)
    S['sam'] = rig.Avatar('sam')
    S['noah'] = rig.Avatar('noah')
    S['dad'] = rig.Avatar('sams_dad')
    S['sbr'] = fx.Breath('sam_br', seed=4, period=0.75)
    S['nbr'] = fx.Breath('noah_br', seed=9, period=0.65)
    S['dbr'] = fx.Breath('dad_br', seed=1)                 # stays off (mimic): proves the "clear air"
    S['sm_l'] = fx.Smoke('dad_ear_l', n=44, rate=15.0, seed=3, color=(236, 238, 242))
    S['sm_r'] = fx.Smoke('dad_ear_r', n=36, rate=13.0, seed=7, color=(236, 238, 242))
    S['red'] = C.light('s09_red', 'POINT', (6, 10, 10), 1400.0, (255, 40, 28), radius=2.0, shadow=False)
    S['key'] = C.light('s09_key', 'POINT', (0, -6, 8), 450.0, (190, 205, 255), radius=1.0, shadow=False)
    S['snow'] = fx.Snow(center=(0, 0, 6), half=(9, 9, 7), n=900, size=0.045, seed=91, name='s09_snow')
    S['cam'] = C.camera(lens=30)


def _sam_b1(g):
    d = g - T_SKID
    if d < 0:                                              # still sprinting in toward camera
        y = SAM[1] + 8.0 * (-d) + 1.6
        p = dict(rig.sprint(g), pos=(SAM[0], y, TIE_Z), yaw=0.0, face='panic')
        vel = (0, -16.0, 0)
    else:                                                  # braking skid: slide 1.6 studs, lean back, overshoot
        u = min(1.0, d / 0.28)
        y = SAM[1] + 1.6 * (1 - u) ** 2
        k = rig.ease(u) * (1 + 0.15 * math.sin(min(1.0, d / 0.45) * math.pi))
        p = dict(rig.skid(k), pos=(SAM[0], y, TIE_Z), yaw=0.0, face='hopeful')
        rec = rig.ramp(g, T_SKID + 0.35, T_SKID + 0.55)   # straighten, look back over the shoulder
        p['pitch'] = p['pitch'] * (1 - rec)
        p['bend'] = p['bend'] * (1 - rec)
        p['head_yaw'] = 35 * rec
        vel = (0, -16.0 * (1 - u), 0)
    p.update(fill=0.45, blink=0.0)
    return p, vel


def pose(t):
    g = T0 + t
    sam, noah, dad = S['sam'], S['noah'], S['dad']
    dad.pose(dict(rig.mimic_stand(g), pos=DAD, yaw=-90.0, face='gentle_smile', fill=0.45, head_roll=7.0, blink=0.0))
    noah.pose({'hidden': True})
    nvel = (0, 0, 0)
    smoke_k = 0.0
    if g < B2:                                              # ---- b1 skid
        p, vel = _sam_b1(g)
        sam.pose(p)
        c = CAM_B1
        hit = math.exp(-max(0.0, g - T_SKID) * 12) * (g >= T_SKID)
        sx, sy, sz = C.shake(g, 0.03 + 0.12 * hit, 11.0, 2)
        C.aim(S['cam'], (c['loc'][0] + sx, c['loc'][1] + sy, c['loc'][2] + sz), c['aim'], lens=c['lens'])
    elif g < B3:                                            # ---- b2 close on Sam, pointing back at his dad
        k = rig.ramp(g, B2, B2 + 0.13)
        ov = 10 * math.sin(rig.ramp(g, B2 + 0.13, B2 + 0.3) * math.pi)
        p = dict(rig.idle(g), pos=(SAM[0], SAM[1], TIE_Z), yaw=55.0, face='hopeful', fill=0.45,
                 arm_l=(96 + ov, 55 * k), arm_r=(8, 6), head_yaw=-48, head_pitch=-4, twist=-10,
                 mouth=talk(g, 'sam'), blink=rig.blink(g, 2.6, 0.4))
        p['lift'] = 0.06 * abs(math.sin((g - B2) * 6))     # excited bounce
        sam.pose(p)
        vel = (0, 0, 0)
        c = CAM_B2
        u = rig.ramp(g, B2, B3)
        sx, sy, sz = C.shake(g, 0.02, 4.0, 3)
        C.aim(S['cam'], (c['loc'][0] + sx, c['loc'][1] + c['push'] * u + sy, c['loc'][2] + sz), c['aim'],
              lens=c['lens'])
    elif g < B4:                                            # ---- b3 the yank: shot / reverse shot
        rev = g >= T_REV
        yk = rig.ramp(g, B3, B3 + 0.12)                     # Noah's grab lands on the cut (= `yank`)
        jerk = math.exp(-max(0.0, g - B3) * 8) * math.sin(max(0.0, g - B3) * 30)
        turn = rig.ease(rig.ramp(g, T_REV - 0.02, T_REV + 0.12))
        yaw = SAM_YAW_B3 + (SAM_YAW_REV - SAM_YAW_B3) * turn - 8 * turn * math.sin(rig.ramp(g, T_REV + 0.12, T_REV + 0.3) * math.pi)
        p = dict(pos=(SAM[0] - 0.25 * yk, SAM[1] - 0.35 * yk, TIE_Z), yaw=yaw,
                 face='panic' if g >= T_REV + 0.05 else 'hopeful', fill=0.45, bend=-8 * jerk,
                 head_pitch=-6 * jerk, arm_l=(20, 10), arm_r=(10, 6), blink=0.0, mouth=None)
        sam.pose(p)
        nx, ny = NOAH_B3
        q = dict(rig.idle(g), pos=(nx, ny - 0.2 * yk, TIE_Z), yaw=rig.face_to((nx, ny), (SAM[0] - 1.2, SAM[1] + 2)),
                 face='panic', fill=0.5, bend=10, head_pitch=-4, mouth=talk(g, 'noah'), blink=0.0)
        q['arm_r'] = (105 - 6 * jerk + (0 if not rev else -10 * turn), 4)
        q['arm_l'] = (30, 10)
        noah.pose(q)
        vel = (0, 0, 0)
        c = CAM_B3B if rev else CAM_B3A
        hit = math.exp(-max(0.0, g - (T_REV if rev else B3)) * 14)
        sx, sy, sz = C.shake(g, 0.03 + 0.1 * hit, 13.0, 4)
        C.aim(S['cam'], (c['loc'][0] + sx, c['loc'][1] + sy, c['loc'][2] + sz), c['aim'], lens=c['lens'])
    else:                                                   # ---- b4 ECU: ear smoke, sealed mouth, dead still
        sam.pose({'hidden': True})
        vel = (0, 0, 0)
        c = CAM_B4
        u = rig.ramp(g, T_STARE, CUT['S09'][1])
        a = math.radians(c['ang'])
        hx, hy = DAD[0], DAD[1]
        hd = dad.head_pos()
        dd = c['d'] - c['push'] * u
        C.aim(S['cam'], (hx - dd * math.cos(a), hy - dd * math.sin(a), c['z']),
              (hd.x, hd.y - c['side'], c['az']), lens=c['lens'])
        smoke_k = 1.6 + 0.4 * rig.ramp(g, T_STARE - 0.1, T_STARE + 0.4)
    S['sbr'].follow(g, sam, vel=vel, period=0.75, strength=1.0)
    S['nbr'].follow(g, noah, vel=nvel, period=0.65, strength=1.1)
    S['dbr'].follow(g, dad)
    if smoke_k > 0:
        S['sm_l'].follow(g, dad, 'l', k=smoke_k)
        S['sm_r'].follow(g, dad, 'r', k=smoke_k * 0.75)
    else:
        S['sm_l'].update(g, (0, 0, -50), k=0.0)
        S['sm_r'].update(g, (0, 0, -50), k=0.0)
    cl = S['cam'].location
    S['red'].location = (cl.x + 7.0, cl.y + 4.0, 11.0)
    S['key'].location = (cl.x + 1.0, cl.y + 1.5, cl.z + 3.0)
    S['snow'].update(g, center=(cl.x * 0.5, cl.y + 8, 6), cam=S['cam'], near=5.0 if g >= B4 else 3.0)


CHECK = [T0, T_SKID, B2 - 0.04, B2, B3 - 0.04, B3, T_REV - 0.04, T_REV, B4 - 0.04, B4, T_STARE, CUT['S09'][1] - 0.04]


def MEASURE(g):
    if g >= B4:
        return [('dad', S['dad']), ('ear_l', S['dad'].ear('l')), ('mouth', S['dad'].mouth()[0])]
    out = [('sam', S['sam'])]
    if g >= B3:
        out += [('noah', S['noah']), ('noah_hand', S['noah'].hand('r'))]
    if g >= B2 and g < B3:
        out += [('sam_hand_l', S['sam'].hand('l'))]
    return out
