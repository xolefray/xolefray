"""S08 - SAM'S DAD. b1 rapid mimic portraits on the cues: Old Pete (`portrait1`), the identical Miller twins
(`portrait2`), then Sam's Dad (`dad`) held, cut out to the neon orange vest on "orange". b2 (`static`): close on the
dad, mouth moving stiffly on "Sam". Mimics: no breath, no blinks, dead still, head tilt. Look dusk (red wash)."""
import json
import math
import os
from blk import core as C, rig, sets, fx, looks
from timing import CUT, CUE

NAME = 'S08'
T0 = CUT['S08'][0]
FRAMES = round((CUT['S08'][1] - T0) * 30)
LOOK = 'dusk'

_W = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audio', 'words.json')))


def W(word, after):
    return next(x for x in _W if x['w'].strip('.,!?"\'—').lower() == word.lower() and x['s'] >= after - 1e-6)


P1, P2, DAD, B2 = CUE['portrait1'], CUE['portrait2'], CUE['dad'], CUE['s08_b2']
T_ORANGE = W('orange', DAD)['s']
W_SAM = W('sam', B2)                   # the dad's one word: "Sam,"

GX, GZ = 6.6, 0.12                     # mimics stand on the ballast edge, facing the track (-X)
SPOTS = {'pete': 0.0, 'miller_a': 30.0, 'miller_b': 32.7, 'sams_dad': 60.0}
# cameras: (dist from subject, height, aim z, lens, push studs, y offset)
CAM_P1 = dict(d=11.5, z=4.9, az=4.9, lens=50.0, push=0.6, dy=0.0)
CAM_P2 = dict(d=21.0, z=4.9, az=4.85, lens=50.0, push=0.6, dy=1.45)
CAM_P3 = dict(d=11.8, z=4.9, az=4.9, lens=50.0, push=0.8, dy=0.0)
CAM_P4 = dict(d=13.5, z=3.4, az=4.45, lens=35.0, push=0.5, dy=-0.4)
CAM_B2 = dict(d=11.5, z=4.85, az=4.95, lens=60.0, push=0.5, dy=0.0)
S = {}

def _no_moon_shadow():
    # looks.apply() creates the moon with a shadow map (~2-3 s/frame); the film runs with shadow maps off.
    import bpy as _b
    for o in _b.data.objects:
        if o.name.startswith('look_') and o.type == 'LIGHT':
            o.data.use_shadow = False


def build():
    looks.apply('dusk')
    _no_moon_shadow()
    S['rail'] = sets.rail_line(-30, 100, density=0.9, seed=8)
    S['mim'] = {k: rig.Avatar(k) for k in SPOTS}
    S['red'] = C.light('s08_red', 'POINT', (2, 0, 9), 900.0, (255, 40, 28), radius=2.0, shadow=False)
    S['rim'] = C.light('s08_rim', 'POINT', (10, 0, 8), 1600.0, (255, 50, 36), radius=1.5, shadow=False)
    S['key'] = C.light('s08_key', 'POINT', (0, 0, 7), 500.0, (190, 205, 255), radius=1.0, shadow=False)
    S['snow'] = fx.Snow(center=(3, 0, 6), half=(6, 8, 7), n=700, size=0.04, seed=81, name='s08_snow')
    S['cam'] = C.camera(lens=50)


def _mimic(key, g, face, tilt=0.0, mouth=None, twitch=0.0):
    y = SPOTS[key]
    p = dict(rig.mimic_stand(g), pos=(GX, y, GZ), yaw=-90.0, face=face, fill=0.45, head_roll=tilt + twitch,
             mouth=mouth, blink=0.0)
    S['mim'][key].pose(p)


def _cam(c, y, u, sx=0.0, sz=0.0):
    C.aim(S['cam'], (GX - c['d'] + c['push'] * u + sx, y + c['dy'], c['z'] + sz), (GX, y + c['dy'], c['az']),
          lens=c['lens'])


def pose(t):
    g = T0 + t
    for k in SPOTS:
        S['mim'][k].pose({'hidden': True})
    if g < P2:                                              # Old Pete: blank stare
        _mimic('pete', g, 'blank_stare', tilt=-3)
        y, c, ts, te = SPOTS['pete'], CAM_P1, T0, P2
    elif g < DAD:                                           # the Miller twins: identical, unblinking
        _mimic('miller_a', g, 'unblinking', tilt=4)
        _mimic('miller_b', g, 'unblinking', tilt=4)
        y, c, ts, te = SPOTS['miller_a'], CAM_P2, P2, DAD
    else:
        tilt = 7.0 * rig.ease(rig.ramp(g, DAD + 0.6, DAD + 2.2))  # very slow, wrong head tilt
        mouth, tw = None, 0.0
        if g >= B2:
            s, e = W_SAM['s'], W_SAM['e']
            if s <= g < e:                                  # stiff, quantised mouth (8 fps), no jaw ease
                mouth = (0, 2, 3, 3, 1, 2, 0)[min(6, int((g - s) * 8))]
            k = int(g * 30)
            tw = 3.0 if (B2 <= g < B2 + 0.07) or (k % 23 == 0 and g < e + 0.3) else 0.0   # radio-glitch twitch
        _mimic('sams_dad', g, 'gentle_smile', tilt=tilt, mouth=mouth, twitch=tw)
        y = SPOTS['sams_dad']
        if g < T_ORANGE:
            c, ts, te = CAM_P3, DAD, T_ORANGE
        elif g < B2:
            c, ts, te = CAM_P4, T_ORANGE, B2
        else:
            c, ts, te = CAM_B2, B2, CUT['S08'][1]
    u = rig.ramp(g, ts, te)
    sx = sz = 0.0
    if g >= B2 and g < W_SAM['e']:                           # static: a few frames of jitter
        k = int(g * 30)
        sx, sz = 0.05 * ((k * 37) % 5 - 2) / 2.0, 0.04 * ((k * 53) % 5 - 2) / 2.0
    _cam(c, y, u, sx, sz)
    S['red'].location = (2.0, y - 6.0, 9.0)
    S['key'].location = (GX - 5.0, y - 3.0, 7.0)
    S['rim'].location = (GX + 3.5, y + 2.5, 7.5)       # red signal wash behind: separates the silhouette
    S['snow'].update(g, center=(GX - 3, y, 6), cam=S['cam'], near=3.0)


CHECK = [T0, P2, DAD, T_ORANGE - 0.04, T_ORANGE, B2, CUT['S08'][1] - 0.04]


def MEASURE(g):
    return [(k, a) for k, a in S['mim'].items() if not a.p.get('hidden')] + (
        [('vest', S['mim']['sams_dad'].chest())] if DAD <= g else [])
