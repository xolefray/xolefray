import sys, itertools, math
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
from engine import project
hc = (24.0, 4.784, -2.75)
armends = [(26.13, 0.73, 0.42), (24.81, 0.73, 0.42), (22.03, 0.65, 0.69), (23.35, .65, .69)]
feet = (24.0, 0, -2.75)
res = []
for dx, h, d, fov, ty, tz in itertools.product((-2, 0, 2, 4), (5, 7, 9, 11, 13, 15), (6, 8, 10, 12, 14, 17), (24, 28, 32, 36, 40, 46), (1.0, 2.0, 3.0), (-2.5, -1.0, 0.5)):
    cam = {'pos': (24 + dx, h, -2.75 + d), 'target': (24 + dx * 0.2, ty, tz), 'fov': fov}
    c = project(cam, hc); a = project(cam, (hc[0], hc[1] + .6, hc[2])); b = project(cam, (hc[0], hc[1] - .6, hc[2]))
    hs = abs(a[1] - b[1])
    ae = [project(cam, p) for p in armends]
    pen = max(0, 225 - hs) * 2 + max(0, 760 - c[1] + hs/2) + max(0, c[1] + hs/2 - 1250)
    for p in ae:
        pen += max(0, 1250 - p[1]) + max(0, p[1] - 1560) + max(0, 80 - p[0]) + max(0, p[0] - 940)
    res.append((pen, round(hs), cam, [round(v) for v in c[:2]], [tuple(round(v) for v in p[:2]) for p in ae], round(project(cam, feet)[1])))
res.sort(key=lambda r: r[0])
for r in res[:15]: print(r)
