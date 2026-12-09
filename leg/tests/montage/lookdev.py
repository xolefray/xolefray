"""Lookdev for set_montage.py: python3 tests/montage/lookdev.py [--full] [name ...] -> tests/montage/*.png + views.png
Stand-in: toon 'milo' (scale; scale-0.55 milo ~ the leg)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer
import set_montage as S
import toon

FULL = '--full' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (1080, 1920) if FULL else (540, 960)
R = Renderer(W, H)
M = S.MONT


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
    K = S.CAMS
    out = []
    for t, tag in ((0.12, 'pop'), (0.6, 'chip'), (2.0, 'done')):
        out.append(shot('phone_' + tag, K['phone'], S.phone_items(t), S.phone_look()))
    out.append(shot('phone_tilt', K['phone_tilt'], S.phone_items(2.0) + S.phone_flash(0.15), S.phone_look()))
    x = 0.0
    z = M['jog'][2]
    runner = toon.avatar_items('milo', toon.run({'pos': (x, 0, z), 'yaw': 90, 'face': 'excited', 'scale': 0.55}, 0.3))
    out.append(shot('jog_side', S.jog_track(x), S.jog_items(0.3) + runner, S.jog_look()))
    out.append(shot('jog_low', K['jog_low'], S.jog_items(0.3) + runner, S.jog_look()))
    leg = toon.avatar_items('milo', {'pos': M['tape_leg'], 'yaw': 0, 'face': 'sad', 'scale': 0.55})
    out.append(shot('tape', K['tape'], S.tape_items(0.3) + leg, S.tape_look()))
    out.append(shot('tape_wide', K['tape_wide'], S.tape_items(0.3) + leg, S.tape_look()))
    for t, tag in ((0.0, '0'), (0.17, 'flick'), (0.31, 'land'), (1.0, 'thu')):
        out.append(shot('cal_' + tag, K['cal'], S.calendar_items(t), S.cal_look()))
    os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 6 --scale 0.25 --labels')


if __name__ == '__main__':
    main()
