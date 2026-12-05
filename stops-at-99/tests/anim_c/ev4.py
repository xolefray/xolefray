import sys, math, ast, itertools
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
import numpy as np
from engine import project
import props_gym as G, avatar as A
base = G.stand_after(G.GYM['bench'], 180)
rig = G.bench_rig(G.GYM['bench'], 180, 1.0, 0)
def arms(yaw, tw, f):
    pose0 = G.flex_pose(dict(base, yaw=yaw), 1.0)
    it = G.arms_off('gymbro', pose0, tw, G.GYM['driveway_dir'], fx=False)
    feet = np.array(base['pos'])
    out = []
    for sl in (it[:4], it[4:]):
        ps = np.array([[i['m'][0][3], i['m'][1][3], i['m'][2][3]] for i in sl])
        c = ps.mean(0); d = feet - c; d[1] = 0; d[2] = 0 if True else d[2]
        out.append([tuple(p + f * d) for p in (ps[0], ps[-1])])
    return pose0, out
res = []
for yaw, tw, f in itertools.product((110, 125, 140), (1.0, 1.954), (0.0, 0.3)):
    pose0, ar = arms(yaw, tw, f)
    hc = A.head_center('gymbro', pose0)
    for phi, R, H, fov in itertools.product(range(100, 160, 8), (6, 7, 8, 9, 10), (7, 8, 9, 10, 11), (44, 50, 56)):
        a_ = math.radians(phi)
        cp = (hc[0] + R * math.sin(a_), H, hc[2] + R * math.cos(a_))
        for ty in (3.0, 3.6, 4.2, 4.8, 5.4):
            cam = {'pos': cp, 'target': (hc[0], ty, hc[2]), 'fov': fov}
            c = project(cam, hc); a = project(cam, (hc[0], hc[1] + .6, hc[2])); b = project(cam, (hc[0], hc[1] - .6, hc[2]))
            hs = abs(a[1] - b[1])
            if hs < 220 or c[1] - hs / 2 < 760 or c[1] + hs / 2 > 1300:
                continue
            pe = [project(cam, p) for arm in ar for p in arm]
            pen = sum(max(0, 1250 - p[1]) + max(0, p[1] - 1560) + max(0, 80 - p[0]) + max(0, p[0] - 940) for p in pe)
            ang = abs(phi - yaw)
            res.append((round(pen) + f * 100 + ang, yaw, tw, f, round(hs), cam, (round(c[0]), round(c[1])), [(round(p[0]), round(p[1])) for p in pe], [round(v) for v in project(cam, rig['bar'])[:2]]))
res.sort(key=lambda r: r[0])
for r in res[:12]: print(r)
