"""SETS sheet: python3 tests/sets/sheet.py [power|sub|living] [final]"""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, 'tests', 'sets')
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, project
try:
    import toon as A
except ImportError:
    import avatar as A
import avatar as AV
import set_ss as S
FINAL = 'final' in sys.argv
ONLY = [a for a in sys.argv[1:] if a != 'final']
R = Renderer(1080, 1920) if FINAL else Renderer(540, 960)
FNT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 16)


def guides(im, label):
    im = im.copy(); d = ImageDraw.Draw(im, 'RGBA'); w, h = im.size; k = w / 1080
    d.rectangle((0, 0, w, 160 * k), fill=(255, 0, 0, 40)); d.rectangle((0, h - 330 * k, w, h), fill=(255, 0, 0, 40))
    d.rectangle((w - 130 * k, 0, w, h), fill=(255, 0, 0, 40)); d.rectangle((0, 1105 * k, w, 1330 * k), fill=(255, 0, 255, 40))
    d.rectangle((0, 0, w, 20), fill=(0, 0, 0, 200)); d.text((4, 2), label, font=FNT, fill=(255, 255, 0))
    return im


def shot(fr, label):
    t0 = time.time(); im = R.render(fr); dt = time.time() - t0
    t0 = time.time(); im = R.render(fr); dt2 = time.time() - t0
    print(label, len(fr['items']), 'items', f'{dt:.2f}/{dt2:.2f}s')
    return im


def face(cam, pose):
    hc = A.head_center('milo', pose); ht = A.head_top('milo', pose)
    a = project(cam, hc); b = project(cam, ht)
    return f'face y{round(a[1])} h{round(abs(a[1]-b[1])*2)}'


def save(ims, name):
    sheet = Image.new('RGB', (540 * len(ims), 960))
    for i, im in enumerate(ims):
        sheet.paste(im.resize((540, 960)), (540 * i, 0))
    sheet.save(f'{OUT}/{name}.png')


if not ONLY or 'power' in ONLY:
    ims = []
    for k in ('wide', 'medium', 'feet', 'touch'):
        cam = S.POWER_CAMS[k]
        if k == 'feet':
            pose = A.walk({'pos': S.POWER['rug'], 'yaw': S.POWER['yaw']['rug'], 'face': 'determined'}, 0.25)
        else:
            pose = dict(S.TOUCH_POSE, face='smug' if k != 'touch' else 'shocked')
        items = S.power_items(0.4) + A.avatar_items('milo', pose)
        im = shot({'cam': cam, 'items': items, **S.power_look(center=S.POWER['rug'])}, 'power_' + k)
        tip = project(cam, S.POWER['wire_tip'])
        lab = f'{k} {face(cam, pose)} tip({round(tip[0])},{round(tip[1])})'
        if FINAL:
            im.save(f'{OUT}/final_power_{k}.png')
        ims.append(guides(im.resize((540, 960)), lab))
    save(ims, 'power')

if not ONLY or 'sub' in ONLY:
    ims = []
    import cast
    for k in ('wide', 'medium', 'tap', 'low'):
        cam = S.SUB_CAMS[k]
        items = S.substation_items(0.2)
        # stand-in for the glass box: avatar on a 1-tall cart, facing +X, arm out
        cs = S.SUB['cart_stop']
        items.append({'kind': 'box', 'size': (2.6, 1.0, 2.6), 'color': (150, 156, 170), 'pos': (cs[0], cs[1] + 0.5, cs[2]), 'rot': (0, 0, 0)})
        items.append({'kind': 'box', 'size': (2.6, 5.8, 2.6), 'color': (170, 220, 255), 'alpha': 0.25, 'pos': (cs[0], cs[1] + 3.9, cs[2]), 'rot': (0, 0, 0), 'cast': False})
        pose = {'pos': (cs[0], cs[1] + 1.0, cs[2]), 'yaw': 90, 'face': 'deadpan', 'arm_r': (70, 0)}
        items += A.avatar_items('milo', pose)
        for i, wp in enumerate(S.SUB['workers']):
            items += A.avatar_items(('hazmat1', 'hazmat2')[i], {'pos': wp, 'yaw': S.SUB['yaw']['workers'][i], 'face': 'stern', 'arm_l': (60, 0), 'arm_r': (60, 0)})
        im = shot({'cam': cam, 'items': items, **S.sub_look(center=cs)}, 'sub_' + k)
        tp = project(cam, S.SUB['tap'])
        lab = f'{k} {face(cam, pose)} tap({round(tp[0])},{round(tp[1])})'
        if FINAL:
            im.save(f'{OUT}/final_sub_{k}.png')
        ims.append(guides(im.resize((540, 960)), lab))
    save(ims, 'substation')

if not ONLY or 'living' in ONLY:
    ims = []
    tr = S.LIVING['tread']
    pose = {'pos': tr, 'yaw': S.LIVING['yaw']['tread'], 'face': 'deadpan', 'arm_l': (30, 0), 'arm_r': (30, 0)}
    for k, fire, t, rate in (('wide', 0.0, 0.0, 0.0), ('medium', 0.0, 0.7, 12.0), ('calendar', 0.0, 0.55, 8.0),
                             ('wide', 1.0, 1.3, 12.0), ('medium', 1.0, 0.9, 6.0)):
        cam = S.LIVING_CAMS[k]
        items = S.living_items(t, fire, rate) + A.avatar_items('milo', pose)
        im = shot({'cam': cam, 'items': items, **S.living_look(fire, center=tr)}, f'living_{k}_f{fire}')
        lab = f'{k} fire{fire} {face(cam, pose)}'
        if FINAL:
            im.save(f'{OUT}/final_living_{k}_{fire}.png')
        ims.append(guides(im.resize((540, 960)), lab))
    save(ims, 'living')
