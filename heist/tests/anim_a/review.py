import sys, os
sys.path.insert(0, '/home/user/xolefray/heist')
import frame
from timing import CUE
from PIL import Image, ImageDraw
OUT = '/home/user/xolefray/heist/tests/anim_a'
shots = [(0.0, 'S01 frame0 pad falls'), (2.2, 'S01 strut'), (CUE['fx_s01_kick'] + 0.1, 'S01 KICK'),
         (5.4, 'S02 smug'), (CUE['fx_s02_boing_peak'] + 0.03, 'S02 BOING'), (7.3, 'S02 glass'),
         (CUE['fx_s02_bonk_peak'] + 0.05, 'S02 BONK'), (CUE['fx_s02_bonk_peak'] + 0.5, 'S02 bump'),
         (CUE['fx_s02_alarm'] + 0.15, 'S02 alarm'), (11.25, 'S02 watch'), (CUE['fx_s03_ding'] + 0.5, 'S03 2 stars'),
         (13.95, 'S03 dumpster'), (15.3, 'S03 bush'), (CUE['fx_s03_crickets'] + 0.4, 'S03 crickets')]
tiles = []
for g, lab in shots:
    im, sid, t = frame.compose(g)
    im = im.resize((270, 480))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 270, 18), fill=(0, 0, 0))
    d.text((4, 3), f'{lab} g={g:.2f}', fill=(255, 255, 0))
    tiles.append(im)
cols = 7
W = Image.new('RGB', (270 * cols, 480 * ((len(tiles) + cols - 1) // cols)), (30, 30, 30))
for i, im in enumerate(tiles):
    W.paste(im, (270 * (i % cols), 480 * (i // cols)))
W.save(os.path.join(OUT, 'review.png'))
print('ok')
