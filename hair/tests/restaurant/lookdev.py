"""Lookdev for set_restaurant.py: python3 tests/restaurant/lookdev.py [--full] [--bare] [name ...] -> *.png + views.png
Stand-ins: toon 'milo_black' (Milo in a suit), 'p2' (date), 'barista' (waiter), 'cashier' (busboys), 'p8' (chef),
'hazmat1/2', 'cop'.  --bare renders the set alone (timing)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from PIL import ImageDraw
from engine import Renderer
import set_restaurant as S

FULL = '--full' in sys.argv
BARE = '--bare' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (1080, 1920) if FULL else (540, 960)
R = Renderer(W, H)
RS = S.REST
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


def milo(face='happy', flop=False, **kw):
    if toon is None or BARE:
        return []
    p = toon.sit({'pos': RS['milo_seat'], 'yaw': RS['milo_yaw'], 'face': face}, seat_y=RS['seat_y'])
    if flop:
        p.update({'pitch': 52, 'bend': 0, 'arm_r': (150, 10), 'elbow_r': 5, 'head_roll': 70})
    p.update(kw)
    return av('milo_black', p)


def date(face='happy'):
    if toon is None or BARE:
        return []
    p = toon.sit({'pos': RS['date_seat'], 'yaw': RS['date_yaw'], 'face': face}, seat_y=RS['seat_y'])
    return av('p2', p)


def stand(style, pos, yaw, **kw):
    return av(style, dict({'pos': pos, 'yaw': yaw, 'face': 'shocked'}, **kw))


def flying(style, center, yaw, pitch=90, face='angry'):
    if toon is None or BARE:
        return []
    return av(style, toon.plank({'yaw': yaw, 'face': face}, pitch=pitch, center=center))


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
    L = S.restaurant_look('candle', t)
    seated = milo() + date()

    def room(cam, **kw):
        return S.restaurant_items(t, cam=cam, **kw)
    out.append(shot('two_shot', K['two_shot'], room(K['two_shot']) + seated, L))
    out.append(shot('milo_close', K['milo_close'], room(K['milo_close']) + seated, L))
    out.append(shot('date_close', K['date_close'], room(K['date_close']) + seated, L))
    staff = stand('barista', RS['waiter_spot'], RS['waiter_yaw'])
    bb = []
    p = S.path_pt('busboy_path', 0.5)
    for dx in (-0.7, 0.7):
        bb += flying('cashier', (p[0] + dx, 2.6, p[2]), 0.0)
    out.append(shot('wide_room', K['wide_room'], room(K['wide_room']) + seated + staff + bb, L))
    out.append(shot('wide_police', K['wide_room'], S.restaurant_items(1.25, cam=K['wide_room'], police=1.0, tape=0.2)
                    + milo('sad', flop=True), S.restaurant_look('police', 1.25)))
    out.append(shot('busboy_track', K['busboy_track'], room(K['busboy_track']) + staff + bb, L))
    out.append(shot('cart_impact', K['cart_impact'], room(K['cart_impact']) + seated + staff, L))
    out.append(shot('flop_close', K['flop_close'], room(K['flop_close']) + milo('sad', flop=True) + date('shocked'), L))
    for mode in ('candle', 'police'):
        tt = 1.0833 if mode == 'police' else t
        pol = 1.0 if mode == 'police' else 0.0
        tape = 0.2 if mode == 'police' else None
        Lm = S.restaurant_look(mode, tt)
        out.append(shot('windows_' + mode, K['windows'], S.restaurant_items(tt, cam=K['windows'], police=pol,
                                                                             tape=tape) + milo('sad', flop=True), Lm))
    tt = 1.25
    Lp = S.restaurant_look('police', tt)
    hz = []
    for i, p in enumerate(RS['hazmat_spots']):
        hz += stand('hazmat%d' % (1 + i % 2), p, 180.0 + (i - 1.5) * 15)
    out.append(shot('entrance_police', K['entrance'], S.restaurant_items(tt, cam=K['entrance'], police=1.0, tape=0.2,
                                                                         entrance=1.0) + hz, Lp))
    out.append(shot('entrance_candle', K['entrance'], S.restaurant_items(t, cam=K['entrance']), L))
    p = tuple(S._path_pt(RS['chef_path'][:3], 0.55))
    chef = flying('p8', (p[0], 3.4, p[2]), 0.0, pitch=-90, face='shocked')
    out.append(shot('chef_track', K['chef_track'], S.restaurant_items(tt, cam=K['chef_track'], police=1.0, tape=0.2,
                                                                      kitchen=0.6) + chef, Lp))
    LS = S.street_out_look(tt)
    p = tuple(S._path_pt(RS['stretcher_path'][2:], 0.55))
    st = flying('milo_black', (p[0], 3.0, p[2]), -40.0, pitch=-70, face='happy')
    out.append(shot('stretcher_red', K['stretcher'], S.street_out_items(1.0833, cam=K['stretcher'], tape=0.2) + st,
                    S.street_out_look(1.0833)))
    out.append(shot('stretcher', K['stretcher'], S.street_out_items(tt, cam=K['stretcher'], tape=0.2) + st, LS))
    out.append(shot('street_wide', K['street_wide'], S.street_out_items(tt, cam=K['street_wide'], tape=0.2) + st, LS))
    out.append(shot('backdrop', K['backdrop'], S.backdrop_items(t), S.backdrop_look()))
    if not ONLY:
        os.system(f'python3 {ROOT}/tools/sheet.py {HERE}/views.png ' + ' '.join(out) + ' --cols 6 --scale 0.25 --labels')


if __name__ == '__main__':
    main()
