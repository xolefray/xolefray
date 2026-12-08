import os, sys, time, math
ROOT = '/home/user/xolefray/static-shock'; sys.path.insert(0, ROOT)
import numpy as np
from engine import Renderer, trans
import toon as T
from world import look
R = Renderer(540, 960)
def fr(items, cam, c=(0,2,0)):
    g = {'kind': 'box', 'size': (200.0, 0.3, 200.0), 'color': (200, 204, 196), 'bevel': False, 'cast': False, 'm': trans(0, -0.15, 0)}
    return {'cam': cam, 'items': [g] + items, **look('day', center=c, radius=10)}
st = sys.argv[1] if len(sys.argv) > 1 else 'milo'
items = T.avatar_items(st, {'pos': (-1.2, 0, 0), 'yaw': 0}) + T.avatar_items(st, {'pos': (1.3, 0, 0), 'yaw': 35, 'face': 'angry'})
t0=time.time(); im = R.render(fr(items, {'pos': (0, 3.0, 10.5), 'target': (0, 2.7, 0), 'fov': 40})); print(len(items), time.time()-t0)
im.save(ROOT + '/tests/cast/quick.png')
hc = T.head_center(st, {'pos': (-1.2, 0, 0)})
im = R.render(fr(T.avatar_items(st, {'pos': (-1.2, 0, 0)}), {'pos': (hc[0]+0.4, hc[1], hc[2]+2.2), 'target': hc, 'fov': 30}))
im.save(ROOT + '/tests/cast/quick_head.png')
