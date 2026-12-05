import sys, math; sys.path.insert(0,'/home/user/xolefray/pirate-token')
from engine import project
import shots_d as D, creatures as C
from timing import CUE
for name, cam in [('A', D.CAM08_A), ('B', D.CAM08_B)]:
    for g in (46.8, CUE['s08_trip'], CUE['s08_bonk']+0.2):
        kp = D.kevin_s08(g); mp = D.milo_s08(g)
        print(name, round(g,2), 'kev', D.kevin_px(cam, kp), 'chest', [round(v) for v in project(cam, (D.CHEST[0], 0.6, D.CHEST[2]))[:2]],
              'milo', D.face_px(cam, 'milo', mp), 'milofeet', [round(v) for v in project(cam, D.MILO_S08)[:2]])
