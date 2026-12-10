"""S08 - THE TAPE (4B, flashlight). Leo by the coffee table, phone beam on the recorder; Daniel's tape plays.
b1 close-up Leo under-lit by the phone (dread -> horrified on tape_hiss) | b2 recorder, red LED pulsing |
b3 low on Leo, eyes flick up to the ceiling on "air" | b4 tight on Leo, horror deepening |
b5 recorder: tape_screech = violent shake + LED strobe, tape_stop = LED dies + one small jolt, dead still."""
import json
import math
import os

from mathutils import Matrix, Vector

from blk import core as C, rig, sets, fx, looks
from blk import props4b as PP
from timing import CUT, CUE

NAME = 'S08'
T0 = CUT['S08'][0]
FRAMES = round((CUT['S08'][1] - T0) * 30)
LOOK = 'flashlight'

_W = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audio', 'words.json')))
_W = _W['words'] if isinstance(_W, dict) else _W


def W(shot, word, k=0):
    """Onset of the k-th occurrence of `word` in `shot` (from audio/words.json)."""
    return [x['s'] for x in _W if x['shot'] == shot and x['w'] == word][k]


# ---------------------------------------------------------------- placements (4B at the origin)
TABLE = (2.0, 2.6, 1.5)
REC_POS = (2.9, 2.7, 2.1)              # recorder body centre on the table (S07 lookdev placement)
REC_YAW = 45                            # deg: speaker face turned toward +X (the b2 camera)
GLASSES_POS = (1.4, 2.5, 1.5)
LEO_POS = (2.5, -0.5, 0.0)
LEO_YAW = 180                           # faces +Y (the table / couch)
BEAM_AT = (2.9, 2.6, 1.9)               # beam lands on the recorder

# ---------------------------------------------------------------- cameras (loc, target, lens) per setup
# sy = camera shift_y (frame units): + moves the subject DOWN in frame (keeps it out of the caption band)
CAM_B1 = dict(loc=(2.1, 6.2, 3.7), target=(2.5, -0.5, 4.6), lens=34, push=0.12, sy=0.07)
CAM_B2 = dict(loc=(6.5, 1.4, 2.95), target=(2.9, 2.7, 2.1), lens=30, push=0.06, sy=0.09)
CAM_B3 = dict(loc=(3.3, 4.6, 2.2), target=(2.5, -0.5, 5.4), lens=26, push=0.06, sy=0.02)
CAM_B4 = dict(loc=(3.0, 3.8, 3.9), target=(2.5, -0.5, 4.6), lens=30, push=0.07, sy=0.08, roll=-9)
CAM_B5 = dict(loc=(4.55, 0.95, 1.95), target=(2.9, 2.7, 2.2), lens=22, push=0.08, sy=0.08)

S = {}


# ---------------------------------------------------------------- helpers
def _u(g, a, b):
    return rig.ease(max(0.0, min(1.0, (g - a) / (b - a))))


def punch(g, g0, amt=0.2):
    """Focal-length multiplier: +amt over 4 frames with a little overshoot, then holds."""
    d = (g - g0) * 30.0
    if d <= 0:
        return 1.0
    if d < 3:
        return 1.0 + amt * 1.2 * d / 3
    if d < 6:
        return 1.0 + amt * (1.2 - 0.2 * (d - 3) / 3)
    return 1.0 + amt


def frame_obj(o, pos, n, up):
    """Place an unparented prop: local -Y (its face) along n, local +Z along up (orthogonalised)."""
    n = Vector(n).normalized()
    y = -n
    z = Vector(up) - y * Vector(up).dot(y)
    z.normalize()
    x = y.cross(z)
    M = Matrix((x, y, z)).transposed().to_4x4()
    M.translation = Vector(pos)
    o.matrix_world = M


def cam_set(r, g, ga, gb, shake=(0, 0), lensk=1.0):
    """Camera recipe with a slow push-in over [ga, gb] (fraction r['push'] of the distance) + optional shake."""
    L, T = Vector(r['loc']), Vector(r['target'])
    u = max(0.0, min(1.0, (g - ga) / max(1e-3, gb - ga)))
    L = L + (T - L) * r.get('push', 0.0) * u
    amp, seed = shake
    if amp:
        s = C.shake(g, amp, 31.0, seed)
        L = L + Vector(s)
        T = T + Vector(s) * 0.4
    C.aim(S['cam'], tuple(L), tuple(T), roll=r.get('roll', 0.0), lens=r['lens'] * lensk)
    S['cam'].data.shift_y = r.get('sy', 0.0)


def build():
    S['a'] = a = sets.apartment('4B')
    S['leo'] = rig.Avatar('leo')
    S['beam'] = fx.PhoneBeam('beam')
    S['cam'] = C.camera(lens=30)
    S['rec'] = PP.recorder('s08_rec')
    S['phone'] = PP.phone('s08_phone', 'flashlight')
    S['glasses'] = PP.glasses_broken('s08_glasses')
    S['rec'].location = REC_POS
    S['rec'].rotation_mode = 'XYZ'
    S['rec'].rotation_euler = (0, 0, math.radians(REC_YAW))
    S['glasses'].location = GLASSES_POS
    S['glasses'].rotation_mode = 'XYZ'
    S['glasses'].rotation_euler = (0, 0, math.radians(-6))
    a.set_door(0)
    a.set_vent('closed')
    looks.apply('flashlight', a)


