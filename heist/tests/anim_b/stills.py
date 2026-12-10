import sys, subprocess
from PIL import Image, ImageDraw
ts = [float(x) for x in sys.argv[2].split(',')]
out = sys.argv[1]; sc = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
ims = []
for t in ts:
    f = f'/home/user/xolefray/heist/tests/anim_b/st_{t:.3f}.png'
    subprocess.run(['python3', '/home/user/xolefray/heist/tools/still.py', str(t), f], check=True, capture_output=True)
    im = Image.open(f).convert('RGB'); im = im.resize((int(im.width * sc), int(im.height * sc)))
    d = ImageDraw.Draw(im); d.rectangle((0, 0, 200, 22), fill=(0, 0, 0)); d.text((4, 4), f'{"S04" if t < 24.633 else "S05"} g={t:.2f}', fill=(255, 255, 0))
    ims.append(im)
cols = int(sys.argv[4]) if len(sys.argv) > 4 else len(ims)
rows = (len(ims) + cols - 1) // cols
W, Hh = ims[0].size
S = Image.new('RGB', (W * cols, Hh * rows))
for i, im in enumerate(ims):
    S.paste(im, ((i % cols) * W, (i // cols) * Hh))
S.save(out); print(out)
