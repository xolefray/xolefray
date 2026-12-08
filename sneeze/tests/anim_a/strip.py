"""strip of frames: python3 strip.py out.png g0 g1 ... [--scale 0.5]"""
import sys, os
sys.path.insert(0, '/home/user/xolefray/sneeze')
from PIL import Image
import frame
args = sys.argv[1:]; sc = 0.5
if '--scale' in args:
    i = args.index('--scale'); sc = float(args[i + 1]); del args[i:i + 2]
out = args[0]; gs = [float(a) for a in args[1:]]
ims = []
for g in gs:
    im, sid, t = frame.compose(g, captions=True)
    ims.append(im.resize((int(1080 * sc), int(1920 * sc))))
W = sum(i.width for i in ims); sh = Image.new('RGB', (W, ims[0].height))
x = 0
for im in ims:
    sh.paste(im, (x, 0)); x += im.width
sh.save(out); print(out)
