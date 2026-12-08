"""CAST sheets for static-shock: lineup.png, faces.png, poses.png (+ final_1080.png with arg 'final').
python3 tests/cast/sheet.py [lineup] [faces] [poses] [final]"""
import math, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans
import avatar as A
import cast

SKY = {'top': (120, 186, 246), 'horizon': (214, 234, 252), 'bottom': (200, 220, 236)}
LIGHT = {'dir': (0.6, -1.0, -0.55), 'ambient': 0.62, 'key': 0.45}
POST = {'bloom': 0.2, 'vignette': 0.15, 'saturation': 1.08}
NEW = ['cop', 'swat1', 'swat2', 'swat3', 'swat4', 'hazmat1', 'hazmat2', 'milo_socks']
ARGS = sys.argv[1:] or ['lineup', 'faces', 'poses']


def cam_at(target, dist, az=0.0, el=8.0, fov=40.0):
    a, e = math.radians(az), math.radians(el)
    off = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)]) * dist
    return {'pos': tuple(float(v) for v in np.asarray(target) + off), 'target': tuple(target), 'fov': fov}


def frame(items, cam, center=(0, 2, 0), radius=12):
    ground = {'kind': 'box', 'size': (200.0, 0.3, 200.0), 'color': (200, 204, 196), 'bevel': False,
              'cast': False, 'm': trans(0, -0.15, 0)}
    return {'cam': cam, 'items': [ground] + list(items), 'sky': SKY, 'light': LIGHT, 'post': POST,
            'shadows': {'strength': 0.35, 'center': center, 'radius': radius}}


def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)


def grid(tiles, cols, tw, th, lab=36):
    rows = math.ceil(len(tiles) / cols)
    sh = Image.new('RGB', (cols * tw, rows * (th + lab)), (30, 30, 36))
    d = ImageDraw.Draw(sh)
    for i, (label, im) in enumerate(tiles):
        r, c = divmod(i, cols)
        x, y = c * tw, r * (th + lab)
        d.text((x + 8, y + lab / 2), label, font=font(22), fill=(255, 226, 120), anchor='lm')
        sh.paste(im, (x, y + lab))
    return sh


if 'lineup' in ARGS:
    order = ['milo'] + NEW
    items = []
    xs = [(i - (len(order) - 1) / 2) * 4.6 for i in range(len(order))]
    for st, x in zip(order, xs):
        items += A.avatar_items(st, {'pos': (x, 0, 0)})
    R = Renderer(2000, 760)
    cam = {'pos': (0, 3.6, 31), 'target': (0, 2.7, 0), 'fov': 28}
    t0 = time.time(); im = R.render(frame(items, cam, (0, 2, 0), 26)); print('lineup', len(items), time.time() - t0)
    d = ImageDraw.Draw(im)
    from engine import project
    for st, x in zip(order, xs):
        p = project(cam, (x, -0.6, 0), 2000, 760)
        d.text((p[0], 730), st, font=font(26), fill=(20, 20, 30), anchor='mm')
    im.save(f'{HERE}/lineup.png')

if 'faces' in ARGS:
    R = Renderer(300, 300)
    tiles = []
    for st in NEW:
        for ex in ('neutral', 'determined', 'horrified'):
            pose = {'face': ex}
            hc = A.head_center(st, pose)
            cam = cam_at(hc, 4.6, az=14, el=4, fov=32)
            tiles.append((f'{st} {ex}', R.render(frame(A.avatar_items(st, pose), cam, hc, 4))))
    grid(tiles, 6, 300, 300).save(f'{HERE}/faces.png')

if 'poses' in ARGS:
    R = Renderer(540, 960)
    tiles = []
    # stiff cop mid-air, flying backward
    pose = A.plank({'face': 'pinpoint', 'yaw': 20}, pitch=-62, roll=8, center=(0, 4.5, 0))
    pose['arm_l'] = (0, 4); pose['arm_r'] = (0, 4)
    items = A.avatar_items('cop', pose)
    tiles.append(('cop stiff mid-air', R.render(frame(items, cam_at((0, 4.2, 0), 15, az=30, el=6, fov=44)))))
    # swat walking (2 staggered)
    items = []
    for i, (st, x, z) in enumerate([('swat2', -1.6, -2.5), ('swat1', 1.4, 0.5)]):
        items += A.avatar_items(st, A.walk({'pos': (x, 0, z), 'yaw': 15, 'face': 'determined'}, 0.2 + 0.3 * i))
    tiles.append(('swat walk', R.render(frame(items, cam_at((0, 3.0, 0), 17, az=25, el=6, fov=44)))))
    # hazmat pushing (no cart: a block stands in for the handle)
    items = []
    for st, x in (('hazmat1', -1.3), ('hazmat2', 1.5)):
        pose = A.walk({'pos': (x, 0, 0), 'yaw': 90, 'face': 'nervous_smile'}, 0.3, amp=0.6)
        pose.update(arm_l=(72, -4), arm_r=(72, -4), bend=12)
        items += A.avatar_items(st, pose)
    items.append({'kind': 'box', 'size': (0.2, 0.2, 6), 'color': (160, 170, 180), 'm': trans(2.9, 3.0, 0)})
    tiles.append(('hazmat push', R.render(frame(items, cam_at((0.5, 3.2, 0), 16, az=-30, el=10, fov=44)))))
    # milo socks feet, low camera
    items = A.avatar_items('milo_socks', A.walk({'pos': (0, 0, 0), 'yaw': -20}, 0.15, amp=0.5))
    cam = {'pos': (1.6, 0.5, 5.2), 'target': (0, 0.8, 0), 'fov': 44}
    tiles.append(('milo_socks feet low', R.render(frame(items, cam, (0, 0, 0), 4))))
    grid(tiles, 4, 540, 960).save(f'{HERE}/poses.png')

if 'final' in ARGS:
    R = Renderer(1080, 1920)
    items = []
    for st, x, z, f in (('cop', -2.6, 0.0, 'stern'), ('swat2', 2.4, -1.5, 'determined'), ('hazmat1', 0.0, -5.0, 'horrified'),
                        ('milo_socks', 0.2, 2.6, 'deadpan')):
        items += A.avatar_items(st, {'pos': (x, 0, z), 'face': f, 'yaw': -x * 4})
    cam = {'pos': (0, 4.4, 19), 'target': (0, 3.6, 0), 'fov': 44}
    t0 = time.time(); im = R.render(frame(items, cam, (0, 2, 0), 12)); print('final', len(items), time.time() - t0)
    im.save(f'{HERE}/final_1080.png')
