"""python3 tests/anim_a/review.py [--half] -> tests/anim_a/review.png (key cue stills, captions on)."""
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw
import frame
from timing import CUE
TIMES = [('S01 two-shot', 0.4), ('S01 choke', CUE['fx_s01_scratch'] + 0.15), ('S01 cutaway', CUE['w_spit'] + 0.45),
         ('S01 saliva', CUE['w_saliva']), ('S02 cough', CUE['fx_s02_grunt'] + 0.15),
         ('S02 tears', CUE['w_tears'] + 0.3), ('S02 mower', CUE['fx_s02_mower'] + 0.1),
         ('S03 scream', CUE['fx_s03_scream'] + 0.15), ('S03 flip', CUE['w_poisoned'] + 0.3),
         ('S03 busboys', CUE['w_busboys'] + 0.3), ('S03 crash', CUE['fx_s03_crash_peak'] + 0.05),
         ('S03 ego', CUE['fx_s03_pulse'] + 0.3)]
sc = 0.5 if '--half' in sys.argv else 0.25
w, h = int(1080 * sc), int(1920 * sc)
tiles = []
for name, g in TIMES:
    img, sid, t = frame.compose(g, captions=True)
    img = img.resize((w, h))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 18], fill=(0, 0, 0))
    d.text((4, 3), f'{name}  g={g:.2f}', fill=(255, 255, 0))
    tiles.append(img)
cols = 6
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new('RGB', (cols * (w + 4), rows * (h + 4)), (30, 30, 30))
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
out = os.path.join(ROOT, 'tests/anim_a', 'review_half.png' if '--half' in sys.argv else 'review.png')
sheet.save(out)
print(out)
