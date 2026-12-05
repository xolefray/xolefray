"""GYM agent look-dev sheets.  python3 tests/gym/sheet.py [section ...] [--big]
sections: turn rig arms kerb place final"""
import sys, os, time, math
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, project, blob_shadow
import avatar as A
import props as P
import props_gym as G
import set_town as T
from world import look

OUT = os.path.join(ROOT, 'tests', 'gym')
BIG = '--big' in sys.argv
W, H = (1080, 1920) if BIG else (540, 960)
R = Renderer(W, H)
try:
    FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
except Exception:
    FONT = ImageFont.load_default()

try:
    from cast import STYLES
    LIFTER = 'gymbro' if 'gymbro' in STYLES else 'neighbor'
    KID1 = 'richkid1' if 'richkid1' in STYLES else 'milo'
    KID2 = 'richkid2' if 'richkid2' in STYLES else 'tbkid'
except Exception:
    LIFTER, KID1, KID2 = 'neighbor', 'milo', 'tbkid'


def ground(y=0.0, col=(206, 200, 188), size=200):
    return [{'kind': 'box', 'size': (size, 0.2, size), 'color': col, 'bevel': False, 'pos': (0, y - 0.1, 0),
             'cast': False}]


def guides(im):
    """Phone safe zone / caption band / subject zone guides (scaled to the image)."""
    d = ImageDraw.Draw(im)
    s = im.size[0] / 1080.0
    for y, c in ((160, (255, 60, 60)), (1590, (255, 60, 60)), (480, (80, 200, 255)), (700, (80, 200, 255)),
                 (715, (120, 255, 120)), (1540, (120, 255, 120))):
        d.line([(0, y * s), (im.size[0], y * s)], fill=c, width=1)
    for x in (60, 950):
        d.line([(x * s, 715 * s), (x * s, 1540 * s)], fill=(120, 255, 120), width=1)


def render(fr, label, name=None, times=None, guide=False):
    P.set_camera(fr['cam'])
    t0 = time.time()
    im = R.render(fr)
    dt = time.time() - t0
    if times is not None:
        times.append((label, len(fr['items']), dt))
    if guide:
        guides(im)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 24], fill=(20, 20, 24))
    d.text((6, 2), '%s  [%d it, %.2fs]' % (label, len(fr['items']), dt), fill=(255, 230, 120), font=FONT)
    if name:
        im.save(os.path.join(OUT, name + '.png'))
    return im


