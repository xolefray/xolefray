import sys, subprocess
sys.path.insert(0, '/home/user/xolefray/hair')
import frame
from PIL import Image, ImageDraw, ImageFont
TS = [0.0, 0.25, 2.85, 4.50, 6.42, 8.0, 10.7, 11.35, 12.0, 13.4, 15.0, 16.7]
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
tiles = []
for g in TS:
    g = round(g * 30) / 30
    img, sid, t = frame.compose(g, captions=True)
    im = img.resize((270, 480))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 270, 28), fill=(0, 0, 0))
    d.text((6, 2), f'{sid} g={g:.2f}', font=f, fill=(255, 230, 80))
    tiles.append(im)
cols = 6
o = Image.new('RGB', (270 * cols, 480 * 2), (20, 20, 20))
for i, im in enumerate(tiles):
    o.paste(im, (270 * (i % cols), 480 * (i // cols)))
o.save('/home/user/xolefray/hair/tests/anim_a/review.png')
