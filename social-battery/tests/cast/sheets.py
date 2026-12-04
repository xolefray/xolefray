"""CAST agent contact sheets.  python3 tests/cast/sheets.py [lineup faces poses frozen crowd] [--full]"""
import math
import sys

ROOT = '/home/user/xolefray/social-battery'
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import avatar as A
import cast as C
from engine import Renderer, project
from world import look

OUT = ROOT + '/tests/cast/'
FULL = '--full' in sys.argv
_R = {}


def R(w, h):
    if (w, h) not in _R:
        _R[(w, h)] = Renderer(w, h)
    return _R[(w, h)]


def font(n):
    try:
        return ImageFont.truetype('DejaVuSans-Bold.ttf', n)
    except OSError:
        return ImageFont.load_default(n)


def floor(c=(214, 216, 226), size=200, y=0.0):
    return [{'kind': 'box', 'size': (size, 0.2, size), 'color': c, 'bevel': False, 'pos': (0, y - 0.1, 0)}]


def marker(p, col=(255, 30, 30), r=0.13):
    return {'kind': 'sphere', 'radius': r, 'color': col, 'pos': tuple(p), 'emit': 1.0, 'cast': False}


def frame(cam, items, center=(0, 0, 0), radius=20):
    return {'cam': cam, 'items': items, **look('day', center=center, radius=radius)}


def label(img, text, xy=(6, 4), size=16):
    d = ImageDraw.Draw(img)
    f = font(size)
    bb = d.textbbox(xy, text, font=f)
    d.rectangle((bb[0] - 4, bb[1] - 3, bb[2] + 4, bb[3] + 3), fill=(20, 20, 24))
    d.text(xy, text, font=f, fill=(255, 236, 80))


def grid(cells, cols, pad=6, bg=(30, 30, 34)):
    w, h = cells[0].size
    rows = (len(cells) + cols - 1) // cols
    sh = Image.new('RGB', (cols * w + (cols + 1) * pad, rows * h + (rows + 1) * pad), bg)
    for i, im in enumerate(cells):
        r, c = divmod(i, cols)
        sh.paste(im, (pad + c * (w + pad), pad + r * (h + pad)))
    return sh


# ------------------------------------------------------------------ lineup
NEW = ['milo', 'maya', 'kevin', 'teacher', 'blondie', 'carry1', 'carry2'] + C.STUDENTS


def lineup():
    rows = [NEW[:10], NEW[10:]]
    W, H = (2000, 760) if FULL else (1400, 532)
    ims = []
    for row in rows:
        items = floor()
        n = len(row)
        xs = [(i - (n - 1) / 2) * 3.6 for i in range(n)]
        for x, k in zip(xs, row):
            items += A.avatar_items(k, {'pos': (x, 0, 0), 'yaw': 0})
            print(k, len(A.avatar_items(k, {})), 'items')
        cam = {'pos': (0, 4.2, 60), 'target': (0, 3.0, 0), 'fov': 18.5}
        im = R(W, H).render(frame(cam, items, (0, 0, 0), 40))
        d = ImageDraw.Draw(im)
        f = font(int(H * 0.04))
        for x, k in zip(xs, row):
            px, py, _ = project(cam, (x, -0.2, 0), W, H)
            d.text((px, py + 8), k, font=f, fill=(20, 20, 30), anchor='mt')
        ims.append(im)
    sh = Image.new('RGB', (W, H * 2), (0, 0, 0))
    sh.paste(ims[0], (0, 0))
    sh.paste(ims[1], (0, H))
    sh.save(OUT + 'lineup.png')
    # silhouette check: tiny black shapes of milo / maya / kevin
    cells = []
    for k in ('milo', 'maya', 'kevin', 'teacher'):
        items = A.avatar_items(k, {'pos': (0, 0, 0), 'yaw': 30})
        im = R(160, 220).render({'cam': {'pos': (0, 3, 22), 'target': (0, 2.9, 0), 'fov': 18}, 'items': items,
                                 'sky': (255, 255, 255), 'light': {'dir': (0, -1, 0), 'ambient': 0.0, 'key': 0.0}})
        cells.append(im)
    grid(cells, 4).save(OUT + 'silhouettes.png')


# ------------------------------------------------------------------ faces
def faces():
    S = 300 if FULL else 220
    spec = []
    for k in ('milo', 'maya'):
        for f in ('off', 'squint', 'hopeful', 'tired_laugh', 'sing', 'pinpoint'):
            spec.append((k, {'face': f}, '%s %s' % (k, f)))
        spec.append((k, {'face': 'off', 'mouth': 0.5}, '%s off m0.5' % k))
        spec.append((k, {'face': 'off', 'mouth': 0.5, 'desat': 1.0}, '%s off+desat' % k))
    spec += [('maya', {}, 'maya default'), ('maya', {'face': 'laugh'}, 'maya laugh'),
             ('kevin', {}, 'kevin default'), ('kevin', {'face': 'evil_grin'}, 'kevin evil_grin'),
             ('teacher', {}, 'teacher talk'), ('blondie', {}, 'blondie (off)'),
             ('maya', {'face': 'squint', 'look': (1, 0)}, 'maya squint look r'),
             ('milo', {'face': 'hopeful', 'flush': 0.6}, 'milo hopeful flush.6')]
    cells = []
    for k, pz, name in spec:
        p = dict(pz, pos=(0, 0, 0))
        hc = A.head_center(k, p)
        cam = {'pos': (hc[0] + 0.6, hc[1] + 0.3, hc[2] + 5.6), 'target': (hc[0], hc[1] + 0.12, hc[2]), 'fov': 22}
        im = R(S, S).render(frame(cam, floor() + A.avatar_items(k, p), hc, 10))
        label(im, name, size=int(S * 0.055))
        cells.append(im)
    grid(cells, 8).save(OUT + 'faces.png')


