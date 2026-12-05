import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import shots_c as S, math, json
XY=(('milo',(220,1330)),('carry1',(430,1140)),('stu10',(630,970)),('stu6',(820,815)))
for cam in json.loads(sys.argv[1]):
  out=[]
  for st,(sx,sy) in XY:
    h=S.ground_at(cam,sx,sy,4.6); p=(h[0],0,h[2])
    q={'pos':p,'yaw':S.yaw_to(p,cam['pos'])}
    out.append((st,[round(v,1) for v in p], S.face_px(cam,st,q)[1]))
  print(cam, out)
