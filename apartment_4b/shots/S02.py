"""S02 - THE KEY. b1 close: Daniel presses the brass key into Leo's fist (`key`) / b2 tight on Daniel's terrified eyes,
whispering / b3 closer: the hall light snaps off on `breaker` (dark blue, eyes readable) / b4 wide down the dark hall:
his silhouette sprints stiffly through the red EXIT door, which bangs shut on `stair_door`."""
import json
import math
import os
from blk import core as C, rig, sets, looks
from timing import CUT, CUE

NAME = 'S02'
T0 = CUT['S02'][0]
FRAMES = round((CUT['S02'][1] - T0) * 30)
LOOK = 'hall_night'
S = {}

# ---------------------------------------------------------------- staging constants
LEO_KEY = (-4.75, 0.0, 0.0)            # Leo in 4A's doorway facing the hall (yaw 90)
DAN_KEY = (-2.15, 0.0, 0.0)            # Daniel facing Leo (yaw -90)
PALM = (-3.45, -1.5, 2.95)             # where Leo's right fist waits (world)
STACK = 1.05                           # Daniel's fist centre above Leo's at the shove
KEY_BELOW, KEY_ABOVE = 0.45, 0.62      # key bow under Daniel's fist / above Leo's (KEY_BELOW ~ STACK - KEY_ABOVE)
CAM_KEY = dict(loc=(-3.4, -5.7, 3.85), target=(-3.4, -1.5, 3.55), lens=26.0, lens_end=29.0)
DAN_WHISPER = (-2.45, 0.0, 0.0)
CAM_EYES = dict(loc=(-6.9, 0.05, 4.6), target=(-2.9, 0.0, 4.62), lens=17.5, lens_end=19.0)
CAM_EYES2 = dict(loc=(-6.9, 0.05, 4.6), target=(-2.95, 0.0, 4.5), lens=21.5, lens_end=22.5)
# b4 sprint: from y RUN_Y0 to the exit (y 18) and through
RUN_X = -0.5
RUN_Y0, RUN_Y_DOOR = 4.2, 16.9
CAM_RUN = dict(loc=(0.9, -4.5, 5.3), target=(0.0, 18.0, 3.9), lens=24.0, lens_end=31.0)

_WORDS = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audio', 'words.json')))
WHISPER = [(w['s'], w['e']) for w in _WORDS if CUE['s02_b2'] - 0.1 <= w['s'] < CUE['s02_b4'] - 0.1]


def build():
    from blk import props4b as P
    S['h'] = sets.hallway()
    S['leo'] = rig.Avatar('leo')
    S['dan'] = rig.Avatar('daniel_real')
    S['key'] = P.brass_key('key')
    S['cam'] = C.camera(lens=26)
    looks.apply('hall_night', S['h'])


def _aim(r, g, g0, g1, shake=(0, 0, 0), roll=0.0):
    u = rig.ramp(g, g0, g1)
    lens = rig.lerp(r['lens'], r.get('lens_end', r['lens']), u)
    loc = tuple(a + b for a, b in zip(r['loc'], shake))
    C.aim(S['cam'], loc, r['target'], roll=roll, lens=lens)


def _mouth(g):
    """Whisper talk frames driven by the narration word timings (0 between words)."""
    for s, e in WHISPER:
        if s <= g < e:
            k = int((g - s) * 13)
            return (2, 1, 3, 1, 2, 0)[k % 6]
    return 0


def pose(t):
    g = T0 + t
    h = S['h']
    dark = g >= CUE['breaker']
    looks.apply('dark_blue' if dark else 'hall_night', h, t=g)
    looks.peephole(False)
    h.set_glow(0.0 if dark else 1.0)
    for k in ('4B', '4C', '4D'):
        h.set_door(k, 0)
    h.set_elevator(0)
    h.set_lock(0)
    h.set_door('exit', 0)
    C.show(S['key'], False)
    S['leo'].pose({'hidden': True})
    if g < CUE['s02_b2']:
        _b1(g)
    elif g < CUE['s02_b3']:
        _b2(g)
    elif g < CUE['s02_b4']:
        _b3(g)
    else:
        _b4(g)


def _b1(g):
    h, leo, dan, key = S['h'], S['leo'], S['dan'], S['key']
    h.set_door('4A', 1.0)
    tk = CUE['key']
    # Leo's fist held out low; it gives a little under the shove, then lifts toward the lens to look
    give = math.exp(-(g - tk) / 0.12) if g >= tk else 0.0
    lift = rig.ramp(g, tk + 0.4, tk + 0.85)
    tgt = (PALM[0] - 0.1 * lift, PALM[1] - 0.2 * lift, PALM[2] - 0.15 * give + 0.2 * lift)
    lp = dict(rig.idle(g), pos=LEO_KEY, yaw=90, face='confused', fill=0.3)
    lp.update(rig.arm_to(LEO_KEY, 90, 'r', tgt))
    leo.pose(lp)
    L = leo.hand('r')
    # Daniel's fist (key shaft poking out under it): comes in high, slams DOWN onto Leo's fist on `key`, pulls away
    contact = (L[0] + 0.05, L[1], L[2] + STACK)
    hi = (contact[0] + 0.25, contact[1], contact[2] + 0.75)
    back = (contact[0] + 0.55, contact[1], contact[2] + 0.8)
    if g < tk:
        u = rig.ramp(g, CUE['s02_b1'] + 0.1, tk) ** 2                     # accelerate into the shove
        dt = rig.lerp(hi, contact, u)
    else:
        dt = rig.lerp(contact, back, rig.ramp(g, tk + 0.22, tk + 0.55))
    dp = dict(pos=DAN_KEY, yaw=-90, face='panic_sweat', askew=13, fill=0.35, bend=0, blink=rig.blink(g, 2.6, 0.4))
    dp.update(rig.arm_to(DAN_KEY, -90, 'l', dt))
    dp['arm_r'] = (20, 10)
    dan.pose(dp)
    C.show(key, True)
    key.parent = None
    key.rotation_mode = 'XYZ'
    key.rotation_euler = (0, math.radians(8), 0)                           # face -Y (camera), shaft down
    if g < tk:
        D = dan.hand('l')
        key.location = (D[0], D[1] - 0.52, D[2] - KEY_BELOW)
    else:
        key.location = (L[0], L[1] - 0.52, L[2] + KEY_ABOVE)
    _, env = _impact(g, tk)
    sx, sy, sz = C.shake(g, 0.025 * env, freq=30.0, seed=2)
    _aim(CAM_KEY, g, CUE['s02_b1'], CUE['s02_b2'], shake=(sx, sy, sz))


