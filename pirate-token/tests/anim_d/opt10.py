import sys, itertools; sys.path.insert(0,'/home/user/xolefray/pirate-token')
from engine import project
import shots_d as D, avatar as A
D.PLINTH=(-1.35,0.0,-296.8); D.PLINTH_H=3.35
mp=D.milo_shop(59.0,'nervous_smile'); mp['arm_r']=(100,-14)
kp=D.kevin_shop(59.0)
f=A.hand_matrix('milo',mp,'r')[:3,3]; ph=D.add(f,(-0.1,0.8,-0.5))
for cz,cy,ty,fov in itertools.product((-285.5,),(5.2,5.8,6.4),(4.6,4.9,5.2),(42,)):
    cx=-0.45
    cam={'pos':(cx,cy,cz),'target':(cx,ty,-299.4),'fov':fov}
    fp=D.face_px(cam,'milo',mp); kv=D.kevin_px(cam,kp)
    hb=project(cam,(0,9.3,-306.9))[1]; ht=project(cam,(0,11.5,-306.9))[1]
    phx=project(cam,D.add(ph,(0.5,0,0)))[0]; kl=project(cam,D.add(kp['pos'],(-1.2,0.3,0)))[0]
    kb=project(cam,D.add(kp['pos'],(0,0,1.0)))[1]
    print(cz,cy,ty,fov,'face',fp,'kev',kv,'kevleft',round(kl),'kevbot',round(kb),'hdr',round(ht),round(hb),'phoneR',round(phx))
