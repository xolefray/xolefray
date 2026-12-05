import sys, math, ast
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
import numpy as np
from engine import project
import props_gym as G, avatar as A
base = G.stand_after(G.GYM['bench'], 180)
rig = G.bench_rig(G.GYM['bench'], 180, 1.0, 0)
pose0 = G.flex_pose(dict(base), 1.0)
hc = A.head_center('gymbro', pose0)
def ev(cam, tw=1.2, off=0.6):
    c = project(cam, hc); a = project(cam, (hc[0], hc[1] + .6, hc[2])); b = project(cam, (hc[0], hc[1] - .6, hc[2]))
    it = G.arms_off('gymbro', pose0, tw, G.GYM['driveway_dir'], fx=False)
    out = []
    for sl, dx in ((it[:4], -off), (it[4:], off)):
        e = [project(cam, (i['m'][0][3] + dx, i['m'][1][3], i['m'][2][3])) for i in (sl[0], sl[-1])]
        out.append([(round(p[0]), round(p[1])) for p in e])
    print('head', round(c[0]), round(c[1]), round(abs(a[1]-b[1])), 'feet', [round(v) for v in project(cam, base['pos'])[:2]], 'arms', out,
          'truck', [round(v) for v in project(cam, rig['truck_top'])[:2]], 'bar', [round(v) for v in project(cam, rig['bar'])[:2]],
          'plateL', [round(v) for v in project(cam, (23.4, 3.8, -5.15))[:2]])
for s in sys.argv[1:]:
    d = ast.literal_eval(s); print(d); ev(**d)
