"""probe: python3 tests/restaurant/probe.py [cam ...] -> pixel pos of key landmarks + px per unit at the heads."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import numpy as np
from engine import project
import set_restaurant as S
R = S.REST
pts = {'milo_head': R['milo_head'], 'date_head': R['date_head'], 'bread': R['breadsticks'], 'cart': (4, 3, 8.8),
       'waiter_head': (R['waiter_spot'][0], 4.6, R['waiter_spot'][2]), 'win1': R['windows'][1]['center'],
       'entr': (S.ENT_X, 4.0, S.Z1), 'kitchen': (S.KIT_X, 4, S.Z0), 'flop': R['flop_head']}
for name in (sys.argv[1:] or S.CAMS):
    cam = S.CAMS[name]
    out = []
    for k, p in pts.items():
        x, y, d = project(cam, p)
        if d > 0 and -100 < x < 1180 and -100 < y < 2020:
            x2, _, _ = project(cam, (p[0] + 0.5, p[1], p[2]))
            out.append(f'{k}=({x:.0f},{y:.0f} {abs(x2 - x) * 2:.0f}px/u)')
    print(f'{name:13s}', ' '.join(out))
