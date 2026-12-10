"""S15 - THE TWIST.  Close on Graves's lower face: everyone else puffs white, Graves exhales NOTHING (dead still,
dead silence); a thin curl of GRAY smoke from his left ear; he steps into the rear lamp cone -> tight eye-level
close-up on `sting`: no scar, both eyes black dots; flash cut to Ridge Station (Maya smiling, pink mittens on the
glass, station look); his hand slams DOOR OVERRIDE on `switch_clack`; the bulkhead hisses open behind him on
`door_hiss`; tight close-up, mouth snaps to the ear-to-ear grin on "Hi, Maya". The frame at CUE['freeze'] is held."""
import importlib.util
import math
import os
import bpy
from blk import core as C, rig, sets, fx, looks
from blk.core import MB
from timing import CUT, CUE

_spec = importlib.util.spec_from_file_location('shot_S13_shared', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'S13.py'))
K = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(K)          # shared caboose staging (cast, seats, lamps, cap shadow, talk)
S = K.S

NAME = 'S15'
T0 = CUT['S15'][0]
FRAMES = round((CUT['S15'][1] - T0) * 30)
LOOK = 'caboose'

B3B = CUE['sting']                          # snap to the tight close-up ON "gone"
B4B = CUE['brake_screech'] + 1.3            # station: close on Maya
B5A = CUE['s15_b5'] - 0.25                  # switch close-up (anticipation before the clack)
B5B = CUE['switch_clack'] + 1.05            # Graves turns to us, bulkhead hisses open behind him
B6 = CUE['silence2']                        # dead-still tight close-up in the silence, grin on "Hi"
SETUPS = [T0, CUE['s15_b2'], CUE['s15_b3'], B3B, CUE['s15_b4'], B4B, B5A, B5B, B6]

GR_STAND = (0.0, -5.0, 0.0)                 # same mark as S14 (outside the rear lamp cone)
GR_LIT = (0.0, -5.85, 0.0)                  # half a pace forward, head inside the cone
GR_SWITCH = (2.2, 8.5, 0.0)                 # at the DOOR OVERRIDE switch (faces +X)
GR_FINAL = (0.45, 5.9, 0.0)                 # in front of the bulkhead, facing us
STATION = (0.0, 300.0, 0.0)
MAYA_X = 1.5                                # centre of the right pane (clear of the mullions), on a step                 # Ridge Station set, far from the caboose
CAM = {
    'b1': dict(loc=(-0.55, -7.75, 4.45), tgt=(0.0, -5.0, 4.75), lens=14),
    'b2': dict(loc=(1.45, -7.6, 4.65), tgt=(0.2, -5.0, 4.95), lens=14),
    'b3a': dict(loc=(2.3, -8.7, 4.6), tgt=(0.15, -5.7, 4.6), lens=15),
    'b3b': dict(loc=(0.12, -8.9, 4.62), tgt=(0.0, -5.85, 4.85), lens=15),
    'b4a': dict(loc=(-0.6, -7.0, 4.9), tgt=(1.5, 5.5, 5.0), lens=30),      # station-local
    'b4b': dict(loc=(2.1, 1.3, 5.25), tgt=(1.5, 5.5, 5.45), lens=24),       # station-local
    'b5a': dict(loc=(0.9, 3.9, 4.9), tgt=(3.7, 7.0, 5.25), lens=16),
    'b5b': dict(loc=(0.2, 2.6, 4.7), tgt=(0.4, 5.9, 4.8), lens=16),
    'b6': dict(loc=(0.4, 2.8, 4.62), tgt=(0.45, 5.9, 4.82), lens=13),
}


