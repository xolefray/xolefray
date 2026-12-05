import sys, math, itertools
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
from engine import project
import props_gym as G, avatar as A
from timing import CUE
ta = CUE['freeze'] - CUE['s10_pop1']
base = G.stand_after(G.GYM['bench'], 180)
res = []
for P0 in ((23.0, 0.0, -1.0), (24.0, 0.0, -1.5)):
  for yaw in (30, 50, 70):
    pose0 = G.flex_pose(dict(base, pos=P0, yaw=yaw), 1.0)
    hc = A.head_center('gymbro', pose0)
    for ats in (0.4, 0.7):
      it = G.arms_off('gymbro', pose0, 0.8 + (ta - 0.8) * ats, G.GYM['driveway_dir'], fx=False)
      raw = [(i['m'][0][3], i['m'][1][3], i['m'][2][3]) for i in it]
      for dxw, dzw in itertools.product((-2.5, -1.5, -0.5, 0.5), (-3.5, -2.5, -1.5)):
        pts = [(p[0] + dxw, p[1], p[2] + dzw) for p in raw]
        for phi, R, H, fov, ty in itertools.product(range(20, 90, 10), (8, 9, 10, 11), (8, 9, 10, 11), (40, 46, 52), (4.8, 5.4, 6.0)):
            a_ = math.radians(phi)
            cp = (hc[0] + R * math.sin(a_), H, hc[2] + R * math.cos(a_))
            cam = {'pos': cp, 'target': (hc[0], ty, hc[2]), 'fov': fov}
            c = project(cam, hc); a = project(cam, (hc[0], hc[1] + .6, hc[2])); b = project(cam, (hc[0], hc[1] - .6, hc[2]))
            hs = abs(a[1] - b[1])
            if hs < 225 or c[1] - hs / 2 < 775 or c[1] + hs / 2 > 1290:
                continue
            pe = [project(cam, p) for p in pts]
            feet = project(cam, P0)
            pen = sum(max(0, 1270 - p[1]) + max(0, p[1] - 1550) + max(0, 110 - p[0]) + max(0, p[0] - 920) for p in pe)
            for p in pe:
                if abs(p[0] - c[0]) < hs * 0.9:
                    pen += 60
            tr = project(cam, (18.6, 7.0, -5.15))
            pen += max(0, 100 - tr[0]) + max(0, tr[0] - 980) + max(0, tr[1] - c[1] + 200) + 0.5 * abs(phi - yaw) + 20 * (abs(dxw) + abs(dzw))
            res.append((round(pen), P0, yaw, ats, dxw, dzw, round(hs), cam, (round(c[0]), round(c[1])), [(round(p[0]), round(p[1])) for p in pe[::3]], (round(tr[0]), round(tr[1]))))
res.sort(key=lambda r: r[0])
for r in res[:10]: print(r)
