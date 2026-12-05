import sys, json; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import shots_c as S
cam=json.loads(sys.argv[1]); kxy=json.loads(sys.argv[2])
S.S06_B3_CAM.clear(); S.S06_B3_CAM.update({k:tuple(v) if isinstance(v,list) else v for k,v in cam.items()})
S.B3_KIDS.clear(); S.B3_KIDS.update({st:S.ground_at(S.S06_B3_CAM,*xy) for st,xy in kxy.items()})
_,P=S._b3_kids(41.8)
for st in S.KIDS: print(st, [round(v,1) for v in S.B3_KIDS[st]], S.face_px(S.S06_B3_CAM,st,P[st]))
f=S.sub(cam['target'],cam['pos']); print('horizon',S.project(S.S06_B3_CAM,(cam['pos'][0]+f[0]*100,cam['pos'][1],cam['pos'][2]+f[2]*100)))
