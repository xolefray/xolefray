import sys, math, itertools; sys.path.insert(0,'/home/user/xolefray/choke')
import numpy as np, toon as T, shots_c as X
from timing import CUE
from engine import project
B=X.B; g=CUE['freeze']
qm=X.milo_tipped(g)
mf=np.array(T.head_center('milo_hoodie',qm))
knee=[np.array(T._body_pt('milo_hoodie',qm,sx,1.0,0.9)) for sx in (-.3,.3)]
fau=np.array(B['faucet'])
res=[]
for hpos in [(802.2,-3.6),(802.6,-3.0),(802.0,-2.6)]:
  for byaw in (20,40):
    P=(hpos[0],0,hpos[1])
    fy=X.aim_yaw_to(P,B['faucet'])
    q=T.tactical_crouch({'pos':P,'yaw':byaw,'face':'cold'},aim_yaw=fy-byaw,aim_pitch=3,style='handler')
    hf=np.array(T.head_center('handler',q)); hands=[np.array(T.hand_world('handler',q,s)) for s in 'lr']
    hip=np.array(T._body_pt('handler',q,0,2.0,0))
    for cx,cy,cz in itertools.product((803.0,804.0,805.0),(5.0,6.5,8.0),(3.0,5.0,7.0,9.0)):
      for fov in (30,36,42,50):
        mid=(mf+hf+fau)/3
        c=X.aim((cx,cy,cz),tuple(mid),fov,(500,640))
        def P2(p): return np.array(project(c,tuple(p))[:2])
        def sz(p,ch): a=P2(p+np.array([0,.5*ch,0]));b=P2(p-np.array([0,.5*ch,0])); return abs(a[1]-b[1])
        m=X.face_px(c,'milo_hoodie',qm); h=X.face_px(c,'handler',q); f=P2(fau)
        ok = all(80<v[0]<930 and 260<v[1]<1000 for v in (m,h)) and 120<f[0]<930 and 260<f[1]<1060
        if not ok: continue
        sep=min(np.linalg.norm(P2(mf)-P2(x)) for x in [hf,hip]+hands)
        kn=min(np.linalg.norm(P2(mf)-P2(k)) for k in knee)
        score=min(m[2],h[2])
        pass
        res.append((score,m,h,tuple(f.astype(int)),hpos,byaw,(cx,cy,cz),fov,int(sep),int(kn)))
print(len(res))
res.sort(key=lambda r:-r[0])
for r in res[:15]: print(r)
