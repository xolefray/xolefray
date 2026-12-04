"""Render backdrop frames (+ metadata) for overlay tests. Usage: python bg_render.py W H names..."""
import sys, time, pickle, math
ROOT = "/home/user/xolefray/social-battery"
sys.path.insert(0, ROOT)
import numpy as np
from engine import Renderer, project
import avatar as A, set_town as T
from world import look
OUT = ROOT + '/tests/overlay/'
W, H = int(sys.argv[1]), int(sys.argv[2])
names = sys.argv[3:]
R = Renderer(W, H)
town = list(T.town_items())
Y = T.TOWN['milo_yard']

def frame_cam(st, p, dist, f=0.56, fov=40, side=0.0, up=0.0):
    """camera at head + (side, up, dist) looking so the head centre lands at height fraction f."""
    hc = np.array(A.head_center(st, p))
    pos = tuple(hc + np.array((side, up, dist)))
    ty = hc[1]
    for _ in range(30):
        cam = {'pos': pos, 'target': (hc[0], ty, hc[2]), 'fov': fov}
        y = project(cam, hc, W, H)[1] / H
        if abs(y - f) < 1e-4:
            break
        ty -= (y - f) * dist * 0.75
    return cam

def scenes():
    S = {}
    p = {'pos': Y, 'yaw': 0, 'face': 'nervous_smile'}
    S['medium'] = (frame_cam('milo', p, 13.0, 0.64, side=0.5), [('milo', p)], Y)
    S['close'] = (frame_cam('milo', dict(p, face='panic'), 6.0, 0.68), [('milo', dict(p, face='panic'))], Y)
    S['far'] = (frame_cam('milo', p, 21.0, 0.56, up=1.0), [('milo', p)], Y)
    cs = T.TOWN['crowd_spots']
    av = []
    for i in range(8):
        av.append(('town%d' % (i + 1), {'pos': cs[i], 'yaw': (i * 37) % 60 - 30, 'face': 'happy'}))
    cam = {'pos': (0.0, 5.0, 24.0), 'target': (0.0, 8.6, 7.0), 'fov': 46}
    S['crowd'] = (cam, av, T.TOWN['street_crowd'])
    ps = A.sit_ground({'pos': Y, 'yaw': 20, 'face': 'bored'})
    S['sit'] = (frame_cam('milo', ps, 11.0, 0.66, side=1.0), [('milo', ps)], Y)
    pl = A.lie_back({'pos': Y, 'yaw': 90, 'face': 'dizzy'})
    S['lie'] = (frame_cam('milo', pl, 11.0, 0.68, up=3.0, side=1.5), [('milo', pl)], Y)
    pp = A.belly_flop({'pos': Y, 'yaw': -90, 'face': 'panic'})
    S['prone'] = (frame_cam('milo', pp, 11.0, 0.68, up=3.0, side=-1.5), [('milo', pp)], Y)
    pr = {'pos': (Y[0], 0.62, Y[2]), 'yaw': 0, 'roll': 90, 'face': 'stunned'}
    S['roll90'] = (frame_cam('milo', pr, 11.0, 0.68, up=1.5), [('milo', pr)], Y)
    pc = {'pos': (Y[0] + 2.5, 2.6, Y[2]), 'yaw': 90, 'pitch': 90, 'face': 'stunned'}
    S['carried'] = (frame_cam('milo', pc, 11.0, 0.66, up=1.0, side=2.0), [('milo', pc)], Y)
    pf = A.float_idle({'pos': (Y[0], 3.0, Y[2]), 'yaw': -15, 'face': 'zen'}, 0.4)
    S['float'] = (frame_cam('milo', pf, 13.0, 0.62, up=-1.5), [('milo', pf)], Y)
    pb = {'pos': Y, 'yaw': 30, 'bend': 60, 'face': 'eyes_shut', 'scale': 1.25}
    S['bent'] = (frame_cam('milo', pb, 12.0, 0.64, side=1.0), [('milo', pb)], Y)
    S['sky'] = ({'pos': (2.0, 1.2, 9.5), 'target': (-1.0, 40.0, -6.0), 'fov': 50}, [], Y)
    S['grass'] = ({'pos': (3.6, 8.0, -1.0), 'target': (3.6, 0.0, -6.5), 'fov': 50}, [], Y)
    S['wall'] = ({'pos': (3.6, 5.0, -4.0), 'target': (3.6, 5.0, -12.0), 'fov': 40}, [], Y)
    return S

S = scenes()
for n in names:
    cam, av, ctr = S[n]
    items = list(town)
    for st, p in av:
        items += A.avatar_items(st, p)
    fr = {'cam': cam, 'items': items, **look('day', center=ctr, radius=30)}
    t0 = time.time()
    im = R.render(fr)
    im.save(OUT + 'bg_%s_%d.png' % (n, W))
    with open(OUT + 'bg_%s.pkl' % n, 'wb') as f:
        pickle.dump({'cam': cam, 'av': av}, f)
    print(n, '%.1fs' % (time.time() - t0), flush=True)
