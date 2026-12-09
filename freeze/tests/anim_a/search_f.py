import sys, math, itertools; sys.path.insert(0,'/home/user/xolefray/freeze')
import numpy as np, shots_a as A, set_gas as S
from engine import project
a,b=(np.array(v,float) for v in (S.GAS['swat_slide'][0],S.GAS['swat_slide'][-1])); d=(b-a)/np.linalg.norm(b-a); side=np.array([-d[2],0,d[0]])
st=np.array(S.GAS['soda_stack'],float)
def heads(cam,k):
    o=[]
    for i,(l,ln) in enumerate(A.TRAIN):
        p=S.swat_slide_pose(max(0,min(A.END_K[i],k-l)),lane=ln); p['head_pitch']=A.SLIDE_HEAD_UP; o.append(A.head_px(cam,'swat1',p))
    return o
res=[]
for sg,phi,el,dist in itertools.product((1,-1),(20,30,40,50),(15,25,35),(8,10,12)):
    ph=math.radians(phi); e=math.radians(el)
    dirc=d*math.cos(ph)+side*sg*math.sin(ph)
    pos=st+np.array([0,3.0,0])+dirc*dist*math.cos(e)+np.array([0,dist*math.sin(e),0])
    if not(-13.5<pos[0]<13.5 and -19<pos[2]<11.5 and pos[1]<9.5): continue
    # gondola check (x ranges, z -14..-3, height 4.6)
    blocked=False
    for gx in (-8.5,-3.0,2.5):
        if gx-1.3<pos[0]<gx+1.3 and -14.2<pos[2]<-2.8 and pos[1]<5: blocked=True
    if blocked: continue
    for fov in (50,60,70):
        cam=A.framed(tuple(pos),tuple(st+[0,3.0,0]),fov,(540,650))
        top=project(cam,tuple(st+[0,6.1,0])); bot=project(cam,tuple(st+[0,0.3,0]))
        h=bot[1]-top[1]
        if h<770 or top[1]<170 or bot[1]>1100: continue
        hs=heads(cam,0.75)+heads(cam,1.0)
        vis=sum(1 for x,y,s in hs if 60<x<1020 and y<1090 and (abs(x-540)>230 or y<top[1]+60))
        res.append((vis,round(h),sg,phi,el,dist,fov,tuple(np.round(pos,1))))
res.sort(reverse=True)
for r in res[:12]: print(r)
