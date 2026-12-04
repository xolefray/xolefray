from harness import *
import avatar as A, math
ims = []
def shot(lab, items, cam, center=None):
    im = render(cam, floor_items() + items, center=center or cam['target'], radius=12)
    ims.append(label(im, lab)); print(lab, len(items))
# phone hold
for k, (fwd, side, rot, off) in enumerate([(80, -25, (180, -90, 0), (0, -0.2, 0.45)), (95, -30, (180, -70, 0), (0, -0.2, 0.45))]):
    pose = {'pos': (0, 0, 0), 'yaw': 0, 'arm_r': (fwd, side), 'head_pitch': 14, 'face': 'happy', 'look': (0, -1),
            'prop_r': {'name': 'phone', 'rot': rot, 'offset': off}}
    it = A.avatar_items('milo', pose)
    hc = A.head_center('milo', pose)
    shot('phone %d,%d' % (fwd, side), it, orbit((0, 4.0, 0), 13, 30, 6, 30))
    if k == 0:
        shot('phone OTS', it, {'pos': (-1.2, 6.2, -2.5), 'target': (0.6, 3.7, 1.6), 'fov': 45})
# box worn
for lab, yaw, pitch, eyes, bl in [('box front', 5, 5, (-0.8, 0), 0), ('box 3/4', 35, 8, (0.8, 0.1), 0), ('box side', 90, 4, (0, 0), 0.5),
                                   ('box low behind', 160, -4, None, 0)]:
    pose = {'pos': (0, 0, 0), 'yaw': 0, 'arm_l': (0, 0), 'arm_r': (0, 0), 'leg_l': 10, 'leg_r': -10}
    it = A.avatar_items('milo', pose) + P.prop('box', pos=(0, P.BOX_WEAR_Y, 0), eyes=eyes, blink=bl)
    tg = (0, 3.0, 0)
    cam = orbit(tg, 17, yaw, pitch, 32)
    if pitch < 0:
        cam = {'pos': (3, 0.8, -12), 'target': (0, 3.0, 0), 'fov': 38}
    shot(lab, it, cam)
sheet(ims, 6, OUT + '/use1.png')
