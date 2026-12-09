import sys, itertools, math; sys.path.insert(0,'/home/user/xolefray/freeze')
import numpy as np, shots_a as A, set_gas as S
from engine import project
TR=[(0,0),(0.05,-1.2),(0.07,1.2),(0.12,2.4)]
a,b=(np.array(v,float) for v in (S.GAS['swat_slide'][0],S.GAS['swat_slide'][-1])); d=(b-a)/np.linalg.norm(b-a)
side=np.array([-d[2],0,d[0]])
def torso(k,l,ln):
    P,_=S._path_pt(min(1,k-l)); P=np.array(P)+side*ln; return P+d*1.3+np.array([0,0.7,0])
st=np.array(S.GAS['soda_stack'],float)
best=[]
for back,up,lat,fov,ty in itertools.product((6,8,10,12),(4,6,8,9.5),(-4,-2,0,2,4),(50,58,66),(0.5,1.5,2.5)):
    pos=st - d*back + np.array([0,up,0]) + side*lat
    if not (-13<pos[0]<13 and pos[2]<11.5 and pos[1]<9.6): continue
    cam={'pos':tuple(pos),'target':tuple(st+np.array([0,ty,0])),'fov':fov}
    top=project(cam,tuple(st+[0,6.1,0])); base=project(cam,tuple(st+[0,0.3,0]))
    if top[1]<200 or base[1]>1000: continue
    ok=True; worst=0
    for k in (1.0,):
        for i,(l,ln) in enumerate(TR):
            kk=min(A.END_K[i],k-l)
            x,y,_=project(cam,tuple(torso(kk,0,ln)))
            if y>1090 or x<60 or x>950: ok=False
    if ok: best.append((base[1]-top[1], back,up,lat,fov,ty, tuple(np.round(pos,1))))
best.sort(reverse=True)
for r in best[:10]: print(r)
