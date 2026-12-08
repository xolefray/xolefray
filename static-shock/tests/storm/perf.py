"""Timing + continuity checks. python3 tests/storm/perf.py"""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image
import avatar as A, set_storm as ST, set_town as T
from engine import Renderer
from world import look
OUT = os.path.join(ROOT, 'tests', 'storm')
R = Renderer(1080, 1920)


def tm(name, fr, n=4):
    R.render(fr)
    ts = []
    for _ in range(n):
        t0 = time.time(); im = R.render(fr); ts.append(time.time() - t0)
    print(f'{name}: {len(fr["items"])} items, render min {min(ts):.3f}s median {sorted(ts)[n // 2]:.3f}s')
    return im


cam = dict(ST.CAMS['edge_medium'])
t0 = time.time(); w = ST.storm_items(0.5, cam); print('storm_items build', round(time.time() - t0, 4), 's,', len(w), 'items')
for tt in (0.0, 3.3, 7.7, 12.1):
    print('  storm item count t=%.1f' % tt, len(ST.storm_items(tt, cam)), len(ST.storm_items(tt, ST.CAMS['hook_guy'])), len(ST.storm_items(tt)))
items = list(T.town_items()) + w
for st, p in zip(('milo', 'carry1', 'stu6', 'stu10'), [ST.STORM['edge_street']] + ST.STORM['edge_squad']):
    items += A.avatar_items(st, {'pos': p, 'yaw': -95})
tm('edge: town + wall + 4 avatars (twilight)', {'cam': cam, 'items': items, **look('twilight', center=ST.STORM['edge_street'])})
cam = dict(ST.CAMS['hook_guy'])
items = list(T.town_items()) + ST.storm_items(0.5, cam)
for st, p in zip(('blondie', 'stu1', 'stu5', 'stu8'), [ST.STORM['guy']] + ST.STORM['jumped_spots']):
    items += A.avatar_items(st, {'pos': p, 'yaw': 20})
tm('hook: town + wall + 4 avatars (storm)', {'cam': cam, 'items': items, **look('storm', center=ST.STORM['guy'])})
cam = dict(ST.CAMS['tower'])
for det in ('cheap', 'kit'):
    t0 = time.time(); tw = ST.tower_items(0.8) ; cr = ST.chest_rain(0.8, 0.0, detail=det); dtb = time.time() - t0
    items = list(T.town_items()) + ST.storm_items(0.5, cam) + tw + cr + A.avatar_items('vince', {'pos': ST.TOWER['street_spot'], 'yaw': 48})
    print('tower build', round(dtb, 4), 's; tower', len(tw), 'rain', len(cr))
    tm('tower k=0.8 rain ' + det, {'cam': cam, 'items': items, **look('day', center=ST.TOWER['street_spot'], radius=45)})

# continuity: 3 consecutive frames
R2 = Renderer(540, 960)
def strip(name, fn, ts):
    ims = [R2.render(fn(t)) for t in ts]
    a = [np.asarray(i, float) for i in ims]
    d = [np.abs(a[i + 1] - a[i]).mean() for i in range(len(a) - 1)]
    mx = [np.abs(a[i + 1] - a[i]).max(axis=2) for i in range(len(a) - 1)]
    print(name, 'mean abs diff', [round(x, 2) for x in d], 'pixels >60:', [int((m > 60).sum()) for m in mx])
    sheet = Image.new('RGB', (540 * len(ims), 960))
    for i, im in enumerate(ims):
        sheet.paste(im, (540 * i, 0))
    sheet.save(os.path.join(OUT, name + '.png'))

cw = {'pos': (14.0, 5.0, 12.0), 'target': (34.0, 14.0, 2.0), 'fov': 50}
for t0 in (2.0, 9.97):
    strip(f'consec_wall_{t0}', lambda t: {'cam': cw, 'items': list(T.town_items()) + ST.storm_items(t, cw), **look('day')},
          [t0, t0 + 1 / 30, t0 + 2 / 30])
ct = dict(ST.CAMS['tower'])
for k0 in (0.7, 1.0):
    strip(f'consec_rain_{k0}', lambda k: {'cam': ct, 'items': list(T.town_items()) + ST.tower_items(k) + ST.chest_rain(k, k * 1.5)
                                          + A.avatar_items('vince', {'pos': ST.TOWER['street_spot'], 'yaw': 48}),
                                          **look('day', center=ST.TOWER['street_spot'], radius=45)},
          [k0, k0 + 1 / 45, k0 + 2 / 45])
