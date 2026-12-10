"""S04 - DON'T SPEAK. b1 close on Leo: confusion -> tight-lipped dread, one stiff nod; then he walks rigidly toward the
elevator (the mimic's head tracks him in snaps) / b2 POV from inside the cab: the silver doors start closing on
`elevator_doors`, Daniel motionless in the gap / b3 tighter: the mouth decal toggling open / oval / smile in silence,
eyes unblinking; the doors meet on `elevator_shut`."""
import math
from blk import core as C, rig, sets, looks
from timing import CUT, CUE

NAME = 'S04'
T0 = CUT['S04'][0]
FRAMES = round((CUT['S04'][1] - T0) * 30)
LOOK = 'morning'
S = {}

# ---------------------------------------------------------------- staging constants
LEO_DOOR = (-5.0, 0.3, 0.0)                    # Leo in 4A's doorway facing the hall (yaw 90)
CAM_LEO = dict(loc=(-1.2, -0.6, 4.75), target=(-5.0, 0.45, 4.95), lens=21.5, lens_end=23.5)
WALK_A, WALK_B = (-3.5, -1.2, 0.0), (-1.0, -7.4, 0.0)
CAM_WALK = dict(loc=(0.4, -13.3, 5.0), target=(0.15, -3.0, 4.1), lens=22.0, lens_end=24.0)
DAN_4B = (2.3, -0.1, 0.0)
DAN_GAP = (0.0, -6.5, 0.0)                     # in the hall, centred in the elevator doorway (yaw 0 faces the cab)
CAM_CAB = dict(loc=(0.0, -20.0, 4.75), target=(0.0, -6.5, 4.45), lens=15.5)
CAM_CAB2 = dict(loc=(0.0, -20.0, 4.75), target=(0.0, -6.5, 4.5), lens=19.0, lens_end=20.5)
CAM_TIGHT = dict(loc=(0.0, -20.0, 4.75), target=(0.0, -6.5, 4.45), lens=44.0, lens_end=52.0)


import json as _json
import os as _os
_WORDS = _json.load(open(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'audio',
                                       'words.json')))


def _word(w, after):
    return next(x['s'] for x in _WORDS if x['w'].lower() == w and x['s'] >= after)


def _times():
    """Leo's beats from the narration: dread on 'warning', nod on 'mouth', starts walking on 'and (walked)'."""
    g0 = CUE['s04_b1']
    return _word('warning', g0), _word('mouth', g0), _word('and', g0)


def build():
    S['h'] = sets.hallway()
    S['leo'] = rig.Avatar('leo_pack')
    S['dan'] = rig.Avatar('daniel_mimic')
    S['cam'] = C.camera(lens=25)
    looks.apply('morning', S['h'])
    _darken_steel(STEEL_K)


STEEL_K = 0.42          # the brushed-steel doors read near-white in 'morning' when they fill the frame


def _darken_steel(k):
    """Work-around in this shot only (blk/ untouched): multiply the brushed-steel texture by k."""
    import bpy
    m = bpy.data.materials.get('steel_brushed')
    if m is None or m.node_tree.nodes.get('S04_DARK'):
        return
    nt = m.node_tree
    tex, bsdf = nt.nodes['TEX'], nt.nodes['BSDF']
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.name = 'S04_DARK'
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Fac'].default_value = 1.0
    mix.inputs['Color2'].default_value = (k, k, k * 1.04, 1.0)
    nt.links.new(tex.outputs['Color'], mix.inputs['Color1'])
    nt.links.new(mix.outputs['Color'], bsdf.inputs['Base Color'])


def _aim(r, g, g0, g1, shake=(0, 0, 0)):
    u = rig.ramp(g, g0, g1)
    loc = tuple(a + b for a, b in zip(r['loc'], shake))
    C.aim(S['cam'], loc, r['target'], lens=rig.lerp(r['lens'], r.get('lens_end', r['lens']), u))


def _doors(g):
    """Elevator opening 1 (open) -> 0 (shut ON elevator_shut); starts sliding ON elevator_doors."""
    a, b = CUE['elevator_doors'], CUE['elevator_shut']
    s = max(0.0, min(1.0, (g - a) / (b - a)))
    u = 1.0 - s ** 1.15
    if g >= b:                                          # tiny rebound as the doors meet
        d = g - b
        u = 0.012 * abs(math.sin(d * 22)) * math.exp(-d / 0.1)
    return u


