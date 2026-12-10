import sys, math, itertools; sys.path.insert(0,'/home/user/xolefray/choke')
import numpy as np, toon as T, shots_c as X
from engine import project
from timing import CUE
B=X.B; g=CUE['freeze']
fau=np.array(B['faucet'])
res=[]
HC={}
for cx,cz in itertools.product((801.4,801.9,802.4),(-1.0,-0.2,0.6)):
  X.CHAIR8=(cx,0,cz); qm=X.milo_tipped(g); mf=np.array(T.head_center('milo_hoodie',qm))
  legs=[np.array(T._body_pt('milo_hoodie',qm,sx,y,z)) for sx in (-.3,.3) for (y,z) in ((1.0,0.9),(0.2,1.5),(1.3,0.3),(0.5,0.5))]
  for ang in (215,230,245,260):
    hp=(fau[0]+3.1*math.sin(math.radians(ang)),0,fau[2]+3.1*math.cos(math.radians(ang)))
    hp=(round(hp[0],2),0,round(hp[2],2))
    if hp not in HC:
        X.CROUCH_POS=hp; HC[hp]=X.handler_action(g)
    q=HC[hp]
    hf=np.array(T.head_center('handler',q)); body=[np.array(T._body_pt('handler',q,sx,y,0)) for sx in (-.4,0,.4) for y in (0.5,1.5,2.5,3.6)]+[np.array(T.hand_world('handler',q,s)) for s in 'lr']
    if min(np.linalg.norm((mf-b)[[0,2]]) for b in body)<0.9: continue
    for cp in itertools.product((803.6,804.3,804.9),(5.8,6.8,7.8),(0.0,1.2,2.4,3.6)):
      for fov in (38,44,50,56):
        mid=(mf+hf+fau)/3
        c=X.aim(cp,tuple(mid),fov,(500,600))
        P2=lambda p: np.array(project(c,tuple(p))[:2])
        m=X.face_px(c,'milo_hoodie',qm); h=X.face_px(c,'handler',q); f=P2(fau)
        if not (all(70+v[2]/2<v[0]<940-v[2]/2 and 230+v[2]/2<v[1]<1060-v[2]/2 for v in (m,h)) and 150<f[0]<930 and 300<f[1]<1060): continue
        occ=min(np.linalg.norm(P2(mf)-P2(b)) for b in body+legs)
        if occ<m[2]*0.75: continue
        if np.linalg.norm(P2(hf)-f)<h[2]*0.9: continue
        if h[2]>2.3*m[2]: continue
        res.append((min(m[2],h[2]),m,h,tuple(f.astype(int)),(cx,cz),hp,cp,fov,int(occ)))
res.sort(key=lambda r:-r[0]); print(len(res))
for r in res[:20]: print(r)
