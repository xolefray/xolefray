"""Contact sheets for critters.py.  python3 tests/critters/sheets.py [dog|car|bird|final|all]"""
import math
import os
import sys
import time

ROOT = '/home/user/xolefray/phone-battery'
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import avatar as A  # noqa: E402
import critters as C  # noqa: E402
import props  # noqa: E402
import world  # noqa: E402
from engine import Renderer  # noqa: E402

OUT = os.path.join(ROOT, 'tests', 'critters')
_R = {}


def R(w=540, h=960):
    if (w, h) not in _R:
        _R[(w, h)] = Renderer(w=w, h=h)
    return _R[(w, h)]


def ground(c=(186, 196, 176), y=0.0, size=80):
    return [{'kind': 'box', 'size': (size, 0.2, size), 'color': c, 'bevel': False, 'pos': (0, y - 0.1, 0)}]


def frame(cam, items, center=(0, 0, 0), radius=20):
    fr = {'cam': cam, 'items': items + ground()}
    fr.update(world.look('day', center=center, radius=radius))
    return fr


def render(fr, w=540, h=960):
    return R(w, h).render(fr)


def label(im, txt):
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype('DejaVuSans-Bold.ttf', 20)
    except OSError:
        f = ImageFont.load_default()
    d.rectangle([0, 0, im.width, 30], fill=(20, 20, 24))
    d.text((8, 4), txt, fill=(255, 230, 80), font=f)
    return im


def sheet(name, tiles, cols=5):
    w, h = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    S = Image.new('RGB', (cols * w + (cols + 1) * 8, rows * h + (rows + 1) * 8), (24, 24, 28))
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        S.paste(t, (8 + c * (w + 8), 8 + r * (h + 8)))
    p = os.path.join(OUT, name)
    S.save(p)
    print('saved', p, S.size)


def cam_orbit(target, dist, yaw_deg, height, fov=40):
    a = math.radians(yaw_deg)
    tx, ty, tz = target
    return {'pos': (tx + dist * math.sin(a), ty + height, tz + dist * math.cos(a)), 'target': target, 'fov': fov}


# ------------------------------------------------------------------ dog
def dog_sheet():
    tiles = []
    milo = {'pos': (-2.2, 0, 0), 'yaw': 15}
    dpos = (1.3, 0, 0.3)
    states = [('stand', {}), ('trot 0', {'walk': 0.0}), ('trot .25', {'walk': 0.25}), ('trot .5', {'walk': 0.5}),
              ('trot .75', {'walk': 0.75}), ('bark', {'bark': 1.0, 'wag': 0.2}), ('sit', {'sit': 1.0, 'wag': 0.1}),
              ('paw up', {'paw': 1.0}), ('sit+tongue', {'sit': 1.0, 'tongue': 1.0, 'head_yaw': -15}),
              ('blink', {'blink': 1.0})]
    for nm, st in states:
        dp = dict(st, pos=dpos, yaw=-55)
        items = A.avatar_items('milo', milo) + C.dog_items(dp)
        cam = {'pos': (0.2, 3.2, 12.5), 'target': (0.0, 2.3, 0.0), 'fov': 40}
        tiles.append(label(render(frame(cam, items, (0, 0, 0))), nm + ' (%d items)' % len(C.dog_items(dp))))
    sheet('dog_states.png', tiles)
    # frozen views + close-ups
    tiles = []
    fz = C.dog_frozen({'pos': (0, 0, 0), 'yaw': 0})
    for nm, yaw, dist, h in (('FROZEN front', 0, 7.0, 0.6), ('FROZEN 3/4', 35, 7.0, 0.8), ('FROZEN side', 90, 7.5, 0.4),
                             ('FROZEN 3/4 back', 145, 7.0, 1.2)):
        cam = cam_orbit((0.0, 1.5, 0.2), dist, yaw, h, 40)
        tiles.append(label(render(frame(cam, C.dog_items(fz), (0, 0, 0))), nm))
    for nm, st in (('close stand', {}), ('close bark', {'bark': 1.0}), ('close frozen', fz)):
        dp = dict(st, pos=(0, 0, 0), yaw=-25)
        cam = cam_orbit((0.0, 1.6, 0.4), 6.0, 20, 0.7, 38)
        it = C.dog_items(dp)
        im = render(frame(cam, it, (0, 0, 0)))
        if st.get('frozen'):
            from engine import project
            hx, hy, _ = project(cam, C.dog_head(dp), 540, 960)
            ImageDraw.Draw(im).ellipse([hx - 22, hy - 75, hx + 22, hy - 31], outline=(255, 204, 40), width=6)
        tiles.append(label(im, nm))
    # walking with a leash beside milo
    mp = A.walk({'pos': (-1.8, 0, 0), 'yaw': 90}, t=0.3)
    mp['arm_r'] = (30, 10)
    dp = {'pos': (2.2, 0, 0.9), 'yaw': 90, 'walk': 0.3, 'wag': 0.3}
    hand = A.hand_matrix('milo', mp, 'r')[:3, 3]
    items = A.avatar_items('milo', mp) + C.dog_items(dp) + C.leash(hand, C.dog_collar(dp))
    cam = {'pos': (0.5, 3.0, 13), 'target': (0.3, 2.2, 0), 'fov': 40}
    tiles.append(label(render(frame(cam, items)), 'walked on leash'))
    sheet('dog_frozen.png', tiles, cols=4)


