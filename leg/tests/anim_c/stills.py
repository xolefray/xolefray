"""python3 tests/anim_c/stills.py out.png g1 g2 ... [--scale 0.4] : composed frames side by side."""
import sys, os, time
sys.path.insert(0, '/home/user/xolefray/leg')
import frame
from PIL import Image, ImageDraw
a = sys.argv[1:]
sc = 0.4
if '--scale' in a:
    i = a.index('--scale'); sc = float(a[i + 1]); del a[i:i + 2]
out, gs = a[0], [float(x) for x in a[1:]]
ims = []
for g in gs:
    t0 = time.time()
    im, sid, t = frame.compose(g)
    print(f'{g:.3f} {sid} {time.time()-t0:.2f}s')
    im = im.resize((int(1080 * sc), int(1920 * sc)))
    d = ImageDraw.Draw(im); d.text((6, 6), f'{sid} {g:.2f}', fill=(255, 0, 255))
    ims.append(im)
W = Image.new('RGB', (sum(i.width for i in ims) + 6 * len(ims), ims[0].height), 'white')
x = 0
for im in ims:
    W.paste(im, (x, 0)); x += im.width + 6
W.save(out)
