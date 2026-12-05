import sys, json, math; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import numpy as np, shots_c as S
WANT={'milo':(320,200),'stu10':(575,135),'stu6':(730,130),'carry1':(870,128)}
def place(cam, want):
    P0=np.array(cam['pos'],float); f=np.array(cam['target'],float)-P0; f/=np.linalg.norm(f)
    r=np.cross(f,(0,1,0)); r/=np.linalg.norm(r); u=np.cross(r,f)
    tv=math.tan(math.radians(cam['fov'])/2); F=960/tv
    out={}
    for st,(sx,size) in want.items():
        d=1.2*F/size
        nx=sx/1080*2-1
        p=P0+f*d+r*nx*tv*(1080/1920)*d
        out[st]=(float(p[0]),0.0,float(p[2]))
    return out
def run(cam, want=WANT, show=True):
    S.S06_B3_CAM.clear(); S.S06_B3_CAM.update(cam)
    S.B3_KIDS.clear(); S.B3_KIDS.update(place(cam,want))
    _,P=S._b3_kids(41.8)
    res={st:S.face_px(cam,st,P[st]) for st in S.KIDS}
    if show:
        for st in S.KIDS: print(st,[round(v,2) for v in S.B3_KIDS[st]],res[st])
    return res
if __name__=='__main__':
    best=[]
    for H in (5,6,7,8,9,10):
      for ty in (2.0,2.5,3.0,3.5,4.0):
        for fov in (30,34,38):
          cam={'pos':(34.0,H,7.0),'target':(10.0,ty,7.0),'fov':fov}
          r=run(cam,show=False)
          f=S.sub(cam['target'],cam['pos']); hz=S.project(cam,(cam['pos'][0]+f[0]*100,H,cam['pos'][2]+f[2]*100))[1]
          my=r['milo'][0][1]; oy=[r[s][0][1] for s in ('stu10','stu6','carry1')]
          if 820<=my<=1000 and min(oy)>=780: best.append((round(hz),H,ty,fov,my,oy))
    best.sort(reverse=True)
    for b in best[:10]: print(b)
