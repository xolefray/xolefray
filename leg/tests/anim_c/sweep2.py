import sys, math, itertools
sys.path.insert(0, '/home/user/xolefray/leg')
import numpy as np
import shots_c as C, toon as T
from engine import project
MB = 'milo_boxers'
res = []
C.LEG09_LEAN = (145.0, 45.0, 95.0)
for sx, sz, yaw in itertools.product((-1.9, -1.4, -2.4), (-1.1, -0.2, 0.8), (-16, 10, 30)):
    C.SIT09 = (sx, 0.0, sz); C.SIT09_YAW = yaw
    C.PHONE_END = (0.62, 0, -2.05)
    q = C._sit09(0.0, 1.0, head_yaw=4)
    H = T.head_center(MB, q)
    for cx, cy, cz, hxy in itertools.product((-4.5, -3.0, -1.5, 0.0), (1.6, 2.2, 3.0), (3.0, 4.5, 6.0), ((330, 480), (400, 520))):
        d = math.dist((cx, cy, cz), H)
        fov = 2 * math.degrees(math.atan(0.95 * 1920 / 420 / 2 / d))
        if fov > 75: continue
        c = C.aim((cx, cy, cz), H, fov, hxy)
        f = C.face_px(c, MB, q)
        bw = project(c, (1.4, 1.45, -2.7)); bl = project(c, (0.8, 1.3, -2.7)); ph = project(c, C.PHONE_END)
        lid = project(c, (1.4, 3.2, -3.9))
        kn = project(c, T.knee_point(MB, q, 'r'))
        if bw[2] <= 0: continue
        sc = 0
        ok = (bw[0] < 960 and ph[0] < 940 and ph[1] < 1100 and kn[0] < 940 and kn[1] < 1040 and kn[0] > 120 and f[2] > 390 and bw[0] > 600)
        if ok:
            res.append((round(f[2]), (sx, sz, yaw), (cx, cy, cz), hxy, round(fov), [round(v) for v in bw[:2]], [round(v) for v in ph[:2]], [round(v) for v in kn[:2]], [round(v) for v in lid[:2]]))
res.sort(key=lambda r: -r[0])
for r in res[:25]: print(r)
print(len(res))
