"""Scratch: render shots_d frames at global times.  python3 still_d.py out_prefix g1 g2 ... [--scale 0.5] [--nocap]"""
import sys, os, time
ROOT = '/home/user/xolefray/phone-battery'
sys.path.insert(0, ROOT)
import timing, frame, overlay
import shots_d
from PIL import Image

args = sys.argv[1:]
scale = 0.5
if '--scale' in args:
    i = args.index('--scale'); scale = float(args[i + 1]); del args[i:i + 2]
nocap = '--nocap' in args
args = [a for a in args if a != '--nocap']
out = args[0]
gs = [float(a) for a in args[1:]]
R = frame.renderer(1080, 1920)
ims = []
for g in gs:
    sid, t = timing.shot_at(g)
    fr = shots_d.SHOTS[sid](t, g)
    R.render(fr)
    t0 = time.time(); img = R.render(fr); dt = time.time() - t0
    if fr.get('overlay'):
        img = overlay.draw_overlays(img, fr['overlay'], g)
    c = frame.caption_at(g, sid)
    if c and not nocap:
        img = overlay.draw_caption(img, c[0], age=c[1])
    print(f'{sid} g={g:.3f} t={t:.2f} items={len(fr["items"])} warm={dt:.2f}s', fr.get('_dbg', ''))
    img = img.resize((int(1080 * scale), int(1920 * scale)))
    ims.append(img)
if len(ims) == 1:
    ims[0].save(out + '.png')
else:
    w, h = ims[0].size
    sheet = Image.new('RGB', (len(ims) * (w + 4), h), (30, 30, 30))
    for i, im in enumerate(ims):
        sheet.paste(im, (i * (w + 4), 0))
    sheet.save(out + '.png')
print(out + '.png')
