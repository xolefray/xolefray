"""python3 tests/anim_b/strip.py out.png g1 g2 ... [--scale 0.3] -> composed frames side by side"""
import sys, os
sys.path.insert(0, '/home/user/xolefray/leg')
from PIL import Image, ImageDraw
import frame
args = sys.argv[1:]
sc = 0.3
if '--scale' in args:
    i = args.index('--scale'); sc = float(args[i + 1]); del args[i:i + 2]
out, gs = args[0], [float(a) for a in args[1:]]
w, h = int(1080 * sc), int(1920 * sc)
sheet = Image.new('RGB', (len(gs) * (w + 4), h), (30, 30, 30))
for i, g in enumerate(gs):
    img, sid, t = frame.compose(g)
    img = img.resize((w, h)); d = ImageDraw.Draw(img); d.text((4, 4), f'{sid} g={g:.2f}', fill=(255, 255, 0))
    for y in (1105, 1330):
        d.line([(0, y * sc), (20, y * sc)], fill=(255, 0, 255), width=2)
    sheet.paste(img, (i * (w + 4), 0))
sheet.save(out); print(out)
