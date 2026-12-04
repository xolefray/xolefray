from common import *
import numpy as np
import world as W
base0 = street(cast=(('milo', (3.4, 0.08, 2.0), -10, None), ('grandma', (-1.2, 0.08, 1.6), 18, None)))
import set_town as TT
base = list(TT.town_items()) + list(W.town_sky(mansion=False, layers=(1, 2))) + A.avatar_items('milo', {'pos': (3.4, 0.08, 2.0), 'yaw': -10}) + A.avatar_items('grandma', {'pos': (-1.2, 0.08, 1.6), 'yaw': 18})
ims = []
cams = PH.CORD['cams']
def frame(cam, t, plugged, mode='charge', extra=(), sunpx=(540, 300), sunsize=None, st='charging', pct=100):
    d = PH.aim_dir(cam, *sunpx)
    sz = sunsize or sized(cam, d, pct)
    it = base + PH.cord_items(t, plugged) + PH.battery_sun(cam, pct, t, dir=d, size=sz, state=st) + list(extra)
    lk = PH.phone_look(pct, t, mode, center=(0, 0, 2), sun_dir=d)
    print('cam', [round(v) for v in cam['pos']], 'sun box', [round(v) for v in PH.sun_px(cam, d, sz, pct)], 'items', len(it))
    return R().render({'cam': cam, 'items': it, **lk})
SP=PH.CORD['sun_px']
ims.append(label(frame(cams['cord_wide'], 0.5, 1.0, sunpx=SP['cord_wide']), 'cord_wide'))
ims.append(label(frame(cams['cord_reveal_a'], 0.5, 1.0, sunpx=SP['cord_reveal_a']), 'reveal_a'))
ims.append(label(frame(cams['cord_reveal_b'], 0.5, 1.0, sunpx=SP['cord_reveal_b']), 'reveal_b'))
ims.append(label(frame(cams['cord_reveal_b'], 0.5, 0.0, sunpx=SP['cord_reveal_b']), 'reveal_b unplugged'))
nb = A.avatar_items('town5', {'pos': PH.CORD['near'], 'yaw': PH.CORD['near_yaw']}) if 'town5' in A.__dict__.get('_x', ()) else []
import cast as C
nb = A.avatar_items('town5', {'pos': PH.CORD['near'], 'yaw': PH.CORD['near_yaw']})
ims.append(label(frame(cams['cord_near'], 0.5, 1.0, extra=nb, sunpx=SP['cord_near']), 'cord_near'))
ims.append(label(frame(PH.CAMS['hook'], 0.5, 1.0), 'hook cam + cord'))
sheet(ims, 'sheet_e_cord.png', cols=6)
