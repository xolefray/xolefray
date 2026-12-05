import sys, itertools, math
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
from engine import project
import props_gym as G
hc = (24.0, 4.784, -2.75)
arms = [(25.47, 0.73, 0.42), (22.69, 0.65, 0.69)]
armends = [(26.13, 0.73, 0.42), (24.81, 0.73, 0.42), (22.03, 0.65, 0.69), (23.35, .65, .69)]
rig = G.bench_rig(G.GYM['bench'], 180, 1.0, 0)
tt = rig['truck_top']
res = []
for dx, h, d, fov, ty, tz in itertools.product((0, 2, 4), (6, 8, 10, 12), (8, 10, 12, 14), (28, 32, 36, 40), (2.0, 2.6, 3.2), (-1.5, -0.5)):
    cam = {'pos': (24 + dx, h, -2.75 + d), 'target': (24 + dx * 0.3, ty, tz), 'fov': fov}
    c = project(cam, hc); a = project(cam, (hc[0], hc[1] + .6, hc[2])); b = project(cam, (hc[0], hc[1] - .6, hc[2]))
    hs = abs(a[1] - b[1])
    ap = [project(cam, p) for p in arms]; ae = [project(cam, p) for p in armends]
    tp = project(cam, tt)
    ok = hs >= 225 and 800 <= c[1] <= 1150 and all(1270 <= p[1] <= 1530 and 90 <= p[0] <= 930 for p in ae)
    if ok:
        armpx = abs(ae[0][0] - ae[1][0])
        res.append((hs, armpx, cam, [round(v) for v in c[:2]], [tuple(round(v) for v in p[:2]) for p in ap], tuple(round(v) for v in tp[:2])))
res.sort(key=lambda r: -r[0])
for r in res[:25]: print(r)
print(len(res))
