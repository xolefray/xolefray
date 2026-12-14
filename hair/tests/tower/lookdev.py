"""Lookdev for set_tower.py: python3 tests/tower/lookdev.py [--full] [name ...] -> tests/tower/*.png + views.png
Stand-in: toon 'milo' (scale; scale-0.55 milo ~ the walking leg)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer
import set_tower as S
import toon

FULL = '--full' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (1080, 1920) if FULL else (540, 960)
R = Renderer(W, H)
T = S.TOWER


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
    for k in (0.0, 0.5, 1.0):
        out.append(shot('ext_%02d' % int(k * 10), S.tower_push(k), S.tower_items(t), S.tower_look()))
    for k, tag in ((0.0, 'nodesk'), (0.25, 'pop'), (1.0, 'desk')):
        it = S.apartment_items(t, desk=k) + toon.avatar_items('milo', {'pos': (0.0, 0, S.APZ - 2.0), 'yaw': 20,
                                                                        'face': 'deadpan'})
        out.append(shot('int_wide_' + tag, K['int_wide'], it, S.apartment_look()))
    lunge = toon.avatar_items('milo', {'pos': T['lunge'], 'yaw': T['lunge_yaw'], 'face': 'angry', 'scale': 0.55,
                                       'leg_r': (50, 0), 'knee_r': 70, 'leg_l': (-30, 0), 'knee_l': 60})
    out.append(shot('lunge', K['lunge'], S.apartment_items(t) + lunge, S.apartment_look(center=T['lunge'], radius=10)))
    cry = toon.plank({'pos': T['cry'], 'yaw': T['cry_yaw'], 'face': 'sad'}, pitch=90,
                     center=(T['cry'][0], 0.45, T['cry'][2]))
    out.append(shot('rug', K['rug'], S.apartment_items(t) + toon.avatar_items('milo', cry),
                    S.apartment_look(center=T['cry'], radius=8)))
    x = -24.0
    walker = toon.avatar_items('milo', toon.walk({'pos': (x, 0, S.APZ - 1.0), 'yaw': 90, 'face': 'deadpan',
                                                 'scale': 0.55}, t))
    out.append(shot('hall_track', S.hall_track(x), S.apartment_items(t) + walker,
                    S.apartment_look(center=(x, 0, S.APZ - 1.0), radius=10)))
    out.append(shot('hall', K['hall'], S.apartment_items(t) + walker,
                    S.apartment_look(center=(x, 0, S.APZ - 1.0), radius=10)))
    os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 5 --scale 0.3 --labels')


if __name__ == '__main__':
    main()
