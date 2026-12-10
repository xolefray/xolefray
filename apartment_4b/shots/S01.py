"""S01 - 2 AM. b1 door 4A shaking on the pounds (hall side, warm leak, big plate) / b2 door yanked open from inside
4A: the REAL Daniel panting in the dim corridor, slams the frame on `pound4` / b3 his feet: loafer + bare sock."""
import math
from blk import core as C, rig, sets, looks
from timing import CUT, CUE

NAME = 'S01'
T0 = CUT['S01'][0]
FRAMES = round((CUT['S01'][1] - T0) * 30)
LOOK = 'hall_night'
S = {}

# ---------------------------------------------------------------- staging constants (world coords, see API_NOTES)
# b1: tight on 4A from the hall, slightly low, plate in the upper third (below the caption band)
CAM_DOOR = dict(loc=(3.1, 0.25, 4.3), target=(-4.5, 0.0, 5.45), lens=27.0, lens_end=30.0, roll=-3.0)
# b2: Leo's POV from inside 4A out through the doorway at Daniel
CAM_OPEN = dict(loc=(-9.6, 0.2, 4.85), target=(-2.8, -0.45, 4.3), lens=17.0, lens_end=18.5)
DAN_OPEN = (-2.75, 0.15, 0.0)          # Daniel in the corridor, facing 4A (yaw -90)
DAN_LURCH = (-3.25, 0.05, 0.0)         # where he lurches to slam the frame on pound4
JAMB = (-4.45, -1.95, 4.9)             # door-frame point his left fist slams (his left = -Y)
# b3: down at the feet (sock foot = his LEFT = -Y side)
CAM_FEET = dict(loc=(-4.45, -0.25, 1.9), target=(-2.3, -0.1, 0.5), lens=11.0, lens_end=13.0)
DAN_FEET = (-2.3, 0.0, 0.0)

POUNDS = ('pound1', 'pound2', 'pound3')


def build():
    S['h'] = sets.hallway()
    S['dan'] = rig.Avatar('daniel_real')
    S['cam'] = C.camera(lens=27)
    looks.apply('hall_night', S['h'])


def _thud(g, times, decay=0.11, freq=11.0):
    """Door-leaf vibration from impacts at `times` (peak at the impact frame)."""
    v, env = 0.0, 0.0
    for p in times:
        d = g - p
        if 0 <= d < 0.8:
            e = math.exp(-d / decay)
            v += e * math.cos(2 * math.pi * freq * d)
            env += e
    return v, min(1.0, env)


def _aim(r, g, g0, g1, shake=(0, 0, 0), ease_push=True):
    u = rig.ramp(g, g0, g1) if ease_push else max(0.0, min(1.0, (g - g0) / (g1 - g0)))
    lens = rig.lerp(r['lens'], r.get('lens_end', r['lens']), u)
    loc = tuple(a + b for a, b in zip(r['loc'], shake))
    C.aim(S['cam'], loc, r['target'], roll=r.get('roll', 0.0), lens=lens)


def pose(t):
    g = T0 + t
    h, dan = S['h'], S['dan']
    looks.apply('hall_night', h, t=g)
    looks.peephole(False)
    for k in ('4B', 'exit', '4C', '4D'):
        h.set_door(k, 0)
    h.set_elevator(0)
    h.set_lock(0)
    if g < CUE['s01_b2']:
        _b1(g)
    elif g < CUE['s01_b3']:
        _b2(g)
    else:
        _b3(g)


def _b1(g):
    h = S['h']
    S['dan'].pose({'hidden': True})
    v, env = _thud(g, [CUE[p] for p in POUNDS])
    h.set_glow(1.0 + 0.35 * env)
    h.set_door('4A', 0, rattle=0.075 * v)
    sx, sy, sz = C.shake(g, 0.09 * env, freq=31.0, seed=3)
    _aim(CAM_DOOR, g, CUE['s01_b1'], CUE['s01_b2'], shake=(sx, sy, sz))


def _panting(g):
    b = math.sin(g * 2 * math.pi * 2.2)
    return dict(bend=6 + 3 * b, head_pitch=-4 + 3 * b, blink=rig.blink(g, 2.4, 0.7))


def _b2(g):
    h, dan = S['h'], S['dan']
    t_open = CUE['door_open']
    # Leo yanks the door open: fast swing with a small overshoot/settle
    u = rig.ramp(g, t_open - 0.03, t_open + 0.2)
    over = 0.06 * math.sin(math.pi * rig.ramp(g, t_open + 0.2, t_open + 0.45))
    h.set_glow(1.0)
    h.set_door('4A', min(1.0, 0.98 * u + over))
    # Daniel: fist raised mid-pound before it opens; flinches back on the reveal; lurches + slams the jamb on pound4
    p4 = CUE['pound4']
    lurch = rig.ramp(g, p4 - 0.22, p4) * (1 - 0.6 * rig.ramp(g, p4 + 0.15, p4 + 0.5))
    pos = rig.lerp(DAN_OPEN, DAN_LURCH, lurch)
    p = dict(_panting(g), pos=pos, yaw=-90, face='panic_sweat', askew=13, fill=0.38)
    raised = 1 - rig.ramp(g, t_open, t_open + 0.15)
    p['arm_r'] = (rig.lerp(18, 118, raised), 8)
    p['arm_l'] = (24, 16)
    if g >= t_open:                                   # eyes dart: at Leo, then past him down the hall
        k = int((g - t_open) / 0.42) % 3
        p['look'] = ((0, 0), (0.85, 0.1), (-0.2, 0))[k]
    if lurch > 0.01:
        a = rig.arm_to(pos, -90, 'l', JAMB)['arm_l']
        p['arm_l'] = (rig.lerp(24, a[0], lurch), rig.lerp(16, a[1], lurch))
        p['bend'] = p['bend'] + 6 * lurch
    dan.pose(p)
    _, env = _thud(g, [p4], decay=0.12)
    sx, sy, sz = C.shake(g, 0.07 * env, freq=29.0, seed=5)
    _, env0 = _thud(g, [t_open], decay=0.15)
    _aim(CAM_OPEN, g, CUE['s01_b2'], CUE['s01_b3'], shake=(sx, sy, sz + 0.02 * env0))


def _b3(g):
    h, dan = S['h'], S['dan']
    h.set_glow(1.0)
    h.set_door('4A', 1.0)
    # bare-sock foot shifting nervously (lifts and re-plants), loafer foot planted
    tap = max(0.0, math.sin((g - CUE['s01_b3']) * 2 * math.pi * 1.6))
    p = dict(_panting(g), pos=DAN_FEET, yaw=-90, face='panic_sweat', askew=13, fill=0.3,
             leg_l=(14 * tap, 4), leg_r=(-2, 2), arm_r=(10, 10), arm_l=(14, 14))
    dan.pose(p)
    env = math.exp(-(g - CUE['s01_b3']) / 0.35)      # 'the frame shook' tail of the slam
    sx, sy, sz = C.shake(g, 0.05 * env, freq=27.0, seed=7)
    _aim(CAM_FEET, g, CUE['s01_b3'], CUT['S01'][1], shake=(sx, sy, sz))


def probes():
    h, dan = S['h'], S['dan']
    out = {'plate4A': [tuple(a + b for a, b in zip(h.L['plate4A'], d)) for d in ((0, -0.5, -0.3), (0, 0.5, 0.3))]}
    if not dan.root.hide_render:
        out['foot_r'] = [dan.foot('r')]
        out['foot_l'] = [dan.foot('l')]
        out['hand_l'] = [dan.hand('l')]
    return out
