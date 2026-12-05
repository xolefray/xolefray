import sys, math, itertools
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
from engine import project
import props_gym as G, avatar as A
from timing import CUE
ta = CUE['freeze'] - CUE['s10_pop1']
base = G.stand_after(G.GYM['bench'], 180)
res = []
for P0, yaw, dz, din, ats in itertools.product(((23.0, 0.0, -1.0), (23.5, 0.0, -0.5)), (30,), (3.0, 3.5, 4.0), (0.0, 0.3), (0.4, 0.6)):
  pose0 = G.flex_pose(dict(base, pos=P0, yaw=yaw), 1.0)
  hc = A.head_center('gymbro', pose0)
  if True:
    it = G.arms_off('gymbro', pose0, 0.8 + (ta - 0.8) * ats, G.GYM['driveway_dir'], fx=False)
    pts = []
    for k, i in enumerate(it):
        x = i['m'][0][3]; s = 1 if k < 4 else -1  # right arm at +x side
        pts.append((x - s * din, i['m'][1][3], i['m'][2][3] - dz))
    for phi, R, H, fov, ty, lat in itertools.product(range(22, 50, 6), (8, 9, 10), (10, 11, 12, 13), (40, 46, 52), (4.8, 5.4, 6.0, 6.6), (-0.5, 0, 0.5)):
        a_ = math.radians(phi)
        cp = (hc[0] + R * math.sin(a_), H, hc[2] + R * math.cos(a_))
        cam = {'pos': cp, 'target': (hc[0] + lat * math.cos(a_), ty, hc[2] - lat * math.sin(a_)), 'fov': fov}
        c = project(cam, hc); a = project(cam, (hc[0], hc[1] + .6, hc[2])); b = project(cam, (hc[0], hc[1] - .6, hc[2]))
        hs = abs(a[1] - b[1])
        if hs < 225 or c[1] - hs / 2 < 775 or c[1] + hs / 2 > 1290 or not 300 < c[0] < 800:
            continue
        pe = [project(cam, p) for p in pts]
        feet = project(cam, P0)
        pen = sum(max(0, 1270 - p[1]) + max(0, p[1] - 1550) + max(0, 90 - p[0]) + max(0, p[0] - 930) for p in pe)
        for p in pe:   # not hidden behind the legs
            if abs(p[0] - feet[0]) < hs * 0.95:
                pen += 100
        tr = project(cam, (18.6, 7.0, -5.15))
        pen += max(0, 120 - tr[0]) + max(0, tr[0] - 960) + max(0, tr[1] - c[1]) + abs(phi - yaw)
        res.append((round(pen + dz * 10), P0, yaw, dz, din, ats, round(hs), cam, (round(c[0]), round(c[1])), (round(feet[0]), round(feet[1])), [(round(p[0]), round(p[1])) for p in pe[::3]], (round(tr[0]), round(tr[1]))))
res.sort(key=lambda r: r[0])
for r in res[:10]: print(r)
