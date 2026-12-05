import sys; sys.path.insert(0,'/home/user/xolefray/stops-at-99')
import frame
from PIL import Image
out=sys.argv[1]; ts=[float(x) for x in sys.argv[2:]]
ims=[frame.compose(g)[0].resize((int(sys.argv[0:1] and 540),960)) for g in ts]
W=Image.new('RGB',(544*len(ims),960))
for i,im in enumerate(ims): W.paste(im,(544*i,0))
W.save(out)
