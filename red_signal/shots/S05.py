"""S05 - GRAVES & CLAIRE.
 b1 `cab` look: inside the armored cab, eye-level close-up on Graves (scarred milky LEFT eye held big), throttle
    shoved home ON `engine`, slow push onto the eye.
 b2 `flashback` (from `flashback` cue): a small rookie slips on the ice behind the caboose and lands splayed, red
    tail lights flashing, punch on "flashed".
 b3 Claire sprints in, grabs the rookie, shoves him up onto the boarding deck ON `shove`.
 b4 d1 Graves in the doorway yanks the iron lever down ON `lever_clunk`;
    d2 (from "steel") reverse from inside: the steel door slides shut in front of Claire's "o" face ON `door_slam`.
Look switches mid-shot in pose() (world via looks.apply, post grade via scene['post'] read at grade time)."""
import json
import math
import os
import bpy
from mathutils import Vector
from blk import core as C, rig, sets, fx, looks
from blk.sets import TIE_Z
from timing import CUT, CUE

NAME = 'S05'
T0 = CUT[NAME][0]
T1 = CUT[NAME][1]
FRAMES = round((T1 - T0) * 30)
LOOK = 'caboose'         # 'cab' (dim cab, brass) for b1, 'flashback' from s05_b2: both applied in pose()
_W = [w for w in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                             'audio', 'words.json'))) if w['shot'] == NAME]


def W(word, n=0):
    return [w['s'] for w in _W if w['w'].lower() == word.lower()][n]


LOOK_CAB = dict(name='caboose', over=dict(amb_k=0.45, bloom=0.7, vignette=0.55, tint=(1.06, 1.0, 0.9)))
LOOK_FB = dict(name='flashback', over=dict(desat=0.5))

# ---- b1 cab (isolated at CB)
CB = (0.0, -600.0, 0.0)
GRAVES_CAB_YAW = -20.0
THR_BASE = (-1.05, -1.75, 1.45)                  # throttle stand (cab-local), in front of his right shoulder
CAM_CAB = dict(loc=(0.75, -7.6, 4.72), tgt=(-0.12, 0.0, 4.75), lens0=30.0, lens1=33.0)
# ---- b2/b3 exterior flashback (train rear deck at y=0)
TRAIN_Y = 0.0
ROOKIE_RUN0, ROOKIE_FALL = (1.2, -10.8, TIE_Z), (1.2, -5.4, TIE_Z)  # runs +Y to the deck, slips, lands on his back
CAM_B2 = dict(loc=(-1.2, -21.0, 7.0), tgt=(1.0, -5.0, 3.2), lens=30.0)
CLAIRE_RUN0 = (-2.6, 1.4, 3.2)                  # b3: she jumps back off the deck...
CLAIRE_HOP = (-2.2, -1.8, TIE_Z)
CLAIRE_GRAB = (-0.6, -6.6, TIE_Z)                # ...and sprints to the rookie's side
DECK_LAND = (1.6, 2.0, 3.2)
CAM_B3 = dict(loc=(4.0, -22.0, 6.4), tgt=(0.6, -3.6, 4.2), lens=27.0)
SIG = (-6.0, 12.0, 0.0)
# ---- b4 door rig (wall plane at y=RY, interior toward +Y, outside deck toward -Y)
RY = -40.0
DECK_Z = 3.2
OPEN_W, OPEN_Z1 = 2.2, 8.8                       # half width, top of the opening
GRAVES_DOOR = (0.6, RY + 1.5, DECK_Z)
LEVER_PIV = (1.8, RY + 0.35, 7.4)
CAM_D1 = dict(loc=(1.7, RY - 6.6, 7.85), tgt=(1.05, RY + 1.5, 7.8), lens=28.0)
CLAIRE_DOOR = (-0.9, RY - 2.2, DECK_Z)         # screen-right from inside: the door reaches her face last
CLAIRE_BREATH = (-0.9, 0.25, 0.0)                # panting puffs drift sideways, never through the door
CAM_D2 = dict(loc=(0.2, RY + 4.4, 7.7), tgt=(-0.5, RY - 1.6, 8.2), lens=28.0)
S = {}


