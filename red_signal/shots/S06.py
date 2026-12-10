"""S06 - GONE. b1 flashback: Claire alone in the red taillight mist as the train pulls away (seen from the
departing deck). b2 present / warm: Maya presses her pink mittens on the frosted ridge-station glass.
Look switches flashback -> station at s06_b2 (pose applies the look; the post grade is read live, see _post)."""
import json
import math
import os
import numpy as np
import bpy
from blk import core as C, rig, sets, fx, looks
from blk.sets import TIE_Z
from timing import CUT, CUE

NAME = 'S06'
T0 = CUT['S06'][0]
FRAMES = round((CUT['S06'][1] - T0) * 30)
LOOK = 'flashback'

_W = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audio', 'words.json')))


def W(word, after):
    """Start time of the first narration word `word` at/after global time `after`."""
    return next(x['s'] for x in _W if x['w'].strip('.,!?"\'—').lower() == word.lower() and x['s'] >= after - 1e-6)


B2 = CUE['s06_b2']
T_PRESS = W('presses', B2)           # Maya's hands slap flat on the glass
T_MITT = W('mittens', B2)            # cut: close on the mittens
T_UNTIL = W('until', B2)             # cut: close on her face (she sees me)

# ---- placements / cameras (director can nudge these)
STATION = (300.0, 0.0, 0.0)
MAYA_X, MAYA_LIFT = 1.5, 0.95       # upper-right pane: clear of the window mullions
CLAIRE_Y = (-2.2, -0.9)              # stagger forward then stop
TRAIN_Y0, TRAIN_V, TRAIN_A = 6.0, 1.2, 2.6   # caboose rear y = y0 + v*u + a*u^2 (u = s since the cut)
CAM_B1 = dict(dx=0.5, dy=2.3, dz=7.4, aim=(0.0, -2.2, 4.35), lens=20.0)
CAM_B2A = dict(loc=(-1.0, -8.4, 4.8), aim=(1.5, 5.35, 5.6), lens=40.0, push=1.2)
CAM_B2B = dict(loc=(0.9, -4.6, 4.9), aim=(1.7, 4.6, 4.95), lens=34.0, push=0.5)
CAM_B2C = dict(loc=(2.4, -1.8, 5.1), aim=(1.5, 5.35, 5.45), lens=42.0, push=0.3)
S = {}


def _post(path, params, seed=0):
    # render.py reads the post grade once before the frame loop; read it live so the mid-shot look switch grades right.
    return _ORIG_POST(path, bpy.context.scene.get('post', params), seed)


_ORIG_POST = looks.post


def _look(name):
    if bpy.context.scene.get('look') != name:
        looks.apply(name)
        for o in bpy.data.objects:      # looks.apply gives the moon a shadow map (~2-3 s/frame); keep them off
            if o.name.startswith('look_') and o.type == 'LIGHT':
                o.data.use_shadow = False


def build():
    looks.post = _post
    _look('flashback')
    S['rail'] = sets.rail_line(-80, 120, density=0.7, seed=6)
    S['train'] = sets.train(TRAIN_Y0, cars=('caboose', 'car'))
    S['claire'] = rig.Avatar('claire')
    S['cbr'] = fx.Breath('claire_br', seed=3, period=1.0)
    S['red'] = C.light('s06_red', 'POINT', (0, 2.0, 5.0), 2600.0, (255, 40, 30), radius=2.0, shadow=False)
    S['snow1'] = fx.Snow(center=(0, -2, 6), half=(10, 9, 7), n=900, size=0.06, seed=61, name='s06_snow1')
    # present: ridge station
    S['st'] = sets.station(STATION)
    for lt in (S['st'].in_light, S['st'].in_fill, *S['st'].out_lamps):   # no shadow maps (render budget)
        lt.data.use_shadow = False
    S['maya'] = rig.Avatar('maya')
    S['mbr'] = fx.Breath('maya_br', seed=8, period=1.4, strength=0.4)
    S['snow2'] = fx.Snow(center=(STATION[0], -3, 5), half=(7, 5, 6), n=320, size=0.035, seed=62, name='s06_snow2')
    S['cam'] = C.camera(lens=30)


