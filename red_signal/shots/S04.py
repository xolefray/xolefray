"""S04 - THE TELL. b1 close on Sam exhaling a big white cloud (big puff blooms on "breathes", lingers through "white smoke");
b2 far down the tracks a motionless dark silhouette between the rails, very slow push-in on its face: NO breath.
On `piano` ("run") its head ticks sideways one notch - the only movement (wrong, stiff)."""
import json
import os
from blk import core as C, rig, sets, fx, looks
from blk.sets import TIE_Z
from timing import CUT, CUE

NAME = 'S04'
T0 = CUT[NAME][0]
T1 = CUT[NAME][1]
FRAMES = round((T1 - T0) * 30)
LOOK = 'dusk'            # dusk_red (applied in build)
_W = [w for w in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                             'audio', 'words.json'))) if w['shot'] == NAME]


def W(word, n=0):
    return [w['s'] for w in _W if w['w'].lower() == word.lower()][n]


SAM = (0.0, 0.0, TIE_Z)
SAM_YAW = -14.0
BREATH_DIR = (1.0, -0.25, 0.0)          # exhale drifts screen-right, face stays clear
CAM_A = dict(loc=(-1.6, -8.4, 5.3), tgt=(0.35, 0.0, 5.35), lens=36.0, push=0.6)
SIL = (0.0, 96.0, TIE_Z)
CAM_B = dict(loc=(0.7, 30.0, 5.6), tgt=(0.0, 96.0, 4.9), lens0=92.0, lens1=128.0)
SIG = (5.0, 24.0, 0.0)
S = {}


def build():
    looks.apply('dusk', moon=0.6)
    S['rail'] = sets.rail_line(-40, 300, seed=8)
    S['sig'] = sets.signal_post(SIG)
    S['sam'] = rig.Avatar('sam')
    S['sil'] = rig.Avatar('silhouette')
    S['br'] = fx.Breath('s04_br', seed=0, period=1.4, life=1.8, blobs=8)
    S['rim'] = C.light('s04_rim', 'POINT', (3.5, 4.0, 7.0), 700.0, (255, 40, 28), radius=1.5, shadow=False)
    S['sil_key'] = C.light('s04_sil_rim', 'SPOT', (1.5, 104, 8.5), 4000.0, (170, 190, 240), target=(0, 96, 4.0), spot=30,
                           shadow=False)
    S['snow'] = fx.Snow(center=(0, 2, 6), half=(8, 8, 7), n=700, size=0.06, seed=41)
    S['snow_far'] = fx.Snow(center=(0, 82, 7), half=(8, 22, 8), n=700, size=0.06, seed=42, name='snow_far')
    S['cam'] = C.camera(lens=36)


def PROBE():
    return {}


def punch(g, tc, amt=0.2):
    if g < tc:
        return 1.0
    u = (g - tc) / (4 / 30)
    if u < 1:
        return 1 + amt * rig.ease(u) * 1.15
    return 1 + amt * (1 + 0.15 * max(0.0, 1 - (g - tc - 4 / 30) / 0.2))


def _a(g):
    tb = W('breathes')
    S['sam'].pose(dict(rig.idle(g, 1.4), pos=SAM, yaw=SAM_YAW, face='flat', fill=0.5, head_pitch=-6,
                       head_yaw=20, blink=rig.blink(g, 2.6, 0.9)))
    S['sil'].pose({'hidden': True})
    mp, _ = S['sam'].mouth()
    S['br'].update(g - tb, mp, BREATH_DIR, period=1.4, strength=2.2)
    u = rig.ramp(g, T0, CUE['s04_b2'])
    lx, ly, lz = CAM_A['loc']
    C.aim(S['cam'], (lx + 0.3 * u, ly + CAM_A['push'] * u, lz), CAM_A['tgt'], lens=CAM_A['lens'] * punch(g, tb, 0.1))
    S['snow'].update(g, cam=S['cam'], near=3.0)


def _b(g):
    tick = 1.0 if g >= CUE['piano'] else 0.0
    snap = rig.ramp(g, CUE['piano'], CUE['piano'] + 2 / 30)       # 2-frame jerk, then dead still again
    S['sil'].pose(dict(rig.mimic_stand(g), pos=SIL, yaw=0, face='blank_stare', fill=0.35,
                       head_roll=-14 * snap, head_pitch=4 * tick))
    S['sam'].pose({'hidden': True})
    S['br'].update(0.0, (0, 0, -50), (0, -1, 0), strength=0.0)
    u = rig.ramp(g, CUE['s04_b2'], T1)
    lens = rig.lerp(CAM_B['lens0'], CAM_B['lens1'], u)
    C.aim(S['cam'], CAM_B['loc'], CAM_B['tgt'], lens=lens)
    S['snow_far'].update(g, cam=S['cam'], near=3.0)


def pose(t):
    g = T0 + t
    S['sig'].set('red', 1.0, wash=3000.0)
    a = g < CUE['s04_b2']
    C.show(S['snow'].cl.o, a)
    C.show(S['snow_far'].cl.o, not a)
    C.show(S['sil_key'], not a)
    _a(g) if a else _b(g)