# ----------------------------------------------------------------------------------------------- sets
def _cab():
    o = C.empty('cab_root', None, CB)
    mb = C.MB()
    steel = C.mat((54, 56, 62), 0.55, metal=0.5)
    steel2 = C.mat((40, 42, 48), 0.6, metal=0.5)
    rv = C.mat((96, 92, 84), 0.4, metal=0.7)
    brass = C.mat((214, 168, 70), 0.3, metal=0.9)
    mb.box((10, 9, 0.3), (0, 0, -0.15), C.mat((46, 40, 36), 0.8))
    mb.box((10, 0.3, 9), (0, 2.6, 4.5), steel)                                 # back wall behind Graves
    for x in (-3.0, -1.0, 1.0, 3.0):
        mb.box((0.1, 0.12, 9), (x, 2.42, 4.5), steel2)
        for z in (1.0, 2.4, 3.8, 5.2, 6.6, 8.0):
            mb.box((0.14, 0.14, 0.14), (x + 0.25, 2.4, z), rv)
    for s in (-1, 1):
        mb.box((0.3, 9, 9), (s * 4.6, 0, 4.5), steel)
    mb.box((10, 9, 0.3), (0, 0, 8.2), steel2)
    mb.box((1.9, 0.2, 1.2), (-2.4, 2.4, 6.6), C.lamp_mat((40, 56, 96), 0.6))   # little night window (snow outside)
    mb.box((2.1, 0.25, 0.14), (-2.4, 2.38, 7.25), steel2)
    mb.box((2.1, 0.25, 0.14), (-2.4, 2.38, 5.95), steel2)
    # gauge cluster on the back wall, screen-right of Graves's head
    S['m_gauge'] = C.lamp_mat((255, 196, 120), 2.2, name='cab_gauge')
    for (x, z, r) in ((2.3, 5.6, 0.45), (3.3, 5.0, 0.32), (2.6, 4.3, 0.3)):
        mb.cyl(r + 0.1, 0.2, (x, 2.4, z), brass, rot=(90, 0, 0), n=16)
        mb.cyl(r, 0.1, (x, 2.28, z), S['m_gauge'], rot=(90, 0, 0), n=16)
    # throttle stand (Graves's right = screen-left), brass handle on a pivot
    mb.box((0.9, 1.4, 2.9), THR_BASE, steel2, bev=0.08)
    mb.box((1.0, 1.5, 0.3), (THR_BASE[0], THR_BASE[1], 3.0), brass, bev=0.05)
    S['cab_shell'] = mb.build('cab_shell', o)
    h = C.MB().box((0.16, 0.16, 1.4), (0, 0, 0.7), brass).box((0.36, 0.36, 0.36), (0, 0, 1.45), brass, bev=0.08)
    S['throttle'] = h.build('cab_throttle', o, (THR_BASE[0], THR_BASE[1], 3.15))
    S['throttle'].rotation_mode = 'XYZ'
    S['cab_key'] = C.light('cab_key', 'POINT', (CB[0] + 2.2, CB[1] - 3.2, 3.6), 260.0, (255, 176, 96), radius=1.0,
                           shadow=False)
    S['cab_rim'] = C.light('cab_rim', 'POINT', (CB[0] - 2.6, CB[1] + 1.6, 7.2), 260.0, (120, 150, 230), radius=1.0,
                           shadow=False)
    S['cab_gl'] = C.light('cab_gauge_l', 'POINT', (CB[0] + 2.6, CB[1] + 1.6, 5.0), 60.0, (255, 190, 110), radius=0.5,
                          shadow=False)
    S['cab_root'] = o


