import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import numpy as np, shots_c as C, props_fz as PF
from engine import project, mat_trs
from timing import CUE
F=np.array(C.FACE09); g=CUE['freeze']; p=C._milo09(g,C.FINAL_CUP)
M=mat_trs(C.THRONE09,C.THRONE09_ROT)
corn=[(M@np.array([sx*1.2,y,-0.82,1]))[:3] for sx in(-1,1) for y in (1.3,4.5)]
for dy in (0.8,1.5,2.2):
  for dz in (1.08,0.0):
    off=(6.5,dy,dz)
    c=C.aim(tuple(F+np.array(off)),tuple(C.T.head_center('milo',p)),38,(400,500))
    br=np.array([project(c,tuple(q))[:2] for q in corn])
    print(off,'face',C.face_px(c,'milo',p),'backrest top y',br[:,1].min().round(),'x',br[:,0].min().round(),br[:,0].max().round())
    for x in range(-40,-8,4):
        its=PF.woolly_mammoth((x,0,-4.5),90,walk_t=0,scale=1.5)
        q=[np.asarray(it['m'])[:3,3] for it in its if it.get('m') is not None]
        xs=np.array([v[0] for v in q]); ys=np.array([v[1] for v in q])
        sel=[project(c,tuple(v))[:2] for v,xx,yy in zip(q,xs,ys) if xx>xs.max()-2.5 and yy>3.5]
        s=np.array(sel)
        print('   x',x,'headpts x',s[:,0].min().round(),s[:,0].max().round(),'y',s[:,1].min().round(),s[:,1].max().round())
