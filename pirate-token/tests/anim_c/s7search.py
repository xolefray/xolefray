import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import shots_c as S, math
res=[]
for W in ((('milo',215,205),('carry1',455,180),('stu6',640,165),('stu10',820,152)),):
 for X in (6,8,10):
  for H in (9,10,11,12,13,14):
   for ty in (2.0,2.5,3.0,3.5):
    for fov in (34,38,42):
      cam={'pos':(float(X),H,4.0),'target':(28.0,ty,6.5),'fov':fov}
      ys={};ps={}
      for st,sx,sz in W:
        p=S.place_by_face(cam,sx,sz); ps[st]=p
        ys[st]=S.face_px(cam,st,{'pos':p,'yaw':S.yaw_to(p,cam['pos'])})[0][1]
      d1=ys['carry1']-ys['stu6']; d2=ys['stu6']-ys['stu10']
      if 900<=ys['milo']<=1150 and ys['stu10']>=740 and min(d1,d2)>=60:
        sp=[round(math.dist(ps[a],ps[b]),1) for a,b in (('carry1','stu6'),('stu6','stu10'))]
        res.append((min(d1,d2),X,H,ty,fov,ys,sp))
res.sort(reverse=True)
for r in res[:10]: print(r)
