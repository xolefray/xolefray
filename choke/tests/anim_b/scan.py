import sys; sys.path.insert(0,'/home/user/xolefray/choke')
import shots_b as B, toon as T
from timing import CUE
g=CUE['w_breadsticks']+0.1
q=B.milo_flop(g)
print('basket',B.BASKET,'hand',T.hand_world('milo_suit',q,'r'), 'headdir', B.head_dir('milo_suit',q))
for off in (-40,-30,-20,-10,5):
  for dist in (6.5,8.0):
    c=B._flop_cam(dist,off,0.9,40,(400,560))
    print(off,dist,'face',B.face_px(c,'milo_suit',q),'fist',B.pt_px(c,T.hand_world('milo_suit',q,'r')),'basket',B.pt_px(c,B.add(B.BASKET,(0,.6,0)),1.2))
