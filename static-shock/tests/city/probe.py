import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import importlib, set_city as C, avatar as A
from engine import project
L = C.CITY
def P(cam, pt): return [round(v) for v in project(C.CAMS[cam], pt)[:2]]
pd = {'pos': L['door_stand'], 'yaw': L['yaw']['door_stand'], 'arm_r': (55, -15)}
pp = {'pos': L['pole_stand'], 'yaw': 90, 'arm_r': (80, -40), 'arm_l': (80, -40)}
for cam in ('door_close', 'door_medium'):
    hc, ht = A.head_center('milo', pd), A.head_top('milo', pd)
    print(cam, 'head', P(cam, hc), 'face px', abs(P(cam, hc)[1] - P(cam, ht)[1]) * 2, 'knob', P(cam, L['doorknob']),
          'hand', P(cam, A.hand_matrix('milo', pd, 'r')[:3, 3]), 'feet', P(cam, L['door_stand']))
for cam in ('pole', 'street_wide'):
    hc, ht = A.head_center('milo', pp), A.head_top('milo', pp)
    print(cam, 'head', P(cam, hc), 'face', abs(P(cam, hc)[1] - P(cam, ht)[1]) * 2, 'lamp', P(cam, L['pole_lamp']),
          'base', P(cam, L['pole']), 'hit', P(cam, L['pole_hit']), 'transf', P(cam, L['transformer']), 'feet', P(cam, L['pole_stand']))
print('hedge', 'hit', P('hedge', L['hedge_hit']), 'base', P('hedge', L['hedge']), 'milo', P('hedge', A.head_center('milo', {'pos': L['pole_stand']})))
pv = {'pos': L['van_milo'], 'yaw': L['yaw']['van_milo']}
hc, ht = A.head_center('milo', pv), A.head_top('milo', pv)
print('van', 'milo head', P('van', hc), 'face', abs(P('van', hc)[1] - P('van', ht)[1]) * 2, 'van', P('van', (L['van_stop'][0], 1.5, L['van_stop'][2])),
      'van ends', P('van', (L['van_stop'][0] - 3.3, 1.5, 5.3)), P('van', (L['van_stop'][0] + 3.3, 1.5, 5.3)), [P('van', s) for s in L['swat']])
print('home', 'door', P('home', L['home_door']), 'roof', P('home', L['home_roof']), 'wins', [P('home', w[0]) for w in C.HOME_WINDOWS], 'milo', P('home', L['home']))
