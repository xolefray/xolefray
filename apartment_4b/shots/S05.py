"""S05 MIDNIGHT - 4A at night (blue): Leo's head snaps toward the door on the knock; the locked door with the dining
chair tilted under the knob rattles on the knocks; PEEPHOLE POV: the mimic dead-centre under the buzzing yellow bulb,
smile + stitched 'Hey... Leo' mouth snaps, then a very slow push on the smile (one mechanical head tilt)."""
import math
from blk import core as C, rig, sets, looks
from timing import CUT, CUE

NAME = 'S05'
T0 = CUT['S05'][0]
FRAMES = round((CUT['S05'][1] - T0) * 30)
LOOK = 'midnight'
S = {}
F = 1.0 / 30

HALL_O = (300.0, 0.0, 0.0)          # hallway built far from the apartment (lights pass through walls)

# ---- setup A: Leo close, head snaps toward the door on knock1 (s05_b1 -> knock2)
LEO_POS = (0.5, -2.6, 0.0)
LEO_YAW = 8.0                       # body faces the camera (-Y), a hair to his left
LEO_HEAD0, LEO_HEAD1 = 34.0, -52.0  # head_yaw before / after the snap (- = toward his right = the door)
CAM_A = dict(loc=(0.15, -7.2, 5.1), target=(0.45, -2.6, 4.72), lens=20.0)
# ---- setup B: locked door + tilted chair (knock2 -> s05_b2)
CHAIR_TILT = -37.0                  # tipped back on its back legs, top rail jammed under the knob
CHAIR_TOP = (0.0, 0.72, 4.05)       # chair-local top-rail point that wedges under the knob
CHAIR_UNDER = (0.0, 0.02, -0.32)    # where that point sits relative to the knob (room side, just below)
CAM_B0 = dict(loc=(2.6, -3.3, 3.0), target=(-3.0, -7.3, 3.95), lens=24.0)
CAM_B1 = dict(loc=(2.2, -3.6, 3.0), target=(-3.0, -7.3, 3.95), lens=25.5)
# ---- setup C: peephole (s05_b2 -> end)
MIMIC_POS = (-0.3, 0.0, 0.0)        # hallway-local, under the bulb
PEEP_LENS = (6.5, 6.6, 9.2)         # b2 start, b2 end/b3 start, b3 end (slow push)
TILT_AT = 1.9                       # s after s05_b3: one 3-frame head tilt snap
TILT_DEG = 13.0
# stitched "Hey... Leo": (offset from bulb_buzz, mouth) - each splice is a hard mouth snap + a 1-frame head jerk
MOUTH = ((0.0, 2), (0.128, 1), (0.29, 0), (0.37, 3), (0.573, 1.5), (0.79, 0))
JERKS = (0.128, 0.368, 0.573)


def _ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def snap(g, t0, a, b, n=4, over=0.18):
    """a -> b in n frames with overshoot, settle over 5 more frames."""
    u = (g - t0) / (n * F)
    if u <= 0:
        return a
    if u <= 1:
        return a + (b - a) * (1 + over) * _ease(u)
    v = min(1.0, (u - 1) * n / 5.0)
    return a + (b - a) * (1 + over * (1 - _ease(v)))


def pulse(g, t0, dur=0.22):
    u = (g - t0) / dur
    if u < 0 or u > 1:
        return 0.0
    return (1 - u) ** 2 * math.cos(u * 18.0)


def punch(g, t0, amt=0.18, n=3):
    return 1.0 + snap(g, t0, 0.0, amt, n=n, over=0.3)


def _aim(cam, r, lens_mul=1.0, off=(0, 0, 0)):
    loc = (r['loc'][0] + off[0], r['loc'][1] + off[1], r['loc'][2] + off[2])
    C.aim(cam, loc, r['target'], lens=r['lens'] * lens_mul)


def _lerp_cam(r0, r1, u):
    L = lambda a, b: tuple(x + (y - x) * u for x, y in zip(a, b))
    return dict(loc=L(r0['loc'], r1['loc']), target=L(r0['target'], r1['target']),
                lens=r0['lens'] + (r1['lens'] - r0['lens']) * u)


def build():
    S['a'] = sets.apartment('4A')
    S['h'] = sets.hallway(origin=HALL_O)
    S['leo'] = rig.Avatar('leo')
    S['mim'] = rig.Avatar('daniel_mimic')
    S['cam'] = C.camera(lens=24)
    looks.apply('midnight', S['a'], S['h'])


