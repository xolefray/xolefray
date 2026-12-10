"""Lookdev for set_safehouse.py: python3 tests/safehouse/lookdev.py [--full] [--bare] [name ...]
-> tests/safehouse/*.png + views.png.  Stand-ins: toon 'milo' (Milo), 'milo_black' + glasses (fed / handler),
red box = NEW IDENTITY folder, clear cylinder = glass.  --bare renders the set alone (timing check)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer, trans, rot_y
import set_safehouse as S

FULL = '--full' in sys.argv
BARE = '--bare' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (1080, 1920) if FULL else (540, 960)
R = Renderer(W, H)
K = S.CAMS
I, B = S.INTERRO, S.BASE
import toon
try:
    toon.avatar_items('milo', toon.sit({'pos': (0, 0, 0)}))
except Exception as e:     # choke toon mid-rebuild: borrow the previous film's rig for stand-ins only
    import importlib.util
    print('choke toon broken (%s): using ../twitch/toon.py stand-ins' % e)
    spec = importlib.util.spec_from_file_location('toon_tw', os.path.join(ROOT, '..', 'twitch', 'toon.py'))
    toon = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(toon)
FED = dict(toon.TOON_STYLES['milo_black'], glasses=True, name='fed')


def av(style, pose):
    if BARE:
        return []
    try:
        return toon.avatar_items(style, pose)
    except Exception as e:      # toon is being rebuilt concurrently
        print('stand-in failed:', e)
        return []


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
    d.rectangle((0, 0, 1079, 160), outline=(255, 0, 255), width=2)
    img.save(path)
    print(f'{name:16s} {len(items):5d} items  {dt:.2f}s')
    return path


def main():
    t = 0.5
    out = []
    room = S.interro_items(t)
    milo = av('milo', toon.sit({'pos': I['milo_seat'], 'yaw': 0, 'face': 'worried'}, seat_y=I['seat_y']))
    fed = av(FED, {'pos': I['fed_stand'], 'yaw': 180, 'face': 'angry', 'bend': 12})
    folder = [] if BARE else [{'kind': 'box', 'size': (1.5, 0.12, 1.1), 'color': (210, 30, 40),
                               'm': trans(*I['folder_spot']) @ trans(0, 0.06, 0) @ rot_y(8)}]
    L = S.interro_look()
    out.append(shot('interro_wide', K['interro_wide'], room + milo + fed + folder, L))
    out.append(shot('folder_slap', K['folder_slap'], room + milo + fed + folder, L))
    out.append(shot('milo_nervous', K['milo_nervous'], room + milo + fed + folder, L))
    out.append(shot('fed_ots', K['fed_ots'], room + milo + fed + folder, L))
    out.append(shot('scribble_top', K['scribble_top'], room + milo + fed + folder, L))

    base = S.basement_items(t)
    bm = av('milo', toon.sit({'pos': B['chair'], 'yaw': 0, 'face': 'worried'}, seat_y=B['seat_y']))
    hp = {'pos': B['handler_spot'], 'yaw': B['handler_spot_yaw'], 'face': 'neutral', 'bend': 20}
    try:
        g = B['glass_spot']
        hp = toon.reach(hp, 'l', (g[0], g[1] + 0.4, g[2]), style=FED)
    except Exception as e:
        print('reach failed', e)
    hd = av(FED, hp)
    glass = [] if BARE else [{'kind': 'cyl', 'radius': 0.22, 'height': 0.55, 'color': (200, 236, 250),
                              'alpha': 0.6, 'pos': (B['glass_spot'][0], B['glass_spot'][1] + 0.28,
                                                    B['glass_spot'][2])}]
    BL = S.basement_look()
    out.append(shot('establish', K['establish'], S.basement_items(t), BL))
    out.append(shot('mustache_close', K['mustache_close'], base + bm, BL))
    out.append(shot('glass_set', K['glass_set'], base + bm + hd + glass, BL))
    out.append(shot('choke_close', K['choke_close'], base + bm + glass, BL))
    tipped = S.basement_items(t, chair_tip=1.0)
    import numpy as np
    Ms = S.chair_seat_matrix(1.0)
    p = Ms[:3, 3]
    mt = av('milo', toon.sit({'pos': (float(p[0]), 0, float(p[2])), 'yaw': 0, 'face': 'shocked'}, seat_y=float(p[1]))
            | {'pitch': -82})
    hp = toon.crouch({'pos': B['handler_crouch'], 'yaw': B['handler_crouch_yaw'], 'face': 'angry'}) | {
        'bend': 8, 'head_pitch': 0}
    f = B['faucet']
    for sd in ('l', 'r'):
        try:
            hp = toon.reach(hp, sd, f, style=FED)
        except Exception as e:
            print('reach failed', e)
    hc = av(FED, hp)
    out.append(shot('action_wide', K['action_wide'], tipped + mt + hc + glass, BL))
    out.append(shot('faucet_close', K['faucet_close'], base + glass, BL))
    if not ONLY:
        os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 6 --scale 0.25 --labels')


if __name__ == '__main__':
    main()
