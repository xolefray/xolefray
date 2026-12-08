import sys; sys.path.insert(0,'/home/user/xolefray/static-shock')
import frame
from PIL import Image
ts=[float(x) for x in sys.argv[2:]]; sc=float(sys.argv[1])
ims=[frame.compose(g)[0].resize((int(1080*sc),int(1920*sc))) for g in ts]
W=sum(i.width for i in ims); out=Image.new('RGB',(W,ims[0].height))
x=0
for i in ims: out.paste(i,(x,0)); x+=i.width
out.save('/home/user/xolefray/static-shock/tests/anim_b/stills.png')
