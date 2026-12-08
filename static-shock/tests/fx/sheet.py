"""FX sheets. python3 tests/fx/sheet.py [bolts xray fire space misc] [--full]"""
import sys, os, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw
from engine import Renderer, project
import avatar as A, set_town as T, fx_ss as F
from world import look

FULL = '--full' in sys.argv
W, H = (1080, 1920) if FULL else (540, 960)
R = Renderer(W, H)
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT = f'{ROOT}/tests/fx'
RIG = F._rig()
STAT = []


def rig_items(style, pose):
    return RIG.avatar_items(style, pose)


def render(fr, label):
    t0 = time.time(); im = R.render(fr); dt = time.time() - t0
    STAT.append((label, len(fr['items']), dt))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 22 if not FULL else 40), fill=(0, 0, 0))
    d.text((6, 4), f'{label}  {len(fr["items"])} it {dt:.2f}s', fill=(255, 255, 0))
    return im


def sheet(name, ims, cols=4):
    rows = (len(ims) + cols - 1) // cols
    s = Image.new('RGB', (cols * W // 2 if not FULL else cols * W // 2, rows * H // 2), (30, 30, 30))
    for i, im in enumerate(ims):
        s.paste(im.resize((W // 2, H // 2)), ((i % cols) * W // 2, (i // cols) * H // 2))
    s.save(f'{OUT}/{name}.png'); print('saved', name, s.size)


TOWN_N = None


def town(time_='day'):
    return list(T.town_items(time=time_))


# ------------------------------------------------------------------ bolts
def do_bolts():
    ims = []
    a = (-1.0, 4.2, 1.6); b = (8.5, 7.0, 14.0)      # lamp post on far sidewalk -> ...
    # S03: from Milo's hands at his sidewalk across the street to the far side (~20 units)
    a = (-8.0, 4.0, 1.8); b = (11.0, 3.0, 13.0)
    cam = {'pos': (1.5, 5.0, 30.0), 'target': (1.5, 5.0, 7.0), 'fov': 50}
    for i, tt in enumerate((0.0, 1 / 15, 2 / 15)):
        items = town('day') + F.bolt(a, b, tt, seed=3, width=0.26, branches=3)
        ims.append(render({'cam': cam, 'items': items, **look('day', center=(0, 0, 7))}, f'bolt day step{i}'))
    items = town('night') + F.bolt(a, b, 0.0, seed=3, width=0.26, branches=3)
    ims.append(render({'cam': cam, 'items': items, **look('night', center=(0, 0, 7))}, 'bolt night'))
    # S08 upward BOOM
    cam2 = {'pos': (0.0, 6.0, 26.0), 'target': (0.0, 14.0, 0.0), 'fov': 58}
    items = town('night') + F.bolt((0, 3, 0), (2, 60, -10), 0.2, seed=9, width=0.5, branches=4) + F.shockwave((0, 0.05, 0), 0.25, 10)
    ims.append(render({'cam': cam2, 'items': items, **look('night', center=(0, 0, 0))}, 'boom up'))
    # S04 fingertip sparks into a van 6 away
    cam3 = {'pos': (2.5, 4.5, 21.0), 'target': (2.5, 3.6, 7.0), 'fov': 50}
    items = town('night')
    pose = {'pos': (-1.0, 0, 7.0), 'yaw': 90, 'arm_r': (95, 0), 'arm_l': (60, -10), 'face': 'deadpan'}
    items += rig_items('milo', pose)
    hm = A.hand_matrix('milo', pose, 'r')
    tip = tuple(hm[:3, 3] + hm[:3, 1] * -0.4)
    for j, tt in enumerate((0.05, 0.15, 0.3)):
        it2 = items + F.sparks(tip, tt, seed=j, n=14, speed=12, dir=(1, -0.6, 0)) + F.arcs(tip, tt, seed=1, n=5, radius=0.8)
        it2 += F.bolt(tip, (6.0, 2.0, 7.0), tt, seed=4, width=0.09, branches=1, k=0.8)
        ims.append(render({'cam': cam3, 'items': it2, **look('night', center=(0, 0, 7))}, f'sparks t={tt}'))
    # arcs close
    cam4 = {'pos': (0.0, 3.0, 4.0), 'target': (0.0, 3.0, 0.0), 'fov': 40}
    it = town('day') + F.arcs((0, 3, 0), 0.0, seed=2, n=6, radius=0.8) + F.sparks((0, 3, 0), 0.2, seed=2)
    ims.append(render({'cam': cam4, 'items': it, **look('day')}, 'arcs+sparks close'))
    sheet('sheet_bolts', ims)


# ------------------------------------------------------------------ xray
def do_xray():
    ims = []
    # door of the town house at lot 0: knob ~ (-2.25, 3.11, -11.68); Milo faces the door (yaw 180)
    knob = (-2.25, 3.11, -11.68)
    pose = {'pos': (-0.75, 0.5, -10.12), 'yaw': 180, 'arm_r': (42, 0), 'elbow_r': 22, 'face': 'shocked'}
    hm = RIG.hand_matrix('milo', pose, 'r')
    d = [knob[i] - hm[i, 3] for i in range(3)]
    pose['pos'] = (pose['pos'][0] + d[0], pose['pos'][1] + d[1] * 0, pose['pos'][2] + d[2] + 0.12)
    hm = RIG.hand_matrix('milo', pose, 'r')
    print('hand', [round(v, 2) for v in hm[:3, 3]], 'knob', knob)
    base = town('day')
    cam_side = {'pos': (-6.9, 4.1, -11.35), 'target': (-1.0, 3.5, -9.6), 'fov': 44}
    fr = lambda items, lab, cam=cam_side: render({'cam': cam, 'items': base + items, **look('day', center=(0, 0, -9))}, lab)
    ims.append(fr(rig_items('milo', pose), 'normal side'))
    ims.append(fr(F.xray_items('milo', pose, 1.0, 0.0) + F.arcs(knob, 0.0, n=5, radius=0.7), 'xray side'))
    sp = F.spiked_style('milo')
    ims.append(fr(F.xray_items(sp, pose, 1.0, 0.07) + F.spike_hair('milo', pose) + F.arcs(knob, 0.07, n=5, radius=0.7),
                  'xray+spike'))
    ims.append(fr(rig_items(sp, dict(pose, face='stunned')) + F.spike_hair('milo', pose), 'spiked normal'))
    # front view, standing in the yard, arm out
    pose2 = {'pos': (3.6, 0, -5.6), 'yaw': 0, 'arm_r': (70, 10), 'face': 'shocked'}
    camf = {'pos': (3.6, 4.0, 8.0), 'target': (3.6, 3.4, -5.6), 'fov': 40}
    ims.append(fr(F.xray_items('milo', pose2, 1.0), 'xray front', camf))
    ims.append(fr(F.xray_items('milo', pose2, 0.5), 'xray front k.5', camf))
    camq = {'pos': (-2.0, 4.6, 4.0), 'target': (3.6, 3.4, -5.6), 'fov': 40}
    ims.append(fr(F.xray_items('milo', dict(pose2, arm_l=(20, 30), leg_r=30, head_yaw=20)), 'xray 3/4', camq))
    camc = {'pos': (3.6, 4.8, 1.0), 'target': (3.6, 4.4, -5.6), 'fov': 40}
    ims.append(fr(rig_items(sp, dict(pose2, face='stunned')) + F.spike_hair('milo', pose2), 'spike close', camc))
    sheet('sheet_xray', ims)


# ------------------------------------------------------------------ fire
def do_fire():
    ims = []
    base = town('day')
    cam = dict(T.CAMS['street_wide'])
    for tt, k in ((0.0, 0.3), (0.0, 1.0), (0.4, 1.0)):
        ims.append(render({'cam': cam, 'items': base + F.house_fire(tt, k), **look('day', center=(0, 0, -6))},
                          f'house_fire k={k} t={tt}'))
    cam2 = {'pos': (2.0, 6.0, 26.0), 'target': (0.0, 12.0, -10.0), 'fov': 56}
    ims.append(render({'cam': cam2, 'items': base + F.house_fire(1.0, 1.0), **look('day', center=(0, 0, -6))}, 'street cam'))
    camc = {'pos': (0.0, 2.0, 6.0), 'target': (0.0, 1.5, 0.0), 'fov': 40}
    for tt in (0.0, 0.1, 0.2):
        ims.append(render({'cam': camc, 'items': base + F.flames((0, 0.1, 0), 1.6, tt, seed=1), **look('day')},
                          f'flames t={tt}'))
    win = [((5.0, 5.0, 2.0), (2.4, 2.6)), ((-1.0, 5.0, 2.0), (2.4, 2.6))]
    ims.append(render({'cam': {'pos': (2.0, 5.0, 22.0), 'target': (2.0, 7.0, 0.0), 'fov': 50},
                       'items': base + F.house_fire(0.3, 1.0, windows=win, roof=((-3, 9, 2.2), (7, 9, 2.2))),
                       **look('day')}, 'explicit windows'))
    sheet('sheet_fire', ims)


# ------------------------------------------------------------------ space
def do_space():
    ims = []
    for beam, bounce in ((0.0, 0.0), (0.5, 0.0), (1.0, 0.3), (1.0, 1.0)):
        ims.append(render({'cam': F.CAMS['space_wide'], 'items': F.space_items(0.3, beam, bounce), **F.SPACE_LOOK},
                          f'wide b={beam} r={bounce}'))
    for beam, bounce in ((0.9, 0.0), (1.0, 0.15), (1.0, 0.6)):
        ims.append(render({'cam': F.CAMS['space_close'], 'items': F.space_items(0.5, beam, bounce), **F.SPACE_LOOK},
                          f'close b={beam} r={bounce}'))
    ims.append(render({'cam': F.CAMS['space_earth'], 'items': F.space_items(0.5, 0.4, 0.0), **F.SPACE_LOOK}, 'earth b=.4'))
    sheet('sheet_space', ims)


# ------------------------------------------------------------------ misc
def do_misc():
    ims = []
    cam = {'pos': (0.0, 2.5, 7.0), 'target': (0.0, 2.0, 0.0), 'fov': 44}
    base = town('day')
    for tt in (0.15, 0.5, 0.9):
        ims.append(render({'cam': cam, 'items': base + F.puff((0, 1.5, 0), tt, seed=1, size=1.4)
                           + F.puff((1.8, 1.0, -1), tt, seed=2, size=1.0, color=(70, 70, 76)), **look('day')}, f'puff t={tt}'))
    for tt in (0.04, 0.15, 0.35, 0.8):
        ims.append(render({'cam': cam, 'items': base + F.explode((0, 2, 0), tt, seed=1), **look('day')}, f'explode t={tt}'))
    camw = {'pos': (0.0, 5.0, 16.0), 'target': (0.0, 0.5, 0.0), 'fov': 50}
    for tt in (0.1, 0.35):
        ims.append(render({'cam': camw, 'items': base + F.shockwave((0, 0.02, 0), tt, 8), **look('day')}, f'shock t={tt}'))
    pose = A.float_idle({'pos': (3.6, 1.8, -5.6), 'face': 'deadpan'}, 0.0) if RIG is A else {'pos': (3.6, 1.8, -5.6), 'face': 'deadpan'}
    sp = F.spiked_style('milo')
    camf = {'pos': (3.6, 4.6, 9.0), 'target': (3.6, 4.6, -5.6), 'fov': 42}
    for tt in (0.0, 0.33, 0.66):
        items = base + rig_items(sp, pose) + F.spike_hair('milo', pose) + F.aura('milo', pose, tt)
        ims.append(render({'cam': camf, 'items': items, **look('day', center=(3.6, 0, -5.6))}, f'aura t={tt}'))
    sheet('sheet_misc', ims)


for n, f in (('bolts', do_bolts), ('xray', do_xray), ('fire', do_fire), ('space', do_space), ('misc', do_misc)):
    if not ONLY or n in ONLY:
        f()
for s in STAT:
    print(f'{s[0]:28s} {s[1]:5d} items {s[2]:.2f}s')
