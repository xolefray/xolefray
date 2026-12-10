"""Per-cam frame time (set alone, 1080x1920, warm cache): python3 tests/carwash/timing.py"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from engine import Renderer
import set_carwash as S
R = Renderer(1080, 1920)
for name, cam in S.CAMS.items():
    ts = []
    for i in range(3):
        t = 0.3 * i
        t0 = time.time()
        if name.startswith('backseat'):
            items, look = S.backseat_items(t, cam), S.backseat_look(t)
        elif name in ('cell_door', 'cell_wide', 'bunk_tight'):
            items, look = S.cell_items(t, cam), S.cell_look()
        else:
            items, look = S.wash_items(t, cam, police=1.0), S.wash_look('police', t)
        R.render({'cam': cam, 'items': items, **look})
        ts.append(time.time() - t0)
    print(f'{name:16s} first {ts[0]:.2f}s  warm {min(ts[1:]):.2f}s')
print('load', os.getloadavg())
