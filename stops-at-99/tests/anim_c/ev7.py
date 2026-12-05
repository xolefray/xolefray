import sys, math, itertools, ast
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
from engine import project
import props_gym as G, avatar as A
from timing import CUE
ta = CUE['freeze'] - CUE['s10_pop1']
rig = G.bench_rig(G.GYM['bench'], 180, 1.0, 0)
def ev(pos, yaw, cam, ats=1.0):
    pose0 = G.flex_pose(dict(G.stand_after(G.GYM['bench'], 180), pos=pos, yaw=yaw), 1.0)
    hc = A.head_center('gymbro', pose0)
    c = project(cam, hc); a = project(cam, (hc[0], hc[1] + .6, hc[2])); b = project(cam, (hc[0], hc[1] - .6, hc[2]))
    it = G.arms_off('gymbro', pose0, 0.8 + (ta - 0.8) * ats, G.GYM['driveway_dir'], fx=False)
    pe = [project(cam, (i['m'][0][3], i['m'][1][3], i['m'][2][3])) for i in it]
    w = [(round(i['m'][0][3], 1), round(i['m'][2][3], 1)) for i in it[::3]]
    print('head', round(c[0]), round(c[1]), round(abs(a[1] - b[1])), 'feet', [round(v) for v in project(cam, pos)[:2]],
          'arms', [(round(p[0]), round(p[1])) for p in pe[::3]], 'world', w, 'plate', [round(v) for v in project(cam, (23.4, 3.8, -5.15))[:2]],
          'truckmid', [round(v) for v in project(cam, (18.6, 7.0, -5.15))[:2]], [round(v) for v in project(cam, (18.6, 7.0, 0.0))[:2]])
for s in sys.argv[1:]:
    d = ast.literal_eval(s); print(d); ev(**d)
