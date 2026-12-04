from harness import *
import avatar as A
W, Hh = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (540, 960)
ims = []
def shot(lab, items, cam, wall=False):
    t0 = time.time()
    im = render(cam, floor_items(wall=wall) + items, w=W, h=Hh, radius=14)
    ims.append(label(im, lab)); print('%-28s %4d items %.2fs' % (lab, len(items), time.time() - t0))
# 1-3 phone
pose = {'pos': (0, 0, 0), 'arm_r': (72, 12), 'head_pitch': 18, 'head_yaw': 18, 'face': 'happy', 'look': (0.4, -1),
        'prop_r': P.phone_held(72, screen='msg')}
it = A.avatar_items('milo', pose)
shot('phone: front 3/4 (phone side)', it, orbit((0.6, 3.9, 0.5), 12, 30, 8, 32))
shot('phone: front 3/4 (far side)', it, orbit((0.6, 3.9, 0.5), 12, -30, 8, 32))
shot('phone: over the shoulder', it, {'pos': (2.2, 8.2, -2.4), 'target': (1.3, 3.7, 1.7), 'fov': 34})
# 4-7 box worn
walk = {'pos': (0, 0, 0), 'arm_l': (0, 0), 'arm_r': (0, 0), 'leg_l': 14, 'leg_r': -14}
base = A.avatar_items('milo', walk)
for lab, cam, eyes, bl in [('box worn: front, eyes left', orbit((0, 3.0, 0), 17, 4, 4, 32), (-0.9, 0.0), 0.0),
                           ('box worn: 3/4, eyes right', orbit((0, 3.0, 0), 17, 35, 8, 32), (0.9, 0.2), 0.0),
                           ('box worn: side, blink', orbit((0, 3.0, 0), 17, 88, 3, 32), (0.0, 0.0), 0.7),
                           ('box worn: low behind', {'pos': (4.0, 1.0, -15), 'target': (0, 2.6, 0), 'fov': 36}, None, 0.0)]:
    shot(lab, base + P.prop('box', pos=(0, P.BOX_WEAR_Y, 0), eyes=eyes, blink=bl), cam)
# 8 overhead
kp = {'pos': (-1.3, 0, 0.0), 'yaw': 12, 'arm_r': (175, -5), 'arm_l': (35, 30), 'face': 'evil_grin'}
H = A.hand_matrix('town2', kp, 'r')
mp = {'pos': (1.7, 0, 1.6), 'yaw': -12, 'face': 'shocked', 'bend': 30, 'arm_l': (130, -25), 'arm_r': (130, -25), 'leg_l': (20, 10), 'leg_r': (20, 10)}
it = A.avatar_items('town2', kp) + A.avatar_items('milo', mp) + P.prop('box', m=P.box_lifted(H, yaw=12, tilt=60), crumple=0.15)
shot('ripped off: held overhead', it, orbit((0.2, 5.0, 0), 24, 8, 4, 38))
# 9 clipboard
tp = {'pos': (0, 0, 0), 'arm_l': (55, -40), 'face': 'talk', 'mouth': 0.7}
Hl = A.hand_matrix('neighbor', tp, 'l')
it = A.avatar_items('neighbor', tp) + P.prop('clipboard', m=P.held_m(Hl, (0, -12, 0), (0.35, -0.45, 0.55)))
shot('clipboard at chest', it, orbit((0, 3.4, 0.5), 13, -25, 6, 32))
# 10-11 bird
mp = {'pos': (0, 0, 0), 'arm_r': (160, 18), 'face': 'wave_smile'}
pp = P.arm_perch(A.hand_matrix('milo', mp, 'r'))
it = A.avatar_items('milo', mp) + P.prop('bird', pos=pp, rot=(-25, 0, 0), perched=True, look=-20, scale=1.3)
shot('bird perched (mid-wave arm)', it, orbit((0.9, 5.0, 0.3), 12, 15, 8, 34))
it = A.avatar_items('milo', mp) + P.prop('bird', pos=(pp[0] - 0.6, pp[1] + 0.7, pp[2] + 1.0), rot=(-70, 8, 0), flap=0.2, scale=1.3)
shot('bird mid-flight', it, orbit((0.9, 5.0, 0.3), 12, 15, 8, 34))
# 12 party (horn held in the mouth hands-free, hat on the head)
kp2 = {'pos': (0, 0, 0), 'yaw': 0, 'arm_r': (150, 25), 'arm_l': (150, 25), 'face': 'smile_big'}
it = A.avatar_items('town2', kp2) + P.prop('party_hat', m=P.on_head('town2', kp2), tilt=-8, color=(255, 90, 150))
it += P.prop('party_horn', m=P.at_mouth('town2', kp2), blow=1.0)
shot('party hat + horn (blow 1)', it, orbit((0, 4.6, 0.6), 13, -25, 5, 32))
# 13 readability: box in a crowd, box ~300 px tall at 1080x1920
crowd = []
for i, (x, z, st, yw) in enumerate([(-4.5, -2, 'town1', 40), (4.2, -1.5, 'town3', -50), (-3.0, -7, 'town4', 10), (3.5, -8, 'town5', -10)]):
    crowd += A.avatar_items(st, {'pos': (x, 0, z), 'yaw': yw, 'face': 'raised_brow', 'head_yaw': 25 if x < 0 else -25})
it = crowd + base + P.prop('box', pos=(0, P.BOX_WEAR_Y, 0), eyes=(0.9, 0.0))
shot('box in crowd (~300px tall @1080)', it, {'pos': (1.0, 4.5, 27), 'target': (0, 3.0, -2), 'fov': 32}, wall=True)
sheet(ims, 6, OUT + ('/in_use.png' if W == 540 else '/in_use_hi.png'), cell=(270, 480))
