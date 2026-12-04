import sys, os, importlib.util, pickle
ROOT = "/home/user/xolefray/social-battery"
sys.path.insert(0, ROOT)
D = ROOT + '/tests/overlay/'
from PIL import Image, ImageDraw, ImageFont

def load_overlay():
    src = os.environ.get('OVL', D + 'overlay_wip.py')
    spec = importlib.util.spec_from_file_location('overlay', src)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    sys.modules['overlay'] = m
    return m

def bg(name, w=540):
    return Image.open(D + 'bg_%s_%d.png' % (name, w)).convert('RGB')

def meta(name):
    with open(D + 'bg_%s.pkl' % name, 'rb') as f:
        return pickle.load(f)

_lf = None
def label(im, text, xy=(6, 4), size=18):
    global _lf
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size)
    d = ImageDraw.Draw(im)
    x, y = xy
    bb = d.textbbox((x, y), text, font=f)
    d.rectangle([bb[0] - 3, bb[1] - 2, bb[2] + 3, bb[3] + 2], fill=(0, 0, 0))
    d.text((x, y), text, font=f, fill=(255, 255, 0))
    return im

def grid(ims, cols, pad=6, bgc=(24, 24, 28)):
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    sh = Image.new('RGB', (cols * w + (cols + 1) * pad, rows * h + (rows + 1) * pad), bgc)
    for i, im in enumerate(ims):
        sh.paste(im, (pad + (i % cols) * (w + pad), pad + (i // cols) * (h + pad)))
    return sh
