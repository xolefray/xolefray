import sys, itertools, math
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
from engine import project
hc = (24.0, 4.784, -2.75)
armends = [(26.13, 0.73, 0.42), (24.81, 0.73, 0.42), (22.03, 0.65, 0.69), (23.35, .65, .69)]
res = []
for phi, r, h, fov, ty in itertools.product(range(-40, 100, 10), (7, 9, 11, 13, 16), (4, 6, 8, 10, 12), (26, 30, 34, 38, 44, 50), (1.5, 2.5, 3.5)):
    a_ = math.radians(phi)
    cp = (24 + r * math.sin(a_), h, -1.2 + r * math.cos(a_))
    cam = {'pos': cp, 'target': (24.0, ty, -1.2), 'fov': fov}
    c = project(cam, hc); a = project(cam, (hc[0], hc[1] + .6, hc[2])); b = project(cam, (hc[0], hc[1] - .6, hc[2]))
    hs = abs(a[1] - b[1])
    ae = [project(cam, p) for p in armends]
    pen = max(0, 230 - hs) * 2 + max(0, 770 - c[1] + hs/2) + max(0, c[1] + hs/2 - 1250) + max(0, 120 - c[0]) + max(0, c[0] - 880)
    for p in ae:
        pen += max(0, 1260 - p[1]) + max(0, p[1] - 1550) + max(0, 90 - p[0]) + max(0, p[0] - 930)
    res.append((round(pen), phi, round(hs), cam, [round(v) for v in c[:2]], [tuple(round(v) for v in p[:2]) for p in ae]))
res.sort(key=lambda r: r[0])
for r in res[:20]: print(r)
