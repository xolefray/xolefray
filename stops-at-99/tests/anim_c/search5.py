import sys, itertools, math
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
from engine import project
import props_gym as G, avatar as A
base = G.stand_after(G.GYM['bench'], 180)
rig = G.bench_rig(G.GYM['bench'], 180, 1.0, 0)
arms = {}
best = []
for phi in range(0, 150, 10):
    for dyaw in (-30, -15, 0):
        yaw = phi + dyaw
        pose0 = G.flex_pose(dict(base, yaw=yaw), 1.0)
        hc = A.head_center('gymbro', dict(pose0, **G.arms_pose_keys(2.0)))
        for tw in (1.954, 1.6, 1.3):
            it = G.arms_off('gymbro', pose0, tw, G.GYM['driveway_dir'], fx=False)
            ends = [(i['m'][0][3], i['m'][1][3], i['m'][2][3]) for i in it]
            ends = [ends[0], ends[3], ends[4], ends[7]]
            for R, H, fov in itertools.product((6, 7, 8, 9, 10, 12), (6, 7, 8, 9, 10, 11, 12, 13), (38, 44, 50, 56, 62)):
                a_ = math.radians(phi)
                cp = (hc[0] + R * math.sin(a_), H, hc[2] + R * math.cos(a_))
                for ty, lat in itertools.product((0.5, 1.2, 1.9, 2.6, 3.3, 4.0), (-1.5, -0.75, 0, 0.75, 1.5)):
                    tg = (hc[0] + lat * math.cos(a_), ty, hc[2] - lat * math.sin(a_))
                    cam = {'pos': cp, 'target': tg, 'fov': fov}
                    c = project(cam, hc); a = project(cam, (hc[0], hc[1] + .6, hc[2])); b = project(cam, (hc[0], hc[1] - .6, hc[2]))
                    hs = abs(a[1] - b[1])
                    if hs < 215 or not (760 + hs / 2 <= c[1] <= 1300 - hs / 2) or not (150 < c[0] < 860):
                        continue
                    pe = [project(cam, p) for p in ends]
                    pen = sum(max(0, 1250 - p[1]) + max(0, p[1] - 1560) + max(0, 70 - p[0]) + max(0, p[0] - 940) for p in pe)
                    best.append((round(pen), -round(hs), phi, yaw, tw, cam, (round(c[0]), round(c[1])), [(round(p[0]), round(p[1])) for p in pe], [round(v) for v in project(cam, rig['truck_top'])[:2]]))
best.sort(key=lambda r: (r[0], r[1]))
for r in best[:25]: print(r)
print(len(best))
