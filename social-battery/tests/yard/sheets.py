import sys; ROOT="/home/user/xolefray/social-battery"; sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw, ImageFont
import numpy as np, set_yard as Y, avatar as A
from engine import Renderer, project
from world import look
F = lambda n: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)
names = list(Y.CAMS)
tw, th = 540, 960
sh = Image.new('RGB', (3 * (tw + 10) + 10, 2 * (th + 44) + 10), (24, 24, 28)); d = ImageDraw.Draw(sh)
for i, n in enumerate(names):
    im = Image.open(f'{ROOT}/tests/yard/v_{n}_540x960.png')
    x, y = 10 + (i % 3) * (tw + 10), 10 + (i // 3) * (th + 44)
    sh.paste(im, (x, y + 34)); d.text((x + 4, y + 4), f'{i+1}. {n}', fill=(255, 255, 255), font=F(24))
sh.save(f'{ROOT}/tests/yard/yard_views.png')
# map
W, H = 1400, 1400
R = Renderer(W, H)
cam = {'pos': (-2.0, 260.0, -5.99), 'target': (-2.0, 0.0, -6.0), 'fov': 15.5}
YD = Y.YARD
sit = {'pos': YD['sit_pos'], 'yaw': 0, 'leg_l': (90, 0), 'leg_r': (90, 0), 'boots': None}
milo = {'pos': YD['milo_stand'], 'yaw': YD['yaw']['milo_stand'], 'arm_l': (150, 20)}
items = list(Y.yard_items(0.5)) + A.avatar_items('town4', sit) + A.avatar_items('milo', milo)
im = R.render({'cam': cam, 'items': items, **look('day', center=(0, 0, -6), radius=45)})
d = ImageDraw.Draw(im)
P = lambda p: project(cam, p, W, H)[:2]
for k, v in YD.items():
    if isinstance(v, tuple) and len(v) == 3 and k not in ('bench_axis',):
        x, y = P(v); d.ellipse([x-6, y-6, x+6, y+6], fill=(255, 40, 40), outline=(0, 0, 0))
        d.text((x + 8, y - 8), k, fill=(0, 0, 0), font=F(15), stroke_width=2, stroke_fill=(255, 255, 255))
for p in YD['dust']:
    x, y = P(p); d.ellipse([x-3, y-3, x+3, y+3], fill=(255, 200, 0))
for n, c in Y.CAMS.items():
    x, y = P(c['pos']); tx, ty = P(c['target'])
    d.line([x, y, tx, ty], fill=(30, 60, 220), width=3); d.rectangle([x-7, y-7, x+7, y+7], fill=(30, 60, 220))
    d.text((x + 9, y + 4), 'CAM ' + n, fill=(20, 40, 200), font=F(17), stroke_width=2, stroke_fill=(255, 255, 255))
d.text((14, 12), 'set_yard top view (x right, +Z down = toward the usual cameras); red = YARD landmarks, blue = CAMS',
       fill=(0, 0, 0), font=F(20), stroke_width=2, stroke_fill=(255, 255, 255))
im.save(f'{ROOT}/tests/yard/yard_map.png')
