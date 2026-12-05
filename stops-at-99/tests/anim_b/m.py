import sys; sys.path.insert(0,'/home/user/xolefray/stops-at-99')
from engine import project
import avatar as A, cast
def fp(cam, st, pose):
    hc=A.head_center(st,pose); k=0.6*float(pose.get('scale',1))*float(cast.STYLES[st].get('scale') or 1)
    c=project(cam,hc); a=project(cam,(hc[0],hc[1]+k,hc[2])); b=project(cam,(hc[0],hc[1]-k,hc[2]))
    return round(c[0]),round(c[1]),round(abs(a[1]-b[1]))
def pp(cam,p): x,y,d=project(cam,p); return round(x),round(y)
