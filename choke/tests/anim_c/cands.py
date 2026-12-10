import sys; sys.path.insert(0,'/home/user/xolefray/choke')
import shots_c as X, frame
from timing import CUE
from PIL import Image, ImageDraw
cands={
 'M':dict(MILO_FLOOR=(801.9,0,-4.6),FIN_CAM_POS=(804.6,5.0,5.2),FIN_FOV=44,FIN_AIM_XY=(470,620)),
 'N':dict(MILO_FLOOR=(801.8,0,-4.5),FIN_CAM_POS=(804.6,5.4,6.0),FIN_FOV=40,FIN_AIM_XY=(470,620)),
 'O':dict(MILO_FLOOR=(802.0,0,-4.7),FIN_CAM_POS=(804.4,4.8,4.6),FIN_FOV=46,FIN_AIM_XY=(470,620)),
}
for n in sys.argv[1:]: pass
tiles=[]
for k,v in cands.items():
    for a,b in v.items(): setattr(X,a,b)
    X._FIN_AIM.clear()
    fr=X._s08_e(CUE['freeze'])
    print(k, fr['_dbg'])
    img=frame.renderer(540,960).render(fr)
    d=ImageDraw.Draw(img); d.text((10,10),k,fill='white')
    tiles.append(img)
W=Image.new('RGB',(540*len(tiles),960))
for i,t in enumerate(tiles): W.paste(t,(540*i,0))
W.resize((270*len(tiles),480)).save('/home/user/xolefray/choke/tests/anim_c/cands.png')