def _door_rig():
    o = C.empty('door_root', None, (0, RY, 0))
    mb = C.MB()
    steel = C.mat((88, 92, 100), 0.45, metal=0.6)
    dark = C.mat((50, 52, 58), 0.6, metal=0.5)
    iron = C.mat((40, 42, 46), 0.5, metal=0.7)
    # outer wall with the doorway (wall plane y=0 local)
    mb.box((9 - OPEN_W, 0.3, 14), (-(OPEN_W + (9 - OPEN_W) / 2), 0, 7), steel, bev=0.05)
    mb.box((9 - OPEN_W, 0.3, 14), ((OPEN_W + (9 - OPEN_W) / 2), 0, 7), steel, bev=0.05)
    mb.box((2 * OPEN_W, 0.3, 14 - OPEN_Z1), (0, 0, OPEN_Z1 + (14 - OPEN_Z1) / 2), steel, bev=0.05)
    mb.box((2 * OPEN_W, 0.3, DECK_Z), (0, 0, DECK_Z / 2), steel)
    for x in (-6.0, -3.6, 3.6, 6.0):
        mb.box((0.12, 0.1, 13), (x, -0.2, 7), dark)
    # interior (toward +Y): floor, ceiling, side walls, back wall; plate seams
    mb.box((9, 10, 0.3), (0, 5, DECK_Z - 0.15), C.mat((92, 66, 44), 0.85))
    mb.box((9, 10, 0.3), (0, 5, 11.3), dark)
    for s in (-1, 1):
        mb.box((0.3, 10, 8.4), (s * 4.5, 5, 7.3), C.mat((78, 74, 68), 0.6, metal=0.4))
    mb.box((9, 0.3, 8.4), (0, 10, 7.3), C.mat((66, 62, 58), 0.6, metal=0.4))
    # outside deck + railing
    mb.box((9, 3.4, 0.4), (0, -1.7, DECK_Z - 0.2), C.mat((50, 50, 56), 0.6, metal=0.5))
    for x in (-4.0, -2.6, 2.6, 4.0):
        mb.box((0.18, 0.18, 3.0), (x, -3.2, DECK_Z + 1.5), iron)
    for s in (-1, 1):
        mb.box((1.4, 0.14, 0.14), (s * 3.3, -3.2, DECK_Z + 2.9), iron)
    # lever bracket on the jamb (inside the opening, Graves's left)
    mb.box((OPEN_W - LEVER_PIV[0] + 0.2, 0.5, 0.6), ((OPEN_W + LEVER_PIV[0]) / 2 + 0.1, LEVER_PIV[1] - RY, LEVER_PIV[2]), iron)
    # red tail lamps on the outer wall
    S['m_tail'] = C.lamp_mat((255, 24, 12), 10.0, name='rig_tail')
    for s in (-1, 1):
        mb.cyl(0.4, 0.3, (s * 3.4, -0.3, 9.6), S['m_tail'], rot=(90, 0, 0), n=12)
    S['rig_shell'] = mb.build('rig_shell', o)
    lv = C.MB().box((0.2, 0.2, 1.7), (0, 0, 0.85), iron).box((0.34, 0.34, 0.5), (0, 0, 1.75),
                                                             C.mat((30, 30, 32), 0.6))
    S['lever'] = lv.build('rig_lever', None, LEVER_PIV)
    S['lever'].rotation_mode = 'XYZ'
    d = C.MB().box((2 * OPEN_W + 0.4, 0.26, OPEN_Z1 - DECK_Z + 0.3), (0, 0, 0), C.mat((104, 108, 116), 0.4, metal=0.7),
                   bev=0.06)
    for zz in (-1.8, 0, 1.8):
        d.box((2 * OPEN_W, 0.1, 0.18), (0, -0.17, zz), C.mat((70, 74, 80), 0.5, metal=0.7))
    S['door'] = d.build('rig_door', None, (0, RY - 0.32, (DECK_Z + OPEN_Z1) / 2))
    S['m_lock'] = C.lamp_mat((255, 30, 20), 0.0, name='rig_lock')
    S['lock'] = C.MB().box((0.7, 0.2, 0.45), (0, 0, 0), S['m_lock'], bev=0.06).build(
        'rig_lock', S['door'], (0.0, 0.2, 1.9))                     # inside face of the door: snaps red on the slam
    S['rig_lamp'] = C.light('rig_lamp', 'POINT', (0.5, RY + 5.0, 10.4), 500.0, (255, 200, 120), radius=0.6,
                            shadow=False)
    S['rig_red'] = C.light('rig_red', 'POINT', (0.0, RY - 3.4, 9.2), 0.0, (255, 30, 20), radius=1.0, shadow=False)
    # Claire's face key = spill from the red tail lamps on the outer wall, just in front of her face (was a cold
    # blue-white light BEHIND her, which left her face grey-white like the mimics' PALE skin; matches S06's red wash).
    # Energy flashes with the tail lamps in _door_common.
    S['rig_face'] = C.light('rig_face', 'POINT', (-2.0, RY - 0.8, 9.4), 300.0, (255, 40, 30), radius=1.0,
                            shadow=False)
    S['rig_root'] = o


