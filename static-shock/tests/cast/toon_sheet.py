"""toon.py sheets: toon_lineup.png, toon_faces.png, toon_poses.png, toon_vs_ref.png, toon_final_1080.png
python3 tests/cast/toon_sheet.py [lineup] [faces] [poses] [ref] [final]"""
import math, os, sys, time
ROOT = '/home/user/xolefray/static-shock'; HERE = ROOT + '/tests/cast'; sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans, project
import toon as T
from world import look
ARGS = sys.argv[1:] or ['lineup', 'faces', 'poses', 'ref']
ALL = ['milo', 'milo_socks', 'cop', 'swat1', 'swat2', 'swat3', 'swat4', 'hazmat1', 'hazmat2'] + T.TOWNSFOLK


def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)


def ground(c=(240, 236, 226)):
    return {'kind': 'box', 'size': (300.0, 0.3, 300.0), 'color': c, 'bevel': False, 'cast': False,
            'm': trans(0, -0.15, 0)}


def fr(items, cam, c=(0, 2, 0), r=12):
    return {'cam': cam, 'items': [ground()] + list(items), **look('day', center=c, radius=r)}


def grid(tiles, cols, tw, th, lab=34):
    rows = math.ceil(len(tiles) / cols)
    sh = Image.new('RGB', (cols * tw, rows * (th + lab)), (30, 30, 36))
    d = ImageDraw.Draw(sh)
    for i, (label, im) in enumerate(tiles):
        r, c = divmod(i, cols)
        x, y = c * tw, r * (th + lab)
        d.text((x + 8, y + lab / 2), label, font=font(20), fill=(255, 226, 120), anchor='lm')
        sh.paste(im, (x, y + lab))
    return sh


if 'lineup' in ARGS:
    W, H = 2400, 700
    R = Renderer(W, H)
    rows = []
    for yaw in (0, 35):
        items = []
        xs = [(i - (len(ALL) - 1) / 2) * 1.75 for i in range(len(ALL))]
        for st, x in zip(ALL, xs):
            items += T.avatar_items(st, {'pos': (x, 0, 0), 'yaw': yaw})
        cam = {'pos': (0, 3.2, 33), 'target': (0, 2.7, 0), 'fov': 15}
        t0 = time.time(); im = R.render(fr(items, cam, (0, 2, 0), 18)); print('lineup', len(items), round(time.time() - t0, 2))
        d = ImageDraw.Draw(im)
        for st, x in zip(ALL, xs):
            p = project(cam, (x, -0.3, 0), W, H)
            d.text((p[0], H - 30), st, font=font(22), fill=(20, 20, 30), anchor='mm')
        rows.append(im)
    sh = Image.new('RGB', (W, 2 * H))
    sh.paste(rows[0], (0, 0)); sh.paste(rows[1], (0, H))
    sh.save(HERE + '/toon_lineup.png')

if 'faces' in ARGS:
    R = Renderer(280, 280)
    tiles = []
    exprs = ['neutral', 'angry', 'worried', 'excited', 'smug', 'shocked', 'deadpan', 'happy', 'sad', 'scream',
             'eyes_shut', 'talk']
    for ex in exprs:
        p = {'face': ex}
        if ex == 'talk':
            p['mouth'] = 0.6
        hc = T.head_center('milo', p)
        cam = {'pos': (hc[0] + 0.25, hc[1] + 0.05, hc[2] + 2.0), 'target': hc, 'fov': 30}
        tiles.append(('milo ' + ex, R.render(fr(T.avatar_items('milo', p), cam, hc, 3))))
    for extra in (('milo', {'blink': 0.5}, 'blink .5'), ('milo', {'look': (1, 0.5)}, 'look r+up'),
                  ('milo', {'face': 'neutral', 'head_yaw': 35}, '3/4')):
        hc = T.head_center(extra[0], extra[1])
        cam = {'pos': (hc[0] + 0.25, hc[1] + 0.05, hc[2] + 2.0), 'target': hc, 'fov': 30}
        tiles.append(('milo ' + extra[2], R.render(fr(T.avatar_items(extra[0], extra[1]), cam, hc, 3))))
    for st in ['cop', 'swat1', 'swat2', 'hazmat1', 'hazmat2', 'p3', 'p4', 'p5', 'p6', 'p7']:
        for ex in (('neutral', 'angry', 'shocked') if st in ('cop', 'swat1', 'hazmat1') else ('neutral',)):
            p = {'face': ex}
            hc = T.head_center(st, p)
            cam = {'pos': (hc[0] + 0.35, hc[1] + 0.1, hc[2] + 2.4), 'target': hc, 'fov': 32}
            tiles.append((f'{st} {ex}', R.render(fr(T.avatar_items(st, p), cam, hc, 3))))
    grid(tiles, 7, 280, 280).save(HERE + '/toon_faces.png')

