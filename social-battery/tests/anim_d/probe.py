"""python3 probe.py out.png g1 g2 ... [--scale 0.5]  -> composed frames side by side + dbg print"""
import sys, time, os
ROOT = "/home/user/xolefray/social-battery"
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw
import timing, frame, shots_d
args = sys.argv[1:]
sc = 0.5
if '--scale' in args:
    i = args.index('--scale'); sc = float(args[i+1]); del args[i:i+2]
out = args[0]; gs = [float(a) if a[0].isdigit() else timing.CUE[a.split('+')[0]] + (float(a.split('+')[1]) if '+' in a else 0) for a in args[1:]]
tiles = []
for g in gs:
    sid, t = timing.shot_at(g)
    fr = shots_d.SHOTS[sid](t, g)
    t0 = time.time()
    img, sid, t = frame.compose(g)
    dt = time.time() - t0
    print(f'g={g:.3f} {sid} t={t:.2f} items={len(fr["items"])} {dt:.2f}s', fr.get('_dbg'))
    im = img.resize((int(1080*sc), int(1920*sc)))
    d = ImageDraw.Draw(im); d.text((4, 4), f'{sid} g={g:.2f}', fill=(255, 255, 0))
    tiles.append(im)
W = sum(i.width + 4 for i in tiles)
S = Image.new('RGB', (W, tiles[0].height), (30, 30, 30))
x = 0
for im in tiles:
    S.paste(im, (x, 0)); x += im.width + 4
S.save(out); print(out)
