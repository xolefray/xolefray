"""S11 ABOVE - dark 4A (dark_blue). Leo frozen with the dead phone at his ear; eyes slide up on the breathing;
low angle under the (open, black) vent; he lowers the phone: a dead black rectangle, eyes widen.
Geography cheat: Leo stands under the vent (a.L['under_vent'], facing the door, -Y) for the whole shot."""
import math
import bpy
from mathutils import Matrix, Vector, Quaternion
from blk import core as C, rig, sets, looks
from blk import props4b as PP
from timing import CUT, CUE

NAME = 'S11'
T0 = CUT['S11'][0]
FRAMES = round((CUT['S11'][1] - T0) * 30)
LOOK = 'dark_blue'

LEO_POS = (2.0, 5.3, 0.0)            # = a.L['under_vent']
LEO_YAW = 0.0
# cameras: loc, target, lens, shift_y (+ moves the subject DOWN in frame), roll
CAM_B1 = dict(loc=(-2.6, -4.6, 4.7), target=(2.0, 5.3, 3.9), lens=35, sy=0.06, roll=0.0)      # medium, dead still
CAM_B2 = dict(loc=(-1.0, -1.9, 4.6), target=(2.0, 5.3, 4.4), lens=40, sy=0.06, roll=0.0)    # tighter, slow creep
CAM_B2_PUSH = 0.35                                                                            # studs of creep in b2
CAM_B3 = dict(loc=(2.3, 0.7, 1.4), target=(2.0, 6.0, 6.9), lens=22, sy=0.0, roll=-3.0)      # low angle, vent above
CAM_B3_RISE = 0.25
CAM_B4 = dict(loc=(1.4, -1.6, 3.9), target=(2.0, 5.3, 3.9), lens=32, sy=0.17, roll=0.0)    # phone lowers, eyes widen
EXPO = -0.05
WIDE_AT = 0.62                           # s into b4: eyes snap wide (~"still")
PHONE_EAR_HEAD = (-0.74, -0.3, -0.12)   # phone centre in Leo's head space (right ear = -X, face = -Y)
PHONE_EAR_TILT = 18.0
PHONE_LOW_BODY = (0.05, -1.3, 3.6)    # b4 fist target (Leo body frame): phone up under his eyes
PHONE_LOW_OFF = (0.4, -0.1, 0.3)         # phone centre above the fist (world)
PHONE_TO_CAM = 0.8                       # b4 screen normal: share toward the camera (rest toward his eyes)
S = {}


def build():
    S['a'] = sets.apartment('4A')
    S['leo'] = rig.Avatar('leo')
    S['phone'] = PP.phone('lphone', 'off')
    S['cam'] = C.camera(lens=35)
    looks.apply('dark_blue', S['a'])


def _cam(c, push=0.0, rise=0.0):
    cam = S['cam']
    loc = Vector(c['loc']); tg = Vector(c['target'])
    d = (tg - loc).normalized()
    loc = loc + d * push + Vector((0, 0, rise))
    C.aim(cam, tuple(loc), tuple(tg + Vector((0, 0, rise))), roll=c['roll'], lens=c['lens'])
    cam.data.shift_x = 0.0
    cam.data.shift_y = c['sy']


def _phone_at_ear(leo):
    """Phone pressed to the right ear, in head space (screen toward the head, top tipped back)."""
    bpy.context.view_layer.update()
    return (leo.head.matrix_world @ Matrix.Translation(PHONE_EAR_HEAD) @ Matrix.Rotation(math.radians(90), 4, 'Z')
            @ Matrix.Rotation(math.radians(PHONE_EAR_TILT), 4, 'X'))


