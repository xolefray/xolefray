import sys; sys.path.insert(0,'/home/user/xolefray/choke')
import frame
from PIL import Image, ImageDraw
out=sys.argv[1]; ts=[float(x) for x in sys.argv[2:]]
tiles=[]
for g in ts:
    img,sid,t=frame.compose(g, w=1080, h=1920)
    img=img.resize((270,480)); ImageDraw.Draw(img).text((6,6),f'{sid} {g:.3f}',fill='yellow'); tiles.append(img)
W=Image.new('RGB',(270*len(tiles),480))
for i,t in enumerate(tiles): W.paste(t,(270*i,0))
W.save(out)
