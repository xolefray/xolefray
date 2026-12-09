import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import numpy as np, shots_a as A, set_gas as S
from engine import project
TR=A.TRAIN
def sw(cam,k): return [A.head_px(cam,'swat1',S.swat_slide_pose(min(A.END_K[i],k-l),lane=ln)) for i,(l,ln) in enumerate(TR)]
print('front')
for pos,tgt,fov in [((0.6,1.3,-1.6),(3.0,1.6,9.5),40),((0.9,1.6,-2.5),(3.0,2.2,9.5),36),((1.2,1.4,-2.0),(3.4,2.0,9.5),38)]:
    cam={'pos':pos,'target':tgt,'fov':fov}
    print(pos,'k.13',sw(cam,0.13),'k.5',sw(cam,0.5),'door',A.pt_px(cam,(3,3.6,12.2))[:2],'stackR',A.pt_px(cam,(0.1,1,1.8))[:2])
print('side')
st=np.array(S.GAS['soda_stack'])
for dist,el,fov,dx in [(11.0,18,70,1.5),(11.5,22,68,2.0),(11.0,15,72,2.5)]:
    a,b=(np.array(v,float) for v in (S.GAS['swat_slide'][0],S.GAS['swat_slide'][-1])); d=(b-a)/np.linalg.norm(b-a); side=np.array([-d[2],0,d[0]])
    c=st - d*dx + np.array([0,2.6,0])
    e=np.radians(el); pos=c - side*dist*np.cos(e) + np.array([0,dist*np.sin(e),0])
    cam={'pos':tuple(pos),'target':tuple(c),'fov':fov}
    print(np.round(pos,1),'k.66',sw(cam,0.66),'k1',sw(cam,1.0),'top',A.pt_px(cam,tuple(st+[0,6.1,0]))[:2],'base',A.pt_px(cam,tuple(st+[0,0.3,0]))[:2])
