"""S13 - SAFE?  Noah scrambles into the caboose and slams the door; lock light red -> GREEN; wide of the warm car:
Noah slumped at the door, six workers on the benches, white breath from every mouth.
Also holds the shared caboose staging (cast, seats, rear lamp, cap shadow, talk) used by S14 and S15."""
import json
import math
import os
import numpy as np
from blk import core as C, rig, sets, fx, looks, cast
from blk import faces as FA
from blk.core import MB
from timing import CUT, CUE

NAME = 'S13'
T0 = CUT['S13'][0]
FRAMES = round((CUT['S13'][1] - T0) * 30)
LOOK = 'caboose'
S = {}

# ----------------------------------------------------------------------------- shared caboose staging
FA._SPEC.setdefault('graves_dead', ('black_dot', None, 'line'))      # black dots, no scar, flat mouth
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDS = json.load(open(os.path.join(_ROOT, 'audio', 'words.json')))

REAR_LAMP = (0.0, -6.6, 6.7)            # second hanging lamp over the rear door area (Noah's corner)
NOAH_SIT = (0.25, -8.05, -1.45)         # sat on the floor, back against the rear door
DOOR_OPEN_X = -2.9                      # rear door slab x when open (closed = 0)
SEATS = [('worker1', -3.0, -5.0, 90, 0.2), ('worker2', -3.0, -2.5, 90, 0.9), ('worker3', -3.0, 0.0, 90, 0.5),
         ('worker4', 3.0, -3.8, -90, 1.2), ('worker5', 3.0, -1.3, -90, 0.1), ('worker6', 3.0, 1.2, -90, 0.7)]
SEAT_Z = 1.9 - 1.5


def talk(g, g0, g1, closed=0.0):
    """Mouth talk frame from words.json for words that start in [g0, g1): opens/closes per word."""
    for w in WORDS:
        if g0 <= w['s'] < g1 and w['s'] <= g < w['e']:
            u = (g - w['s']) / max(0.06, w['e'] - w['s'])
            return 0.5 + 2.0 * math.sin(math.pi * min(1.0, u))
    return closed


def build_caboose(workers=True, noah=True, graves=False):
    S['cab'] = sets.caboose_interior()
    S['cab'].set_lock('red')
    # rear lamp (my own: the set only has the centre lamp)
    mb = MB()
    lx, ly, lz = REAR_LAMP
    mb.box((0.2, 0.2, 8.0 - lz - 0.3), (lx, ly, (8.0 + lz + 0.3) / 2), C.mat(sets.IRON, 0.5, metal=0.6))
    mb.cyl(0.9, 0.35, (lx, ly, lz + 0.2), C.mat((40, 40, 36), 0.5, metal=0.6), n=12, r2=0.45)
    S['rfix'] = [mb.build('rear_lamp_fix')]
    S['m_rbulb'] = C.lamp_mat((255, 210, 110), 20.0, name='rear_bulb')
    S['rfix'].append(MB().add(C.ico_tmpl(0.3, 1), S['m_rbulb']).build('rear_bulb', None, (lx, ly, lz - 0.05)))
    S['rcone'] = sets.light_cone('rear_cone', (lx, ly, lz - 0.1), (lx, ly, 0.0), 0.35, 3.0, (255, 200, 110), 0.22)
    S['rfix'].append(S['rcone'])
    S['rspot'] = C.light('rear_lamp', 'SPOT', (lx, ly, lz - 0.15), 1400.0, (255, 196, 110), target=(lx, ly, 0),
                         spot=100, blend=0.7, radius=0.25, shadow=False)
    if noah:
        S['noah'] = rig.Avatar('noah')
        S['noah_br'] = fx.Breath('noah_br', seed=11, period=1.4)
    if workers:
        S['wk'] = []
        for i, (key, x, y, yaw, ph) in enumerate(SEATS):
            a = rig.Avatar(key)
            S['wk'].append((a, fx.Breath(key + '_br', seed=20 + i, period=1.4), x, y, yaw, ph))
    if graves:
        S['gr'] = rig.Avatar(cast.variant('graves', name='graves_m', alive=False, face='stony'))
        S['gun'] = S['gr'].hold(sets.shotgun('gr_gun'), 'r')
        # cap shadow over the eyes (shadow maps are off): soft dark card under the brim, parented to the head
        from PIL import Image
        h = 64
        a = np.clip((1.0 - np.linspace(0.0, 1.0, h)) / 0.3, 0, 1) ** 1.5   # opaque over the eyes, soft lower edge
        img = np.zeros((h, 8, 4), np.uint8)
        img[..., 0:3] = (16, 11, 10)
        img[..., 3] = (a[:, None] * 250).astype(np.uint8)
        m = C.image_mat(C.pil_to_image(Image.fromarray(img, 'RGBA').resize((32, 64)), 'capshadow_img'),
                        'capshadow_m', alpha=True)
        S['capsh'] = C.textured_quad('cap_shadow', 1.06, 0.62, m, S['gr'].head, (0, -0.618, 0.12))
        S['smoke'] = fx.Smoke('gr_smoke', n=44, rate=11.0, seed=7)


