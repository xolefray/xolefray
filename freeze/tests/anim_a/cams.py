import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import shots_a as A, set_gas as S, toon
from set_gas import GAS
cam=A.CAM_S03D
print('door', [A.head_px(cam, 'swat1', {'pos':p,'yaw':180}) for p in A.SWAT_OUT])
cp={'pos':GAS['cashier'],'yaw':-90}
for pos,tgt,fov in [((5.0,6.8,6.0),(9.4,2.8,-8.0),56),((6.0,6.5,7.0),(9.0,3.0,-8.5),54),((4.5,6.0,5.0),(9.6,3.4,-8.0),60)]:
    cam={'pos':pos,'target':tgt,'fov':fov}
    print('wave',pos, A.head_px(cam,'milo',{'pos':GAS['milo'],'yaw':0}), A.head_px(cam,'cashier',cp), A.pt_px(cam,(2.5,4.6,-8))[:2], A.pt_px(cam,(-3,4.6,-8))[:2])
