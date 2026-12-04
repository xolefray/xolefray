import sys; sys.path.insert(0,'/home/user/xolefray/social-battery')
import importlib, avatar as A, set_yard as Y
from engine import project
exec(open('/home/user/xolefray/social-battery/tests/yard/views.py').read().split('def setup')[0].split('R = Renderer')[0])
YD=Y.YARD
sit = {'pos': YD['sit_pos'], 'yaw': 0, 'leg_l': (90, 0), 'leg_r': (90, 0), 'head_yaw': -28}
lie = {'pos': YD['lie_feet'], 'yaw': 0, 'roll': -90, 'arm_l': (0, 0), 'arm_r': (0, 0), 'ground': True}
milo = {'pos': YD['milo_stand'], 'yaw': YD['yaw']['milo_stand'], 'arm_l': (150, 20)}
for n,c in Y.CAMS.items():
    s=n+': '
    for lab,st,p in (('milo','milo',milo),('sit','town4',sit),('lie','town4',lie)):
        hc=A.head_center(st,p); ht=A.head_top(st,p)
        x,y,_=project(c,hc); _,yt,_=project(c,ht); bx,by,_=project(c,(ht[0],ht[1]+1.0,ht[2]))
        s+=f'{lab} head({x:.0f},{y:.0f}) top {yt:.0f} badge({bx:.0f},{by:.0f}) | '
    cx,cy,_=project(c,Y.HIDE_CLUMP); s+=f'clump({cx:.0f},{cy:.0f})'
    print(s)
import numpy as np
ht=A.head_top('town4',sit); B=np.array([ht[0],ht[1]+1.0,ht[2]])
print('B',B, 'doors sprint', project(Y.CAMS['sprint_wide'],(0,4,-30)))
best=None
for dx in np.arange(0,4.01,0.25):
  for dz in np.arange(0,4.01,0.25):
    for dy in np.arange(-1,1.01,0.25):
      P=B+np.array([dx,dy,dz]); d=np.hypot(dx,dz)
      if d<2.0: continue
      e=0
      for cn in ('sprint_wide','bench_two_shot'):
        x,y,_=project(Y.CAMS[cn],P); bx,by,_=project(Y.CAMS[cn],B); e+=(x-bx)**2+(y-by+30)**2
      mx,my,_=project(Y.CAMS['maya_close'],P)
      if 0<mx<1080 and my>-100: e+=1e6
      if best is None or e<best[0]: best=(e,P)
print(best)
