import sys; sys.path.insert(0,'/home/user/xolefray/pirate-token')
import shots_c as S
for g in (38.0,38.45,38.652,39.0,39.30,39.38):
    fr=S._s06_b1(g); cam=fr['cam']
    print(g,[ (st,S.face_px(cam,st,S._row_pose(i,st,p,g))) for i,(st,p) in enumerate(S.S06_ROW)])
