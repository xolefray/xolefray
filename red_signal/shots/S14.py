"""S14 - GRAVES.  Bulkhead slides open on `bulkhead`: Graves backlit in the doorway (cap shadow over his eyes,
shotgun); he steps in scanning faces; low angle as he lowers the barrel at Noah ("Anyone else out there?");
Noah crying shakes his head (big white puff); close on Graves's lower face "Good. Then we're clean." (no breath);
the workers, white breath from every mouth. Graves is a mimic here: no breath, no blinks."""
import math
from blk import core as C, rig, looks
from timing import CUT, CUE
import importlib.util
import os

_spec = importlib.util.spec_from_file_location('shot_S13_shared', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'S13.py'))
K = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(K)          # shared caboose staging (cast, seats, lamps, cap shadow, talk)
S = K.S

NAME = 'S14'
T0 = CUT['S14'][0]
FRAMES = round((CUT['S14'][1] - T0) * 30)
LOOK = 'caboose'

B1B = CUE['bulkhead'] + 1.7            # second setup of b1: Graves walks in scanning
SETUPS = [T0, B1B, CUE['s14_b2'], CUE['s14_b3'], CUE['s14_b4'], CUE['s14_b5']]
GR_STAND = (0.0, -5.0, 0.0)            # over Noah, just outside the rear lamp cone (S15 steps into it)
DOOR_Y = 9.75                          # Graves in the bulkhead doorway (backdrop card in front of the dark box)
CAM = {
    '1a': dict(loc=(-1.2, -4.3, 3.8), tgt=(0.0, 8.8, 4.0), lens=30),
    '1b': dict(loc=(1.3, -3.6, 4.7), tgt=(0.0, 4.0, 4.4), lens=24),
    'b2': dict(loc=(-0.6, -8.6, 2.3), tgt=(-0.15, -5.0, 5.3), lens=15),
    'b3': dict(loc=(-2.7, -4.4, 4.3), tgt=(-0.15, -8.15, 3.45), lens=20),
    'b4': dict(loc=(0.55, -7.6, 4.45), tgt=(0.0, -5.0, 4.6), lens=16),
    'b5': dict(loc=(1.7, 3.8, 5.0), tgt=(-3.0, -2.4, 5.0), lens=20),
}


def build():
    looks.apply('caboose')
    K.build_caboose(workers=True, noah=True, graves=True)
    from blk.core import MB
    S['backdrop_m'] = C.lamp_mat((214, 200, 176), 2.4, name='bulk_backdrop')
    S['backdrop'] = MB().box((3.4, 0.05, 5.6), (0, 0, 0), S['backdrop_m']).build('bulk_backdrop', None, (0, 9.47, 2.8))
    S['rim'] = C.light('graves_rim', 'POINT', (0.0, 9.2, 6.2), 0.0, (230, 220, 200), radius=0.6, shadow=False)
    S['cam'] = C.camera(lens=30)


def _cam(key, g, push=0.0, shake=0.0, lens_k=1.0, aim=None):
    c = CAM[key]
    lx, ly, lz = c['loc']
    tx, ty, tz = aim or c['tgt']
    sx, sy, sz = C.shake(g, shake) if shake else (0, 0, 0)
    C.aim(S['cam'], (lx + (tx - lx) * push + sx, ly + (ty - ly) * push + sy, lz + (tz - lz) * push + sz),
          (tx, ty, tz), lens=c['lens'] * lens_k)


def _graves(g, pos, yaw, gun=30.0, face='graves_dead', mouth=None, **kw):
    p = dict(pos=pos, yaw=yaw, arm_r=(gun, 6), arm_l=(gun * 0.7 + 10, -4), face=face, mouth=mouth, blink=0.0,
             fill=0.05)
    p.update(kw)
    S['gr'].pose(p)


def _noah_sit(g, face='panic', **kw):
    x, y, z = K.NOAH_SIT
    b = math.sin(g * 2 * math.pi / 0.9)
    p = dict(rig.sit(), pos=(x, y, z), yaw=180, bend=-8 + 3 * b, head_pitch=-12 + 3 * b, arm_r=(10, 28),
             arm_l=(10, 28), face=face, fill=0.25, blink=rig.blink(g, 2.7, 0.4))
    p.update(kw)
    S['noah'].pose(p)