def build():
    looks.apply('caboose')
    K.build_caboose(workers=True, noah=False, graves=True)
    S['backdrop_m'] = C.lamp_mat((255, 206, 150), 1.4, name='bulk_station_glow')
    S['backdrop'] = MB().box((3.4, 0.05, 5.6), (0, 0, 0), S['backdrop_m']).build('bulk_backdrop', None, (0, 9.47, 2.8))
    S['rim'] = C.light('graves_rim', 'POINT', (0.4, 9.0, 6.0), 0.0, (255, 200, 140), radius=0.8, shadow=False)
    S['key'] = C.light('graves_key', 'POINT', (0.9, 3.0, 6.2), 0.0, (255, 196, 120), radius=0.6, shadow=False)
    sm = S['smoke'].cl.o.active_material.node_tree.nodes['Principled BSDF']   # ear smoke: lighter grey, reads in the dim car
    sm.inputs['Base Color'].default_value = C.lin((168, 170, 178)) + (1,)
    sm.inputs['Emission Color'].default_value = C.lin((168, 170, 178)) + (1,)
    sm.inputs['Emission Strength'].default_value = 0.9
    # DOOR OVERRIDE label that faces into the car (the set's label faces the wall and reads mirrored)
    C.show(bpy.data.objects['override_label'], False)
    lab = C.image_mat(C.pil_to_image(sets._label('DOOR OVERRIDE'), 'override_lbl2'), 'override_lbl2_m', emit=0.6)
    S['label'] = C.textured_quad('override_label2', 1.6, 0.5, lab, None, (3.76, 7.0, 5.5), rot=(0, 0, -90))
    S['steam'] = fx.Smoke('door_steam', n=36, rate=24.0, seed=31, color=(236, 236, 240))
    # Ridge Station (flash cut), far away from the caboose
    st = sets.station(STATION)
    S['st'] = st
    from blk import rig as R
    S['maya'] = R.Avatar('maya')
    S['maya_br'] = fx.Breath('maya_br', seed=5, period=1.5, strength=0.55)
    S['snow'] = fx.Snow(center=(STATION[0], STATION[1] - 6, 6), half=(10, 6, 7), n=700, size=0.06, seed=17,
                        name='station_snow')
    # caboose window frame seen around the station shot (parented to the camera, camera-local, -Z forward)
    S['cam'] = C.camera(lens=22)
    fm = C.mat((22, 22, 26), 0.5, metal=0.4)
    fr = MB()
    fr.box((0.16, 1.6, 0.05), (-0.32, 0, -1.2), fm).box((0.16, 1.6, 0.05), (0.32, 0, -1.2), fm)
    fr.box((0.9, 0.2, 0.05), (0, 0.62, -1.2), fm).box((0.9, 0.2, 0.05), (0, -0.62, -1.2), fm)
    S['wframe'] = fr.build('cab_window_frame', S['cam'])
    S['frost'] = C.textured_quad('cab_window_frost', 0.66, 1.1, sets.frost_mat('cab_win_frost', 9, 0.0, 0.3),
                                 S['cam'], (0, 0, -1.15), rot=(90, 0, 0))


def _look(name):
    sc = bpy.context.scene
    if sc.get('look') != name:                 # rebuild the world only when it changes (output is a function of g)
        looks.apply(name)
        m = bpy.data.objects.get('look_moon')
        if m is not None:
            m.data.use_shadow = False


def _cam(key, g, push=0.0, shake=0.0, lens_k=1.0, aim=None, off=(0, 0, 0)):
    c = CAM[key]
    lx, ly, lz = c['loc']
    tx, ty, tz = aim or c['tgt']
    sx, sy, sz = C.shake(g, shake) if shake else (0, 0, 0)
    ox, oy, oz = off
    C.aim(S['cam'], (lx + (tx - lx) * push + sx + ox, ly + (ty - ly) * push + sy + oy, lz + (tz - lz) * push + sz + oz),
          (tx + ox, ty + oy, tz + oz), lens=c['lens'] * lens_k)


def _punch(g, t0, amt=0.2):
    if g < t0:
        return 0.0
    e = (g - t0) * 30
    return amt * (min(1, e / 3) if e < 3 else 1 + 0.12 * math.exp(-(e - 3) / 3) * math.cos((e - 3) * 0.9))


def _graves(pos, yaw, face='graves_dead', mouth=None, gun=40, **kw):
    p = dict(pos=pos, yaw=yaw, arm_r=(gun, 6), arm_l=(gun * 0.7 + 10, -4), face=face, mouth=mouth, blink=0.0, fill=0.12)
    p.update(kw)
    S['gr'].pose(p)


def _caboose_vis(on):
    C.show(S['cab'].root, on)
    for o in S['rfix']:
        C.show(o, on)


