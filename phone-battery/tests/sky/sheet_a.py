from common import *
cam = HOOK
d = PH.aim_dir(cam, 540, 320)
base = street()
night = street(night=True)
cases = [(100, None, 'day'), (77, None, 'day'), (42, None, 'day'), (21, None, 'day'), (20, None, None), (12, None, None),
         (5, None, None), (1, None, None), (0, None, None), (34, 'lowpower', 'lowpower'), (100, 'charging', 'charge'),
         (40, 'off', 'off'), (100, 'asleep', 'off')]
ims = []
for i, (p, st, mode) in enumerate(cases):
    t = 0.37
    sz = sized(cam, d, p)
    sun = PH.battery_sun(cam, p, t, dir=d, size=sz, state=st)
    lk = PH.phone_look(p, t, mode, center=(0, 0, 7))
    nt = (mode == 'off') or (mode is None and p == 0)
    fr = {'cam': cam, 'items': (night if nt else base) + sun, **lk}
    t0 = time.time(); im = R().render(fr); dt = time.time() - t0
    box = PH.sun_px(cam, d, sz, p)
    print(p, st, 'box cx,cy,w,h =', [round(v) for v in box], 'render %.2f' % dt)
    ims.append(guides(label(im, '%d%% %s' % (p, st or ''))))
sheet(ims, 'sheet_a_levels.png', cols=7)
