import sys; sys.path.insert(0,'/home/user/xolefray/stops-at-99')
import shots_a as S
from engine import project
cam=S.cam_of(*eval(sys.argv[1]))
crowd=eval(sys.argv[2])
for st,p,y in crowd:
    pose={'pos':p,'yaw':y,'head_pitch':-30,'bend':-4}
    f=S.face_px(cam,st,pose); ft=project(cam,p)
    print(st,f,'hair',S.hair_top(cam,st,pose),'feet',round(ft[1]),'shoulders x',[round(project(cam,(p[0]+dx,4,p[2]))[0]) for dx in (-1.5,1.5)])
