"""python3 tests/anim_a/strip.py out.png g1 g2 ... [--scale 0.25] [--nocap]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from PIL import Image, ImageDraw
import frame
a = sys.argv[1:]
sc = float(a[a.index('--scale') + 1]) if '--scale' in a else 0.25
cap = '--nocap' not in a
gs = [float(x) for x in a[1:] if not x.startswith('--') and x != str(sc)]
w, h = int(1080 * sc), int(1920 * sc)
sh = Image.new('RGB', (len(gs) * (w + 4), h), (30, 30, 30))
for i, g in enumerate(gs):
    im, sid, t = frame.compose(g, captions=cap)
    im = im.resize((w, h)); d = ImageDraw.Draw(im); d.text((4, 4), f'{sid} g={g:.3f}', fill=(255, 255, 0))
    sh.paste(im, (i * (w + 4), 0))
sh.save(a[0]); print(a[0])
