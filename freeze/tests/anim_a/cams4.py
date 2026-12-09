import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import shots_a as A, set_gas as S
TR=[(0,0),(0.05,-1.2),(0.07,1.2),(0.12,2.4)]
def sw(cam,k): return [A.head_px(cam,'swat1',S.swat_slide_pose(k-l,lane=ln)) for l,ln in TR]
for pos,tgt,fov in [((8.2,6.0,10.4),(-1.0,2.0,2.4),60),((7.0,5.0,11.0),(-0.6,1.6,2.6),62),((6.0,6.5,11.5),(-0.5,1.0,3.0),64),((9.0,5.5,9.0),(-0.5,1.2,2.6),58)]:
    cam={'pos':pos,'target':tgt,'fov':fov}
    print(pos,'k.5',sw(cam,0.5),'k1',sw(cam,1.0),'stack',A.pt_px(cam,(-1.6,0.3,1.8))[:2],A.pt_px(cam,(-1.6,6.1,1.8))[:2])