# ------------------------------------------------------------------ poses
def bench(seat_y, x0=-3.0, x1=6.0, z0=-1.0, z1=1.0, col=(176, 120, 72)):
    return [{'kind': 'box', 'size': (x1 - x0, seat_y, z1 - z0), 'color': col, 'bevel': True,
             'pos': ((x0 + x1) / 2, seat_y / 2, (z0 + z1) / 2)}]


def pose_cell(k, p, name, cam=None, extra=(), W=None, H=None, style_items=None):
    W = W or (480 if FULL else 330)
    H = H or (560 if FULL else 385)
    items = floor() + list(extra)
    items += style_items if style_items is not None else A.avatar_items(k, p)
    tops = [] if style_items is not None else [A.head_top(k, p)]
    peaks = [] if style_items is not None else [A.head_peak(k, p)]
    for t in tops:
        items.append(marker(t))
    for t in peaks:
        items.append(marker(t, (40, 220, 255), 0.1))
    if cam is None:
        hc = A.head_center(k, p)
        c = np.array(p.get('pos', (0, 0, 0)), float)
        tgt = (c[0], 2.6, c[2])
        cam = {'pos': (c[0] + 5.5, 4.6, c[2] + 13.0), 'target': tgt, 'fov': 34}
    im = R(W, H).render(frame(cam, items, cam['target'], 20))
    label(im, name, size=int(H * 0.04))
    return im


def poses():
    cells = []
    O = {'pos': (0, 0, 0)}
    T = 0.13
    L = [('milo', A.crawl(dict(O, face='squint'), T), 'crawl t (side)'),
         ('milo', A.crawl(dict(O, face='squint', yaw=0), T), 'crawl front-low'),
         ('milo', A.crouch(dict(O, face='squint')), 'crouch k1'),
         ('milo', A.crouch(dict(O, face='squint'), 0.5), 'crouch k.5'),
         ('maya', A.sit(dict(O, face='soft_smile'), 1.6), 'sit seat 1.6'),
         ('milo', A.hide_face(dict(O)), 'hide_face'),
         ('kevin', A.cup_shout(dict(O)), 'cup_shout r'),
         ('kevin', A.point_at(dict(O, face='sly_grin'), 'r', 30, 10), 'point_at r y30 p10'),
         ('stu3', A.clap(dict(O, face='sing'), 0.0), 'clap t0 (contact)'),
         ('stu3', A.clap(dict(O, face='sing'), 0.23), 'clap t.23 (open)'),
         ('milo', A.sneak(dict(O, face='squint'), 0.3), 'sneak'),
         ('milo', A.skid(dict(O, face='panic', yaw=60)), 'skid k1'),
         ('milo', A.hold_phone(dict(O, face='hopeful')), 'hold_phone'),
         ('milo', A.back_to_wall(dict(O, face='squint')), 'back_to_wall'),
         ('milo', A.frozen_wave(dict(O, yaw=-20)), 'frozen_wave'),
         ('blondie', A.plank(dict(O), pitch=-90, y=0.0), 'plank face-up y=0'),
         ('teacher', dict(A.walk(dict(O, prop_l='clipboard'), 0.2), arm_l=(60, -10)), 'teacher walk+clip'),
         ('milo', A.plank(dict(O), pitch=-35), 'plank topple -35')]
    for k, p, n in L:
        cam = None
        if n == 'crawl front-low':
            hc = A.head_center(k, p)
            cam = {'pos': (hc[0] + 1.5, 1.1, hc[2] + 7.5), 'target': (hc[0], 0.9, hc[2] - 1.5), 'fov': 36}
        if n.startswith('crawl t'):
            cam = {'pos': (13, 3.5, 3.0), 'target': (0, 0.8, 2.6), 'fov': 36}
        if n.startswith('plank face'):
            cam = {'pos': (9, 5.5, 4.0), 'target': (0, 0.6, 0), 'fov': 34}
        ex = bench(1.6, -1.5, 1.5, -0.6, 0.6) if n.startswith('sit') else ()
        cells.append(pose_cell(k, p, n, cam, extra=ex))
    # carry recipe
    for t, n in ((0.0, 'carry t0'), (0.3, 'carry t.3 side')):
        pa, pb, pk = A.carry_plank((0, 0, 0), yaw=90, t=t)
        it = A.avatar_items('carry1', pa) + A.avatar_items('carry2', pb) + A.avatar_items('blondie', pk)
        it += [marker(A.head_top('blondie', pk)), marker(A.head_peak('blondie', pk), (40, 220, 255), 0.1)]
        cam = ({'pos': (5, 10, 12), 'target': (0, 2.8, 0), 'fov': 40} if t == 0 else
               {'pos': (0.5, 4.0, 17), 'target': (0, 2.8, 0), 'fov': 40})
        cells.append(pose_cell(None, None, n, cam, style_items=it))
    # tip over on a bench
    seat = 1.6
    for kk in (0.0, 0.5, 1.0):
        p = A.tip_over({'pos': (0, 0, 0), 'face': 'off', 'desat': kk}, kk, seat, 'r')
        cam = {'pos': (2.2, 4.6, 12.5), 'target': (1.8, 2.4, 0.8), 'fov': 38}
        cells.append(pose_cell('maya', p, 'tip_over k%.1f' % kk, cam, extra=bench(seat)))
    grid(cells, 6).save(OUT + 'poses.png')
    # numeric report
    for k, p, n in L:
        print('%-22s head_top %s  head_peak %s' % (n, np.round(A.head_top(k, p), 2), np.round(A.head_peak(k, p), 2)))
    for kk in (0, 0.5, 1):
        p = A.tip_over({'pos': (0, 0, 0)}, kk, seat, 'r')
        print('tip k', kk, 'head_top', np.round(A.head_top('maya', p), 2), 'peak', np.round(A.head_peak('maya', p), 2))
    pa, pb, pk = A.carry_plank((0, 0, 0), yaw=90, t=0)
    print('carry plank centre', np.round(pk['pos'], 2), 'head_top', np.round(A.head_top('blondie', pk), 2),
          'peak', np.round(A.head_peak('blondie', pk), 2))


