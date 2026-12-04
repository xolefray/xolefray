import sys, time
sys.path.insert(0, '/home/user/xolefray/phone-battery')
from engine import Renderer
import avatar as A, set_extra as X, set_phone as SP
R = Renderer(1080, 1920)
nb = {'pos': X.FLASH['neighbor_stand'], 'yaw': 0, 'face': 'smug', 'arm_l': (-20, 14), 'arm_r': (-20, 14)}
for name in ('medium', 'wide'):
    cam = X.FLASH_CAMS[name]
    base = X.flash_lot_items(0.3, 1.0) + A.avatar_items('neighbor', nb)
    for tag, items in (('full', base), ('noadd', [i for i in base if i.get('blend') != 'add']),
                       ('nobeam', [i for i in base if i.get('tex_key') != 'sx_beam']), ('nohalo', [i for i in base if i.get('tex_key') != 'sx_halo'])):
        fr = {'cam': cam, 'items': items, **X.flash_look()}
        R.render(fr); ts = []
        for _ in range(3):
            t0 = time.time(); R.render(fr); ts.append(time.time() - t0)
        print(name, tag, len(items), '%.2f' % min(ts))
