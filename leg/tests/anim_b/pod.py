import sys, json, numpy as np; sys.path.insert(0, '/home/user/xolefray/leg')
from engine import Renderer
from PIL import Image
import shots_b as B, toon
R = Renderer(270, 480)
g = 35.4
q = B._s06c_pose(g, 1.0); q['knee_r_brows'] = 'angry'
kp = np.array(toon.knee_point(B.MB, q, 'r')); bd = np.array(B.add(B.S06C_EASEL, (0, 3.1, 0)))
print('knee', kp, 'board', bd)
items = B.clean_court(B.CT.court_items(g, easel=False)) + B._easel_moved() + B.hero(B.mb(q))
ims = []
for dist, side, up, fov, kxy, turn in json.loads(sys.argv[1]):
    q['knee_r_turn'] = turn
    items = B.clean_court(B.CT.court_items(g, easel=False)) + B._easel_moved() + B.hero(B.mb(q))
    d = kp - bd; d[1] = 0; d /= np.linalg.norm(d); s = np.array([-d[2], 0, d[0]])
    pos = kp + d * dist + s * side + np.array([0, up, 0])
    cam = B.framed(pos, kp, fov, kxy)
    ims.append(R.render({'cam': cam, 'items': items, **B.court_look(B.S06C_POS, 12, hero_leg=True)}))
    print(dist, side, up, B.knee_px(cam, B.MB, q), B.pt_px(cam, tuple(bd), 80))
sh = Image.new('RGB', (len(ims) * 274, 480))
for i, im in enumerate(ims): sh.paste(im, (i * 274, 0))
sh.save('/home/user/xolefray/leg/tests/anim_b/pod.png')
