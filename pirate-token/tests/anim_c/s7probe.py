import sys, json; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import shots_c as S
cam=json.loads(sys.argv[1]); cam={k:(tuple(v) if isinstance(v,list) else v) for k,v in cam.items()}
sq=json.loads(sys.argv[2]); milo=tuple(json.loads(sys.argv[3])) if len(sys.argv)>3 else S.MILO7
mq=S._milo7(42.6); mq['pos']=milo; mq['yaw']=S.yaw_to(milo,cam['pos'])+36
print('milo',S.face_px(cam,'milo',mq))
for p,st in zip(sq,S.SQUAD):
    p=tuple(p); print(st,S.face_px(cam,st,{'pos':p,'yaw':S.yaw_to(p,cam['pos'])+20}), 'feet',S.px(cam,p))
