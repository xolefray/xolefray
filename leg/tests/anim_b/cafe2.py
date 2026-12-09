import sys, json; sys.path.insert(0, '/home/user/xolefray/leg')
from engine import Renderer
from PIL import Image
import shots_b as B, toon, set_street as ST
R = Renderer(270, 480)
g = 25.0
q = B._s04d_pose(g)
kp = toon.knee_point(B.MB, q, 'r'); print('knee', kp)
V = json.loads(sys.argv[1])   # [[turn, off, fov, byaw, kxy], ...]
ims = []
for turn, off, fov, byaw, kxy in V:
    bar = {'pos': B.BARISTA_POS, 'yaw': byaw, 'face': 'neutral'}
    qq = dict(q); qq['knee_r_turn'] = turn
    items = B.tint(ST.cafe_items(g), B.CAFE_TINT) + B.hero(B.mb(qq)) + toon.avatar_items('barista', bar) + B.PL.card_at_toes(B.MB, qq, 'r', scale=1.4)
    cam = B.framed(B.add(kp, off), kp, fov, kxy)
    ims.append(R.render({'cam': cam, 'items': items, **B.hero_look(ST.cafe_look(center=(0.3, 0, -303.5), radius=12))}))
    print(turn, off, B.knee_px(cam, B.MB, qq), B.head_px(cam, 'barista', bar))
sh = Image.new('RGB', (len(ims) * 274, 480))
for i, im in enumerate(ims): sh.paste(im, (i * 274, 0))
sh.save('/home/user/xolefray/leg/tests/anim_b/cafe2.png')