def _b1(g):
    _look('flashback')
    u = g - T0
    C.show(S['rail'].root, True); C.show(S['train'].root, True); C.show(S['st'].root, False)
    S['maya'].pose({'hidden': True}); S['mbr'].follow(g, S['maya'])
    S['snow2'].cl.set(np.zeros((S['snow2'].n, 3)), np.zeros(S['snow2'].n))
    yr = TRAIN_Y0 + TRAIN_V * u + TRAIN_A * u * u
    S['train'].place(yr)
    S['train'].set_tail(1.0)
    S['train'].set_door(0.0)
    S['train'].set_lock('red')
    # Claire: two stiff steps after the train, stops, reaches; terrified o-mouth -> crying on "Claire"
    hb = CUE['heartbeat']
    st = rig.ease(rig.ramp(g, T0, CUE['brake_hiss'] + 0.35))
    y = CLAIRE_Y[0] + (CLAIRE_Y[1] - CLAIRE_Y[0]) * st
    p = dict(rig.walk(g, 1.2), pos=(0.0, y, TIE_Z), yaw=180.0, face='o_mouth', fill=0.5)
    stop = rig.ramp(g, CUE['brake_hiss'] + 0.25, CUE['brake_hiss'] + 0.4)
    for k in ('leg_r', 'leg_l'):
        p[k] = (p[k][0] * (1 - stop), 0)
    p['lift'] = p['lift'] * (1 - stop)
    ra = rig.ease(rig.ramp(g, CUE['brake_hiss'] + 0.2, CUE['brake_hiss'] + 0.34))
    ov = 1 + 0.12 * math.sin(min(1.0, rig.ramp(g, CUE['brake_hiss'] + 0.34, CUE['brake_hiss'] + 0.6)) * math.pi)
    p['arm_r'] = (20 + 78 * ra * ov, 8)
    p['arm_l'] = (10 + 40 * ra, 10)
    p['bend'] = 6 * ra
    p['head_pitch'] = -6
    if g >= hb:
        p['face'] = 'crying'
        p['head_pitch'] = -6 - 5 * rig.ease(rig.ramp(g, hb, hb + 0.12))
    p['blink'] = 0.0
    S['claire'].pose(p)
    S['cbr'].follow(g, S['claire'], strength=1.2)
    S['red'].location = (0.0, yr - 2.5, 5.0)
    C.show(S['red'], True)
    S['red'].data.energy = 2600.0
    # camera rides the departing deck; tiny heartbeat pulse on "Claire"
    pulse = 0.06 * math.exp(-max(0.0, g - hb) * 9) * (g >= hb)
    sx, sy, sz = C.shake(g, 0.025, 5.0, 6)
    c = CAM_B1
    C.aim(S['cam'], (c['dx'] + sx, yr + c['dy'] + sy, c['dz'] + sz), c['aim'], lens=c['lens'] * (1 + pulse))
    S['snow1'].update(g, cam=S['cam'], near=3.0)


def _b2(g):
    _look('station')
    C.show(S['rail'].root, False); C.show(S['train'].root, False); C.show(S['st'].root, True)
    S['claire'].pose({'hidden': True}); S['cbr'].follow(g, S['claire'])
    S['snow1'].cl.set(np.zeros((S['snow1'].n, 3)), np.zeros(S['snow1'].n))
    S['red'].data.energy = 0.0
    C.show(S['red'], False)
    ox = STATION[0]
    # Maya: hands slap flat onto the glass on "presses" (snap + overshoot), then hold; smile; looks for me at "until"
    k = rig.ramp(g, T_PRESS - 0.1, T_PRESS + 0.03)
    os_ = 1 + 0.1 * math.sin(rig.ramp(g, T_PRESS + 0.03, T_PRESS + 0.2) * math.pi)
    fwd = 30 + 65 * rig.ease(k) * os_
    p = dict(rig.idle(g), pos=(ox + MAYA_X, 5.35, 1.0 + MAYA_LIFT), yaw=0.0, face='smile', fill=0.35,
             arm_r=(min(fwd, 97), -7), arm_l=(min(fwd, 97), -7), bend=2 * k)
    if g >= T_UNTIL:
        lk = rig.ease(rig.ramp(g, T_UNTIL, T_UNTIL + 0.15))
        p['look'] = (-0.6 * lk, 0.0)
        p['head_yaw'] = -10 * lk
        p['head_roll'] = 6 * lk
        p['lift'] = 0.12 * abs(math.sin((g - T_UNTIL) * 7.0)) * lk      # little excited bounce
    S['maya'].pose(p)
    S['mbr'].follow(g, S['maya'], period=1.4)
    if g < T_MITT:
        c, ts, te = CAM_B2A, B2, T_MITT
    elif g < T_UNTIL:
        c, ts, te = CAM_B2B, T_MITT, T_UNTIL
    else:
        c, ts, te = CAM_B2C, T_UNTIL, CUT['S06'][1]
    u = rig.ramp(g, ts, te)
    lx, ly, lz = c['loc']
    ax, ay, az = c['aim']
    C.aim(S['cam'], (ox + lx, ly + c['push'] * u, lz), (ox + ax, ay, az), lens=c['lens'])
    S['snow2'].update(g, cam=S['cam'], near=2.5)


def pose(t):
    g = T0 + t
    if g < B2:
        _b1(g)
    else:
        _b2(g)


CHECK = [T0, CUE['heartbeat'], B2 - 0.04, B2, T_PRESS + 0.2, T_MITT, T_UNTIL, CUT['S06'][1] - 0.04]


def MEASURE(g):
    if g < B2:
        return [('claire', S['claire'])]
    return [('maya', S['maya']), ('mitt_r', S['maya'].hand('r')), ('mitt_l', S['maya'].hand('l'))]
