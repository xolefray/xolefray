"""S12 THE LIGHT - Leo (back to the wall by the door, staring into the dark room) gropes behind him and slams the
wall switch: the look SNAPS dark_blue -> white_snap on `switch_snap`. Hard cut to the couch: the silver vent grate
resting neatly on the cushions, four tiny screws lined up beside it (`riser` on "couch")."""
import math
from mathutils import Vector
from blk import core as C, rig, sets, looks
from blk import props4b as PP
from timing import CUT, CUE

NAME = 'S12'
T0 = CUT['S12'][0]
FRAMES = round((CUT['S12'][1] - T0) * 30)
LOOK = 'dark_blue'

LEO_POS = (-3.0, -6.6, 0.0)        # back to the south wall, right shoulder by the switch
LEO_YAW = 180.0                      # faces +Y (into the room)
SW_WIND = (0.9, 0.9, 1.9)             # fist target offset from the switch at the top of the wind-up
SW_HIT = (0.06, 0.3, 0.4)            # fist target offset at the impact (fist lands on the upper plate, toggle shows)
SW_REST = (0.3, 0.4, 0.6)            # after the slam: the hand drops off the plate (toggle reads 'on')
# cameras: loc, target, lens, shift_y (+ moves the subject down), roll
CAM_SW = dict(loc=(-2.3, -4.1, 3.6), target=(-1.5, -7.95, 4.25), lens=38, sy=0.06, sx=0.0, roll=0.0)   # switch close
SW_REST_WIDE = (0.15, 0.45, -0.6)   # reaction setup: hand still by the plate, low
SW_SHOULDER = (1.0, 0.7, 1.45)    # close-up only: where the (hidden) right shoulder sits, from the switch
SW_CUT = 0.45                        # s after the snap: cut from the switch to Leo's lit face
CAM_B1 = dict(loc=(-2.15, -1.0, 4.45), target=(-2.5, -7.3, 4.2), lens=28, sy=0.08, sx=0.07, roll=0.0)
CAM_B1_PUSH = 0.5
CAM_B2 = dict(loc=(1.9, 1.4, 6.5), target=(1.95, 7.6, 2.05), lens=26, sy=0.05, roll=0.0)
CAM_B2_PUSH = (0.45, 1.3)             # studs before / after the riser
GRATE_OFF = (0.0, 0.25, 0.08)      # from a.L['couch_seat']
GRATE_YAW = 4.0
SCREWS_OFF = (0.0, -1.35, 0.0)      # row of four along X, neatly in front of the grate
SCREWS_YAW = 0.0
WIND_T = 0.4                         # s before the snap the arm starts its wind-up
EXPO_DARK = -0.05
EXPO_WHITE = -0.2                    # white_snap clips on close-ups: trim
SHAKE = 0.06
S = {}


def build():
    S['a'] = sets.apartment('4A')
    S['leo'] = rig.Avatar('leo')
    S['grate'] = PP.vent_grate('couch_grate')
    S['screws'] = PP.vent_screws('couch_screws')
    S['cam'] = C.camera(lens=30)
    S['leo_parts'] = [o for o in S['leo'].root.children_recursive if o.type == 'MESH']
    looks.apply('dark_blue', S['a'])


def _cam(c, push=0.0, off=(0, 0, 0)):
    cam = S['cam']
    loc = Vector(c['loc']); tg = Vector(c['target'])
    loc = loc + (tg - loc).normalized() * push + Vector(off)
    C.aim(cam, tuple(loc), tuple(tg + Vector(off)), roll=c['roll'], lens=c['lens'])
    cam.data.shift_x = c.get('sx', 0.0)
    cam.data.shift_y = c['sy']


def _only_arm(leo, arm_on):
    """Switch close-up: render only Leo's right arm (his body stands right in front of the plate)."""
    for o in S['leo_parts']:
        keep = arm_on and ('arm_r' in o.name or 'hand_r' in o.name)
        o.hide_render = not keep
    if leo.blob is not None:
        leo.blob.hide_render = True


def _q(x):
    return (round(x * 30) - 0.5) / 30         # frame-snapped cue: its own frame (local) is the first frame >= this


