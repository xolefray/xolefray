import sys, math; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import shots_c as S
b1end=S._s07_cam(45.9,None)
M=S.MILO7
mq=S._milo7(46.73)
cands=[]
for x in range(700,940,40):
  for y in range(1290,1470,40):
    cands.append(((x,y),S.ground_at(b1end,x,y)))
res=[]
for ang in range(-60,10,5):
  for d in (11,12,13,14,15):
    r=math.radians(ang)
    off=(-d*math.cos(r), 7.2, d*math.sin(r))
    cam={'pos':S.add(M,off),'target':S.add(M,(2.8,3.7,2.6)),'fov':34}
    (fx,fy),fs=S.face_px(cam,'milo',mq)
    k=255.0/fs
    cam['fov']=math.degrees(2*math.atan(math.tan(math.radians(34)/2)/k))
    (fx,fy),fs=S.face_px(cam,'milo',mq)
    if not (200<=fx<=300): continue
    good=[(c,S.px(cam,p)) for c,p in cands if 790<=S.px(cam,p)[0]<=930 and 1150<=S.px(cam,p)[1]<=1700]
    if len(good)>=2: res.append((len(good),ang,d,round(cam['fov'],1),(fx,fy),fs,good[:4]))
res.sort(key=lambda r:-r[0])
for r in res[:10]: print(r)
