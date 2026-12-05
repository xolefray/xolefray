"""FOOD agent contact sheets.  python3 tests/food/sheet.py [cake vend flood sneeze] [--big]
-> tests/food/sheet_cake.png, sheet_vend.png, sheet_flood.png, sheet_sneeze.png (540x960 tiles, labelled)."""
import sys, os, time, math
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, project
import avatar as A
import props as P
import props_food as F
import set_town as T
from world import look

OUT = os.path.join(ROOT, 'tests', 'food')
BIG = '--big' in sys.argv
W, H = (1080, 1920) if BIG else (540, 960)
R = Renderer(W, H)
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
try:
    FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
except Exception:
    FONT = ImageFont.load_default()
TOWN = T.town_items()


def style(name, fallback='town5'):
    try:
        A._style(name)
        return name
    except Exception:
        return fallback


BAKER, SNEEZER, VGUY = style('baker'), style('sneezer'), style('stu5')


def render(cam, items, label, center, guides=True):
    P.set_camera(cam)
    fr = {'cam': cam, 'items': list(TOWN) + items, **look('day', center=center, radius=30)}
    t0 = time.time()
    im = R.render(fr)
    dt = time.time() - t0
    d = ImageDraw.Draw(im)
    if guides:
        sy = H / 1920.0
        for y, c in ((480, (255, 0, 255)), (700, (255, 0, 255)), (715, (0, 220, 255)), (1540, (0, 220, 255))):
            d.line([(0, y * sy), (W, y * sy)], fill=c)
        for x in (60, 950):
            d.line([(x * sy, 0), (x * sy, H)], fill=(0, 220, 255))
    d.rectangle([0, 0, W, 26], fill=(20, 20, 24))
    d.text((6, 3), '%s [%d it, %.2fs]' % (label, len(fr['items']), dt), fill=(255, 230, 120), font=FONT)
    print('%-34s %5d items %.2fs' % (label, len(fr['items']), dt))
    return im


