import sys
from PIL import Image
fs=sys.argv[2:]; ims=[Image.open(f) for f in fs]
w,h=ims[0].size
s=Image.new('RGB',(w*len(ims),h))
for i,im in enumerate(ims): s.paste(im,(i*w,0))
s.save(sys.argv[1])