def build():
    _post = looks.post

    def post_now(path, params, seed=0):       # grade with the look active for THIS frame (look switches mid-shot)
        return _post(path, bpy.context.scene.get('post', params), seed)
    if getattr(looks.post, '__name__', '') != 'post_now':
        looks.post = post_now
    looks.apply(LOOK_CAB['name'], **LOOK_CAB['over'])
    S['look'] = 'cab'
    S['rail'] = sets.rail_line(-120, 200, seed=7)
    S['train'] = sets.train(y=TRAIN_Y)
    S['sig'] = sets.signal_post(SIG)
    _cab()
    _door_rig()
    # b2/b3 exterior: red taillight wash on Claire / the rookie (flashes with the tail lamps, as in S06) + a soft
    # warm fill so living skin never reads as the grey mimic PALE in the cold flashback grade
    S['ext_red'] = C.light('ext_red', 'POINT', (1.0, -11.0, 7.0), 4000.0, (255, 40, 30), radius=2.0, shadow=False)
    S['ext_fill'] = C.light('ext_fill', 'POINT', (2.5, -13.0, 6.5), 160.0, (255, 196, 160), radius=2.0, shadow=False)
    S['graves'] = rig.Avatar('graves')
    S['rookie'] = rig.Avatar('rookie')
    S['claire'] = rig.Avatar('claire')
    S['br_g'] = fx.Breath('s05_br_g', seed=3, period=1.4)
    S['br_r'] = fx.Breath('s05_br_r', seed=6, period=1.3)
    S['br_c'] = fx.Breath('s05_br_c', seed=9, period=1.45)
    S['snow'] = fx.Snow(center=(0, -4, 7), half=(12, 10, 8), n=1000, size=0.08, seed=51)
    S['snow_d'] = fx.Snow(center=(0, RY - 6, 8), half=(8, 6, 7), n=500, size=0.06, seed=52, name='snow_d')
    S['cam'] = C.camera(lens=40)


def PROBE():
    return {'throttle': S['throttle'], 'lever': S['lever'], 'door': S['door']}


# ----------------------------------------------------------------------------------------------- helpers
def _look(which):
    if S['look'] != which:
        L = LOOK_CAB if which == 'cab' else LOOK_FB
        looks.apply(L['name'], **L['over'])
        S['look'] = which


def punch(g, tc, amt=0.2):
    if g < tc:
        return 1.0
    u = (g - tc) / (4 / 30)
    if u < 1:
        return 1 + amt * rig.ease(u) * 1.15
    return 1 + amt * (1 + 0.15 * max(0.0, 1 - (g - tc - 4 / 30) / 0.2))


