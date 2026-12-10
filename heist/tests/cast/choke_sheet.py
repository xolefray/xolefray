"""Choke-film cast sheet -> tests/cast/choke_sheet.png   python3 tests/cast/choke_sheet.py [lineup] [faces] [poses]"""
import math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HERE = ROOT + '/tests/cast'
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans, project, rot_x, rot_y, rot_z, scale_m
import toon as T
from world import look
ARGS = sys.argv[1:] or ['lineup', 'faces', 'poses']
NEW = ['milo_suit', 'milo_hoodie', 'date', 'waiter', 'busboy1', 'busboy2', 'chef', 'fed', 'fed2', 'handler',
       'hazmat3', 'hazmat4']
MS, MH = 'milo_suit', 'milo_hoodie'
WOOD, CLOTH, METAL = (130, 84, 50), (246, 244, 236), (150, 156, 166)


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


def chair(x=0.0, z=0.0, seat_y=1.45, M=None):
    M = trans(x, 0, z) if M is None else M
    out = [box(M @ trans(0, seat_y - 0.08, 0), (1.0, 0.16, 1.0), WOOD),
           box(M @ trans(0, seat_y + 1.0, -0.5), (1.0, 2.0, 0.12), WOOD)]
    for sx in (-0.42, 0.42):
        for sz in (-0.42, 0.42):
            out.append(box(M @ trans(sx, (seat_y - 0.16) / 2, sz), (0.1, seat_y - 0.16, 0.1), WOOD))
    return out


def table(z, ty=2.45, w=2.2, d=1.6, col=CLOTH):
    return [box(trans(0, ty - 0.1, z), (w, 0.2, d), col), box(trans(0, (ty - 0.2) / 2, z), (0.2, ty - 0.2, 0.2), METAL)]


def tears(st, p):
    out = []
    for sd in ('l', 'r'):
        e = np.array(T.eye_world(st, p, sd))
        d = np.array(T.eye_out(st, p, sd))
        for i in range(4):
            c = e + d * (0.12 + 0.16 * i) + np.array([0, 0.04 * i - 0.02 * i * i, 0])
            out.append(box(trans(*c) @ rot_z(20 * i) @ rot_x(30 * i), (0.07 - 0.008 * i,) * 3, (70, 170, 255),
                           unlit=True, cast=False))
    return out


if 'lineup' in ARGS:
    W, H = 2400, 900
    R = Renderer(W, H)
    xs = [(i - (len(NEW) - 1) / 2) * 2.0 for i in range(len(NEW))]
    cam = {'pos': (0, 3.8, 42), 'target': (0, 3.5, 0), 'fov': 14}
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
    ImageDraw.Draw(out).text((12, 25), 'CHOKE STYLES (front / 3-4)', font=font(30), fill=(255, 255, 255), anchor='lm')
    for i, im in enumerate(rows):
        out.paste(im, (0, 50 + i * H))
    out.save(HERE + '/choke_tmp_lineup.png')

if 'faces' in ARGS:
    TW, TH = 400, 400
    R = Renderer(TW, TH)
    tiles = []
    F = [('choke_k 0 (eyes_huge)', MS, {'eyes_huge': 1.0, 'face': 'worried'}),
         ('choke_k .5 + clamp', MS, T.choke_face(0.5)),
         ('choke_k 1 (THE keyframe)', MS, T.choke_face(1.0)),
         ('choke 1 + tears + vibrate', MS, T.apply_vibrate(T.choke_face(1.0), 0.13)),
         ('choke 1 cold brows', MS, T.choke_face(1.0, 'cold', huge=0)),
         ('mouth_clamp only', MS, {'mouth_clamp': 1.0, 'face': 'worried'}),
         ('eyes_huge .5 (pop)', MS, {'eyes_huge': 0.5}),
         ('cold', MS, {'face': 'cold'}),
         ('dying', MS, {'face': 'dying', 'choke_k': 0.35}),
         ('dying mouth_open .9', MS, {'face': 'dying', 'mouth_open': 0.9, 'choke_k': 0.35}),
         ('smug_shades', MS, {'face': 'smug_shades'}),
         ('mustache_big (hoodie)', MH, {'mustache_big': True, 'face': 'deadpan'}),
         ('mustache_big + choke', MH, dict(T.choke_face(1.0), mustache_big=True)),
         ('date (coy default)', 'date', {}),
         ('date scream_big', 'date', {'face': 'scream_big'}),
         ('chef swear', 'chef', {}),
         ('chef swear mouth .3', 'chef', {'mouth_open': 0.3}),
         ('waiter', 'waiter', {'face': 'shocked'}),
         ('busboy2 grit', 'busboy2', {'face': 'grit'}),
         ('fed (shades + ear)', 'fed', {}),
         ('handler', 'handler', {}),
         ('handler 3/4 earpiece', 'handler', {}),
         ('hazmat3', 'hazmat3', {}),
         ('date sunglasses key', 'date', {'sunglasses': True, 'face': 'coy'})]
    for lab, st, p in F:
        hc = T.head_center(st, p)
        it = T.avatar_items(st, p)
        if 'tears' in lab:
            it += tears(st, p)
        yw = 14 if 'earpiece' not in lab else 60
        tiles.append((lab, R.render(fr(it, orbit(hc, (2.5 if st == 'chef' else 2.2) * T.head_size(st, p) / 1.1, yw, 0.05, 30)
                                       if st != 'chef' else orbit(np.array(hc) + [0, 0.35, 0], 3.1 * T.head_size(st, p) / 1.1, 14, 0.05, 30),
                                       hc, 4))))
    grid(tiles, 6, TW, TH, title='FACES (choke states, new expressions, accessories)').save(HERE + '/choke_tmp_faces.png')

