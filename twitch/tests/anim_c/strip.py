import sys
from PIL import Image
sys.path.insert(0, '/home/user/xolefray/twitch')
import frame
g0, n, out = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
ims = []
for i in range(n):
    img, sid, t = frame.compose(g0 + i / 30, captions=False)
    ims.append(img.resize((270, 480)))
o = Image.new('RGB', (270 * n, 480))
for i, im in enumerate(ims):
    o.paste(im, (270 * i, 0))
o.save(out)
