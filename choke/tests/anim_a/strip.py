"""python3 tests/anim_a/strip.py g0 n out.png  -> n consecutive frames (1/30 s) side by side at 0.25."""
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from PIL import Image
import frame
g0, n, out = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
ims = [frame.compose(g0 + i / 30.0, captions=False)[0].resize((270, 480)) for i in range(n)]
s = Image.new('RGB', (n * 274, 480), (30, 30, 30))
for i, im in enumerate(ims):
    s.paste(im, (i * 274, 0))
s.save(out)
