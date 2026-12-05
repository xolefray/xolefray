import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import shots_c as S, itertools, math
g=46.73; mq=S._milo7(g); M=S.MILO7
best=[]
for ang in range(-120,60,10):
  for d in (9,10,11,12,13):
    for h in (5.0,5.6,6.2,6.8):
      for fov in (30,32,34):
        for tz in (0.5,1.5,2.5,3.5):
          r=math.radians(ang); pos=(M[0]+d*math.sin(r)*-1, h, M[2]-d*math.cos(r)) 
          # ang = direction from Milo toward camera measured as yaw -> use fwd
          f=S.fwd_of(ang+180) # camera on the -X side
          pos=(M[0]+d*f[0], h, M[2]+d*f[2])
          for ty in (3.4,3.8,4.2):
            cam={'pos':pos,'target':(M[0]+tz*0.4, ty, M[2]+tz),'fov':fov}
            (x,y),fh=S.face_px(cam,'milo',mq)
            hel=[S.px(cam,S._helmet_spot(i)) for i in range(3)]
            pk=[S.px(cam,S._pick_rest(i)[0]) for i in range(3)]
            if not(240<=fh<=320 and 200<=x<=420 and 800<=y<=950): continue
            pts=hel+pk
            if True:
              best.append((fh,ang,d,h,fov,tz,ty,(x,y),hel))
best.sort(reverse=True)
for b in best[:10]: print(b)
print(len(best))
