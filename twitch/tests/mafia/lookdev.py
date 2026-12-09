"""Lookdev for set_mafia.py: python3 tests/mafia/lookdev.py [--full] [--bare] [name ...] -> tests/mafia/*.png + views.png
Stand-ins: toon 'milo' (head seat), 'milo_black' (mobsters + goons), 'p3' scale 1.35 (biker).
--bare renders the set alone (timing check)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer
import set_mafia as S

FULL = '--full' in sys.argv
BARE = '--bare' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (1080, 1920) if FULL else (540, 960)
R = Renderer(W, H)
WH = S.WAREHOUSE
K = S.CAMS

try:
    import toon
except Exception as e:          # toon is being rebuilt concurrently: fall back to the bare set
    print('toon unavailable:', e)
    toon = None


def av(style, pose):
    if toon is None or BARE:
        return []
    try:
        return toon.avatar_items(style, pose)
    except Exception as e:
        print('stand-in failed', style, e)
        return []


def milo(face='deadpan', **kw):
    if toon is None or BARE:
        return []
    p = toon.sit({'pos': WH['head_seat'], 'yaw': 0, 'face': face}, seat_y=WH['seat_y'])
    p.update(kw)
    return av('milo', p)


def mobsters(lean=0.0):
    out = []
    if toon is None or BARE:
        return out
    for i, (p, yaw) in enumerate(WH['side_seats']):
        pose = toon.sit({'pos': p, 'yaw': yaw, 'face': 'angry'}, seat_y=WH['seat_y'])
        if i == 10 and lean:
            pose['bend'] = 22 * lean
            pose['yaw'] = yaw - 30 * lean
            pose['mouth'] = 0.6
        out += av('milo_black', pose)
    return out


def goons():
    out = []
    if toon is None or BARE:
        return out
    for p, yaw in WH['goons']:
        out += av('milo_black', {'pos': p, 'yaw': yaw, 'face': 'angry', 'bend': 8})
    return out


def biker(at='biker_final'):
    return av('p3', {'pos': WH[at], 'yaw': WH[at + '_yaw'], 'face': 'happy', 'scale': 1.35})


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
    img.save(path)
    print(f'{name:14s} {len(items):5d} items  {dt:.2f}s')
    return path


def main():
    t = 0.5
    out = []
    room = S.warehouse_items(t, map_k=0.0)
    seated = milo() + mobsters()
    L = S.warehouse_look()
    out.append(shot('table_wide', K['table_wide'], room + seated + goons(), L))
    out.append(shot('head_close', K['head_close'], room + seated, S.warehouse_look(center=WH['head_seat'], radius=10)))
    out.append(shot('lean_ots', K['lean_ots'], room + milo() + mobsters(lean=1.0),
                    S.warehouse_look(center=WH['head_seat'], radius=10)))
    out.append(shot('map', K['map'], S.warehouse_items(t, map_k=0.9) + seated, L))
    out.append(shot('map_half', K['map'], S.warehouse_items(t, map_k=0.33) + seated, L))
    out.append(shot('chug', K['chug'], room + seated, S.warehouse_look(center=WH['head_seat'], radius=10)))
    out.append(shot('pelican', K['pelican'], room + milo(head_pitch=-30) + mobsters(),
                    S.warehouse_look(center=WH['head_seat'], radius=10)))
    out.append(shot('goons_wide', K['goons_wide'], room + seated + goons(), S.warehouse_look(face='doors', radius=24,
                                                                                            center=(0, 0, 3))))
    out.append(shot('nervous_ecu', K['nervous_ecu'], room + milo(face='worried', mouth=0.5),
                    S.warehouse_look(center=WH['head_seat'], radius=8)))
    tk = 0.3
    for tag, tt in (('doors_closed', 0.0), ('doors_kick', tk + 0.12), ('doors_after', tk + 1.2)):
        items = S.warehouse_items(tt, doors=tk if tt > 0 else None, map_k=1.0) + seated + goons()
        if tag == 'doors_after':
            items += biker('biker_in')
        out.append(shot(tag, K['doors_wide'], items, S.warehouse_look(daylight=S.doors_k(tt, tk), face='doors',
                                                                     radius=26, center=(0, 0, 10))))
    out.append(shot('right_eye_ecu', K['right_eye_ecu'], room + milo(), S.warehouse_look(center=WH['head_seat'], radius=8)))
    after = S.warehouse_items(3.0, doors=1.0, map_k=1.0)
    out.append(shot('final_two', K['final_two'], after + seated + biker(),
                    S.warehouse_look(center=WH['head_seat'], radius=12, daylight=1.0)))
    out.append(shot('final_door', K['final_door'], after + seated + goons() + biker('biker_in'),
                    S.warehouse_look(center=(0, 0, 4), radius=26, daylight=1.0, face='doors')))
    yacht = []
    if not BARE:       # yacht stand-in: white hull + cabin
        import numpy as np
        from engine import trans, rot_y
        y = S.SEA['yacht']
        M = trans(*y) @ rot_y(S.SEA['yacht_yaw'])
        for sz, p, c in (((4, 2.2, 14), (0, 1.0, 0), (250, 250, 250)), ((3.2, 1.8, 6), (0, 3.0, -1), (240, 240, 246)),
                         ((2.4, 1.2, 3), (0, 4.4, -1.5), (60, 120, 200))):
            yacht.append({'kind': 'box', 'size': sz, 'color': c, 'm': M @ trans(*p)})
    out.append(shot('sea', K['sea'], S.sea_items(t) + yacht, S.sea_look()))
    mayor = []
    if toon is not None and not BARE:
        mp = toon.sit({'pos': S.MAYOR['seat'], 'yaw': 0, 'face': 'shocked'}, seat_y=S.MAYOR['seat_y'])
        mayor = av('diplomat', mp)
    out.append(shot('mayor', K['mayor'], S.mayor_items(t) + mayor, S.mayor_look()))
    flag = []
    if not BARE:
        from engine import trans
        fw, fh = S.FLAG['flag_size']
        x, y, z = S.FLAG['pole_top']
        flag.append({'kind': 'box', 'size': (fw, fh, 0.1), 'color': (220, 30, 40), 'm': trans(x + fw / 2, y - fh / 2, z)})
    out.append(shot('flagpole', K['flagpole'], S.flagpole_items(t) + flag, S.flagpole_look()))
    if not ONLY:
        os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 6 --scale 0.25 --labels')


if __name__ == '__main__':
    main()
