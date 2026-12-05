import shots_b as S, avatar as A, numpy as np
from engine import project
gpos=S.G_POS; chest=(-21.4,0.5,-10.2)
trees=[((-25.5,5.31,-3.6),2.43),((-24.06,4.5,-3.15),1.71),((-26.76,4.86,-4.14),1.8)]
def occl(cam,pts):
    c=np.array(cam['pos'])
    for p in pts:
        p=np.array(p); d=p-c; L=np.linalg.norm(d); d/=L
        for tc,r in trees:
            v=np.array(tc)-c; t=v@d
            if 0<t<L and np.linalg.norm(v-t*d)<r+0.2: return True
    return False
res=[]
for h in np.arange(7.0,11.1,0.5):
  for d in (9,10,11,12,13,14,15,16):
    for ty in np.arange(3.5,6.51,0.25):
      for fov in (34,36,38,40,42,44):
        for cx in (-15.0,-16.0,-17.0,-18.0,-19.0,-20.0):
          for tx in (-21.6,-22.0,-22.4):
            cam={'pos':(cx,h,gpos[2]+d),'target':(tx,ty,gpos[2]),'fov':fov}
            pose={'pos':gpos,'yaw':0,'head_pitch':10,'head_yaw':15}
            ht=project(cam,A.head_top('grandma',pose))[1]
            fi=S.face_info(cam,'grandma',pose)
            if ht<734 or fi[2]<181 or fi[1]>990 or fi[0]<260: continue
            cb=max(project(cam,(chest[0]+dx,chest[1],chest[2]+dz))[1] for dx in (-0.9,0.9) for dz in (-0.5,0.5))
            cxs=[project(cam,(chest[0]+dx,chest[1],chest[2]))[0] for dx in (-0.9,0.9)]
            if max(cxs)>930 or cb>1540: continue
            body=[(gpos[0]+dx,y,gpos[2]) for dx in (-0.9,0,0.9) for y in (1.5,3,4.3,5.5)]
            if occl(cam,body): continue
            res.append((fi[1],-fi[2],h,d,round(ty,3),fov,cx,tx,round(ht),fi,round(cb),[round(v) for v in cxs]))
res.sort(); print(len(res))
for b in res[:10]: print(b)
