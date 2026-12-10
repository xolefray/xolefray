"""S06 LISTENING - Leo clamps his hand over his mouth (heartbeat on 'breath'); PEEPHOLE: the smile snaps to the dead
stare on smile_drop; PEEPHOLE: he leans in, head snaps sideways and the side of his head presses to the door on
ear_rub (lit by a warm cheat key from above-front); after 'listening' he snaps upright, stares straight into the
peephole, pivots 90 degrees on the ding and walks off toward the elevator."""
import math
from blk import core as C, rig, sets, looks
from timing import CUT, CUE

NAME = 'S06'
T0 = CUT['S06'][0]
FRAMES = round((CUT['S06'][1] - T0) * 30)
LOOK = 'midnight'
S = {}
F = 1.0 / 30

HALL_O = (300.0, 0.0, 0.0)

# ---- setup A: Leo at the door, hand clamped over his mouth (s06_b1 -> s06_b2)
LEO_BACK = 1.3                      # extra distance from the door beyond a.L['door_in']
CAM_A = dict(loc=(-4.0, -7.55, 5.15), target=(-4.45, -4.3, 4.95), lens=18.0)
CLAMP_AT = 0.08                     # s after s06_b1 the clamp starts ("clamped")
HEART_LUB = (0.0, 0.26)             # heartbeat thumps after CUE['heartbeat']
# ---- setup B: peephole, smile drop (s06_b2 -> s06_b3)
MIMIC_BULB = (-0.3, 0.0, 0.0)
LENS_B = (9.4, 12.0)
TILT0 = 13.0                        # continuity: S05 ends tilted
# ---- setup C: peephole, ear to the door (s06_b3 -> end)
MIMIC_DOOR = (-2.05, -0.28, 0.0)    # upright spot; the lean carries the head ~0.7 toward the lens
LENS_C = 5.6
EAR_YAW = 78.0                      # head turn (88 = full profile; less keeps a sliver of glasses)
EAR_ROLL = -17.0
LEAN_FROM = 0.12                    # s after s06_b3
HEAD_SNAP = 0.16                    # head turns sideways this long before ear_rub
UPRIGHT_AT = 0.55                   # s after w_listening: snap upright
PIVOT_AT = -0.12                    # s relative to ding: mechanical 90 deg pivot
WALK_AT = 0.12                      # s after ding: walk off toward the elevator (-Y)
WALK_SPEED = 5.0
EAR_KEY = dict(loc=(-3.35, 0.75, 6.4), energy=260.0, color=(255, 196, 90))   # hallway-local cheat key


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


def thump(g, t0, dur=0.16):
    u = (g - t0) / dur
    if u < 0 or u > 1:
        return 0.0
    return math.sin(u * math.pi) * (1 - u)


def build():
    S['a'] = sets.apartment('4A')
    S['h'] = sets.hallway(origin=HALL_O)
    S['leo'] = rig.Avatar('leo')
    S['mim'] = rig.Avatar('daniel_mimic')
    S['cam'] = C.camera(lens=24)
    h = S['h']
    S['key'] = C.light('s06_ear_key', 'POINT', h.w(EAR_KEY['loc']), EAR_KEY['energy'], EAR_KEY['color'],
                       radius=0.6, shadow=False)
    looks.apply('midnight', S['a'], S['h'])
    h.set_light('yellow', 1.0)
    S['main0'] = max(1e-6, h.parts['main'].data.energy)     # bulb energy at buzz 1 (the cheat key follows it)


def pose(t):
    g = T0 + t
    a, h = S['a'], S['h']
    a.set_bolt(1.0)
    a.set_door(0.0)
    h.set_door('4A', 0.0)
    S['leo'].pose({'hidden': True})
    S['mim'].pose({'hidden': True})
    S['key'].data.energy = 0.0
    if g < CUE['s06_b2']:
        looks.apply('midnight', a, h, t=g)
        looks.peephole(False)
        _hand(g)
    elif g < CUE['s06_b3']:
        _smile_drop(g)
    else:
        _ear(g)


