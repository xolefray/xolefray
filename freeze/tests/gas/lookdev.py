"""Lookdev for set_gas.py: python3 tests/gas/lookdev.py [--half] [name ...] -> tests/gas/*.png + views.png"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer
import set_gas as S
import toon

HALF = '--half' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (540, 960) if HALF else (1080, 1920)
R = Renderer(W, H)
G = S.GAS


def milo(frost=0.0, face='neutral', extra=None):
    p = {'pos': G['milo'], 'yaw': G['milo_yaw'], 'face': face, 'frost': frost}
    p.update(extra or {})
    return toon.avatar_items('milo', p)


def cashier(frozen=0.0):
    k = S.wave_k(G['cashier'], frozen)
    p = {'pos': G['cashier'], 'yaw': G['cashier_yaw'], 'face': 'shocked' if k > 0.5 else 'deadpan', 'frost': k,
         'arm_l': (20, 4), 'arm_r': (20, 4), 'elbow_l': 30, 'elbow_r': 30}
    return toon.avatar_items('p3', p) + (S.cashier_block(k) if k > 0 else [])


def shot(name, cam, items, look):
    if ONLY and name not in ONLY:
        return os.path.join(HERE, name + '.png')
    t0 = time.time()
    img = R.render({'cam': cam, 'items': items, **look})
    if HALF:
        img = img.resize((1080, 1920))
    dt = time.time() - t0
    d = ImageDraw.Draw(img)
    for y in (1105, 1330):
        d.line([(0, y), (40, y)], fill=(255, 0, 255), width=4)
    img.save(os.path.join(HERE, name + '.png'))
    print(f'{name:18s} {len(items):5d} items  {dt:.2f}s')
    return os.path.join(HERE, name + '.png')


def main():
    t = 0.4
    C = S.CAMS
    out = []
    for f, tag in ((0.0, '0'), (0.5, 'wave'), (1.0, '1')):
        items = S.gas_items(t, frozen=f) + milo(frost=f, face='shocked' if f else 'neutral') + cashier(f)
        out.append(shot('aisle_wide_' + tag, C['aisle_wide'], items, S.gas_look(f)))
    for f, tag in ((0.0, '0'), (0.35, 'wave'), (1.0, '1')):
        items = S.gas_items(t, frozen=f) + milo(frost=f) + cashier(f)
        out.append(shot('freeze_wide_' + tag, C['freeze_wide'], items, S.gas_look(f, radius=30)))
    items = S.gas_items(t) + milo(face='excited') + cashier()
    out.append(shot('milo_close', C['milo_close'], items, S.gas_look(0, radius=12)))
    items = S.gas_items(t, frozen=1) + milo(frost=1, face='shocked') + cashier(1)
    out.append(shot('milo_close_1', C['milo_close'], items, S.gas_look(1, radius=12)))
    items = S.gas_items(t) + milo() + cashier()
    out.append(shot('milo_medium', C['milo_medium'], items, S.gas_look(0, radius=14)))
    tk = 0.16
    items = S.gas_items(t, frozen=1, doors=S.door_kick(tk), t_kick=tk) + cashier(1)
    for i, st in enumerate(toon.SWATS[:2]):
        items += toon.avatar_items(st, {'pos': G['swat_in'][i], 'yaw': 180, 'face': 'angry', 'leg_r': (60, 0),
                                        'knee_r': 10} if i == 0 else {'pos': G['swat_in'][i], 'yaw': 180, 'face': 'angry'})
    out.append(shot('door', C['door'], items, S.gas_look(1)))
    items = S.gas_items(t, frozen=1, doors=1.0, soda_t=0.25) + toon.avatar_items('swat1', S.swat_slide_pose(0.95))
    items += toon.avatar_items('swat2', S.swat_slide_pose(0.55, lane=1.3))
    out.append(shot('slide', C['slide'], items, S.gas_look(1, center=G['soda_stack'], radius=12)))
    items = S.gas_items(t, frozen=0, doors=1.0) + toon.avatar_items('swat1', S.swat_slide_pose(0.45, lane=0.6))
    out.append(shot('slide_warm', C['slide'], items, S.gas_look(0, center=G['soda_stack'], radius=12)))
    items = S.gas_items(t, frozen=1, doors=1.0, soda_t=1.6) + milo(frost=1) + cashier(1)
    for k in (0.2, 0.5, 0.8):
        p = S.flashbang_pos(k)
        items.append({'kind': 'cyl', 'radius': 0.25, 'height': 0.7, 'segments': 8, 'color': (180, 184, 190), 'pos': p})
    out.append(shot('soda_settled', C['aisle_wide'], items, S.gas_look(1)))
    os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 5 --scale 0.3 --labels')


if __name__ == '__main__':
    main()
