"""variants: python3 tests/anim_c/var.py out.png g 'NAME=val;NAME=val' 'NAME=val' ..."""
import sys
sys.path.insert(0, '/home/user/xolefray/leg')
import numpy as np
from PIL import Image
import frame, shots_c as C
out, g = sys.argv[1], float(sys.argv[2])
ims = []
for spec in sys.argv[3:]:
    saved = {}
    for kv in filter(None, spec.split(';')):
        k, v = kv.split('=', 1)
        saved[k] = getattr(C, k)
        setattr(C, k, eval(v, vars(C)))
    im, sid, t = frame.compose(g)
    fr = C.SHOTS[sid](t, g)
    print(spec, fr.get('_dbg'))
    ims.append(im.resize((432, 768)))
    for k, v in saved.items():
        setattr(C, k, v)
W = Image.new('RGB', (438 * len(ims), 768), 'white')
for i, im in enumerate(ims):
    W.paste(im, (i * 438, 0))
W.save(out)
