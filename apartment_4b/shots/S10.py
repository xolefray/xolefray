"""S10 - THE CALL (inside dark 4A, dark_blue). b1 Leo slams the door (door_slam), throws the deadbolt, then the
slide chain lands in its track on `chain`; he looks back over his shoulder | b2 under the vent: dim silhouette
jabbing 911 into the DEAD phone (screen stays black: the battery is dead), jams it to his ear, flinches on `click` |
b3 close-up: panicked open-mouth whisper, mouth synced to the words; dead still from `silence` (S11 picks up)."""
import json
import math
import os

from mathutils import Matrix, Vector

from blk import core as C, rig, sets, fx, looks
from blk import props4b as PP
from timing import CUT, CUE

NAME = 'S10'
T0 = CUT['S10'][0]
FRAMES = round((CUT['S10'][1] - T0) * 30)
LOOK = 'dark_blue'

_W = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audio', 'words.json')))
_W = _W['words'] if isinstance(_W, dict) else _W


def W(shot, word, k=0):
    """Onset of the k-th occurrence of `word` in `shot` (from audio/words.json)."""
    return [x['s'] for x in _W if x['shot'] == shot and x['w'] == word][k]


def WORDS(shot, g0, g1):
    return [(x['s'], x['e']) for x in _W if x['shot'] == shot and g0 <= x['s'] < g1]


# ---------------------------------------------------------------- placements (4A at the origin)
LEO_DOOR = (-4.62, -6.85, 0.0)          # b1: right up against the door, facing it (yaw 0 = -Y)
LEO_VENT = (2.0, 5.3, 0.0)              # b2-b3: under the vent (S11 continuity), facing the door
DOOR_OPEN0 = 0.16                       # door still ajar at the cut; slams shut on door_slam
PUSH_PT = (-5.25, -8.0, 4.3)            # right palm flat on the door
CHAIN_Z = 4.9

# ---------------------------------------------------------------- cameras
CAM_B1 = dict(loc=(0.5, -5.5, 5.4), target=(-3.6, -7.5, 4.5), lens=21, push=0.08, sy=0.05)
CAM_B2 = dict(loc=(-2.6, 0.9, 3.7), target=(2.0, 5.3, 4.2), lens=26, push=0.05, sy=0.06)
CAM_B3 = dict(loc=(2.25, 1.35, 4.15), target=(1.88, 5.3, 4.6), lens=22, push=0.05, sy=0.07)

S = {}


def _u(g, a, b):
    return rig.ease(max(0.0, min(1.0, (g - a) / (b - a))))


def _snap(g, a, frames=4, over=0.12):
    """0 -> 1 over `frames` frames from a, with a small overshoot, then settles to 1."""
    d = (g - a) * 30.0
    if d <= 0:
        return 0.0
    if d < frames:
        return (d / frames) * (1 + over)
    if d < frames + 3:
        return 1 + over * (1 - (d - frames) / 3)
    return 1.0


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


def cam_set(r, g, ga, gb, shake=(0, 0), lensk=1.0):
    L, T = Vector(r['loc']), Vector(r['target'])
    u = max(0.0, min(1.0, (g - ga) / max(1e-3, gb - ga)))
    L = L + (T - L) * r.get('push', 0.0) * u
    amp, seed = shake
    if amp:
        s = Vector(C.shake(g, amp, 31.0, seed))
        L, T = L + s, T + s * 0.4
    C.aim(S['cam'], tuple(L), tuple(T), roll=r.get('roll', 0.0), lens=r['lens'] * lensk)
    S['cam'].data.shift_y = r.get('sy', 0.0)


def build():
    S['a'] = a = sets.apartment('4A')
    S['leo'] = rig.Avatar('leo')
    S['cam'] = C.camera(lens=26)
    S['phone'] = PP.phone('s10_phone', 'off')
    PP.phone_flashlight(S['phone']).data.energy = 0.0
    # slide chain: anchored on the frame (chain_track), knob drops into the track on the door (chain_plate)
    cp, ct = Vector(a.L['chain_plate']), Vector(a.L['chain_track'])
    mid = (cp + ct) / 2
    D = a.parts['door']
    a.set_door(0)
    import bpy
    bpy.context.view_layer.update()
    S['chain'] = {}
    for k, cl in (('open', 0.0), ('shut', 1.0)):
        o = PP.slide_chain('s10_chain_' + k, closed=cl)
        o.location = (mid.x, -7.92, CHAIN_Z)
        o.rotation_mode = 'XYZ'
        o.rotation_euler = (0, 0, math.pi)            # face into the room; anchor end on the frame side
        bpy.context.view_layer.update()
        mw = o.matrix_world.copy()
        o.parent = D.piv
        o.matrix_parent_inverse = D.piv.matrix_world.inverted()
        o.matrix_world = mw
        S['chain'][k] = o
    a.set_vent('open')
    looks.apply('dark_blue', a)


