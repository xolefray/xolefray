import numpy as np, sys, ast
sys.path.insert(0,'/home/user/xolefray/static-shock')
from engine import project
cam=ast.literal_eval(sys.argv[1]); want=ast.literal_eval(sys.argv[2]); hy=float(sys.argv[3]) if len(sys.argv)>3 else 4.9
P=np.array(cam['pos']); T=np.array(cam['target']); f=(T-P); f[1]=0; f/=np.linalg.norm(f); r=np.array([-f[2],0,f[0]])
for d,sx in want:
  best=None
  for o in np.linspace(-10,10,2001):
    w=P*[1,0,1]+f*d+r*o
    x=project(cam,(w[0],hy,w[2]))[0]
    if best is None or abs(x-sx)<best[0]: best=(abs(x-sx),w)
  w=best[1]; print(np.round(w,1), [round(v) for v in project(cam,(w[0],hy,w[2]))])
for k,v in {'milo':(8,4.7,9),'door':(16.4,1.5,5.3),'txt':(14.5,2.05,6.73),'vanfront':(9.75,2,6.7),'vanroof':(13,3.3,5.3),'vanrear':(16.25,2,6.7)}.items(): print(k,[round(x) for x in project(cam,v)])
