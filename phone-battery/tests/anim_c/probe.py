"""python3 probe.py out.png expr [expr ...]   expr = global seconds or CUE id or 'cue+0.2'. Renders composed frames
(half scale tiles), prints shots_c.DBG + render time per frame."""
import sys, os, time
ROOT = '/home/user/xolefray/phone-battery'
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw
import timing, frame, shots_c


def ev(e):
    for op in ('+', '-'):
        if op in e[1:]:
            a, b = e.rsplit(op, 1)
            if a in timing.CUE or a in timing.CUT:
                base = timing.CUE[a] if a in timing.CUE else timing.CUT[a][0]
                return base + float(b) if op == '+' else base - float(b)
    if e in timing.CUE:
        return timing.CUE[e]
    if e in timing.CUT:
        return timing.CUT[e][0]
    return float(e)


out = sys.argv[1]
scale = 0.5
tiles = []
for e in sys.argv[2:]:
    g = ev(e)
    shots_c.DBG.clear()
    t0 = time.time()
    img, sid, t = frame.compose(g)
    dt = time.time() - t0
    print(f'{e:>18s} g={g:.3f} {sid} t={t:.2f} {dt:.2f}s', dict(shots_c.DBG))
    im = img.resize((int(1080 * scale), int(1920 * scale)))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, im.width, 20], fill=(0, 0, 0)); d.text((4, 4), f'{e} g={g:.2f}', fill=(255, 255, 0))
    tiles.append(im)
cols = min(len(tiles), 5)
rows = (len(tiles) + cols - 1) // cols
w, h = tiles[0].size
sheet = Image.new('RGB', (cols * (w + 4), rows * (h + 4)), (30, 30, 30))
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
sheet.save(out)
print(out)
