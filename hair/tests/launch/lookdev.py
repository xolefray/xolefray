"""Look-dev for set_launch: every CAM with the cast + props.  python3 tests/launch/lookdev.py [cam ...]
-> tests/launch/<cam>.png + tests/launch/views.png (contact sheet)."""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw
from engine import Renderer, project
import toon
import set_launch as L
import fx_ss

OUT = os.path.join(ROOT, 'tests', 'launch')
R = Renderer(1080, 1920)
ONLY = sys.argv[1:]
t = 0.4


def pad_cast(t, sat_tt=None, feather=True):
    items = toon.avatar_items('milo', dict(L.MILO_BED_POSE, face='eyes_shut' if sat_tt is None else 'scream'))
    items += L.head_strap('milo', L.MILO_BED_POSE)
    if sat_tt is None:
        items += L.satellite_items(m=L.LAUNCH['sat_m'], t=t)
    else:
        items += L.satellite_items(m=L.sat_launch(sat_tt), t=t)
    items += toon.avatar_items(L.TECH_STYLE, L.TECH_POSE)
    if feather:
        items += L.feather_to(L.LAUNCH['feather_grip'], L.LAUNCH['tickle'], wiggle_t=t, roll=-50)
    return items


def stadium_cast(t, open_=0.0, valve=30.0):
    items = toon.avatar_items(L.MILO_BIG, L.MILO_STADIUM_POSE)
    items += L.clamp_items(m=L.STADIUM['clamp_m'], open=open_, valve_angle=valve)
    items += L.probe_items(m=L.STADIUM['probe_m'], t=t)
    for (p, yaw), st in zip(L.STADIUM['workers'], L.WORKER_STYLES):
        items += toon.avatar_items(st, dict(L.WORKER_POSE, pos=p, yaw=yaw))
    return items


def guides(im):
    d = ImageDraw.Draw(im)
    for y in (250, 1080, 1105, 1330):
        d.line([(0, y), (1080, y)], fill=(255, 0, 255), width=3)
    return im


SHOTS = {
    'pad_wide': lambda: (L.launchpad_items(t) + pad_cast(t), L.launch_look(radius=30)),
    'pad_face': lambda: (L.launchpad_items(t) + pad_cast(t), L.launch_look(radius=12)),
    'pad_launch': lambda: (L.launchpad_items(t) + pad_cast(t, sat_tt=0.28, feather=False)
                           + fx_ss.puff(L.LAUNCH['nose'], 0.25, size=1.6), L.launch_look(radius=20)),
    'pad_sky': lambda: (L.launchpad_items(t) + pad_cast(t, sat_tt=0.9, feather=False), L.launch_look(radius=20)),
    'stadium_wide': lambda: (L.stadium_items(t) + stadium_cast(t), L.stadium_look(radius=50)),
    'stadium_valve': lambda: (L.stadium_items(t) + stadium_cast(t), L.stadium_look(radius=20)),
    'stadium_low': lambda: (L.stadium_items(t) + stadium_cast(t, open_=1.0), L.stadium_look(radius=20)),
}

ims = []
for name, fn in SHOTS.items():
    if ONLY and name not in ONLY:
        continue
    items, lk = fn()
    fr = dict(lk, cam=L.CAMS[name], items=items)
    t0 = time.time()
    im = R.render(fr)
    dt = time.time() - t0
    im.save(os.path.join(OUT, name + '.png'))
    print(name, len(items), 'items', f'{dt:.2f}s')
    ims.append((name, guides(im.copy())))

# blueprint close-up (S06)
if not ONLY or 'blueprint' in ONLY:
    hx, hy, hz = L.LAUNCH['tech_bp']
    pose = dict(L.BLUEPRINT_POSE, pos=L.LAUNCH['tech_bp'], yaw=L.LAUNCH['yaw']['tech_bp'])
    pos, rot = L.blueprint_hold(L.TECH_STYLE, pose)
    items = L.launchpad_items(t) + toon.avatar_items(L.TECH_STYLE, pose) + L.blueprint_items(pos, rot)
    cam = {'pos': (pos[0] + 2.6, pos[1] + 1.0, pos[2] + 7.5), 'target': (pos[0] + 0.1, pos[1] + 0.2, pos[2]), 'fov': 40}
    im = R.render(dict(L.launch_look(center=L.LAUNCH['tech_bp'], radius=10), cam=cam, items=items))
    im.save(os.path.join(OUT, 'blueprint.png'))
    print('blueprint', len(items))
    ims.append(('blueprint', guides(im.copy())))

if not ONLY:
    W, H = 360, 640
    sheet = Image.new('RGB', (W * 4, (H + 30) * ((len(ims) + 3) // 4)), (20, 20, 24))
    d = ImageDraw.Draw(sheet)
    for i, (n, im) in enumerate(ims):
        x, y = (i % 4) * W, (i // 4) * (H + 30)
        sheet.paste(im.resize((W, H)), (x, y + 30))
        d.text((x + 8, y + 8), n, fill=(255, 255, 255))
    sheet.save(os.path.join(OUT, 'views.png'))
