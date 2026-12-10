"""S13 IT - white_snap. b1 low angle: Leo tilts his head straight back, horrified; b2 straight up at the open duct:
the mimic (daniel_hang) hangs upside down, ear-to-ear grin, pale hands on the vent edges, dead still, one wrong
snap of the neck; b3 slow push in, the grin opens on "opened"; b4 hold on the face, mouth working with
"I'm in apartment 4A. Please hurry." while the hands drag the drywall edge down; `boom` on "hurry": punch-in,
settled and dead still before CUE['freeze'] (the pipeline holds that frame to the end)."""
import json
import math
import os
from mathutils import Matrix, Vector
from blk import core as C, rig, sets, looks
from timing import CUT, CUE

NAME = 'S13'
T0 = CUT['S13'][0]
FRAMES = round((CUT['S13'][1] - T0) * 30)
LOOK = 'white_snap'

LEO_POS = (2.0, 5.3, 0.0)            # = a.L['under_vent']
LEO_YAW = 0.0
HANG_DROP = 1.9                      # head centre below the ceiling
HANG_NECK = -72.0
HANG_CROOK = 26.0                    # wrong-angle neck roll ...
HANG_CROOK_SNAP = 38.0               # ... snaps further in b2 (3 frames)
# cameras: loc, target, lens, sx/sy shift (+sy moves the subject DOWN in frame), roll
CAM_B1 = dict(loc=(2.6, -0.4, 3.2), target=(2.0, 5.3, 5.3), lens=34, sx=0.0, sy=0.0, roll=0.0)
CAM_B1_PUSH = 0.6
# straight-up setups (b2-b4): camera on the face's normal, frame-up = world -Y (so the crook reads as a wrong tilt
# and the face reads upside down: chin at the top, glasses below)
FACE_C = (2.22, 7.33, 6.12)          # creature face centre (measured, pull 0)
FACE_N = (0.03, -0.31, -0.95)        # its facing direction (down, tipped toward Leo)
UP_DIST = 2.7                        # camera distance along FACE_N at b2
UP_LENS = 15.0
UP_SY = 0.11                         # face centre at y ~1120
UP_SX = 0.0
CAM_B3_PUSH = 0.3                    # studs over b3 (slow)
CAM_B4_PUSH = 0.1                    # extra creep in b4 before the boom
BOOM_PUNCH = 1.12                    # focal multiplier after the boom (settles from an overshoot)
PULL_FWD_EXTRA = 0.0                 # b4 drag: extra forward (down) swing of both arms at pull 1
PULL_SIDE = -22.0                    # b4 drag: inward
FILL = 0.25
SH_IN = 0.9                          # hang(): 0.45; more pulls the gripping fists in toward the vent edges
EXPO_B1 = -0.8                       # b1 (ceiling light + cardigan in frame) clips harder
EXPO = -0.3                          # white_snap close-ups clip: trim
S = {}


def _words():
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audio', 'words.json')
    w = json.load(open(p))
    return [x for x in w if x['shot'] == 'S13']


def build():
    S['a'] = sets.apartment('4A')
    S['leo'] = rig.Avatar('leo')
    S['hang'] = rig.Avatar('daniel_hang')
    S['cam'] = C.camera(lens=30)
    W = _words()
    S['line'] = [(x['s'], x['e']) for x in W if x['beat'] == 4]          # the creature's line
    ears = [x for x in W if x['w'].lower().startswith('ear')]
    S['crook_t'] = ears[1]['s'] if len(ears) > 1 else CUE['s13_b2'] + 1.0
    S['opened_t'] = next((x['s'] for x in W if x['w'].lower() == 'opened'), CUE['s13_b3'] + 0.2)
    looks.apply('white_snap', S['a'])


def _q(x):
    return (round(x * 30) - 0.5) / 30         # frame-snapped cue


def _cam_up(push=0.0, lens_k=1.0):
    cam = S['cam']
    n = Vector(FACE_N).normalized()
    up = Vector((0, -1, 0)); up = (up - n * n.dot(up)).normalized()
    x = up.cross(n).normalized()
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = Matrix((x, up, n)).transposed().to_quaternion()
    cam.location = Vector(FACE_C) + n * (UP_DIST - push)
    cam.data.lens = UP_LENS * lens_k
    cam.data.shift_x = UP_SX
    cam.data.shift_y = UP_SY


