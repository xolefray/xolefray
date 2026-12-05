"""python3 probe.py out.png g1 g2 ... [--scale 0.5] [--cue name+off ...]
Renders composed frames (overlays + captions), prints item count / warm time / face measure, pastes a sheet."""
import sys, os, time
ROOT = '/home/user/xolefray/pirate-token'
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw
import frame, timing, shots_b as SB
args = sys.argv[1:]
out = args.pop(0)
scale = 0.5
if '--scale' in args:
    i = args.index('--scale'); scale = float(args[i + 1]); del args[i:i + 2]
times = []
for a in args:
    if a[0].isalpha():
        if '+' in a:
            n, o = a.split('+'); times.append(timing.CUE[n] + float(o))
        elif '-' in a[1:] and a.rsplit('-', 1)[1].replace('.', '').isdigit():
            n, o = a.rsplit('-', 1); times.append(timing.CUE[n] - float(o))
        else:
            times.append(timing.CUE[a])
    else:
        times.append(float(a))
tiles = []
for g in times:
    sid, t = timing.shot_at(g)
    fr = SB.SHOTS[sid](t, g)
    R = frame.renderer(1080, 1920)
    R.render(fr)
    t0 = time.time(); R.render(fr); dt = time.time() - t0
    img, _, _ = frame.compose(g)
    d = fr.get('_dbg') or {}
    info = ''
    if d.get('pose'):
        info = 'face(x,y,h)=%s' % (SB.face_info(fr['cam'], d['style'], d['pose']),)
    print(f'g={g:.3f} {sid} t={t:.2f} items={len(fr["items"])} warm={dt:.2f}s {info}')
    w, h = int(1080 * scale), int(1920 * scale)
    im = img.resize((w, h))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, w, 18], fill=(0, 0, 0)); dr.text((4, 3), f'{sid} g={g:.2f}', fill=(255, 255, 0))
    for y in (480, 700, 715, 1540):
        dr.line([0, y * scale, w, y * scale], fill=(255, 0, 255) if y in (480, 700) else (0, 255, 255))
    tiles.append(im)
cols = min(len(tiles), 6)
rows = (len(tiles) + cols - 1) // cols
sh = Image.new('RGB', (cols * (w + 4), rows * (h + 4)), (30, 30, 30))
for i, im in enumerate(tiles):
    sh.paste(im, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
sh.save(out); print(out)