def pose(t):
    g = T0 + t
    K.lamps(g)
    cab = S['cab']
    cab.set_lock('green')
    K.door(0.0)
    bh = CUE['bulkhead']
    u = rig.ramp(g, bh, bh + 0.45)
    jolt = 0.04 * math.sin((g - bh + 0.15) * 90) if bh - 0.15 <= g < bh else 0.0
    cab.set_bulkhead(u + jolt)
    C.show(S['backdrop'], u > 0.02)
    C.set_emit(S['backdrop_m'], None, 2.4 * u)
    S['rim'].data.energy = 600.0 * u if g < CUE['s14_b2'] else 0.0
    K.cap_shadow(1.0)
    S['smoke'].update(g, (0, 0, -50), k=0.0)
    nb = S['noah_br']
    if g < B1B:                                          # 1a: bulkhead slides open, Graves backlit in the doorway
        _noah_sit(g, 'panic', hidden=True)
        nb.follow(g, S['noah'])
        K.pose_workers(g, show=True, hide=('worker1', 'worker2', 'worker3', 'worker4', 'worker5', 'worker6'))
        step = rig.ramp(g, bh + 0.75, B1B)
        y = rig.lerp(DOOR_Y, 8.2, step)
        wk = rig.mimic_walk(g) if 0 < step < 1 else {}
        _graves(g, (0.0, y, 0.0), 0.0, gun=28, hidden=u < 0.55, fill=0.0, head_pitch=6, **wk)
        _cam('1a', g, push=0.06 * rig.ramp(g, bh, B1B))
    elif g < CUE['s14_b2']:                              # 1b: steps in, scanning the faces
        _noah_sit(g, 'panic', hidden=True)
        nb.follow(g, S['noah'])
        K.pose_workers(g, show=True, hide=('worker1', 'worker2', 'worker3', 'worker4', 'worker5', 'worker6'))
        w = rig.ramp(g, B1B, CUE['s14_b2'])
        y = rig.lerp(7.6, 3.4, w)
        sc = math.sin((g - B1B) * 2.2) * 38
        _graves(g, (0.0, y, 0.0), 0.0, gun=32, head_yaw=sc, head_pitch=4, **rig.mimic_walk(g, 0.8))
        hp = S['gr'].head_pos()
        _cam('1b', g, aim=(hp[0] * 0.5, hp[1], hp[2] + 0.55))
    elif g < CUE['s14_b3']:                              # b2: low angle, he lowers the barrel at Noah
        _noah_sit(g, 'panic', hidden=True)
        nb.follow(g, S['noah'])
        K.pose_workers(g, show=False)
        lo = rig.ramp(g, CUE['s14_b2'], CUE['s14_b2'] + 0.25)
        ov = 6 * math.exp(-max(0.0, g - CUE['s14_b2'] - 0.25) * 12) * (g > CUE['s14_b2'] + 0.25)
        _graves(g, GR_STAND, 0.0, gun=95 - 30 * lo - ov, head_pitch=14 + 6 * lo, bend=6 * lo,
                arm_r=(95 - 30 * lo - ov, -24), arm_l=(70 - 10 * lo, -30),
                mouth=K.talk(g, CUE['s14_b2'], CUE['s14_b3']), fill=0.15)
        _cam('b2', g, push=0.05 * rig.ramp(g, CUE['s14_b2'], CUE['s14_b3']))
    elif g < CUE['s14_b4']:                              # b3: Noah crying, shakes his head, big white puff
        sh = math.sin((g - CUE['s14_b3']) * 2 * math.pi * 2.2) * 24 * rig.ramp(g, CUE['s14_b3'], CUE['s14_b3'] + 0.15)
        sh *= 1 - rig.ramp(g, CUE['s14_b3'] + 0.75, CUE['s14_b3'] + 0.95)
        _noah_sit(g, 'crying', head_yaw=sh, head_pitch=-14, mouth=K.talk(g, CUE['s14_b3'], CUE['s14_b4'], None))
        nb.follow(g, S['noah'], period=0.8, strength=1.45)
        C.show(S['rcone'], False)          # the beam card would hide his breath (puffs sit inside it)
        K.pose_workers(g, show=False)
        _graves(g, GR_STAND, 0.0, gun=62, head_pitch=20, bend=6, hidden=True)   # would block this angle
        _cam('b3', g, push=0.06 * rig.ramp(g, CUE['s14_b3'], CUE['s14_b4']))
    elif g < CUE['s14_b5']:                              # b4: close on his lower face: "Good. Then we're clean."
        _noah_sit(g, 'crying', hidden=True)
        nb.follow(g, S['noah'])
        K.pose_workers(g, show=True)
        sigh = rig.ramp(g, CUE['s14_b4'] + 0.3, CUE['s14_b4'] + 0.6) - rig.ramp(g, CUE['s14_b4'] + 0.7, CUE['s14_b4'] + 1.0)
        _graves(g, GR_STAND, 0.0, gun=40, head_pitch=6 + 3 * sigh, bend=3 + 3 * sigh,
                mouth=K.talk(g, CUE['s14_b4'] + 0.75, CUE['s14_b5']), fill=0.15)
        _cam('b4', g, push=0.04 * rig.ramp(g, CUE['s14_b4'], CUE['s14_b5']))
    else:                                                # b5: the workers, white breath from every mouth
        _noah_sit(g, 'crying', hidden=True)
        nb.follow(g, S['noah'])
        K.pose_workers(g, show=True, strength=1.25)
        _graves(g, GR_STAND, 0.0, hidden=True)
        pan = rig.ramp(g, CUE['s14_b5'], CUT['S14'][1])
        c = CAM['b5']['tgt']
        _cam('b5', g, aim=(c[0], c[1] - 0.9 * pan, c[2]), push=0.05 * pan)


def KEYS(g):
    k = [('head graves', S['gr'].head), ('gun', S['gun'])]
    if CUE['s14_b3'] <= g < CUE['s14_b4']:
        k = [('head noah', S['noah'].head), ('gun', S['gun'])]
    if g >= CUE['s14_b5']:
        k = [('head ' + a.name, a.head) for a, *_ in S['wk']]
    return k
