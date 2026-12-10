"""sheet.py - one small contact sheet of a frame folder + numbers per tile (look-dev / QA).

    python3 tools/sheet.py out/frames/demo out/lookdev/demo_sheet.png [--n 12] [--cols 6] [--w 240]
Prints per tile: frame, mean luma, p99 luma, % near-black (<12), % clipped (>250). Picks n frames evenly.
"""
import argparse
import glob
import os
import numpy as np
from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('dst')
    ap.add_argument('--n', type=int, default=12)
    ap.add_argument('--cols', type=int, default=6)
    ap.add_argument('--w', type=int, default=240)
    a = ap.parse_args()
    files = sorted(f for f in glob.glob(os.path.join(a.src, '[0-9]*.png')) if not f.endswith('.tmp.png'))
    if not files:
        raise SystemExit('no frames in ' + a.src)
    idx = np.unique(np.linspace(0, len(files) - 1, min(a.n, len(files))).round().astype(int))
    pick = [files[i] for i in idx]
    w = a.w
    im0 = Image.open(pick[0])
    h = int(w * im0.height / im0.width)
    cols = min(a.cols, len(pick))
    rows = (len(pick) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (w + 4) + 4, rows * (h + 18) + 4), (16, 16, 18))
    d = ImageDraw.Draw(sheet)
    print('frame  mean   p99  black%  clip%')
    for i, f in enumerate(pick):
        im = Image.open(f).convert('RGB')
        g = np.asarray(im.convert('L'), np.float32)
        fr = os.path.splitext(os.path.basename(f))[0]
        print('%s  %5.1f  %4.0f  %5.1f  %5.2f' % (fr, g.mean(), np.percentile(g, 99), (g < 12).mean() * 100,
                                                (g > 250).mean() * 100))
        x, y = 4 + (i % cols) * (w + 4), 4 + (i // cols) * (h + 18)
        sheet.paste(im.resize((w, h), Image.LANCZOS), (x, y))
        d.text((x + 2, y + h + 2), fr, fill=(220, 220, 220))
    os.makedirs(os.path.dirname(os.path.abspath(a.dst)), exist_ok=True)
    sheet.save(a.dst)
    print('sheet ->', a.dst, '(%d tiles)' % len(pick))


if __name__ == '__main__':
    main()