def _phone_at_ear(leo, u):
    """Phone placement: u 0 = held in front (screen to his face), 1 = jammed against the right ear."""
    M = leo.hand_matrix('r')
    hand = M.translation
    head = leo.head_pos()
    fwd = Vector((0, -1, 0))                     # Leo faces -Y here
    if u < 0.5:
        n = (head - hand).normalized()           # screen faces his eyes
        pos = hand + Vector((0, 0, 0.55)) + n * 0.15
        up = Vector((0, 0, 1))
    else:
        ear = leo.ear('r')
        side = (ear - head).normalized()
        n = side                                 # screen against the ear: face points outward... (back to the camera side)
        pos = ear + side * 0.12 + Vector((0, 0, -0.1)) + fwd * 0.1
        up = Vector((0, 0, 1)) + fwd * 0.4
    frame_obj(S['phone'], pos, n, up)
    PP.set_phone_screen(S['phone'], 'off')       # DEAD - never lights in this shot
    PP.phone_flashlight(S['phone']).data.energy = 0.0


def _b1(g):
    a, leo = S['a'], S['leo']
    gs, gc = CUE['door_slam'], CUE['chain']
    # door: ajar -> SLAM on the cue, then a rattle that dies out
    if g < gs:
        op = DOOR_OPEN0 * (1 - _u(g, CUE['s10_b1'], gs))
        rat = 0.0
    else:
        op = 0.0
        d = g - gs
        rat = 0.05 * math.exp(-9 * d) * math.cos(d * 2 * math.pi * 9)
    a.set_door(op, rat)
    a.set_bolt(_u(g, gs + 0.13, gs + 0.25))
    shut = g >= gc
    C.show(S['chain']['shut'], shut)
    C.show(S['chain']['open'], not shut)
    # Leo: shoulder into the door, palm flat; left hand snaps to the bolt, then to the chain knob
    p = dict(pos=LEO_DOOR, yaw=0, face='panic', fill=0.25, blink=rig.blink(g - T0, 2.7))
    lean = 14 * (1 - _u(g, gs, gs + 0.2)) + 6
    breath = math.sin((g - T0) * 2 * math.pi * 1.6)
    p['bend'] = lean + 1.8 * breath * _u(g, gc, gc + 0.3)
    p.update(rig.arm_to(LEO_DOOR, 0, 'r', PUSH_PT))
    bolt = Vector(a.L['deadbolt'])
    knob = Vector((a.L['chain_plate'][0] + 0.18, a.L['chain_plate'][1] + 0.1, CHAIN_Z))
    door_pt = Vector((-3.6, -8.0, 4.0))
    u1 = min(1.0, _snap(g, gs + 0.03, 3))
    u2 = min(1.0, _snap(g, gc - 0.11, 3))
    tgt = door_pt.lerp(bolt, u1).lerp(knob, u2)
    p.update(rig.arm_to(LEO_DOOR, 0, 'l', tuple(tgt)))
    # after the chain: catches his breath, then snaps a look back over his shoulder into the dark room
    gr = W('S10', 'raised')
    look_back = _snap(g, gr, 4)
    p['head_yaw'] = 62 * look_back                 # over his LEFT shoulder, toward the camera
    p['head_pitch'] = 4 + 2 * breath
    if look_back > 0.5:
        p['face'] = 'terror_eyes'
        p['look'] = (0.8, 0)
    leo.pose(p)
    C.show(S['phone'], False)
    cam_set(CAM_B1, g, CUE['s10_b1'], CUE['s10_b2'], lensk=punch(g, gc, 0.12),
            shake=(0.06 * math.exp(-10 * max(0.0, g - gs)) if g >= gs else 0.0, 3))