# ------------------------------------------------------------------ frozen
def frozen():
    W, H = (420, 620) if FULL else (300, 440)
    cells = []
    for k in ('milo', 'maya', 'kevin'):
        for p, n in (({}, 'normal'), (A.freeze({}, 1.0), 'desat1 + off'),
                     (A.freeze({}, 1.0, 0.5), 'frozen mid-word')):
            p = dict(p, pos=(0, 0, 0), yaw=18)
            cam = {'pos': (2.5, 4.0, 13), 'target': (0, 2.8, 0), 'fov': 30}
            cells.append(pose_cell(k, p, '%s %s' % (k, n), cam, W=W, H=H))
    for k in ('milo', 'maya'):
        for f in (0.0, 0.5, 1.0):
            p = {'pos': (0, 0, 0), 'yaw': 18, 'flush': f, 'face': 'pinpoint' if f > 0.7 else 'nervous_smile'}
            cam = {'pos': (2.5, 4.0, 13), 'target': (0, 2.8, 0), 'fov': 30}
            cells.append(pose_cell(k, p, '%s flush %.1f' % (k, f), cam, W=W, H=H))
    grid(cells, 6).save(OUT + 'frozen.png')


# ------------------------------------------------------------------ crowd
def crowd():
    W, H = (1080, 1920) if FULL else (540, 960)
    styles = C.STUDENTS + ['carry1', 'carry2'] + ['stu%d' % i for i in (3, 7, 10, 1, 5, 12)]
    faces = ['sing', 'sing', 'laugh', 'sing', 'smile_big']
    items = floor((206, 214, 226))
    t = 0.37
    N = len(styles)
    front = list(range(8))
    for i, k in enumerate(styles):
        if i < 8:
            a = math.radians(-165 + 150 * i / 7)
            r = 7.5
        else:
            a = math.radians(-170 + 160 * (i - 8) / 11)
            r = 11.0
        x, z = r * math.cos(a), r * math.sin(a)
        yaw = math.degrees(math.atan2(-x, -z))
        p = A.clap({'pos': (x, 0, z), 'yaw': yaw, 'face': faces[i % 5]}, t + 0.11 * i)
        items += A.avatar_items(k, p)
    mp = {'pos': (0, 0, 0), 'yaw': 0, 'face': 'pinpoint', 'flush': 0.6, 'arm_l': (10, 12), 'arm_r': (10, 12)}
    items += A.avatar_items('milo', mp)
    cam = {'pos': (0, 12.0, 27.0), 'target': (0, 4.6, -3.5), 'fov': 42}
    im = R(W, H).render(frame(cam, items, (0, 0, -2), 25))
    d = ImageDraw.Draw(im)
    s = W / 1080
    d.rectangle((0, 480 * s, W, 700 * s), outline=(255, 0, 255), width=2)
    hx, hy, _ = project(cam, A.head_top('milo', mp), W, H)
    d.ellipse((hx - 6, hy - 6, hx + 6, hy + 6), outline=(255, 0, 0), width=3)
    im.save(OUT + ('crowd_full.png' if FULL else 'crowd.png'))
    print('crowd items', len(items))


if __name__ == '__main__':
    which = [a for a in sys.argv[1:] if not a.startswith('--')] or ['lineup', 'faces', 'poses', 'frozen', 'crowd']
    for w in which:
        globals()[w]()
        print('done', w)
