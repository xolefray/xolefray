import sys; sys.path.insert(0,'/home/user/xolefray/static-shock')
import frame
from PIL import Image
starts=[float(x) for x in sys.argv[2:]]
rows=[]
for s in starts:
    fs=[frame.compose(s+i/30.0)[0].resize((216,384)) for i in range(5)]
    rows.append(fs)
im=Image.new('RGB',(216*5,384*len(rows)))
for r,fs in enumerate(rows):
    for c,f in enumerate(fs): im.paste(f,(216*c,384*r))
im.save(sys.argv[1])
