"""Misc props test sheet. Renders every prop from a 3/4 camera, the straight-on corkboard and loading picture,
the tinfoil hat on 'neighbor' and the loading picture held up by 'grandma'.
python3 <project root>/tests/misc/sheet.py  -> tests/misc/sheet.png, tests/misc/corkboard_1080x1920.png"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # project root
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans
import avatar as A
import props as P
import props_misc as M

TW, TH = 540, 960
LAB = 44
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


def label_font(size=26):
    try:
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size)
    except OSError:
        return ImageFont.load_default()


def compose(tiles, cols=COLS):
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new('RGB', (cols * TW, rows * (TH + LAB)), (30, 30, 36))
    d = ImageDraw.Draw(sheet)
    f = label_font(24)
    for i, (label, im) in enumerate(tiles):
        r, c = divmod(i, cols)
        x, y = c * TW, r * (TH + LAB)
        d.rectangle([x, y, x + TW - 1, y + LAB - 1], fill=(18, 18, 24))
        d.text((x + 10, y + LAB / 2), label, font=f, fill=(255, 226, 120), anchor='lm')
        sheet.paste(im, (x, y + LAB))
    return sheet


def main():
    R = Renderer(TW, TH)
    tiles = []

    def shot(label, fr):
        im = R.render(fr)
        tiles.append((label, im))
        print(label, len(fr['items']), 'items')

    # --- every prop alone, front-3/4 camera
    shot('tinfoil_hat (3/4)', frame(M.prop('tinfoil_hat'), (0, 0.5, 0), 3.0))
    shot('corkboard (3/4)', frame(M.prop('corkboard'), (0, 2.5, 0), 11.0))
    shot('loading_pic (3/4)', frame(M.prop('loading_pic'), (0, 0.55, 0), 3.8))
    shot('trash_can lid 0 (3/4)', frame(M.prop('trash_can'), (0, 1.15, 0), 5.5))
    shot('trash_can lid 0.9 (3/4)', frame(M.prop('trash_can', lid=0.9), (0, 1.15, 0), 5.5))
    shot('bandage (3/4)', frame(M.prop('bandage'), (0, 0.2, 0), 2.4))
    shot('spoon (3/4)', frame(M.prop('spoon'), (0, 0.05, 0), 2.0))

    # --- straight from the front, filling the frame
    shot('corkboard FRONT', frame(M.prop('corkboard'), (0, 3.3, 0), 11.7, az=0.0, el=0.0))
    shot('loading_pic FRONT', frame(M.prop('loading_pic'), (0, 0.55, 0), 3.8, az=0.0, el=0.0))

    # --- tinfoil hat on the neighbour
    npose = {'pos': (0, 0, 0), 'yaw': 0.0}
    items = A.avatar_items('neighbor', npose) + M.prop('tinfoil_hat', m=P.on_head('neighbor', npose, sink=0.5))
    shot('tinfoil_hat on neighbor', frame(items, (0, 3.8, 0), 9.5, az=20.0, el=6.0))

    # --- loading picture held up in grandma's raised fist
    gpose = {'pos': (0, 0, 0), 'yaw': 0.0, 'arm_r': (170, -20)}
    hand = A.hand_matrix('grandma', gpose, 'r')
    items = A.avatar_items('grandma', gpose) + M.prop('loading_pic', m=P.held_m(hand, (0, 0, 0), (0, 0, 0.3)))
    shot('loading_pic held by grandma', frame(items, (0.6, 4.6, 0), 11.0, az=0.0, el=0.0))

    tiles.append(('(corkboard 1080x1920 saved separately)', Image.new('RGB', (TW, TH), (30, 30, 36))))
    sheet = compose(tiles)
    sheet.save(os.path.join(HERE, 'sheet.png'))
    print('sheet', sheet.size, os.path.join(HERE, 'sheet.png'))

    # --- corkboard front view at 1080x1920
    R2 = Renderer(1080, 1920)
    big = R2.render(frame(M.prop('corkboard'), (0, 3.3, 0), 11.7, az=0.0, el=0.0))
    big.save(os.path.join(HERE, 'corkboard_1080x1920.png'))
    print('corkboard 1080x1920 saved')


if __name__ == '__main__':
    main()
