import sys, math; sys.path.insert(0,'/home/user/xolefray/social-battery')
from PIL import Image, ImageDraw, ImageFont
import set_school as S
H=S.HALL; sc=9; X0,Z0=-26,10  # map x->right, z->down (start at top, exit at bottom)
W,Ht=int(46*sc)+260, int(118*sc)+20
im=Image.new('RGB',(W,Ht),(250,250,250)); d=ImageDraw.Draw(im)
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',12)
P=lambda x,z:((x-X0)*sc+10,(Z0-z)*sc+10)
def rect(x0,z0,x1,z1,**k): a=P(x0,z0);b=P(x1,z1); d.rectangle([min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1])],**k)
rect(-8,8,8,-88,fill=(248,226,190)); rect(-24,8,-8,-8,fill=(248,226,190)); rect(-16,-88,16,-104,fill=(255,236,170))
rect(-16,-104.6,16,-112,fill=(150,220,120)); rect(-3,-104.6,3,-112,fill=(235,230,215))
for (s,z0,n) in [(-1,-6.6,10),(-1,-30,10),(-1,-50,10),(-1,-72,10),(1,0,14),(1,-38,10),(1,-58,10),(1,-80,5)]:
    rect(s*6.6,z0,s*8,z0-n*1.6,fill=(50,112,226))
rect(-22.4,-6.6,-8,-8,fill=(50,112,226))
rect(6.6,-12.8,8,-14.4,fill=(255,120,60))
for z,c in [(-26.3,(255,186,64)),(-69,(90,196,150))]: rect(-8.3,z+2,-7.7,z-2,fill=c)
for z,c in [(-35,(240,104,104)),(-77,(150,140,240))]: rect(7.7,z+2,8.3,z-2,fill=c)
rect(-4,-103.8,4,-104.4,fill=(120,200,255)); 
def dot(p,yaw,c,lab=None,r=4):
    x,y=P(p[0],p[2]); d.ellipse([x-r,y-r,x+r,y+r],fill=c)
    dx,dz=math.sin(math.radians(yaw)),math.cos(math.radians(yaw)); x2,y2=P(p[0]+dx*1.6,p[2]+dz*1.6); d.line([x,y,x2,y2],fill=c,width=2)
    if lab: d.text((x+6,y-6),lab,fill=(0,0,0),font=f)
for p,y in zip(H['crowd_spots'],H['yaw']['crowd_spots']): dot(p,y,(150,150,150),r=3)
for p,y in zip(H['singers'],H['yaw']['singers']): dot(p,y,(200,80,200),r=3)
for k in ['milo_locker','corner_peek','back_to_lockers','teacher_spot','student_a','student_b','crawl_a','crawl_b','box_a','box_b','carry_a','carry_b','exit_stand','ambush','kevin_ambush','hall_mid']:
    dot(H[k],H['yaw'][k],(220,30,30),k)
for a,b in [('crawl_a','crawl_b'),('box_a','box_b'),('carry_a','carry_b')]:
    d.line([P(H[a][0],H[a][2]),P(H[b][0],H[b][2])],fill=(220,30,30),width=1)
for n,c in S.CAMS.items():
    x,y=P(c['pos'][0],c['pos'][2]); tx,ty=P(c['target'][0],c['target'][2]); L=math.hypot(tx-x,ty-y)
    d.line([x,y,x+(tx-x)/L*40,y+(ty-y)/L*40],fill=(0,120,0),width=2); d.rectangle([x-4,y-4,x+4,y+4],fill=(0,150,0)); d.text((x+6,y+2),n,fill=(0,110,0),font=f)
lx=int(46*sc)+30
for i,t in enumerate(['HALL MAP (top-down)','x -> right, z down the page','START wall z=+8 at top','EXIT glass doors z=-104','blue = lockers','orange = Milo locker','red = landmarks (+yaw tick)','grey = crowd_spots','magenta = singers','green = CAMS','dims: walls x=+-8,','locker fronts +-6.6,','ceiling 11.5,','lobby x+-16 z-88..-104']):
    d.text((lx,20+i*18),t,fill=(0,0,0),font=f)
im.save('/home/user/xolefray/social-battery/tests/hall/hall_map.png'); print(im.size)
