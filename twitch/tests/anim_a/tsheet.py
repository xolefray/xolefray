"""python3 tests/anim_a/tsheet.py out.png scale cols g1 g2 ... (labels 'name@g' allowed)"""
import sys, os
sys.path.insert(0, '/home/user/xolefray/twitch')
from PIL import Image, ImageDraw
import frame
out, scale, cols = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
items = sys.argv[4:]
w, h = int(1080 * scale), int(1920 * scale)
tiles = []
for it in items:
    lab, g = (it.split('@') if '@' in it else ('', it))
    g = float(g)
    img, sid, t = frame.compose(g, captions=True)
    img = img.resize((w, h))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 22], fill=(0, 0, 0)); d.text((4, 4), f'{sid} {lab} g={g:.3f}', fill=(255, 255, 0))
    tiles.append(img)
cols = min(cols, len(tiles)); rows = (len(tiles) + cols - 1) // cols
sheet = Image.new('RGB', (cols * (w + 4), rows * (h + 4)), (30, 30, 30))
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
sheet.save(out); print(out, len(tiles))
