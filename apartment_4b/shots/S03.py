"""S03 - MORNING. b1 across the hall from inside 4A: the MIMIC Daniel outside 4B with envelopes, Leo (backpack) frozen
at the frame edge / b2 feet: both brown shoes / b3 close: thick glasses, warm smile, no blink / b4 'Morning, Leo':
talking smile, mechanical head tilt. The mimic never blinks, never breathes; it snaps between held poses."""
import json
import math
import os
from blk import core as C, rig, sets, looks
from timing import CUT, CUE

NAME = 'S03'
T0 = CUT['S03'][0]
FRAMES = round((CUT['S03'][1] - T0) * 30)
LOOK = 'morning'
S = {}

# ---------------------------------------------------------------- staging constants
DAN = (2.3, -0.1, 0.0)                     # outside 4B, facing 4A (yaw -90)
LEO = (-5.0, 1.45, 0.0)                   # in 4A's doorway, frozen, facing the hall
LEO_YAW = 80
CAM_ACROSS = dict(loc=(-9.9, -1.25, 5.5), target=(2.3, -0.25, 3.8), lens=21.0, lens_end=23.0)
CAM_FEET = dict(loc=(0.15, -0.3, 1.9), target=(2.3, -0.15, 0.5), lens=11.0, lens_end=12.5)
CAM_FACE = dict(loc=(-2.6, -0.15, 4.72), target=(2.3, -0.1, 4.85), lens=26.0, lens_end=28.0)
CAM_HI = dict(loc=(-7.6, 1.9, 5.2), target=(2.3, -0.3, 4.3), lens=27.0, lens_end=28.5)
LEO_HI = (-4.75, 2.65, 0.0)

_WORDS = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audio', 'words.json')))
HI_WORDS = [(w['s'], w['e']) for w in _WORDS if CUE['daniel_hi'] - 0.05 <= w['s'] < CUE['daniel_hi'] + 0.5]   # Morning, Leo


def build():
    from blk import props4b as P
    S['h'] = sets.hallway()
    S['leo'] = rig.Avatar('leo_pack')
    S['dan'] = rig.Avatar('daniel_mimic')
    S['env'] = P.envelopes('env')
    S['cam'] = C.camera(lens=22)
    looks.apply('morning', S['h'])


def _aim(r, g, g0, g1):
    u = rig.ramp(g, g0, g1)
    C.aim(S['cam'], r['loc'], r['target'], lens=rig.lerp(r['lens'], r.get('lens_end', r['lens']), u))


def _snap(g, t0, a, b, frames=3):
    """Mimic pose change: dead still at a, snaps to b in `frames` frames with a 1-frame overshoot."""
    d = (g - t0) * 30
    if d <= 0:
        return a
    if d < frames:
        return a + (b - a) * (d / frames) * 1.12
    return b


def _mimic(g):
    """Pose of the mimic at 4B holding the envelopes (pure function of g: still -> snaps)."""
    look_up = CUE['hall_hum'] + 0.75                       # snaps its head up from the mail to stare at Leo
    tilt = CUE['daniel_hi'] + 0.2                          # 'Leo': a mechanical head tilt
    p = dict(rig.mimic_stand(g), pos=DAN, yaw=-90, face='warm_smile', fill=0.0)
    p.update(rig.hold_front())
    p['head_pitch'] = _snap(g, look_up, 22, 0)
    p['head_roll'] = _snap(g, tilt, 0, 9)
    p['look'] = (0, 0.6) if g < look_up else (0, 0)
    return p


def pose(t):
    g = T0 + t
    h = S['h']
    looks.apply('morning', h, t=g)
    looks.peephole(False)
    h.set_glow(0.0)
    for k in ('4B', 'exit', '4C', '4D'):
        h.set_door(k, 0)
    h.set_door('4A', 1.0)
    h.set_elevator(0)
    h.set_lock(0)
    dan, leo = S['dan'], S['leo']
    dp = _mimic(g)
    leo.pose({'hidden': True})
    if g < CUE['s03_b2']:
        leo.pose(dict(rig.idle(g, 0.6), pos=LEO, yaw=LEO_YAW, face='confused', fill=0.15,
                      arm_r=(4, 6), arm_l=(4, 6)))
        _aim(CAM_ACROSS, g, CUE['s03_b1'], CUE['s03_b2'])
    elif g < CUE['s03_b3']:
        _aim(CAM_FEET, g, CUE['s03_b2'], CUE['s03_b3'])
    elif g < CUE['s03_b4']:
        _aim(CAM_FACE, g, CUE['s03_b3'], CUE['s03_b4'])
    else:
        dp['mouth'] = _mouth(g)
        leo.pose(dict(rig.idle(g, 0.6), pos=LEO_HI, yaw=LEO_YAW - 8, face='confused', fill=0.15))
        _aim(CAM_HI, g, CUE['s03_b4'], CUT['S03'][1])
    dan.pose(dp)
    C.show(S['env'], True)
    dan.hold(S['env'], 'r', offset=(0.5, -0.25, -1.35), rot=(90, 0, 0))


def _mouth(g):
    """'Morning, Leo': talking smile frames (a little too regular = flat), then the closed smile."""
    for s, e in HI_WORDS:
        if s <= g < e:
            return (1, 3, 2, 3, 1, 2)[int((g - s) * 12) % 6]
    return None


def probes():
    dan = S['dan']
    return {'feet': [dan.foot('r'), dan.foot('l')], 'env': [dan.hand('r')]}
