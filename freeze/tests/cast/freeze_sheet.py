"""Freeze-film cast sheets: freeze_lineup.png, freeze_faces.png, freeze_poses.png
python3 tests/cast/freeze_sheet.py [lineup] [faces] [poses]"""
import math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HERE = ROOT + '/tests/cast'
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans, project
import toon as T
from world import look
ARGS = sys.argv[1:] or ['lineup', 'faces', 'poses']
NEW = ['milo', 'cashier', 'parka1', 'parka2', 'diplomat', 'swat1']


def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)


def ground(c=(240, 236, 226)):
    return {'kind': 'box', 'size': (300.0, 0.3, 300.0), 'color': c, 'bevel': False, 'cast': False, 'm': trans(0, -0.15, 0)}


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


def head_tile(R, st, p, dist=2.2, dx=0.3, label=None, extra=(), dy=0.05, tgt_dy=0.0):
    hc = T.head_center(st, p)
    k = T.head_size(st, p) / T.head_size(st, {})
    tg = (hc[0], hc[1] + tgt_dy, hc[2])
    cam = {'pos': (hc[0] + dx * k, hc[1] + dy * k, hc[2] + dist * k), 'target': tg, 'fov': 30}
    return (label or st, R.render(fr(T.avatar_items(st, p) + list(extra), cam, hc, 3 * k)))


if 'lineup' in ARGS:
    W, H = 1400, 760
    R = Renderer(W, H)
    rows = []
    xs = [(i - (len(NEW) - 1) / 2) * 2.0 for i in range(len(NEW))]
    cam = {'pos': (0, 3.2, 26), 'target': (0, 2.8, 0), 'fov': 15}
    for yaw in (0, 35, 180):
        items = []
        for st, x in zip(NEW, xs):
            items += T.avatar_items(st, {'pos': (x, 0, 0), 'yaw': yaw})
        im = R.render(fr(items, cam, (0, 2, 0), 18))
        d = ImageDraw.Draw(im)
        for st, x in zip(NEW, xs):
            d.text((project(cam, (x, -0.3, 0), W, H)[0], H - 26), st, font=font(20), fill=(20, 20, 30), anchor='mm')
        rows.append(im)
    sh = Image.new('RGB', (W, 3 * H))
    for i, im in enumerate(rows):
        sh.paste(im, (0, i * H))
    R2 = Renderer(350, 350)
    heads = [head_tile(R2, st, {'head_yaw': yw}, 2.4, 0.3) for st in ('cashier', 'parka1', 'parka2', 'diplomat') for yw in (0, 40)]
    hs = grid(heads, 8, 350, 350)
    hs = hs.resize((W, int(hs.height * W / hs.width)))
    out = Image.new('RGB', (W, sh.height + hs.height), (30, 30, 36))
    out.paste(sh, (0, 0)); out.paste(hs, (0, sh.height))
    out.save(HERE + '/freeze_lineup.png')

