"""Lookdev for set_freezer.py: python3 tests/freezer/lookdev.py [--half] [name ...] -> tests/freezer/*.png + views.png"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer, trans
import set_freezer as F
import toon

HALF = '--half' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (540, 960) if HALF else (1080, 1920)
R = Renderer(W, H)
FZ = F.FREEZER


def milo(frost, t):
    sh = 3.0 * math.sin(t * 60.0)
    p = {'pos': FZ['milo'], 'yaw': 0.0 + sh * 0.3, 'face': 'eyes_squeeze' if frost > 0.5 else 'worried',
         'frost': frost, 'arm_l': (40, 10), 'arm_r': (40, 10), 'elbow_l': 100, 'elbow_r': 100, 'roll': sh * 0.4}
    return toon.avatar_items('milo', p)


def blender(frost):
    """placeholder blender stuck at the mouth (the props agent owns the real one)"""
    m = FZ['mouth']
    c = tuple(int(a + (b - a) * frost * 0.6) for a, b in zip((230, 60, 60), (220, 240, 255)))
    return [{'kind': 'cyl', 'radius': 0.3, 'height': 0.9, 'segments': 8, 'color': (200, 230, 250), 'alpha': 0.6,
             'm': trans(m[0], m[1] - 0.1, m[2] + 0.55)},
            {'kind': 'box', 'size': (0.6, 0.5, 0.6), 'color': c, 'm': trans(m[0], m[1] - 0.75, m[2] + 0.55)}]


def shot(name, cam, items, look):
    if ONLY and name not in ONLY:
        return os.path.join(HERE, name + '.png')
    t0 = time.time()
    img = R.render({'cam': cam, 'items': items, **look})
    if HALF:
        img = img.resize((1080, 1920))
    dt = time.time() - t0
    d = ImageDraw.Draw(img)
    for y in (1105, 1330):
        d.line([(0, y), (40, y)], fill=(255, 0, 255), width=4)
    img.save(os.path.join(HERE, name + '.png'))
    print(f'{name:18s} {len(items):5d} items  {dt:.2f}s')
    return os.path.join(HERE, name + '.png')


def main():
    out = []
    for fr, tag in ((0.0, '0'), (1.0, '1')):
        t = 0.9 + fr * 2
        items = F.freezer_items(t, frost=fr, rate=8) + milo(fr, t) + blender(fr)
        for cam in ('wide', 'medium', 'close'):
            out.append(shot(f'{cam}_{tag}', F.CAMS[cam], items, F.freezer_look(fr)))
    items = F.freezer_items(1.3, frost=0.5, rate=8) + milo(0.5, 1.3) + blender(0.5)
    out.append(shot('calendar_half', F.CAMS['calendar'], items, F.freezer_look(0.5)))
    out.append(shot('medium_half', F.CAMS['medium'], items, F.freezer_look(0.5)))
    os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 4 --scale 0.3 --labels')


if __name__ == '__main__':
    main()