def _v(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def pose(t):
    g = T0 + t
    a, leo, gr, sc, cam = S['a'], S['leo'], S['grate'], S['screws'], S['cam']
    snap = _q(CUE['switch_snap'])                  # first white frame = the cue's frame
    on = g >= snap
    a.set_switch(on)
    looks.apply('white_snap' if on else 'dark_blue', a, t=t, exposure=EXPO_WHITE if on else EXPO_DARK)
    looks.peephole(False)
    a.set_door(0); a.set_bolt(1.0)
    a.set_vent('open')
    cs = a.L['couch_seat']
    gr.rotation_mode = 'XYZ'
    gr.rotation_euler = (math.radians(-90), 0, math.radians(GRATE_YAW))
    gr.location = (cs[0] + GRATE_OFF[0], cs[1] + GRATE_OFF[1], cs[2] + GRATE_OFF[2])
    sc.rotation_mode = 'XYZ'
    sc.rotation_euler = (0, 0, math.radians(SCREWS_YAW))
    sc.location = (cs[0] + SCREWS_OFF[0], cs[1] + SCREWS_OFF[1], cs[2] + SCREWS_OFF[2])
    if g < CUE['s12_b2']:
        C.show(gr, False); C.show(sc, False)
        sw = a.L['switch']
        close = g < snap + SW_CUT
        # hand: hanging -> wind-up (anticipation) -> 3-frame slam on the cue -> rest on the plate
        u_up = rig.ramp(g, snap - WIND_T, snap - 0.15)
        u_hit = rig.ease((g - (snap - 0.1)) / 0.1)
        if g < snap - 0.1:
            tgt = _v((sw[0] + 0.6, sw[1] + 1.8, 2.2), tuple(s + o for s, o in zip(sw, SW_WIND)), u_up)
        elif g < snap:
            tgt = _v(tuple(s + o for s, o in zip(sw, SW_WIND)), tuple(s + o for s, o in zip(sw, SW_HIT)), u_hit)
        elif close:
            k = rig.ramp(g, snap + 0.1, snap + 0.35)
            tgt = _v(tuple(s + o for s, o in zip(sw, SW_HIT)), tuple(s + o for s, o in zip(sw, SW_REST)), k)
        else:
            tgt = tuple(s + o for s, o in zip(sw, SW_REST_WIDE))
        lp = LEO_POS
        if close:      # body hidden in the close-up: re-seat it so the arm slams DOWN onto the plate from upper right
            lp = (sw[0] + SW_SHOULDER[0] - 1.5, sw[1] + SW_SHOULDER[1], sw[2] + SW_SHOULDER[2] - 3.5)
        arm = rig.arm_to(lp, LEO_YAW, 'r', tgt)['arm_r']
        if g < snap - WIND_T:
            arm = (0.0, 4.0)
        elif g < snap - 0.15:
            arm = _v((0.0, 4.0), arm, u_up)
        if on:
            face, look, hp = 'panic', (0.0, 0.25), -4 + 6 * rig.ramp(g, snap, snap + 0.12)
        else:
            face, look, hp = 'dread', (0.0, 0.8), -6.0
        flinch = math.exp(-max(0.0, g - snap) * 9) if on else 0.0
        leo.pose(dict(pos=lp, yaw=LEO_YAW, arm_r=arm, arm_l=(2, 4), face=face, look=look,
                      head_pitch=hp - 8 * flinch, head_roll=-4 * flinch, bend=-3 * flinch,
                      fill=0.08 if on else 0.25, blink=0.0))
        sh = (0, 0, 0)
        if on:
            k = math.exp(-(g - snap) * 10)
            sh = tuple(SHAKE * k * x / 0.05 for x in C.shake(g, 0.05, 40.0, seed=3))
        if close:
            _only_arm(leo, g >= snap - WIND_T)
            _cam(CAM_SW, off=sh)
        else:
            _cam(CAM_B1, push=CAM_B1_PUSH * rig.ramp(g, snap + SW_CUT, CUE['s12_b2']), off=sh)
    else:
        leo.pose({'hidden': True})
        C.show(gr, True); C.show(sc, True)
        r = CUE['riser']
        p = CAM_B2_PUSH[0] * rig.ramp(g, CUE['s12_b2'], r) + CAM_B2_PUSH[1] * ((max(0.0, g - r) / (CUT['S12'][1] - r)) ** 1.6)
        _cam(CAM_B2, push=p)
