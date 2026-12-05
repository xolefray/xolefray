import sys, math, numpy as np
sys.path.insert(0,'/home/user/xolefray/stops-at-99')
from engine import project
def solve(point, yaw, elev, dist, fov, sx, sy):
    """camera at `dist` from point, direction from point = (yaw deg around Y with 0=+Z, elev deg up); point lands at (sx,sy)."""
    y, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(y)*math.cos(e), math.sin(e), math.cos(y)*math.cos(e)])
    pos = np.array(point) + d*dist; tgt = np.array(point, float)
    for _ in range(30):
        c = {'pos': tuple(pos), 'target': tuple(tgt), 'fov': fov}
        p = project(c, point)
        f = tgt-pos; f/=np.linalg.norm(f); r=np.cross(f,(0,1,0)); r/=np.linalg.norm(r); u=np.cross(r,f)
        ppu = 1920/(2*dist*math.tan(math.radians(fov)/2))
        tgt = tgt + r*(-(sx-p[0])/ppu)*-1*-1 + 0
        tgt = tgt - r*((sx-p[0])/ppu)*0  # placeholder
        tgt = tgt + r*((p[0]-sx)/ppu) + u*((sy-p[1])/ppu)*-1*-1
    return {'pos': tuple(round(float(v),3) for v in pos), 'target': tuple(round(float(v),3) for v in tgt), 'fov': fov}