def cap_shadow(u):
    """u 1 = eyes in deep shadow, 0 = gone (slides up under the brim and shrinks)."""
    o = S['capsh']
    C.show(o, u > 0.02)
    o.scale = (1.0, 1.0, max(0.02, u))
    o.location = (0, -0.618, 0.12 + 0.31 * (1 - u))


def lamps(g, rear_fixture=True):
    """Flicker both lamps. rear_fixture False hides the rear lamp's fixture/bulb/cone (its light stays)."""
    k = S['cab'].set_lamp(g)
    C.set_glow(S['cab'].cone.data.materials[0], 0.12 * k)      # thinner beam: less haze over the faces
    r = sets.flicker(g, 1.0, seed=3)
    for o in S['rfix']:
        C.show(o, rear_fixture)
    C.set_emit(S['m_rbulb'], None, 9.0 * r + 0.2)
    C.set_glow(S['rcone'].data.materials[0], 0.13 * r)
    S['rspot'].data.energy = 650.0 * r
    return k, r


def pose_workers(g, show=True, strength=1.0, hide=()):
    for i, (a, br, x, y, yaw, ph) in enumerate(S['wk']):
        if not show or a.name in hide:
            a.pose(dict(hidden=True))
            br.follow(g, a)
            continue
        b = math.sin((g + ph) * 2 * math.pi / 1.4)
        a.pose(dict(rig.sit(), pos=(x, y, SEAT_Z), yaw=yaw, bend=4 + 3 * b, head_pitch=4 - 3 * b,
                    head_yaw=(-14 if i % 2 else 12) * math.sin(g * 0.3 + ph), arm_r=(35, 6), arm_l=(35, 6),
                    face='flat', blink=rig.blink(g, 3.1, ph), fill=0.25, mouth=1.0 if b > 0.6 else None))
        br.follow(g, a, period=1.4, strength=strength)


def door(u):
    """rear door slab: u 1 = open, 0 = shut"""
    S['cab'].parts['rear_door'].location.x = DOOR_OPEN_X * u


# ----------------------------------------------------------------------------- S13 staging
CUT_1B = CUE['slam'] - 0.40            # cut to the slam close-up (anticipation before the impact)
SETUPS = [T0, CUT_1B, CUE['s13_b2'], CUE['s13_b3']]
CAM = {
    '1a': dict(loc=(-3.3, -2.2, 4.4), tgt=(0.2, -9.0, 4.9), lens=24),
    '1b': dict(loc=(1.0, -2.4, 4.7), tgt=(-0.1, -9.0, 4.85), lens=20),
    'b2': dict(loc=(0.9, -1.0, 5.0), tgt=(0.15, -8.85, 5.75), lens=25),
    'b3': dict(loc=(0.3, 8.6, 5.0), tgt=(0.1, -8.0, 3.7), lens=15),
}


