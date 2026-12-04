import sys, glob
from PIL import Image, ImageDraw
pre, out = sys.argv[1], sys.argv[2]
fs = sorted(glob.glob(f'/home/user/xolefray/phone-battery/tests/anim_e/{pre}_*.png'), key=lambda f: float(f.split('_')[-1][:-4]))
ims = [Image.open(f) for f in fs]
w, h = ims[0].size; cols = min(len(ims), int(sys.argv[3]) if len(sys.argv) > 3 else 6); rows = (len(ims) + cols - 1) // cols
sh = Image.new('RGB', (cols * (w + 4), rows * (h + 4)), (30, 30, 30))
for i, (f, im) in enumerate(zip(fs, ims)):
    im = im.resize((w, h)); d = ImageDraw.Draw(im); d.text((4, 4), f.split('_')[-1][:-4], fill=(255, 255, 0))
    sh.paste(im, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
sh.save(out); print(out)