def pose(t):
    g = T0 + t
    h = S['h']
    looks.apply('morning', h, t=g)
    looks.peephole(False)
    h.set_glow(0.0)
    for k in ('4B', 'exit', '4C', '4D'):
        h.set_door(k, 0)
    h.set_door('4A', 1.0)
    h.set_lock(0)
    S['leo'].pose({'hidden': True})
    S['dan'].pose({'hidden': True})
    t_dread, t_nod, t_walk = _times()
    if g < t_walk:
        _b1a(g, t_dread, t_nod)
    elif g < CUE['s04_b2']:
        _b1b(g, t_walk)
    else:
        _b2b3(g)


def _b1a(g, t_dread, t_nod):
    h, leo = S['h'], S['leo']
    h.set_elevator(1.0)
    dread = g >= t_dread
    p = dict(rig.idle(g), pos=LEO_DOOR, yaw=90, face='dread' if dread else 'confused', fill=0.1,
             blink=rig.blink(g, 2.7, 0.5))
    # snap of the realisation: tiny head pull-back on the face flip (3 frames + settle)
    k = rig.ramp(g, t_dread, t_dread + 0.1) * (1 - 0.4 * rig.ramp(g, t_dread + 0.1, t_dread + 0.35))
    p['head_pitch'] = p['head_pitch'] - 5 * k + rig.nod(g, t_nod, 0.5, 15)['head_pitch']
    p['look'] = (0.0, 0.0) if not dread else (-0.15, 0.1)
    leo.pose(p)
    _aim(CAM_LEO, g, CUE['s04_b1'], t_nod + 0.6)


def _b1b(g, t_walk):
    h, leo, dan = S['h'], S['leo'], S['dan']
    h.set_elevator(1.0)
    u = (g - t_walk) / (CUE['s04_b2'] - t_walk)
    pos = rig.lerp(WALK_A, WALK_B, u)
    yaw = rig.face_to(WALK_A, WALK_B)
    leo.pose(dict(rig.stiff_walk(g, 1.1), pos=pos, yaw=yaw, face='dread', fill=0.1, blink=rig.blink(g, 2.7, 0.5),
                  head_pitch=4))
    # the mimic at 4B: dead still, its head tracks Leo in hard 3-frame snaps (quantised every 0.4 s)
    q = t_walk + math.floor((g - t_walk) / 0.4) * 0.4
    target = rig.lerp(WALK_A, WALK_B, (q - t_walk) / (CUE['s04_b2'] - t_walk))
    hy = max(-80.0, min(80.0, rig.face_to(DAN_4B, target) + 90))
    if (g - q) * 30 < 3:                                # the 3-frame snap from the previous held angle
        prev = rig.lerp(WALK_A, WALK_B, max(0.0, q - 0.4 - t_walk) / (CUE['s04_b2'] - t_walk))
        hp = max(-80.0, min(80.0, rig.face_to(DAN_4B, prev) + 90))
        hy = hp + (hy - hp) * min(1.0, (g - q) * 30 / 3)
    dan.pose(dict(rig.mimic_stand(g), pos=DAN_4B, yaw=-90, face='warm_smile', fill=0.0, head_yaw=hy))
    _aim(CAM_WALK, g, t_walk, CUE['s04_b2'])


def _b2b3(g):
    h, dan = S['h'], S['dan']
    h.set_elevator(_doors(g))
    tb3 = CUE['s04_b3']
    if g < tb3:
        face = 'warm_smile'
    elif g < CUE['elevator_shut']:
        face = rig.practice(g - CUE['cello'] + 0.001, rate=7.0) if g >= CUE['cello'] else 'warm_smile'
    else:
        face = 'practice_open'
    dan.pose(dict(rig.mimic_stand(g), pos=DAN_GAP, yaw=0, face=face, fill=0.0))
    shut = CUE['elevator_shut']
    env = math.exp(-(g - shut) / 0.1) if g >= shut else 0.0
    sx, sy, sz = C.shake(g, 0.03 * env, freq=30.0, seed=9)
    punch = CUE['s04_b2'] + 1.95                       # 'I saw him' -> zoom punch (cut within the POV)
    if g < punch:
        _aim(CAM_CAB, g, CUE['s04_b2'], punch)
    elif g < tb3:
        # 4-frame punch with a small overshoot, then a slow creep
        k = (g - punch) * 30
        r = dict(CAM_CAB2)
        if k < 4:
            r['lens'] = rig.lerp(CAM_CAB['lens'], CAM_CAB2['lens'] * 1.04, k / 4)
            r['lens_end'] = r['lens']
        _aim(r, g, punch + 0.15, tb3)
    else:
        _aim(CAM_TIGHT, g, tb3, CUT['S04'][1], shake=(sx, sy, sz))


def probes():
    h = S['h']
    out = {}
    for e, sx in h.parts['el']:
        x = e.location[0] - sx * 1.0
        out['door%+d' % sx] = [(x, -14.2, 1.0), (x, -14.2, 6.0)]
    return out
