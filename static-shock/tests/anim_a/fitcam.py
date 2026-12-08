"""fit a camera so world points land on wanted screen positions (+ optional head size). scratch tool."""
import sys, math
sys.path.insert(0, '/home/user/xolefray/static-shock')
import numpy as np
from scipy.optimize import minimize
from engine import project


def fit(pts, cam0, head=None, wsize=0.0, fix_y=None, bounds_z=None, iters=4000):
    """pts: [(xyz, (px,py), weight)], head: (hc, half_height, want_px)."""
    x0 = np.array(list(cam0['pos']) + list(cam0['target']) + [cam0['fov']], float)

    def cost(x):
        cam = {'pos': tuple(x[:3]), 'target': tuple(x[3:6]), 'fov': x[6]}
        c = 0.0
        for xyz, (px, py), w in pts:
            p = project(cam, xyz)
            if p[2] <= 0.1:
                return 1e9
            c += w * ((p[0] - px) ** 2 + (p[1] - py) ** 2)
        if head:
            hc, k, want = head
            a = project(cam, (hc[0], hc[1] + k, hc[2])); b = project(cam, (hc[0], hc[1] - k, hc[2]))
            c += 4 * (abs(a[1] - b[1]) - want) ** 2
        if not (20 < x[6] < 85):
            c += 1e6
        if bounds_z and not (bounds_z[0] < x[2] < bounds_z[1]):
            c += 1e6 * (1 + abs(x[2]))
        return c
    r = minimize(cost, x0, method='Nelder-Mead', options={'maxiter': iters, 'xatol': 1e-4, 'fatol': 1e-3})
    x = r.x
    cam = {'pos': tuple(round(v, 2) for v in x[:3]), 'target': tuple(round(v, 2) for v in x[3:6]), 'fov': round(x[6], 1)}
    return cam, r.fun
