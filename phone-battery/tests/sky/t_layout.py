import sys, time
sys.path.insert(0, '/home/user/xolefray/phone-battery')
from engine import Renderer
from PIL import Image
import set_phone as PH
R = Renderer(540, 960)
ims = []
for lay in ('under', 'side', 'inside'):
    t0 = time.time()
    fr = PH.demo_frame(42, 0.9, layout=lay)
    t1 = time.time()
    im = R.render(fr)
    print(lay, 'build %.3f render %.3f' % (t1 - t0, time.time() - t1), [round(v) for v in PH.sun_px(fr['cam'], PH.aim_dir(fr['cam'],540,320), 1.0, 42, lay)])
    ims.append(im)
sh = Image.new('RGB', (540 * len(ims), 960))
for i, im in enumerate(ims): sh.paste(im, (540 * i, 0))
sh.save('/home/user/xolefray/phone-battery/tests/sky/t_layout.png')
