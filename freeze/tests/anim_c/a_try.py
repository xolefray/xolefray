import sys; sys.path.insert(0,'/home/user/xolefray/freeze')
import shots_c as C
from engine import Renderer
from timing import CUE,CUT
from PIL import Image
R=Renderer(360,640)
t0=CUT['S08'][0]
G=[float(a) for a in sys.argv[1:]] or [t0, t0+0.4, t0+0.9, CUE['fx_s08_chopper'], CUE['fx_s08_chopper']+0.4]
tiles=[]
for g in G:
    fr=C.s08(0,g); print(round(g,2),fr['_dbg'])
    fr=dict(fr); fr.pop('overlay',None); fr.pop('_dbg',None)
    tiles.append(R.render(fr))
W=Image.new('RGB',(360*len(tiles),640))
for i,t in enumerate(tiles): W.paste(t,(360*i,0))
W.save('/home/user/xolefray/freeze/tests/anim_c/a_try.png')