def pose(t):
    g = T0 + t
    gf = round(CUE['freeze'] * 30 - T0 * 30) / 30.0 + T0       # the held frame's time
    g = min(g, gf)                                              # every frame after it repeats it exactly
    station = CUE['s15_b4'] <= g < B5A
    _look('station' if station else 'caboose')
    _caboose_vis(not station)
    C.show(S['st'].root, station)
    C.show(S['wframe'], station and g < B4B)
    C.show(S['frost'], station and g < B4B)
    K.lamps(g)
    cab = S['cab']
    cab.set_lock('green')
    K.door(0.0)
    hiss = CUE['door_hiss']
    u = rig.ramp(g, hiss, hiss + 0.4)
    cab.set_bulkhead(u)
    C.show(S['backdrop'], u > 0.02 and not station)
    C.set_emit(S['backdrop_m'], None, 1.4 * u)
    S['rim'].data.energy = 300.0 * u
    S['key'].data.energy = 0.0
    cab.set_override(rig.ramp(g, CUE['switch_clack'] - 0.03, CUE['switch_clack']) if g >= B5A else 0.0)
    smoke_k = rig.ramp(g, CUE['smoke_hiss'], CUE['smoke_hiss'] + 0.6)
    steam_k = rig.ramp(g, hiss, hiss + 0.15) * (1 - 0.6 * rig.ramp(g, hiss + 1.0, hiss + 2.5))
    S['steam'].update(g, (0.0, 9.0, 5.4), k=steam_k if not station else 0.0, side=(0, -1, 0), up=(0, 0, 1))
    S['maya'].pose(dict(hidden=True))
    S['maya_br'].follow(g, S['maya'])
    S['snow'].cl.o.hide_render = not station
    shrink = 1.0
    if station:
        _station(g)
        return
    if g < CUE['s15_b2']:                                 # b1: lower face, exhale: NOTHING. Dead still.
        ex = rig.ramp(g, CUE['w_none'] + 0.1, CUE['w_none'] + 0.35) - rig.ramp(g, CUE['w_none'] + 0.75, CUE['w_none'] + 0.95)
        _graves(GR_STAND, 0.0, mouth=0.5 + 0.6 * ex, bend=2 + 2 * ex, head_pitch=7 - 1 * ex)
        K.pose_workers(g, show=True, strength=1.6, hide=('worker1', 'worker4'))
        _cam('b1', g)
    elif g < CUE['s15_b3']:                               # b2: hold; gray smoke curls out of his LEFT ear
        _graves(GR_STAND, 0.0, head_pitch=7)
        K.pose_workers(g, show=True, strength=1.25, hide=('worker1', 'worker4'))
        _cam('b2', g, push=0.05 * rig.ramp(g, CUE['s15_b2'], CUE['s15_b3']))
    elif g < B3B:                                         # b3a: steps half a pace forward into the lamp cone
        st = rig.ramp(g, CUE['s15_b3'] + 0.1, CUE['s15_b3'] + 0.55)
        pos = rig.lerp(GR_STAND, GR_LIT, st)
        wk = rig.mimic_walk(g) if 0 < st < 1 else {}
        _graves(pos, 0.0, head_pitch=7 - 7 * st, **wk)
        K.pose_workers(g, show=True, hide=('worker1', 'worker4'))
        shrink = 1.0 - 0.45 * st
        _cam('b3a', g, push=0.05 * st)
    elif g < CUE['s15_b4']:                               # b3b: STING: tight eye-level close-up, scar gone, black eyes
        _graves(GR_LIT, 0.0, head_pitch=0.0)
        K.pose_workers(g, show=False)
        shrink = 0.0
        _cam('b3b', g, push=0.06 * rig.ramp(g, B3B, CUE['s15_b4']), lens_k=1 + _punch(g, B3B, 0.18))
    elif g < B5B:                                         # b5a: the hand SLAMS the DOOR OVERRIDE switch
        clack = CUE['switch_clack']
        up = 1 - rig.ramp(g, clack - 0.14, clack)
        ov = 5 * math.exp(-max(0.0, g - clack) * 14) if g >= clack else 0.0
        _graves(GR_SWITCH, 90.0, arm_r=(125 + 50 * up - ov, 0), arm_l=(10, 4), gun=10, head_yaw=-12, head_pitch=6)
        K.pose_workers(g, show=False)
        shrink = 0.0
        _cam('b5a', g, shake=0.12 * math.exp(-max(0.0, g - clack) * 7) if g >= clack else 0.0,
             lens_k=1 + _punch(g, clack, 0.15))
    elif g < B6:                                          # b5b: he turns to us; the bulkhead hisses open behind him
        tn = rig.ramp(g, B5B, B5B + 0.18)
        _graves(GR_FINAL, 0.0, head_yaw=-25 * (1 - tn), gun=12, arm_l=(6, 3), fill=0.04)
        K.pose_workers(g, show=False)
        shrink = 0.0
        S['key'].data.energy = 45.0
        S['cab'].spot.data.energy *= 0.38          # the centre lamp's spot reaches him here: keep the face from blowing out
        _cam('b5b', g, push=0.07 * rig.ramp(g, B5B, B6), shake=0.03 * rig.ramp(g, hiss, hiss + 0.1) * math.exp(-max(0.0, g - hiss) * 4))
    else:                                                 # b6: dead still in the silence, GRIN on "Hi", boom on "me"
        hi = CUE['w_hi']
        grin = g >= hi
        m = K.talk(g, hi, CUE['freeze'], 1.0) if grin else None
        _graves(GR_FINAL, 0.0, face='mimic_grin' if grin else 'graves_dead', mouth=m, gun=12, arm_l=(6, 3), fill=0.04,
                head_roll=-4 * rig.ramp(g, hi, hi + 0.12), head_pitch=-2 * rig.ramp(g, hi, hi + 0.12))
        K.pose_workers(g, show=False)
        shrink = 0.0
        S['key'].data.energy = 45.0
        S['cab'].spot.data.energy *= 0.38          # the centre lamp's spot reaches him here: keep the face from blowing out
        boom = CUE['boom']
        sh = 0.05 * math.exp(-max(0.0, g - boom) * 9) if g >= boom else 0.0
        _cam('b6', g, lens_k=1 + _punch(g, hi, 0.1) + _punch(g, boom, 0.08), shake=sh)
    K.cap_shadow(shrink)
    S['smoke'].follow(g, S['gr'], 'l', k=1.5 * smoke_k)


