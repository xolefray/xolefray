"""SET-B look-dev: python3 tests/setb/sheets.py [park|tilt|all] [W H]"""
import sys, os, time
ROOT = '/home/user/xolefray/phone-battery'
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, project
import avatar as A
import props as P
import set_park as SP
from world import look

OUT = ROOT + '/tests/setb/'
which = sys.argv[1] if len(sys.argv) > 1 else 'all'
W, H = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (540, 960)
R = Renderer(w=W, h=H)
FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)


def guides(im, label=None):
    im = im.copy()
    d = ImageDraw.Draw(im)
    s = im.height / 1920
    for y, c in ((480, (255, 0, 255)), (700, (255, 0, 255)), (715, (0, 255, 255)), (1540, (0, 255, 255)),
                 (170, (255, 255, 0)), (470, (255, 255, 0))):
        d.line([(0, y * s), (im.width, y * s)], fill=c, width=1)
    if label:
        d.rectangle([0, 0, im.width, 24], fill=(20, 20, 24))
        d.text((6, 2), label, font=FONT, fill=(255, 255, 255))
    return im


def sheet(name, ims, cols=4):
    w, h = ims[0].width, ims[0].height
    rows = (len(ims) + cols - 1) // cols
    S = Image.new('RGB', (cols * w + (cols + 1) * 6, rows * h + (rows + 1) * 6), (24, 24, 28))
    for i, im in enumerate(ims):
        S.paste(im, (6 + (i % cols) * (w + 6), 6 + (i // cols) * (h + 6)))
    S.save(OUT + name)
    print('sheet', OUT + name)


def rend(fr, label):
    t0 = time.time(); im = R.render(fr); dt = time.time() - t0
    t0 = time.time(); im = R.render(fr); dt2 = time.time() - t0
    print(f'{label}: {len(fr["items"])} items, first {dt:.2f}s warm {dt2:.2f}s')
    return im


def px(cam, p):
    a = project(cam, p, W, H)
    s = 1920 / H
    return round(a[0] * s), round(a[1] * s)


def face_px(cam, st, pose):
    hc = A.head_center(st, pose); ht = A.head_top(st, pose)
    a = project(cam, hc, 1080, 1920); b = project(cam, ht, 1080, 1920)
    return round(a[0]), round(a[1]), round(abs(a[1] - b[1]) * 2)


STY = ['town1', 'town2', 'town3', 'town4', 'town5', 'town6', 'town7', 'town8']


def statue_pose():
    return dict(A.hoist_overhead({'pos': SP.PARK['statue_feet'], 'yaw': 0, 'scale': 1.3, 'face': 'smile_big'}),
                arm_l=(178, -14), arm_r=(178, -14))


def park_scene(unveil=1.0, crowd=True, milo=True, t=0.0):
    items = list(SP.park_items(unveil, t))
    sp = statue_pose()
    items += A.avatar_items('milo', dict(sp, glow=0.3)) + SP.trophy_on_fists('milo', sp, 100, 1.0)
    mp = {'pos': SP.PARK['milo'], 'yaw': SP.PARK['yaw']['milo'], 'arm_l': (165, 20), 'arm_r': (165, 20), 'face': 'smile_big'}
    if milo:
        items += A.avatar_items('milo', mp)
    if crowd:
        for i, p in enumerate(SP.PARK['crowd']):
            items += A.avatar_items(STY[i % 8], {'pos': p, 'yaw': SP.PARK['yaw']['crowd'][i],
                                                  'arm_l': (160, 25) if i % 2 else (0, 0), 'arm_r': (150, 15)})
    return items, sp, mp


def do_park():
    ims = []
    for name, cam in SP.PARK_CAMS.items():
        items, sp, mp = park_scene(1.0)
        fr = {'cam': cam, 'items': items, **look('day', center=(0, 0, 0), radius=40)}
        im = rend(fr, name)
        im.save(OUT + f'park_{name}.png')
        hc = A.head_center('milo', sp)
        top = SP.trophy_on_fists('milo', sp)
        print('  statue face', px(cam, hc), 'battery', px(cam, A.overhead_point('milo', sp)), 'base', px(cam, (0, 0, 0)),
              'ped top', px(cam, (0, 3.2, 0)), 'plaque', px(cam, SP.PARK['plaque_pos']), 'milo face', face_px(cam, 'milo', mp))
        ims.append(guides(im, name))
    sheet('park_cams.png', ims, cols=len(ims))
    ims = []
    for u in (0.0, 0.08, 0.25, 0.4, 0.6, 0.8, 1.0):
        items, sp, mp = park_scene(u, crowd=False)
        cam = SP.PARK_CAMS['whip_b']
        im = rend({'cam': cam, 'items': items, **look('day', center=(0, 0, 0), radius=40)}, f'unveil {u}')
        ims.append(guides(im, f'unveil {u}'))
    sheet('park_unveil.png', ims, cols=7)
    # trophy close
    items = SP.trophy_battery(pos=(0, 0, 0), pct=100, glow=1.0, scale=1.0) + SP.trophy_battery(pos=(0, 1.4, 0), pct=45, glow=0.3)
    items += [{'kind': 'box', 'size': (20, 0.1, 20), 'pos': (0, -0.05, 0), 'color': (200, 200, 210)}]
    cam = {'pos': (0.6, 1.6, 4.2), 'target': (0.1, 1.0, 0), 'fov': 40}
    im = rend({'cam': cam, 'items': items, **look('day')}, 'trophy')
    im.save(OUT + 'park_trophy.png')


def do_tilt():
    ims = []
    mp = SP.milo_hang_pose()
    for k in (0.0, 0.5, 1.0):
        cam = SP.tilt_cam(k)
        items = SP.tilt_items(0.0) + A.avatar_items('milo', mp)
        im = rend({'cam': cam, 'items': items, **look('day', center=(0, 0, 0), radius=60)}, f'tilt k={k}')
        ims.append(guides(im, f'tilt k={k}'))
    for s in (0.0, 0.3, 0.6, 1.0):
        cam = SP.tilt_cam(1.0)
        items = SP.tilt_items(s) + A.avatar_items('milo', mp)
        for (pt, sv) in SP.TILT['splash']:
            items += SP.splash_items(pt, (s - sv) * 2.0, 1.4)
        im = rend({'cam': cam, 'items': items, **look('day', center=(0, 0, 0), radius=60)}, f'slide {s}')
        ims.append(guides(im, f'slide={s}'))
    sheet('tilt_k.png', ims, cols=7)
    ims = []
    for name, cam in SP.TILT_CAMS.items():
        items = SP.tilt_items(0.0 if name == 'upright_wide' else 1.0) + A.avatar_items('milo', mp if name != 'upright_wide' else {'pos': (SP.TILT['milo_post'][0] + 1.5, 0.08, SP.TILT['milo_post'][2]), 'yaw': 0})
        if name == 'steve_close':
            cr = SP.TILT['car_rest']
            items += [{'kind': 'box', 'size': (4.2, 2.6, 8.0), 'pos': (cr[0], 2.1, cr[2]), 'rot': (SP.TILT['yaw']['car_rest'], 0, 90), 'color': (226, 48, 48)}]
        im = rend({'cam': cam, 'items': items, **look('day', center=(0, 0, 0), radius=60)}, name)
        print('  milo face', face_px(cam, 'milo', mp), 'post top', px(cam, SP.TILT['milo_post_top']))
        ims.append(guides(im, name))
    sheet('tilt_cams.png', ims, cols=len(ims))


if which in ('park', 'all'):
    do_park()
if which in ('tilt', 'all'):
    do_tilt()
