"""Lookdev for set_church.py: python3 tests/church/lookdev.py [--half] -> tests/church/*.png + views.png"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import Image, ImageDraw, ImageFont
from engine import Renderer
import set_church as C
import toon
import props_ss

HALF = '--half' in sys.argv
W, H = (540, 960) if HALF else (1080, 1920)
R = Renderer(W, H)


def milo(extra=None):
    return toon.avatar_items('milo', C.milo_pose(extra))


def shot(name, cam, items, look):
    t0 = time.time()
    img = R.render({'cam': cam, 'items': items, **look})
    if HALF:
        img = img.resize((1080, 1920))
    dt = time.time() - t0
    d = ImageDraw.Draw(img)
    for y in (1105, 1330):                                    # caption band guide
        d.line([(0, y), (40, y)], fill=(255, 0, 255), width=4)
    img.save(os.path.join(HERE, name + '.png'))
    print(f'{name:18s} {len(items):5d} items  {dt:.2f}s')
    return os.path.join(HERE, name + '.png')


def main():
    t = 0.4
    cams = C.CAMS
    LI = C.church_look('in')
    out = []
    cam = cams['nave_wide']
    out.append(shot('nave_wide', cam, C.church_items(t) + C.church_mourners(t, cam) + milo(), LI))
    cam = cams['milo_close']
    out.append(shot('milo_close', cam, C.church_items(t) + C.church_mourners(t, cam) + milo({'face': 'eyes_shut'}),
                    C.church_look('in', center=C.CHURCH['milo_seat'], radius=12)))
    cam = cams['milo_medium']
    out.append(shot('milo_medium', cam, C.church_items(t) + C.church_mourners(t, cam) + milo(),
                    C.church_look('in', center=C.CHURCH['milo_seat'], radius=14)))
    cam = cams['altar']
    out.append(shot('altar', cam, C.church_items(t) + C.church_mourners(t, cam) + milo(), LI))
    # broken window, casket flying through, shards
    cp = (0.0, C.CHURCH['window_hole'][1] - 1.2, C.CHURCH['window_hole'][2] + 3.0)
    items = C.church_items(t, broken=0.45, casket=False) + C.church_mourners(t, cam) + milo()
    items += C.casket_items(cp, rot=(90, -35, 0))
    items += C.shards(0.12, dir=(0, 0.3, -1)) + C.shards(0.5, dir=(0, 0.2, 1), n=16, speed=6, seed=9, ground=0.95)
    out.append(shot('altar_broken', cam, items, LI))
    items = C.church_items(t, broken=1.0, casket=True, lid=1.0)
    out.append(shot('altar_broken_full', cam, items, LI))
    cam = cams['doors']
    items = C.church_items(t, doors=C.door_kick(0.18), door_t=0.18) + C.church_mourners(t, cam) + milo()
    items += C.church_exterior_items(t, doors=None)
    for i, st in enumerate(toon.SWATS):
        p = C.CHURCH['swat'][i]
        items += toon.avatar_items(st, {'pos': p, 'yaw': 180, 'face': 'angry'})
    out.append(shot('doors_open', cam, items, LI))
    out.append(shot('doors_closed', cam, C.church_items(t) + C.church_mourners(t, cam), LI))
    LO = C.church_look('out', radius=60)
    cam = cams['exterior_wide']
    items = C.church_exterior_items(t, van=False)
    for k in (0.0, 0.2, 0.4, 0.6, 0.8):
        pos, rot = C.van_tumble(k)
        items += props_ss.prop('van', pos=pos, rot=rot)
    out.append(shot('exterior_wide', cam, items, LO))
    cam = cams['van_close']
    out.append(shot('van_close', cam, C.church_exterior_items(t, doors=1.0) + C.church_items(t, doors=None), LO))
    cam = cams['facade']
    out.append(shot('facade', cam, C.church_exterior_items(t, doors=0.0), LO))
    os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 5 --scale 0.3 --labels')


if __name__ == '__main__':
    main()
