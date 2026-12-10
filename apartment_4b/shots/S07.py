"""S07 INSIDE 4B - close on the brass key turning in 4B's lock under the yellow hall bulb (key_turn); the door creaks
open on black (door_creak) and, inside, Leo's phone beam sweeps the newspaper-taped mirror; the camera tilts down
with the beam onto the coffee table: Daniel's glasses snapped in half; the beam slides to the recorder with its
blinking red LED and Leo's hand presses its button on rec_click."""
import math
from blk import core as C, rig, sets, fx, looks
from blk import props4b as P
from timing import CUT, CUE

NAME = 'S07'
T0 = CUT['S07'][0]
FRAMES = round((CUT['S07'][1] - T0) * 30)
LOOK = 'flashlight'
S = {}
F = 1.0 / 30

HALL_O = (300.0, 0.0, 0.0)          # hallway far from apartment 4B (at the origin)

# ---- b1 key (hallway-local)
KEY_BACK = 0.6                      # key root = lock4B - (KEY_BACK, 0, 0)
LEO_KEY_POS = (2.45, 0.12, 0.0)
FIST_OFF = (-0.58, 0.3, -0.06)      # fist relative to the key bow (behind it, away from the camera)
CAM_KEY = dict(loc=(2.45, -3.3, 4.3), target=(4.38, -0.82, 4.62), lens=24.0)
CAM_KEY_PUSH = 1.06
# ---- b2 (i) the door creaks open on black, from behind Leo (hallway-local)
LEO_DOOR_POS = (1.7, 1.15, 0.0)
CAM_DOOR = dict(loc=(-2.6, -0.3, 6.4), target=(4.5, -0.6, 4.0), lens=22.0)
DOOR_OPEN = 0.78
CUT_IN = 0.72                       # s after door_creak: cut inside 4B
# ---- b2 (ii) inside 4B: Leo steps in, beam sweeps the newspaper mirror (apartment-local = world)
LEO_IN = ((-4.25, -8.0, 0.0), (-3.55, -6.0, 0.0))
CAM_IN = dict(loc=(-2.75, -9.4, 5.25), lens=20.0)
HALL_RIM = (0.9, (110, 130, 210))  # dim cool hall light behind Leo (rim on his back)
SWEEP = ((-1.6, 9.9, 5.2), (5.6, 9.9, 6.2))       # beam target sweeps the north mirror
CAM_IN_T = ((-1.4, 9.0, 4.7), (2.2, 9.0, 5.1))
# ---- b3 glasses on the coffee table
GLASSES_OFF = (-0.75, -0.15, 0.0)   # from table_top
REC_OFF = (0.85, -0.25, 0.6)
REC_YAW = 22.0
CAM_TAB = dict(loc=(1.35, -0.85, 5.3), lens0=20.0, lens1=22.0)
TILT_T = ((2.0, 8.0, 5.2), None)    # start looking at the mirror/couch, end on the glasses (computed)
TILT_DUR = 0.85
PHONE_B3 = (1.95, -0.45, 4.85)
SNAP_PUNCH = 1.97                   # s after s07_b3 ("snapped"): small zoom punch
# ---- b4 recorder + hand
LEO_REC_POS = (4.35, 0.75, 0.0)
CAM_REC = dict(loc=(0.3, -0.9, 3.3), target=(2.8, 2.3, 2.72), lens=22.0)
SLIDE_DUR = 0.45
HAND_IN = 1.05                      # s before rec_click the hand starts reaching
BLINK_PERIOD = 0.8


def _ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def snap(g, t0, a, b, n=4, over=0.18):
    u = (g - t0) / (n * F)
    if u <= 0:
        return a
    if u <= 1:
        return a + (b - a) * (1 + over) * _ease(u)
    v = min(1.0, (u - 1) * n / 5.0)
    return a + (b - a) * (1 + over * (1 - _ease(v)))


