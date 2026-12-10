"""S01 - THE RULE. b1 low angle on the signal post, green -> red on `signal_red`; b2 wide armored train idling
under the cliffside town, punch on `clang3` ("train")."""
import json
import os
from blk import core as C, rig, sets, fx, looks
from timing import CUT, CUE

NAME = 'S01'
T0 = CUT[NAME][0]
FRAMES = round((CUT[NAME][1] - T0) * 30)
LOOK = 'dusk'            # 'dusk_red' = dusk + the signal's red wash (applied in build)
_W = [w for w in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                             'audio', 'words.json'))) if w['shot'] == NAME]


def W(word, n=0):
    return [w['s'] for w in _W if w['w'].lower() == word.lower()][n]


# ---- placements / cameras (director may nudge)
SIG = (5.5, 24.0, 0.0)
CAM_A = dict(loc=(0.6, 9.0, 1.6), tgt=(5.5, 24.0, 15.2), lens=40.0, roll=-3.0)     # low angle up the post
CAM_A_PUSH = 0.9                                                                   # studs crept toward post
TRAIN_Y = 40.0
SIG_B = (-5.6, 26.0, 0.0)                                                           # signal in the wide, left of the train
CAM_B = dict(loc=(-3.0, -6.0, 9.5), tgt=(1.0, 100.0, 17.0), lens=24.0)            # wide train + ridge
S = {}


def build():
    looks.apply('dusk', moon=0.6)
    S['rail'] = sets.rail_line(-60, 300, cliff='right', seed=4)
    S['sig'] = sets.signal_post(SIG)
    S['train'] = sets.train(y=TRAIN_Y)
    S['town'] = sets.ridge_town((0, 230, 0), width=200, height=50)
    S['red'] = C.light('s01_red_wash', 'POINT', (4.0, 18.0, 6.0), 0.0, (255, 36, 24), radius=3.0, shadow=False)
    S['snow'] = fx.Snow(center=(3, 20, 8), half=(10, 12, 9), n=900, size=0.07, seed=11)
    S['snow_b'] = fx.Snow(center=(0, 30, 10), half=(26, 40, 12), n=1500, size=0.12, seed=12, name='snow_b')
    S['cam'] = C.camera(lens=30)


def PROBE():
    return {'bulbs': S['sig'].parts['bulb_red'], 'bulb_g': S['sig'].parts['bulb_green'], 'train': S['train'].parts['body']}


def punch(g, tc, amt=0.2):
    """Focal multiplier: up amt over 4 frames from tc with a little overshoot, settle by +0.3 s."""
    if g < tc:
        return 1.0
    u = (g - tc) / (4 / 30)
    if u < 1:
        return 1 + amt * rig.ease(u) * 1.15
    return 1 + amt * (1 + 0.15 * max(0.0, 1 - (g - tc - 4 / 30) / 0.2))


def _a(g):
    S['sig'].root.location = SIG
    red = g >= CUE['signal_red']
    # bulbs: green, a stutter on "flash" (clang2), hard snap red on "red"
    stut = CUE['clang2'] <= g < CUE['clang2'] + 3 / 30
    S['sig'].set('red' if red else 'green', 0.35 if stut else 1.0, wash=9000.0)
    S['red'].data.energy = 2500.0 * rig.ramp(g, CUE['signal_red'], CUE['signal_red'] + 2 / 30)
    push = rig.ramp(g, T0, CUE['s01_b2'])
    hit = max(0.0, 1 - (g - CUE['clang1']) / 0.25) + (max(0.0, 1 - (g - CUE['clang2']) / 0.25) if g >= CUE['clang2'] else 0) \
        + (1.6 * max(0.0, 1 - (g - CUE['signal_red']) / 0.3) if red else 0)
    sx, sy, sz = C.shake(g, 0.05 * hit, freq=23.0, seed=1)
    lx, ly, lz = CAM_A['loc']
    C.aim(S['cam'], (lx + sx, ly + CAM_A_PUSH * push + sy, lz + sz), CAM_A['tgt'], CAM_A['roll'],
          lens=CAM_A['lens'] * punch(g, CUE['signal_red'], 0.18))
    S['snow'].update(g, cam=S['cam'], near=5.0)
    C.show(S['train'].root, False)
    C.show(S['town'].root, False)


def _b(g):
    S['sig'].root.location = SIG_B
    S['sig'].set('red', 1.0, wash=9000.0)
    S['red'].data.energy = 0.0
    tr = S['train']
    tr.set_headlights(1.0); tr.set_lock('red'); tr.set_tail(1.0)
    tr.place(TRAIN_Y)
    hit = 1.5 * max(0.0, 1 - (g - CUE['clang3']) / 0.35) if g >= CUE['clang3'] else 0.0
    idle = 0.012 * (1 + 0.5 * (g >= CUE['sfx_engine_s01']))
    sx, sy, sz = C.shake(g, idle + 0.08 * hit, freq=19.0, seed=2)
    drift = rig.ramp(g, CUE['s01_b2'], CUT[NAME][1])
    lx, ly, lz = CAM_B['loc']
    C.aim(S['cam'], (lx + sx + 0.6 * drift, ly + 1.0 * drift + sy, lz + sz), CAM_B['tgt'],
          lens=CAM_B['lens'] * punch(g, CUE['clang3'], 0.15))
    C.show(S['train'].root, True)
    C.show(S['town'].root, True)
    S['snow_b'].update(g, cam=S['cam'], near=5.0)


def pose(t):
    g = T0 + t
    a = g < CUE['s01_b2']
    C.show(S['snow'].cl.o, a)
    C.show(S['snow_b'].cl.o, not a)
    _a(g) if a else _b(g)