def _leo(g, face, look=(0, 0), head_pitch=0.0, shake=0.0):
    leo = S['leo']
    p = rig.idle(g, 0.8)
    p.update(rig.flashlight('r', up=-32, out=6))
    p.update(pos=LEO_POS, yaw=LEO_YAW, face=face, look=look, fill=0.22,
             head_pitch=p.get('head_pitch', 0) + head_pitch, arm_l=(4, 6))
    if shake:
        s = C.shake(g, shake, 23.0, 3)
        p['head_yaw'] = s[0] * 40
        p['head_roll'] = s[2] * 30
    leo.pose(p)
    hand = leo.hand('r')
    d = (Vector(BEAM_AT) - hand).normalized()
    up = Vector((0, 0, 1))
    ppos = hand + d * 0.32 + (up - d * up.dot(d)).normalized() * 0.2
    frame_obj(S['phone'], ppos, -d, up)
    PP.set_phone_screen(S['phone'], 'flashlight')
    PP.phone_flashlight(S['phone']).data.energy = 0.0     # the fx beam is the light
    eye = leo.head_pos()
    S['beam'].update(hand, BEAM_AT, k=1.0, face=1.0, push=0.75,
                     face_at=tuple(ppos + (eye - ppos) * 0.35 + Vector((0, 0, -0.2))))


def _led_pulse(g):
    return 0.25 + 0.75 * (0.5 + 0.5 * math.cos((g - CUE['s08_b1']) * 2 * math.pi * 1.25))


def pose(t):
    g = T0 + t
    a, leo, rec = S['a'], S['leo'], S['rec']
    a.set_door(0)
    a.set_vent('closed')
    looks.apply('flashlight', a, t=t)
    looks.peephole(False)
    rec.location = REC_POS
    rec.rotation_euler = (0, 0, math.radians(REC_YAW))
    PP.set_recorder_led(rec, _led_pulse(g))

    if g < CUE['s08_b2']:                                   # b1: under-lit close-up, horror tightens on the hiss
        hiss = g >= CUE['tape_hiss']
        _leo(g, 'horrified' if hiss else 'dread', head_pitch=(-4 if hiss else 0) * _u(g, CUE['tape_hiss'], CUE['tape_hiss'] + 0.12))
        k = punch(g, CUE['tape_hiss'], 0.16)
        cam_set(CAM_B1, g, CUE['s08_b1'], CUE['s08_b2'], lensk=k)
    elif g < CUE['s08_b3']:                                 # b2: the recorder, red light pulsing
        _leo(g, 'horrified')
        cam_set(CAM_B2, g, CUE['s08_b2'], CUE['s08_b3'])
    elif g < CUE['s08_b4']:                                 # b3: eyes flick up on "air (ducts)"
        up = g >= W('S08', 'air')
        _leo(g, 'horrified', look=(0, 1) if up else (0, 0),
             head_pitch=-14 * _u(g, W('S08', 'air'), W('S08', 'air') + 0.12))
        cam_set(CAM_B3, g, CUE['s08_b3'], CUE['s08_b4'])
    elif g < CUE['s08_b5']:                                 # b4: tight, horror deepening (tremble grows)
        _leo(g, 'panic', look=(0, 0.35), shake=0.02 + 0.03 * _u(g, CUE['s08_b4'], CUE['s08_b5']))
        cam_set(CAM_B4, g, CUE['s08_b4'], CUE['s08_b5'])
    else:                                                   # b5: screech -> dead stop
        _leo(g, 'panic')
        gs, gt = CUE['tape_screech'], CUE['tape_stop']
        shake = (0, 0)
        if gs <= g < gt:                                    # harsh screech: violent rattle + LED strobing
            amp = 0.07 * (1.0 - 0.5 * (g - gs) / (gt - gs))
            shake = (amp, 5)
            PP.set_recorder_led(rec, 1.0 if int((g - gs) * 30) % 2 == 0 else 0.15)
            j = C.shake(g, 0.035, 47.0, 9)
            rec.location = (REC_POS[0] + j[0], REC_POS[1], REC_POS[2] + abs(j[2]) * 0.5)
            rec.rotation_euler = (0, math.radians(j[1] * 60), math.radians(REC_YAW + j[0] * 80))
        elif g >= gt:                                       # tape stops dead: LED out + one tiny jolt, then still
            PP.set_recorder_led(rec, 0.0)
            d = (g - gt) * 30
            if d < 4:
                shake = (0.03 * (1 - d / 4), 11)
        k = punch(g, gs, 0.15)
        cam_set(CAM_B5, g, CUE['s08_b5'], CUE['tape_screech'], shake=shake, lensk=k)


def _probe():
    leo = S['leo']
    hd = leo.head_pos()
    face = [hd + Vector((dx, 0, dz)) for dx in (-0.62, 0.62) for dz in (-0.6, 0.6)]
    M = S['rec'].matrix_world
    rec = [M @ Vector((dx, 0, dz)) for dx in (-0.35, 0.35) for dz in (-0.6, 0.6)]
    led = S['rec'].matrix_world @ Vector((0.2, -0.13, 0.45))
    return {'face': face, 'rec': rec, 'led': [led], 'phone': [S['phone'].matrix_world.translation]}
