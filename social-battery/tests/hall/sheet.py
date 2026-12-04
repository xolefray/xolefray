import sys
from PIL import Image, ImageDraw, ImageFont
ROOT = "/home/user/xolefray/social-battery"
names = ['carry_front','locker_medium','corner_ots','floor_low','box_side','door_low','ambush_medium','crowd_wide','ambush_wide']
out = sys.argv[1] if len(sys.argv) > 1 else f'{ROOT}/tests/hall/sheet_tmp.png'
sc = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
ims = [Image.open(f'{ROOT}/tests/hall/v_{n}.png') for n in names]
w, h = int(ims[0].width*sc), int(ims[0].height*sc)
cols = 5 if len(ims) > 4 else len(ims)
rows = (len(ims)+cols-1)//cols
S = Image.new('RGB', (cols*(w+6)+6, rows*(h+30)+6), (24,24,28))
d = ImageDraw.Draw(S)
try: f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
except Exception: f = None
for i,(n,im) in enumerate(zip(names, ims)):
    x = 6 + (i%cols)*(w+6); y = 6 + (i//cols)*(h+30)
    S.paste(im.resize((w,h)), (x, y+24)); d.text((x+2, y+2), n, fill=(255,255,255), font=f)
S.save(out); print(out, S.size)
