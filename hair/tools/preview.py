"""python3 tools/preview.py S04 [S05 ...|ALL] --step 0.25 --scale 0.5 --out sheet.png [--cols 6] [--nocap]"""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw
import timing, frame
ap = argparse.ArgumentParser()
ap.add_argument('shots', nargs='+'); ap.add_argument('--step', type=float, default=0.25)
ap.add_argument('--scale', type=float, default=0.5); ap.add_argument('--out', required=True)
ap.add_argument('--cols', type=int, default=6); ap.add_argument('--nocap', action='store_true')
a = ap.parse_args()
ids = timing.ORDER if a.shots == ['ALL'] else a.shots
times = []
for sid in ids:
    s, e = timing.CUT[sid]; t = s
    while t < e - 1e-6:
        times.append(t); t += a.step
    times.append(e - 1/30)
w, h = int(1080*a.scale), int(1920*a.scale)
tiles = []
for g in times:
    img, sid, t = frame.compose(g, captions=not a.nocap)
    img = img.resize((w, h))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 22], fill=(0, 0, 0)); d.text((4, 4), f'{sid} t={t:.2f} g={g:.2f}', fill=(255, 255, 0))
    tiles.append(img)
cols = min(a.cols, len(tiles)); rows = (len(tiles)+cols-1)//cols
sheet = Image.new('RGB', (cols*(w+4), rows*(h+4)), (30, 30, 30))
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols)*(w+4), (i//cols)*(h+4)))
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
sheet.save(a.out); print(a.out, len(tiles), 'frames')
