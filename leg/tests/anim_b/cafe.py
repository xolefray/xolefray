import sys; sys.path.insert(0, '/home/user/xolefray/leg')
from engine import Renderer
from PIL import Image
import shots_b as B, toon, set_street as ST
R = Renderer(270, 480)
CAFE = ST.CAFE
g = 25.5
p = B.awake(g, brows='polite'); p.update(pos=B.S04D_POS, yaw=180.0)
q = toon.leg_toe_slide(p, 0.5, counter_y=CAFE['counter_y'] + 0.02, hip_y=2.2)
print('knee', toon.knee_point(B.MB, q, 'r'))
q['knee_r_turn'] = float(sys.argv[1]) if len(sys.argv) > 1 else 0
bar = {'pos': (-0.3, 0, -305.7), 'yaw': 55.0, 'face': 'shocked'}
print('bh', toon.head_center('barista', bar))
items = ST.cafe_items(g) + B.mb(q) + toon.avatar_items('barista', bar) + B.PL.card_at_toes(B.MB, q, 'r', scale=1.4)
cams = [((6.2, 4.7, -303.6), (0.0, 4.0, -304.3)), ((5.6, 5.4, -301.8), (0.0, 4.0, -304.3))]
ims = []
for cp, aim in cams:
    cam = B.framed(cp, aim, 40, (540, 640))
    ims.append(R.render({'cam': cam, 'items': items, **ST.cafe_look(center=B.S04D_POS, radius=12)}))
    print(B.knee_px(cam, B.MB, q), B.head_px(cam, B.MB, q), B.head_px(cam, 'barista', bar))
sh = Image.new('RGB', (len(ims) * 274, 480))
for i, im in enumerate(ims):
    sh.paste(im, (i * 274, 0))
sh.save('/home/user/xolefray/leg/tests/anim_b/cafe.png')
