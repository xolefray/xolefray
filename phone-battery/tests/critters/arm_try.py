import sys, numpy as np
sys.path.insert(0, '/home/user/xolefray/phone-battery')
sys.path.insert(0, '/home/user/xolefray/phone-battery/tests/critters')
from sheets import *
P = (0, 0, 0)
tiles = []
for roll in (0, 180):
    M = C.car_matrix(P, 0, roll)
    n = M[:3, :3] @ np.array([1.0, 0, 0]); fwd = M[:3, :3] @ np.array([0, 0, 1.0])
    target = np.array(C.car_point(P, 0, roll, 0, C.CAR['window']))
    for arm in ((-35, 80), (-55, 60), (-20, 105), (-40, 120)):
        pose = C.car_driver_pose(P, 0, roll=roll, head_yaw=60, face='deadpan')
        pose['arm_r'] = arm
        it = C.car_items(P, 0, roll=roll) + A.avatar_items('town5', pose)
        cp = target + n * 8.0 + fwd * 2.5 + np.array([0, 0.3, 0])
        cam = {'pos': tuple(cp), 'target': tuple(target), 'fov': 38}
        tiles.append(label(render(frame(cam, it, tuple(target))), 'r%d arm %s' % (roll, arm)))
sheet('arm_try.png', tiles, cols=4)
