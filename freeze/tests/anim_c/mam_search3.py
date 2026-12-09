import sys, math; sys.path.insert(0,'/home/user/xolefray/freeze')
import numpy as np, shots_c as C, props_fz as PF
from engine import project, mat_trs
from timing import CUE
F=np.array(C.FACE09); g=CUE['freeze']; p=C._milo09(g,C.FINAL_CUP)
M=mat_trs(C.THRONE09,C.THRONE09_ROT)
corn=[(M@np.array([sx*1.2,y,zz,1]))[:3] for sx in(-1,1) for y in (1.3,6.0) for zz in (-1.03,-0.61)]
def hull(pts):
    pts=sorted(map(tuple,pts))
    def cr(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo=[];up=[]
    for q in pts:
        while len(lo)>=2 and cr(lo[-2],lo[-1],q)<=0: lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(up)>=2 and cr(up[-2],up[-1],q)<=0: up.pop()
        up.append(q)
    H=np.array(lo[:-1]+up[:-1])
    class P:
        def contains_points(self,S):
            out=[]
            for x,y in S:
                ok=True
                for i in range(len(H)):
                    a=H[i];b=H[(i+1)%len(H)]
                    if (b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0])<0: ok=False;break
                out.append(ok)
            return np.array(out)
    return P()
heads={}
for lane in (4.5,-4.5):
  for x in range(-44,-6,2):
    its=PF.woolly_mammoth((x,0,lane),90,walk_t=0,scale=1.5)
    q=[np.asarray(it['m'])[:3,3] for it in its if it.get('m') is not None]
    xs=np.array([v[0] for v in q]); ys=np.array([v[1] for v in q])
    heads[(lane,x)]=[v for v,xx,yy in zip(q,xs,ys) if xx>xs.max()-2.5 and yy>3.0]
res=[]
for a in range(-70,71,10):
  for dy in (-0.6,0.0,0.6):
    r=6.6; off=(r*math.cos(math.radians(a)),dy,r*math.sin(math.radians(a)))
    for hx in (400,600):
      c=C.aim(tuple(F+np.array(off)),tuple(C.T.head_center('milo',p)),38,(hx,470))
      fp=C.face_px(c,'milo',p)
      if fp[2]<400: continue
      br=np.array([project(c,tuple(q))[:2] for q in corn]); P=hull(br)
      for k,hp in heads.items():
        s=np.array([project(c,tuple(v))[:2] for v in hp])
        inside=(s[:,0]>80)&(s[:,0]<1000)&(s[:,1]>190)&(s[:,1]<1000)
        occl=P.contains_points(s)
        facebox=(abs(s[:,0]-fp[0])<fp[2]*0.6)&(abs(s[:,1]-fp[1])<fp[2]*0.6)
        vis=inside&~occl&~facebox
        if vis.mean()>0.5:
            res.append((vis.mean(),a,dy,hx,k,fp,s[:,0].min().round(),s[:,0].max().round(),s[:,1].min().round(),s[:,1].max().round()))
res.sort(key=lambda r:-r[0])
for r in res[:25]: print(r)
