from common import *
cam = HOOK
d = PH.aim_dir(cam, 540, 320)
base = street()
lk = PH.phone_look(61, 0.3, center=(0, 0, 2))
ims = []
for name, kw in (('clock', {'text': '4:20'}), ('wifi', {'bars': 3}), ('wifi', {'bars': 1.5}), ('signal', {'bars': 4}),
                 ('signal', {'bars': 2}), ('plane', {}), ('bolt', {}), ('rotate', {}), ('lock', {})):
    it = PH.status_icon(cam, name, 0.3, at=(540, 320), **kw)
    if name == 'plane':
        it += PH.battery_sun(cam, 77, 0.3, dir=PH.aim_dir(cam, 330, 320), size=0.75)
        it = PH.status_icon(cam, name, 0.3, at=(800, 330), size=0.8) + PH.battery_sun(cam, 77, 0.3, dir=PH.aim_dir(cam, 380, 320), size=sized(cam, d, 77, 380))
    im = R().render({'cam': cam, 'items': base + it, **lk})
    ims.append(guides(label(im, '%s %s' % (name, kw))))
# telescope: fov 12 from the street looking up; thin veils in front
scope = {'pos': (3.0, 1.6, 9.0), 'target': (0.0, 110.0, -110.0), 'fov': 12}
for name, kw in (('clock', {'text': '4:20'}), ('wifi', {'bars': 2.5}), ('signal', {'bars': 3})):
    dd = PH.aim_dir(scope, 540, 900)
    it = PH.status_icon(scope, name, 0.5, at=(540, 900), size=0.3, **kw) + PH.veil_items(scope, dd, 0.5, n=5, seed=3)
    im = R().render({'cam': scope, 'items': street(cast=()) + it, **lk})
    print(name, 'glyph h px ~', round(0.3 * 300 * PH._fpx(scope) / PH._fpx(HOOK) * 1.0))
    ims.append(label(im, 'scope fov12 ' + name))
# telescope past the battery edge
dd = PH.aim_dir(scope, 120, 1500)
it = PH.battery_sun(scope, 12, 0.5, dir=dd, size=0.45) + PH.veil_items(scope, PH.aim_dir(scope, 540, 900), 0.5, n=4, seed=5)
ims.append(label(R().render({'cam': scope, 'items': street(cast=()) + it, **lk}), 'scope: battery edge'))
sheet(ims, 'sheet_d_icons.png', cols=7)
