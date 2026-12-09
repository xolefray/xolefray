import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import numpy as np, shots_a as A, set_gas as S
TR=A.TRAIN
def sw(cam,k): return [A.head_px(cam,'swat1',S.swat_slide_pose(min(A.END_K[i],k-l),lane=ln)) for i,(l,ln) in enumerate(TR)]
st=np.array(S.GAS['soda_stack'])
for pos,fov in [((0.6,1.3,-1.6),40),((0.6,1.8,-2.6),36),((1.6,1.6,-2.4),40)]:
    cam=A.framed(pos,(2.4,0.6,7.6),fov,(560,930))
    print('front',pos,'k.13',sw(cam,0.13),'k.5',sw(cam,0.5),'door',A.pt_px(cam,(3,3.6,12.2))[:2],'stackR',A.pt_px(cam,(0.1,1,1.8))[:2])
for pos,fov in [((-9.5,6.0,8.8),66),((-9.4,6.9,9.3),62),((-8.0,4.5,9.5),70)]:
    cam=A.framed(pos,tuple(st+[0,0.3,0]),fov,(420,1000))
    print('side',pos,'k.66',sw(cam,0.66),'k1',sw(cam,1.0),'top',A.pt_px(cam,tuple(st+[0,6.1,0]))[:2])
