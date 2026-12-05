"""python3 tests/director/strip.py out.jpg scale cols g0 g1 step [g ...]  -> contact strip over a global-time range"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from PIL import Image, ImageDraw
import frame
out, scale, cols = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
g0, g1, step = (float(x) for x in sys.argv[4:7])
times = []
g = g0
while g < g1 - 1e-6:
    times.append(g); g += step
times += [float(x) for x in sys.argv[7:]]
w, h = int(1080 * scale), int(1920 * scale)
tiles = []
for g in times:
    img, sid, t = frame.compose(g)
    img = img.resize((w, h)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 14], fill=(0, 0, 0)); d.text((3, 2), f'{sid} g={g:.2f}', fill=(255, 255, 0))
    tiles.append(img)
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new('RGB', (cols * w, rows * h), (30, 30, 30))
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols) * w, (i // cols) * h))
sheet.save(out, quality=82); print(out, len(tiles))