def build():
    looks.apply('caboose')
    build_caboose(workers=True, noah=True, graves=False)
    d = S['cab'].parts['rear_door']                  # brighter, less mirror-like slab so the slam reads in the dim car
    for i, m in enumerate(d.data.materials):
        if m and 'Principled BSDF' in m.node_tree.nodes and m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value > 0.65:
            m2 = m.copy()
            m2.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.25
            m2.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = C.lin((150, 156, 166)) + (1,)
            d.data.materials[i] = m2
    S['doorlit'] = C.light('door_fill', 'POINT', (0.6, -6.4, 3.6), 220.0, (255, 196, 140), radius=1.0, shadow=False)
    S['cold'] = C.light('outside_cold', 'POINT', (0.0, -11.0, 4.5), 260.0, (120, 150, 230), radius=1.0, shadow=False)
    S['snow'] = fx.Snow(center=(0.0, -11.0, 3.5), half=(1.8, 1.2, 3.5), n=140, speed=1.2, size=0.06, seed=13,
                        name='door_snow')
    S['cam'] = C.camera(lens=28)


def _cam(key, g, shake=0.0, push=0.0, lens_k=1.0):
    c = CAM[key]
    sx, sy, sz = C.shake(g, shake) if shake else (0, 0, 0)
    lx, ly, lz = c['loc']
    tx, ty, tz = c['tgt']
    d = (tx - lx, ty - ly, tz - lz)
    C.aim(S['cam'], (lx + d[0] * push + sx, ly + d[1] * push + sy, lz + d[2] * push + sz), (tx, ty, tz),
          lens=c['lens'] * lens_k)


