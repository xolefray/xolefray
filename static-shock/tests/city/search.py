import sys, os, itertools, math
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import numpy as np, set_city as C, avatar as A
from engine import project
L = C.CITY
pp = {'pos': L['pole_stand'], 'yaw': 90, 'arm_r': (80, -40), 'arm_l': (80, -40)}
head = A.head_center('milo', pp)
best = []
for x in np.arange(-12, 6, 1.5):
  for y in np.arange(2, 14, 1.0):
    for z in np.arange(-1.6, 8, 1.0):
      if z < -1.4 and y < 8: continue
      for fov in (50, 56, 62):
        # aim: centre between hands and transformer
        tgt = (np.array(L['pole_hit']) + np.array(L['transformer'])) / 2
        for dy in (-3, -1.5, 0, 1.5, 3):
          for dx in (-3, 0, 3):
            cam = {'pos': (x, y, z), 'target': (tgt[0] + dx, tgt[1] + dy, tgt[2]), 'fov': fov}
            h = project(cam, L['pole_hit']); t = project(cam, L['transformer']); hd = project(cam, head)
            f = project(cam, L['pole_stand'])
            if min(h[2], t[2], hd[2]) <= 0: continue
            if not (80 < h[0] < 940 and 80 < t[0] < 940 and 80 < hd[0] < 940): continue
            if not (200 < t[1] < 420 and 880 < h[1] < 1060 and 200 < hd[1] < 1080 and f[1] < 1900): continue
            sc = abs(t[0] - h[0]) * 0.5 + (h[1] - t[1]) - abs(hd[1] - h[1]) * 0.2 + 300.0 / (1 + abs(x - 3))
            best.append((sc, cam, [round(v) for v in h[:2]], [round(v) for v in t[:2]], [round(v) for v in hd[:2]], round(f[1])))
best.sort(key=lambda b: -b[0])
for b in best[:8]: print(b)
