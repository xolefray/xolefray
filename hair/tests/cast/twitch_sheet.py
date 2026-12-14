"""Twitch-film cast sheet -> tests/cast/twitch_sheet.png (lineup / faces / poses sections; also twitch_tmp_*.png)
python3 tests/cast/twitch_sheet.py [lineup] [faces] [poses] [perf]"""
import math, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HERE = ROOT + '/tests/cast'
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans, project, rot_x, rot_y, rot_z, scale_m
import toon as T
from world import look
ARGS = sys.argv[1:] or ['lineup', 'faces', 'poses', 'perf']
NEW = ['milo_tired', 'biker', 'cop_undercover', 'banana_guy', 'shopper1', 'shopper2', 'shopper3',
       'mob1', 'mob2', 'mob3', 'mob4', 'mayor']
MT = 'milo_tired'
ORANGE = (255, 150, 20)


def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)


def ground(c=(240, 236, 226)):
    return {'kind': 'box', 'size': (300.0, 0.3, 300.0), 'color': c, 'bevel': False, 'cast': False, 'm': trans(0, -0.15, 0)}


def box(m, size, col, **kw):
    d = {'kind': 'box', 'size': size, 'color': col, 'bevel': False, 'm': m}
    d.update(kw)
    return d


def fr(items, cam, c=(0, 2, 0), r=12, lk='day'):
    return {'cam': cam, 'items': [ground()] + list(items), **look(lk, center=c, radius=r)}


def grid(tiles, cols, tw, th, lab=30, title=None):
    rows = math.ceil(len(tiles) / cols)
    top = 50 if title else 0
    sh = Image.new('RGB', (cols * tw, top + rows * (th + lab)), (30, 30, 36))
    d = ImageDraw.Draw(sh)
    if title:
        d.text((12, 25), title, font=font(30), fill=(255, 255, 255), anchor='lm')
    for i, (label, im) in enumerate(tiles):
        r, c = divmod(i, cols)
        x, y = c * tw, top + r * (th + lab)
        d.text((x + 8, y + lab / 2), label, font=font(18), fill=(255, 226, 120), anchor='lm')
        sh.paste(im, (x, y + lab))
    return sh


def orbit(tgt, dist, yaw, h, fov=34):
    a = math.radians(yaw)
    return {'pos': (tgt[0] + dist * math.sin(a), tgt[1] + h, tgt[2] + dist * math.cos(a)), 'target': tgt, 'fov': fov}


def arrow(st, p, side='l', on=True):
    """Orange blinker arrow beside the eye (sheet stand-in for the FX agent's)."""
    if not on:
        return []
    M = T.eye_frame(st, p, side) @ (rot_y(180) if side == 'l' else np.eye(4))   # +X = outward
    M[:3, 3] = T.blinker_point(st, p, side)
    k = T.head_size(st, p) / 1.1
    return [box(M @ scale_m(k) @ trans(-0.05, 0, 0), (0.16, 0.09, 0.03), ORANGE, unlit=True, emit=0.6, cast=False),
            {'kind': 'cone', 'radius': 0.12 * k, 'height': 0.16 * k, 'segments': 3, 'color': ORANGE, 'unlit': True,
             'emit': 0.6, 'cast': False, 'm': M @ trans(0.1 * k, 0, 0) @ rot_z(-90) @ scale_m(1, 1, 0.25)}]


