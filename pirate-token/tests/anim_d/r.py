"""python3 r.py out.png g1 g2 ... [--s 0.5]  -> side-by-side half-scale composed frames + timings + _dbg."""
import sys, time; sys.path.insert(0, '/home/user/xolefray/pirate-token')
from engine import Renderer
from PIL import Image, ImageDraw
import timing, frame, overlay, shots
args = sys.argv[1:]
s = 0.5
if '--s' in args:
    i = args.index('--s'); s = float(args[i+1]); del args[i:i+2]
out = args[0]; gs = [float(a) for a in args[1:]]
R = Renderer(int(1080*s), int(1920*s))
ims = []
for g in gs:
    sid, t = timing.shot_at(g)
    fr = shots.SHOTS[sid](t, g)
    t0 = time.time(); im = R.render(fr); dt = time.time() - t0
    if fr.get('overlay'): im = frame.draw_all(im, fr['overlay'], g)
    c = frame.caption_at(g, sid)
    if c: im = overlay.draw_caption(im, c[0], age=c[1])
    d = ImageDraw.Draw(im); d.text((4, 4), f'{sid} g={g:.3f} t={t:.2f}', fill=(255, 255, 0))
    for y in (480, 700, 715, 1540, 1590): d.line([(0, y*s), (12, y*s)], fill=(0, 255, 255))
    ims.append(im)
    print(f'{sid} g={g:.3f} items={len(fr["items"])} {dt:.2f}s', fr.get('_dbg', ''))
w, h = ims[0].size
sh = Image.new('RGB', (w*len(ims) + 4*(len(ims)-1), h), (30, 30, 30))
for i, im in enumerate(ims): sh.paste(im, (i*(w+4), 0))
sh.save(out)
