import sys; sys.path.insert(0,'/home/user/xolefray/choke')
import frame
from timing import CUE
from PIL import Image, ImageDraw
pts=[('thud',CUE['fx_s06_thud']+0.1),('gulp',CUE['fx_s06_gulp']+0.15),('scribble',CUE['fx_s06_scribble']+0.4),('stamp',CUE['fx_s06_stamp_peak']+0.25),
     ('establish',CUE['fx_s07_drip']),('mustache',CUE['w_ohio']+0.2),('clink',CUE['fx_s07_clink']+0.1),('stare',CUE['w_drink']),
     ('wheeze',CUE['fx_s08_wheeze']+0.15),('cock',CUE['fx_s08_cock']+0.04),('sink',CUE['w_gun']+0.45),('FREEZE',CUE['freeze'])]
tiles=[]
for n,g in pts:
    img,sid,t=frame.compose(g)
    img=img.resize((270,480)); d=ImageDraw.Draw(img); d.rectangle((0,0,270,18),fill=(0,0,0)); d.text((4,3),f'{sid} {n} g={g:.2f}',fill='yellow'); tiles.append(img)
W=Image.new('RGB',(270*6,960))
for i,t in enumerate(tiles): W.paste(t,(270*(i%6),480*(i//6)))
W.save('/home/user/xolefray/choke/tests/anim_c/review.png')
