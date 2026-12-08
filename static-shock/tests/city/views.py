"""python3 tests/city/views.py [W H] [cam ...] -> tests/city/views.png (+ v_<cam>_<time>.png)"""
import sys, os, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from engine import Renderer, project
from world import look
from PIL import Image, ImageDraw
import set_city as C
import props_ss as PS
try:
    import toon as A
except ImportError:
    import avatar as A

args = sys.argv[1:]
W, H = 540, 960
if len(args) >= 2 and args[0].isdigit():
    W, H = int(args[0]), int(args[1]); args = args[2:]
R = Renderer(W, H)
L = C.CITY


def figures(cam):
    it = []
    if cam in ('door_close', 'door_medium'):
        p = {'pos': L['door_stand'], 'yaw': L['yaw']['door_stand'], 'arm_r': (55, -15)}
        it += A.avatar_items('milo', p)
    if cam in ('pole', 'street_wide', 'aerial'):
        p = {'pos': L['pole_stand'], 'yaw': 90, 'arm_r': (80, -40), 'arm_l': (80, -40)}
        it += A.avatar_items('milo', p)
    if cam == 'hedge':
        it += A.avatar_items('milo', {'pos': L['pole_stand'], 'yaw': 60})
    if cam in ('van', 'van_wide'):
        it += A.avatar_items('milo', {'pos': L['van_milo'], 'yaw': L['yaw']['van_milo'], 'arm_l': (170, 10), 'arm_r': (170, 10)})
        it += PS.prop('van', pos=L['van_stop'], rot=(180, 0, 0))
        for i, sp in enumerate(L['swat']):
            it += A.avatar_items('stu%d' % (i + 1) if False else 'milo', {'pos': sp, 'yaw': -90})
    if cam == 'home':
        it += A.avatar_items('milo', {'pos': L['home'], 'yaw': 0})
    return it


jobs = []
for cam in C.CAMS:
    jobs.append((cam, 'day'))
for cam in ('door_close', 'street_wide', 'skyline_night'):
    jobs += [(cam, 'night'), (cam, 'blackout')]
if args:
    jobs = [j for j in jobs if j[0] in args or f'{j[0]}:{j[1]}' in args]
ims = []
for cam, tm in jobs:
    items = list(C.city_items(tm)) + figures(cam)
    c = C.CAMS[cam]
    lk = look(C.CITY_LOOK[tm], center=c['target'], radius=40)
    t0 = time.time(); im = R.render({'cam': c, 'items': items, **lk}); dt = time.time() - t0
    t0 = time.time(); im = R.render({'cam': c, 'items': items, **lk}); dt2 = time.time() - t0
    d = ImageDraw.Draw(im)
    s = H / 1920
    d.rectangle([0, 1105 * s, W, 1330 * s], outline=(255, 0, 255), width=2)
    d.text((10, 10), f'{cam} {tm}', fill=(255, 255, 0))
    im.save(f'{ROOT}/tests/city/v_{cam}_{tm}.png')
    ims.append(im)
    print(cam, tm, len(items), f'{dt:.2f}s first {dt2:.2f}s warm')
    if cam == 'door_close':
        for k in ('doorknob', 'door_stand'):
            print('  ', k, [round(v) for v in project(c, L[k], W, H)[:2]])
        hc = A.head_center('milo', {'pos': L['door_stand'], 'yaw': L['yaw']['door_stand']})
        print('   head', [round(v) for v in project(c, hc, W, H)[:2]])
n = len(ims)
cols = min(6, n)
rows = (n + cols - 1) // cols
tw, th = 270, 480
sheet = Image.new('RGB', (tw * cols, th * rows))
for i, im in enumerate(ims):
    sheet.paste(im.resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
sheet.save(f'{ROOT}/tests/city/views.png')
