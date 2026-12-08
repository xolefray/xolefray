"""Cocoon check: front and 3/4 views with a placeholder head in the gap -> tests/props/cocoon3.png"""
import os, sys
ROOT = '/home/user/xolefray/static-shock'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
from PIL import Image
from engine import Renderer
import props_ss as SS
import sheet as SH

R = Renderer(540, 960)
head = {'kind': 'sphere', 'radius': 0.75, 'color': (232, 186, 140),
        'm': SS.cocoon_face_m((0, 0, 0), 0.0, t=0.1)}
items = SS.prop('cocoon', shuffle=0.1) + [head]
front = R.render(SH.frame(items, (0, 3.0, 0), 16.0, az=0.0, el=3.0))
threeq = R.render(SH.frame(items, (0, 3.0, 0), 16.0, az=35.0, el=8.0))
out = Image.new('RGB', (1080, 960), (30, 30, 36))
out.paste(front, (0, 0)); out.paste(threeq, (540, 0))
out.save(os.path.join(HERE, 'cocoon3.png'))
print('saved', os.path.join(HERE, 'cocoon3.png'), len(items), 'items')
