"""S03 - NOAH & SAM. b1 medium Noah chips ice off the switch lever (`scrape` = shovel impact + ice chips);
b2 medium Sam leaning on his shovel turns toward Noah; b3 over-Noah's-shoulder close-up, Sam points rigidly at
the pines, flat dead-serious face, thick breath past camera, punch-in on "check"."""
import json
import os
from blk import core as C, rig, sets, fx, looks
from blk.sets import TIE_Z
from timing import CUT, CUE

NAME = 'S03'
T0 = CUT[NAME][0]
T1 = CUT[NAME][1]
FRAMES = round((T1 - T0) * 30)
LOOK = 'dusk'            # dusk_red: dusk + red signal glow (applied in build)
_W = [w for w in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                             'audio', 'words.json'))) if w['shot'] == NAME]


def W(word, n=0):
    return [w['s'] for w in _W if w['w'].lower() == word.lower()][n]


BALLAST_Z = 0.36
NOAH_A = (2.4, 6.0, TIE_Z)          # b1: Noah beside the track facing +X at the switch stand
SWITCH = (7.2, 5.1, BALLAST_Z)
CAM_A = dict(loc=(12.0, -4.0, 4.4), tgt=(5.5, 5.4, 4.3), lens=24.0)
SAM_B = (-4.2, 12.0, BALLAST_Z)
SAM_YAW0, SAM_YAW1 = -150.0, 20.0       # looking off down the line -> toward Noah / camera
CAM_B = dict(loc=(-1.4, 3.6, 4.6), tgt=(-4.0, 12.0, 4.6), lens=24.0)
SAM_C = (-0.9, 10.0, TIE_Z)
NOAH_C = (2.9, 4.2, TIE_Z)
BREATH_C = (-0.75, -0.65, 0.0)             # Sam's b3 exhale drifts screen-left past the lens
CAM_C = dict(loc=(3.4, -1.0, 5.6), tgt=(-0.9, 10.0, 5.9), lens=42.0, push=0.8)
SIG = (5.0, 40.0, 0.0)
S = {}


def build():
    looks.apply('dusk', moon=0.6)
    S['rail'] = sets.rail_line(-60, 260, seed=3)
    S['sig'] = sets.signal_post(SIG)
    S['sw'] = sets.switch_stand(SWITCH, name='s03_switch')
    S['noah'] = rig.Avatar('noah')
    S['sam'] = rig.Avatar('sam')
    S['shovel_n'] = S['noah'].hold(sets.shovel('s03_shovel_n'), 'r')
    S['shovel_s'] = sets.shovel('s03_shovel_s')
    S['tip'] = C.empty('s03_tip', S['shovel_n'], (0, -0.1, -4.1))
    S['br_n'] = fx.Breath('s03_br_n', seed=2, period=1.4)
    S['br_s'] = fx.Breath('s03_br_s', seed=7, period=1.35)
    S['chips'] = fx.Sparks('s03_chips', n=60, rate=300.0, life=0.45, seed=3, color=(230, 238, 255))
    S['red'] = C.light('s03_red', 'POINT', (6.0, 30.0, 10.0), 900.0, (255, 40, 28), radius=2.0, shadow=False)
    S['key'] = C.light('s03_key', 'AREA', (6.0, -6.0, 12.0), 900.0, (170, 190, 240), target=(0, 8, 3), shadow=False)
    S['snow'] = fx.Snow(center=(0, 8, 7), half=(12, 12, 9), n=1300, size=0.07, seed=31)
    S['cam'] = C.camera(lens=34)


def PROBE():
    return {'switch': S['sw'].parts['base'], 'tip': S['tip'], 'shovel_s': S['shovel_s']}


def punch(g, tc, amt=0.2):
    if g < tc:
        return 1.0
    u = (g - tc) / (4 / 30)
    if u < 1:
        return 1 + amt * rig.ease(u) * 1.15
    return 1 + amt * (1 + 0.15 * max(0.0, 1 - (g - tc - 4 / 30) / 0.2))


def _chop(g):
    """Arm angle for the ice-chop: raised before `scrape`, slams down ON the cue, recoils, lifts again."""
    tc = CUE['scrape']
    if g < tc:
        u = rig.ramp(g, tc - 4 / 30, tc)
        return 150 - 84 * u * u, 0.0
    d = g - tc
    rec = 6 * max(0.0, 1 - d / 0.12)
    lift = 70 * rig.ramp(d, 0.35, 0.65)
    return 66 + rec + lift, max(0.0, 1 - d / 0.25)


