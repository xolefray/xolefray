"""S09 - THE VENT (4B, flashlight). b1 over Leo's shoulder: the beam tilts slowly up from the table to the ceiling;
the open duct with the grate dangling by one corner; grate_creak = it drops and swings | b2 inside the duct:
pale handprints trailing toward the shared wall | b3 close on the phone screen: 'flashed' = 1% starts blinking,
low_battery = punch-in on the big red 1%, phone_die = screen AND beam snap off (very dark blue, silhouette)."""
import json
import math
import os

from mathutils import Matrix, Vector

from blk import core as C, rig, sets, fx, looks
from blk import props4b as PP
from timing import CUT, CUE

NAME = 'S09'
T0 = CUT['S09'][0]
FRAMES = round((CUT['S09'][1] - T0) * 30)
LOOK = 'flashlight'

_W = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audio', 'words.json')))
_W = _W['words'] if isinstance(_W, dict) else _W


def W(shot, word, k=0):
    """Onset of the k-th occurrence of `word` in `shot` (from audio/words.json)."""
    return [x['s'] for x in _W if x['shot'] == shot and x['w'] == word][k]


# ---------------------------------------------------------------- placements (4B at the origin)
LEO_POS = (2.5, -0.5, 0.0)              # same spot as S08 (by the coffee table), facing +Y
LEO_YAW = 180
REC_POS = (2.9, 2.7, 2.1)
REC_YAW = 45
GLASSES_POS = (1.4, 2.5, 1.5)
VENT = (2.0, 7.0, 8.6)
BEAM_FROM = (2.4, 9.9, 5.6)             # b1 tilt starts on the taped-over mirror above the couch ...
BEAM_TO = (2.0, 6.9, 8.9)               # ... and ends in the open vent
PHONE_B3 = (3.3, 2.6, 4.3)              # b3: where his right arm points (phone held out at chin height)

# ---------------------------------------------------------------- cameras
# b1: over Leo's right shoulder, tilting with the beam (target lerps from T_A to T_B)
CAM_B1 = dict(loc=(6.7, 4.0, 3.4), t_a=(2.4, 9.2, 5.6), t_b=(2.0, 6.6, 7.9), lens=24, sy=0.13)
CAM_B2 = dict(loc=(2.0, 7.4, 11.15), target=(2.0, 0.0, 8.9), lens=20, push=1.2, sy=0.0)
CAM_B3 = dict(front=0.75, up=0.05, lens=12, sy=0.07)   # POV from just in front of Leo's face

S = {}


def _u(g, a, b):
    return rig.ease(max(0.0, min(1.0, (g - a) / (b - a))))


def punch(g, g0, amt=0.2):
    d = (g - g0) * 30.0
    if d <= 0:
        return 1.0
    if d < 3:
        return 1.0 + amt * 1.2 * d / 3
    if d < 6:
        return 1.0 + amt * (1.2 - 0.2 * (d - 3) / 3)
    return 1.0 + amt


def frame_obj(o, pos, n, up):
    n = Vector(n).normalized()
    y = -n
    z = Vector(up) - y * Vector(up).dot(y)
    z.normalize()
    x = y.cross(z)
    M = Matrix((x, y, z)).transposed().to_4x4()
    M.translation = Vector(pos)
    o.matrix_world = M


def build():
    S['a'] = a = sets.apartment('4B')
    S['leo'] = rig.Avatar('leo')
    S['beam'] = fx.PhoneBeam('beam')
    S['cam'] = C.camera(lens=26)
    S['rec'] = PP.recorder('s09_rec')
    S['phone'] = PP.phone('s09_phone', 'flashlight')
    S['glasses'] = PP.glasses_broken('s09_glasses')
    S['rec'].location = REC_POS
    S['rec'].rotation_mode = 'XYZ'
    S['rec'].rotation_euler = (0, 0, math.radians(REC_YAW))
    PP.set_recorder_led(S['rec'], 0.0)                    # the tape died in S08
    S['glasses'].location = GLASSES_POS
    S['glasses'].rotation_mode = 'XYZ'
    S['glasses'].rotation_euler = (0, 0, math.radians(-6))
    a.set_door(0)
    looks.apply('flashlight', a)


