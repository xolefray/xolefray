"""S02 - THE CRISIS. b1 tight close-up Noah, red wash snaps on (`snap`), neutral -> panic on "red";
b2 high aerial down the rail bed through black pines, Noah + Sam tiny (`wind`); b3 extreme close-up, flakes drifting
UP past Noah's face (`drone_in`)."""
import json
import os
from blk import core as C, rig, sets, fx, looks
from blk.sets import TIE_Z
from timing import CUT, CUE

NAME = 'S02'
T0 = CUT[NAME][0]
T1 = CUT[NAME][1]
FRAMES = round((T1 - T0) * 30)
LOOK = 'dusk'            # dusk_red: dusk + red signal key (applied in build)
_W = [w for w in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                             'audio', 'words.json'))) if w['shot'] == NAME]


def W(word, n=0):
    return [w['s'] for w in _W if w['w'].lower() == word.lower()][n]


NOAH = (0.0, 0.0, TIE_Z)
SAM = (1.7, 1.2, TIE_Z)
SIG = (5.0, 26.0, 0.0)
BREATH_A = (-1.0, -0.35, 0.0)          # b1 puffs drift screen-left, off the face
CAM_A = dict(loc=(-1.2, -7.6, 4.9), tgt=(0.1, 0.0, 5.6), lens=34.0)
CAM_B = dict(loc=(0.6, -20.0, 60.0), tgt=(0.6, 12.0, 0.0), lens=34.0, rise=5.0)
CAM_C = dict(loc=(3.4, -7.4, 3.6), tgt=(0.3, 0.0, 5.55), lens=38.0, push=0.8)
S = {}


def build():
    looks.apply('dusk', moon=0.55)
    S['rail'] = sets.rail_line(-60, 400, seed=6, density=1.2)
    S['sig'] = sets.signal_post(SIG)
    S['noah'] = rig.Avatar('noah')
    S['sam'] = rig.Avatar('sam')
    S['br_n'] = fx.Breath('s02_br_n', seed=1, period=1.4)
    S['br_s'] = fx.Breath('s02_br_s', seed=5, period=1.45)
    S['red'] = C.light('s02_red_key', 'POINT', (4.5, -3.0, 8.0), 0.0, (255, 36, 24), radius=2.0, shadow=False)
    S['snow'] = fx.Snow(center=(0, 4, 7), half=(12, 14, 9), n=1200, size=0.07, seed=21)
    S['snow_air'] = fx.Snow(center=(0, 24, 12), half=(14, 36, 14), n=1400, size=0.16, seed=22, name='snow_air')
    S['snow_c'] = fx.Snow(center=(1.4, -2.6, 5.2), half=(1.8, 1.8, 2.2), n=110, size=0.035, speed=0.45, seed=23,
                          name='snow_c', sway=0.12)
    S['cam'] = C.camera(lens=40)


def PROBE():
    return {}


def punch(g, tc, amt=0.2):
    if g < tc:
        return 1.0
    u = (g - tc) / (4 / 30)
    if u < 1:
        return 1 + amt * rig.ease(u) * 1.15
    return 1 + amt * (1 + 0.15 * max(0.0, 1 - (g - tc - 4 / 30) / 0.2))


def _noah(g, panic, up, extra=None):
    p = dict(rig.idle(g), pos=NOAH, yaw=-24, face='panic' if panic else 'neutral',
             head_pitch=-3 - 9 * up, head_yaw=-6 + 8 * up, fill=0.5,
             blink=0.0 if panic else rig.blink(g, 2.7, 0.8))
    if panic:
        p['arm_r'] = (12 + 14 * up, 8)
        p['bend'] = -3 * up
    if extra:
        p.update(extra)
    S['noah'].pose(p)


def _a(g):
    S['sig'].set('red', 1.0)
    k = rig.ramp(g, CUE['snap'], CUE['snap'] + 2 / 30)
    S['red'].data.energy = 1900.0 * k * (1.0 + 0.6 * max(0.0, 1 - (g - CUE['snap']) / 0.25))
    panic = g >= CUE['w_red']
    up = rig.ramp(g, CUE['w_red'], CUE['w_red'] + 4 / 30)
    _noah(g, panic, up)
    S['sam'].pose({'hidden': True})
    mp, _ = S['noah'].mouth()
    S['br_n'].update(g, mp, BREATH_A, period=1.4 if not panic else 0.8, strength=1.0 if not panic else 1.25)
    S['br_s'].follow(g, S['sam'])
    hit = max(0.0, 1 - (g - CUE['w_red']) / 0.3) if panic else 0.0
    sx, sy, sz = C.shake(g, 0.02 + 0.06 * hit, freq=17.0, seed=3)
    push = rig.ramp(g, T0, CUE['s02_b2'])
    lx, ly, lz = CAM_A['loc']
    C.aim(S['cam'], (lx + sx, ly + 0.8 * push + sy, lz + sz), CAM_A['tgt'],
          lens=CAM_A['lens'] * punch(g, CUE['w_red'], 0.15))
    S['snow'].update(g, cam=S['cam'], near=3.0)


def _b(g):
    S['sig'].set('red', 1.0, wash=2200.0)
    S['red'].data.energy = 0.0
    _noah(g, True, 1.0, dict(head_pitch=-30, yaw=-10))
    S['sam'].pose(dict(rig.idle(g + 0.7), pos=SAM, yaw=20, face='panic', head_pitch=-25, fill=0.5,
                       blink=rig.blink(g, 3.1, 1.3)))
    S['br_n'].follow(g, S['noah'], period=0.8, strength=1.3)
    S['br_s'].follow(g, S['sam'], period=0.9, strength=1.3)
    u = rig.ramp(g, CUE['s02_b2'], CUE['s02_b3'])
    gust = max(0.0, 1 - (g - CUE['wind']) / 0.8)
    sx, sy, sz = C.shake(g, 0.05 + 0.25 * gust, freq=5.0, seed=4)
    lx, ly, lz = CAM_B['loc']
    C.aim(S['cam'], (lx + sx, ly + sy, lz + CAM_B['rise'] * u + sz), CAM_B['tgt'], roll=2.0 * gust,
          lens=CAM_B['lens'])
    S['snow_air'].update(g, cam=S['cam'], near=6.0)


def _c(g):
    S['sig'].set('red', 1.0)
    S['red'].data.energy = 1500.0
    _noah(g, True, 1.0, dict(head_pitch=-22, head_yaw=10, face='panic', look=(0.0, -0.6)))
    S['sam'].pose({'hidden': True})
    S['br_n'].follow(g, S['noah'], period=1.4, strength=1.0)
    S['br_s'].follow(g, S['sam'])
    u = rig.ramp(g, CUE['s02_b3'], T1)
    lx, ly, lz = CAM_C['loc']
    C.aim(S['cam'], (lx - 0.3 * CAM_C['push'] * u, ly + CAM_C['push'] * u, lz), CAM_C['tgt'], lens=CAM_C['lens'])
    S['snow_c'].update(g, cam=S['cam'], near=0.6)
    S['snow'].update(g, cam=S['cam'], near=3.0)


def pose(t):
    g = T0 + t
    if g < CUE['s02_b2']:
        k = 'a'
    elif g < CUE['s02_b3']:
        k = 'b'
    else:
        k = 'c'
    C.show(S['snow'].cl.o, k in 'ac')
    C.show(S['snow_air'].cl.o, k == 'b')
    C.show(S['snow_c'].cl.o, k == 'c')
    C.show(S['br_s'].cl.o, k == 'b')
    {'a': _a, 'b': _b, 'c': _c}[k](g)