def pose(t):
    g = T0 + t
    a, h, leo, mim, cam = S['a'], S['h'], S['leo'], S['mim'], S['cam']
    # chair wedged under the knob, deadbolt thrown (persistent dressing)
    a.set_bolt(1.0)
    k = a.L['knob']
    ch = a.parts['chair']
    th = math.radians(CHAIR_TILT)
    ty = CHAIR_TOP[1] * math.cos(th) - CHAIR_TOP[2] * math.sin(th)      # rotate about X, then yaw 180 (-y)
    tz = CHAIR_TOP[1] * math.sin(th) + CHAIR_TOP[2] * math.cos(th)
    lift = -0.72 * math.sin(th)                                          # back legs rest on the floor
    ch.location = (k[0] + CHAIR_UNDER[0], k[1] + CHAIR_UNDER[1] + ty, k[2] + CHAIR_UNDER[2] - tz)
    ch.location.z = lift
    ch.rotation_euler = (th, 0, math.radians(180))
    knock = sum(pulse(g, CUE[c]) for c in ('knock1', 'knock2', 'knock3'))
    a.set_door(0.0, rattle=0.045 * knock)
    h.set_door('4A', 0.0)
    leo.pose({'hidden': True})
    mim.pose({'hidden': True})
    if g < CUE['s05_b2']:
        looks.apply('midnight', a, h, t=g)
        looks.peephole(False)
        if g < CUE['knock2']:
            _leo_snap(g)
        else:
            _door_chair(g, knock)
    else:
        _peephole(g)


def _leo_snap(g):
    leo, cam = S['leo'], S['cam']
    hy = snap(g, CUE['knock1'], LEO_HEAD0, LEO_HEAD1, n=3, over=0.15)
    tw = snap(g, CUE['knock1'] + 2 * F, 0.0, -9.0, n=4)
    after = g >= CUE['knock1']
    q = dict(rig.idle(g), pos=LEO_POS, yaw=LEO_YAW, head_yaw=hy, twist=tw,
             face='terror_eyes' if after else 'tired', look=(-0.6, 0.1) if after else (0.3, -0.1), fill=0.38)
    if after:
        q['blink'] = 0.0
        q['bend'] = 0.0
        q['head_pitch'] = -3.0
    leo.pose(q)
    u = _ease((g - CUE['s05_b1']) / (CUE['knock2'] - CUE['s05_b1']))
    sh = C.shake(g, 0.03 * pulse(g, CUE['knock1'], 0.3), 30.0, 1)
    _aim(cam, CAM_A, lens_mul=(1.0 + 0.04 * u) * punch(g, CUE['knock1'], 0.12), off=sh)


def _door_chair(g, knock):
    cam = S['cam']
    u = _ease((g - CUE['knock2']) / (CUE['s05_b2'] - CUE['knock2']))
    r = _lerp_cam(CAM_B0, CAM_B1, u)
    sh = C.shake(g, 0.04 * abs(knock), 34.0, 2)
    _aim(cam, r, lens_mul=punch(g, CUE['knock3'], 0.16), off=sh)


def _mouth(g):
    m = 0
    for dt, v in MOUTH:
        if g >= CUE['bulb_buzz'] + dt:
            m = v
    return m


def _peephole(g):
    h, mim, cam = S['h'], S['mim'], S['cam']
    looks.apply('midnight', h, t=g)
    # bulb stutter on "Hey"
    u = (g - CUE['bulb_buzz']) / F
    if 0 <= u < 10:
        h.set_light('yellow', (1.7, 0.25, 1.5, 0.15, 0.2, 1.4, 0.6, 1.3, 1.1, 1.0)[int(u)])
    jerk = sum(1.0 for j in JERKS if 0 <= g - (CUE['bulb_buzz'] + j) < F)
    tilt = snap(g, CUE['s05_b3'] + TILT_AT, 0.0, TILT_DEG, n=3, over=0.12)
    mim.pose(dict(rig.mimic_stand(g), pos=h.w(MIMIC_POS), yaw=-90, face='warm_smile', mouth=_mouth(g),
                  head_roll=tilt + 4.0 * jerk, head_yaw=-3.0 * jerk, fill=0.4))
    r = h.CAM['peephole']
    if g < CUE['s05_b3']:
        lens = PEEP_LENS[0] + (PEEP_LENS[1] - PEEP_LENS[0]) * (g - CUE['s05_b2']) / (CUE['s05_b3'] - CUE['s05_b2'])
    else:
        v = (g - CUE['s05_b3']) / (CUT['S05'][1] - CUE['s05_b3'])
        lens = PEEP_LENS[1] + (PEEP_LENS[2] - PEEP_LENS[1]) * (v * v * (3 - 2 * v) * 0.5 + v * 0.5)
    C.aim(cam, r['loc'], r['target'])
    looks.peephole(True, cam, lens=lens)


def debug_marks():
    """Objects whose screen boxes the measuring script prints."""
    return {'leo_head': S['leo'].head, 'mim_head': S['mim'].head, 'chair': S['a'].parts['chair']}