def _impact(g, t0, decay=0.1):
    d = g - t0
    if d < 0:
        return 0.0, 0.0
    e = math.exp(-d / decay)
    return e * math.cos(2 * math.pi * 10 * d), e


def _whisper_pose(g, lean):
    b = math.sin(g * 2 * math.pi * 2.4)
    return dict(pos=DAN_WHISPER, yaw=-90, face='sweat_whisper', mouth=_mouth(g), askew=13, fill=0.38,
                bend=10 + 12 * lean + 1.5 * b, head_pitch=-6 - 4 * lean + 1.5 * b, blink=rig.blink(g, 2.9, 0.9),
                arm_r=(28, 12), arm_l=(34, 10))


def _b2(g):
    h, dan = S['h'], S['dan']
    h.set_door('4A', 1.0)
    lean = rig.ramp(g, CUE['s02_b2'], CUE['s02_b2'] + 1.2)
    p = _whisper_pose(g, lean)
    k = int((g - CUE['s02_b2']) / 0.55)                     # eyes flick down the hall and back
    p['look'] = ((0, 0), (0, 0), (0.9, 0.0), (0, 0))[k % 4]
    dan.pose(p)
    _aim(CAM_EYES, g, CUE['s02_b2'], CUE['s02_b3'])


def _b3(g):
    h, dan = S['h'], S['dan']
    h.set_door('4A', 1.0)
    tb = CUE['breaker']
    p = _whisper_pose(g, 1.0)
    p['fill'] = 0.38 if g < tb else 0.42
    # snap reaction to the blackout: eyes up at the dead bulb (3 frames), freeze, breath held
    up = rig.ramp(g, tb + 0.1, tb + 0.2)
    p['look'] = (0.3 * up, -0.9 * up)
    p['head_pitch'] = p['head_pitch'] - 7 * up
    if g >= tb:
        p['blink'] = 0.0
        p['bend'] = 22
    dan.pose(p)
    _, env = _impact(g, tb, 0.08)
    sx, sy, sz = C.shake(g, 0.015 * env, freq=30.0, seed=4)
    _aim(CAM_EYES2, g, CUE['s02_b3'], CUE['s02_b4'], shake=(sx, sy, sz))


def _b4(g):
    h, dan = S['h'], S['dan']
    h.set_door('4A', 0.0)
    ts = CUE['stair_door']
    t_hit = ts - 0.47                                      # he hits the push bar
    g0 = CUE['s02_b4']
    v = (RUN_Y_DOOR - RUN_Y0) / (t_hit - g0)
    y = RUN_Y0 + v * (g - g0)
    if g > t_hit:
        y = RUN_Y_DOOR + 0.9 * v * (g - t_hit)
    hidden = y > 21.5
    # exit door: punched open to ~0.9, swings back and bangs shut ON the cue (+ small rebound)
    if g < t_hit - 0.05:
        door = 0.0
    elif g < ts - 0.25:
        door = 0.9 * rig.ramp(g, t_hit - 0.05, t_hit + 0.06)
    elif g < ts:
        u = (g - (ts - 0.25)) / 0.25
        door = 0.9 * (1 - u * u)
    else:
        d = g - ts
        door = 0.05 * abs(math.sin(d * 18)) * math.exp(-d / 0.12)
    h.set_door('exit', door)
    dan.pose(dict(rig.stiff_sprint(g, 1.25), pos=(RUN_X + 0.4 * rig.ramp(g, g0, t_hit), y, 0), yaw=180,
                  face='panic_sweat', askew=13, fill=0.0, hidden=hidden))
    _, env = _impact(g, ts, 0.12)
    sx, sy, sz = C.shake(g, 0.06 * env, freq=28.0, seed=6)
    _aim(CAM_RUN, g, g0, ts, shake=(sx, sy, sz))


def probes():
    h, dan = S['h'], S['dan']
    out = {}
    if not S['key'].hide_render:
        import bpy
        bpy.context.view_layer.update()
        out['key'] = [tuple(S['key'].matrix_world @ __import__('mathutils').Vector(v)) for v in
                      ((0, 0, 0.15), (0, 0, -0.55), (0.15, 0, 0), (-0.15, 0, 0))]
    if not dan.root.hide_render:
        out['dan_hand_l'] = [dan.hand('l')]
    out['exit_door'] = [(-1.74, 18, 0), (1.74, 18, 7.2)]
    return out
