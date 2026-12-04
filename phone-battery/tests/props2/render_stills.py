import sys
sys.path.insert(0, '/home/user/xolefray/phone-battery')
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer
import world, props2

OUT = '/home/user/xolefray/phone-battery/tests/props2'
W = H = 540
R = Renderer(w=W, h=H)

# name: (kw, prop yaw, target, camera distance)
SPEC = {
    'grocery_bag': ({'spill': 0.0}, 20, (0, 1.05, 0), 7.2),
    'flashlight': ({'on': True}, 30, (0, 0.0, 0), 5.0),
    'coffee_pot': ({'fill': 0.7}, 20, (0.6, -0.05, 0), 6.5),
    'mug': ({'fill': 0.7}, 20, (0, 0.45, 0), 5.0),

    'cake': ({'lit': True}, 15, (0, 0.8, 0), 7.5),
    'telescope': ({'pitch': 55}, 20, (0, 3.1, 0), 18.0),
    'picnic_table': ({}, 0, (0, 1.2, 0), 17.0),
    'puddle': ({}, 0, (0, 0, 0), 6.5),
    'cable': ({}, 20, (0, 1.6, -0.9), 7.0),
}


def still(name, prop_items, target, dist, path, yaw_cam=35, pitch_cam=18):
    ty = target
    dirv = np.array([np.sin(np.radians(yaw_cam)) * np.cos(np.radians(pitch_cam)),
                     np.sin(np.radians(pitch_cam)),
                     np.cos(np.radians(yaw_cam)) * np.cos(np.radians(pitch_cam))])
    cam_pos = tuple(np.array(ty) + dirv * dist)
    floor = {'kind': 'box', 'size': (60, 0.2, 60), 'pos': (0, -0.1, 0), 'color': (222, 216, 204)}
    items = list(prop_items) + [floor]
    fr = {'cam': {'pos': cam_pos, 'target': ty, 'fov': 30}, 'items': items,
          **world.look('day', center=ty)}
    R.render(fr).save(path)


if __name__ == '__main__':
    only = sys.argv[1:] or list(SPEC)
    for n in only:
        kw, yaw, tgt, dist = SPEC[n]
        lift = (0, 1.6, 0) if n == 'cable' else (0, 0, 0)
        items = props2.prop2(n, pos=lift, rot=(yaw, 0, 0), **kw)
        if n == 'puddle':
            items = props2.prop2(n, pos=(0, 0, 0), rot=(yaw, 0, 0))
        pitch = 34 if n == 'mug' else 18
        still(n, items, tgt, dist, os.path.join(OUT, 'still_%s.png' % n), pitch_cam=pitch)
        print('ok', n, len(items))