# ------------------------------------------------------------------ car
def car_sheet():
    tiles = []
    P = (0, 0, 0)
    for nm, yaw, h in (('front 3/4', 35, 3.0), ('side (driver)', 90, 1.5), ('rear 3/4', 150, 3.5), ('passenger side', -80, 2.0),
                       ('front', 0, 2.0)):
        cam = cam_orbit((0, 2.8, 0), 19, yaw, h, 40)
        tiles.append(label(render(frame(cam, C.car_items(P, 0, spin=20))), nm))
    for nm, roll in (('driver r0', 0), ('roll 45', 45), ('roll 90', 90), ('roll 135', 135), ('roll 180', 180),
                     ('roll -90', -90)):
        it = C.car_items(P, 0, roll=roll) + A.avatar_items('town5', C.car_driver_pose(P, 0, roll=roll, t=0.2,
                                                                                         head_yaw=55))
        cam = cam_orbit((0, 2.6, 0), 19, 70, 2.0, 40)
        tiles.append(label(render(frame(cam, it)), nm))
    # pitched
    it = C.car_items(P, 0, pitch=25) + A.avatar_items('town5', C.car_driver_pose(P, 0, pitch=25))
    tiles.append(label(render(frame(cam_orbit((0, 2.6, 0), 19, 70, 2.0, 40), it)), 'pitch 25'))
    sheet('car_angles.png', tiles, cols=6)


def car_closeups():
    tiles = []
    P = (0, 0, 0)
    for nm, roll, hy, kw in (('close r180', 180, 60, {}), ('close r180 far', 180, 60, {'dist': 9, 'ahead': 3}),
                             ('close r90 (window up)', 90, 60, {'dist': 6.5, 'ahead': 1.5}),
                             ('close r0', 0, 60, {}), ('close r135', 135, 60, {})):
        it = C.car_items(P, 0, roll=roll) + A.avatar_items('town5', C.car_driver_pose(P, 0, roll=roll, t=0.0,
                                                                                         head_yaw=hy, face='deadpan'))
        cam = C.car_window_cam(P, 0, roll, **kw)
        tiles.append(label(render(frame(cam, it, cam['target'])), nm))
    sheet('car_closeups.png', tiles, cols=5)


# ------------------------------------------------------------------ birds
def bird_sheet():
    tiles = []
    for nm, kw in (('helmet perched', {}), ('helmet flying', {'flap': 0.3}), ('helmet dizzy', {'dizzy': 1.0, 'tilt': 20}),
                   ('helmet side', {'_side': True}), ('no helmet', {'helmet': False})):
        kw = dict(kw)
        side = kw.pop('_side', False)
        it = C.helmet_bird((0, 0.0, 0), (30 if not side else 90, 0, 0), t=0.3, scale=3.0, **kw)
        cam = {'pos': (0.0, 1.6, 5.5), 'target': (0, 1.0, 0), 'fov': 32}
        tiles.append(label(render(frame(cam, it)), nm + ' %d' % len(it)))
    sheet('bird_helmet.png', tiles)
    # drop sequences: 10 steps, without and with helmet (side cam, start y=6)
    start = (0, 6.0, 0)
    for hm in (False, True):
        tl = C.bird_drop_time(start)
        bt = C.bird_bounce_time(hm, 2.0)
        ts = [-0.25, 0.03, 0.15, 0.3, tl - 0.02, tl + 0.02, tl + bt * 0.5, tl + bt + 0.05, tl + bt + 0.4, tl + bt + 1.2]
        tiles = []
        for t in ts:
            d = C.bird_drop(t, start, seed=3, helmet=hm, yaw=60, scale=2.0)
            it = C.drop_items(t, start, seed=3, helmet=hm, yaw=60, scale=2.0)
            cam = {'pos': (0.0, 3.2, 12), 'target': (0, 3.0, 0), 'fov': 40}
            tiles.append(label(render(frame(cam, it)), 't=%.2f %s sq%.2f' % (t, d['phase'], d['squash'])))
        sheet('bird_drop_%s.png' % ('helmet' if hm else 'plain'), tiles)
    # crate + avatar holding a helmet
    tiles = []
    pose = {'pos': (2.2, 0, 0.0), 'yaw': -35, 'arm_r': (70, 8), 'face': 'nervous_smile', 'boots': None}
    H = A.hand_matrix('town2', pose, 'r')
    it = (C.helmet_crate((0, 0, 0), 10) + A.avatar_items('town2', pose)
          + C.helmet(m=props.held_m(H, (-35, 0, 0), (0, 0.5, 0)), scale=2.0)
          + C.helmet_bird((0.6, 0, 2.4), (-30, 0, 0), scale=2.0, tilt=-10)
          + C.helmet_bird((-1.6, 0, 1.6), (20, 0, 0), scale=2.0, helmet=False, look=30))
    for nm, cam in (('crate medium', {'pos': (1.6, 4.0, 13), 'target': (1.6, 2.6, 0), 'fov': 42}),
                    ('crate 3/4', {'pos': (-6.5, 4.4, 10), 'target': (0.6, 2.0, 0), 'fov': 40}),
                    ('hand close', {'pos': (2.2, 4.2, 9.0), 'target': (2.2, 2.8, 1.0), 'fov': 40})):
        tiles.append(label(render(frame(cam, it)), nm + ' %d' % len(it)))
    it2 = C.helmet_crate((0, 0, 0), 16, seed=2)
    tiles.append(label(render(frame({'pos': (0, 4.2, 8), 'target': (0, 1.2, 0), 'fov': 38}, it2)), 'crate n=16'))
    sheet('bird_crate.png', tiles, cols=4)


