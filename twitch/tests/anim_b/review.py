import sys; sys.path.insert(0,'/home/user/xolefray/twitch')
from PIL import Image, ImageDraw
import frame
from timing import CUE
def sheet(times, out, scale, cols):
    w,h=int(1080*scale),int(1920*scale); tiles=[]
    for g in times:
        img,sid,t=frame.compose(g,captions=True); img=img.resize((w,h)); d=ImageDraw.Draw(img)
        d.rectangle([0,0,w,24],fill=(0,0,0)); d.text((4,5),f'{sid} t={t:.2f} g={g:.3f}',fill=(255,255,0)); tiles.append(img)
    rows=(len(tiles)+cols-1)//cols; S=Image.new('RGB',(cols*(w+4),rows*(h+4)),(30,30,30))
    for i,im in enumerate(tiles): S.paste(im,((i%cols)*(w+4),(i//cols)*(h+4)))
    S.save(out); print(out)
if sys.argv[1]=='review':
    T=[CUE['fx_s04_riot']+0.1,CUE['w_sprint']+0.5,CUE['fx_s04_tape']+0.03,CUE['w_cartel']+0.2,CUE['fx_s04_screech']+0.25,
       CUE['fx_s04_door']-0.25,CUE['fx_s05_violin']+0.2,CUE['tw_11'],CUE['fx_s05_boom_peak'],CUE['tw_12'],
       CUE['fx_s05_briefcase']+0.3,CUE['tw_14'],CUE['fx_s05_flag']+0.6,CUE['w_spoken']+0.4]
    sheet(T,'/home/user/xolefray/twitch/tests/anim_b/review.png',0.25,7)
else:
    F=1/30
    T=[CUE['fx_s04_riot']+i*F for i in range(5)]+[CUE['fx_s04_door']-0.36+i*F for i in range(10)]+[CUE['tw_13']-F+i*F for i in range(6)]
    sheet(T,'/home/user/xolefray/twitch/tests/anim_b/strips.png',0.2,7)
