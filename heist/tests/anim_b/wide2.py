import sys, math; sys.path.insert(0,'/home/user/xolefray/heist')
exec(open('/home/user/xolefray/heist/tests/anim_b/wide_search.py').read().split('for az in')[0])
for az in (0,15,25,35):
  for el in (18,24,30):
    for fov in (62,68,74):
      for D in range(40,80,4):
        a=math.radians(az); e=math.radians(el)
        pos=np.array(S)+np.array([math.sin(a)*math.cos(e),math.sin(e),math.cos(a)*math.cos(e)])*D
        if pos[2]>80 or abs(pos[0])>35: continue
        c=B.aim(tuple(pos),tuple(np.array(S)+np.array([0,1,0])),fov,(500,640))
        x0,x1,y0,y1=ext(c)
        if x0>40 and x1<970 and y1<1090:
          print(az,el,fov,D,[round(v) for v in (x0,x1,y0,y1)],B.pt_px(c,(S[0],2.4,S[2]),4.6),[round(v,1) for v in pos]); break
print('--')
for az,el,fov,D in ((35,22,74,68),(35,18,74,70),(30,20,72,70)):
    a=math.radians(az); e=math.radians(el)
    pos=np.array(S)+np.array([math.sin(a)*math.cos(e),math.sin(e),math.cos(a)*math.cos(e)])*D
    c=B.aim(tuple(pos),tuple(np.array(S)+np.array([0,1,0])),fov,(500,700))
    print(az,el,fov,D,[round(v) for v in ext(c)],B.pt_px(c,(S[0],2.4,S[2]),4.6),[round(v,1) for v in pos])
