"""Project set_carwash landmarks for a cam: python3 tests/carwash/probe.py [cam ...]  (pixels at 1080x1920)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from engine import project
import set_carwash as S
W = S.WASH
PTS = {'car_stop': (0, 2, 24), 'car_exit': (0, 2, 17.5), 'driver_stop': W['driver_head_stop'],
       'driver_exit': W['driver_head_exit'], 'tased_head': W['tased_head'], 'tased_feet': (3.6, 0.6, W['tased_spot'][2]),
       'hp_bar': W['hp_bar_spot'], 'backseat_head': W['backseat_head'], 'cell_face': W['cell_face_head'],
       'bunk_head': W['bunk_head'], 'exit_sign': (0, 12.9, 13.6), 'entrance_sign': (0, 12.9, -13.6)}
for i, s in enumerate(W['cruiser_slots']):
    PTS['cruiser%d' % i] = (s['pos'][0], 2.0, s['pos'][2])
for name in (sys.argv[1:] or S.CAMS):
    cam = S.CAMS[name]
    print(name)
    for k, p in PTS.items():
        x, y, d = project(cam, p)
        if d > 0 and -200 < x < 1280 and -200 < y < 2120:
            print(f'   {k:14s} ({x:6.0f},{y:6.0f})  d {d:5.1f}')