def props(kind, st, p):
    if kind == 'basket':
        h = np.array(T.hand_world(st, p, 'l'))
        return [box(trans(*(h + [0, -0.45, 0.05])), (0.75, 0.45, 0.5), (220, 40, 44)),
                box(trans(*(h + [0, -0.05, 0.05])), (0.06, 0.4, 0.06), (220, 40, 44))]
    if kind == 'bottle':
        M = T.bottle_frame(st, p, 1.0)
        return [{'kind': 'cyl', 'radius': 0.13, 'height': T.BOTTLE_L * 0.8, 'color': (60, 150, 240), 'm': M @ trans(0, -0.08, 0)},
                {'kind': 'cyl', 'radius': 0.06, 'height': 0.12, 'color': (240, 240, 250), 'm': M @ trans(0, 0.39, 0)}]
    if kind == 'banana':
        h = np.array(T.hand_world(st, p, 'r'))
        m = np.array(T.mouth_point(st, p, out=0.1))
        c = (h + m) / 2
        d = h - m
        L = float(np.linalg.norm(d))
        y = d / L
        x = np.cross(y, [0, 0, 1.0]); x /= np.linalg.norm(x)
        M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, np.cross(x, y), c
        return [box(M, (0.13, L, 0.13), (250, 214, 40))]
    if kind == 'roses':
        a, b = np.array(T.hand_world(st, p, 'l')), np.array(T.hand_world(st, p, 'r'))
        c = (a + b) / 2
        out = [box(trans(*(c + [0, 0.25, 0.05])), (0.12, 0.9, 0.12), (40, 140, 50))]
        for i in range(7):
            ang = i * 2 * math.pi / 7
            out.append(box(trans(*(c + [0.22 * math.cos(ang), 0.85 + 0.08 * (i % 2), 0.1 + 0.18 * math.sin(ang)])),
                           (0.2, 0.2, 0.2), (220, 20, 40)))
        return out
    if kind == 'suitcase':
        h = np.array(T.hand_world(st, p, 'r'))
        return [box(trans(*(h + [0.0, -0.6, 0.0])), (0.25, 0.95, 1.25), (120, 80, 40))]
    if kind == 'club':
        M = T.grip_frame(st, p)
        return [box(M @ trans(0, 0.6, 0), (0.06, 2.2, 0.06), (190, 194, 200)),
                box(M @ trans(0, 1.7, 0.1), (0.14, 0.12, 0.3), (150, 154, 160))]
    return []


tiles_all = []
if 'lineup' in ARGS:
    W, H = 2400, 900
    R = Renderer(W, H)
    xs = [(i - (len(NEW) - 1) / 2) * 2.0 for i in range(len(NEW))]
    cam = {'pos': (0, 3.6, 42), 'target': (0, 3.4, 0), 'fov': 14}
    rows = []
    for yaw in (0, 35):
        items = []
        for st, x in zip(NEW, xs):
            items += T.avatar_items(st, {'pos': (x, 0, 0), 'yaw': yaw})
        im = R.render(fr(items, cam, (0, 2, 0), 22))
        d = ImageDraw.Draw(im)
        for st, x in zip(NEW, xs):
            d.text((project(cam, (x, -0.3, 0), W, H)[0], H - 24), st, font=font(19), fill=(20, 20, 30), anchor='mm')
        rows.append(im)
    out = Image.new('RGB', (W, 2 * H + 50), (30, 30, 36))
    ImageDraw.Draw(out).text((12, 25), 'TWITCH STYLES (front / 3-4)', font=font(30), fill=(255, 255, 255), anchor='lm')
    for i, im in enumerate(rows):
        out.paste(im, (0, 50 + i * H))
    out.save(HERE + '/twitch_tmp_lineup.png')

