import sys, json, math, numpy as np; sys.path.insert(0, '/home/user/xolefray/leg')
from engine import Renderer
from PIL import Image
import shots_b as B, toon
R = Renderer(270, 480)
g = 35.4
ims = []
for ex, ez, off, fov, kxy, turn, k in json.loads(sys.argv[1]):
    kp0 = np.array(B._S06C_KP if B._S06C_KP is not None else toon.knee_point(B.MB, B._s06c_pose(34.5, 0.0), 'r'))
    B.S06C_EASEL = (kp0[0] + ex, 0.0, kp0[2] + ez)
    cp = kp0 + np.array(off)
    B.S06C_EASEL_YAW = math.degrees(math.atan2(cp[0] - B.S06C_EASEL[0], cp[2] - B.S06C_EASEL[2])) + 13
    q = B._s06c_pose(g, k); q['knee_r_brows'] = 'angry'; q['knee_r_turn'] = turn
    kp = np.array(toon.knee_point(B.MB, q, 'r')); bd = B.add(B.S06C_EASEL, (0, 3.1, 0))
    items = B.clean_court(B.CT.court_items(g, easel=False)) + B._easel_moved() + B.hero(B.mb(q))
    cam = B.framed(tuple(cp), tuple(kp), fov, kxy)
    ims.append(R.render({'cam': cam, 'items': items, **B.court_look(B.S06C_POS, 12, hero_leg=True)}))
    print(ex, ez, B.knee_px(cam, B.MB, q), B.pt_px(cam, tuple(bd), 80), 'kp0', kp0)
sh = Image.new('RGB', (len(ims) * 274, 480))
for i, im in enumerate(ims): sh.paste(im, (i * 274, 0))
sh.save('/home/user/xolefray/leg/tests/anim_b/pod2.png')
