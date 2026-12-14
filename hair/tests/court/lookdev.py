"""Lookdev for set_court.py: python3 tests/court/lookdev.py [--full] [name ...] -> tests/court/*.png + views.png
Stand-ins: toon 'milo' (scale), 'p3' as the judge."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer
import set_court as S
import toon

FULL = '--full' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (1080, 1920) if FULL else (540, 960)
R = Renderer(W, H)
C = S.COURT


def judge(extra=None, t=None, ts=None):
    p = toon.sit({'pos': C['judge'], 'yaw': 0, 'face': 'angry'}, seat_y=C['judge_seat_y'])
    p.update(extra or {})
    if t is not None:
        p = toon.reach(p, 'r', S.gavel_grip(t, ts), 'p3')
    return toon.avatar_items('p3', p)


def leg_standin():
    # scale-0.55 milo ~ the height of the walking leg (hip ~2.6)
    return toon.avatar_items('milo', {'pos': C['podium_leg'], 'yaw': C['podium_leg_yaw'], 'face': 'smug', 'scale': 0.55})


def defendant():
    p = toon.sit({'pos': C['defendant'], 'yaw': 180, 'face': 'sad'}, seat_y=C['defendant_seat_y'])
    return toon.avatar_items('milo', p)


def shot(name, cam, items, look):
    path = os.path.join(HERE, name + '.png')
    if ONLY and name not in ONLY:
        return path
    t0 = time.time()
    img = R.render({'cam': cam, 'items': items, **look})
    dt = time.time() - t0
    if not FULL:
        img = img.resize((1080, 1920))
    d = ImageDraw.Draw(img)
    for y in (1105, 1330):
        d.line([(0, y), (40, y)], fill=(255, 0, 255), width=4)
    img.save(path)
    print(f'{name:18s} {len(items):5d} items  {dt:.2f}s')
    return path


def main():
    t = 0.5
    K = S.CAMS
    out = []
    base = S.court_items(t) + judge() + leg_standin() + defendant()
    out.append(shot('wide', K['wide'], base, S.court_look()))
    out.append(shot('podium', K['podium'], base, S.court_look(center=C['podium'], radius=12)))
    ts = 1.0
    for tag, tt in (('raised', 0.6), ('slam', 1.03), ('rest', 1.4)):
        items = S.court_items(tt, gavel_t_slam=ts) + judge(t=tt, ts=ts) + leg_standin() + defendant()
        out.append(shot('bench_' + tag, K['bench_low'], items, S.court_look(center=C['block'], radius=10)))
    out.append(shot('defendant', K['defendant'], base, S.court_look(center=C['defendant'], radius=10)))
    out.append(shot('door', K['door'], base, S.court_look(center=C['door'], radius=14)))
    os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 4 --scale 0.3 --labels')


if __name__ == '__main__':
    main()
