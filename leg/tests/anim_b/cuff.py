import sys, json, numpy as np; sys.path.insert(0, '/home/user/xolefray/leg')
from engine import Renderer
from PIL import Image
import shots_b as B, toon
R = Renderer(270, 480)
g = 37.9
p = B._s06e_pose(g)
kp = np.array(toon.knee_point(B.MB, p, 'r')); wr = np.array(B.S06E_WRISTS)
print('knee', kp, 'wr', wr, 'head', toon.head_center(B.MB, p))
ims = []
for off, fov, hxy, turn in json.loads(sys.argv[1]):
    p['knee_r_turn'] = turn
    items = B.clean_court(B.CT.court_items(g)) + B.hero(B.mb(p)) + B.PL.handcuffs_on_wrists(B.MB, p, k=1.0)
    mid = (kp + wr) / 2
    cam = B.framed(tuple(mid + np.array(off)), tuple(mid), fov, hxy)
    ims.append(R.render({'cam': cam, 'items': items, **B.court_look(B.COURT['defendant'], 10, hero_leg=True)}))
    print(off, B.knee_px(cam, B.MB, p), B.head_px(cam, B.MB, p), B.pt_px(cam, tuple(wr)))
sh = Image.new('RGB', (len(ims) * 274, 480))
for i, im in enumerate(ims): sh.paste(im, (i * 274, 0))
sh.save('/home/user/xolefray/leg/tests/anim_b/cuff.png')
