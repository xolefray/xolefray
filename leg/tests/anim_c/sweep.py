import sys, math, itertools
sys.path.insert(0, '/home/user/xolefray/leg')
import numpy as np
import shots_c as C, toon as T
from engine import project
MB = 'milo_boxers'
best = []
pts = {'bowl': (1.4, 1.45, -2.7), 'bowlL': (0.75, 1.3, -2.7), 'lid': (1.4, 3.3, -3.9), 'base': (1.4, 0.2, -2.3)}
for yaw in (60, 75, 90, 105):
    for hx, hz in ((-0.9, -1.0), (-0.6, -0.4), (-1.2, -1.6), (-0.4, 0.3), (0.0, 0.6)):
        # milo pos so that his head lands at (hx, ., hz)
        q = T.slide_phone({'pos': (0, 0, 0), 'yaw': yaw}, 1.0)
        h0 = T.head_center(MB, q)
        pos = (hx - h0[0], 0, hz - h0[2])
        q = T.slide_phone({'pos': pos, 'yaw': yaw, 'leg_r_state': 'awake', 'knee_r_brows': 'curious'}, 1.0)
        q.update(leg_r=(-135, 4), knee_r_turn=180)
        H = T.head_center(MB, q)
        for cx, cy, cz, hxy in itertools.product((0.5,1.5, 2.5, 3.5, 4.5,6.0), (0.6, 1.2, 2.0,3.0), (-1.6, 0.0, 1.5, 3.0, 4.5), ((250,450),(700,450),(450,450))):
            if cx > 3.2 and cz < -2.0: continue
            d = math.dist((cx, cy, cz), H)
            fov = 2 * math.degrees(math.atan(0.95 * 1920 / 390 / 2 / d))
            if fov > 70: continue
            c = C.aim((cx, cy, cz), H, fov, hxy)
            f = C.face_px(c, MB, q)
            P = {k: project(c, v) for k, v in pts.items()}
            kn = project(c, T.knee_point(MB, q, 'r'))
            ok = all(60 < P[k][0] < 1000 and 150 < P[k][1] < 1700 for k in ('bowl', 'base')) and P['bowl'][2] > 0
            if ok:
                best.append((yaw, (hx, hz), (cx, cy, cz), round(fov), f, {k: tuple(round(v) for v in P[k][:2]) for k in P}, tuple(round(v) for v in kn[:2])))
for b in best[:60]:
    print(b)
print(len(best))
