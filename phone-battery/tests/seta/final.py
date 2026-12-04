import sys, time
ROOT = '/home/user/xolefray/phone-battery'
sys.path.insert(0, ROOT); sys.path.insert(0, ROOT + '/tests/seta')
from engine import Renderer, project
import avatar as A, cast, set_extra as X, set_phone as SP, props2 as P2
from PIL import Image, ImageDraw
W, H = int(sys.argv[1]), int(sys.argv[2])
R = Renderer(W, H)
OUT = ROOT + '/tests/seta/'
nb = {'pos': X.FLASH['neighbor_stand'], 'yaw': 0, 'face': 'smug', 'arm_l': (-20, 14), 'arm_r': (-20, 14), 'head_pitch': -6}
suit = dict(cast.STYLES['town2'], boots=None)
walker = A.walk({'pos': (-2.5, 0, -8.4), 'yaw': 90, 'face': 'talk'}, 0.3, speed=1.8)
res = []
def go(tag, cam, items, look):
    fr = {'cam': cam, 'items': items, **look}
    R.render(fr); ts = []
    for _ in range(3):
        t0 = time.time(); im = R.render(fr); ts.append(time.time() - t0)
    print(tag, len(items), 'items', 'warm %.2fs' % min(ts)); im.save(OUT + tag + '.png'); res.append((tag, im))
for name in ('medium', 'wide'):
    cam = X.FLASH_CAMS[name]
    items = X.flash_lot_items(0.3, 1.0) + A.avatar_items('neighbor', nb)
    if name == 'wide':
        items = items + SP.battery_sun(cam, 20, 0.3, dir=SP.aim_dir(cam, 540, 320))
    go(f'final_lot_{name}_{W}', cam, items, X.flash_look(center=X.FLASH['neighbor_stand']))
cam = X.CAFE_CAMS['pour_medium']
items = X.cafe_items(0.5) + P2.prop2('coffee_pot', pos=X.CAFE['pot_hold'], rot=X.CAFE['pot_rot'], fill=0.5) \
    + P2.prop2('mug', pos=X.CAFE['mug'], fill=0.3) + P2.stream(X.CAFE['spout'], X.CAFE['mug_rim']) \
    + A.avatar_items(suit, X.POUR_POSE) + A.avatar_items('town4', walker) \
    + SP.battery_sun(cam, 34, 0.3, dir=X.CAFE['window_dir'], size=0.5, state='lowpower')
go(f'final_cafe_pour_{W}', cam, items, X.cafe_look(0.6, center=(0, 0, -4)))
if W == 540:
    sheet = Image.new('RGB', (3 * 545, 965), (20, 20, 24))
    for i, (t, im) in enumerate(res): sheet.paste(im, (i * 545, 5))
    sheet.save(OUT + 'sheet_final_540.png')
