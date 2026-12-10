import sys, math, itertools; sys.path.insert(0,'/home/user/xolefray/choke')
import numpy as np, toon as T, shots_c as X
from engine import project
B=X.B
fau=np.array(B['faucet'])
def milo(cx,cz):
    q=dict(X.milo_b(pos=(cx,0,cz)), **T.choke_face(1.0,'worried'))
    q=T.tipped_back(q,82/90,seat_y=B['seat_y'],back=0.68,style='milo_hoodie'); q['head_pitch']=46; return q
res=[]
H={}
for (cx,cz) in itertools.product((800.6,801.0,801.4),(0.4,1.2,2.0)):
  qm=milo(cx,cz); mf=np.array(T.head_center('milo_hoodie',qm))
  legs=[np.array(T._body_pt('milo_hoodie',qm,sx,y,z)) for sx in (-.3,.3) for (y,z) in ((1.0,0.9),(0.2,1.5),(1.3,0.3),(0.5,0.5))]
  for hpos in [(802.6,-2.8),(802.9,-2.3),(803.2,-2.9),(802.8,-1.8)]:
    P=(hpos[0],0,hpos[1]); fy=X.aim_yaw_to(P,B['faucet'])
    if hpos not in H:
        q=T.tactical_crouch({'pos':P,'yaw':fy-35,'face':'cold'},aim_yaw=35,aim_pitch=3,style='handler')
        H[hpos]=q
    q=H[hpos]
    hf=np.array(T.head_center('handler',q)); body=[np.array(T._body_pt('handler',q,sx,y,0)) for sx in (-.4,0,.4) for y in (0.5,1.5,2.5,3.6)]+[np.array(T.hand_world('handler',q,s)) for s in 'lr']
    if min(np.linalg.norm((mf-b)[[0,2]]) for b in body)<0.9: continue
    for cp in itertools.product((802.0,803.0,804.0,804.8),(5.5,6.5,7.6),(4.0,5.5,7.0,8.5)):
      for fov in (34,38,42,46):
        mid=(mf+hf+fau)/3
        c=X.aim(cp,tuple(mid),fov,(490,620))
        P2=lambda p: np.array(project(c,tuple(p))[:2])
        m=X.face_px(c,'milo_hoodie',qm); h=X.face_px(c,'handler',q); f=P2(fau)
        if not (all(80+v[2]/2<v[0]<930-v[2]/2 and 250+v[2]/2<v[1]<1040-v[2]/2 for v in (m,h)) and 150<f[0]<900 and 300<f[1]<1000): continue
        r=m[2]*0.5
        occ=min(np.linalg.norm(P2(mf)-P2(b)) for b in body+legs)
        if occ<r*1.5: continue
        hb=min(np.linalg.norm(P2(hf)-P2(b)) for b in legs)
        if np.linalg.norm(P2(hf)-f)<h[2]*0.9 or hb<h[2]*0.6: continue
        res.append((min(m[2],h[2]*0.75),m,h,tuple(f.astype(int)),(cx,cz),hpos,cp,fov,int(occ)))
res.sort(key=lambda r:-r[0]); print(len(res))
for r in res[:20]: print(r)
