import sys, math; sys.path.insert(0,'/home/user/xolefray/pirate-token')
from engine import project
import shots_d as D, avatar as A
from timing import CUE
kb = D.kevin_s08(CUE['s08_bonk']+0.2)
for mpos in [(30.2,0,7.4),(30.8,0,6.6)]:
  mp = {'pos': mpos, 'yaw': 25, 'face': 'pinpoint'}
  for cpos in [(27.5,3.0,21.0),(26.5,2.4,20.0),(28.5,2.2,19.0)]:
    for tgt in [(31.2,2.6,10.0),(31.6,2.2,10.5)]:
      for fov in (40,46):
        cam={'pos':cpos,'target':tgt,'fov':fov}
        tok=(32.0,3.4,11.0)
        tp=project(cam,tok); te=project(cam,(tok[0],tok[1]+0.8,tok[2]))
        print(mpos,cpos,tgt,fov,'milo',D.face_px(cam,'milo',mp),'kev',D.kevin_px(cam,kb)[0],'chest',[round(v) for v in project(cam,(D.CHEST[0],0.6,D.CHEST[2]))[:2]],'tok',round(tp[0]),round(tp[1]),'r',round(abs(te[1]-tp[1])))
