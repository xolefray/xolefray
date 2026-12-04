"""YARD look-dev stills: python tests/yard/views.py [W H] [guides]"""
import sys, time
ROOT = "/home/user/xolefray/social-battery"
sys.path.insert(0, ROOT)
import importlib
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from engine import Renderer, project
import avatar as A
import set_yard as Y
from world import look

W = int(sys.argv[1]) if len(sys.argv) > 1 else 540
H = int(sys.argv[2]) if len(sys.argv) > 2 else 960
GUIDES = 'guides' in sys.argv
ONLY = [a for a in sys.argv[1:] if a in Y.CAMS]
R = Renderer(W, H)
YD = Y.YARD

MAYA = 'town4'
sit = {'pos': YD['sit_pos'], 'yaw': 0, 'leg_l': (90, 0), 'leg_r': (90, 0), 'head_yaw': -28, 'head_pitch': -10,
       'face': 'happy', 'boots': None}
lie = {'pos': YD['lie_feet'], 'yaw': 0, 'roll': -90, 'arm_l': (0, 0), 'arm_r': (0, 0), 'leg_l': 0, 'leg_r': 0,
       'ground': True, 'face': 'stunned', 'boots': None}
milo = {'pos': YD['milo_stand'], 'yaw': YD['yaw']['milo_stand'], 'arm_l': (150, 20), 'face': 'wave_smile'}
runner = A.run({'pos': YD['door_out'], 'yaw': 0, 'face': 'panic'}, 0.15)
runner_b = A.run({'pos': YD['run_b'], 'yaw': 10, 'face': 'panic'}, 0.3)


def setup(name):
    items = list(Y.yard_items(0.0))
    people = []
    lk = look('day', center=Y.BENCH_C, radius=34)
    if name == 'door_burst':
        items = list(Y.yard_items(1.0))
        people = [('milo', runner)]
        lk = look('day', center=YD['door_out'], radius=30)
    elif name == 'sprint_wide':
        items = list(Y.yard_items(0.7))
        people = [('milo', runner_b), (MAYA, sit)]
        lk = look('day', center=(4, 0, -8), radius=40)
    elif name in ('bench_two_shot', 'maya_close'):
        people = [('milo', milo), (MAYA, sit)]
    elif name == 'bench_wide':
        people = [('milo', milo), (MAYA, lie)]
    elif name == 'final_wide':
        people = [('milo', milo), (MAYA, lie)]
        lk = Y.look_final(radius=40)
    for st, p in people:
        items += A.avatar_items(st, p)
    return items, people, lk


def guides(im, cam, people):
    d = ImageDraw.Draw(im)
    s = H / 1920
    for y0, y1, c in ((480, 700, (255, 0, 255)), (715, 1540, (0, 200, 255))):
        d.line([(0, y0 * s), (W, y0 * s)], fill=c, width=1)
        d.line([(0, y1 * s), (W, y1 * s)], fill=c, width=1)
    for st, p in people:
        ht = A.head_top(st, p)
        x, y, dep = project(cam, (ht[0], ht[1] + 1.0, ht[2]), W, H)
        if dep > 0:
            r = 22 * s * 2
            d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], outline=(255, 40, 40), width=2)
    return im


out = []
for name, cam in Y.CAMS.items():
    if ONLY and name not in ONLY:
        continue
    items, people, lk = setup(name)
    fr = {'cam': cam, 'items': items, **lk}
    R.render(fr)
    t0 = time.time()
    im = R.render(fr)
    dt = time.time() - t0
    if GUIDES:
        im = guides(im, cam, people)
    tag = f'{W}x{H}'
    im.save(f'{ROOT}/tests/yard/v_{name}_{tag}.png')
    print(name, len(items), 'items', f'{dt:.2f}s warm')
    out.append((name, im))

if len(out) > 1:
    tw, th = 360, 640
    sh = Image.new('RGB', (len(out) * (tw + 8) + 8, th + 40), (24, 24, 28))
    d = ImageDraw.Draw(sh)
    try:
        f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
    except Exception:
        f = None
    for i, (n, im) in enumerate(out):
        sh.paste(im.resize((tw, th)), (8 + i * (tw + 8), 34))
        d.text((10 + i * (tw + 8), 6), n, fill=(255, 255, 255), font=f)
    sh.save(f'{ROOT}/tests/yard/sheet_tmp.png')
