"""python3 tests/anim_b/tiles.py out.png scale t1 t2 ... -> one row of composed frames with labels."""
import sys, os
sys.path.insert(0, '/home/user/xolefray/choke')
import frame
from PIL import Image, ImageDraw
out, sc = sys.argv[1], float(sys.argv[2]); ts = [float(x) for x in sys.argv[3:]]
cols = min(len(ts), 6); rows = (len(ts) + cols - 1) // cols
W, H = int(1080 * sc), int(1920 * sc)
sheet = Image.new('RGB', (W * cols, (H + 22) * rows), (20, 20, 24))
for i, g in enumerate(ts):
    img, sid, t = frame.compose(g, captions=True)
    img = img.resize((W, H))
    x, y = (i % cols) * W, (i // cols) * (H + 22)
    sheet.paste(img, (x, y + 22))
    ImageDraw.Draw(sheet).text((x + 4, y + 4), f'{sid} t={t:.2f} g={g:.2f}', fill=(255, 255, 0))
sheet.save(out); print(out)
