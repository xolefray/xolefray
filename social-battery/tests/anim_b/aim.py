import sys; sys.path.insert(0,'/home/user/xolefray/social-battery')
from engine import project
import numpy as np
def aim(pos, fov, pt, want):
    """target so that world pt projects at screen px want (x,y)."""
    pos=np.array(pos,float); pt=np.array(pt,float)
    tgt=pt.copy()
    for _ in range(60):
        cam={'pos':tuple(pos),'target':tuple(tgt),'fov':fov}
        x,y,_=project(cam,tuple(pt))
        d=np.linalg.norm(tgt-pos)
        fwd=(tgt-pos)/d; right=np.cross(fwd,[0,1,0]); right/=np.linalg.norm(right); up=np.cross(right,fwd)
        s=d*2*np.tan(np.radians(fov/2))/1920
        tgt=tgt+right*(x-want[0])*s*0.7 - up*(y-want[1])*s*0.7
    return tuple(round(float(v),3) for v in tgt)
if __name__=='__main__':
    import ast
    pos=ast.literal_eval(sys.argv[1]); fov=float(sys.argv[2]); pt=ast.literal_eval(sys.argv[3]); want=ast.literal_eval(sys.argv[4])
    t=aim(pos,fov,pt,want); cam={'pos':pos,'target':t,'fov':fov}; print('target',t)
    for a in sys.argv[5:]:
        p=ast.literal_eval(a); print(a,[round(v) for v in project(cam,p)])
