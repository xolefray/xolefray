import sys, math, itertools
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
import numpy as np
from engine import project
import props_gym as G, avatar as A
import shots_c as S
from timing import CUE
ta = CUE['freeze'] - CUE['s10_pop1']
P0 = S.LIFT_POS
res = []
for yaw, ats, dphi, R, H, fov in itertools.product((100, 115, 130, 145), (0.7, 1.0), (-30, -15, 0, 15), (7.5, 8.5, 9.5, 10.5), (7, 8, 9), (46, 52, 58)):
    pose0 = G.flex_pose(dict(G.stand_after(S.BENCH, 180), pos=P0, yaw=yaw), 1.0)
    hc = A.head_center('gymbro', pose0)
    tw = 0.8 + (ta - 0.8) * ats
    it = G.arms_off('gymbro', pose0, tw, G.GYM['driveway_dir'], fx=False)
    phi = math.radians(yaw + dphi)
    cp = (hc[0] + R * math.sin(phi), H, hc[2] + R * math.cos(phi))
    if cp[2] < -11.3:
        continue
    for ty in (4.2, 4.8, 5.4, 6.0):
        cam = {'pos': cp, 'target': (hc[0], ty, hc[2]), 'fov': fov}
        c = project(cam, hc); a = project(cam, (hc[0], hc[1] + .6, hc[2])); b = project(cam, (hc[0], hc[1] - .6, hc[2]))
        hs = abs(a[1] - b[1])
        if hs < 222 or c[1] - hs / 2 < 770 or c[1] + hs / 2 > 1290:
            continue
        feet = project(cam, P0); hip = project(cam, (P0[0], 2.0, P0[2]))
        pe = [project(cam, (i['m'][0][3], i['m'][1][3], i['m'][2][3])) for i in it]
        pen = sum(max(0, 1260 - p[1]) + max(0, p[1] - 1555) + max(0, 80 - p[0]) + max(0, p[0] - 930) for p in pe)
        lw = hs * 1.1
        for p in pe:
            if abs(p[0] - feet[0]) < lw and p[1] > hip[1] - 50:
                pen += 200
        rb = project(cam, (21.0, 4.5, -5.15))
        pen += max(0, rb[0] - 1000) + max(0, -rb[0]) + abs(c[0] - 560) * 0.3
        res.append((round(pen), yaw, ats, dphi, round(hs), cam, (round(c[0]), round(c[1])), (round(feet[0]), round(feet[1])), [(round(p[0]), round(p[1])) for p in pe[::3]], (round(rb[0]), round(rb[1]))))
res.sort(key=lambda r: r[0])
for r in res[:10]: print(r)
