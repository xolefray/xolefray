from harness import *
import avatar as A
from engine import trans, rot_x, rot_y, mat_trs
ims = []
for turn in (25, -25):
    pose = {'pos': (0, 0, 0), 'arm_r': (70, 0), 'head_pitch': 16, 'head_yaw': 14, 'face': 'happy', 'look': (0.3, -1),
            'prop_r': P.phone_held(70, turn=turn)}
    it = floor_items(wall=False) + A.avatar_items('milo', pose)
    ims.append(label(render(orbit((0.5, 3.9, 0.5), 13, 35, 8, 32), it), 'phone turn %d' % turn))
    ims.append(label(render({'pos': (-0.8, 6.3, -1.6), 'target': (1.4, 3.6, 2.0), 'fov': 40}, it), 'OTS turn %d' % turn))
# kevin stand-in holding box overhead
kp = {'pos': (-1.6, 0, 0.6), 'yaw': 15, 'arm_r': (172, -8), 'arm_l': (40, 30), 'face': 'evil_grin'}
H = A.hand_matrix('town2', kp, 'r')
for tilt in (35, 60):
    M = H @ rot_x(180) @ rot_x(tilt) @ trans(0, -0.6, P.BOX_D / 2 - 0.25)
    mp = {'pos': (1.2, 0, 1.2), 'yaw': -10, 'face': 'shocked', 'bend': 25, 'arm_l': (120, -30), 'arm_r': (120, -30), 'lift': -0.3}
    it = floor_items(wall=False) + A.avatar_items('town2', kp) + A.avatar_items('milo', mp) + P.prop('box', m=M, flaps=0.0)
    ims.append(label(render(orbit((0, 5.0, 0), 22, 0, 4, 38), it), 'overhead tilt %d' % tilt))
# clipboard
for k, (arm, rot, off) in enumerate([((55, -40), (0, 90, 0), (0, 0, 0)), ((60, -35), (180, -110, 0), (0, 0, -0.2))]):
    tp = {'pos': (0, 0, 0), 'arm_l': arm, 'face': 'talk', 'prop_l': {'name': 'clipboard', 'rot': rot, 'offset': off}}
    it = floor_items(wall=False) + A.avatar_items('neighbor', tp)
    ims.append(label(render(orbit((0, 3.4, 0.5), 13, -25, 6, 32), it), 'clip %d' % k))
# bird
for k, arm in enumerate([(160, 18), (90, 80), (95, 0)]):
    mp = {'pos': (0, 0, 0), 'arm_r': arm, 'face': 'wave_smile'}
    Hh = A.hand_matrix('milo', mp, 'r')
    pp = P.arm_perch(Hh, along=0.5)
    it = floor_items(wall=False) + A.avatar_items('milo', mp) + P.prop('bird', pos=pp, rot=(-30, 0, 0), perched=True, scale=1.3)
    ims.append(label(render(orbit((pp[0] * 0.6, pp[1] - 1.0, pp[2] * 0.6), 13, 20, 6, 32), it), 'perch %s' % (arm,)))
sheet(ims, 5, OUT + '/use2.png')
