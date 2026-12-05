import sys, math; sys.path.insert(0,'/home/user/xolefray/pirate-token')
from engine import project
import shots_d as D
from timing import CUE
kb = D.kevin_s08(CUE['s08_bonk']+0.2); k0 = D.kevin_s08(46.8)
mp = D.milo_s08(46.8)
focus = (32.75, 0.55, 12.4)
for a in (30, 40, 50):
  for d in (12, 15):
    for fov in (36, 42):
      hd = math.radians(D.KEV_YAW - a)
      pos = (focus[0] + d*math.sin(hd), 1.2, focus[2] + d*math.cos(hd))
      cam = {'pos': pos, 'target': (focus[0], 1.5, focus[2]), 'fov': fov}
      print(a, d, fov, [round(v,1) for v in pos], 'kb', D.kevin_px(cam, kb), 'k0', D.kevin_px(cam, k0),
            'chest', [round(v) for v in project(cam, (D.CHEST[0], 0.6, D.CHEST[2]))[:2]],
            'milo', D.face_px(cam, 'milo', mp)[:2], [round(v) for v in project(cam, D.MILO_S08)[:2]])