def _b2(g):
    a, leo = S['a'], S['leo']
    a.set_door(0); a.set_bolt(1.0)
    C.show(S['chain']['shut'], True); C.show(S['chain']['open'], False)
    looks.grade(exposure=-0.8)                         # dimmer: he is a silhouette here
    p = dict(pos=LEO_VENT, yaw=0, face='panic', fill=0.06, blink=rig.blink(g - T0, 2.9))
    p['bend'] = 3 + 1.5 * math.sin((g - T0) * 2 * math.pi * 1.4)
    g911 = W('S10', '911')
    g_ear = W('S10', 'and') - 0.12                     # right after "911": jam it to the ear
    u = _snap(g, g_ear, 4, 0.15)
    if u <= 0:
        # phone held low in front of the chest; left forefinger jabs 9-1-1 (three hits)
        p['arm_r'] = (68, -22)
        jab = 0.0
        if g >= W('S10', 'punched'):
            ph = ((g - W('S10', 'punched')) / max(0.2, (g911 + 0.75 - W('S10', 'punched')) / 3.0)) % 1.0
            jab = max(0.0, 1 - abs(ph - 0.5) * 4)
        p['arm_l'] = (58 + 12 * jab, -30 - 6 * jab)
        p['head_pitch'] = 18
        p['look'] = (0, -0.6)
    else:
        e = rig.phone_to_ear('r', min(1.0, u))
        p.update(e)
        f0 = 68 + (e['arm_r'][0] - 68) * u
        s0 = -22 + (e['arm_r'][1] + 22) * u
        p['arm_r'] = (f0, s0)
        p['arm_l'] = (6, 4)
        p['head_pitch'] = 18 * (1 - min(1.0, u))
    gk = CUE['click']
    if g >= gk:                                        # sharp click: flinch, eyes wide
        k = _snap(g, gk, 2, 0.0) * math.exp(-4 * (g - gk))
        p['head_roll'] = p.get('head_roll', 0) + 9 * k
        p['bend'] = p['bend'] - 5 * k
        p['face'] = 'terror_eyes'
        p['look'] = (0.3, 0.4)
    leo.pose(p)
    C.show(S['phone'], True)
    _phone_at_ear(leo, min(1.0, max(0.0, u)))
    cam_set(CAM_B2, g, CUE['s10_b2'], CUE['s10_b3'], lensk=punch(g, gk, 0.15))


def _mouth(g):
    """Frantic whisper: talk frames inside each word, closed between words; none after 'hurry'."""
    for s, e in WORDS('S10', CUE['s10_b3'] - 0.2, CUE['silence']):
        if s <= g < e:
            ph = (g - s) / max(0.08, e - s)
            return int(round(1 + 2 * abs(math.sin(ph * math.pi * max(1, round((e - s) / 0.16))))))
    return 0


def _b3(g):
    a, leo = S['a'], S['leo']
    a.set_door(0); a.set_bolt(1.0)
    C.show(S['chain']['shut'], True); C.show(S['chain']['open'], False)
    still = g >= CUE['silence']
    gq = W('S10', 'something')
    p = dict(pos=LEO_VENT, yaw=0, fill=0.2)
    p.update(rig.phone_to_ear('r', 1.0))
    p['face'] = 'panic_open'
    m = _mouth(g)
    p['mouth'] = m if m else None
    if not m:
        p['face'] = 'terror_eyes'                      # mouth shut tight between words / after "hurry"
    if not still:
        p['blink'] = rig.blink(g - T0 + 1.1, 2.6)
        tr = C.shake(g, 1.0, 17.0, 6)
        p['head_yaw'] = 2.5 * tr[0]
        p['head_pitch'] = -2 + 2 * tr[2]
        p['bend'] = 2 * math.sin((g - T0) * 2 * math.pi * 1.7)
    else:                                              # S11 "Nobody answered.": frozen, eyes wide
        p['face'] = 'terror_eyes'
    p['look'] = (0.15, 0.1) if g < gq else (0.4, 0.5)  # eyes dart up-side toward the ceiling on "something"
    leo.pose(p)
    C.show(S['phone'], True)
    _phone_at_ear(leo, 1.0)
    cam_set(CAM_B3, g, CUE['s10_b3'], CUE['silence'], lensk=punch(g, gq, 0.15),
            shake=(0.0 if still else 0.012, 8))


def pose(t):
    g = T0 + t
    a = S['a']
    looks.apply('dark_blue', a, t=t)
    looks.peephole(False)
    a.set_vent('open')
    if g < CUE['s10_b2']:
        _b1(g)
    elif g < CUE['s10_b3']:
        _b2(g)
    else:
        _b3(g)


def _probe():
    leo = S['leo']
    hd = leo.head_pos()
    face = [hd + Vector((dx, 0, dz)) for dx in (-0.62, 0.62) for dz in (-0.6, 0.6)]
    a = S['a']
    return {'face': face, 'bolt': [a.L['deadbolt']], 'chain': [a.L['chain_plate'], a.L['chain_track']],
            'phone': [S['phone'].matrix_world.translation], 'lhand': [leo.hand('l')], 'rhand': [leo.hand('r')]}
