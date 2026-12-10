import sys, math, itertools; sys.path.insert(0,'/home/user/xolefray/choke')
import numpy as np, toon as T, shots_c as X
from engine import project
from timing import CUE
B=X.B; g=CUE['freeze']
fau=np.array(B['faucet'])
X.AIM_OPEN=0.0; X.HEAD_TO_LENS=0.0
res=[]; HC={}
def mfloor(p,yaw):
    q=dict({'pos':p,'yaw':yaw,'mustache_big':True}, **T.choke_face(1.0,'worried'))
    q=T.sit(q,0.3); q.update(knee_l=12,knee_r=6,leg_l=(78,10),leg_r=(82,-4),bend=-14,head_pitch=-2)
    return q
for cx,cz,yy in itertools.product((802.0,802.4,802.8),(-4.6,-4.2,-3.8),(10,25)):
  qm=mfloor((cx,0,cz),yy); mf=np.array(T.head_center('milo_hoodie',qm))
  legs=[np.array(T._body_pt('milo_hoodie',qm,sx,y,z)) for sx in (-.3,.3) for (y,z) in ((1.0,0.9),(0.2,1.5),(1.3,0.3),(0.5,0.5))]
  for hp in ((804.1,0,-4.3),(803.9,0,-4.0),(804.3,0,-3.8)):
    if hp not in HC: X.CROUCH_POS=hp; HC[hp]=X.handler_action(g)
    q=HC[hp]
    hf=np.array(T.head_center('handler',q)); body=[np.array(T._body_pt('handler',q,sx,y,0)) for sx in (-.4,0,.4) for y in (0.5,1.5,2.5,3.6)]+[np.array(T.hand_world('handler',q,s)) for s in 'lr']
    if min(np.linalg.norm((mf-b)[[0,2]]) for b in body)<0.9: continue
    for cp in itertools.product((803.0,803.8,804.5),(4.5,5.5,6.5),(4.0,5.5,7.0,8.5)):
      for fov in (32,36,42):
        mid=(mf+hf+fau)/3
        c=X.aim(cp,tuple(mid),fov,(500,640))
        P2=lambda p: np.array(project(c,tuple(p))[:2])
        m=X.face_px(c,'milo_hoodie',qm); h=X.face_px(c,'handler',q); f=P2(fau)
        if not (all(70+v[2]/2<v[0]<940-v[2]/2 and 230+v[2]/2<v[1]<1070-v[2]/2 for v in (m,h)) and 150<f[0]<910 and 300<f[1]<1060): continue
        occ=min(np.linalg.norm(P2(mf)-P2(b)) for b in body+legs)
        if occ<m[2]*0.75: continue
        if np.linalg.norm(P2(hf)-f)<h[2]*0.9: continue
        res.append((min(m[2],h[2]),m,h,tuple(f.astype(int)),(cx,cz,yy),hp,cp,fov,int(occ)))
res.sort(key=lambda r:-r[0]); print(len(res))
for r in res[:15]: print(r)
