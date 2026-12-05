"""Contact sheets for bar99.py.

    python3 tests/bar/sheet.py [2d|track|3d|all]   -> tests/bar/out/*.png

2D overlays are drawn at 1080x1920 over rendered town frames (cached in out/bg_*.png) and shown at half size.
"""
import os
import sys
import time

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, ROOT)

import overlay as _ov  # noqa: E402
import bar99  # noqa: E402

OUT = os.path.join(HERE, 'out')
os.makedirs(OUT, exist_ok=True)
_R = {}


def renderer(w, h):
    if (w, h) not in _R:
        from engine import Renderer
        _R[(w, h)] = Renderer(w=w, h=h)
    return _R[(w, h)]


def town():
    import set_town
    return list(set_town.town_items())


def crowd_items(look_up=True):
    import avatar
    styles = ['t1', 't2', 'milo', 't3', 't4', 't5']
    out = []
    for i, (p, y) in enumerate(zip(bar99.SKY['crowd'], bar99.SKY['crowd_yaw'])):
        pose = {'pos': p, 'yaw': y, 'head_pitch': -38.0 if look_up else 0.0, 'face': 'shocked',
                'arm_r': (20, 10), 'arm_l': (10, 8)}
        out += avatar.avatar_items(styles[i], pose)
    return out


def look(**kw):
    import world
    return world.look('day', center=(0, 0, 4), radius=40, **kw)


def bg(name):
    """1080x1920 rendered town background (cached on disk)."""
    import set_town
    path = os.path.join(OUT, 'bg_%s.png' % name)
    if os.path.exists(path):
        return Image.open(path).convert('RGB')
    cams = {'street': set_town.CAMS['street_wide'], 'yard': set_town.CAMS['yard_medium'],
            'sky': bar99.CAMS['sky']}
    img = renderer(1080, 1920).render({'cam': cams[name], 'items': town(), **look()})
    img.save(path)
    return img


def tag(im, text):
    out = Image.new('RGB', (im.width, im.height + 26), (20, 20, 30))
    out.paste(im, (0, 26))
    ImageDraw.Draw(out).text((6, 3), text, font=_ov._font(19, 800), fill=(255, 226, 58))
    return out


def guides(im, k=1.0):
    d = ImageDraw.Draw(im)
    for y, c in ((160, (255, 0, 255)), (480, (0, 255, 255)), (700, (0, 255, 255)), (1590, (255, 0, 255))):
        d.line([(0, y * k), (im.width, y * k)], fill=c, width=1)
    d.line([(950 * k, 0), (950 * k, im.height)], fill=(255, 0, 255), width=1)
    return im