if 'faces' in ARGS:
    R = Renderer(320, 320)
    tiles = []
    tiles.append(head_tile(R, 'milo', {'face': 'eyes_wide'}, label='eyes_wide'))
    tiles.append(head_tile(R, 'milo', {'face': 'angry'}, label='angry \\ /'))
    tiles.append(head_tile(R, 'milo', {'face': 'worried'}, label='worried / \\'))
    tiles.append(head_tile(R, 'milo', {'face': 'jaw_unhinged'}, label='jaw_unhinged', dist=2.6, tgt_dy=-0.2))
    tiles.append(head_tile(R, 'milo', {'face': 'jaw_unhinged', 'head_yaw': 45}, label='jaw 3/4', dist=2.6, tgt_dy=-0.2))
    tiles.append(head_tile(R, 'milo', {'face': 'jaw_unhinged', 'jaw': 0.4}, label='jaw 0.4', dist=2.6, tgt_dy=-0.2))
    tiles.append(head_tile(R, 'milo', {'face': 'tongue_out'}, label='tongue_out', dx=1.2))
    tiles.append(head_tile(R, 'milo', {'face': 'tongue_out', 'head_yaw': 60}, label='tongue side', dist=2.6))
    tiles.append(head_tile(R, 'milo', {'face': 'angry', 'brow_icicles': 1.0}, label='brow_icicles 1'))
    tiles.append(head_tile(R, 'milo', {'face': 'angry', 'brow_icicles': 0.6}, label='brow_icicles .6'))
    tiles.append(head_tile(R, 'milo', {'face': 'angry', 'brow_icicles': 1.0, 'head_yaw': 40}, label='brow ic 3/4'))
    tiles.append(head_tile(R, 'milo', {'face': 'eyes_wide', 'head_flash': 1.0}, label='head_flash 1'))
    tiles.append(head_tile(R, 'milo', {'face': 'eyes_wide', 'head_flash': 0.5}, label='head_flash .5'))
    for ic in (0.0, 0.5, 1.0):
        cam = {'pos': (1.5, 3.2, 10.5), 'target': (0, 2.75, 0), 'fov': 32}
        tiles.append((f'ice {ic}', R.render(fr(T.avatar_items('milo', {'face': 'deadpan', 'ice': ic, 'yaw': 10}), cam, (0, 2, 0), 6))))
    tiles.append(head_tile(R, 'milo', {'face': 'deadpan', 'ice': 1.0}, label='ice 1 face'))
    tiles.append(head_tile(R, 'cashier', {'face': 'shocked', 'ice': 1.0}, label='cashier ice'))
    grid(tiles, 6, 320, 320).save(HERE + '/freeze_faces.png')

if 'poses' in ARGS:
    import props_fz as F
    R = Renderer(540, 960)
    tiles = []

    def tile(name, items, cam, c=(0, 2, 0)):
        tiles.append((name, R.render(fr(items, cam, c, 10))))
    cam = {'pos': (4.0, 4.2, 10.5), 'target': (0, 3.0, 0), 'fov': 40}
    for k in (0.0, 1.0):
        p = T.drink({'face': 'neutral', 'yaw': 15}, 'r', k, 'milo')
        tile(f'drink k={k}', T.avatar_items('milo', p) + F.slushie_in_hand('milo', p, 'r'), cam)
    p = T.drink({'face': 'neutral', 'yaw': -30}, 'r', 1.0, 'milo')
    hc = T.head_center('milo', p)
    tile('drink close (latte)', T.avatar_items('milo', p) + F.latte_in_hand('milo', p, 'r'),
         {'pos': (hc[0] + 2.4, hc[1] - 0.2, hc[2] + 5.0), 'target': (hc[0], hc[1] - 0.6, hc[2]), 'fov': 34})
    for k in (0.0, 1.0):
        p = T.chug_overhead({'yaw': 35}, k, 'milo')
        tile(f'chug_overhead k={k}', T.avatar_items('milo', p) + F.chug_jug('milo', p, k, t=0.2),
             {'pos': (5.0, 4.8, 11.5), 'target': (0, 3.8, 0), 'fov': 42})
    p = T.dangle({'face': 'deadpan', 'pos': (0, 1.0, 0)}, 0.5)
    tile('dangle + harness', T.avatar_items('milo', p) + F.harness('milo', p, cable_top=(0, 14, 0)),
         {'pos': (4.0, 4.6, 11.5), 'target': (0, 3.8, 0), 'fov': 42})
    p = T.sit_throne({'face': 'smug', 'pos': (0, 0, 0)}, cup='r')
    p = T.drink(p, 'r', 0.0, 'milo')
    tile('sit_throne + cup', F.ice_throne((0, 0, -0.3)) + T.avatar_items('milo', p) + F.slushie_in_hand('milo', p, 'r'),
         {'pos': (3.0, 3.6, 11.5), 'target': (0, 2.6, 0), 'fov': 40})
    p = T.shiver({'face': 'tongue_out', 'ice': 0.0}, 0.13)
    tile('shiver (ice 0)', T.avatar_items('milo', p), cam)
    sheet = grid(tiles, 4, 540, 960)
    sheet.save(HERE + '/freeze_poses.png')
