"""Contact sheet: python3 tools/sheet.py out.png img1.png img2.png ... [--cols 4] [--scale 0.25] [--labels]"""
import argparse
import os

from PIL import Image, ImageDraw, ImageFont


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('images', nargs='+')
    ap.add_argument('--cols', type=int, default=4)
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--labels', action='store_true')
    ap.add_argument('--pad', type=int, default=12)
    ap.add_argument('--bg', default='#ffffff')
    a = ap.parse_args()

    ims = [Image.open(p).convert('RGB') for p in a.images]
    ims = [im.resize((max(1, int(im.width * a.scale)), max(1, int(im.height * a.scale))), Image.LANCZOS)
           for im in ims]
    label_h = 0
    if a.labels:
        try:
            font = ImageFont.truetype('DejaVuSans.ttf', 18)
        except OSError:
            font = ImageFont.load_default(18)
        label_h = 28
    cw = max(im.width for im in ims)
    ch = max(im.height for im in ims) + label_h
    cols = max(1, min(a.cols, len(ims)))
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cw + (cols + 1) * a.pad, rows * ch + (rows + 1) * a.pad), a.bg)
    d = ImageDraw.Draw(sheet)
    for i, (im, path) in enumerate(zip(ims, a.images)):
        r, c = divmod(i, cols)
        x = a.pad + c * (cw + a.pad)
        y = a.pad + r * (ch + a.pad)
        if a.labels:
            d.rectangle([x, y, x + cw - 1, y + label_h - 4], fill='#222222')
            d.text((x + 6, y + 4), os.path.splitext(os.path.basename(path))[0], fill='#ffffff', font=font)
        sheet.paste(im, (x + (cw - im.width) // 2, y + label_h))
    sheet.save(a.out)
    print(a.out, sheet.size)


if __name__ == '__main__':
    main()