def sheet(name, cells, cols):
    tiles = [tag(im, lab) for lab, im in cells]
    w, h = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    S = Image.new('RGB', (cols * (w + 6) + 6, rows * (h + 6) + 6), (30, 30, 30))
    for i, tl in enumerate(tiles):
        S.paste(tl, (6 + (i % cols) * (w + 6), 6 + (i // cols) * (h + 6)))
    p = os.path.join(OUT, name + '.png')
    S.save(p)
    print('wrote', p, S.size)
    return p


def half(im):
    return im.resize((im.width // 2, im.height // 2), Image.LANCZOS)


# ---------------------------------------------------------------------------- 2D
def sheet_2d():
    B = bg('street')
    Y = bg('yard')
    cells = []
    # bars at 4 widths, pct 97/98/99 at three t values
    for ti, t in enumerate((0.0, 0.13, 0.37)):
        im = B.copy()
        y = 230
        for w in (160, 260, 360, 560):
            for j, pct in enumerate((97, 98, 99)):
                if w == 560 and j != 2:
                    continue
                x = 60 + w / 2 + j * (w + 40) if w < 560 else 540
                if w == 360 and j == 2:
                    continue
                im = bar99.draw(im, {'kind': 'bar', 'xy': (x, y), 'w': w, 'pct': pct, 't': t})
            y += {160: 150, 260: 190, 360: 0, 560: 0}[w]
            if w == 360:
                im = bar99.draw(im, {'kind': 'bar', 'xy': (260, 810), 'w': 360, 'pct': 98, 't': t})
                im = bar99.draw(im, {'kind': 'bar', 'xy': (700, 810), 'w': 360, 'pct': 99, 't': t,
                                     'label': 'DAY 4'})
                y = 1150
        cells.append(('bar 160/260/360/560 pct97-99 t=%.2f' % t, half(guides(im))))
    for t in (0.0, 0.15, 0.6):
        im = Y.copy()
        im = bar99.draw(im, {'kind': 'bar', 'xy': (400, 860), 'w': 360, 'pct': 100, 't': t,
                             'pointer': (560, 1180), 'label': 'HOOP'})
        im = bar99.draw(im, {'kind': 'bar', 'xy': (300, 1400), 'w': 200, 'pct': 100, 't': t})
        im = bar99.draw(im, {'kind': 'bar', 'xy': (700, 1400), 'w': 300, 'pct': 99, 't': t,
                             'tick_from': 95, 'pointer': (820, 1560)})
        cells.append(('100 t=%.2f (+tick 95->99 right)' % t, half(guides(im))))
    for t in (0.0, 1.0):
        im = B.copy()
        im = bar99.draw(im, {'kind': 'title', 't': t})
        im = _ov.draw_caption(im, 'In this town, everything stops at *99%*')
        cells.append(('title t=%.1f + caption' % t, half(guides(im))))
    for t in (0.3, 1.45):
        im = Y.copy()
        im = bar99.draw(im, {'kind': 'download', 'xy': (540, 1180), 't': t, 'w': 620,
                             'buzz': t - 1.35})
        cells.append(('download t=%.2f' % t, half(guides(im))))
    return sheet('sheet_2d', cells, cols=5)


# ---------------------------------------------------------------------------- tracking
def sheet_track():
    import engine
    marker = (16.0, 3.2, -6.0)
    cams = [{'pos': (16.0, 3.6, 9.0), 'target': (16.0, 3.6, -5.4), 'fov': 44},
            {'pos': (4.0, 6.0, 8.0), 'target': (14.0, 2.6, -6.0), 'fov': 50},
            {'pos': (26.0, 1.2, 2.0), 'target': (16.0, 4.0, -6.0), 'fov': 60}]
    items = town() + [{'kind': 'sphere', 'radius': 0.35, 'pos': marker, 'color': (255, 30, 200), 'emit': 0.8},
                      {'kind': 'box', 'size': (0.08, 3.2, 0.08), 'pos': (16.0, 1.6, -6.0), 'color': (40, 40, 40)}]
    cells = []
    for i, cam in enumerate(cams):
        img = renderer(1080, 1920).render({'cam': cam, 'items': items, **look()})
        ov = bar99.sticker(cam, marker, 0.2, pct=99, w=300, dy=-170, label='DAY 4')
        if ov:
            img = bar99.draw(img, ov)
        px, py, _ = engine.project(cam, marker)
        d = ImageDraw.Draw(img)
        d.ellipse([px - 14, py - 14, px + 14, py + 14], outline=(0, 255, 0), width=3)
        cells.append(('track cam %d %s' % (i, 'ok' if ov else 'None'), half(guides(img))))
    return sheet('sheet_track', cells, cols=3)


# ---------------------------------------------------------------------------- 3D
def sheet_3d(w=540, h=960):
    R = renderer(w, h)
    base = town()
    crowd = crowd_items()
    cells = []
    times = []

    def shot(label, cam, items, post=None):
        lk = look() if post is None else look(post=post)
        t0 = time.time()
        img = R.render({'cam': cam, 'items': base + crowd + items, **lk})
        times.append(time.time() - t0)
        cells.append(('%s (%d it)' % (label, len(items)), guides(img, w / 1080.0)))

    C = bar99.CAMS
    for t in (0.30, 1.37):
        shot('crowd 99 t=%.2f' % t, C['crowd'], bar99.sky_bar(99, t))
    for t in (0.30, 1.37):
        shot('sky 99 t=%.2f' % t, C['sky'], bar99.sky_bar(99, t))
    shot('sky 99 glitch', C['sky'], bar99.sky_bar(99, 0.5, glitch=1.0))
    shot('sky_wide 99', C['sky_wide'], bar99.sky_bar(99, 0.8))
    post = {'bloom': 0.45, 'vignette': 0.1, 'grade': (255, 255, 255), 'saturation': 1.1}
    shot('sky 100 t=0.1', C['sky'], bar99.sky_bar(100, 0.1), post)
    shot('sky 100 t=0.9', C['sky'], bar99.sky_bar(100, 0.9), post)
    shot('crowd_front 100', C['crowd_front'], bar99.sky_bar(100, 0.9), post)
    for s in (0.1, 0.4, 1.0, 1.8):
        shot('sky shatter %.1f' % s, C['sky'], bar99.sky_bar(100, 0, shatter=s), post)
    for s in (0.4, 1.0):
        shot('sky_wide shatter %.1f' % s, C['sky_wide'], bar99.sky_bar(100, 0, shatter=s), post)
    print('render times', ' '.join('%.2f' % x for x in times))
    return sheet('sheet_3d', cells, cols=5)


def final_still():
    R = renderer(1080, 1920)
    items = town() + crowd_items() + bar99.sky_bar(99, 0.3)
    t0 = time.time()
    img = R.render({'cam': bar99.CAMS['sky'], 'items': items, **look()})
    dt = time.time() - t0
    img = _ov.draw_caption(img, 'Finish one thing to a *hundred percent*,')
    p = os.path.join(OUT, 'final_sky_1080.png')
    img.save(p)
    items = town() + crowd_items() + bar99.sky_bar(100, 0, shatter=1.0)
    t0 = time.time()
    img = R.render({'cam': bar99.CAMS['sky'], 'items': items,
                    **look(post={'bloom': 0.45, 'vignette': 0.1, 'grade': (255, 255, 255), 'saturation': 1.1})})
    dt2 = time.time() - t0
    img.save(os.path.join(OUT, 'final_shatter_1080.png'))
    print('1080 render: sky %.2f s, shatter %.2f s (%d items)' % (dt, dt2, len(items)))


def determinism():
    a = bar99.sky_bar(100, 0, shatter=0.7)
    b = bar99.sky_bar(100, 0, shatter=0.7)
    assert repr([(i['kind'], i.get('m', i.get('pos'))) for i in a]) == \
        repr([(i['kind'], i.get('m', i.get('pos'))) for i in b])
    im = Image.new('RGB', (540, 960), (90, 150, 220))
    o = {'kind': 'bar', 'xy': (300, 800), 'w': 360, 'pct': 99, 't': 0.77}
    assert bar99.draw(im, o).tobytes() == bar99.draw(im, o).tobytes()
    print('deterministic ok; max items', max(len(bar99.sky_bar(100, 0, shatter=s))
                                             for s in (0.05, 0.1, 0.2, 0.4, 0.7, 1.0, 1.8, 2.5)))


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('2d', 'all'):
        sheet_2d()
    if what in ('track', 'all'):
        sheet_track()
    if what in ('3d', 'all'):
        sheet_3d()
    if what in ('final', 'all'):
        final_still()
    if what in ('det', 'all'):
        determinism()
