"""Sneeze-film cast sheets: sneeze_lineup.png, sneeze_faces.png, sneeze_poses.png
python3 tests/cast/sneeze_sheet.py [lineup] [faces] [poses]"""
import math, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HERE = ROOT + '/tests/cast'
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans, project
import toon as T
from world import look
ARGS = sys.argv[1:] or ['lineup', 'faces', 'poses']
NEW = ['milo', 'milo_black'] + T.MOURNERS + ['tech'] + T.WORKERS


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


def head_tile(R, st, p, dist=2.0, dx=0.25, label=None, extra=()):
    hc = T.head_center(st, p)
    k = T.head_size(st, p) / T.head_size(st, {})
    cam = {'pos': (hc[0] + dx * k, hc[1] + 0.05 * k, hc[2] + dist * k), 'target': hc, 'fov': 30}
    return (label or st, R.render(fr(T.avatar_items(st, p) + list(extra), cam, hc, 3 * k)))


if 'lineup' in ARGS:
    W, H = 2000, 760
    R = Renderer(W, H)
    rows = []
    for yaw in (0, 35):
        items = []
        xs = [(i - (len(NEW) - 1) / 2) * 1.75 for i in range(len(NEW))]
        for st, x in zip(NEW, xs):
            items += T.avatar_items(st, {'pos': (x, 0, 0), 'yaw': yaw})
        cam = {'pos': (0, 3.2, 31), 'target': (0, 2.8, 0), 'fov': 15}
        im = R.render(fr(items, cam, (0, 2, 0), 18))
        d = ImageDraw.Draw(im)
        for st, x in zip(NEW, xs):
            d.text((project(cam, (x, -0.3, 0), W, H)[0], H - 26), st, font=font(20), fill=(20, 20, 30), anchor='mm')
        rows.append(im)
    # back view row (vest stripes, coat)
    items = []
    for st, x in zip(NEW, xs):
        items += T.avatar_items(st, {'pos': (x, 0, 0), 'yaw': 160})
    rows.append(R.render(fr(items, cam, (0, 2, 0), 18)))
    sh = Image.new('RGB', (W, 3 * H))
    for i, im in enumerate(rows):
        sh.paste(im, (0, i * H))
    sh.save(HERE + '/sneeze_lineup.png')
    # close-up faces of the new styles
    R = Renderer(300, 300)
    tiles = [head_tile(R, st, {}, 2.4, 0.4) for st in NEW[1:]]
    tiles += [head_tile(R, st, {'head_yaw': 50}, 2.4, 0.4, st + ' 3/4') for st in ('mourner1', 'mourner2', 'tech', 'worker1')]
    grid(tiles, 8, 300, 300).save(HERE + '/sneeze_heads.png')

if 'faces' in ARGS:
    R = Renderer(300, 300)
    tiles = []
    for ex in ('neutral', 'eyes_squeeze', 'confident', 'grin_wide', 'worried', 'deadpan', 'shocked', 'happy'):
        tiles.append(head_tile(R, 'milo', {'face': ex}, label='milo ' + ex))
    tiles.append(head_tile(R, 'milo_black', {'face': 'eyes_squeeze'}, label='black squeeze'))
    tiles.append(head_tile(R, 'milo_black', {'face': 'confident'}, label='black confident'))
    tiles.append(head_tile(R, 'milo_black', {'face': 'grin_wide', 'head_yaw': 30}, label='grin 3/4'))
    tiles.append(head_tile(R, 'milo', {'face': 'deadpan', 'frost': 1.0, 'blink': 0.0}, label='frost 1 deadpan'))
    tiles.append(head_tile(R, 'milo', {'face': 'happy', 'frost': 1.0, 'blink': 1.0}, label='frost blink'))
    tiles.append(head_tile(R, 'mourner2', {'face': 'sad'}, label='mourner2 sad'))
    # head scale / tint: fixed camera on the body so growth reads
    R2 = Renderer(300, 300)
    for hs, ht in ((1, 0), (2, 0.5), (3, 1.0), (3, 1.0)):
        p = {'face': 'eyes_squeeze', 'head_scale': hs, 'head_tint': ht}
        if hs == 3 and len([t for t in tiles if 'hs 3' in t[0]]):
            p['head_yaw'] = 40
        cam = {'pos': (0.6, 5.2, 9.5), 'target': (0, 4.9, 0), 'fov': 34}
        tiles.append((f'hs {hs} tint {ht}', R2.render(fr(T.avatar_items('milo_black', p), cam, (0, 4, 0), 6))))
    grid(tiles, 6, 300, 300).save(HERE + '/sneeze_faces.png')

if 'poses' in ARGS:
    R = Renderer(540, 960)
    tiles = []

    def tile(name, items, cam, c=(0, 2, 0)):
        t0 = time.time(); im = R.render(fr(items, cam, c, 10))
        tiles.append((f'{name}', im))
    cam = {'pos': (3.5, 3.6, 10.5), 'target': (0, 2.9, 0), 'fov': 40}
    tile('thumbs_up', T.avatar_items('milo_black', T.thumbs_up({'face': 'confident', 'yaw': 15})), cam)
    tile('thumbs_up front', T.avatar_items('worker2', T.thumbs_up({'face': 'happy'})),
         {'pos': (0, 3.6, 10.5), 'target': (0, 2.9, 0), 'fov': 40})
    tile('pinch_nose', T.avatar_items('milo_black', T.pinch_nose({'face': 'eyes_squeeze', 'yaw': 15}, 'milo_black')), cam)
    hc = T.head_center('milo_black', {})
    tile('pinch_nose close', T.avatar_items('milo_black', T.pinch_nose({'face': 'eyes_squeeze', 'yaw': 25}, 'milo_black')),
         {'pos': (hc[0] + 0.5, hc[1] - 0.1, hc[2] + 3.0), 'target': (hc[0], hc[1] - 0.25, hc[2]), 'fov': 36})
    p2 = {'face': 'eyes_squeeze', 'head_scale': 2.0, 'head_tint': 0.6, 'yaw': 15}
    tile('pinch hs2', T.avatar_items('milo_black', T.pinch_nose(p2, 'milo_black')),
         {'pos': (3.5, 4.4, 12.5), 'target': (0, 3.6, 0), 'fov': 40})
    tile('lie_back (launchpad)', T.avatar_items('milo', T.lie_back({'face': 'grin_wide'})),
         {'pos': (5.5, 7.5, 3.0), 'target': (0, 0.6, -2.6), 'fov': 44})
    tile('sit (pew) mourners', T.avatar_items('mourner4', T.sit({'pos': (-1.0, 0, 0)})) +
         T.avatar_items('mourner1', T.sit({'pos': (1.0, 0, 0)})) +
         [{'kind': 'box', 'size': (4, 0.2, 1.0), 'color': (120, 80, 56), 'm': trans(0, 1.35, -0.2)}],
         {'pos': (2.5, 3.4, 9.0), 'target': (0, 2.4, 0), 'fov': 40})
    tile('worker run flail', T.avatar_items('worker1', T.flail(T.run({'yaw': 60, 'face': 'scream'}, 0.1), 0.2)), cam)
    grid(tiles, 4, 540, 960).save(HERE + '/sneeze_poses.png')
