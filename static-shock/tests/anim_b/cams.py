import sys; sys.path.insert(0,'/home/user/xolefray/static-shock')
from engine import project
pts={'milo_head':(8,4.7,9),'milo_feet':(8,0,9),'van_front':(9.75,1.5,6.7),'van_rear':(16.25,1.5,6.7),'van_roof':(13,3.3,5.3),'txt':(14.5,2.05,6.73),'door':(16.4,1.5,5.3)}
def run(cam, extra={}):
    print(cam)
    for k,v in {**pts,**extra}.items():
        x,y,d=project(cam,v); print('  %-10s %6.0f %6.0f  d=%.1f'%(k,x,y,d))
import ast
for a in sys.argv[1:]:
    c=ast.literal_eval(a); run(c, {'sw%d'%i:(p[0],4.9,p[2]) for i,p in enumerate(c.pop('sw',[]))} if 'sw' in c else {})