def _a(g):
    arm, hit = _chop(g)
    S['noah'].pose(dict(rig.idle(g), pos=NOAH_A, yaw=90, face='determined', fill=0.45,
                        arm_r=(arm, -6), arm_l=(arm - 8, 14), bend=8 + 10 * hit, head_pitch=14,
                        blink=rig.blink(g, 2.9, 0.4)))
    S['sam'].pose({'hidden': True})
    C.show(S['shovel_s'], False)
    C.show(S['shovel_n'], True)
    S['br_n'].follow(g, S['noah'], period=1.4)
    S['br_s'].follow(g, S['sam'])
    import bpy
    bpy.context.view_layer.update()
    tip = S['tip'].matrix_world.translation
    S['chips'].update(g - CUE['scrape'], tuple(tip), k=hit if g >= CUE['scrape'] else 0.0, vel=(-1.5, 0, 3.0))
    S['sw'].parts['lever'].rotation_euler = (0.52 + 0.05 * hit, 0, 0)
    sx, sy, sz = C.shake(g, 0.015 + 0.06 * hit, freq=21.0, seed=5)
    lx, ly, lz = CAM_A['loc']
    C.aim(S['cam'], (lx + sx, ly + sy, lz + sz), CAM_A['tgt'], lens=CAM_A['lens'] * punch(g, CUE['scrape'], 0.03))


def _b(g):
    tt = W('rule')
    u = rig.ramp(g, tt, tt + 4 / 30)
    ov = 8 * max(0.0, 1 - abs(g - tt - 5 / 30) / (3 / 30))         # overshoot past the target, then settle
    yaw = rig.lerp(SAM_YAW0, SAM_YAW1, u) + (ov if g > tt else 0)
    hy = 30 * (1 - rig.ramp(g, tt - 3 / 30, tt + 1 / 30))           # head leads the turn
    S['sam'].pose(dict(rig.idle(g + 0.5), pos=SAM_B, yaw=yaw, head_yaw=hy, face='flat', fill=0.5, roll=4,
                       arm_r=(22, 26), arm_l=(4, 6), bend=6, blink=rig.blink(g, 3.0, 1.0)))
    S['noah'].pose({'hidden': True})
    C.show(S['shovel_n'], False)
    C.show(S['shovel_s'], True)
    import bpy
    bpy.context.view_layer.update()
    h = S['sam'].hand('r')
    S['shovel_s'].location = (h.x, h.y, h.z + 0.3)
    S['shovel_s'].rotation_euler = (0, 0, 0)
    S['br_s'].follow(g, S['sam'], period=1.35, strength=1.1)
    S['br_n'].follow(g, S['noah'])
    S['chips'].update(0.0, (0, 0, -50), k=0.0)
    drift = rig.ramp(g, CUE['s03_b2'], CUE['s03_b3'])
    lx, ly, lz = CAM_B['loc']
    C.aim(S['cam'], (lx + 0.4 * drift, ly + 0.6 * drift, lz), CAM_B['tgt'], lens=CAM_B['lens'])


def _c(g):
    tp = CUE['s03_b3']
    u = rig.ramp(g, tp, tp + 4 / 30)
    ov = 10 * max(0.0, 1 - abs(g - tp - 5 / 30) / (3 / 30))
    S['sam'].pose(dict(rig.idle(g + 0.5, 0.4), pos=SAM_C, yaw=rig.face_to(SAM_C, NOAH_C) - 100 * u, face='flat', fill=0.55,
                       arm_r=(118 * u + (ov if g > tp else 0), 4 * u), arm_l=(0, 3), head_yaw=62 * u, twist=18 * u,
                       blink=0.0))
    S['noah'].pose(dict(rig.idle(g), pos=NOAH_C, yaw=rig.face_to(NOAH_C, SAM_C), face='neutral', fill=0.3,
                        blink=rig.blink(g, 2.8)))
    C.show(S['shovel_n'], False)
    C.show(S['shovel_s'], False)
    # thick breath clouds from Sam toward camera, timed so one blooms on "check"
    mp, _ = S['sam'].mouth()
    S['br_s'].update(g - W('check') + 1.4 * 3 - 7 * 0.37, mp, BREATH_C, period=1.4, strength=1.8)
    S['br_n'].follow(g, S['noah'], period=1.4, strength=0.8)
    S['chips'].update(0.0, (0, 0, -50), k=0.0)
    push = rig.ramp(g, tp, T1)
    lx, ly, lz = CAM_C['loc']
    C.aim(S['cam'], (lx - 0.2 * push, ly + CAM_C['push'] * push, lz), CAM_C['tgt'],
          lens=CAM_C['lens'] * punch(g, W('check'), 0.2))


def pose(t):
    g = T0 + t
    S['sig'].set('red', 1.0, wash=3000.0)
    if g < CUE['s03_b2']:
        _a(g)
    elif g < CUE['s03_b3']:
        _b(g)
    else:
        _c(g)
    S['snow'].update(g, cam=S['cam'], near=3.0)