def _cam(c, push=0.0, lens_k=1.0):
    cam = S['cam']
    loc = Vector(c['loc']); tg = Vector(c['target'])
    loc = loc + (tg - loc).normalized() * push
    C.aim(cam, tuple(loc), tuple(tg), roll=c['roll'], lens=c['lens'] * lens_k)
    cam.data.shift_x = c['sx']
    cam.data.shift_y = c['sy']


def _talk(g):
    """Mouth frame 0..3 for the creature's line: opens on each word, chatters inside it, shut between words."""
    for s, e in S['line']:
        if s <= g < e:
            k = int((g - s) * 30 / 3)               # new mouth shape every 3 frames
            return (2, 3, 1, 3, 2)[k % 5]
    return 0


def _boom_lens(g):
    b = _q(CUE['boom'])
    if g < b:
        return 1.0
    u = (g - b) * 30                                # frames since the boom
    if u < 3:
        return 1.0 + (BOOM_PUNCH + 0.06 - 1.0) * rig.ease(u / 3)
    if u < 8:
        return BOOM_PUNCH + 0.06 * (1 - rig.ease((u - 3) / 5))
    return BOOM_PUNCH


def pose(t):
    g = T0 + t
    a, leo, d, cam = S['a'], S['leo'], S['hang'], S['cam']
    looks.apply('white_snap', a, t=t, exposure=EXPO)
    looks.peephole(False)
    a.set_door(0); a.set_bolt(1.0); a.set_switch(True)
    v = a.L['vent']
    b2, b3, b4 = CUE['s13_b2'], CUE['s13_b3'], CUE['s13_b4']
    boom = _q(CUE['boom'])
    # ---- the thing in the vent (one pose function for every beat) ----
    crook = HANG_CROOK + (HANG_CROOK_SNAP - HANG_CROOK) * rig.ease((g - S['crook_t']) / 0.1)
    pull = 0.0
    if g >= b4:
        pull = 0.85 * rig.ramp(g, b4 + 0.15, boom) + 0.15 * rig.ease((g - boom) / 0.1)
    mouth = None
    if g >= S['opened_t']:
        mouth = min(3, int(1 + (g - S['opened_t']) * 30 / 4))          # the grin parts: 1 -> 2 -> 3
        if g >= S['opened_t'] + 0.6:
            mouth = 2                                                   # held open, still
    if g >= b4:
        mouth = _talk(g) if g < boom else 3
    hp = rig.hang((v[0], v[1]), v[2], drop=HANG_DROP, neck=HANG_NECK, crook=crook, grip=1.0, pull=pull,
                  toward=a.L['under_vent'])
    side0 = hp['arm_r'][1] - 30 * pull                     # undo hang()'s outward spread: drag DOWN, stay in frame
    arm = (hp['arm_r'][0] + PULL_FWD_EXTRA * pull, side0 + PULL_SIDE * pull)
    hp['arm_r'] = arm; hp['arm_l'] = arm
    hp['sh_r'] = (SH_IN, 0, 0); hp['sh_l'] = (-SH_IN, 0, 0)            # shoulders pulled in: fists on the hole edges
    d.pose(dict(hp, face='ear_grin', mouth=mouth, fill=FILL))
    a.set_vent('open', tear=pull)
    # ---- Leo / camera per beat ----
    if g < b2:
        u = rig.ramp(g, CUE['s13_b1'] + 0.15, CUE['s13_b1'] + 1.3)
        leo.pose(dict(rig.look_up(u * 0.65), pos=LEO_POS, yaw=LEO_YAW, face='horrified', look=(0, 1), fill=0.12,
                      blink=0.0))
        _cam(CAM_B1, push=CAM_B1_PUSH * rig.ramp(g, CUE['s13_b1'], b2))
        looks.grade(exposure=EXPO_B1)
    else:
        leo.pose({'hidden': True})
        if g < b3:
            p = 0.0
        elif g < b4:
            p = CAM_B3_PUSH * rig.ramp(g, b3, b4)
        else:
            p = CAM_B3_PUSH + CAM_B4_PUSH * rig.ramp(g, b4, boom)
        _cam_up(push=p, lens_k=_boom_lens(g))
