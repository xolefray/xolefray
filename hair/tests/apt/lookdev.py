"""Lookdev for set_apt.py: python3 tests/apt/lookdev.py [--full] [--bare] [--t=0.3] [name ...]
-> tests/apt/*.png + views.png.  Stand-ins (NOT mine to ship): toon 'milo' + silver cone = cowlick, grey box =
concrete block, grey cylinders = bolts, brown disc = sag stain, white boxes = toilet, green quad = permit sticker,
'diplomat' = landlord, 'worker1' = inspector, 'p3' = neighbour.  --bare renders the set alone (timing check)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer, project
import set_apt as S
import toon
try:                                   # cast agent may be mid-edit: fall back to the heist rig for stand-ins
    toon.avatar_items('milo', {'pos': (0, 0, 0)})
except Exception:
    import importlib.util
    _sp = importlib.util.spec_from_file_location('toon_fb', '/home/user/xolefray/heist/toon.py')
    toon = importlib.util.module_from_spec(_sp)
    _sp.loader.exec_module(toon)
    print('using heist toon for stand-ins')

FULL = '--full' in sys.argv
BARE = '--bare' in sys.argv
T = 0.3
for a in sys.argv[1:]:
    if a.startswith('--t='):
        T = float(a[4:])
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (1080, 1920) if FULL else (540, 960)
R = Renderer(W, H)
K, A = S.CAMS, S.APT


def av(style, pose):
    if BARE:
        return []
    try:
        return toon.avatar_items(style, pose)
    except Exception as e:
        print('stand-in failed:', e)
        return []


def spike(head, yaw=0.0, top=None):
    """placeholder cowlick: faceted silver cone from the forehead up to `top` (default head + 1.7)."""
    if BARE:
        return []
    import math
    fz = 0.25 * math.cos(math.radians(yaw))
    fx = 0.25 * math.sin(math.radians(yaw))
    b = (head[0] + fx, head[1] + 0.42, head[2] + fz)
    t = top if top is not None else head[1] + 1.68
    h = t - b[1]
    return [{'kind': 'cone', 'radius': 0.36, 'height': h, 'segments': 5, 'color': (196, 206, 224),
             'pos': (b[0], b[1] + h / 2, b[2] - fz * 0.2)}]


def milo(pos, yaw=0.0, face='neutral', sit=None, top=None, **kw):
    p = {'pos': pos, 'yaw': yaw, 'face': face}
    p.update(kw)
    if sit is not None:
        p = toon.sit(p, seat_y=sit)
    out = av('milo', p)
    if not BARE:
        out += spike(toon.head_center('milo', p), yaw, top)
    return out


def box(size, pos, col, **kw):
    it = {'kind': 'box', 'size': size, 'pos': pos, 'color': col}
    it.update(kw)
    return it


def extras(concrete=False, bolts=False, sag=False, toilet=False, sticker=False):
    if BARE:
        return []
    out = []
    if concrete:
        out.append(box((1.9, 1.0, 1.6), (0, 0.5, 0.15), (150, 150, 158)))
    if bolts:
        for i, x in enumerate((-0.3, -0.1, 0.1, 0.3)):
            out.append({'kind': 'cyl', 'radius': 0.06, 'height': 1.1, 'color': (210, 214, 224),
                        'pos': (x, 6.35, 0.2), 'rot': (0, 0, 0)})
            out.append({'kind': 'cyl', 'radius': 0.14, 'height': 0.08, 'color': (230, 232, 240),
                        'pos': (x, 5.82, 0.2)})
    if sag:
        sp = A['sag_spot']
        out.append({'kind': 'cyl', 'radius': A['sag_radius'], 'height': 0.3, 'color': (150, 110, 60),
                    'pos': (sp[0], sp[1] - 0.12, sp[2]), 'segments': 9})
    if toilet:
        hp = A['toilet_spot']
        out += [box((1.2, 1.4, 1.5), (hp[0], 0.7, hp[2] + 0.1), (250, 250, 252)),
                box((1.3, 1.6, 0.5), (hp[0], 2.0, hp[2] - 0.6), (250, 250, 252))]
        q = toon.sit({'pos': (hp[0], 0, hp[2] + 0.05), 'yaw': A['toilet_yaw'], 'face': 'shocked'}, seat_y=1.45)
        out += av('p3', q)
    if sticker:
        out.append(box((0.95, 0.5, 0.05), (0, 4.45, 0.56), (60, 220, 90)))
    return out


def shot(name, cam, items, look, marks=()):
    path = os.path.join(HERE, name + '.png')
    if ONLY and name not in ONLY:
        return path
    t0 = time.time()
    img = R.render({'cam': cam, 'items': items, **look})
    dt = time.time() - t0
    if not FULL:
        img = img.resize((1080, 1920))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 1105, 1079, 1330), outline=(255, 0, 255), width=3)
    d.rectangle((0, 0, 1079, 160), outline=(255, 0, 255), width=2)
    pr = []
    for m in marks:
        x, y, z = project(cam, A[m] if isinstance(m, str) else m)
        pr.append(f'{m if isinstance(m, str) else "pt"}=({x:.0f},{y:.0f})')
    img.save(path)
    print(f'{name:14s} {len(items):5d} items  {dt:.2f}s  ' + ' '.join(pr))
    return path


def main():
    t = T
    out = []
    bs = A['bed_sit']
    out.append(shot('bed_close', K['bed_close'], S.bed_items(t) + milo(bs, 0, 'shocked', sit=A['bed_seat_y']),
                    S.bed_look(t)))
    ms = A['mirror_spot']
    out.append(shot('mirror', K['mirror'], S.bath_items(t) + milo(ms, 180, 'neutral', arm_r=(150, 10), elbow_r=40),
                    S.bath_look(t)))
    mil = milo(A['beam_spot'], 0, 'neutral', top=A['beam_underside_y'])
    ll = av('diplomat', {'pos': A['landlord_spot'], 'yaw': A['landlord_yaw'], 'face': 'happy'})
    ins = av('worker1', {'pos': A['inspector_spot'], 'yaw': A['inspector_yaw'], 'face': 'neutral'})
    L = S.living_look(t)
    out.append(shot('living_wide', K['living_wide'], S.living_items(t) + mil + ll + extras(sag=True), L,
                    ['beam_spot', 'spike_tip', 'door', 'couch']))
    out.append(shot('sag_up', K['sag_up'], S.living_items(t) + mil + ll + extras(sag=True), L, ['sag_spot']))
    out.append(shot('feet_close', K['feet_close'], S.living_items(t) + mil + extras(concrete=True), L,
                    ['beam_spot']))
    out.append(shot('beam_close', K['beam_close'], S.living_items(t) + mil + extras(True, True, True), L,
                    ['spike_tip']))
    out.append(shot('squint_close', K['squint_close'], S.living_items(t) + milo(A['beam_spot'], 0, 'angry',
                    top=A['beam_underside_y']) + extras(True, True, True), L, [(0, 4.72, 0.4)]))
    out.append(shot('hole_drop', K['hole_drop'], S.living_items(t, tilt=2.5, hole=1) + S.tilt_items(
        mil + extras(True, True, True, toilet=True), 2.5), L, ['hole_spot']))
    out.append(shot('inspector_two', K['inspector_two'], S.living_items(t, hole=1) + mil + ins +
                    extras(True, True, True, sticker=True), L, [(0, 4.72, 0.4), (2.0, 4.72, 1.3)]))
    out.append(shot('final_pull', K['final_pull'], S.living_items(t, hole=1, door=1.0) + mil +
                    av('diplomat', {'pos': A['door_in'], 'yaw': 180, 'face': 'happy'}) +
                    extras(True, True, True, toilet=True, sticker=True), S.living_look(t, radius=30),
                    ['beam_spot', 'door', 'couch', 'hole_spot']))
    out.append(shot('eyes_tight', K['eyes_tight'], S.living_items(t, hole=1) + mil + extras(True, True, True,
                    sticker=True), L, [(0, 4.85, 0.45)]))
    if not ONLY:
        os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) +
                  ' --cols 6 --scale 0.25 --labels')


if __name__ == '__main__':
    main()