if 'poses' in ARGS:
    TW, TH = 400, 600
    R = Renderer(TW, TH)
    tiles = []

    def tile(name, items, cam, c=(0, 2, 0)):
        tiles.append((name, R.render(fr(items, cam, c, 10))))
    # date_sit: Milo + date
    pm = T.date_sit({'pos': (0, 0, -1.3), 'face': 'happy'}, style=MS)
    pd = T.date_sit({'pos': (0, 0, 1.3), 'yaw': 180}, style='date')
    tile('date_sit (Milo + date)', T.avatar_items(MS, pm) + T.avatar_items('date', pd) + chair(0, -1.3) +
         chair(M=trans(0, 0, 1.3) @ rot_y(180)) + table(0, 2.45, 1.4, 1.4), orbit((0, 3.0, 0), 15, 75, 1.5, 34))
    p = T.flip_back({'pos': (0, 0, 0)}, 0.55)
    tile('flip_back k .55', T.avatar_items('date', p) + chair(M=T.tip_chair_frame({'pos': (0, 0, 0)}, 0.75)),
         orbit((0, 3.0, -1.5), 16, 80, 1.0, 34))
    p = T.flop_point({'pos': (0, 0, 0)}, t=0.1, style=MS)
    p = dict(p, choke_k=0.4)
    tile('flop_point', T.avatar_items(MS, p) + chair(0, 0) + table(1.3, 2.45, 2.2, 2.0), orbit((0.3, 3.0, 1.0), 12, 15, 2.2, 34))
    p = T.carried({}, center=(0, 3.2, 0), t=0.1)
    hf = T.hug_frame('chef', p)
    tile('carried (chef + butter)', T.avatar_items('chef', p) + [box(hf @ trans(0, 0.1, 0.05), (0.8, 2.0, 0.7), (252, 222, 90))],
         orbit((0, 3.3, 0), 15, 75, 3.0, 34))
    p = T.carry_side({'yaw': 0}, t=0.15, style='fed')
    c = (np.array(T.hand_world('fed', p, 'l')) + T.hand_world('fed', p, 'r')) / 2
    tile('carry_side (fed)', T.avatar_items('fed', p) + [box(trans(*(c + [0, 0, 1.4])), (0.5, 0.3, 2.8), (250, 250, 250))],
         orbit((0, 2.8, 0.6), 13, 60, 0.8, 34))
    p = T.stretcher_recline({'pos': (0, 1.6, 0), 'choke_k': 0.25}, MS)
    M = T.hand_upright(MS, p, 'r', tilt=40)
    tile('stretcher_recline + can', T.avatar_items(MS, p) + [box(trans(0, 1.45, 0.4), (1.4, 0.3, 4.8), (240, 240, 244)),
         box(M @ trans(0, 0.05, 0), (0.24, 0.42, 0.24), (60, 200, 90))], orbit((0, 2.6, 0.6), 12, 70, 1.6, 34))
    p = T.slap_down({}, 1.0, 2.45, 'fed')
    h = np.array(T.hand_world('fed', p, 'r'))
    tile('slap_down k1 (fed)', T.avatar_items('fed', p) + table(1.2, 2.45, 2.6, 1.6, METAL) +
         [box(trans(h[0], 2.48, h[2]), (0.9, 0.1, 1.2), (210, 30, 40))], orbit((0, 3.0, 0.6), 13, 55, 1.4, 34))
    p = T.slap_down({}, 0.0, 2.45, 'fed')
    tile('slap_down k0', T.avatar_items('fed', p) + table(1.2, 2.45, 2.6, 1.6, METAL), orbit((0, 3.2, 0.6), 13, 55, 1.4, 34))
    p = T.scribble({'pos': (0, 0, 0), 'face': 'nervous'}, 0.1, style=MS)
    Pm = T.pen_frame(MS, p)
    tile('scribble + giant pen', T.avatar_items(MS, p) + chair(0, 0) + table(1.2, 2.45, 2.4, 1.6, METAL) +
         [box(Pm @ trans(0, 0.3, 0), (0.12, 1.3, 0.12), (30, 60, 200))], orbit((0, 3.2, 0.5), 12, -35, 2.4, 34))
    p = T.shrug({'face': 'nervous'}, 1.0)
    tile('shrug (existing)', T.avatar_items(MS, p), orbit((0, 3.2, 0), 11, 20, 0.6, 34))
    p = T.stamp({}, 0.0, 2.45, 'fed2')
    tile('stamp k0 (raised)', T.avatar_items('fed2', p) + table(1.2, 2.45, 2.6, 1.6, METAL), orbit((0, 3.4, 0.6), 14, 55, 1.4, 34))
    p = T.stamp({}, 1.0, 2.45, 'fed2')
    tile('stamp k1 (slam)', T.avatar_items('fed2', p) + table(1.2, 2.45, 2.6, 1.6, METAL), orbit((0, 3.0, 0.6), 13, 55, 1.4, 34))
    tgt = (0.3, 1.6, 1.5)
    p = T.set_down({}, 1.0, tgt, 'handler')
    M = T.hand_upright('handler', p, 'r')
    tile('set_down glass (handler)', T.avatar_items('handler', p) + [box(trans(0.3, 0.8, 1.5), (1.4, 1.6, 1.2), (190, 150, 100)),
         box(M @ trans(0, -0.02, 0), (0.22, 0.4, 0.22), (190, 230, 250), alpha=0.7)], orbit((0, 2.6, 0.6), 13, 60, 1.0, 34))
    p = T.chair_sit_plain({'mustache_big': True, 'face': 'deadpan'})
    tile('chair_sit_plain (hoodie)', T.avatar_items(MH, p) + chair(0, 0), orbit((0, 3.0, 0), 12, 25, 1.0, 34))
    p = T.tipped_back(dict(T.choke_face(1.0), pos=(0, 0, 0), mustache_big=True), 1.0)
    tile('tipped_back k1', T.avatar_items(MH, p) + chair(M=T.tip_chair_frame({'pos': (0, 0, 0)}, 1.0)),
         orbit((0, 1.2, -2.0), 14, 90, 3.0, 34))
    p = T.tipped_back({'pos': (0, 0, 0), 'face': 'shocked'}, 0.5)
    tile('tipped_back k.5', T.avatar_items(MH, p) + chair(M=T.tip_chair_frame({'pos': (0, 0, 0)}, 0.5)),
         orbit((0, 2.2, -0.5), 12, 70, 1.5, 34))
    p = T.tactical_crouch({'face': 'cold'}, style='handler')
    out = []
    for Mg in T.pistol_frames('handler', p):
        out += [box(Mg @ trans(0, 0.06, 0.2), (0.09, 0.14, 0.42), (30, 30, 34)), box(Mg @ trans(0, -0.08, 0.02), (0.08, 0.22, 0.1), (50, 50, 56))]
    tile('tactical_crouch (handler)', T.avatar_items('handler', p) + out, orbit((0, 2.4, 0), 12, 65, 1.0, 34))
    tile('tactical_crouch front', T.avatar_items('handler', p) + out, orbit((0, 2.6, 0), 12, 20, 0.6, 34))
    p = T.storm_in({}, 0.2)
    tile('storm_in (hazmat3)', T.avatar_items('hazmat3', p), orbit((0, 2.7, 0), 13, 60, 0.6, 34))
    p = T.missile({'yaw': 90}, center=(0, 2.4, 0))
    tile('missile busboy (existing)', T.avatar_items('busboy1', p), orbit((0, 2.4, 0), 13, 30, 1.0, 34))
    p = T.flung({}, 0.15, center=(0, 3.0, 0))
    tile('flung waiter (existing)', T.avatar_items('waiter', p), orbit((0, 3.0, 0), 13, 30, 0.6, 34))
    p = T.apply_vibrate(dict(T.date_sit({'pos': (0, 0, 0)}, style=MS), **T.choke_face(1.0)), 0.2)
    tile('choke seated + vibrate', T.avatar_items(MS, p) + tears(MS, p) + chair(0, 0) + table(1.3, 2.45, 2.0, 1.4),
         orbit((0, 4.2, 0), 6, 20, 0.5, 34))
    grid(tiles, 8, TW, TH, title='POSES').save(HERE + '/choke_tmp_poses.png')

if all(os.path.exists(HERE + '/choke_tmp_%s.png' % k) for k in ('lineup', 'faces', 'poses')):
    ims = [Image.open(HERE + '/choke_tmp_%s.png' % k) for k in ('lineup', 'faces', 'poses')]
    W = max(i.width for i in ims)
    out = Image.new('RGB', (W, sum(i.height for i in ims)), (30, 30, 36))
    y = 0
    for i in ims:
        out.paste(i, ((W - i.width) // 2, y)); y += i.height
    out.save(HERE + '/choke_sheet.png')
