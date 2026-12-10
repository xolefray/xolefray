import sys; sys.path.insert(0,'/home/user/xolefray/choke')
import numpy as np, math, toon as T, shots_b as B
from engine import project
def score(st,q,c):
    M,_=T.part_matrices(st,q)['head']; M=np.array(M); hc=M[:3,3]
    v=np.array(c['pos'])-hc; v/=np.linalg.norm(v); f=float(np.dot(M[:3,2],v))
    a=project(c,tuple(hc)); b=project(c,tuple(hc+M[:3,1]*0.4))
    ang=math.degrees(math.atan2(b[0]-a[0], a[1]-b[1]))   # 0 = upright on screen
    return f, ang, hc[1]
def search(st, mk, c, base_p, base_y, rng=range(-90,91,10)):
    out=[]
    for dp in rng:
        for dy in rng:
            q=mk(); q['head_pitch']=base_p+dp; q['head_yaw']=base_y+dy
            f,ang,y=score(st,q,c); out.append((round(f-abs(ang)/120,3),round(f,2),round(ang),dp+base_p,dy+base_y,round(y,2)))
    return out
if __name__=='__main__':
    g=19.6; q0=B.milo_flop(g); c=B.CAM_S04_A
    print('cur',score('milo_suit',q0,c))
    res=[r for r in search('milo_suit',lambda:B.milo_flop(g),c,q0['head_pitch'],q0['head_yaw']) if r[5]>2.85]
    res.sort(reverse=True); print(res[:8])
