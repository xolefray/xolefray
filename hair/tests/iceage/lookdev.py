"""Look-dev for set_ice_age: python3 tests/iceage/lookdev.py [name ...] -> tests/iceage/<name>.png + views.png."""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw
from engine import Renderer
import toon
import set_ice_age as I
import set_arctic as A

OUT = os.path.join(ROOT, 'tests', 'iceage')
R = Renderer(1080, 1920)
ONLY = sys.argv[1:]
t = 0.4


def _toon():
    """toon.py may be mid-edit by another agent: fall back to the committed copy for lookdev."""
    global toon
    try:
        toon.avatar_items('milo', {})
        return toon
    except Exception:
        import importlib.util
        import subprocess
        src = subprocess.run(['git', 'show', 'HEAD:freeze/toon.py'], cwd=ROOT, capture_output=True, text=True).stdout
        mod = importlib.util.module_from_spec(importlib.util.spec_from_loader('toon_head', loader=None))
        exec(compile(src, 'toon_head.py', 'exec'), mod.__dict__)
        toon = mod
        return toon


T = _toon()
PF = I.PACIFIC['face']


def dangle():
    p, yaw = I.PACIFIC['milo']
    pose = {'pos': p, 'yaw': yaw, 'ground': False, 'arm_l': (176, -8), 'arm_r': (176, 8), 'face': 'worried',
            'leg_l': (8, 4), 'leg_r': (-4, 4)}
    items = T.avatar_items('milo', pose)
    for (cp, cy), st in zip(I.PACIFIC['crew'], ('worker1', 'worker2')):
        cpose = {'pos': cp, 'yaw': cy, 'face': 'angry'}
        try:
            cpose = T.reach(cpose, 'r', (PF[0], PF[1] - 0.15, PF[2] + 0.25), st)
            cpose = T.reach(cpose, 'l', (PF[0], PF[1] - 0.35, PF[2] + 0.25), st)
        except Exception as e:
            print('reach failed', e)
        items += T.avatar_items(st, cpose)
    return items


def throne_milo(face='deadpan'):
    seat, yaw = I.throne_seat()
    return T.avatar_items('milo', T.sit({'pos': seat, 'yaw': yaw, 'face': face}, seat_y=seat[1]))


def mammoth_markers():
    """Lookdev only: grey stand-in blobs at the start/mid/end of each mammoth path."""
    out = []
    for a, b in I.ICEAGE['mammoths']:
        for u in (0.6, 1.0):
            p = tuple(a[i] + (b[i] - a[i]) * u for i in range(3))
            out += A.bear_stand_in(p, 90, (120, 96, 80))
    return out


SHOTS = {
    'heli_wide': ('heli_wide', lambda: I.pacific_items(t, 1.0) + dangle(), I.pacific_look(radius=30)),
    'heli_crew': ('heli_crew', lambda: I.pacific_items(t, 1.0) + dangle(), I.pacific_look(radius=12)),
    'earth_k0': ('earth', lambda: I.earth_freeze(t, 0.0), I.earth_look()),
    'earth_k02': ('earth', lambda: I.earth_freeze(t, 0.2), I.earth_look()),
    'earth_k035': ('earth', lambda: I.earth_freeze(t, 0.35), I.earth_look()),
    'earth_k05': ('earth', lambda: I.earth_freeze(t, 0.5), I.earth_look()),
    'earth_k085': ('earth', lambda: I.earth_freeze(t, 0.85), I.earth_look()),
    'earth_k1': ('earth', lambda: I.earth_freeze(t, 1.0), I.earth_look()),
    'street_wide': ('street_wide', lambda: I.frozen_city_items(t) + throne_milo() + mammoth_markers(),
                    I.iceage_look(radius=40)),
    'throne_medium': ('throne_medium', lambda: I.frozen_city_items(t) + throne_milo(), I.iceage_look(radius=14)),
}


def guides(im):
    d = ImageDraw.Draw(im)
    for y in (200, 1080, 1105, 1330):
        d.line([(0, y), (1080, y)], fill=(255, 0, 255), width=3)
    return im


ims = []
for name, (cam, fn, lk) in SHOTS.items():
    if ONLY and name not in ONLY:
        continue
    t0 = time.time()
    items = fn()
    t1 = time.time()
    im = R.render(dict(lk, cam=I.CAMS[cam], items=items))
    t2 = time.time()
    im.save(os.path.join(OUT, name + '.png'))
    print(f'{name:16s} {len(items):5d} items  build {t1 - t0:.2f}s  render {t2 - t1:.2f}s')
    ims.append((name, guides(im.copy())))

if not ONLY:
    W, H = 360, 640
    sheet = Image.new('RGB', (W * 4, (H + 30) * ((len(ims) + 3) // 4)), (20, 20, 24))
    d = ImageDraw.Draw(sheet)
    for i, (n, im) in enumerate(ims):
        x, y = (i % 4) * W, (i // 4) * (H + 30)
        sheet.paste(im.resize((W, H)), (x, y + 30))
        d.text((x + 8, y + 8), n, fill=(255, 255, 255))
    sheet.save(os.path.join(OUT, 'views.png'))
