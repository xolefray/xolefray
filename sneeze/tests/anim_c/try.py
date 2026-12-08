"""scratch: python3 tests/anim_c/try.py out.png "CONST=expr; ..." g1 g2 ...  (renders frames with patched shots_c constants)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from PIL import Image, ImageDraw
import shots_c as C, frame, timing
out, patch = sys.argv[1], sys.argv[2]
if patch.strip():
    exec(patch, C.__dict__)
gs = [float(x) for x in sys.argv[3:]]
tiles = []
for g in gs:
    img, sid, t = frame.compose(g, captions=True)
    img = img.resize((270, 480)); d = ImageDraw.Draw(img); d.text((4, 4), f'{g:.2f}', fill=(255, 255, 0))
    for y in (250, 1080, 1105, 1330):
        d.line([(0, y / 4), (270, y / 4)], fill=(255, 0, 255))
    tiles.append(img)
sh = Image.new('RGB', (274 * len(tiles), 480), (30, 30, 30))
for i, im in enumerate(tiles):
    sh.paste(im, (i * 274, 0))
sh.save(out); print(out)
