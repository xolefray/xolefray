import sys, math, itertools
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
import numpy as np
from engine import project
import props_gym as G, avatar as A
base = G.stand_after(G.GYM['bench'], 180)
rig = G.bench_rig(G.GYM['bench'], 180, 1.0, 0)
tr = [rig['truck_top'], (18.6, 5.0, -5.15), (18.6, 8.5, -5.15)]
res = []
for sx, sz, tw in itertools.product((24.0, 25.0, 26.0), (-8.0, -6.5, -5.0, -3.5), (1.0, 1.4, 1.954)):
    for phi in range(90, 160, 10):
        yaw = phi
        pose0 = G.flex_pose(dict(base, pos=(sx, 0.0, sz), yaw=yaw), 1.0)
        hc = A.head_center('gymbro', pose0)
        it = G.arms_off('gymbro', pose0, tw, G.GYM['driveway_dir'], fx=False)
        ends = [(i['m'][0][3], i['m'][1][3], i['m'][2][3]) for i in (it[0], it[3], it[4], it[7])]
        for R, H, fov in itertools.product((6, 7, 8, 9, 10), (6, 7, 8, 9, 10), (44, 50, 56)):
            a_ = math.radians(phi)
            cp = (hc[0] + R * math.sin(a_), H, hc[2] + R * math.cos(a_))
            if cp[2] < -11.5:
                continue
            for ty, lat in itertools.product((4.2, 4.8, 5.4), (-1.0, 0.0, 1.0)):
                tg = (hc[0] + lat * math.cos(a_), ty, hc[2] - lat * math.sin(a_))
                cam = {'pos': cp, 'target': tg, 'fov': fov}
                c = project(cam, hc); a = project(cam, (hc[0], hc[1] + .6, hc[2])); b = project(cam, (hc[0], hc[1] - .6, hc[2]))
                hs = abs(a[1] - b[1])
                if hs < 222 or c[1] - hs / 2 < 765 or c[1] + hs / 2 > 1300 or not 200 < c[0] < 860:
                    continue
                pe = [project(cam, p) for p in ends]
                pen = sum(max(0, 1260 - p[1]) + max(0, p[1] - 1555) + max(0, 80 - p[0]) + max(0, p[0] - 940) for p in pe)
                tp = [project(cam, p) for p in tr]
                tpen = sum(max(0, -p[0]) + max(0, p[0] - 1080) for p in tp[1:])
                res.append((round(pen + tpen + (1.954 - tw) * 60), sx, sz, tw, phi, round(hs), cam, (round(c[0]), round(c[1])), [(round(p[0]), round(p[1])) for p in pe], [(round(p[0]), round(p[1])) for p in tp]))
res.sort(key=lambda r: r[0])
for r in res[:15]: print(r)
