import sys; sys.path.insert(0,'/home/user/xolefray/social-battery')
import numpy as np, avatar as A, set_yard as Y
from engine import project
YD=Y.YARD
sw=eval(sys.argv[1]); Y.CAMS['sprint_wide']=sw
sit = {'pos': YD['sit_pos'], 'yaw': 0, 'leg_l': (90, 0), 'leg_r': (90, 0), 'head_yaw': -28}
milo = {'pos': YD['milo_stand'], 'yaw': YD['yaw']['milo_stand'], 'arm_l': (150, 20)}
run = {'pos': YD['run_b'], 'yaw': 8}
f=lambda c,p: tuple(int(v) for v in project(c,p)[:2])
ht=A.head_top('town4',sit); B=np.array([ht[0],ht[1]+1.0,ht[2]]); H=np.array(ht)
print('sprint: maya head',f(sw,A.head_center('town4',sit)),'door',f(sw,(0,3,-30)),'door top',f(sw,(0,7.6,-30)),'run_a',f(sw,(0,5,-20)),'run_b',f(sw,(0.3,5,-10)),'run_c',f(sw,(1.9,5,-3.6)),'bench top back',f(sw,(8,5,-1.45)),'stand',f(sw,A.head_center('milo',milo)))
best=None
for dx in np.arange(-1,5.01,0.25):
  for dz in np.arange(0,5.01,0.25):
    for dy in np.arange(-1,1.51,0.25):
      P=B+np.array([dx,dy,dz])
      if np.hypot(dx,dz)<1.8: continue
      e=0
      for cn in ('sprint_wide','bench_two_shot'):
        c=Y.CAMS[cn]; x,y,_=project(c,P); bx,by,_=project(c,B); hx,hy,_=project(c,H)
        e+=(x-bx)**2+(y-by+0.25*(by-hy))**2
      c=Y.CAMS['maya_close']; mx,my,md=project(c,P)
      r=1.6/ (2*md*np.tan(np.radians(20)))*1920
      if mx-r<1080+40: e+=1e7
      if best is None or e<best[0]: best=(e,P)
print(best)