if 'faces' in ARGS:
    TW, TH = 400, 400
    R = Renderer(TW, TH)
    tiles = []
    F = [('squish L 0 + arrow', MT, {'eye_l_squish': 0.0}, True),
         ('squish L 0.5', MT, {'eye_l_squish': 0.5}, True),
         ('squish L 1', MT, {'eye_l_squish': 1.0}, True),
         ('squish R 1 (S08)', MT, {'eye_r_squish': 1.0}, 'r'),
         ('eyepatch', MT, {'eyepatch': True, 'face': 'flat'}, False),
         ('eyepatch jolt (squish 1)', MT, {'eyepatch': True, 'eye_l_squish': 1.0, 'face': 'flat'}, True),
         ('scrunch', MT, {'face': 'scrunch'}, False),
         ('nervous', MT, {'face': 'nervous', 'eyepatch': True}, False),
         ('nervous mouth_open .8', MT, {'face': 'nervous', 'mouth_open': 0.8}, False),
         ('flat', MT, {'face': 'flat'}, False),
         ('gulp', MT, {'face': 'gulp'}, False),
         ('deadpan (tired default)', MT, {}, False),
         ('biker', 'biker', {}, False),
         ('biker blush', 'biker', {'blush': 1.0}, False),
         ('biker coy + blush', 'biker', {'face': 'coy', 'blush': 1.0, 'look': (0.6, -0.4)}, False),
         ('biker coy mouth_open', 'biker', {'face': 'coy', 'blush': 1.0, 'mouth_open': 0.6}, False),
         ('biker grin_wide', 'biker', {'face': 'grin_wide', 'blush': 1.0, 'blush_glow': 1.0}, False),
         ('cop fake mustache', 'cop_undercover', {}, False),
         ('cop nod', 'cop_undercover', T.nod({'face': 'angry'}, k=0.5), False),
         ('mob1', 'mob1', {}, False),
         ('mob2 shades', 'mob2', {'face': 'angry'}, False),
         ('mob3', 'mob3', {}, False),
         ('mob4', 'mob4', {}, False),
         ('mayor shocked', 'mayor', {'face': 'shocked'}, False)]
    for lab, st, p, arr in F:
        hc = T.head_center(st, p)
        yw = 14 if arr != 'r' else -14
        it = T.avatar_items(st, p) + arrow(st, p, 'r' if arr == 'r' else 'l', bool(arr))
        tgt = hc if not arr else tuple(np.array(hc) + (np.array(T.blinker_point(st, p, 'r' if arr == 'r' else 'l')) - hc) * 0.4)
        dist = 2.2 if not arr else 2.9
        tiles.append((lab, R.render(fr(it, orbit(tgt, dist * T.head_size(st, p) / 1.1, yw, 0.05, 30), hc, 4))))
    g = grid(tiles, 6, TW, TH, title='FACES (close-ups; eye squish, eyepatch, blush, new expressions)')
    g.save(HERE + '/twitch_tmp_faces.png')

