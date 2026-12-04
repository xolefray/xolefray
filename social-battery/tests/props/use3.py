from harness import *
import avatar as A
ims = []
pose = {'pos': (0, 0, 0), 'arm_r': (70, 0), 'head_pitch': 16, 'head_yaw': 14, 'face': 'happy', 'look': (0.3, -1),
        'prop_r': P.phone_held(70)}
it = floor_items(wall=False) + A.avatar_items('milo', pose)
ims.append(label(render(orbit((0.5, 3.9, 0.5), 13, 35, 8, 32), it), 'phone f70 3/4R'))
ims.append(label(render(orbit((0.5, 3.9, 0.5), 13, -30, 8, 32), it), 'phone f70 3/4L'))
ims.append(label(render({'pos': (-1.6, 7.2, -3.6), 'target': (1.3, 3.7, 1.8), 'fov': 36}, it), 'phone OTS'))
pose2 = dict(pose, arm_r=(95, 5), prop_r=P.phone_held(95))
it = floor_items(wall=False) + A.avatar_items('milo', pose2)
ims.append(label(render(orbit((0.5, 3.9, 0.5), 13, 35, 8, 32), it), 'phone f95 3/4R'))
# overhead
kp = {'pos': (-1.4, 0, 0.0), 'yaw': 10, 'arm_r': (175, -5), 'arm_l': (30, 25), 'face': 'evil_grin'}
H = A.hand_matrix('town2', kp, 'r')
mp = {'pos': (1.6, 0, 1.4), 'yaw': -15, 'face': 'shocked', 'bend': 25, 'arm_l': (120, -30), 'arm_r': (120, -30)}
for tilt in (45, 70):
    it = floor_items(wall=False) + A.avatar_items('town2', kp) + A.avatar_items('milo', mp) + P.prop('box', m=P.box_lifted(H, yaw=10, tilt=tilt))
    ims.append(label(render(orbit((0, 5.2, 0), 24, 5, 5, 38), it), 'overhead tilt %d' % tilt))
it = floor_items(wall=False) + A.avatar_items('town2', kp) + A.avatar_items('milo', mp) + P.prop('box', m=P.box_lifted(H, yaw=10, tilt=55), flaps=0.4, crumple=0.3)
ims.append(label(render(orbit((0, 5.2, 0), 24, 35, 2, 38), it), 'overhead 3/4 crumple'))
# clipboard
tp = {'pos': (0, 0, 0), 'arm_l': (55, -40), 'face': 'talk'}
Hl = A.hand_matrix('neighbor', tp, 'l')
it = floor_items(wall=False) + A.avatar_items('neighbor', tp) + P.prop('clipboard', m=P.held_m(Hl, (0, -12, 0), (0.35, -0.45, 0.55)))
ims.append(label(render(orbit((0, 3.4, 0.5), 13, -25, 6, 32), it), 'clip chest'))
tp2 = {'pos': (0, 0, 0), 'arm_l': (60, -30), 'face': 'talk', 'head_pitch': 12}
Hl = A.hand_matrix('neighbor', tp2, 'l')
it = floor_items(wall=False) + A.avatar_items('neighbor', tp2) + P.prop('clipboard', m=P.held_m(Hl, (180, -40, 0), (-0.3, -0.4, -0.55)))
ims.append(label(render(orbit((0, 3.4, 0.5), 13, -25, 6, 32), it), 'clip read'))
sheet(ims, 5, OUT + '/use3.png')
