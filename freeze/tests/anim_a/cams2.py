import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import shots_a as A
from set_gas import GAS
cp={'pos':GAS['cashier'],'yaw':-90}
for pos,tgt,fov in [((9.5,9.0,8.0),(8.0,1.5,-8.0),64),((10.0,9.0,9.5),(7.0,1.5,-8.0),66),((8.5,8.5,10.0),(6.5,1.0,-8.0),68),((7.0,8.8,11.0),(7.0,0.5,-6.0),70)]:
    cam={'pos':pos,'target':tgt,'fov':fov}
    print('wave',pos, A.head_px(cam,'milo',{'pos':GAS['milo'],'yaw':0}), A.head_px(cam,'cashier',cp), 'gond', A.pt_px(cam,(2.5,4.6,-3))[:2], A.pt_px(cam,(2.5,4.6,-14))[:2],A.pt_px(cam,(-3,4.6,-3))[:2])
