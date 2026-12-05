import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import shots_c as S, avatar as A
from timing import CUE, CUT
def run(cam1=None, end=None):
    if cam1: S.S07_CAM1.update(cam1)
    for g in (42.6, CUE['s07_drop3']+0.4, CUT['S07'][1]-1/30):
        mq=S._milo7(g)
        if end and g>45: 
            cam=end
        else: cam=S._s07_cam(g,mq)
        d={'milo':S.face_px(cam,'milo',mq),'hel':[S.px(cam,S._helmet_spot(i)) for i in range(3)],
           'picks':[S.px(cam,S._pick_rest(i)[0]) for i in range(3)]}
        for i,st in enumerate(S.SQUAD): d[st]=S.face_px(cam,st,S._sq_pose(i,g))
        print(round(g,2), d)
import json
run(json.loads(sys.argv[1]) if len(sys.argv)>1 else None, json.loads(sys.argv[2]) if len(sys.argv)>2 else None)
