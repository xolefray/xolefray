import sys, math, itertools; sys.path.insert(0,'/home/user/xolefray/choke')
import numpy as np, toon as T, shots_c as X
from engine import project
B=X.B
fau=np.array(B['faucet'])
def milo(cx,cz,yaw):
    q=dict(X.milo_b(), **T.choke_face(1.0,'worried')); q['pos']=(cx,0,cz); q['yaw']=yaw
    q=T.chair_sit_plain(q, seat_y=B['seat_y'])
    q=T.tipped_back(q,82/90,seat_y=B['seat_y'],back=0.68,style='milo_hoodie'); q['head_pitch']=46; return q
res=[]
for (cx,cz,cyaw) in itertools.product((800.4,801.2,801.8),(-1.2,-0.4),(0,15)):
  qm=milo(cx,cz,cyaw); mf=np.array(T.head_center('milo_hoodie',qm))
  legs=[np.array(T._body_pt('milo_hoodie',qm,sx,y,z)) for sx in (-.3,.3) for (y,z) in ((1.0,0.9),(0.2,1.5),(1.3,0.3))]
  for hpos in [(803.0,-2.0),(803.4,-2.6),(803.2,-1.4),(803.6,-1.9)]:
    P=(hpos[0],0,hpos[1]); fy=X.aim_yaw_to(P,B['faucet'])
    byaw=fy-35
    q=T.tactical_crouch({'pos':P,'yaw':byaw,'face':'cold'},aim_yaw=35,aim_pitch=3,style='handler'); q['head_yaw']=0
    hf=np.array(T.head_center('handler',q)); body=[np.array(T._body_pt('handler',q,sx,y,0)) for sx in (-.4,0,.4) for y in (1.0,2.5,3.6)]+[np.array(T.hand_world('handler',q,s)) for s in 'lr']
    if min(np.linalg.norm((mf-b)[[0,2]]) for b in body)<0.8: continue
    for cp in itertools.product((803.6,804.3,804.9),(6.5,7.2,7.8),(1.5,2.5,3.5,5.0)):
      for fov in (36,42,48,54):
        mid=(mf+hf+fau)/3
        c=X.aim(cp,tuple(mid),fov,(500,640))
        P2=lambda p: np.array(project(c,tuple(p))[:2])
        m=X.face_px(c,'milo_hoodie',qm); h=X.face_px(c,'handler',q); f=P2(fau)
        if not (all(90<v[0]<920 and 250+v[2]/2<v[1]<1060-v[2]/2 for v in (m,h)) and 120<f[0]<920 and 300<f[1]<1050): continue
        r=m[2]*0.55
        occ=min(np.linalg.norm(P2(mf)-P2(b)) for b in body+legs)
        # legs only occlude if nearer to camera
        if occ<r*1.6: continue
        if np.linalg.norm(P2(hf)-f)<h[2]*0.8: continue
        res.append((min(m[2],h[2]-60),m,h,tuple(f.astype(int)),(cx,cz,cyaw),hpos,cp,fov,int(occ)))
res.sort(key=lambda r:-r[0]); print(len(res))
for r in res[:20]: print(r)
