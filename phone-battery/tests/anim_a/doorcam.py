import sys, os
sys.path.insert(0, '/home/user/xolefray/phone-battery')
from engine import Renderer
from PIL import Image
import shots_a as S, set_phone as SP
R = Renderer(270, 480)
cams = eval(sys.argv[1])
ims = []
doors = [(-3.0, 0), (14.3, 0), (25.0, 1), (40.0, 0), (-23.0, 0)]
for cam in cams:
    items = S.town()
    for x, gar in doors:
        items.append({'kind': 'box', 'size': (6.2 if gar else 2.3, 5.4 if gar else 5.8, 0.1), 'pos': (x, (2.7 if gar else 3.4), -11.6), 'rot': (0, 0, 0), 'color': (255, 0, 255), 'bevel': False})
    fr = {'cam': cam, 'items': items, **SP.phone_look(40, 0)}
    ims.append(R.render(fr))
sh = Image.new('RGB', (270 * len(ims), 480))
for i, im in enumerate(ims): sh.paste(im, (270 * i, 0))
sh.save('/home/user/xolefray/phone-battery/tests/anim_a/doorcam.png')
