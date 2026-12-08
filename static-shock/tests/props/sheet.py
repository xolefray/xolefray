"""props_ss test sheet: every prop with its key kw states, labelled.
python3 /home/user/xolefray/static-shock/tests/props/sheet.py -> tests/props/sheet.png
(also writes van_1080x1920.png, glass_box_1080x1920.png for the final-size check)"""
import math
import os
import sys
import time

ROOT = '/home/user/xolefray/static-shock'
HERE = os.path.join(ROOT, 'tests', 'props')
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans, mat_trs
import props_ss as SS

TW, TH = 432, 768
LAB = 40
COLS = 6

SKY = {'top': (120, 186, 246), 'horizon': (214, 234, 252), 'bottom': (200, 220, 236)}
LIGHT = {'dir': (0.6, -1.0, -0.35), 'ambient': 0.62, 'key': 0.45}
POST = {'bloom': 0.25, 'vignette': 0.2, 'saturation': 1.08}


def cam_at(target, dist, az=35.0, el=18.0, fov=40.0):
    a, e = math.radians(az), math.radians(el)
    off = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)]) * dist
    pos = np.asarray(target, float) + off
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': fov}


def frame(items, target, dist, az=35.0, el=18.0, fov=40.0):
    ground = {'kind': 'box', 'size': (60.0, 0.3, 60.0), 'color': (196, 204, 186), 'bevel': False,
              'cast': False, 'm': trans(0, -0.15, 0)}
    return {'cam': cam_at(target, dist, az, el, fov), 'items': [ground] + list(items), 'sky': SKY,
            'light': LIGHT, 'shadows': {'strength': 0.35, 'center': tuple(target), 'radius': max(4.0, dist * 0.6)},
            'post': POST}


def label_font(size=22):
    try:
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size)
    except OSError:
        return ImageFont.load_default()


def compose(tiles, cols=COLS):
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new('RGB', (cols * TW, rows * (TH + LAB)), (30, 30, 36))
    d = ImageDraw.Draw(sheet)
    f = label_font(20)
    for i, (label, im) in enumerate(tiles):
        r, c = divmod(i, cols)
        x, y = c * TW, r * (TH + LAB)
        d.rectangle([x, y, x + TW - 1, y + LAB - 1], fill=(18, 18, 24))
        d.text((x + 8, y + LAB / 2), label, font=f, fill=(255, 226, 120), anchor='lm')
        sheet.paste(im, (x, y + LAB))
    return sheet


def head_marker(M, col=(232, 186, 140)):
    return {'kind': 'sphere', 'radius': 0.6, 'color': col, 'm': M}


def main():
    R = Renderer(TW, TH)
    tiles = []
    t0 = time.time()

    def shot(label, fr):
        t1 = time.time()
        im = R.render(fr)
        tiles.append((label, im))
        print('%-28s %4d items  %.2fs' % (label, len(fr['items']), time.time() - t1))

    V = SS.prop
    # van
    shot('van (3/4)', frame(V('van'), (0, 1.5, 0), 19.0))
    shot('van charred 0.5 (3/4)', frame(V('van', charred=0.5), (0, 1.5, 0), 19.0))
    shot('van charred 1 + doors (3/4)', frame(V('van', charred=1.0, doors_open=0.7), (0, 1.5, 0), 19.0,
                                               az=-35.0))
    shot('van FRONT (side)', frame(V('van'), (0, 1.6, 0), 19.0, az=0.0, el=3.0))
    # glass box
    shot('glass_box (3/4)', frame(V('glass_box'), (0, 3.2, 0), 15.0))
    shot('glass_box glow 1', frame(V('glass_box', glow=1.0), (0, 3.2, 0), 15.0))
    gb_items = V('glass_box', glow=0.6, shake=0.06, t=0.37)
    hole = SS.glass_hole((0, 0, 0))
    gb_items = gb_items + [head_marker(mat_trs(hole, (0, 0, 0)), (255, 60, 60))]
    shot('glass_box front, hole mark', frame(gb_items, (0, 3.6, 0), 14.0, az=0.0, el=2.0))
    # sock dust
    shot('sock_dust k=0', frame(V('sock_dust', k=0.0), (0, 0.2, 0), 3.0))
    shot('sock_dust k=0.5', frame(V('sock_dust', k=0.5), (0, 0.2, 0), 3.0))
    shot('sock_dust k=1', frame(V('sock_dust', k=1.0), (0, 0.2, 0), 3.0))
    # wool sock
    shot('wool_sock dissolve 0', frame(V('wool_sock'), (0, 0.3, -0.3), 4.5))
    shot('wool_sock dissolve .5', frame(V('wool_sock', dissolve=0.5), (0, 0.3, -0.3), 4.5))
    shot('wool_sock dissolve 1', frame(V('wool_sock', dissolve=1.0), (0, 0.3, -0.3), 4.5))
    # cocoon
    shot('cocoon (3/4)', frame(V('cocoon'), (0, 3.0, 0), 15.0))
    cm = SS.cocoon_face_m((0, 0, 0), 0.0, t=0.1)
    shot('cocoon FRONT + head', frame(V('cocoon', shuffle=0.0) + [head_marker(cm)], (0, 3.0, 0), 14.5,
                                       az=0.0, el=3.0))
    shot('cocoon shuffle t=0.1', frame(V('cocoon', shuffle=0.1), (0, 3.0, 0), 15.0, az=10.0))
    # streetlight
    shot('streetlight lit 0', frame(V('streetlight'), (0.5, 4.0, 0), 20.0))
    shot('streetlight lit 1', frame(V('streetlight', lit=1.0), (0.5, 4.0, 0), 20.0))
    # phone boom
    for k in (0.15, 0.45, 0.75, 0.95):
        shot('phone_boom k=%.2f' % k, frame(V('phone_boom', k=k), (0, 0, 0), 5.0, el=8.0))

    sheet = compose(tiles)
    out = os.path.join(HERE, 'sheet2.png')
    sheet.save(out)
    print('sheet', sheet.size, out, 'total %.1fs' % (time.time() - t0))

    if '--final' in sys.argv:
        R2 = Renderer(1080, 1920)
        R2.render(frame(V('van'), (0, 1.5, 0), 12.0)).save(os.path.join(HERE, 'van_1080x1920.png'))
        R2.render(frame(V('glass_box', glow=0.6), (0, 3.2, 0), 15.0)).save(
            os.path.join(HERE, 'glass_box_1080x1920.png'))
        print('final-size stills saved')


if __name__ == '__main__':
    main()
