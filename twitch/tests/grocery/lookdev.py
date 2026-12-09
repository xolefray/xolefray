"""Lookdev for set_grocery.py: python3 tests/grocery/lookdev.py [--full] [--bare] [name ...] -> tests/grocery/*.png + views.png
--bare = set only (no stand-ins), for perf timing."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer
import set_grocery as S
import toon

FULL = '--full' in sys.argv
BARE = '--bare' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (1080, 1920) if FULL else (540, 960)
R = Renderer(W, H)
GR, PK, C = S.GROCERY, S.PARKING, S.CAMS


def av(style, p):
    if BARE:
        return []
    try:
        return toon.avatar_items(style, p)
    except Exception as e:  # toon may be mid-edit by its owner
        print('toon failed:', e)
        return []


def shot(name, cam, items_fn, look):
    if ONLY and name not in ONLY:
        return os.path.join(HERE, name + '.png')
    R.render({'cam': cam, 'items': items_fn(), **look})          # warm-up (texture upload)
    dt = cpu = 9.0
    for _ in range(3 if FULL else 1):       # min of 3: the 4 cores are shared with other agents
        t0, c0 = time.time(), time.process_time()
        items = items_fn()
        img = R.render({'cam': cam, 'items': items, **look})
        dt, cpu = min(dt, time.time() - t0), min(cpu, time.process_time() - c0)
    if not FULL:
        img = img.resize((1080, 1920))
    d = ImageDraw.Draw(img)
    for y in (1105, 1330):
        d.line([(0, y), (40, y)], fill=(255, 0, 255), width=4)
    img.save(os.path.join(HERE, name + '.png'))
    print(f'{name:14s} {len(items):5d} items  wall {dt:.3f}s  cpu {cpu:.3f}s')
    return os.path.join(HERE, name + '.png')


def main():
    out = []
    if FULL and BARE:   # reference: set_street track frame (documented 0.26 s wall on an idle box)
        import set_street as SS
        shot('_ref_street', SS.track_cam(10), lambda: SS.street_items(0), SS.street_look(center=(10, 0, 1.6)))
    milo_e = {'pos': GR['milo_entry'], 'yaw': GR['milo_entry_yaw'], 'face': 'deadpan'}
    gi = lambda cam, **kw: (lambda: S.grocery_items(0.3, cam=cam, **kw))
    pi = lambda cam, **kw: (lambda: S.parking_items(0.3, cam=cam, **kw))
    gl = S.grocery_look
    for nm in ('entrance', 'entrance_face'):
        c = C[nm]
        out.append(shot(nm, c, lambda c=c: S.grocery_items(0.3, cam=c) + av('milo', milo_e), gl(GR['milo_entry'])))
    p0 = GR['aisle_walk'][0]
    walker = toon.walk({'pos': (GR['aisle'], 0, -7.0), 'yaw': 180.0, 'face': 'deadpan'}, 0.3)
    c = C['aisle_walk']
    out.append(shot('aisle_walk', c, lambda: S.grocery_items(0.3, cam=c) + av('milo', walker), gl((-5.5, 0, -7))))
    out.append(shot('aisle_wide', C['aisle_wide'], gi(C['aisle_wide']), gl()))
    milo_d = {'pos': GR['milo_dairy'], 'yaw': GR['milo_dairy_yaw'], 'face': 'deadpan'}
    biker = {'pos': GR['biker_spot'], 'yaw': GR['biker_yaw'], 'face': 'smug'}
    cop = {'pos': GR['cop_spot'], 'yaw': GR['cop_yaw'], 'face': 'angry'}
    bg = {'pos': GR['banana_guy_spot'], 'yaw': GR['banana_guy_yaw'], 'face': 'deadpan', 'arm_r': (80, 0)}
    cast = lambda: av('milo', milo_d) + av('p3', biker) + av('cop', cop) + av('p5', bg)
    for nm in ('two_shot', 'biker_close', 'milo_face', 'cop_medium', 'missile'):
        c = C[nm]
        out.append(shot(nm, c, lambda c=c: S.grocery_items(0.3, cam=c) + cast(), gl(GR['milo_dairy'])))
    c = C['yogurt_impact']
    out.append(shot('yogurt_impact', c, lambda: S.grocery_items(1.15, cam=c, t_crash=1.0) + av('milo', milo_d),
                    gl(GR['impact'])))
    c = C['riot_wide']
    out.append(shot('riot_wide', c, lambda: S.grocery_items(1.6, cam=c, t_crash=1.0) + cast(), gl((2, 0, -20), 34)))
    run = toon.run({'pos': (9.0, 0, 11.0), 'yaw': 0.0, 'face': 'shocked'}, 0.2)
    c = C['door_inside']
    out.append(shot('door_inside', c, lambda: S.grocery_items(0.3, cam=c, doors=1.0) + av('milo', run),
                    gl((9, 0, 10))))
    run2 = toon.run({'pos': (9.0, S.SIDEWALK_Y, 17.0), 'yaw': 0.0, 'face': 'shocked'}, 0.2)
    pl = S.parking_look
    c = C['door_exit']
    out.append(shot('door_exit', c, lambda: S.parking_items(0.3, cam=c, doors=1.0) + av('milo', run2), pl()))
    mx = {'pos': PK['milo_exit'], 'yaw': 0.0, 'face': 'deadpan'}
    for nm in ('tape_close', 'parking_low'):
        c = C[nm]
        out.append(shot(nm, c, lambda c=c: S.parking_items(0.3, cam=c) + av('milo', mx), pl()))
    suv = lambda: S.car_items(PK['suv_stop'], PK['suv_yaw'], (22, 22, 26), kind='suv')
    for nm in ('suv_two', 'parking_wide'):
        c = C[nm]
        out.append(shot(nm, c, lambda c=c: S.parking_items(0.3, cam=c) + suv() + av('milo', mx), pl()))
    os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 6 --scale 0.25 --labels')


if __name__ == '__main__':
    main()
