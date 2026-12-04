import sys, os, time
ROOT = "/home/user/xolefray/social-battery"
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import props as P
from engine import Renderer, project, blob_shadow
from world import look

OUT = ROOT + '/tests/props'
DEV = os.environ.get('PROPS_DEV') == '1'
if DEV:   # load the dev copy into the props namespace
    src = open(OUT + '/newprops.py').read()
    exec(compile(src, 'newprops', 'exec'), P.__dict__)
    for nm, fn in (('phone', '_phone'), ('box', '_cbox'), ('clipboard', '_clipboard'), ('bird', '_bird'),
                   ('party_horn', '_party_horn'), ('party_hat', '_party_hat')):
        P._BUILDERS[nm] = P.__dict__[fn]

_R = {}


def R(w=540, h=960):
    if (w, h) not in _R:
        _R[(w, h)] = Renderer(w, h)
    return _R[(w, h)]


def floor_items(c=(0, 0, 0), size=40, col=(226, 220, 206), wall=True):
    out = [{'kind': 'box', 'size': (size, 0.2, size), 'color': col, 'bevel': False,
             'pos': (c[0], c[1] - 0.1, c[2]), 'rot': (0, 0, 0)},
            {'kind': 'box', 'size': (size, 14, 0.4), 'color': (120, 170, 220), 'bevel': False,
             'pos': (c[0], c[1] + 7, c[2] - 12), 'rot': (0, 0, 0)}]
    return out if wall else out[:1]


def render(cam, items, w=540, h=960, center=None, radius=14, wall=True):
    P.set_camera(cam)
    fr = {'cam': cam, 'items': items, **look('day', center=center or cam['target'], radius=radius)}
    fr.pop('fog', None)
    return R(w, h).render(fr)


def label(im, text, size=22):
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size)
    except Exception:
        f = ImageFont.load_default()
    d.rectangle([0, 0, im.width, size + 10], fill=(20, 20, 24))
    d.text((8, 4), text, fill=(255, 220, 90), font=f)
    return im


def sheet(ims, cols, path, cell=(270, 480)):
    rows = (len(ims) + cols - 1) // cols
    S = Image.new('RGB', (cols * (cell[0] + 4), rows * (cell[1] + 4)), (16, 16, 18))
    for i, im in enumerate(ims):
        S.paste(im.resize(cell, Image.LANCZOS), ((i % cols) * (cell[0] + 4), (i // cols) * (cell[1] + 4)))
    S.save(path)
    return S


def orbit(target, dist, yaw, pitch, fov=30):
    import math
    y, p = math.radians(yaw), math.radians(pitch)
    pos = (target[0] + dist * math.cos(p) * math.sin(y), target[1] + dist * math.sin(p),
           target[2] + dist * math.cos(p) * math.cos(y))
    return {'pos': pos, 'target': tuple(target), 'fov': fov}
