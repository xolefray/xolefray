"""python3 stills.py g1 g2 ... -> half-scale composed stills side by side + DBG print. out: tests/anim_c/blk.png"""
import sys, time
sys.path.insert(0, '/home/user/xolefray/social-battery')
import frame, shots_c
from PIL import Image
args = sys.argv[1:]
out = '/home/user/xolefray/social-battery/tests/anim_c/blk.png'
if '--out' in args:
    i = args.index('--out'); out = args[i+1]; args = args[:i] + args[i+2:]
sc = 0.5
ims = []
for a in args:
    g = float(a)
    t0 = time.time(); img, sid, t = frame.compose(g); dt = time.time() - t0
    fr = shots_c.SHOTS[sid](t, g)
    print(f'g={g:.3f} {sid} t={t:.3f} items={len(fr["items"])} {dt:.2f}s', {k: v for k, v in shots_c.DBG.items()})
    shots_c.DBG.clear()
    ims.append(img.resize((int(1080*sc), int(1920*sc))))
W = sum(i.width for i in ims) + 6*len(ims)
sh = Image.new('RGB', (W, ims[0].height), (30,30,30))
x = 0
for im in ims:
    sh.paste(im, (x, 0)); x += im.width + 6
sh.save(out); print(out)
