import sys, itertools, math
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
import numpy as np
from engine import project
import props_gym as G, avatar as A, props as P
base = G.stand_after(G.GYM['bench'], 180)
rig = G.bench_rig(G.GYM['bench'], 180, 1.0, 0)
tt = rig['truck_top']; barp = rig['bar']
def arm_centres(pose, t):
    it = G.arms_off('gymbro', pose, t, G.GYM['driveway_dir'], fx=False)
    ps = [np.array([i['m'][0][3], i['m'][1][3], i['m'][2][3]], float) for i in it]
    return ps[:4], ps[4:]
res = []
for yaw in (45, 60, 75, 90):
    pose = G.flex_pose(dict(base, yaw=yaw), 1.0)
    pose = dict(pose, **G.arms_pose_keys(2.0))
    hc = A.head_center('gymbro', pose)
    for tw in (1.954, 1.4):
        ra, la = arm_centres(G.flex_pose(dict(base, yaw=yaw), 1.0), tw)
        pts = ra + la
        for phi, r, h, fov, ty in itertools.product(range(50, 130, 10), (6, 7, 8, 9, 10, 12), (6, 7, 8, 9, 10, 11), (34, 40, 46, 52, 58), (1.5, 2.5, 3.5)):
            a_ = math.radians(phi)
            cp = (hc[0] + r * math.sin(a_), h, hc[2] + r * math.cos(a_))
            cam = {'pos': cp, 'target': (hc[0], ty, hc[2] + 0.5), 'fov': fov}
            c = project(cam, hc); a = project(cam, (hc[0], hc[1] + .6, hc[2])); b = project(cam, (hc[0], hc[1] - .6, hc[2]))
            hs = abs(a[1] - b[1])
            pen = max(0, 235 - hs) * 2 + max(0, 775 - c[1] + hs/2) * 2 + max(0, c[1] + hs/2 - 1250) + max(0, 150 - c[0]) + max(0, c[0] - 850)
            ae = [project(cam, tuple(p)) for p in pts]
            for p in ae:
                pen += max(0, 1270 - p[1]) + max(0, p[1] - 1545) + max(0, 90 - p[0]) + max(0, p[0] - 930)
            ttp = project(cam, tt)
            # face visibility: angle between face dir and camera dir
            fd = (math.sin(math.radians(yaw)), math.cos(math.radians(yaw)))
            cd = (cp[0] - hc[0], cp[2] - hc[2]); n = math.hypot(*cd); cd = (cd[0]/n, cd[1]/n)
            ang = math.degrees(math.acos(max(-1, min(1, fd[0]*cd[0] + fd[1]*cd[1]))))
            pen += max(0, ang - 35) * 3 + (1.954 - tw) * 20
            res.append((round(pen), yaw, tw, round(hs), round(ang), cam, [round(v) for v in c[:2]], [tuple(round(v) for v in p[:2]) for p in ae], tuple(round(v) for v in ttp[:2])))
res.sort(key=lambda r: r[0])
for r in res[:20]: print(r)
