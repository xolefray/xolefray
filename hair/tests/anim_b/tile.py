import sys, subprocess, os
from PIL import Image, ImageDraw
out = sys.argv[1]; sc = float(sys.argv[2]); ts = sys.argv[3:]
ims = []
for t in ts:
    lab = t
    if ':' in t: lab, t = t.split(':')
    f = f'/home/user/xolefray/hair/tests/anim_b/_st_{t}.png'
    subprocess.run(['python3', '/home/user/xolefray/hair/tools/still.py', t, f], check=True, capture_output=True)
    im = Image.open(f).convert('RGB'); im = im.resize((int(im.width*sc), int(im.height*sc)))
    ImageDraw.Draw(im).rectangle((0,0,im.width,22), fill=(0,0,0)); ImageDraw.Draw(im).text((4,4), f'{lab} g={t}', fill=(255,255,0))
    ims.append(im)
cols = min(len(ims), 6)
rows = (len(ims)+cols-1)//cols
W = Image.new('RGB', (cols*ims[0].width, rows*ims[0].height), (20,20,20))
for i, im in enumerate(ims): W.paste(im, ((i%cols)*im.width, (i//cols)*im.height))
W.save(out); print(out, W.size)
