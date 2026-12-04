import sys; sys.path.insert(0,'/home/user/xolefray/social-battery')
import shots_e as E, avatar as A, overlay as O, props as P, numpy as np
from engine import project
def ext(c, st, p, r=0.85):
    hc=np.array(A.head_center(st,p)); f=np.array(c['target'])-np.array(c['pos']); f/=np.linalg.norm(f)
    rt=np.cross(f,[0,1,0]); rt/=np.linalg.norm(rt)
    xs=[project(c,tuple(hc+s*r*rt))[0] for s in (-1,1)]
    return round(min(xs)),round(max(xs)),round(project(c,tuple(hc))[1])
def s14(pos,tgt,fov):
    c=E.cam(pos,tgt,fov); mp=E.milo_statue(); my=E.maya_tip(1.0)
    bm=O.battery_badge(c,'milo',mp,0,0,scale=.85); bl=O.battery_badge(c,'maya',my,0,0,anchor=A.head_peak('maya',my),scale=.8)
    print('S14',pos,tgt,round(fov,1),'milo head',ext(c,'milo',mp),'badge',bm and (round(bm['xy'][0]),round(bm['xy'][1]),round(bm['head_xy'][0])),'maya head',ext(c,'maya',my,1.0),'badge',bl and (round(bl['xy'][0]),round(bl['xy'][1]),round(bl['head_xy'][0])))
def s15(pos,tgt,fov,sc=2.0):
    c=E.cam(pos,tgt,fov); mp=E.milo_statue(); my=E.maya_tip(1.0)
    bm=O.battery_badge(c,'milo',mp,0,0,scale=.85); bl=O.battery_badge(c,'maya',my,0,0,anchor=A.head_peak('maya',my),scale=.8)
    perch=np.array(P.arm_perch(A.hand_matrix('milo',mp,'r'),0.55))
    d=np.linalg.norm(np.array(pos)-perch); fpx=960/np.tan(np.radians(fov/2))
    pb=project(c,tuple(perch)); pt=project(c,tuple(perch+[0,0.62*sc/1.0*0.8,0]))
    lb=project(c,(0.9,2.5,1.9)); feet=project(c,E.MS)
    print('S15',pos,tgt,round(fov,1),'milo left',round(lb[0]),'feet y',round(feet[1]),'milo head',ext(c,'milo',mp),'maya head',ext(c,'maya',my,1.0),'badges',bm and tuple(map(round,bm['xy'])),bl and tuple(map(round,bl['xy'])),'bird foot',(round(pb[0]),round(pb[1])),'bird px~',round(0.62*sc*fpx/d))
exec(sys.argv[1])
