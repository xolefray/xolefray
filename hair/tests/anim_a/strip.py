"""Consecutive-frame strips: python3 strip.py out.png g0 [g0 ...]  (6 frames each, 1/30 s apart)."""
import sys, os
sys.path.insert(0, '/home/user/xolefray/hair')
import frame
from PIL import Image
out = sys.argv[1]
rows = []
for g0 in map(float, sys.argv[2:]):
    ims = [frame.compose(round((g0 + i / 30) * 30) / 30, captions=False)[0].resize((216, 384)) for i in range(6)]
    r = Image.new('RGB', (216 * 6, 384))
    for i, im in enumerate(ims):
        r.paste(im, (216 * i, 0))
    rows.append(r)
o = Image.new('RGB', (216 * 6, 384 * len(rows)))
for j, r in enumerate(rows):
    o.paste(r, (0, 384 * j))
o.save(out)
