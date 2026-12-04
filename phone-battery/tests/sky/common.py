import sys, time
sys.path.insert(0, '/home/user/xolefray/phone-battery')
from engine import Renderer
from PIL import Image, ImageDraw, ImageFont
import set_phone as PH, set_town as T, world, avatar as A
OUT = '/home/user/xolefray/phone-battery/tests/sky/'
_R = {}
def R(w=540, h=960):
    if (w, h) not in _R: _R[(w, h)] = Renderer(w, h)
    return _R[(w, h)]
HOOK = {'pos': (4.5, 2.2, 20.0), 'target': (1.4, 7.8, -6.0), 'fov': 50}
def street(night=False, cast=(('milo', (3.4, 0.08, 2.0), -10, None), ('grandma', (-1.2, 0.08, 1.6), 18, None))):
    items = list(T.town_items(time='night' if night else 'day')) + list(world.town_sky(mansion=False))
    for st, pos, yaw, face in cast:
        p = {'pos': pos, 'yaw': yaw}
        if face: p['face'] = face
        items += A.avatar_items(st, p)
    return items
def sized(cam, d, pct=42, px=420):
    return px / PH.sun_px(cam, d, 1.0, pct)[2]
def label(im, txt):
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
    d.rectangle([0, 0, im.width, 26], fill=(20, 20, 20))
    d.text((6, 3), txt, font=f, fill=(255, 255, 255))
    return im
def guides(im):
    d = ImageDraw.Draw(im); s = im.height / 1920
    for y, c in ((170, (255, 0, 255)), (470, (255, 0, 255)), (480, (0, 255, 255)), (700, (0, 255, 255))):
        d.line([(0, y * s), (12, y * s)], fill=c, width=2); d.line([(im.width - 12, y * s), (im.width, y * s)], fill=c, width=2)
    return im
def sheet(ims, name, cols=None):
    cols = cols or len(ims)
    rows = (len(ims) + cols - 1) // cols
    w, h = ims[0].size
    sh = Image.new('RGB', (w * cols, h * rows), (30, 30, 30))
    for i, im in enumerate(ims): sh.paste(im, ((i % cols) * w, (i // cols) * h))
    sh.save(OUT + name); print('saved', name, sh.size)