if 'poses' in ARGS:
    R = Renderer(540, 960)
    tiles = []

    def tile(name, items, cam, c=(0, 2, 0)):
        t0 = time.time(); im = R.render(fr(items, cam, c, 10))
        tiles.append((f'{name} ({len(items)} it, {time.time()-t0:.2f}s)', im))
    cam = {'pos': (5.5, 3.4, 10.5), 'target': (0, 2.5, 0), 'fov': 40}
    tile('walk', T.avatar_items('milo', T.walk({'yaw': 20}, 0.2)) + T.avatar_items('p1', T.walk({'pos': (-1.8, 0, -2), 'yaw': 20}, 0.55)), cam)
    tile('run', T.avatar_items('milo', T.run({'yaw': 60, 'face': 'shocked'}, 0.1)), cam)
    tile('surrender (swat)', T.avatar_items('milo', T.surrender({'face': 'worried'})) +
         T.avatar_items('swat1', T.walk({'pos': (2.0, 0, -2.5), 'yaw': -30, 'face': 'angry'}, 0.3)), {'pos': (1.5, 3.3, 11), 'target': (0.6, 2.7, 0), 'fov': 42})
    tile('slap forward', T.avatar_items('milo', T.slap_forward({'yaw': 60, 'face': 'excited'})), cam)
    pk = T.plank({'face': 'shocked', 'yaw': 20}, pitch=-60, roll=6, center=(0, 4.3, 0))
    tile('cop stiff mid-air', T.avatar_items('cop', pk), {'pos': (4.0, 3.6, 11), 'target': (0, 4.0, 0), 'fov': 42})
    items = []
    for st, x in (('hazmat1', -0.7), ('hazmat2', 0.9)):
        items += T.avatar_items(st, T.push_cart({'pos': (x, 0, 0), 'yaw': 90}, 0.3))
    items.append({'kind': 'box', 'size': (0.12, 0.12, 3), 'color': (160, 170, 180), 'm': trans(1.95, 2.45, 0)})
    tile('hazmat push cart', items, {'pos': (-3.0, 3.4, 10), 'target': (0.6, 2.4, 0), 'fov': 42})
    tile('float arms at sides', T.avatar_items('milo', T.float_pose({'pos': (0, 1.8, 0), 'face': 'smug', 'glow': 0.6}, 0.3)),
         {'pos': (1.0, 4.0, 11), 'target': (0, 4.2, 0), 'fov': 42})
    bench = {'kind': 'box', 'size': (4, 0.2, 1.0), 'color': (120, 80, 56), 'm': trans(0, 1.35, -0.2)}
    tile('sitting (bench 1.45)', [bench] + T.avatar_items('milo', T.sit({'face': 'worried'})),
         {'pos': (2.2, 3.2, 8.0), 'target': (0, 2.4, 0), 'fov': 40})
    tile('tip_over k=.6', [bench] + T.avatar_items('p3', T.tip_over({'face': 'deadpan'}, 0.6)),
         {'pos': (2.2, 3.2, 8.0), 'target': (0, 2.2, 0), 'fov': 40})
    pa, pb, pk = T.carry_plank((0, 0, 0), yaw=90, t=0.2)
    tile('carry_plank', T.avatar_items('p2', pa) + T.avatar_items('p8', pb) + T.avatar_items('cop', pk),
         {'pos': (0, 4.0, 14), 'target': (0, 2.8, 0), 'fov': 44})
    tile('milo_socks feet low', T.avatar_items('milo_socks', T.walk({'yaw': -20}, 0.15, amp=0.5)),
         {'pos': (1.4, 0.5, 3.6), 'target': (0, 0.6, 0), 'fov': 44})
    tile('crouch + desat', T.avatar_items('p6', T.freeze(T.crouch({'yaw': 30}), 1.0)), cam)
    grid(tiles, 6, 540, 960).save(HERE + '/toon_poses.png')

if 'ref' in ARGS:
    ref = Image.open('/root/.claude/uploads/1f390ad9-6244-55d1-b52e-7713bbbbc4fa/cc69a89c-image.png').convert('RGB')
    w, h = ref.size
    crop = ref.crop((int(w * 0.2), int(h * 0.17), int(w * 0.85), int(h * 0.62)))
    R = Renderer(crop.size[0], crop.size[1])
    bench = {'kind': 'box', 'size': (5, 0.25, 1.1), 'color': (120, 80, 56), 'm': trans(0, 1.33, -0.3)}
    wall = {'kind': 'box', 'size': (12, 2.5, 0.3), 'color': (120, 70, 50), 'm': trans(0, 2.4, -1.6)}
    pose = T.sit({'face': 'worried', 'head_yaw': -6, 'head_pitch': 2, 'look': (0.3, 0)})
    pose.update(arm_l=(28, 6), arm_r=(36, 2), elbow_l=50, elbow_r=40, leg_l=(84, 2), leg_r=(80, -2), knee_r=72)
    items = [bench, wall] + T.avatar_items('milo', pose)
    cam = {'pos': (-3.2, 4.6, 5.6), 'target': (0.1, 2.7, 0.3), 'fov': 46}
    im = R.render({'cam': cam, 'items': [ground((236, 234, 226))] + items, **look('day', center=(0, 1, 0), radius=8)})
    sh = Image.new('RGB', (crop.size[0] * 2 + 20, crop.size[1]), (30, 30, 36))
    sh.paste(crop, (0, 0)); sh.paste(im, (crop.size[0] + 20, 0))
    sh.save(HERE + '/toon_vs_ref.png')

if 'final' in ARGS:
    R = Renderer(1080, 1920)
    items = []
    for st, x, z, f, yw in (('milo', 0.0, 1.5, 'smug', 0), ('cop', -1.9, -1.0, 'angry', 20), ('swat2', 1.9, -1.2, 'angry', -20),
                            ('hazmat1', -0.9, -4.0, 'worried', 10), ('hazmat2', 1.0, -4.2, 'shocked', -10)):
        items += T.avatar_items(st, {'pos': (x, 0, z), 'face': f, 'yaw': yw})
    cam = {'pos': (0, 3.6, 13.5), 'target': (0, 3.0, 0), 'fov': 40}
    t0 = time.time(); im = R.render(fr(items, cam, (0, 2, 0), 12)); print('final', len(items), round(time.time() - t0, 2))
    t0 = time.time(); im = R.render(fr(items, cam, (0, 2, 0), 12)); print('final warm', round(time.time() - t0, 2))
    im.save(HERE + '/toon_final_1080.png')