def _hit(g, tc, dur=0.3):
    return max(0.0, 1 - (g - tc) / dur) if g >= tc else 0.0


def _flash(g):
    """Red lights flashing ~2.5 Hz (on 60% of the cycle), a hard extra flash on "flashed"."""
    ph = ((g - CUE['flashback']) * 2.5) % 1.0
    k = 1.0 if ph < 0.6 else 0.12
    return min(1.6, k + 0.8 * _hit(g, W('flashed'), 0.35))


def _show_sets(which):
    C.show(S['cab_root'], which == 'cab')
    for k in ('cab_key', 'cab_rim', 'cab_gl'):
        C.show(S[k], which == 'cab')
    C.show(S['rail'].root, which != 'cab')
    C.show(S['train'].root, which in ('b2', 'b3'))
    C.show(S['sig'].root, which in ('b2', 'b3'))
    C.show(S['rig_root'], which in ('d1', 'd2'))
    for k in ('lever', 'door', 'rig_lamp', 'rig_red', 'rig_face'):
        C.show(S[k], which in ('d1', 'd2'))
    for k in ('ext_red', 'ext_fill'):
        C.show(S[k], which in ('b2', 'b3'))
    C.show(S['snow'].cl.o, which in ('b2', 'b3'))
    C.show(S['snow_d'].cl.o, which in ('d1', 'd2'))


def _aim_handle(obj, piv, hand):
    """Rotate a handle (local +Z) about X so it points from its pivot at the hand (pivot + hand world)."""
    dy, dz = hand[1] - piv[1], hand[2] - piv[2]
    obj.rotation_euler = (math.atan2(-dy, dz), 0, 0)


# ----------------------------------------------------------------------------------------------- setups
def _b1(g):
    _look('cab')
    _show_sets('cab')
    te = CUE['engine']
    push = rig.ramp(g, te - 4 / 30, te)                   # throttle shoved home ON the engine cue
    rec = 6 * _hit(g, te, 0.2)
    rumble = rig.ramp(g, te, te + 0.3)
    gp = (CB[0] + 0.3, CB[1], 0.0)
    S['graves'].pose(dict(rig.idle(g, 0.6), pos=gp, yaw=GRAVES_CAB_YAW, face='graves_scar', fill=0.35,
                          arm_r=(68 + 16 * push - rec, 4), arm_l=(4, 4), head_pitch=-2, head_yaw=4, bend=3 * push,
                          blink=0.0))
    bpy.context.view_layer.update()
    hand = S['graves'].hand('r')
    piv = S['throttle'].matrix_world.translation
    _aim_handle(S['throttle'], piv, hand)
    C.set_emit(S['m_gauge'], None, 2.2 + 1.4 * rumble)
    S['br_g'].follow(g, S['graves'], period=1.4, strength=0.55)
    for k in ('rookie', 'claire'):
        S[k].pose({'hidden': True})
    u = rig.ramp(g, T0, CUE['s05_b2'])
    sx, sy, sz = C.shake(g, 0.012 * rumble + 0.04 * _hit(g, te, 0.25), freq=26.0, seed=7)
    lx, ly, lz = CAM_CAB['loc']
    tx, ty, tz = CAM_CAB['tgt']
    C.aim(S['cam'], (CB[0] + lx + sx, CB[1] + ly + sy, lz + sz), (CB[0] + tx, CB[1] + ty, tz),
          lens=rig.lerp(CAM_CAB['lens0'], CAM_CAB['lens1'], u))


