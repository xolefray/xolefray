from common import *
cam = HOOK
d = PH.aim_dir(cam, 540, 320)
base = street(); night = street(night=True)
cases = [('day 100', 100, None, 'day', 0.4), ('day 42', 42, None, 'day', 0.4), ('alert t0', 20, None, 'alert', 0.0),
         ('alert t.25', 20, None, 'alert', 0.25), ('dusk 14', 14, None, 'dusk', 0.4), ('dusk 8', 8, None, None, 0.4),
         ('dim 5', 5, None, 'dim', 0.05), ('lowpower', 34, 'lowpower', 'lowpower', 0.4), ('off', 0, None, 'off', 0.4),
         ('charge', 100, 'charging', 'charge', 0.4), ('dusk mode', 18, None, 'dusk', 0.4),
         ('mix 42>dim .5', 42, None, 'MIX', 0.4)]
ims = []
for name, p, st, mode, t in cases:
    sz = sized(cam, d, p)
    if mode == 'MIX':
        lk = PH.look_mix(PH.phone_look(42, t), PH.phone_look(5, t, 'dim'), 0.5)
    else:
        lk = PH.phone_look(p, t, mode, center=(0, 0, 7))
    nt = mode in ('off',) or name.startswith('dusk')
    fr = {'cam': cam, 'items': (night if nt else base) + PH.battery_sun(cam, p, t, dir=d, size=sz, state=st), **lk}
    ims.append(guides(label(R().render(fr), name)))
sheet(ims, 'sheet_b_looks.png', cols=6)
