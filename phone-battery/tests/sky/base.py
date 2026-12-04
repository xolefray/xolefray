import sys, time
sys.path.insert(0, '/home/user/xolefray/phone-battery')
from engine import Renderer
import avatar as A, set_town as T, world
R = Renderer(540, 960)
cam = {'pos': (4.0, 1.6, 17.0), 'target': (2.0, 7.5, -6.0), 'fov': 50}
items = list(T.town_items()) + list(world.town_sky(mansion=False))
items += A.avatar_items('milo', {'pos': (1.5, 0, 8.5), 'yaw': 0}) + A.avatar_items('grandma', {'pos': (-2.5, 0, 6.5), 'yaw': 15})
print(len(items))
fr = {'cam': cam, 'items': items, **world.look('day', center=(0,0,7))}
for i in range(3):
    t0 = time.time(); im = R.render(fr); print(time.time() - t0)
im.save('/home/user/xolefray/phone-battery/tests/sky/base.png')
