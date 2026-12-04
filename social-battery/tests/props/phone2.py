from harness import *
import avatar as A
ims = []
combos = [(70, 0, (180, -120, 0), (0, -0.1, 0.3)), (85, 5, (180, -125, 0), (0, -0.1, 0.25)), (100, 10, (180, -135, 0), (0, -0.1, 0.2)),
          (75, -15, (180, -120, 0), (0, -0.1, 0.3))]
for fwd, side, rot, off in combos:
    pose = {'pos': (0, 0, 0), 'yaw': 0, 'arm_r': (fwd, side), 'head_pitch': 16, 'head_yaw': 12, 'face': 'happy', 'look': (0.3, -1),
            'prop_r': {'name': 'phone', 'rot': rot, 'offset': off}}
    it = floor_items(wall=False) + A.avatar_items('milo', pose)
    for cy in (-35, 35):
        cam = orbit((0.3, 4.0, 0.5), 12, cy, 8, 30)
        ims.append(label(render(cam, it), 'f%d s%d cam%d' % (fwd, side, cy)))
pose = {'pos': (0, 0, 0), 'yaw': 0, 'arm_r': (85, 5), 'head_pitch': 16, 'head_yaw': 12, 'face': 'happy', 'look': (0.3, -1),
        'prop_r': {'name': 'phone', 'rot': (180, -125, 0), 'offset': (0, -0.1, 0.25)}}
it = floor_items(wall=False) + A.avatar_items('milo', pose)
ims.append(label(render({'pos': (-1.0, 6.6, -2.2), 'target': (1.2, 3.9, 1.8), 'fov': 42}, it), 'OTS'))
sheet(ims, 5, OUT + '/phone2.png')