def _rookie_b2(g):
    t_slip = W('slipped')
    t_land = W('ice')
    if g < t_slip:
        u = rig.ramp(g, CUE['s05_b2'], t_slip)
        pos = rig.lerp(ROOKIE_RUN0, ROOKIE_FALL, u)
        return dict(rig.sprint(g, 0.8), pos=pos, yaw=180, face='determined', fill=0.4)
    f = rig.ramp(g, t_slip, t_land)
    p = dict(rig.fall(f, forward=False), pos=ROOKIE_FALL, yaw=180, face='panic', fill=0.5)
    p['leg_r'] = (75 * (1 - f) + 20 * f, 22 * f)                      # feet shoot forward off the ice, then splay
    p['leg_l'] = (30 * (1 - f), 22 * f)
    p['arm_r'] = (150 * f, 55 * f)
    p['arm_l'] = (150 * f, 55 * f)
    p['lift'] = 0.5 * f + 0.35 * math.sin(math.pi * f)
    p['head_pitch'] = 25 * f
    return p


def _ext_common(g):
    _look('fb')
    k = _flash(g)
    tr = S['train']
    tr.place(TRAIN_Y)
    tr.set_tail(k)
    tr.set_lock('red')
    tr.set_door(1.0)
    tr.set_headlights(0.0)
    S['sig'].set('red', 0.25 + 0.75 * (k > 0.5), wash=6000.0)
    S['ext_red'].data.energy = 4000.0 * max(0.4, k)     # never fully off: her skin must not drop back to grey
    for kk in ('graves',):
        S[kk].pose({'hidden': True})
    return k


def _b2(g):
    _show_sets('b2')
    _ext_common(g)
    S['rookie'].pose(_rookie_b2(g))
    S['claire'].pose({'hidden': True})
    S['br_r'].follow(g, S['rookie'], period=0.9, strength=1.1)
    S['br_c'].follow(g, S['claire'])
    S['br_g'].follow(g, S['graves'])
    hit = _hit(g, W('ice'), 0.3)
    sx, sy, sz = C.shake(g, 0.03 + 0.12 * hit, freq=18.0, seed=8)
    u = rig.ramp(g, CUE['s05_b2'], CUE['s05_b3'])
    lx, ly, lz = CAM_B2['loc']
    tilt = rig.ramp(g, W('slipped'), W('ice') + 0.1)            # camera tilts down with the fall
    tx, ty, tz = CAM_B2['tgt']
    C.aim(S['cam'], (lx + 0.8 * u + sx, ly + 1.2 * u + sy, lz + sz), (tx, ty, tz + 0.3 - 0.75 * tilt),
          lens=CAM_B2['lens'] * punch(g, W('flashed'), 0.2))
    S['snow'].update(g, cam=S['cam'], near=3.0)