def _hand(g):
    a, leo, cam = S['a'], S['leo'], S['cam']
    din = a.L['door_in']
    u = _ease((g - (CUE['s06_b1'] + CLAMP_AT)) / (4 * F))
    jolt = math.sin(min(1.0, max(0.0, (g - CUE['s06_b1'] - CLAMP_AT - 3 * F) / (6 * F))) * math.pi)
    q = rig.hand_over_mouth('r', u)
    q['head_pitch'] = q.get('head_pitch', 0) - 7 * jolt          # the slap jolts the head back
    held = _ease((g - (CUE['heartbeat'] - 0.6)) / 0.25)         # "held my breath": shoulders rise and lock
    q.update(pos=(din[0], din[1] + LEO_BACK, 0), yaw=0, face='terror_eyes' if u > 0.5 else 'dread', fill=0.42,
             blink=0.0, bend=-2.0 * held, look=(0.0, 0.05), head_pitch=q.get('head_pitch', 0) - 3 * held)
    q['sh_l'] = (0, 0, 0.12 * held)
    leo.pose(q)
    beat = sum(thump(g, CUE['heartbeat'] + d) for d in HEART_LUB)
    push = 1.0 + 0.05 * _ease((g - CUE['s06_b1']) / (CUE['s06_b2'] - CUE['s06_b1']))
    C.aim(cam, CAM_A['loc'], CAM_A['target'], lens=CAM_A['lens'] * push * (1 + 0.07 * beat))


def _smile_drop(g):
    h, mim, cam = S['h'], S['mim'], S['cam']
    looks.apply('midnight', h, t=g)
    dropped = g >= CUE['smile_drop']
    if 0 <= g - CUE['smile_drop'] < 2 * F:
        h.set_light('yellow', 0.3)
    tilt = snap(g, CUE['smile_drop'], TILT0, 0.0, n=3, over=0.25)
    mim.pose(dict(rig.mimic_stand(g), pos=h.w(MIMIC_BULB), yaw=-90, face='dead_stare' if dropped else 'warm_smile',
                  head_roll=tilt, fill=0.4))
    r = h.CAM['peephole']
    u = (g - CUE['s06_b2']) / (CUE['s06_b3'] - CUE['s06_b2'])
    C.aim(cam, r['loc'], r['target'])
    looks.peephole(True, cam, lens=LENS_B[0] + (LENS_B[1] - LENS_B[0]) * u)


def _ear(g):
    h, mim, cam = S['h'], S['mim'], S['cam']
    looks.apply('midnight', h, t=g)
    S['key'].data.energy = EAR_KEY['energy'] * h.parts['main'].data.energy / S['main0']
    t_lean0 = CUE['s06_b3'] + LEAN_FROM
    t_up = CUE['w_listening'] + UPRIGHT_AT
    lean = _ease((g - t_lean0) / (CUE['ear_rub'] - t_lean0))
    head = snap(g, CUE['ear_rub'] - HEAD_SNAP, 0.0, 1.0, n=4, over=0.1)
    press = snap(g, CUE['ear_rub'], 0.0, 1.0, n=3, over=0.4)
    rub = 0.0
    if 0 <= g - CUE['ear_rub'] < 0.6:
        rub = math.sin((g - CUE['ear_rub']) * 2 * math.pi * 5.0) * (1 - (g - CUE['ear_rub']) / 0.6)
    up = snap(g, t_up, 0.0, 1.0, n=3, over=0.15)
    k_lean = lean * (1 - up)
    k_head = head * (1 - up)
    ed = rig.ear_to_door(1.0, 'r')
    x, y = MIMIC_DOOR[0], MIMIC_DOOR[1]
    yaw = -90.0
    walk = {}
    t_piv = CUE['ding'] + PIVOT_AT
    if g >= t_piv:
        yaw = snap(g, t_piv, -90.0, 0.0, n=3, over=0.08)
    t_walk = CUE['ding'] + WALK_AT
    if g >= t_walk:
        walk = rig.mimic_walk(g - t_walk)
        y -= WALK_SPEED * (g - t_walk)
    q = dict(rig.mimic_stand(g), pos=h.w((x - 0.12 * press * (1 - up), y, 0)), yaw=yaw, face='dead_stare', fill=0.4,
             bend=ed['bend'] * k_lean + 3 * press * (1 - up), head_yaw=EAR_YAW * k_head,
             head_roll=EAR_ROLL * k_head + 1.5 * rub * (1 - up), head_pitch=ed['head_pitch'] * k_head + rub)
    q.update(walk)
    mim.pose(q)
    r = h.CAM['peephole']
    sh = C.shake(g, 0.012 * max(0.0, 1 - abs(g - CUE['ear_rub'] - 0.05) / 0.2), 40.0, 3)
    C.aim(cam, (r['loc'][0], r['loc'][1] + sh[1], r['loc'][2] + sh[2]), r['target'])
    looks.peephole(True, cam, lens=LENS_C)


def debug_marks():
    return {'leo_head': S['leo'].head, 'mim_head': S['mim'].head, 'mim_root': S['mim'].root}
