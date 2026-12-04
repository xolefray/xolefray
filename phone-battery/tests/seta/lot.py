import sys, time, os
ROOT = '/home/user/xolefray/phone-battery'
sys.path.insert(0, ROOT)
from engine import Renderer, project
import avatar as A, set_extra as X
from PIL import Image, ImageDraw
OUT = ROOT + '/tests/seta/'
W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (540, 960)
R = Renderer(W, H)
pose = {'pos': X.FLASH['neighbor_stand'], 'yaw': 0, 'face': 'smug', 'arm_l': (-20, 14), 'arm_r': (-20, 14), 'head_pitch': -6}
def face_px(cam, st, p):
    a = project(cam, A.head_center(st, p), W, H); b = project(cam, A.head_top(st, p), W, H)
    return round(a[0]), round(a[1]), round(abs(a[1] - b[1]) * 2)
def guides(im):
    d = ImageDraw.Draw(im); s = H / 1920
    for y, c in ((170, (80, 200, 255)), (470, (80, 200, 255)), (480, (255, 0, 255)), (700, (255, 0, 255)), (1540, (0, 255, 0))):
        d.line([(0, y * s), (W, y * s)], fill=c, width=1)
    return im
ims = []
cams = sys.argv[3].split(',') if len(sys.argv) > 3 else list(X.FLASH_CAMS)
ons = [float(v) for v in sys.argv[4].split(',')] if len(sys.argv) > 4 else [1.0]
for on in ons:
    for name in cams:
        cam = X.FLASH_CAMS[name]
        t0 = time.time(); items = X.flash_lot_items(0.3, on) + A.avatar_items('neighbor', pose); tb = time.time() - t0
        fr = {'cam': cam, 'items': items, **X.flash_look(center=X.FLASH['neighbor_stand'])}
        im = R.render(fr); t0 = time.time(); im = R.render(fr); dt = time.time() - t0
        print(name, on, len(items), 'items', f'build {tb:.2f}s warm render {dt:.2f}s', 'face', face_px(cam, 'neighbor', pose))
        tag = f'lot_{name}_{on:.1f}_{W}'
        im.save(OUT + tag + '.png'); ims.append((tag, guides(im.copy())))
if W == 540:
    n = len(ims); sheet = Image.new('RGB', (n * 545, 985), (20, 20, 24)); d = ImageDraw.Draw(sheet)
    for i, (tag, im) in enumerate(ims):
        sheet.paste(im, (i * 545, 25)); d.text((i * 545 + 5, 5), tag, fill=(255, 255, 255))
    sheet.save(OUT + 'sheet_lot.png')
