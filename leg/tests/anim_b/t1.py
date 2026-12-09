import sys; sys.path.insert(0, '/home/user/xolefray/leg')
from engine import Renderer
from PIL import Image
import shots_b as B, toon, set_street as ST
R = Renderer(360, 640)
g = 24.9
ims = []
for k, lift, cp, aimk, turn in ((1.0, 1.24, (0.9, 5.8, -306.6), 1, 0), (1.0, 1.24, (1.6, 5.2, -306.9), 1, 0), (0.0, 1.24, (5.6, 4.6, -298.8), 0, 30)):
    p = B.awake(g, brows='polite'); p.update(pos=(0.3, 0.0, -301.9 - 0.8 * k), yaw=180.0, lift=lift)
    q = toon.leg_podium(p, point=1.0, t=g); q['knee_r_turn'] = turn
    kp = toon.knee_point(B.MB, q, 'r'); tp = toon.toe_point(B.MB, q, 'r')
    print('knee', [round(v, 2) for v in kp], 'toe', [round(v, 2) for v in tp])
    bar = {'pos': (-1.3, 0, -306.6), 'yaw': 25, 'face': 'neutral'}
    aim = kp if aimk else B.add(kp, (-0.7, 0.4, -1.3))
    cam = B.framed(cp, aim, 44, (540, 700))
    items = ST.cafe_items(g) + B.mb(q) + toon.avatar_items('barista', bar) + B.PL.card_at_toes(B.MB, q, 'r', scale=1.4)
    ims.append(R.render({'cam': cam, 'items': items, **ST.cafe_look(center=B.S04D_POS, radius=12)}))
    print(B.knee_px(cam, B.MB, q), B.head_px(cam, B.MB, q), B.head_px(cam, 'barista', bar))
sh = Image.new('RGB', (len(ims) * 364, 640))
for i, im in enumerate(ims): sh.paste(im, (i * 364, 0))
sh.save('/home/user/xolefray/leg/tests/anim_b/t1.png')
