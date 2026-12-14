"""Lookdev for set_heist.py: python3 tests/heist_set/lookdev.py [--full] [--bare] [name ...] -> *.png + views.png
Stand-ins: toon 'milo_hoodie' (gamer), 'milo_black' (robber).  --bare renders the set alone (timing)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer
import set_heist as S

FULL = '--full' in sys.argv
BARE = '--bare' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (1080, 1920) if FULL else (540, 960)
R = Renderer(W, H)
HX = S.HEIST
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


def robber(pos, yaw, face='smug', **kw):
    p = dict({'pos': pos, 'yaw': yaw, 'face': face}, **kw)
    return av('milo_black', p)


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
    # ---- gamer corner
    gp = {'pos': HX['gamer_seat'], 'yaw': HX['gamer_yaw'], 'face': 'deadpan'}
    if toon is not None:
        gp = toon.sit(gp, seat_y=HX['gamer_seat_y'])
        gp.update({'arm_l': (55, 12), 'arm_r': (55, 12), 'elbow_l': 70, 'elbow_r': 70})
    gamer = av('milo_hoodie', gp)
    LG = S.gamer_look(t)
    for nm in ('gamer_eyes', 'gamer_wide'):
        out.append(shot(nm, K[nm], S.gamer_items(t, cam=K[nm]) + gamer, LG))
    # ---- store exterior
    LO_ = S.store_look('outside', t)
    kick = robber(HX['store_kick_stand'], HX['kick_yaw'], leg_r=(80, 0), knee_r=10, arm_r=(150, 20), elbow_r=30)
    out.append(shot('door_kick', K['door_kick'], S.store_items(t, cam=K['door_kick'], door=0.35) + kick, LO_))
    out.append(shot('store_ext', K['store_ext'], S.store_items(t, cam=K['store_ext']), LO_))
    # ---- store interior
    LI = S.store_look('inside', t)
    swing = robber(HX['robber_case'], HX['robber_case_yaw'], arm_r=(150, 10), elbow_r=20, face='angry')
    out.append(shot('case_close', K['case_close'], S.store_items(t, cam=K['case_close']) + swing, LI))
    bonk = robber(HX['robber_case'], HX['robber_case_yaw'], face='shocked')
    out.append(shot('bonk_close', K['bonk_close'], S.store_items(t, cam=K['bonk_close']) + bonk, LI))
    ta = 0.62
    LA = S.store_look('alarm', ta)
    runp = HX['grab_path'][2]
    run = av('milo_black', toon.run({'pos': runp, 'yaw': 20, 'face': 'worried'}, t=0.2)) if toon else []
    out.append(shot('grab_run', K['grab_run'], S.store_items(ta, cam=K['grab_run'], door=0.93, alarm=1) + run, LA))
    out.append(shot('store_wide', K['store_wide'], S.store_items(t, cam=K['store_wide']), LI))
    out.append(shot('store_wide_alarm', K['store_wide'], S.store_items(ta, cam=K['store_wide'], alarm=1), LA))
    # ---- street run
    p = S.run_pt(0.5)
    runner = av('milo_black', toon.run({'pos': p, 'yaw': 90, 'face': 'smug'}, t=0.1)) if toon else []
    out.append(shot('street_run', K['street_run'], S.street_items(t, cam=K['street_run']) + runner, S.street_look(t)))
    # ---- back lot
    LL = S.lot_look('night', t)
    wad = robber(HX['dumpster_hide'], -60, face='worried')
    out.append(shot('backlot_wide', K['backlot_wide'], S.lot_items(t, cam=K['backlot_wide']) + wad, LL))
    cr = av('milo_black', toon.crouch({'pos': HX['bush'], 'yaw': HX['bush_yaw'], 'face': 'deadpan'})) if toon else []
    out.append(shot('bush_close', K['bush_close'], S.lot_items(t, cam=K['bush_close']) + cr, LL))
    out.append(shot('spot_wide', K['spot_wide'], S.lot_items(t, cam=K['spot_wide'], spot=1) + cr, S.lot_look('spot', t)))
    if not ONLY:
        os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 7 --scale 0.25 --labels')


if __name__ == '__main__':
    main()
