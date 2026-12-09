"""Lookdev for set_bath.py: python3 tests/bath/lookdev.py [--full] [name ...] -> tests/bath/*.png + views.png"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer
import set_bath as S
import toon

FULL = '--full' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (1080, 1920) if FULL else (540, 960)
R = Renderer(W, H)
B = S.BATH


def _av(style, p):
    try:
        return toon.avatar_items(style, p)
    except Exception as e:  # toon may be mid-edit by its owner
        print('toon failed:', e)
        return []


def seated(face='deadpan', phone=True, at=None, extra=None):
    p = toon.sit({'pos': at or B['seat'], 'yaw': 0.0, 'face': face}, seat_y=(at or B['seat'])[1])
    if phone:
        p = toon.hold_phone(p)
    p.update(extra or {})
    return _av('milo', p)


def faceplant():
    x0, x1, zr, rim = B['tub_rim']
    p = toon.plank({'yaw': 90.0, 'face': 'shocked', 'arm_l': (170, 10), 'arm_r': (170, 10),
                    'leg_l': (-10, 8), 'leg_r': (-25, -6), 'knee_r': 40}, pitch=128,
                   center=(x0 + 1.0, rim + 0.6, B['tub'][2] + 0.2))
    return _av('milo', p)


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
    L = S.bath_look
    out = []
    out.append(shot('wide', C['wide'], S.bath_items(0) + seated(), L()))
    out.append(shot('medium', C['medium'], S.bath_items(0) + seated(), L()))
    out.append(shot('knee', C['knee'], S.bath_items(0) + seated(), L(center=B['knee_r'], radius=8)))
    out.append(shot('tub', C['tub'], S.bath_items(0) + faceplant(), L(center=B['tub'])))
    out.append(shot('tub_edge', C['tub_edge'], S.bath_items(0) + seated('angry', False, B['tub_edge']),
                    L(center=B['tub_edge'])))
    out.append(shot('face_alarm', C['face_alarm'], S.bath_items(0, alarm=1.0) + seated('worried', False), L()))
    for tag, tau in (('a', -0.1), ('b', 0.08), ('c', 0.22), ('d', 0.9)):
        out.append(shot('door_' + tag, C['door'], S.bath_items(1.0 + tau, t_kick=1.0), L(center=B['door'], radius=20)))
    for k, tag in ((0.0, '0'), (1.0, '1')):
        items = S.bath_items(0, 'night') + S.phone_items(S.phone_slide_pos(k), yaw=20)
        out.append(shot('night_low_' + tag, C['low'], items, L('night', center=B['toilet_base'])))
    out.append(shot('night_face', C['face'], S.bath_items(0, 'night') + seated('smug', False), L('night')))
    os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 7 --scale 0.25 --labels')


if __name__ == '__main__':
    main()