def _b3(g):
    _show_sets('b3')
    _ext_common(g)
    ts = CUE['shove']
    t_arrive = W('back')
    t_grab = ts - 8 / 30
    # Claire: stiff sprint in, plant, grab, SHOVE on the cue, then stands panting, arms out
    if g < t_arrive:
        t_hop = CUE['s05_b3'] + 0.3
        if g < t_hop:                                   # hops off the deck
            u = rig.ramp(g, CUE['s05_b3'] - 0.1, t_hop)
            pos = rig.lerp(CLAIRE_RUN0, CLAIRE_HOP, u)
            pos = (pos[0], pos[1], pos[2] + 1.2 * math.sin(math.pi * u))
            v0, v1, dt = CLAIRE_RUN0, CLAIRE_HOP, t_hop - CUE['s05_b3'] + 0.1
        else:                                           # stiff sprint back to the rookie
            u = rig.ramp(g, t_hop, t_arrive)
            pos = rig.lerp(CLAIRE_HOP, CLAIRE_GRAB, u)
            v0, v1, dt = CLAIRE_HOP, CLAIRE_GRAB, t_arrive - t_hop
        cp = dict(rig.sprint(g), pos=pos, yaw=rig.face_to(CLAIRE_HOP, CLAIRE_GRAB), face='determined', fill=0.5)
        vel = tuple((b - a) / max(0.1, dt) for a, b in zip(v0, v1))
    else:
        a = rig.ramp(g, t_arrive, t_grab)
        sh = rig.ramp(g, ts - 3 / 30, ts)
        yaw = rig.lerp(rig.face_to(CLAIRE_HOP, CLAIRE_GRAB), rig.face_to(CLAIRE_GRAB, DECK_LAND), a)
        arm = 30 + 60 * a + 50 * sh - 12 * _hit(g, ts, 0.2)
        cp = dict(pos=CLAIRE_GRAB, yaw=yaw, face='determined', fill=0.45, arm_r=(arm, 10), arm_l=(arm, 10),
                  bend=30 * a * (1 - sh) - 6 * sh, leg_r=(20 * sh, 0), leg_l=(-15 * sh, 0),
                  head_pitch=10 * a * (1 - sh) - 10 * sh, blink=0.0)
        vel = (0, 0, 0)
    S['claire'].pose(cp)
    # rookie: lying splayed -> hauled up by Claire -> flies onto the deck on the shove, lands sprawled
    t_fly0, t_fly1 = ts, ts + 6 / 30
    if g < t_grab:
        rp = dict(_rookie_b2(W('ice') + 1.0))
    elif g < t_fly0:
        u = rig.ramp(g, t_grab, t_fly0)
        rp = dict(rig.fall(1 - 0.6 * u, forward=False), pos=ROOKIE_FALL, yaw=180, face='panic', fill=0.45, head_pitch=25)
    else:
        u = rig.ramp(g, t_fly0, t_fly1)
        pos = rig.lerp((ROOKIE_FALL[0], ROOKIE_FALL[1], ROOKIE_FALL[2]), DECK_LAND, u)
        land = rig.ramp(g, t_fly1 - 1 / 30, t_fly1 + 3 / 30)
        rp = dict(rig.kneel(land), pos=pos, yaw=rig.lerp(180, 20, land), face='panic', fill=0.45, pitch=25 * (1 - land) + 15 * land,
                  arm_r=(120 - 40 * land, 30), arm_l=(120 - 40 * land, 30))
        rp['lift'] = rp.get('lift', 0) + 1.6 * math.sin(math.pi * u)
    S['rookie'].pose(rp)
    S['br_c'].follow(g, S['claire'], vel=vel, period=0.7, strength=1.2)
    S['br_r'].follow(g, S['rookie'], period=0.9, strength=1.0)
    S['br_g'].follow(g, S['graves'])
    hit = _hit(g, ts, 0.3)
    sx, sy, sz = C.shake(g, 0.03 + 0.14 * hit, freq=18.0, seed=9)
    u = rig.ramp(g, CUE['s05_b3'], CUE['s05_b4'])
    lx, ly, lz = CAM_B3['loc']
    tilt = rig.ramp(g, ts, ts + 8 / 30)                          # camera follows the rookie up onto the deck
    tx, ty, tz = CAM_B3['tgt']
    C.aim(S['cam'], (lx - 0.4 * u + sx, ly + 1.0 * u + sy, lz + sz), (tx, ty, tz - 0.4 + 1.1 * tilt),
          lens=CAM_B3['lens'] * punch(g, ts, 0.1))
    S['snow'].update(g, cam=S['cam'], near=3.0)


def _door_common(g):
    _look('fb')
    k = _flash(g)
    C.set_emit(S['m_tail'], None, 10.0 * k)
    S['rig_red'].data.energy = 900.0 * k
    S['rig_face'].data.energy = 300.0 * max(0.4, k)
    S['rookie'].pose({'hidden': True})
    S['br_r'].follow(g, S['rookie'])
    return k


