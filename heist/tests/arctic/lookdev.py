"""Look-dev for set_arctic: python3 tests/arctic/lookdev.py [name ...] -> tests/arctic/<name>.png + views.png."""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw
from engine import Renderer
import toon
import set_arctic as A

OUT = os.path.join(ROOT, 'tests', 'arctic')
R = Renderer(1080, 1920)
ONLY = sys.argv[1:]
t = 0.4

MILO = {'pos': A.ARCTIC['raft'], 'yaw': A.ARCTIC['milo_yaw'], 'face': 'happy', 'arm_r': (70, 10), 'elbow_r': 80}
BLOW = dict(MILO, face='scream', arm_r=(10, 8), elbow_r=0, arm_l=(10, 8))


def bears(melt=0.0):
    out = []
    if melt >= 0.99:
        p, y = A.ARCTIC['floe_bear']
        return A.bear_stand_in(p, y)
    for p, y in A.ARCTIC['bears']:
        out += A.bear_stand_in(p, y)
    return out


def avatar(style, pose):
    """toon.py may be mid-edit by another agent: fall back to the committed copy for lookdev."""
    global toon
    try:
        return toon.avatar_items(style, pose)
    except Exception:
        import importlib.util
        import subprocess
        src = subprocess.run(['git', 'show', 'HEAD:freeze/toon.py'], cwd=ROOT, capture_output=True, text=True).stdout
        spec = importlib.util.spec_from_loader('toon_head', loader=None)
        mod = importlib.util.module_from_spec(spec)
        exec(compile(src, 'toon_head.py', 'exec'), mod.__dict__)
        toon = mod
        return toon.avatar_items(style, pose)


def milo(pose=MILO):
    return avatar('milo', pose)


SHOTS = {
    'raft_wide_g0': ('raft_wide', lambda: A.arctic_items(t, 0) + milo(), A.arctic_look()),
    'raft_wide_g05': ('raft_wide', lambda: A.arctic_items(t, 0.5) + milo(BLOW) + A.breath_items(t, 1.0), A.arctic_look()),
    'glacier_wide_g05': ('glacier_wide', lambda: A.arctic_items(t, 0.5) + milo(BLOW) + A.breath_items(t, 1.0),
                         A.arctic_look(center=(0, 0, -12), radius=40)),
    'glacier_wide_g02': ('glacier_wide', lambda: A.arctic_items(t, 0.2) + milo(BLOW) + A.breath_items(t, 1.0),
                         A.arctic_look(center=(0, 0, -12), radius=40)),
    'glacier_wide_g1': ('glacier_wide', lambda: A.arctic_items(t, 1.0) + milo() + bears(),
                        A.arctic_look(center=(0, 0, -14), radius=40)),
    'overhead_m05': ('overhead', lambda: A.arctic_items(t, 1.0, 0.5) + A.sun_items(t=t),
                     A.heat_look(center=A.ARCTIC['floe'], radius=40)),
    'overhead_m1': ('overhead', lambda: A.arctic_items(t, 1.0, 1.0) + bears(1.0) + A.sun_items(t=t),
                    A.heat_look(center=A.ARCTIC['floe'], radius=30)),
    'overhead_close_m1': ('overhead_close', lambda: A.arctic_items(t, 1.0, 1.0) + bears(1.0)
                          + A.sun_items(A.ARCTIC['sun_close'], r=0.45, t=t), A.heat_look(center=A.ARCTIC['floe'], radius=12)),
    'milo_close': ('milo_close', lambda: A.arctic_items(t, 0) + milo(), A.arctic_look(radius=12)),
    'milo_close_heat': ('milo_close', lambda: A.arctic_items(t, 0) + milo(dict(MILO, face='grin_wide')),
                        A.heat_look(radius=12)),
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
    im = R.render(dict(lk, cam=A.CAMS[cam], items=items))
    t2 = time.time()
    im.save(os.path.join(OUT, name + '.png'))
    print(f'{name:18s} {len(items):5d} items  build {t1 - t0:.2f}s  render {t2 - t1:.2f}s')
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
