import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)   # project root
from engine import Renderer
from PIL import Image
import avatar as A, props as P, creatures as C, set_shop as S
R = Renderer(360, 640)
base = {'pos': S.SHOP['milo'], 'yaw': S.SHOP['yaw']['milo'], 'face': 'smug'}
V = [dict(arm_r=(70, -14), prop_r=P.phone_held(70), head_pitch=6),
     dict(arm_r=(70, 10), prop_r=P.phone_held(70), head_pitch=6),
     dict(arm_r=(110, 25), prop_r=P.phone_held(110, turn=-60), head_pitch=0),
     dict(arm_r=(150, 20), prop_r={'name': 'phone', 'rot': (180, -160, 0), 'offset': (0, -0.1, 0.3), 'screen': 'msg'}),
     dict(arm_r=(165, 12), prop_r={'name': 'phone', 'rot': (0, 15, 0), 'offset': (0, -0.2, 0.35), 'screen': 'msg'}),
     dict(arm_r=(130, 30), prop_r={'name': 'phone', 'rot': (0, 40, 0), 'offset': (0, -0.2, 0.35), 'screen': 'msg'})]
ims = []
inside = S.shop_interior(0.0)
for v in V:
    p = dict(base, **v)
    fr = {'cam': S.CAMS['int_medium'], 'items': inside + A.avatar_items('milo', p) + C.turtle_items({'pos': S.SHOP['kevin'], 'yaw': 18}), **S.shop_look(S.SHOP['milo'])}
    ims.append(R.render(fr))
sh = Image.new('RGB', (360 * len(ims), 640))
for i, im in enumerate(ims): sh.paste(im, (i * 360, 0))
sh.save(ROOT + '/tests/shop/pose_test.png')