if 'poses' in ARGS:
    TW, TH = 400, 600
    R = Renderer(TW, TH)
    tiles = []

    def tile(name, items, cam, c=(0, 2, 0)):
        tiles.append((name, R.render(fr(items, cam, c, 10))))
    p = T.stiff_walk({'face': 'deadpan'}, 0.2)
    tile('stiff_walk + basket', T.avatar_items(MT, p) + props('basket', MT, p), orbit((0, 2.7, 0), 13, 30, 0.6, 34))
    p = T.sprint({'face': 'panicked', 'eyepatch': False}, 0.1)
    tile('sprint', T.avatar_items(MT, p), orbit((0, 2.7, 0), 13, 70, 0.6, 34))
    p = T.slap_patch({'face': 'scrunch'}, 1.0, MT)
    tile('slap_patch', T.avatar_items(MT, p), orbit((0, 3.4, 0), 9, 25, 0.6, 34))
    p = T.boss_sit({'face': 'flat', 'eyepatch': True}, 1.45, 2.45, MT)
    tile('boss_sit (+table)', T.avatar_items(MT, p) + [box(trans(0, 2.3, 1.5), (3, 0.3, 2.2), (110, 70, 44))],
         orbit((0, 2.6, 0), 12, 25, 1.4, 34))
    p = T.lean_in({'face': 'talk', 'mouth_open': 0.5}, 1.0)
    tile('lean_in (mob1)', T.avatar_items('mob1', p), orbit((0, 2.8, 0), 13, 50, 0.6, 34))
    p = T.missile({}, center=(0, 2.6, 0))
    tile('missile (cop)', T.avatar_items('cop_undercover', p), orbit((0, 2.6, 0), 13, 70, 1.0, 34))
    p = T.flung({}, 0.1, center=(0, 3.0, 0))
    tile('flung (banana_guy)', T.avatar_items('banana_guy', p), orbit((0, 3.0, 0), 13, 30, 0.6, 34))
    p = T.flail_throw({}, 0.3)
    tile('flail_throw (shopper1)', T.avatar_items('shopper1', p), orbit((0, 2.9, 0), 13, 30, 0.6, 34))
    p = T.chug({'face': 'eyes_shut', 'eyepatch': True}, 1.0, MT)
    tile('chug + bottle', T.avatar_items(MT, p) + props('bottle', MT, p), orbit((0, 3.6, 0), 9, 60, 0.6, 34))
    p = T.pelican({'eyepatch': True}, 1.0, MT)
    tile('pelican + banana', T.avatar_items(MT, p) + props('banana', MT, p), orbit((0, 3.6, 0), 9, 40, 1.4, 34))
    p = T.hold_roses({'face': 'grin_wide', 'blush': 1.0}, 'biker')
    tile('hold_roses (biker)', T.avatar_items('biker', p) + props('roses', 'biker', p), orbit((0, 3.6, 0), 17, 20, 0.6, 34))
    p = T.whisper({'face': 'coy', 'blush': 1.0, 'mouth_open': 0.4}, 1.0, 'biker')
    tile('whisper (biker)', T.avatar_items('biker', p), orbit((0, 4.6, 0), 12, 20, 0.6, 34))
    p = T.stare_lean({}, 'suitcase', 'mob2')
    tile('stare_lean suitcase', T.avatar_items('mob2', p) + props('suitcase', 'mob2', p), orbit((0, 2.8, 0), 13, 40, 0.6, 34))
    p = T.stare_lean({}, 'club', 'mob3')
    tile('stare_lean club', T.avatar_items('mob3', p) + props('club', 'mob3', p), orbit((0, 2.9, 0), 14, 30, 0.6, 34))
    p = T.stare_lean({'lod': True}, 'club', 'mob4')
    tile('crowd LOD (mob4)', T.crowd_items('mob4', p) + props('club', 'mob4', p), orbit((0, 2.9, 0), 13, 30, 0.6, 34))
    M = trans(-1.2, 3.2, 0) @ rot_z(90)
    tile('suit_arm x2 (grab)', T.suit_arm(M, fwd=0, elbow=20, grip=1) +
         T.suit_arm(trans(-1.2, 2.5, 0.3) @ rot_z(90), fwd=10, elbow=40, grip=0) +
         [box(trans(-1.5, 2.8, 0), (0.6, 2.5, 2.0), (20, 20, 24))], orbit((0, 2.8, 0), 8, 10, 0.6, 34))
    g = grid(tiles, 8, TW, TH, title='POSES')
    g.save(HERE + '/twitch_tmp_poses.png')

if 'perf' in ARGS:
    R = Renderer(1080, 1920)
    cam = {'pos': (0, 7, 20), 'target': (0, 3, -6), 'fov': 42}
    for lod in (False, True):
        ts = []
        for f in range(4):
            t0 = time.time()
            items = []
            for i in range(40):
                x, z = (i % 8 - 3.5) * 1.7, -(i // 8) * 2.2
                st = T.MOBSTERS[i % 4]
                p = T.stare_lean({'pos': (x, 0, z), 'lod': lod}, 'suitcase', st, t=f / 30 + i)
                items += T.avatar_items(st, p)
            n = len(items)
            im = R.render(fr(items, cam, (0, 2, -5), 22))
            ts.append(time.time() - t0)
        print('40 mobsters lod=%s items=%d frame(build+render) %.3f s (min %.3f)' % (lod, n, sum(ts[1:]) / 3, min(ts[1:])))
    im.save(HERE + '/twitch_tmp_crowd.png')

if all(os.path.exists(HERE + '/twitch_tmp_%s.png' % k) for k in ('lineup', 'faces', 'poses')):
    ims = [Image.open(HERE + '/twitch_tmp_%s.png' % k) for k in ('lineup', 'faces', 'poses')]
    W = max(i.width for i in ims)
    out = Image.new('RGB', (W, sum(i.height for i in ims)), (30, 30, 36))
    y = 0
    for i in ims:
        out.paste(i, ((W - i.width) // 2, y)); y += i.height
    out.save(HERE + '/twitch_sheet.png')
