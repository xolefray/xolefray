"""SHOP agent test sheet.  python3 tests/shop/sheet.py [final]
-> tests/shop/*.png (540x960 stills with safe-zone guides) + tests/shop/sheet_ext.png / sheet_int.png
   'final' also renders ext_hero + int_medium (stock 0) at 1080x1920 (tests/shop/final_*.png) with timings."""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, 'tests', 'shop')
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, project
import avatar as A
import props as P
import creatures as C
import set_town as T
import world as Wd
from world import look
import set_shop as S

FINAL = 'final' in sys.argv
R = Renderer(540, 960)
FNT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)


def guides(im):
    """Safe-zone guides in 540x960 space (half of 1080x1920)."""
    im = im.copy()
    d = ImageDraw.Draw(im, 'RGBA')
    w, h = im.size
    k = w / 1080.0
    d.rectangle((0, 0, w, 160 * k), fill=(255, 0, 0, 40))
    d.rectangle((0, h - 330 * k, w, h), fill=(255, 0, 0, 40))
    d.rectangle((w - 130 * k, 0, w, h), fill=(255, 0, 0, 40))
    d.rectangle((0, 480 * k, w, 700 * k), fill=(255, 0, 255, 30))
    d.line((0, 780 * k, w, 780 * k), fill=(0, 255, 255, 120))
    return im


def label(im, s):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, im.size[0], 26), fill=(20, 20, 20))
    d.text((6, 3), s, font=FNT, fill=(255, 230, 120))
    return im


def token_placeholder():
    p = S.SHOP['token_spot']
    return [{'kind': 'cyl', 'radius': 0.8, 'height': 0.25, 'segments': 24, 'color': (255, 200, 40), 'emit': 0.7,
             'pos': p, 'rot': (0, 90, 0)}] + [P.glow(p, 1.6, (255, 220, 120), 0.6)]


def bbox_px(cam, pts):
    pr = [project(cam, p) for p in pts]
    xs = [a[0] for a in pr]
    ys = [a[1] for a in pr]
    return round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys))


def milo_pose(face='smug'):
    return {'pos': S.SHOP['milo'], 'yaw': S.SHOP['yaw']['milo'], 'face': face, 'arm_r': (70, -14),
            'prop_r': P.phone_held(70), 'head_pitch': 6}


def kevin_pose():
    return {'pos': S.SHOP['kevin'], 'yaw': S.SHOP['yaw']['kevin']}


stills = {}
times = []


def shot(name, fr, note=''):
    R.render(fr)
    t0 = time.time()
    im = R.render(fr)
    dt = time.time() - t0
    times.append((name, len(fr['items']), dt))
    im.save(os.path.join(OUT, name + '.png'))
    g = label(guides(im), name + ' ' + note)
    stills[name] = g
    print('%-22s %5d items %.3fs %s' % (name, len(fr['items']), dt, note))


town = list(T.town_items()) + Wd.town_sky(mansion=False)
ext = S.shop_exterior(0.3)
# --- exterior
for cname in ('ext_hero', 'ext_wide', 'ext_side'):
    cam = S.CAMS[cname]
    items = town + ext + token_placeholder()
    tag = bbox_px(cam, [(S.TAG_C[0] + dx, S.TAG_C[1] + dy, S.TAG_C[2]) for dx in (-S.TAG_W / 2 - S.TAG_POINT, S.TAG_W / 2)
                        for dy in (-S.TAG_H / 2, S.TAG_H / 2)])
    brd = bbox_px(cam, [(S.SHOP_X + dx, S.BOARD_Y + dy, S.FRONT_Z) for dx in (-S.BOARD_W / 2, S.BOARD_W / 2)
                        for dy in (-S.BOARD_H / 2, S.BOARD_H / 2)])
    tk = project(cam, S.SHOP['token_spot'])
    note = 'tag%s board%s tok(%d,%d)' % (tag, brd, tk[0], tk[1])
    shot(cname, {'cam': cam, 'items': items, **look('day', center=(S.SHOP_X, 0, -60), radius=40)}, note)
# top-down map with footprint marked
cam = S.CAMS['ext_top']
mark = [{'kind': 'box', 'size': (16.4, 0.1, 13.4), 'pos': (S.SHOP_X, 30.0, -62.5), 'color': (255, 0, 0),
         'alpha': 0.25, 'unlit': True, 'cast': False}]
park = [{'kind': 'box', 'size': (44, 0.05, 26), 'pos': (-20, 29.0, -67), 'color': (255, 255, 0), 'alpha': 0.15,
         'unlit': True, 'cast': False}]
shot('ext_top', {'cam': cam, 'items': list(T.town_items()) + ext + mark + park, **look('day', center=(-20, 0, -62), radius=40)},
     'red=shop yellow=park')

# --- interior
for st in (1.0, 0.5, 0.0):
    inside = S.shop_interior(st, 0.4)
    mp = milo_pose()
    kp = kevin_pose()
    for cname in ('int_wide', 'int_medium', 'int_kevin'):
        cam = S.CAMS[cname]
        items = inside + A.avatar_items('milo', mp) + C.turtle_items(kp)
        hc = project(cam, A.head_center('milo', mp))
        ht = project(cam, A.head_top('milo', mp))
        ft = project(cam, S.SHOP['milo'])
        kb = bbox_px(cam, [(S.SHOP['kevin'][0] + dx, dy, S.SHOP['kevin'][2] + dz) for dx in (-1.2, 1.2)
                           for dy in (0, 1.7) for dz in (-1.3, 1.9)])
        note = 'face%d top%d feet%d kev%s' % (abs(hc[1] - ht[1]) * 2, ht[1], ft[1], kb)
        shot('%s_s%02d' % (cname, int(st * 10)), {'cam': cam, 'items': items, **S.shop_look(center=S.SHOP['milo'])},
             note)


def sheet(names, path):
    ims = [stills[n] for n in names if n in stills]
    cols = min(len(ims), 4 if len(ims) <= 4 else 3)
    rows = (len(ims) + cols - 1) // cols
    sh = Image.new('RGB', (cols * 544, rows * 964), (20, 20, 20))
    for i, im in enumerate(ims):
        sh.paste(im, ((i % cols) * 544, (i // cols) * 964))
    sh.save(path)


sheet(['ext_hero', 'ext_wide', 'ext_side', 'ext_top'], os.path.join(OUT, 'sheet_ext.png'))
sheet(['int_wide_s10', 'int_medium_s10', 'int_kevin_s10', 'int_wide_s05', 'int_medium_s05', 'int_kevin_s05',
       'int_wide_s00', 'int_medium_s00', 'int_kevin_s00'], os.path.join(OUT, 'sheet_int.png'))

if FINAL:
    RF = Renderer(1080, 1920)
    for name, fr in (('final_ext_hero', {'cam': S.CAMS['ext_hero'], 'items': town + S.shop_exterior(0.3) + token_placeholder(),
                                         **look('day', center=(S.SHOP_X, 0, -60), radius=40)}),
                     ('final_int_medium', {'cam': S.CAMS['int_medium'],
                                           'items': S.shop_interior(0.0, 0.4) + A.avatar_items('milo', milo_pose())
                                           + C.turtle_items(kevin_pose()),
                                           **S.shop_look(center=S.SHOP['milo'])})):
        RF.render(fr)
        ts = []
        for _ in range(3):
            t0 = time.time()
            im = RF.render(fr)
            ts.append(time.time() - t0)
        im.save(os.path.join(OUT, name + '.png'))
        print('%s %d items render %.3f / %.3f / %.3f s' % (name, len(fr['items']), *ts))