def contact(ims, name, cols=4):
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (w * cols, h * rows), (30, 30, 30))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    if not BIG:
        sheet = sheet.resize((sheet.width // 2, sheet.height // 2), Image.LANCZOS)
    p = os.path.join(OUT, name + '.png')
    sheet.save(p)
    print('wrote', p, sheet.size)


def px(cam, xyz):
    q = project(cam, xyz)
    return '(%d,%d)' % (q[0], q[1])


# ------------------------------------------------------------------ 1. cake
def sec_cake():
    pic, yaw = F.FOOD['picnic'], F.FOOD['yaw']['picnic']
    dress = F.picnic_dressing()
    ims = []
    shots = [('cake_wide', 0.0, 0.0, 'k0 t0'), ('cake_wide', 0.0, 0.33, 'k0 t0.33 +bird'), ('cake_gap', 0.0, 0.2, 'k0'),
             ('cake_face', 0.0, 0.5, 'k0'), ('cake_wide', 0.3, 0.6, 'k0.3'), ('cake_wide', 0.6, 0.8, 'k0.6'),
             ('cake_wide', 1.0, 1.0, 'k1.0'), ('cake_splat', 1.0, 1.0, 'k1.0')]
    for cname, k, t, lab in shots:
        bird = 'bird' in lab
        rig = F.cake_rig(pic, yaw, k, t, style=BAKER, bird=bird)
        pose = dict(rig['pose'])
        if cname == 'cake_face':
            pose['face'], pose['mouth'] = 'scream', 0.9
        it = rig['items'] + A.avatar_items(rig['style'], pose) + dress
        if bird and rig['top']:
            it += P.prop('bird', pos=rig['top'], rot=(yaw + 200, 0, 0), perched=True, scale=1.4)
        cam = F.CAMS[cname]
        hc = A.head_center(rig['style'], pose)
        ims.append(render(cam, it, '%s %s face%s gap%s' % (cname, lab, px(cam, hc), px(cam, rig['gap_point'])), pic))
    contact(ims, 'sheet_cake')


# ------------------------------------------------------------------ 2. vending
def guy_pose(t):
    p = {'pos': F.FOOD['vend_guy_side'], 'yaw': F.FOOD['yaw']['vend_guy_side'], 'arm_l': (82, -4), 'arm_r': (82, -4), 'head_yaw': -35,
         'bend': 12 + 6 * math.sin(2 * math.pi * 6.3 * t), 'face': 'angry' if 'angry' in A.EXPRESSIONS else 'strain',
         'sweat': 2, 'leg_l': (14, 0), 'leg_r': (-10, 0)}
    return p


def sec_vend():
    V = F.FOOD['vending']
    ims = []
    ims.append(render(F.CAMS['vend'], F.prop('vending', pos=V, stuck=False), 'vend plain (stuck=False)', V))
    ims.append(render(F.CAMS['vend'], F.prop('vending', pos=V, swing=0.3), 'vend stuck swing0.3', V))
    ims.append(render(F.CAMS['vend_bag'], F.prop('vending', pos=V, swing=0.6), 'vend_bag stuck close  bag%s'
                      % px(F.CAMS['vend_bag'], F.stuck_bag_point(V, 0, 0.6)), V))
    t = 0.21
    ims.append(render(F.CAMS['vend'], F.prop('vending', pos=V, shake=t) + A.avatar_items(VGUY, guy_pose(t)),
                      'vend shake t0.21 + %s' % VGUY, V))
    wc = F.window_center(V)
    cb = {'pos': (8.0, 4.2, 15.5), 'target': (2.0, 2.6, 3.5), 'fov': 50}
    for tb in (0.12, 0.45, 1.2):
        it = F.prop('vending', pos=V, burst=min(1.0, tb / 1.2)) + F.chip_burst(wc, tb, n=60, seed=1, floor=0.08)
        ims.append(render(cb, it, 'burst+chip_burst t%.2f' % tb, V))
    contact(ims, 'sheet_vend')


# ------------------------------------------------------------------ 3. flood
def sec_flood():
    x0, x1 = F.FOOD['flood_x']
    ims = []
    for k in (0.3, 0.7, 1.0):
        it = []
        for n in ('vending', 'vending2', 'vending3'):
            it += F.prop('vending', pos=F.FOOD[n], burst=1.0)
        t0 = time.time()
        fl = F.chip_flood(x0, x1, k, 2.0 * k)
        bt = time.time() - t0
        ims.append(render(F.CAMS['flood'], it + fl, 'flood k%.1f (%d it, build %.3fs)' % (k, len(fl), bt), (-6, 0, 6)))
    contact(ims, 'sheet_flood', cols=3)


# ------------------------------------------------------------------ 4. sneeze
def sec_sneeze():
    ims = []
    sp = F.sneeze_pose()
    nest = P.prop('nest', pos=A.head_top(SNEEZER, sp), rot=(0, sp['head_pitch'] * 0, 0), scale=1.2)
    base = A.avatar_items(SNEEZER, sp) + F.cobwebbed(SNEEZER, sp, t=0.4) + nest
    ims.append(render(F.CAMS['sneezer'], base, 'sneezer cobwebbed', F.FOOD['sneezer']))
    hc = A.head_center(SNEEZER, sp)
    close = {'pos': (hc[0] - 1.2, hc[1] - 0.4, hc[2] + 6.6), 'target': (hc[0] + 0.2, hc[1] - 1.0, hc[2]), 'fov': 40}
    ims.append(render(close, base, 'cobwebs close (s02_2021 punch)', F.FOOD['sneezer']))
    side = dict(sp, yaw=sp['yaw'] + 70)
    ims.append(render(F.CAMS['sneezer'], A.avatar_items(SNEEZER, side) + F.cobwebbed(SNEEZER, side, t=1.0),
                      'cobwebs, body turned 70', F.FOOD['sneezer']))
    sp2 = F.sneeze_pose(k=1.0)
    o, d = F.sneeze_origin(SNEEZER, sp2)
    for t in (0.15, 0.6, 1.3):
        it = A.avatar_items(SNEEZER, sp2) + F.sneeze_gust(o, d, t)
        ims.append(render(F.CAMS['sneeze_gust'], it, 'sneeze_gust t%.2f' % t, F.FOOD['sneezer']))
    contact(ims, 'sheet_sneeze', cols=3)


SECS = {'cake': sec_cake, 'vend': sec_vend, 'flood': sec_flood, 'sneeze': sec_sneeze}
for n, f in SECS.items():
    if not ONLY or n in ONLY:
        f()
