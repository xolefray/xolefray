import sys, math, itertools; sys.path.insert(0,'/home/user/xolefray/freeze')
import numpy as np, shots_a as A, set_gas as S, toon
from engine import project
a,b=(np.array(v,float) for v in (S.GAS['swat_slide'][0],S.GAS['swat_slide'][-1])); d=(b-a)/np.linalg.norm(b-a); side=np.array([-d[2],0,d[0]])
def poses(k):
    out=[]
    for i,(l,ln) in enumerate(A.TRAIN):
        p=S.swat_slide_pose(max(0,min(A.END_K[i],k-l)),lane=ln); p['head_pitch']=A.SLIDE_HEAD_UP; out.append(p)
    return out
res=[]
for sgn,phi,el,dist,fov in itertools.product((1,-1),(45,55,65),(12,20,28),(10,12,14,16),(30,36,42)):
    ok=True; mins=1e9; pts=[]
    for k in (0.2,0.45):
        P=np.array(S._path_pt(k)[0])+side*0.55+np.array([0,0.6,0])
        dirc=d*math.cos(math.radians(phi))+side*sgn*math.sin(math.radians(phi))
        e=math.radians(el)
        pos=P+dirc*dist*math.cos(e)+np.array([0,dist*math.sin(e),0])
        if not(-13.5<pos[0]<13.5 and -19<pos[2]<11.6): ok=False;break
        cam=A.framed(tuple(pos),tuple(P),fov,(540,720))
        for i,p in enumerate(poses(k)):
            h=A.head_px(cam,toon.SWATS[i] if hasattr(toon,'SWATS') else 'swat1',p)
            M,_=toon.part_matrices('swat1',p)['foot_l'] if 'foot_l' in toon.part_matrices('swat1',p) else (None,None)
            c=np.array(S._path_pt(max(0,min(A.END_K[i],k-A.TRAIN[i][0])))[0])+side*A.TRAIN[i][1]
            boot=c-d*2.7; fx,fy,_=project(cam,tuple(boot))
            if h[2]<1: ok=False
            mins=min(mins,h[2])
            for x,y in ((h[0],h[1]),(fx,fy)):
                if not(30<x<1050 and 250<y<1090): ok=False
    if ok: res.append((round(mins),sgn,phi,el,dist,fov))
res.sort(reverse=True)
for r in res[:12]: print(r)
print(len(res))
print('debug')
for sgn in (1,-1):
  for phi in (55,70):
    k=0.3; P=np.array(S._path_pt(k)[0])+side*0.55+np.array([0,0.6,0])
    dirc=d*math.cos(math.radians(phi))+side*sgn*math.sin(math.radians(phi)); e=math.radians(16); dist=10
    pos=P+dirc*dist*math.cos(e)+np.array([0,dist*math.sin(e),0])
    cam=A.framed(tuple(pos),tuple(P),40,(540,720))
    hs=[A.head_px(cam,'swat1',p) for p in poses(k)]
    bs=[]
    for i in range(4):
        c=np.array(S._path_pt(max(0,min(A.END_K[i],k-A.TRAIN[i][0])))[0])+side*A.TRAIN[i][1]; bs.append(tuple(round(v) for v in project(cam,tuple(c-d*2.7))[:2]))
    print(sgn,phi,np.round(pos,1),hs,bs)
