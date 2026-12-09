"""Lookdev for set_street.py: python3 tests/street/lookdev.py [--full] [name ...] -> tests/street/*.png + views.png"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer
import set_street as S
import toon

FULL = '--full' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (1080, 1920) if FULL else (540, 960)
R = Renderer(W, H)
ST, CF = S.STREET, S.CAFE


def _av(style, p):
    try:
        return toon.avatar_items(style, p)
    except Exception as e:  # toon may be mid-edit by its owner
        print('toon failed:', e)
        return []


def drag(x, t=0.3, run=False, dz=0.0):
    """Stand-in: Milo walking +X (the leg) + a face-down plank Milo dragged behind (scale only)."""
    z = ST['track_z']
    walker = (toon.run if run else toon.walk)({'pos': (x, 0, z), 'yaw': 90.0, 'face': 'deadpan'}, t)
    body = toon.plank({'yaw': -90.0, 'face': 'eyes_shut', 'arm_l': (170, 6), 'arm_r': (170, 6)}, pitch=90,
                      center=(x - 4.2, 0.45, z - 0.9 + dz))
    return _av('milo', walker) + _av('milo', body)


def shot(name, cam, items, look):
    if ONLY and name not in ONLY:
        return os.path.join(HERE, name + '.png')
    t0 = time.time()
    img = R.render({'cam': cam, 'items': items, **look})
    dt = time.time() - t0
    if not FULL:
        img = img.resize((1080, 1920))
    d = ImageDraw.Draw(img)
    for y in (1105, 1330):
        d.line([(0, y), (40, y)], fill=(255, 0, 255), width=4)
    img.save(os.path.join(HERE, name + '.png'))
    print(f'{name:14s} {len(items):5d} items  {dt:.2f}s')
    return os.path.join(HERE, name + '.png')


def main():
    C = S.CAMS
    out = []
    x = 10.0
    out.append(shot('track', S.track_cam(x), S.street_items(0) + drag(x), S.street_look(center=(x, 0, 1.6))))
    x = 100.0
    out.append(shot('track_cafe', S.track_cam(x), S.street_items(0) + drag(x), S.street_look(center=(x, 0, 1.6))))
    bx = ST['bonk'][0]
    body = toon.plank({'yaw': -110.0, 'face': 'eyes_shut', 'arm_l': (170, 6), 'arm_r': (170, 6)}, pitch=90,
                      center=(bx + 2.3, 0.45, 0.95))
    items = S.street_items(0) + _av('milo', body) + S.dust_puff((bx, 0.5, 0.15), 0.12, scale=0.5, seed=3)
    out.append(shot('curb', C['curb'], items, S.street_look(center=ST['bonk'], radius=14)))
    x = 60.0
    out.append(shot('sprint', S.sprint_cam(x), S.street_items(0) + drag(x, run=True), S.street_look(center=(x, 0, 1.6))))
    out.append(shot('street_wide', C['street_wide'], S.street_items(0) + drag(30.0), S.street_look()))
    out.append(shot('storefront', C['storefront'], S.street_items(0), S.street_look(center=(103, 0, -3))))
    barista = _av('p2', {'pos': CF['barista'], 'yaw': 0.0, 'face': 'shocked'})
    leg = _av('milo', {'pos': CF['customer'], 'yaw': 180.0, 'leg_r': (80, 0), 'face': 'smug'})
    floor = _av('milo', toon.plank({'yaw': 120.0, 'face': 'eyes_shut'}, pitch=90, center=(CF['milo_floor'][0], 0.45, CF['milo_floor'][2])))
    items = S.cafe_items(0.3, door=0.0, t_bell=0.1) + S.card_items(0.5) + barista + leg + floor
    out.append(shot('cafe_counter', C['cafe_counter'], items, S.cafe_look()))
    out.append(shot('cafe_card', C['cafe_card'], items, S.cafe_look()))
    items = S.cafe_items(0.35, door=1.0, t_bell=0.2) + barista
    out.append(shot('cafe_door', C['cafe_door'], items, S.cafe_look()))
    out.append(shot('cafe_wide', C['cafe_wide'], S.cafe_items(0) + barista + leg + floor, S.cafe_look()))
    os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 5 --scale 0.3 --labels')


if __name__ == '__main__':
    main()
