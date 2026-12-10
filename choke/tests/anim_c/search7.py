import sys, math, itertools; sys.path.insert(0,'/home/user/xolefray/choke')
import numpy as np, toon as T, shots_c as X
from engine import project
from timing import CUE
B=X.B; g=CUE['freeze']
fau=np.array(B['faucet']); spout=fau+np.array([0.6,0.1,0]); drip=fau-np.array([0,0.7,0])
def H(hp):
  X.CROUCH_POS=hp; qh=X.handler_action(g); hf=np.array(T.head_center('handler',qh))
  arm=[]
  for sd in 'lr':
    a=np.array(T._body_pt('handler',qh,0.5 if sd=='r' else -0.5,3.6,0)); b=np.array(T.hand_world('handler',qh,sd))
    arm+=[a+(b-a)*u for u in np.linspace(0,1,6)]
  _,(Ml,Mr)=X.pistols(qh); arm+=[np.array(C) for C in (X.C.muzzle_point(Ml,1.3),X.C.muzzle_point(Mr,1.3))]
  body=arm+[np.array(T._body_pt('handler',qh,sx,y,0)) for sx in (-.45,0,.45) for y in (1.0,2.0,3.0,3.8)]
  return qh,hf,body
HS={hp:H(hp) for hp in ((803.0,0,-4.2),(803.7,0,-4.3),(802.6,0,-3.6),(803.3,0,-3.4))}
res=[]; from collections import Counter; why=Counter(); best={}
for hp,mx,mz,my in itertools.product(HS,(800.8,801.4,802.0),(-3.2,-2.2,-1.2,-0.2),(15,30)):
  qh,hf,body=HS[hp]
  X.MILO_FLOOR=(mx,0,mz); X.MILO_FLOOR_YAW=my; qm=X.milo_floor(g); mf=np.array(T.head_center('milo_hoodie',qm))
  for cp in itertools.product((802.6,803.6,804.6),(4.4,5.4,6.4),(3.5,5.0,6.5,8.0)):
    for fov in (32,36,40,44):
      mid=(mf+hf+fau)/3
      for xy in ((480,620),(440,640)):
        c=X.aim(cp,tuple(mid),fov,xy)
        P=lambda p: np.array(project(c,tuple(p))[:2])
        m=X.face_px(c,'milo_hoodie',qm); h=X.face_px(c,'handler',qh)
        if m[2]<270: why['small']+=1; continue
        if not all(70+v[2]/2<v[0]<940-v[2]/2 and 200+v[2]/2<v[1]<1070-v[2]/2 for v in (m,h)): why['frame']+=1; best.setdefault(('fr',hp,mz),(m,h,cp,fov,xy)); continue
        if not all(110<P(p)[0]<930 and 260<P(p)[1]<1080 for p in (fau,spout,drip)): why['faucet']+=1; best.setdefault('f',(m,h,[tuple(P(p).astype(int)) for p in (fau,spout,drip)],hp,(mx,mz),cp,fov)); continue
        occ=min(np.linalg.norm(P(mf)-P(b)) for b in body)
        if occ<m[2]*0.8: why['occ']+=1; best.setdefault('o',(m,h,hp,(mx,mz),cp,fov,int(occ))); continue
        if np.linalg.norm(P(hf)-P(fau))<h[2]*0.8: continue
        res.append((m[2],m,h,hp,(mx,mz,my),cp,fov,xy,int(occ)))
print(why, best)
res.sort(key=lambda r:-r[0]); print(len(res))
for r in res[:12]: print(r)
