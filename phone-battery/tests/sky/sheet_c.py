from common import *
cam = HOOK
d = PH.aim_dir(cam, 540, 320)
base = street()
ims = []
from PIL import Image
for name, pct, prev, steps in (('42->41', 41, 42, (-0.05, 0.04, 0.10, 0.16, 0.24, 0.45)),
                               ('100->12', 12, 100, (0.0, 0.08, 0.15, 0.22, 0.32, 0.6)),
                               ('5 flash', 5, None, (0.0, 0.05, 0.10, 0.15, 0.20, 0.25))):
    for s in steps:
        t = 1.0 + s
        sun = PH.battery_sun(cam, pct, t, dir=d, size=sized(cam, d, pct), prev=prev, since=s if prev else None,
                             sweat=1.0 if name == '5 flash' else 0.0, face='nervous' if name == '5 flash' else None)
        lk = PH.phone_look(pct if s > 0.3 or not prev else prev, t, None, center=(0, 0, 2))
        im = R().render({'cam': cam, 'items': base + sun, **lk})
        box = PH.sun_px(cam, d, sized(cam, d, pct), pct)
        im = im.crop((0, 40, 540, 300))   # sky strip close-up
        ims.append(label(im, '%s since %.2f' % (name, s)))
sheet(ims, 'sheet_c_tick.png', cols=6)
