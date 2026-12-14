"""Lookdev for set_block.py: python3 tests/block/lookdev.py [--full] [--bare] [name ...] -> *.png + views.png
Stand-ins: toon 'milo_biz' (cowlick), 'mechanic', a white box fridge; set stand-ins sign/sedan/ATM.
--bare renders the set alone (timing)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer, trans, rot_y
import set_block as S

FULL = '--full' in sys.argv
BARE = '--bare' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (1080, 1920) if FULL else (540, 960)
R = Renderer(W, H)
B = S.BLOCK
K = S.CAMS
try:
    import toon
except Exception as e:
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


def fridge(tip, yaw=20):
    if tip is None or BARE:
        return []
    M = trans(tip[0], tip[1] + 2.0, tip[2]) @ rot_y(yaw)
    return [{'kind': 'box', 'size': (2.6, 4.2, 2.4), 'm': M, 'color': (246, 248, 250), 'bevel': True},
            {'kind': 'box', 'size': (0.15, 1.6, 0.15), 'm': M @ trans(0.9, 0.6, 1.25), 'color': (170, 176, 190)}]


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
    print(f'{name:22s} {len(items):5d} items  {dt:.2f}s')
    return path


def main():
    t = 0.5
    out = []
    L = S.block_look(t)
    T = toon if (toon and not BARE) else None
    # S02 b1 business beat on the stoop
    m = av('milo_biz', {'pos': B['stoop'], 'yaw': 0, 'face': 'blank', 'brow': 0.6})
    out.append(shot('front_door', K['front_door'], S.block_items(t, cam=K['front_door']) + m, L))
    # S02 b2 crouch at the bumper + mechanic at the rear wheel
    cr = av('milo_biz', T.lift_crouch({'pos': B['crouch_spot'], 'yaw': B['crouch_yaw']}, k=0.0)) if T else []
    mech = av('mechanic', T.mechanic_crouch({'pos': B['mechanic_spot'], 'yaw': B['mechanic_yaw']}, t=t,
                                            hub=B['wheel_front_road'])) if T else []
    for nm in ('curb_lift', 'lift_close'):
        out.append(shot(nm, K[nm], S.block_items(t, cam=K[nm]) + cr + mech, S.block_look(t, center=B['sedan_spot'])))
    # S02 b3 ATM
    m = av('milo_biz', T.pry_lever({'pos': B['atm_stand'], 'yaw': B['atm_yaw']}, k=0.0)) if T else []
    out.append(shot('atm_close', K['atm_close'], S.block_items(t, cam=K['atm_close']) + m,
                    S.block_look(t, center=B['atm_spot'])))
    # S02 b4 stairwell march (flight 1)
    fp, fyaw = B['stair_flights'][0]
    m, tip = [], None
    if T:
        q = T.march_stairs({'pos': fp, 'yaw': fyaw}, t=2.4, rise=B['stair_riser'], run=B['stair_run'])
        m = av('milo_biz', q)
        tip = T.cowlick_tip('milo_biz', q)
    out.append(shot('stairs_wide', K['stairs_wide'], S.stair_items(t, cam=K['stairs_wide']) + m + fridge(tip),
                    S.stair_look(t, center=fp)))
    # S04 b2-b3 exterior
    for nm, sh_ in (('exterior_wide', 0.0), ('exterior_wide_shift1', 1.0)):
        out.append(shot(nm, K['exterior_wide'], S.block_items(t, cam=K['exterior_wide'], shift=sh_),
                        S.block_look(t, center=(0, 0, -6), radius=60)))
    tb = 0.3
    s_ = S.jerk_k(t, tb)
    out.append(shot('building_close', K['building_close'],
                    S.block_items(t, cam=K['building_close'], shift=s_, wobble=S.jerk_wobble(t, tb)) +
                    S.dust_burst(t - tb, shift=s_), S.block_look(t)))
    if not ONLY:
        os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 7 --scale 0.25 --labels')


if __name__ == '__main__':
    main()
