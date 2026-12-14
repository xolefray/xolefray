"""Bare-set timing at 1080x1920 for every CAM (second render, warm caches): python3 tests/heist_set/timing.py"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from engine import Renderer
import set_heist as S

R = Renderer(1080, 1920)
K = S.CAMS
SETS = {'gamer': (S.gamer_items, S.gamer_look, {}), 'store': (S.store_items, S.store_look, {}),
        'alarm': (S.store_items, lambda t: S.store_look('alarm', t), {'alarm': 1, 'door': 0.93}),
        'outside': (S.store_items, lambda t: S.store_look('outside', t), {'door': 0.5}),
        'street': (S.street_items, S.street_look, {}), 'lot': (S.lot_items, S.lot_look, {}),
        'spot': (S.lot_items, lambda t: S.lot_look('spot', t), {'spot': 1})}
WHERE = {'gamer_eyes': ['gamer'], 'gamer_wide': ['gamer'], 'door_kick': ['outside'], 'store_ext': ['outside'],
         'case_close': ['store', 'alarm'], 'bonk_close': ['store', 'alarm'], 'grab_run': ['store', 'alarm'],
         'store_wide': ['store', 'alarm'], 'street_run': ['street'], 'backlot_wide': ['lot'],
         'bush_close': ['lot', 'spot'], 'spot_wide': ['lot', 'spot']}
worst = 0
for cam, sets in WHERE.items():
    for sn in sets:
        fi, fl, kw = SETS[sn]
        for rep in range(2):
            t = 0.5 + rep * 0.1
            t0 = time.time()
            items = fi(t, cam=K[cam], **kw)
            R.render({'cam': K[cam], 'items': items, **fl(t)})
            dt = time.time() - t0
        worst = max(worst, dt)
        print(f'{cam:14s} {sn:8s} {len(items):4d} items {dt:.3f}s')
print('worst', round(worst, 3))