def _phone_low(leo):
    """Phone held below the chin, screen turned between Leo's eyes and the b4 camera (cheat so both read)."""
    p = leo.hand('r')
    eye = Vector(leo.head_pos()) + Vector((0, -0.6, 0))
    camp = Vector(CAM_B4['loc'])
    n = ((eye - p).normalized() * (1 - PHONE_TO_CAM) + (camp - p).normalized() * PHONE_TO_CAM).normalized()   # screen normal (local -Y)
    up = Vector((0, 0, 1))
    x = up.cross(n).normalized()          # local +X
    z = n.cross(x).normalized()           # local +Z (long axis)
    yv = -n
    R3 = Matrix((x, yv, z)).transposed()
    return R3


def pose(t):
    g = T0 + t
    a, leo, ph, cam = S['a'], S['leo'], S['phone'], S['cam']
    looks.apply('dark_blue', a, t=t, exposure=EXPO)
    looks.peephole(False)
    a.set_door(0); a.set_bolt(1.0); a.set_switch(False)
    b3, b4 = CUE['s11_b3'], CUE['s11_b4']
    a.set_vent('open')                                 # already open in the dark (black square)
    PP.set_phone_screen(ph, 'off')
    base = dict(pos=LEO_POS, yaw=LEO_YAW, fill=0.22)
    if g < CUE['s11_b2']:                              # b1: dead still, phone at ear
        p = dict(base, **rig.phone_to_ear('r'), face='dread', look=(0, 0), blink=0.0)
        leo.pose(p)
        _cam(CAM_B1)
    elif g < b3:                                       # b2: tighter, eyes slide up on "breathing"
        u = rig.ramp(g, CUE['breathing'] - 0.1, CUE['breathing'] + 0.45)
        p = dict(base, **rig.phone_to_ear('r'), face='dread', look=(0.15 * u, 1.0 * u), blink=0.0)
        p['head_pitch'] = -4 * rig.ramp(g, CUE['breathing'] + 0.1, CUE['breathing'] + 0.5)
        leo.pose(p)
        k = rig.ramp(g, CUE['s11_b2'], b3)
        _cam(CAM_B2, push=CAM_B2_PUSH * k)
    elif g < b4:                                       # b3: low angle, black vent square above his head
        p = dict(base, **rig.phone_to_ear('r'), face='terror_eyes', look=(0, 1), blink=0.0, fill=0.3)
        p['head_pitch'] = -8
        leo.pose(p)
        k = rig.ramp(g, b3, b4)
        _cam(CAM_B3, rise=CAM_B3_RISE * k)
    else:                                              # b4: lowers the phone, dead black screen, eyes widen
        u = rig.ramp(g, b4 + 0.05, b4 + 0.75)
        ear = rig.phone_to_ear('r', 1.0 - u)
        f_front, s_front = rig.arm_aim('r', PHONE_LOW_BODY)
        arm = (ear['arm_r'][0] + (f_front - ear['arm_r'][0]) * u, ear['arm_r'][1] + (s_front - ear['arm_r'][1]) * u)
        wide = g >= CUE['s11_b4'] + WIDE_AT         # eyes widen on "still dead"
        p = dict(base, arm_r=arm, sh_r=ear['sh_r'], head_roll=ear['head_roll'],
                 head_pitch=10 * u, face='panic' if wide else 'dread', look=(0.2, -0.8 * u), blink=0.0)
        leo.pose(p)
        _cam(CAM_B4)
    # phone: unparented; at the ear, then slerp to the low pose
    ph.parent = None
    if g < b4:
        ph.matrix_world = _phone_at_ear(leo)
    else:
        u = rig.ramp(g, b4 + 0.05, b4 + 0.75)
        Me = _phone_at_ear(leo)
        q0 = Me.to_quaternion()
        q1 = _phone_low(leo).to_quaternion()
        q = q0.slerp(q1, u)
        low = Vector(leo.hand('r')) + Vector(PHONE_LOW_OFF)
        pos = Me.to_translation().lerp(low, u)
        ph.matrix_world = Matrix.Translation(pos) @ q.to_matrix().to_4x4()
