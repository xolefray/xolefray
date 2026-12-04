import sys, os
from PIL import Image, ImageDraw, ImageFont
OUT = '/home/user/xolefray/phone-battery/tests/props2'
NAMES = ['grocery_bag', 'flashlight', 'coffee_pot', 'mug', 'cake', 'telescope', 'picnic_table', 'puddle', 'cable']
CELL = 360
LABEL = 30
COLS = 3
rows = (len(NAMES) + COLS - 1) // COLS
sheet = Image.new('RGB', (COLS * CELL, rows * (CELL + LABEL)), (20, 20, 24))
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
except Exception:
    font = ImageFont.load_default()
d = ImageDraw.Draw(sheet)
for i, n in enumerate(NAMES):
    r, c = divmod(i, COLS)
    x, y = c * CELL, r * (CELL + LABEL)
    d.rectangle((x, y, x + CELL, y + LABEL), fill=(20, 20, 24))
    d.text((x + 8, y + 4), n, fill=(255, 230, 120), font=font)
    im = Image.open(os.path.join(OUT, 'still_%s.png' % n)).convert('RGB').resize((CELL, CELL), Image.LANCZOS)
    sheet.paste(im, (x, y + LABEL))
sheet.save(os.path.join(OUT, 'catalog.png'))
print('saved', sheet.size)
