import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import shots_c as S, math
XY=(('stu6',(175,900)),('milo',(390,955)),('stu10',(610,900)),('carry1',(825,955)))
res=[]
for X in (20,22,24,26,28,30):
 for H in (5.5,6,6.5,7,7.5,8,8.5):
  for ty in (3.5,4.0,4.5,5.0):
   for fov in (26,28,30,32,34,36,38):
    cam={'pos':(X,H,8.5),'target':(6,ty,6.5),'fov':fov}
    fs=[];ps=[];ok=True
    for st,(sx,sy) in XY:
        try: h=S.ground_at(cam,sx,sy,4.6)
        except Exception: ok=False;break
        p=(h[0],0,h[2]); ps.append(p)
        if math.dist(p,cam['pos'])<5 or p[0]>X-3: ok=False
        fs.append(S.face_px(cam,st,{'pos':p,'yaw':S.yaw_to(p,cam['pos'])})[1])
    if not ok: continue
    f=S.sub(cam['target'],cam['pos']); hz=S.project(cam,(cam['pos'][0]+f[0]*100,H,cam['pos'][2]+f[2]*100))[1]
    dd=min(abs(ps[i][0]-ps[i+1][0]) for i in range(3))
    if min(fs)>=160 and max(fs)<=190 and min(fs)>=165 and hz<=700 and dd>=1.5: res.append((round(hz),round(dd,1),cam,fs,[tuple(round(v,1) for v in p) for p in ps]))
res.sort(key=lambda r:(r[0]))
for r in res[:15]: print(r)
print(len(res))
