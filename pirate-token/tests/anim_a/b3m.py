import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import shots_a as S, frame, timing, numpy as np
from timing import CUE
for d,ty,sp,la in [tuple(map(float,a.split(','))) for a in sys.argv[1:]]:
    S.B3_DIST=d;S.B3_TY=ty;S.B3_SPACE=sp;S.B3_LAT=la
    import shots; shots.SHOTS['S02']=S.s02
    g=CUE['s02_clink']+0.05
    img,_,_=frame.compose(g,captions=False); im=np.asarray(img.convert('RGB')).astype(int)
    r,gg,b=im[...,0],im[...,1],im[...,2]; m=(r>200)&(gg>150)&(gg<215)&(b<80)
    ys,xs=np.nonzero(m[500:1150])
    sid,t=timing.shot_at(g); D=S.s02(t,g)['_dbg']
    print(d,ty,sp,'helm x',xs.min(),xs.max(),'top',ys.min()+500,{k:(v[0],v[1]) for k,v in D['faces'].items()})
    img.save(f'/home/user/xolefray/pirate-token/tests/anim_a/b3m_{d}_{ty}_{sp}.png')