def perf():
    import numpy as np  # noqa
    Rr = R(1080, 1920)
    P = (0, 0, 0)
    for nm, items, cam in (
            ('dog', C.dog_items(C.dog_frozen({})), cam_orbit((0, 1.5, 0), 7, 30, 0.6)),
            ('car+driver', C.car_items(P, 0, roll=180) + A.avatar_items('town5', C.car_driver_pose(P, 0, roll=180)),
             cam_orbit((0, 2.5, 0), 12, 80, 0.5)),
            ('bird', C.helmet_bird((0, 0, 0), scale=3, dizzy=1.0), {'pos': (0, 1.5, 5), 'target': (0, 1, 0), 'fov': 32})):
        fr = frame(cam, items)
        Rr.render(fr)
        t0 = time.time()
        for _ in range(3):
            Rr.render(fr)
        print('%-12s items=%3d  warm 1080x1920 render %.3f s' % (nm, len(items), (time.time() - t0) / 3))
        t0 = time.time()
        for _ in range(20):
            if nm == 'dog':
                C.dog_items(C.dog_frozen({}))
            elif nm == 'bird':
                C.helmet_bird((0, 0, 0), scale=3, dizzy=1.0)
            else:
                C.car_items(P, 0, roll=180)
        print('   build %.4f s' % ((time.time() - t0) / 20))


def finals():
    Rr = R(1080, 1920)
    # frozen dog beside Milo's legs, S16 style
    dp = C.dog_frozen({'pos': (0.6, 0, 0.4), 'yaw': -20})
    mp = {'pos': (-2.4, 0, -0.6), 'yaw': 20, 'arm_l': (40, 10), 'face': 'deadpan'}
    it = C.dog_items(dp) + A.avatar_items('milo', mp)
    cam = {'pos': (1.4, 2.6, 8.0), 'target': (-0.2, 2.2, 0.0), 'fov': 42}
    from engine import project
    im = Rr.render(frame(cam, it, (0, 0, 0)))
    hx, hy, _ = project(cam, C.dog_head(dp), 1080, 1920)
    ImageDraw.Draw(im).ellipse([hx - 45, hy - 150, hx + 45, hy - 60], outline=(255, 204, 40), width=12)
    im.save(os.path.join(OUT, 'final_dog_frozen_1080.png'))
    P = (0, 0, 0)
    it = C.car_items(P, 0, roll=180) + A.avatar_items('steve', C.car_driver_pose(P, 0, roll=180, t=0.0, head_yaw=60,
                                                                                     face='deadpan'))
    cam = C.car_window_cam(P, 0, 180)
    Rr.render(frame(cam, it, cam['target'])).save(os.path.join(OUT, 'final_car_closeup_1080.png'))
    print('finals saved')


if __name__ == '__main__':
    what = sys.argv[1:] or ['all']
    if 'dog' in what or 'all' in what:
        dog_sheet()
    if 'car' in what or 'all' in what:
        car_sheet()
        car_closeups()
    if 'bird' in what or 'all' in what:
        bird_sheet()
    if 'perf' in what:
        perf()
    if 'final' in what:
        finals()
