"""Set-alone timing at 1080x1920 for every CAM (2nd render, caches warm)."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from engine import Renderer
import set_block as S
R = Renderer(1080, 1920)
for nm, cam in S.CAMS.items():
    for shift in ((0.0, 1.0) if nm.startswith('ext') or nm == 'building_close' else (0.0,)):
        best = 9
        for i in range(3):
            t0 = time.time()
            if nm.startswith('stairs'):
                fr = {'cam': cam, 'items': S.stair_items(0.5, cam=cam), **S.stair_look(0.5)}
            else:
                fr = {'cam': cam, 'items': S.block_items(0.5, cam=cam, shift=shift, wobble=shift * 0.5), **S.block_look(0.5)}
            R.render(fr)
            best = min(best, time.time() - t0) if i else best
        print(f'{nm:16s} shift {shift}  {best:.3f}s  items {len(fr["items"])}')
