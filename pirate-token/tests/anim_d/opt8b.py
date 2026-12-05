import sys, math; sys.path.insert(0,'/home/user/xolefray/pirate-token')
from engine import project
import shots_d as D
from timing import CUE
kb = D.kevin_s08(CUE['s08_bonk']+0.2); k0 = D.kevin_s08(46.8)
for mpos in [(31.0,0,1.5),(31.8,0,4.0)]:
  mp = dict(D.milo_s08(46.8), pos=mpos)
  for cpos in [(28.8,1.45,22.8),(27.5,1.45,22.5),(29.5,1.3,22.0)]:
    for ty in (1.6, 2.0):
      for fov in (34, 40):
        cam = {'pos': cpos, 'target': (32.4, ty, 11.6), 'fov': fov}
        print(mpos, cpos, ty, fov, 'kb', D.kevin_px(cam, kb), 'k0', D.kevin_px(cam, k0),
            'chest', [round(v) for v in project(cam, (D.CHEST[0], 0.6, D.CHEST[2]))[:2]],
            'milo', D.face_px(cam, 'milo', mp), [round(v) for v in project(cam, mpos)[:2]])
