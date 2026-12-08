import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import numpy as np, set_city as C, avatar as A
from engine import project
L = C.CITY


def search(constraints, xs, ys, zs, tgts, fovs, score, n=4):
    best = []
    for x in xs:
        for y in ys:
            for z in zs:
                for t in tgts:
                    for fov in fovs:
                        cam = {'pos': (float(x), float(y), float(z)), 'target': tuple(float(v) for v in t), 'fov': fov}
                        P = {}
                        ok = True
                        for name, (pt, box) in constraints.items():
                            p = project(cam, pt)
                            if p[2] <= 0 or not (box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]):
                                ok = False
                                break
                            P[name] = (round(p[0]), round(p[1]))
                        if ok:
                            best.append((score(cam, P), cam, P))
    best.sort(key=lambda b: -b[0])
    for b in best[:n]:
        print(round(b[0]), b[1], b[2])
    return best


if __name__ == '__main__':
    which = sys.argv[1]
    if which == 'street':
        pp = {'pos': L['pole_stand'], 'yaw': 90, 'arm_r': (80, -40), 'arm_l': (80, -40)}
        head = A.head_center('milo', pp)
        cons = {'hit': (L['pole_hit'], (120, 700, 960, 1060)), 'tr': (L['transformer'], (100, 200, 960, 560)),
                'head': (head, (120, 250, 960, 1060)), 'feet': (L['pole_stand'], (60, 0, 1020, 1900))}
        tg = [(a, b, c) for a in (6, 9, 12) for b in (3, 4.5, 6) for c in (5, 8)]
        search(cons, np.arange(-4, 34, 2), np.arange(2, 12, 1.5), np.arange(4, 19.5, 1.5), tg, (46, 52, 58),
               lambda cam, P: (P['hit'][1] - P['tr'][1]) + 0.5 * abs(P['hit'][0] - P['tr'][0]) - 0.002 * (cam['pos'][0] - 3) ** 2 * 100)
    if which == 'van':
        pv = {'pos': L['van_milo'], 'yaw': 90}
        head = A.head_center('milo', pv)
        vs = L['van_stop']
        cons = {'head': (head, (80, 300, 600, 1000)), 'vanA': ((vs[0] - 3.3, 3.0, vs[2]), (80, 200, 960, 1080)),
                'vanB': ((vs[0] + 3.3, 3.0, vs[2]), (80, 200, 960, 1080)), 'vanM': ((vs[0], 1.0, vs[2]), (450, 300, 960, 1300))}
        for i, s in enumerate(L['swat']):
            cons['s%d' % i] = ((s[0], 4.5, s[2]), (60, 200, 1000, 1100))
        tg = [(a, b, c) for a in (10, 12, 14) for b in (2, 3, 4) for c in (5, 7)]
        search(cons, np.arange(-6, 20, 2), np.arange(2, 9, 1.5), np.arange(12, 19.5, 1.5), tg, (46, 52, 58),
               lambda cam, P: -abs(P['head'][1] - 600) - np.hypot(cam['pos'][0] - L['van_milo'][0], cam['pos'][2] - 9) * 30)
