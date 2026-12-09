import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import shots_a as A, set_gas as S, toon
import numpy as np
TR=[(0,0),(0.05,-1.2),(0.07,1.2),(0.12,2.4)]
def feet(p): return toon.part_matrices('swat1',p)
def sw(cam,k):
    out=[]
    for l,ln in TR:
        p=S.swat_slide_pose(k-l,lane=ln); h=A.head_px(cam,'swat1',p)
        P,_=S._path_pt(k-l); 
        out.append((h[0],h[1],h[2]))
    return out
a,b=np.array(S.GAS['swat_slide'][0]),np.array(S.GAS['swat_slide'][-1]); d=(b-a)/np.linalg.norm(b-a)
side=np.array([-d[2],0,d[0]])
print('side',side)
for k in (0.1,0.3,0.5):
    P,_=S._path_pt(k); P=np.array(P)
    c=P+side*0.6 - d*1.5
    cam={'pos':tuple(c-d*1.5+np.array([0,11,0])),'target':tuple(c+d*0.5),'fov':56}
    print('top',k,sw(cam,k), 'feet0', A.pt_px(cam, P-d*5.0)[:2])
for k in (0.5,0.75,1.0):
    P,_=S._path_pt(min(k,0.8)); P=np.array(P)
    pos=tuple(P+np.array([0,4.2,0])-d*6.5+side*0.5); tgt=tuple(P+d*4.0+np.array([0,1.0,0]))
    cam={'pos':pos,'target':tgt,'fov':52}
    print('b5',k,sw(cam,k),'stack',A.pt_px(cam,(-1.6,0.3,1.8))[:2],A.pt_px(cam,(-1.6,6.0,1.8))[:2], 'feet',A.pt_px(cam,P-d*5)[:2])