def _grate(g):
    """Dangling grate: still, then on grate_creak it drops a few degrees and swings, settling."""
    a = S['a']
    a.set_vent('dangling')
    piv = a.parts['grate_piv']
    rx, ry, rz = piv.rotation_euler
    gc = CUE['grate_creak']
    if g < gc:
        sw = 1.2 * math.sin((g - T0) * 2.1)
        drop = 0.0
    else:
        d = g - gc
        sw = 9.0 * math.exp(-2.2 * d) * math.sin(d * 2 * math.pi * 1.4) + 1.2 * math.sin((g - T0) * 2.1)
        drop = -6.0 * min(1.0, d * 30 / 3)
    piv.rotation_euler = (rx + math.radians(drop), ry + math.radians(sw * 0.4), rz + math.radians(sw))


def _leo_aim(g, target, face='horrified', look=(0, 1), phone_pt=None):
    """Leo aiming the phone at `target`; phone at the fist (or at phone_pt with the arm pointed at it)."""
    leo = S['leo']
    p = rig.idle(g, 0.6)
    aim_pt = phone_pt if phone_pt is not None else target
    p.update(rig.arm_to(LEO_POS, LEO_YAW, 'r', aim_pt))
    hp = rig.face_to(LEO_POS, target)
    p.update(pos=LEO_POS, yaw=LEO_YAW, face=face, look=look, fill=0.22, arm_l=(4, 6),
             head_pitch=-min(40.0, max(0.0, math.degrees(math.atan2(target[2] - 4.6, math.hypot(target[0] - LEO_POS[0], target[1] - LEO_POS[1]))))) * 0.8)
    leo.pose(p)
    hand = leo.hand('r')
    d = (Vector(target) - hand).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.8 else Vector((0, 1, 0))
    if phone_pt is None:
        ppos = hand + d * 0.3
    else:                               # gripped by its lower edge, sitting just in front of the fist
        uz = (up - d * up.dot(d)).normalized()
        ppos = hand + uz * 0.62 - d * 0.35
    frame_obj(S['phone'], ppos, -d, up)
    PP.phone_flashlight(S['phone']).data.energy = 0.0
    return hand, ppos, d