def pose(t):
    g = T0 + t
    lamps(g, rear_fixture=g >= CUE['s13_b3'])
    slam, click = CUE['slam'], CUE['latch_click']
    S['cab'].set_lock('green' if g >= click else 'red')
    S['cab'].set_bulkhead(0.0)
    nb = S['noah_br']
    S['doorlit'].data.energy = 220.0
    if g < CUT_1B:                                            # 1a: Noah scrambles backward in through the door
        u = rig.ramp(g, T0, CUT_1B)
        y = rig.lerp(-9.4, -8.2, rig.ease(min(1.0, (g - T0) / (CUT_1B - T0) * 1.15)))
        stag = math.sin((g - T0) * 14) * (1 - u)
        door(1.0)
        S['noah'].pose(dict(pos=(0.8, y, 0), yaw=-125 + 10 * stag, bend=-14 + 8 * stag, pitch=-4,
                            arm_r=(70 + 25 * stag, 30), arm_l=(110 - 20 * stag, 20), leg_r=(30 * stag, 0),
                            leg_l=(-30 * stag, 0), head_yaw=20, head_pitch=-6, face='panic', fill=0.3))
        nb.follow(g, S['noah'], vel=(0, 2.0, 0), period=0.55, strength=1.25)
        S['cold'].data.energy = 260.0
        C.show(S['snow'].cl.o, True)
        S['snow'].update(g, cam=S['cam'])
        pose_workers(g, show=False)
        _cam('1a', g, shake=0.05, push=0.08 * rig.ramp(g, T0, CUT_1B))
    elif g < CUE['s13_b2']:                                   # 1b: grab the edge, SLAM on `slam`, gasp at the door
        pre = rig.ramp(g, CUT_1B, slam)
        dm = 1.0 - pre ** 2.2                                   # accelerates into the impact
        bounce = 0.04 * math.exp(-(g - slam) * 18) * math.sin((g - slam) * 60) if g >= slam else 0.0
        door(max(0.0, dm) + max(0.0, bounce))
        hit = g >= slam
        rec = rig.ramp(g, slam, slam + 0.35)
        yank = rig.ramp(g, CUT_1B, slam)                   # back to the door, left arm hauls the slab across
        S['noah'].pose(dict(pos=(0.8, -8.2 + 0.08 * rec, 0), yaw=180 + 14 * yank - 14 * rec, twist=-18 * yank * (1 - rec),
                            bend=6 * yank - 10 * rec, arm_l=(25 * (1 - rec), 85 - 45 * yank - 25 * rec),
                            arm_r=(20 + 10 * rec, 15), head_yaw=-30 * yank * (1 - rec), head_pitch=-4 - 10 * rec,
                            face='panic', fill=0.25, blink=0))
        nb.follow(g, S['noah'], period=0.6, strength=1.3)
        S['cold'].data.energy = 260.0 * max(0.0, dm)
        C.show(S['snow'].cl.o, not hit)
        S['snow'].update(g, cam=S['cam'])
        pose_workers(g, show=False)
        punch = 0.0
        if hit:
            e = (g - slam) * 30
            punch = 0.2 * (min(1, e / 3) if e < 3 else 1 + 0.12 * math.exp(-(e - 3) / 3) * math.cos((e - 3) * 0.9))
        _cam('1b', g, shake=0.15 * math.exp(-max(0.0, g - slam) * 6) if hit else 0.02, lens_k=1 + punch)
    elif g < CUE['s13_b3']:                                   # b2: back to the door, lock light flips GREEN
        door(0.0)
        S['cold'].data.energy = 0.0
        C.show(S['snow'].cl.o, False)
        rel = rig.ramp(g, click, click + 0.2)
        S['noah'].pose(dict(rig.idle(g), pos=(0.15, -8.15 + 0.1 * rel, 0), yaw=180 - 8, bend=-6, head_pitch=-30 + 4 * rel,
                            arm_r=(-10, 18), arm_l=(-10, 18), face='hopeful' if g >= click else 'panic',
                            fill=0.2, blink=0))
        nb.follow(g, S['noah'], period=0.7, strength=1.2)
        pose_workers(g, show=False)
        punch = 0.0
        if g >= click:
            e = (g - click) * 30
            punch = 0.12 * (min(1, e / 3) if e < 3 else 1 + 0.12 * math.exp(-(e - 3) / 3) * math.cos((e - 3) * 0.9))
        S['rspot'].data.energy *= 0.3                       # he looks up into the rear lamp: keep his face readable
        S['doorlit'].data.energy = 35.0
        _cam('b2', g, shake=0.015, lens_k=1 + punch)
    else:                                                     # b3: wide, warm car, everyone breathing white
        door(0.0)
        S['cold'].data.energy = 0.0
        C.show(S['snow'].cl.o, False)
        b = math.sin(g * 2 * math.pi / 0.8)
        nx, ny, nz = NOAH_SIT
        S['noah'].pose(dict(rig.sit(), pos=(nx, ny, nz), yaw=180, bend=-10 + 4 * b, head_pitch=-6 + 4 * b,
                            head_roll=8, arm_r=(10, 30), arm_l=(10, 30), face='hopeful', mouth=1.5, fill=0.3,
                            blink=0))
        nb.follow(g, S['noah'], period=0.8, strength=1.4)
        C.show(S['rcone'], False)          # the beam card would hide his breath (puffs sit inside it)
        pose_workers(g, show=True)
        _cam('b3', g, push=0.05 * rig.ramp(g, CUE['s13_b3'], CUT['S13'][1]))


def KEYS(g):
    k = [('head noah', S['noah'].head)]
    if g < CUE['s13_b3']:
        k.append(('lock', S['cab'].parts['lock']))
        k.append(('door', S['cab'].parts['rear_door']))
    else:
        k += [('head ' + a.name, a.head) for a, *_ in S['wk']]
    return k