def _graves_door(g):
    tl = CUE['lever_clunk']
    pull = rig.ramp(g, tl - 4 / 30, tl)                 # yank lands ON the clunk
    rec = 8 * _hit(g, tl, 0.18)
    p = dict(rig.idle(g, 0.5), pos=GRAVES_DOOR, yaw=0, face='graves_scar', fill=0.45,
             arm_l=(165 - 80 * pull + rec, 4), arm_r=(6, 4), head_pitch=-4 + 4 * pull, head_yaw=6,
             bend=-2 + 8 * pull, blink=0.0)
    S['graves'].pose(p)
    bpy.context.view_layer.update()
    _aim_handle(S['lever'], LEVER_PIV, S['graves'].hand('l'))


def _claire_door(g, door_u):
    tdc = CUE['door_slam']
    p = dict(rig.idle(g, 1.2), pos=CLAIRE_DOOR, yaw=180, face='o_mouth', fill=0.55,
             arm_r=(105 - 30 * _hit(g, tdc, 0.4), 12), arm_l=(110 - 30 * _hit(g, tdc, 0.4), 10), bend=8,
             head_pitch=-4, blink=0.0)
    S['claire'].pose(p)


def _claire_breath(g, k):
    mp, _ = S['claire'].mouth()
    S['br_c'].update(g, mp, CLAIRE_BREATH, k=k, period=0.6, strength=0.8)


def _d1(g):
    _show_sets('d1')
    _door_common(g)
    _graves_door(g)
    _claire_door(g, 0.0)
    _claire_breath(g, 1.0)
    C.set_emit(S['m_lock'], None, 0.3)
    S['door'].location = (2 * OPEN_W + 0.6, RY - 0.32, (DECK_Z + OPEN_Z1) / 2)
    S['br_g'].follow(g, S['graves'], period=1.4)
    hit = _hit(g, CUE['lever_clunk'], 0.3)
    sx, sy, sz = C.shake(g, 0.02 + 0.1 * hit, freq=22.0, seed=10)
    C.aim(S['cam'], (CAM_D1['loc'][0] + sx, CAM_D1['loc'][1] + sy, CAM_D1['loc'][2] + sz), CAM_D1['tgt'],
          lens=CAM_D1['lens'] * punch(g, CUE['lever_clunk'], 0.16))
    S['snow_d'].update(g, cam=S['cam'], near=3.0)


def _d2(g):
    _show_sets('d2')
    _door_common(g)
    tdc = CUE['door_slam']
    u = min(1.0, max(0.0, (g - CUE['lever_clunk']) / (tdc - CUE['lever_clunk']))) ** 2.2   # released by the lever, accelerates, slams ON the cue
    bounce = 0.12 * _hit(g, tdc, 0.15)
    C.set_emit(S['m_lock'], None, 14.0 if g >= tdc else 0.3)
    S['door'].location = ((2 * OPEN_W + 0.6) * (1 - u) + bounce, RY - 0.32, (DECK_Z + OPEN_Z1) / 2)
    _graves_door(g)
    S['graves'].pose({'hidden': True})
    _claire_door(g, u)
    S['br_g'].follow(g, S['graves'])
    _claire_breath(g, 0.0 if g >= tdc else 1.0)
    hit = _hit(g, tdc, 0.4)
    sx, sy, sz = C.shake(g, 0.015 + 0.16 * hit, freq=24.0, seed=11)
    C.aim(S['cam'], (CAM_D2['loc'][0] + sx, CAM_D2['loc'][1] + sy, CAM_D2['loc'][2] + sz), CAM_D2['tgt'],
          lens=CAM_D2['lens'] * punch(g, tdc, 0.1))
    S['snow_d'].update(g, cam=S['cam'], near=3.0)


D2_START = CUE['s05_b4'] + 0.62                      # d1 >= 0.6 s (yank lands inside it), then the reverse


def pose(t):
    g = T0 + t
    if g < CUE['s05_b2']:
        _b1(g)
    elif g < CUE['s05_b3']:
        _b2(g)
    elif g < CUE['s05_b4']:
        _b3(g)
    elif g < D2_START:
        _d1(g)
    else:
        _d2(g)