def pose(t):
    g = T0 + t
    a, leo, beam, cam, ph = S['a'], S['leo'], S['beam'], S['cam'], S['phone']
    a.set_door(0)
    looks.peephole(False)
    cam.data.shift_y = 0.0
    if g < CUE['s09_b2']:                                     # b1: slow tilt up to the dangling grate
        looks.apply('flashlight', a, t=t)
        _grate(g)
        u = _u(g, CUE['s09_b1'] + 0.1, CUE['grate_creak'] - 0.08)
        tgt = Vector(BEAM_FROM).lerp(Vector(BEAM_TO), u)
        hand, ppos, d = _leo_aim(g, tuple(tgt), face='dread' if u < 0.6 else 'horrified', look=(0, 1 if u > 0.3 else 0))
        PP.set_phone_screen(ph, 'flashlight'); PP.phone_flashlight(ph).data.energy = 0.0
        beam.update(hand, tuple(tgt), k=1.0, face=0.5, push=0.75)
        uc = _u(g, CUE['s09_b1'], CUE['grate_creak'] + 0.05)
        ct = Vector(CAM_B1['t_a']).lerp(Vector(CAM_B1['t_b']), uc)
        sh = Vector(C.shake(g, 0.015, 5.0, 2))
        C.aim(cam, tuple(Vector(CAM_B1['loc']) + sh), tuple(ct),
              lens=CAM_B1['lens'] * punch(g, CUE['grate_creak'], 0.18))
        cam.data.shift_y = CAM_B1['sy']
    elif g < CUE['s09_b3']:                                   # b2: inside the duct, handprints toward 4A
        looks.apply('flashlight', a, t=t)
        a.set_vent('open')
        _leo_aim(g, BEAM_TO)
        PP.set_phone_screen(ph, 'flashlight'); PP.phone_flashlight(ph).data.energy = 0.0
        beam.update((2.0, 6.6, 8.2), (2.0, 1.0, 9.5), k=1.0, haze=0)
        u = _u(g, CUE['s09_b2'], CUE['s09_b3'])
        L = Vector(CAM_B2['loc']) + Vector((0, -CAM_B2['push'] * u, 0))
        C.aim(cam, tuple(L), CAM_B2['target'], lens=CAM_B2['lens'])
        cam.data.shift_y = CAM_B2['sy']
    else:                                                     # b3: the phone screen; 1% ... dead
        a.set_vent('dangling')
        _grate(g)
        dead = g >= CUE['phone_die']
        looks.apply('flashlight', a, t=t)
        if dead:
            looks.grade(exposure=-0.5)
        face = 'terror_eyes' if g >= CUE['low_battery'] else 'dread'
        ph_aim = Vector(PHONE_B3)                              # POV: his arm held out, phone screen toward his eyes
        hand, _pp, _d = _leo_aim(g, tuple(ph_aim), face=face, look=(0, 0.5), phone_pt=PHONE_B3)
        hd = S['leo'].head_pos()
        camp = hd + Vector((0, CAM_B3['front'], CAM_B3['up']))   # just in front of his face (Leo faces +Y)
        up = Vector((0, 0, 1))
        dd = (hand - camp).normalized()
        uz = (up - dd * up.dot(dd)).normalized()
        ppos = hand + uz * 1.0 - dd * 0.45                     # above the fist: nothing covers the 1%
        n = (camp - ppos).normalized()
        frame_obj(ph, ppos, n, up)
        d = -n
        aim_at = tuple(ppos + d * 8.0)                         # the beam goes straight on, away from his eyes
        gf, gl = W('S09', 'flashed'), CUE['low_battery']
        if dead:
            st = 'off'
        elif g >= gl:
            st = 'battery1' if ((g - gl) * 30) % 9 < 6 or g >= CUE['phone_die'] - 0.17 else 'off'   # blinking; solid into the death
        elif g >= gf:
            st = 'battery1' if ((g - gf) * 30) % 8 < 4 else 'off'
        else:
            st = 'flashlight'
        PP.set_phone_screen(ph, st); PP.phone_flashlight(ph).data.energy = 0.0
        beam.update(ppos, aim_at, k=0.0 if dead else 1.0, face=0.0, push=0.15)
        k = punch(g, gl, 0.15) * (1.0 + 0.08 * _u(g, CUE['s09_b3'], gl))   # slow creep, then the punch
        sh = (0, 0, 0)
        if dead and (g - CUE['phone_die']) * 30 < 4:
            sh = C.shake(g, 0.02 * (1 - (g - CUE['phone_die']) * 30 / 4), 29.0, 4)
        C.aim(cam, tuple(camp + Vector(sh)), tuple(ppos), lens=CAM_B3['lens'] * k)
        cam.data.shift_y = CAM_B3['sy']


def _probe():
    leo = S['leo']
    hd = leo.head_pos()
    face = [hd + Vector((dx, 0, dz)) for dx in (-0.62, 0.62) for dz in (-0.6, 0.6)]
    v = Vector(VENT)
    vent = [v + Vector((dx, dy, 0)) for dx in (-1.2, 1.2) for dy in (-1.2, 1.2)]
    gr = S['a'].parts['grate_piv'].matrix_world
    grate = [gr @ Vector((x, y, 0)) for x in (0, 2.4) for y in (0, 2.4)]
    M = S['phone'].matrix_world
    phone = [M @ Vector((dx, 0, dz)) for dx in (-0.275, 0.275) for dz in (-0.55, 0.55)]
    hands = [S['a'].w((2.0, 7.0 - 1.5 - i * 1.25, 9.51)) for i in (0, 6)]
    return {'face': face, 'vent': vent, 'grate': grate, 'phone': phone, 'hands': hands}