def L3(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def build():
    S['b'] = sets.apartment('4B')
    S['h'] = sets.hallway(origin=HALL_O)
    S['leo'] = rig.Avatar('leo')
    S['cam'] = C.camera(lens=24)
    S['beam'] = fx.PhoneBeam('beam', spot=20.0)
    S['key'] = P.brass_key('key')
    S['glasses'] = P.glasses_broken('glasses')
    S['rec'] = P.recorder('rec')
    S['phone'] = P.phone('phone', 'flashlight')
    S['leo'].hold(S['phone'], 'r', (0, 0, -1.4), (90, 0, 0))
    b = S['b']
    tt = b.L['table_top']
    S['glasses'].location = (tt[0] + GLASSES_OFF[0], tt[1] + GLASSES_OFF[1], tt[2] + GLASSES_OFF[2])
    r = S['rec']
    r.location = (tt[0] + REC_OFF[0], tt[1] + REC_OFF[1], tt[2] + REC_OFF[2])
    r.rotation_mode = 'XYZ'
    r.rotation_euler = (0, 0, math.radians(REC_YAW))
    S['led'] = C.light('s07_led', 'POINT', (r.location[0] - 0.1, r.location[1] - 0.45, r.location[2] + 0.45), 0.0,
                       (255, 40, 30), radius=0.05, shadow=False)
    looks.apply('flashlight', b, S['h'])


def pose(t):
    g = T0 + t
    b, h, leo, beam = S['b'], S['h'], S['leo'], S['beam']
    leo.pose({'hidden': True})
    C.show(S['key'], False)
    C.show(S['phone'], False)
    h.set_door('4B', 0.0)
    h.set_lock(0.0)
    b.set_door(0.0)
    beam.update((0, 0, -50), (0, 0, -60), k=0)
    S['led'].data.energy = 0.0
    P.set_recorder_led(S['rec'], 0.0)
    looks.peephole(False)
    if g < CUE['s07_b2']:
        _key(g)
    elif g < CUE['door_creak'] + CUT_IN:
        _door(g)
    elif g < CUE['s07_b3']:
        _inside(g)
    elif g < CUE['s07_b4']:
        _glasses(g)
    else:
        _recorder(g)


def _key(g):
    h, leo, cam = S['h'], S['leo'], S['cam']
    looks.apply('midnight', h, t=g)
    turn = snap(g, CUE['key_turn'] - 2 * F, 0.0, 1.0, n=4, over=0.08)
    jig = 0.0
    if g < CUE['key_turn'] - 2 * F:
        jig = 0.035 * math.sin((g - CUE['s07_b1']) * 2 * math.pi * 3.0) * _ease((g - CUE['s07_b1']) / 0.3)
    turn += jig
    h.set_lock(max(0.0, min(1.0, turn)))
    lk = h.L['lock4B']
    k = S['key']
    C.show(k, True)
    k.rotation_mode = 'XYZ'
    k.rotation_euler = (math.radians(90 * turn), math.radians(-90), 0)
    k.location = (lk[0] - KEY_BACK, lk[1], lk[2])
    fist = (k.location[0] + FIST_OFF[0], k.location[1] + FIST_OFF[1], k.location[2] + FIST_OFF[2])
    pos = h.w(LEO_KEY_POS)
    q = dict(rig.arm_to(pos, 90, 'r', fist), pos=pos, yaw=90, face='dread', fill=0.3, blink=rig.blink(g))
    q['arm_r'] = (q['arm_r'][0], q['arm_r'][1], 60 * turn)
    leo.pose(q)
    C.show(S['phone'], False)         # parented to the fist: pose() re-shows it
    u = _ease((g - CUE['s07_b1']) / (CUE['s07_b2'] - CUE['s07_b1']))
    sh = C.shake(g, 0.02 * max(0.0, 1 - abs(g - CUE['key_turn']) / 0.15), 45.0, 4)
    loc = h.w(CAM_KEY['loc'])
    C.aim(cam, (loc[0] + sh[0], loc[1] + sh[1], loc[2] + sh[2]), h.w(CAM_KEY['target']),
          lens=CAM_KEY['lens'] * (1 + (CAM_KEY_PUSH - 1) * u))


def _door(g):
    h, leo, cam, beam = S['h'], S['leo'], S['cam'], S['beam']
    looks.apply('midnight', h, t=g)
    u = _ease((g - CUE['door_creak']) / 0.9) * 0.85 + 0.15 * max(0.0, min(1.0, (g - CUE['door_creak']) / 0.9))
    op = DOOR_OPEN * u if g >= CUE['door_creak'] else 0.0
    h.set_door('4B', op)
    h.set_lock(1.0)
    pos = h.w(LEO_DOOR_POS)
    step = _ease((g - CUE['door_creak'] - 0.25) / 0.6) * 0.5
    pos = (pos[0] + step, pos[1], 0)
    leo.pose(dict(rig.flashlight('r', up=-6, out=4), pos=pos, yaw=96, face='dread', fill=0.15, blink=rig.blink(g)))
    C.show(S['phone'], True)
    P.set_phone_screen(S['phone'], 'flashlight')
    beam.update(leo.hand('r'), h.w((7.5, 0.4, 3.6)), k=1.0, push=0.5)
    loc = h.w(CAM_DOOR['loc'])
    C.aim(cam, (loc[0] + 0.25 * step, loc[1], loc[2]), h.w(CAM_DOOR['target']), lens=CAM_DOOR['lens'])


def _inside(g):
    b, leo, cam, beam = S['b'], S['leo'], S['cam'], S['beam']
    looks.apply('flashlight', b, t=g)
    t_in = CUE['door_creak'] + CUT_IN
    u = (g - t_in) / (CUE['s07_b3'] - t_in)
    b.set_door(0.95)
    b.set_spill(*HALL_RIM)
    pos = L3(LEO_IN[0], LEO_IN[1], _ease(u * 1.3))
    sw = _ease(u)
    tgt = L3(SWEEP[0], SWEEP[1], sw)
    yaw = 180 + rig.face_to(pos, tgt) * 0 + (-8 + 22 * sw)
    q = dict(rig.walk(g, speed=0.7) if u < 0.75 else rig.idle(g), pos=pos, yaw=yaw, face='dread', fill=0.12)
    q.update(rig.flashlight('r', up=6, out=10 - 14 * sw))
    leo.pose(q)
    C.show(S['phone'], True)
    P.set_phone_screen(S['phone'], 'flashlight')
    beam.update(leo.hand('r'), tgt, k=1.0, push=0.5)
    C.aim(cam, CAM_IN['loc'], L3(CAM_IN_T[0], CAM_IN_T[1], sw), lens=CAM_IN['lens'])


def _glasses_target():
    gl = S['glasses'].location
    return (gl[0] + 0.25, gl[1] + 0.25, gl[2] + 0.1)


def _glasses(g):
    b, cam, beam = S['b'], S['cam'], S['beam']
    looks.apply('flashlight', b, t=g)
    _blink_led(g)
    u = _ease((g - CUE['s07_b3']) / TILT_DUR)
    tg = _glasses_target()
    target = L3(TILT_T[0], tg, u)
    beam_t = L3(TILT_T[0], (tg[0] - 0.05, tg[1] + 0.05, tg[2]), _ease((g - CUE['s07_b3'] + 0.08) / TILT_DUR))
    beam.update(PHONE_B3, beam_t, k=1.0, haze=0.35)
    v = _ease((g - CUE['s07_b3']) / (CUE['s07_b4'] - CUE['s07_b3']))
    lens = CAM_TAB['lens0'] + (CAM_TAB['lens1'] - CAM_TAB['lens0']) * v
    p = snap(g, CUE['s07_b3'] + SNAP_PUNCH, 0.0, 0.12, n=3, over=0.3)
    C.aim(cam, CAM_TAB['loc'], target, lens=lens * (1 + p))


def _blink_led(g, steady=False):
    if steady:
        v = 1.0
    else:
        ph = ((g - CUE['s07_b3']) % BLINK_PERIOD) / BLINK_PERIOD
        v = 1.0 if ph < 0.45 else 0.06
    P.set_recorder_led(S['rec'], v)
    S['led'].data.energy = 2.0 * v


def _recorder(g):
    b, leo, cam, beam = S['b'], S['leo'], S['cam'], S['beam']
    looks.apply('flashlight', b, t=g)
    clicked = g >= CUE['rec_click']
    _blink_led(g, steady=clicked)
    r = S['rec'].location
    gl = _glasses_target()
    s = _ease((g - CUE['s07_b4']) / SLIDE_DUR)
    rec_t = (r[0] - 0.05, r[1] - 0.1, r[2] - 0.1)
    # Leo stands south of the table: phone (right hand) lights the recorder, left fist comes down on the button
    t_hand = CUE['rec_click'] - HAND_IN
    reach = _ease((g - t_hand) / (HAND_IN - 4 * F))
    press = snap(g, CUE['rec_click'] - 2 * F, 0.0, 1.0, n=2, over=0.3)
    btn = (r[0] - 0.12, r[1], r[2] + 0.64)
    rest = (r[0] + 0.9, r[1] - 0.7, r[2] + 2.7)      # starts above, out of frame
    fist = L3(rest, (btn[0], btn[1], btn[2] + 0.48 - 0.14 * press), reach)
    pos = LEO_REC_POS
    q = dict(rig.flashlight('r', up=-30, out=6), pos=pos, yaw=180, face='dread', fill=0.12, blink=rig.blink(g),
             bend=6 * reach)
    q.update(rig.arm_to(pos, 180, 'l', fist))
    leo.pose(q)
    C.show(S['phone'], True)
    P.set_phone_screen(S['phone'], 'flashlight')
    beam.update(leo.hand('r'), L3(gl, rec_t, s), k=1.0, push=0.5, haze=0.5)
    p = snap(g, CUE['rec_click'], 0.0, 0.08, n=3, over=0.3)
    v = _ease((g - CUE['s07_b4']) / (CUE['rec_click'] - CUE['s07_b4']))
    tgt = L3(L3(CAM_REC['target'], gl, 0.25), CAM_REC['target'], _ease((g - CUE['s07_b4']) / (SLIDE_DUR + 0.15)))
    C.aim(cam, CAM_REC['loc'], tgt, lens=CAM_REC['lens'] * (1 + 0.06 * v) * (1 + p))


def debug_marks():
    h = S['h']
    return {'key': S['key'], 'plate4B': h.L['plate4B'], 'lock': h.L['lock4B'], 'leo_head': S['leo'].head,
            'glasses': S['glasses'], 'rec': S['rec'], 'fist_l': S['leo'].hand('l')}
