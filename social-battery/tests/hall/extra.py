import sys; sys.path.insert(0,'/home/user/xolefray/social-battery')
from engine import Renderer
import set_school as S
R = Renderer(540, 960)
for name, cam, doors in [('lobby_empty', {'pos': (3.0, 5.0, -84.0), 'target': (0.0, 3.0, -104.0), 'fov': 55}, 0.0),
                         ('lobby_open', {'pos': (3.0, 5.0, -84.0), 'target': (0.0, 3.0, -104.0), 'fov': 55}, 1.0),
                         ('lobby_back', {'pos': (-10.0, 6.0, -102.0), 'target': (0.0, 4.0, -86.0), 'fov': 60}, 0.6),
                         ('side_corr', {'pos': (-2.0, 5.0, 2.0), 'target': (-20.0, 4.0, -2.0), 'fov': 55}, 0.0)]:
    fr = {'cam': cam, 'items': S.hall_items(doors=doors), **S.hall_look(center=(0,0,-98) if 'lobby' in name else (-10,0,0))}
    R.render(fr).save(f'/home/user/xolefray/social-battery/tests/hall/x_{name}.png')
