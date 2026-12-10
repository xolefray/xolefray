import sys; sys.path.insert(0,'/home/user/xolefray/choke')
import shots_b as B, toon as T
from timing import CUE
g=CUE['fx_s05_shout']+0.1
for hy in (-60,0,60):
    q=T.carried({'yaw':180.0},center=B._chef_center(g),t=g,style='chef'); q['head_yaw']=hy
    print(hy,B.head_dir('chef',q).round(2))