def contact(ims, name, cols=4):
    w, h = ims[0].size
    sc = 0.5 if w >= 540 else 1.0
    w, h = int(w * sc), int(h * sc)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (w * cols, h * rows), (30, 30, 30))
    for i, im in enumerate(ims):
        sheet.paste(im.resize((w, h), Image.LANCZOS), ((i % cols) * w, (i // cols) * h))
    p = os.path.join(OUT, name + '.png')
    sheet.save(p, quality=90) if p.endswith('.jpg') else sheet.save(p)
    print('wrote', p, sheet.size)


def cam(pos, target, fov=35):
    return {'pos': tuple(pos), 'target': tuple(target), 'fov': fov}


def orbit(c, dist, yaw, h, fov=36):
    a = math.radians(yaw)
    return cam((c[0] + dist * math.sin(a), c[1] + h, c[2] + dist * math.cos(a)), c, fov)


# ------------------------------------------------------------------ sections
def sec_turn():
    L = look('day', center=(0, 0, 0), radius=20)
    specs = [('pickup', {'color': G.RED}, (0, 2.3, 0), 30, 4.0),
             ('pickup', {'color': G.BLUE}, (0, 2.3, 0), 30, 4.0),
             ('bench', {}, (0, 2.6, 0), 22, 3.0),
             ('barbell', {'bend': 1.0}, (0, 1.6, 0), 15, 1.0),
             ('day_sign', {}, (0, 1.6, 0), 6, 0.6),
             ('loose_arm', {'style': LIFTER}, (0, 1.0, 0), 7.5, 1.5),
             ('brick_castle', {}, (0, 2.4, 0), 15, 2.0),
             ('brick', {}, (0, 0.6, 0), 2.2, 0.6),
             ('drain', {}, (0, 0.0, 0), 4.0, 2.0)]
    ims = []
    for name, kw, c, dist, h in specs:
        yaws = (30, 120, 210, 300) if name != 'drain' else (0, 30, 90, 180)
        for yw in yaws:
            pos = (0, 0, 0)
            if name == 'barbell':
                pos = (0, 1.6, 0)
            elif name == 'loose_arm':
                pos = (0, 1.0, 0)
            elif name == 'brick':
                pos = (0, 0.6, 0)
            it = ground() + G.prop(name, pos=pos, **kw)
            ims.append(render({'cam': orbit(c, dist, yw, h, 36), 'items': it, **L}, '%s y%d' % (name, yw)))
    contact(ims[:16], 'sheet_turn_a', cols=4)
    contact(ims[16:], 'sheet_turn_b', cols=4)


def rig_items(k, t=0.0, shake=0.0, face=None):
    rig = G.bench_rig(G.GYM['bench'], G.GYM['yaw']['bench'], k, t, shake)
    pose = dict(rig['pose'])
    if face:
        pose['face'] = face
    items = list(T.town_items()) + rig['items'] + A.avatar_items(LIFTER, pose)
    items += G.prop('day_sign', pos=G.GYM['sign'], rot=(G.GYM['yaw']['sign'], 0, 0))
    return items, rig


def sec_rig(times=None):
    ims = []
    for k in (0.0, 1.0):
        items, rig = rig_items(k, t=0.3, shake=0.0 if k else 0.6)
        L = look('day', center=G.GYM['bench'], radius=26)
        for cn in ('bench_wide', 'bench_gap', 'bench_face'):
            ims.append(render({'cam': G.CAMS[cn], 'items': items, **L}, '%s k=%g gap %.2f' % (cn, k, rig['gap']),
                              times=times, guide=True))
    contact(ims, 'sheet_rig', cols=3)


def after_items(t, k_flex=1.0):
    rig = G.bench_rig(G.GYM['bench'], G.GYM['yaw']['bench'], 1.0, 0.0)
    pose = G.flex_pose(G.stand_after(G.GYM['bench'], G.GYM['yaw']['bench']), k_flex)
    body = dict(pose)
    body.update(G.arms_pose_keys(t))
    body['face'] = 'laugh'
    items = list(T.town_items()) + rig['items'] + A.avatar_items(LIFTER, body)
    items += G.prop('day_sign', pos=G.GYM['sign'], rot=(G.GYM['yaw']['sign'], 0, 0))
    items += G.arms_off(LIFTER, pose, t, G.GYM['driveway_dir'])
    return items


def sec_arms(times=None):
    ims = []
    L = look('day', center=G.GYM['lifter_stand'], radius=26)
    for tt in (-0.2, 0.0, 0.15, 0.4, 0.8, 1.4, 2.4):
        P.set_camera(G.CAMS['after'])
        ims.append(render({'cam': G.CAMS['after'], 'items': after_items(tt), **L}, 'after t=%.2f' % tt,
                          times=times, guide=True))
    contact(ims, 'sheet_arms', cols=4)


def kerb_items(done=False, brick_at=None):
    items = list(T.town_items())
    items += G.prop('drain', pos=G.GYM['drain'], rot=(G.GYM['yaw']['drain'], 0, 0))
    items += G.prop('brick_castle', pos=G.GYM['castle'], rot=(G.GYM['yaw']['castle'], 0, 0), done=done)
    k1, k2 = G.GYM['kids']
    y1, y2 = G.GYM['yaw']['kids']
    items += A.avatar_items(KID1, {'pos': k1, 'yaw': y1, 'face': 'shocked', 'arm_r': (70, -10)})
    items += A.avatar_items(KID2, {'pos': k2, 'yaw': y2, 'face': 'smug', 'arm_l': (40, 10)})
    if brick_at is not None:
        items += G.prop('brick', pos=brick_at, rot=(30, 20, 10), scale=G.CASTLE_BRICK, color=G.LAST_BRICK_COLOR)
    return items


def sec_kerb(times=None):
    ims = []
    L = look('day', center=G.GYM['castle'], radius=20)
    d = G.GYM['drain']
    ims.append(render({'cam': G.CAMS['castle'], 'items': kerb_items(False, (-40.6, 3.0, 2.2)), **L}, 'castle',
                      times=times, guide=True))
    ims.append(render({'cam': G.CAMS['drain'], 'items': kerb_items(False, (d[0] + 0.1, 0.5, d[2])), **L},
                      'drain brick above', times=times, guide=True))
    ims.append(render({'cam': G.CAMS['drain'], 'items': kerb_items(False), **L}, 'drain', times=times, guide=True))
    ims.append(render({'cam': cam((-42.4, 5.0, 9.0), (-43.2, 3.4, 1.4), 34), 'items': kerb_items(False), **L},
                      'castle slot close'))
    ims.append(render({'cam': cam((-42.4, 5.0, 9.0), (-43.2, 3.4, 1.4), 34), 'items': kerb_items(True), **L}, 'done=True'))
    contact(ims, 'sheet_kerb', cols=4)


def sec_place():
    """Overhead + street views of every landmark in the town (collision check)."""
    ims = []
    items, rig = rig_items(0.0)
    L = look('day', center=G.GYM['bench'], radius=30)
    b = G.GYM['bench']
    ims.append(render({'cam': cam((b[0] + 0.5, 34, b[2] + 6), (b[0] + 0.5, 0, b[2] - 1.5), 46), 'items': items, **L},
                      'bench top'))
    ims.append(render({'cam': cam((b[0] - 14, 6, b[2] + 4), (b[0], 4, b[2]), 50), 'items': items, **L}, 'bench side'))
    ims.append(render({'cam': cam((b[0] + 4, 9, 24), (b[0] + 2, 5, -6), 50), 'items': items, **L}, 'bench street'))
    ki = kerb_items()
    c = G.GYM['castle']
    L2 = look('day', center=c, radius=20)
    ims.append(render({'cam': cam((c[0] + 1, 22, c[2] + 6), (c[0] + 1, 0, c[2]), 44), 'items': ki, **L2}, 'kerb top'))
    contact(ims, 'sheet_place', cols=4)


def sec_final():
    ts = []
    items, rig = rig_items(0.0, t=0.3, shake=0.6, face='scream')
    L = look('day', center=G.GYM['bench'], radius=26)
    render({'cam': G.CAMS['bench_wide'], 'items': items, **L}, 'FINAL bench_wide', None, ts)
    render({'cam': G.CAMS['bench_wide'], 'items': items, **L}, 'FINAL bench_wide', 'final_bench_wide', ts)
    P.set_camera(G.CAMS['after'])
    it = after_items(1.4)
    render({'cam': G.CAMS['after'], 'items': it, **look('day', center=G.GYM['lifter_stand'], radius=26)},
           'FINAL after t1.4', 'final_after', ts)
    for x in ts:
        print('%-22s %4d items %.3fs' % x)


if __name__ == '__main__':
    secs = [a for a in sys.argv[1:] if not a.startswith('--')] or ['turn', 'rig', 'arms', 'kerb', 'place']
    for s in secs:
        t0 = time.time()
        globals()['sec_' + s]()
        print(s, 'done %.1fs' % (time.time() - t0))
