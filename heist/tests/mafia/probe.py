import sys, os
sys.path.insert(0, '/home/user/xolefray/twitch')
import importlib, set_mafia as S, toon
from engine import project
WH = S.WAREHOUSE
mp = toon.sit({'pos': WH['head_seat'], 'yaw': 0}, seat_y=WH['seat_y'])
mh = toon.head_center('milo', mp); mt = toon.head_top('milo', mp)
bp = {'pos': WH['biker_final'], 'yaw': WH['biker_final_yaw'], 'scale': 1.35}
bh = toon.head_center('p3', bp); bt = toon.head_top('p3', bp)
print('milo head', mh, 'top', mt)
def face(cam, c, t):
    a = project(cam, c); b = project(cam, t)
    return (round(a[0]), round(a[1]), 'h~%d' % round(2.1 * abs(a[1] - b[1])))
pts = {'milo': (mh, mt), 'biker': (bh, bt)}
for n in sys.argv[1:]:
    cam = S.CAMS[n]
    out = [f'{k}:{face(cam, *v)}' for k, v in pts.items()]
    for k, p in (('lamp', S.LAMP), ('map', S.MAP_C), ('yacht', S.SEA['yacht']), ('plate', S.MAYOR['nameplate']),
                 ('pole', S.FLAG['pole_top']), ('doors', (0, 3.9, 21)), ('tor', S.map_point(*S.TORONTO)),
                 ('mapL', (S.MAP_C[0] - 4.7, S.MAP_C[1] - 3.1, S.MAP_C[2])), ('mapR', (S.MAP_C[0] + 1.3, S.MAP_C[1] + 3.1, S.MAP_C[2]))):
        q = project(cam, p)
        if q[2] > 0 and -200 < q[0] < 1300 and -200 < q[1] < 2200:
            out.append(f'{k}:({q[0]:.0f},{q[1]:.0f})')
    print(n, ' '.join(out))
