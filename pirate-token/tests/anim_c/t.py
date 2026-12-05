"""quick stills: python3 t.py name g1 g2 ... [--s 0.5] -> tests/anim_c/<name>.png (sheet) + dbg prints"""
import sys, os, time
ROOT = '/home/user/xolefray/pirate-token'
sys.path.insert(0, ROOT)
import importlib
from PIL import Image, ImageDraw
import timing, frame, shots_c, overlay
args = sys.argv[1:]
sc = 0.5
if '--s' in args:
    i = args.index('--s'); sc = float(args[i + 1]); del args[i:i + 2]
import re
def pg(a):
    if a[0].isdigit(): return float(a)
    m = re.match(r'([a-z0-9_]+)([+-][0-9.]+)?$', a)
    return timing.CUE[m.group(1)] + (float(m.group(2)) if m.group(2) else 0.0)
name = args[0]; gs = [pg(a) for a in args[1:]]
R = frame.renderer(1080, 1920)
tiles = []
for g in gs:
    sid, t = timing.shot_at(g)
    fr = shots_c.SHOTS[sid](t, g)
    t0 = time.time(); img = R.render(fr); dt = time.time() - t0
    img = frame.draw_all(img, fr.get('overlay') or [], g)
    c = frame.caption_at(g, sid)
    if c: img = overlay.draw_caption(img, c[0], age=c[1])
    print(f'{sid} g={g:.3f} t={t:.3f} items={len(fr["items"])} {dt:.2f}s', fr.get('_dbg'))
    img = img.resize((int(1080 * sc), int(1920 * sc)))
    d = ImageDraw.Draw(img); d.rectangle([0, 0, img.width, 18], fill=(0, 0, 0)); d.text((3, 3), f'{sid} g={g:.3f}', fill=(255, 255, 0))
    for y in (715, 1540, 480, 700):
        d.line([(0, y * sc), (8, y * sc)], fill=(0, 255, 255))
    tiles.append(img)
W = tiles[0].width
sheet = Image.new('RGB', (len(tiles) * (W + 4), tiles[0].height), (30, 30, 30))
for i, im in enumerate(tiles):
    sheet.paste(im, (i * (W + 4), 0))
sheet.save(f'{ROOT}/tests/anim_c/{name}.png'); print('saved', name)
