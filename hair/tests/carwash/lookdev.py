"""Lookdev for set_carwash.py: python3 tests/carwash/lookdev.py [--full] [--bare] [--t=0.3] [name ...]
-> tests/carwash/*.png + views.png.  Stand-ins: silver boxes = hatchback, white/black boxes + props_ch light_bar =
cruisers, blue cylinders = brush slots, toon 'milo' (driver / tased plank / backseat / cell / bunk).
--bare renders the set alone (timing check)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer, trans, rot_y, rot_x, rot_z
import set_carwash as S
import props_ch as PC
import toon

FULL = '--full' in sys.argv
BARE = '--bare' in sys.argv
T = 0.3
for a in sys.argv[1:]:
    if a.startswith('--t='):
        T = float(a[4:])
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (1080, 1920) if FULL else (540, 960)
R = Renderer(W, H)
K, Wd = S.CAMS, S.WASH


def av(style, pose):
    if BARE:
        return []
    try:
        return toon.avatar_items(style, pose)
    except Exception as e:
        print('stand-in failed:', e)
        return []


def box(size, M, col, **kw):
    it = {'kind': 'box', 'size': size, 'color': col, 'm': M}
    it.update(kw)
    return it


def car(pos, yaw=0.0, driver=True, face='happy'):
    if BARE:
        return []
    M = trans(*pos) @ rot_y(yaw)
    out = [box((3.8, 1.5, 8.2), M @ trans(0, 1.45, 0), (196, 202, 214)),
           box((3.5, 1.8, 4.2), M @ trans(0, 3.1, -0.6), (150, 200, 240), alpha=0.35)]
    for sx in (-1, 1):
        for sz in (-1, 1):
            out.append({'kind': 'cyl', 'radius': 0.75, 'height': 0.5, 'color': (30, 30, 36),
                        'm': M @ trans(sx * 1.8, 0.75, sz * 2.7) @ rot_z(90)})
    if driver:
        p = (M @ [0.9, 0, 0.4, 1])[:3]
        out += av('milo', toon.sit({'pos': tuple(p), 'yaw': yaw, 'face': face}, seat_y=1.6))
    return out


def cruiser(s, t):
    if BARE:
        return []
    M = trans(*s['pos']) @ rot_y(s['yaw'])
    out = [box((3.8, 1.6, 9.0), M @ trans(0, 1.5, 0), (245, 245, 250)),
           box((3.86, 1.3, 2.6), M @ trans(0, 1.4, 3.2), (24, 26, 34)),
           box((3.4, 1.4, 4.4), M @ trans(0, 2.9, -0.3), (60, 90, 140))]
    p = (M @ [0, 3.6, -0.3, 1])[:3]
    out += PC.light_bar(tuple(p), yaw=s['yaw'] + 90, t=t, scale=1.2)
    return out


def brushes(t):
    if BARE:
        return []
    out = []
    for b in Wd['brush_slots']:
        M = trans(*b['pos']) @ (rot_z(90) if b['axis'] == 'x' else rot_y(t * 400))
        out.append({'kind': 'cyl', 'radius': b['radius'], 'height': b['length'], 'color': S.BRUSH_B, 'm': M})
    return out


def shot(name, cam, items, look):
    path = os.path.join(HERE, name + '.png')
    if ONLY and name not in ONLY:
        return path
    t0 = time.time()
    img = R.render({'cam': cam, 'items': items, **look})
    dt = time.time() - t0
    if not FULL:
        img = img.resize((1080, 1920))
    d = ImageDraw.Draw(img)
    for y in (1105, 1330):
        d.line([(0, y), (40, y)], fill=(255, 0, 255), width=4)
    d.rectangle((0, 0, 1079, 160), outline=(255, 0, 255), width=2)
    img.save(path)
    print(f'{name:16s} {len(items):5d} items  {dt:.2f}s')
    return path


def main():
    t = T
    out = []
    c = K['wash_entrance']
    pe, _ = S.car_at(0.12)
    out.append(shot('wash_entrance', c, S.wash_items(t, c) + car(pe, driver=False) + brushes(t),
                    S.wash_look('night', t, face='back', center=pe)))
    c = K['tunnel_inside']
    out.append(shot('tunnel_inside', c, S.wash_items(t, c) + car(Wd['car_inside']) + brushes(t),
                    S.wash_look('tunnel', t)))
    c = K['exit_sparkle']
    out.append(shot('exit_sparkle', c, S.wash_items(t, c) + car(Wd['car_exit']) + brushes(t),
                    S.wash_look('night', t, center=Wd['car_exit'])))
    c = K['driver_close']
    cr = [x for s in Wd['cruiser_slots'] for x in cruiser(s, t)]
    out.append(shot('driver_close', c, S.wash_items(t, c, police=1) + car(Wd['car_stop'], face='shocked') + cr,
                    S.wash_look('police', t)))
    c = K['pullback_wide']
    out.append(shot('pullback_wide', c, S.wash_items(t, c, police=1) + car(Wd['car_stop']) + cr + brushes(t),
                    S.wash_look('police', t, radius=40)))
    c = K['dive_ground']
    ts = Wd['tased_spot']
    pl = av('milo', toon.plank({'pos': ts, 'yaw': -90, 'face': 'shocked'}, pitch=-90, y=0.55))
    out.append(shot('dive_ground', c, S.wash_items(t, c, police=1) + car(Wd['car_stop'], driver=False) + cr + pl,
                    S.wash_look('police', t, center=ts)))
    bm = av('milo', toon.sit({'pos': Wd['backseat_seat'], 'yaw': 0, 'face': 'happy'}, seat_y=Wd['backseat_seat_y']))
    out.append(shot('backseat', K['backseat'], S.backseat_items(t) + bm, S.backseat_look(t)))
    out.append(shot('backseat_cage', K['backseat_cage'], S.backseat_items(t) + bm, S.backseat_look(t)))
    dc = Wd['cell_door']
    door = [] if BARE else [{'kind': 'cyl', 'radius': 0.08, 'height': dc['size'][1], 'color': (120, 120, 140),
                             'pos': (dc['closed_center'][0] - dc['size'][0] / 2 + 0.25 + i * 0.54, dc['size'][1] / 2,
                                     dc['closed_center'][2])} for i in range(6)]
    cm = av('milo', {'pos': Wd['cell_face_spot'], 'yaw': 0, 'face': 'neutral'})
    out.append(shot('cell_door', K['cell_door'], S.cell_items(t) + cm + door, S.cell_look()))
    bp = toon.sit({'pos': Wd['bunk'], 'yaw': 0, 'face': 'neutral'}, seat_y=Wd['bunk_seat_y'])
    bp.update(arm_l=(55, 25), arm_r=(55, 25), elbow_l=105, elbow_r=105)
    bk = av('milo', bp)
    out.append(shot('cell_wide', K['cell_wide'], S.cell_items(t) + bk + door, S.cell_look()))
    out.append(shot('bunk_tight', K['bunk_tight'], S.cell_items(t) + bk, S.cell_look()))
    if not ONLY:
        os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 6 --scale 0.25 --labels')


if __name__ == '__main__':
    main()
