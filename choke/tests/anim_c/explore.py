import sys; sys.path.insert(0,'/home/user/xolefray/choke')
import toon as T, set_safehouse as S, numpy as np
from engine import project
B=S.BASE
def fp(c, st, q):
    M,size=T.part_matrices(st,q)['head']; hc=M[:3,3]; k=0.5*size[1]
    p=project(c,hc); a=project(c,hc+np.array([0,k,0])); b=project(c,hc-np.array([0,k,0]))
    return tuple(int(v) for v in (p[0],p[1],abs(a[1]-b[1])))
def milo(hp=14):
    q=T.tipped_back({'pos':B['chair'],'yaw':0,'mustache_big':True,**T.choke_face(1,'worried')},82/90,seat_y=B['seat_y'],back=0.68)
    q['head_pitch']=hp; return q
def hand(yaw=None):
    import math
    hc=B['handler_crouch']; f=B['faucet']
    y=B['handler_crouch_yaw'] if yaw is None else yaw
    q=T.tactical_crouch({'pos':hc,'yaw':y,'face':'cold'},aim_yaw=B['handler_crouch_yaw']-y,aim_pitch=0)
    return q
cams=[S.CAMS['action_wide']]
for cp,tg,fov in [((804.7,7.4,3.0),(802.6,1.0,-4.6),50),((804.2,6.6,2.0),(801.8,1.8,-4.2),44),((803.9,6.0,1.4),(801.6,2.0,-4.0),46)]:
    c={'pos':cp,'target':tg,'fov':fov}
    for hp in (14,40):
        print(cp,fov,'hp',hp,'milo',fp(c,'milo_hoodie',milo(hp)),'hand',fp(c,'handler',hand()),'faucet',[int(v) for v in project(c,B['faucet'])[:2]])
