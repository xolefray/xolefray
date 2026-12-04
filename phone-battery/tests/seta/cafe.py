import sys, time, math
ROOT = '/home/user/xolefray/phone-battery'
sys.path.insert(0, ROOT)
import numpy as np
from engine import Renderer, project, mat_trs, trans
import avatar as A, cast, set_extra as X
from PIL import Image, ImageDraw
OUT = ROOT + '/tests/seta/'
W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (540, 960)
R = Renderer(W, H)
suit = dict(cast.STYLES['town2'], boots=None)
pour = dict(X.POUR_POSE)
walker = A.walk({'pos': (-3.5, 0, -8.4), 'yaw': 90, 'face': 'talk'}, 0.3, speed=1.8)
cust_a = A.sit({'pos': X.CAFE['customer_a'], 'yaw': 0, 'face': 'happy'}, X.CAFE['seat_y'])
cust_b = {'pos': X.CAFE['customer_b'], 'yaw': 200, 'face': 'bored'}
import props2 as P2
def pot_items():
    out = P2.prop2('coffee_pot', pos=X.CAFE['pot_hold'], rot=X.CAFE['pot_rot'], fill=0.5)
    out += P2.prop2('mug', pos=X.CAFE['mug'], fill=0.3)
    out += P2.stream(X.CAFE['spout'], X.CAFE['mug_rim'])
    return out
def face_px(cam, st, p):
    a = project(cam, A.head_center(st, p), W, H); b = project(cam, A.head_top(st, p), W, H)
    return round(a[0] * 1080 / W), round(a[1] * 1920 / H), round(abs(a[1] - b[1]) * 2 * 1920 / H)
def guides(im):
    d = ImageDraw.Draw(im); s = H / 1920
    for y, c in ((170, (80, 200, 255)), (470, (80, 200, 255)), (480, (255, 0, 255)), (700, (255, 0, 255)), (1540, (0, 255, 0))):
        d.line([(0, y * s), (W, y * s)], fill=c, width=1)
    return im
ims = []
cams = sys.argv[3].split(',') if len(sys.argv) > 3 else list(X.CAFE_CAMS)
lps = [float(v) for v in sys.argv[4].split(',')] if len(sys.argv) > 4 else [0.0]
for lp in lps:
    for name in cams:
        cam = X.CAFE_CAMS[name]
        items = X.cafe_items(0.5) + pot_items() + A.avatar_items(suit, pour) + A.avatar_items('town4', walker) \
            + A.avatar_items('town6', cust_a) + A.avatar_items('town8', dict(cust_b))
        fr = {'cam': cam, 'items': items, **X.cafe_look(lp, center=(0, 0, -4))}
        im = R.render(fr); t0 = time.time(); im = R.render(fr); dt = time.time() - t0
        pp = lambda p: tuple(round(v) for v in project(cam, p, 1080, 1920)[:2])
        print(name, lp, len(items), f'warm {dt:.2f}s', 'face', face_px(cam, suit, pour), 'spout', pp(X.CAFE['spout']), 'rim', pp(X.CAFE['mug_rim']), 'mugbot', pp(X.CAFE['mug']), 'win', pp(X.CAFE['window_center']))
        tag = f'cafe_{name}_{lp:.1f}_{W}'
        im.save(OUT + tag + '.png'); ims.append((tag, guides(im.copy())))
if W == 540:
    n = len(ims); sheet = Image.new('RGB', (n * 545, 985), (20, 20, 24)); d = ImageDraw.Draw(sheet)
    for i, (tag, im) in enumerate(ims):
        sheet.paste(im, (i * 545, 25)); d.text((i * 545 + 5, 5), tag, fill=(255, 255, 255))
    sheet.save(OUT + 'sheet_cafe.png')
