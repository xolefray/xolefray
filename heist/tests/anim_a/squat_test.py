import sys; sys.path.insert(0, '/home/user/xolefray/heist')
import shots_a as A, toon as T, props_hx as H, set_heist as S
from frame import renderer
from PIL import Image
R = renderer(540, 960)
RB = 'milo_robber'
def squat(yaw, pitch, bend, hp, leg=80, knee=90):
    p = {'pos': A.BUSH, 'yaw': yaw, 'face': 'deadpan', 'bump': 1.0, 'mask_tilt': -10.0}
    q = dict(p, leg_l=(leg, 10), leg_r=(leg, 10), knee_l=knee, knee_r=knee, bend=bend, pitch=pitch,
             head_pitch=hp, arm_l=(35, -12), arm_r=(35, -12), elbow_l=75, elbow_r=75, hand_l='fist', hand_r='fist',
             ground=True)
    return q
ims = []
for (yaw, pitch, bend, hp, az, hy, bs, leg, knee) in [(70, 20, 12, -30, 20, -35, 1.0, 75, 90), (70, 20, 12, -30, 5, -45, 1.0, 75, 90),
                                            (70, 26, 20, -40, 5, -45, 1.0, 72, 95), (70, 14, 10, -26, 0, -45, 1.0, 78, 88)]:
    q = squat(yaw, pitch, bend, hp, leg, knee); q['head_yaw'] = hy
    hc = T.head_center(RB, q)
    hl, hr = T.hip_point(RB, q, 'l'), T.hip_point(RB, q, 'r')
    aim = A.lerp(hc, A.BUSH, 0.45)
    pos = A.orbit(aim, az, 10.0)
    cam = A.framed((pos[0], 2.6, pos[2]), aim, 42, (440, 700))
    kl, kr = T.knee_point(RB, q, 'l'), T.knee_point(RB, q, 'r')
    items = S.lot_items(15, cam=cam, dumpster=False, bush=False) + H.fast_food_dumpster(A.DUMP_POS, 0, A.DUMP_SCALE)
    bc = ((kl[0]+kr[0])/4 + q['pos'][0]/2, A.BUSH[1], (kl[2]+kr[2])/4 + q['pos'][2]/2)
    items += H.tiny_bush(bc, bs, 15, seed=2, h=max(0.6, (hl[1]-A.BUSH[1])/bs*0.72)) + T.avatar_items(RB, q)
    print(yaw, pitch, 'head', A.head_px(cam, q), 'hip y', round(hl[1], 2), 'knee y', round(kl[1], 2), 'head y', round(hc[1], 2))
    ims.append(R.render({'cam': cam, 'items': items, **S.lot_look('night', 15, center=A.BUSH)}))
W = Image.new('RGB', (540 * len(ims), 960))
for i, im in enumerate(ims):
    W.paste(im, (540 * i, 0))
W.resize((270 * len(ims), 480)).save('/home/user/xolefray/heist/tests/anim_a/squat.png')