def _station(g):
    """b4: flash cut to Ridge Station through the caboose window; the train brakes to a stop on `brake_screech`."""
    st = S['st']
    ox, oy, oz = STATION
    for o in S['wk']:
        o[0].pose(dict(hidden=True))
        o[1].follow(g, o[0])
    S['gr'].pose(dict(hidden=True))
    S['smoke'].update(g, (0, 0, -50), k=0.0)
    gy = st.glass_y
    b = math.sin(g * 2.2)
    S['maya'].pose(dict(pos=(ox + MAYA_X, oy + gy + 0.95, oz + st.floor_in), lift=0.9, yaw=0.0, arm_r=(128, 24), arm_l=(128, 24),
                        face='smile', fill=0.35, head_roll=4 * b, head_pitch=-6, blink=rig.blink(g, 2.9, 0.3),
                        bend=1.5 * b))
    S['maya_br'].follow(g, S['maya'], period=1.5, strength=0.55)
    S['snow'].update(g, cam=S['cam'])
    scr = CUE['brake_screech']
    if g < B4B:
        # decelerating slide along the platform, stopping just after the screech; shudder on the screech
        stop = scr + 0.55
        u = min(1.0, (g - CUE['s15_b4']) / (stop - CUE['s15_b4']))
        x = -7.0 * (1 - u) ** 2
        sh = 0.06 * math.exp(-max(0.0, g - scr) * 3) if g >= scr else 0.0
        _cam('b4a', g, off=(ox + x, oy, oz), shake=sh)
    else:
        _cam('b4b', g, off=(ox, oy, oz), push=0.1 * rig.ramp(g, B4B, B5A))


def KEYS(g):
    if CUE['s15_b4'] <= g < B5A:
        return [('head maya', S['maya'].head), ('glass', S['st'].glass)]
    k = [('head graves', S['gr'].head)]
    if B5A <= g < B5B:
        k = [('switch', S['cab'].parts['switch']), ('label', S['label']), ('hand', bpy.data.objects['graves_m.hand_r'])]
    return k
