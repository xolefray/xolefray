import sys, math, itertools; sys.path.insert(0,'/home/user/xolefray/choke')
import numpy as np, toon as T, shots_c as X
from engine import project
from timing import CUE
B=X.B; g=CUE['freeze']
fau=np.array(B['faucet'])
def mfloor(p,yaw):
    q=dict({'pos':p,'yaw':yaw,'mustache_big':True}, **T.choke_face(1.0,'worried'))
    q=T.sit(q,0.3); q.update(knee_l=12,knee_r=6,leg_l=(78,10),leg_r=(82,-4),bend=-12,head_pitch=-4)
    return q
res=[]; HC={}
for mx,mz,my in itertools.product((800.8,801.4,802.0),(-4.4,-3.6,-2.8),(10,30)):
  qm=mfloor((mx,0,mz),my); mf=np.array(T.head_center('milo_hoodie',qm))
  for ang in (215,230,245,260):
    hp=(round(fau[0]+3.1*math.sin(math.radians(ang)),2),0,round(fau[2]+3.1*math.cos(math.radians(ang)),2))
    if hp not in HC: X.CROUCH_POS=hp; HC[hp]=X.handler_action(g)
    q=HC[hp]
    hf=np.array(T.head_center('handler',q)); body=[np.array(T._body_pt('handler',q,sx,y,0)) for sx in (-.4,0,.4) for y in (0.5,1.5,2.5,3.6)]+[np.array(T.hand_world('handler',q,s)) for s in 'lr']
    if min(np.linalg.norm((mf-b)[[0,2]]) for b in body)<1.0: continue
    for cp in itertools.product((802.8,803.6,804.4,804.9),(4.8,5.8,6.8),(2.0,3.5,5.0,6.5)):
      for fov in (34,40,46):
        mid=(mf+hf+fau)/3
        c=X.aim(cp,tuple(mid),fov,(500,620))
        P2=lambda p: np.array(project(c,tuple(p))[:2])
        m=X.face_px(c,'milo_hoodie',qm); h=X.face_px(c,'handler',q); f=P2(fau)
        if not (all(70+v[2]/2<v[0]<940-v[2]/2 and 230+v[2]/2<v[1]<1070-v[2]/2 for v in (m,h)) and 150<f[0]<910 and 300<f[1]<1040): continue
        occ=min(np.linalg.norm(P2(mf)-P2(b)) for b in body)
        if occ<m[2]*0.8: continue
        if np.linalg.norm(P2(hf)-f)<h[2]*0.9: continue
        res.append((min(m[2],h[2]*0.8)-abs(h[2]-1.3*m[2])*0.1,m,h,tuple(f.astype(int)),(mx,mz,my),hp,cp,fov,int(occ)))
res.sort(key=lambda r:-r[0]); print(len(res))
for r in res[:15]: print(r)
