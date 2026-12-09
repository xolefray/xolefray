import sys; sys.path.insert(0,'/home/user/xolefray/twitch')
import numpy as np, shots_b as B, toon as T
from engine import project
from timing import CUE
g=CUE['w_yacht']
WH=B.WH
for seat,st,pos,fov,hxy,hy in [(10,"mob2",(4.4,7.0,0.0),26,(340,540),30),(10,"mob2",(4.8,6.8,-1.0),28,(340,540),30),(10,"mob2",(5.0,7.4,-2.0),30,(320,520),30),(0,"mob3",(-4.8,6.8,-1.0),28,(740,540),-30),(1,"mob4",(-5.4,7.4,0.5),26,(740,520),-30)]:
    qa=B.asker(seat,st,g,0,0,head_yaw=hy)
    C=B.aim(pos,T.head_center('milo_tired',B.milo_head()),fov,hxy)
    others=[]
    for i,(p,y) in enumerate(WH['side_seats']):
        x,yy,_=project(C,(p[0],4.3,p[2]))
        if -100<x<1180 and -100<yy<2000 and i!=seat: others.append((i,round(x),round(yy)))
    print(seat,pos,fov,'milo',B.face_px(C,'milo_tired',B.milo_head()),'asker',B.face_px(C,st,qa),'others',others)
