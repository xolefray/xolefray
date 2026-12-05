import sys, math
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
import numpy as np
from engine import project
import props_gym as G, avatar as A
base = G.stand_after(G.GYM['bench'], 180)
rig = G.bench_rig(G.GYM['bench'], 180, 1.0, 0)
def ev(cam, yaw=14, tw=1.954, hp=0):
    pose0 = G.flex_pose(dict(base, yaw=yaw), 1.0)
    pose = dict(pose0, head_pitch=hp, **G.arms_pose_keys(2.0))
    hc = A.head_center('gymbro', pose)
    c = project(cam, hc); a = project(cam, (hc[0], hc[1] + .6, hc[2])); b = project(cam, (hc[0], hc[1] - .6, hc[2]))
    it = G.arms_off('gymbro', pose0, tw, G.GYM['driveway_dir'], fx=False)
    ps = [project(cam, (i['m'][0][3], i['m'][1][3], i['m'][2][3])) for i in it]
    feet = project(cam, base['pos'])
    print('head', round(c[0]), round(c[1]), 'size', round(abs(a[1]-b[1])), 'feet y', round(feet[1]),
          'armR', [(round(p[0]), round(p[1])) for p in ps[:4:3]], 'armL', [(round(p[0]), round(p[1])) for p in ps[4::3]],
          'trucktop', [round(v) for v in project(cam, rig['truck_top'])[:2]], 'bar', [round(v) for v in project(cam, rig['bar'])[:2]])
if __name__ == '__main__':
    import ast
    for s in sys.argv[1:]:
        d = ast.literal_eval(s); print(d); ev(**d)
