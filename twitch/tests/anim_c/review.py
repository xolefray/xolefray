import sys, os, subprocess
from PIL import Image, ImageDraw
sys.path.insert(0, '/home/user/xolefray/twitch')
import frame
from timing import CUE
picks = [('S06 map', CUE['fx_s06_map'] + 0.9), ('S06 Toronto', CUE['w_toronto'] + 0.1), ('S06 glug', CUE['fx_s06_glug'] + 0.1),
         ('S06 gulp', CUE['fx_s06_gulp'] - 0.03), ('S06 flat', CUE['w_dead']), ('S07 goons', CUE['w_forty'] + 0.4),
         ('S07 confess', CUE['w_confess'] + 0.3), ('S08 door peak', CUE['fx_s08_door_peak'] + 0.07),
         ('S08 roses', CUE['w_roses'] + 0.1), ('S08 tw_15', CUE['tw_15']), ('S08 grin', CUE['fx_s08_sax'] + 0.15),
         ('S08 FREEZE', CUE['freeze'])]
sc = float(sys.argv[2]) if len(sys.argv) > 2 else 0.25
tiles = []
for name, g in picks:
    img, sid, t = frame.compose(g, captions=True)
    img = img.resize((int(1080 * sc), int(1920 * sc)))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, img.width, 18), fill=(0, 0, 0))
    d.text((4, 3), f'{name} g={g:.2f}', fill=(255, 255, 0))
    tiles.append(img)
cols = 6
W, H = tiles[0].size
out = Image.new('RGB', (W * cols, H * ((len(tiles) + cols - 1) // cols)), (20, 20, 20))
for i, im in enumerate(tiles):
    out.paste(im, ((i % cols) * W, (i // cols) * H))
out.save(sys.argv[1])
print(sys.argv[1])
