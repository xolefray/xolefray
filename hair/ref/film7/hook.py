import sys, os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from engine import Renderer, project
import avatar as A, props as P, overlay as O, set_school as H, cast
from world import look
R = Renderer(1080, 1920); T = 0.3
z = -30.0
ca = A.walk({'pos': (-1.75, 0, z), 'yaw': 0, 'face': 'happy'}, T); cb = A.walk({'pos': (1.75, 0, z), 'yaw': 0, 'face': 'smile_big'}, T + 0.45)
for p in (ca, cb): p['arm_l'] = (48, 6); p['arm_r'] = (48, -6)
pl = A.freeze(A.plank({'yaw': 0}, pitch=0, roll=-90, center=(0.25, 2.75, z + 1.75)), 1.0, mouth=0.4)
cam = {'pos': (0.6, 5.2, z + 17.5), 'target': (0, 4.0, z), 'fov': 40}
items = H.hall_items() + A.avatar_items('carry1', ca) + A.avatar_items('carry2', cb) + A.avatar_items('blondie', pl)
cy = H.HALL['yaw']['crowd_spots']
for i, sp in enumerate(H.HALL['crowd_spots']):
    if sp[2] < z - 6: items += A.avatar_items(cast.STUDENTS[i % 12], {'pos': sp, 'yaw': cy[i]})
ov = [O.battery_badge(cam, 'carry1', ca, 88, T), O.battery_badge(cam, 'carry2', cb, 92, T),
      O.battery_badge(cam, 'blondie', pl, 0, T, anchor=A.head_peak('blondie', pl), scale=1.0)]
print([o and (o['xy'], round(o['scale'],2)) for o in ov], A.head_center('blondie', pl))
im = R.render({'cam': cam, 'items': items, **look('hall', center=(0,0,z))})
im = O.draw_overlays(im, [o for o in ov if o], T); im = O.draw_caption(im, "What if everyone's")
im.save(ROOT + '/tests/director/ld_s01_hook.png')
