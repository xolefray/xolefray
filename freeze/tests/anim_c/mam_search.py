import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import numpy as np, shots_c as C, props_fz as PF
from engine import project
from timing import CUE
F=np.array(C.FACE09)
g=CUE['freeze']
p=C._milo09(g,C.FINAL_CUP)
def bbox(c, items):
    pts=[]
    for it in items:
        m=it.get('m'); 
        if m is None: continue
        o=np.asarray(m)[:3,3]; pts.append(project(c,tuple(o))[:2])
    pts=np.array(pts); return pts
# backrest corners (props throne local, yaw 90)
from engine import mat_trs
M=mat_trs(C.THRONE09,C.THRONE09_ROT)
corn=[(M@np.array([sx*1.2,y,-0.82,1]))[:3] for sx in(-1,1) for y in (1.3,4.5)]
for off in [(6.5,-0.65,1.08),(6.5,-0.65,0.0),(6.5,-0.65,-1.0),(6.5,0.0,-1.5),(7.0,-0.3,-2.0)]:
  for hxy in [(400,440),(460,440)]:
    c=C.aim(tuple(F+np.array(off)),tuple(C.T.head_center('milo',p)),38,hxy)
    br=np.array([project(c,tuple(q))[:2] for q in corn])
    fx=C.face_px(c,'milo',p)
    for x in range(-40,0,2):
        its=PF.woolly_mammoth((x,0,-4.5),90,walk_t=0,scale=1.5)
        b=bbox(c,its)
        # head = items with largest world x
        xs=np.array([np.asarray(it['m'])[0,3] for it in its if it.get('m') is not None])
        hd=b[xs>xs.max()-2.0]
        hx0,hx1,hy0,hy1=hd[:,0].min(),hd[:,0].max(),hd[:,1].min(),hd[:,1].max()
        if hx0>br[:,0].max()+10 and hx1<1000 and hy0>170 and hy1<1050:
            print(off,hxy,fx,'x',x,'head bbox',int(hx0),int(hx1),int(hy0),int(hy1),'backrest maxx',int(br[:,0].max()))
for off in [(6.5,-0.65,1.08),(6.5,-0.65,-1.0)]:
    c=C.aim(tuple(F+np.array(off)),tuple(C.T.head_center('milo',p)),38,(400,440))
    br=np.array([project(c,tuple(q))[:2] for q in corn]); print(off,'backrest x',br[:,0].min().round(),br[:,0].max().round(),'y',br[:,1].min().round())
    for z in (-4.5,4.5):
      for x in range(-40,4,4):
        its=PF.woolly_mammoth((x,0,z),90,walk_t=0,scale=1.5)
        b=bbox(c,its); xs=np.array([np.asarray(it['m'])[0,3] for it in its if it.get('m') is not None])
        hd=b[xs>xs.max()-2.0]
        print(' z',z,'x',x,'head',hd[:,0].min().round(),hd[:,0].max().round(),hd[:,1].min().round(),hd[:,1].max().round())
