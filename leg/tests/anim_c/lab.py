"""pose lab: python3 tests/anim_c/lab.py out.png  (edit POSES)"""
import sys, math, os
sys.path.insert(0, '/home/user/xolefray/leg')
import numpy as np
from engine import Renderer
from PIL import Image
import toon as T
import shots_c as C
MB = 'milo_boxers'
R = Renderer(360, 640)
def orbit(tgt, dist, yaw, h, fov=40):
    a = math.radians(yaw)
    return {'pos': (tgt[0] + dist * math.sin(a), tgt[1] + h, tgt[2] + dist * math.cos(a)), 'target': tgt, 'fov': fov}
def look():
    return {'sky': {'top': (120, 170, 240), 'horizon': (220, 230, 240)}, 'light': {'dir': (0.4, -1, -0.5), 'ambient': 0.6, 'key': 0.5},
            'shadows': {'strength': 0.3, 'radius': 10, 'center': (0, 0, 0)}}
floor = {'kind': 'box', 'size': (30, 0.1, 30), 'color': (230, 226, 216), 'm': np.eye(4) @ np.diag([1,1,1,1]), 'pos': (0, -0.05, 0)}
floor = {'kind': 'box', 'size': (30, 0.1, 30), 'color': (230, 226, 216), 'pos': (0, -0.05, 0)}
exec(open(sys.argv[2]).read())   # defines POSES = [(name, pose, center)]
tiles = []
for name, p, c in POSES:
    it = T.avatar_items(MB, p) + [floor] + EXTRA.get(name, [])
    for yaw in (0, 60, 120, 200):
        tiles.append(R.render({'cam': orbit(c, 9, yaw, 2.0, 50), 'items': it, **look()}))
W = Image.new('RGB', (4 * 362, len(POSES) * 642), 'white')
for i, im in enumerate(tiles):
    W.paste(im, ((i % 4) * 362, (i // 4) * 642))
W.save(sys.argv[1])
